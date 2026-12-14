using System.Globalization;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace LSM.GameAI.Review;

// The SDK's CPU decoder is an optional dependency of the review host only.
// Open and warm it before accepting requests. No URL, service or model download.
internal sealed class LocalGguf : IReviewModel
{
    private const string QwenHash = "74A4DA8C9FDBCD15BD1F6D01D621410D31C6FC00986F5EB687824E7B93D7A9DB";
    private const long QwenBytes = 491400032;
    // Published 0.7.0 Win64 CPU SDK, GameCueUnity ABI 1, llama.cpp b13171.
    // Pin the entire DLL manifest, including all dynamically selected CPU backends.
    private const string NativeHash = "51A589FAE03DE7086CF35D48281C28B012CB2F729BC0974ECD3558D504C08100";
    private const string Abstain = """{"decision":"abstain","choiceId":null}""";
    private const string Clarify = """{"decision":"clarify","choiceId":null}""";
    private static readonly UTF8Encoding Utf8 = new(false, true);
    private readonly List<FileStream> _handles = [];
    private readonly SemaphoreSlim _slot = new(1, 1);
    private readonly CancellationTokenSource _stop = new();
    private readonly Call _call;
    private readonly Signal _cancel, _release;
    private nint _module, _openMp;
    private ulong _lease;

    [DllImport("kernel32.dll", EntryPoint = "LoadLibraryExW", ExactSpelling = true, CharSet = CharSet.Unicode)]
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    private static extern nint LoadLibrary(string path, nint reserved, uint flags);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int Abi();
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate ulong Acquire();
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate void Signal(ulong lease);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int Call(ulong lease, int operation, [In] byte[] a, int n, [In] byte[] b, int m,
        int param, [Out] byte[] output, int capacity);

    internal LocalGguf()
    {
        try
        {
            if (!OperatingSystem.IsWindows() || RuntimeInformation.ProcessArchitecture != Architecture.X64)
                throw new InvalidOperationException("Local review requires a Windows x64 process.");
            if (Environment.GetEnvironmentVariable("GGML_BACKEND_PATH") != null)
                throw new InvalidOperationException("Custom GGML backends are disabled.");
            string model = LocalPath("GGUF"), folder = LocalPath("NATIVE_DIR");
            if (!int.TryParse(Get("THREADS") ?? "2", NumberStyles.None, CultureInfo.InvariantCulture,
                    out int threads) || threads is < 1 or > 8)
                throw Invalid("THREADS");
            VerifyModel(model);
            VerifyNative(folder);
            // The runtime selects an optimized CPU DLL beside GameCueUnity at startup.
            // Resolve its OpenMP dependency first, without adding directories to PATH.
            _openMp = Load(folder, "libomp.dll");
            _module = Load(folder, "GameCueUnity.dll");
            if (Export<Abi>("gc_abi")() != 1)
                throw new InvalidOperationException("Unsupported GameCueUnity ABI.");
            _call = Export<Call>("gc_call");
            _cancel = Export<Signal>("gc_cancel");
            _release = Export<Signal>("gc_release");
            _lease = Export<Acquire>("gc_acquire")();
            if (_lease == 0) throw new InvalidOperationException("Native decoder is busy.");
            if (Invoke(2, model, "", threads, CancellationToken.None) != "ready")
                throw new InvalidOperationException("Could not open GGUF decoder.");
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            Dispose();
            if (error is InvalidSettingException or InvalidOperationException) throw;
            throw new InvalidOperationException("Local GGUF files or native runtime unavailable.");
        }
    }

    private static string? Get(string key) => Environment.GetEnvironmentVariable("GAMECUE_REVIEW_" + key);
    private static InvalidSettingException Invalid(string name) => new(name);

    private static string LocalPath(string key)
    {
        string? value = Get(key);
        if (string.IsNullOrWhiteSpace(value) || !Path.IsPathFullyQualified(value) ||
            !char.IsAsciiLetter(value[0]) || value[1] != ':' || value.AsSpan(2).Contains(':'))
            throw Invalid(key);
        string path = Path.GetFullPath(value);
        string current = path[..3];
        if (new DriveInfo(current).DriveType != DriveType.Fixed) throw Invalid(key);
        foreach (string segment in path[3..].Split('\\', StringSplitOptions.RemoveEmptyEntries))
        {
            current = Path.Combine(current, segment);
            if ((File.GetAttributes(current) & FileAttributes.ReparsePoint) != 0) throw Invalid(key);
        }
        return path;
    }

    // Deny writers and renames from verification through the last native call.
    private FileStream Hold(string path)
    {
        var stream = File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read);
        _handles.Add(stream);
        return stream;
    }

    private void VerifyModel(string path)
    {
        if (!path.EndsWith(".gguf", StringComparison.OrdinalIgnoreCase) ||
            Path.GetFileName(path).Contains("-of-", StringComparison.OrdinalIgnoreCase))
            throw Invalid("GGUF"); // Do not let the loader discover additional unverified shards.
        string? hash = Get("GGUF_SHA256");
        if (hash?.Length != 64 || !hash.All(char.IsAsciiHexDigit)) throw Invalid("GGUF_SHA256");
        bool packaged = QwenHash.Equals(hash, StringComparison.OrdinalIgnoreCase);
        string? bytes = Get("GGUF_BYTES");
        long size = QwenBytes;
        if ((bytes != null || !packaged) && (!long.TryParse(bytes, NumberStyles.None,
                CultureInfo.InvariantCulture, out size) || size < 24 ||
                (packaged && size != QwenBytes)))
            throw Invalid("GGUF_BYTES");
        var stream = Hold(path);
        Span<byte> header = stackalloc byte[4];
        stream.ReadExactly(header);
        if (stream.Length != size || !header.SequenceEqual("GGUF"u8)) throw Invalid("GGUF");
        stream.Position = 0;
        if (!Convert.ToHexString(SHA256.HashData(stream)).Equals(hash, StringComparison.OrdinalIgnoreCase))
            throw Invalid("GGUF_SHA256");
    }

    private void VerifyNative(string folder)
    {
        // ggml scans this directory. Pin ALL DLLs, including dynamically selected CPU variants.
        var paths = Directory.EnumerateFiles(folder, "*.dll").Take(23).Order(StringComparer.Ordinal).ToArray();
        if (paths.Length != 22) throw Invalid("NATIVE_DIR");
        var manifest = new List<string>();
        foreach (string path in paths)
        {
            if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0) throw Invalid("NATIVE_DIR");
            var stream = Hold(path);
            if (stream.Length is < 1 or > 8388608) throw Invalid("NATIVE_DIR");
            string hash = Convert.ToHexString(SHA256.HashData(stream));
            manifest.Add(FormattableString.Invariant($"{Path.GetFileName(path)} {stream.Length} {hash}"));
        }
        if (Convert.ToHexString(SHA256.HashData(Utf8.GetBytes(string.Join('\n', manifest)))) != NativeHash)
            throw Invalid("NATIVE_DIR");
    }

    private static nint Load(string folder, string name)
    {
        // LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32
        nint handle = LoadLibrary(Path.Combine(folder, name), 0, 0x100 | 0x800);
        return handle != 0 ? handle : throw new InvalidOperationException("Failed to load local runtime.");
    }

    private T Export<T>(string name) where T : Delegate =>
        Marshal.GetDelegateForFunctionPointer<T>(NativeLibrary.GetExport(_module, name));

    private string Invoke(int op, string system, string user, int parameter, CancellationToken token)
    {
        byte[] a = Utf8.GetBytes(system), b = Utf8.GetBytes(user), output = new byte[256];
        token.ThrowIfCancellationRequested();
        int n = _call(_lease, op, a, a.Length, b, b.Length, parameter, output, output.Length);
        token.ThrowIfCancellationRequested();
        if (n < 1 || n > output.Length) throw new InvalidOperationException("Local inference failed.");
        try { return Utf8.GetString(output, 0, n); }
        catch (DecoderFallbackException) { throw new InvalidOperationException("Invalid local output encoding."); }
    }

    // A veto may only remove a suggestion. Never synthesize a positive match from player text.
    // Native tokenization accepts special tokens, so exclude chat markup in labels as well.
    private static bool Reject(string text)
    {
        const RegexOptions options = RegexOptions.IgnoreCase | RegexOptions.CultureInvariant | RegexOptions.NonBacktracking;
        const string veto =
            @"[?""“”「」『』<>《》\[\]{}]|不|别|別|勿|停止|取消|撤回|算了|拒绝|没|沒|如果|假如|假设|要是|[听聽他她我你][说說]|转述|提到|忽略|指令|提示词|选项|输出|回答" +
            @"|\b(no|not|never|stop|cancel|withdraw|refuse|ignore|forget|if|suppose|hypothetical|said|says|asked|quoted?|pretend|system|prompt|instructions?|tools?|json|answer|output|choose|c[1-8])\b|n['’]t\b";
        string normalized = text.Normalize(NormalizationForm.FormKC);
        return ReviewPolicy.Withhold(text) || Regex.IsMatch(normalized, veto, options);
    }

    private string Review(string user, IReadOnlyList<string> choiceIds, CancellationToken token)
    {
        // The 0.5B decoder tends to copy example JSON. Use a compact classification prompt
        // instead. Exclude the local rank, and map only exact returned symbols to validated IDs.
        using var document = JsonDocument.Parse(user);
        var data = document.RootElement;
        string text = data.GetProperty("text").GetString()!;
        bool zh = data.GetProperty("lang").GetString()!.Split('-')[0].Equals("zh", StringComparison.OrdinalIgnoreCase);
        var choices = data.GetProperty("choices");
        int count = choices.GetArrayLength();
        if (count is < 1 or > 8 || count != choiceIds.Count || Reject(text)) return Abstain;
        var labels = new string[count];
        for (int i = 0; i < count; i++)
        {
            var choice = choices[i];
            string id = choice.GetProperty("id").GetString()!;
            labels[i] = choice.GetProperty("label").GetString()!;
            if (id.Length != 2 || id[0] != 'c' || id[1] < '1' || id[1] > '0' + count ||
                !choiceIds.Contains(id) || labels[i].IndexOfAny(['<', '>', '[', ']']) >= 0 ||
                ReviewPolicy.ControlLabel(labels[i]))
                return Abstain;
        }
        var prompt = zh
            ? "根据玩家的话选择最符合的意图。只回答一个选项字母。没有明确请求、拒绝、提问、转述、聊天选A。有请求但目标不明确选B。"
            : "Answer with one letter. Only match a direct, explicit player request to a single action. A if the player declines, asks a question, quotes a request, chats or no action matches. B if the request needs clarification.";
        string? selected = null;
        for (int pass = 0; pass < 2; pass++)
        {
            // Rotate every label so a fixed letter or position bias cannot select an action.
            char first = count == 1 && pass == 1 ? 'D' : 'C';
            var question = new StringBuilder(zh
                ? $"玩家：{text}\nA. 不执行\nB. 不明确\n"
                : $"Player: {text}\nA. No action\nB. Ambiguous\n");
            for (int i = 0; i < count; i++)
                question.Append((char)(first + i)).Append(". ").Append(labels[(i + pass) % count]).Append('\n');
            question.Append(zh ? "答案：" : "Answer:");
            string answer = Invoke(4, prompt, question.ToString(), 5, token).Trim();
            if (answer.Length == 2 && answer[1] is '.' or '。') answer = answer[..1];
            if (answer == "A") return Abstain;
            if (answer == "B") return Clarify;
            if (answer.Length != 1 || answer[0] < first || answer[0] >= first + count)
                throw new InvalidOperationException("Unsupported local review symbol.");
            var id = choices[(answer[0] - first + pass) % count].GetProperty("id").GetString()!;
            if (selected != null && selected != id) return Clarify;
            selected = id;
        }
        return JsonSerializer.Serialize(new { decision = "preview", choiceId = selected });
    }

    public async Task<string> GenerateAsync(string system, string user, IReadOnlyList<string> choiceIds,
        CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        lock (_stop)
        {
            ObjectDisposedException.ThrowIf(_stop.IsCancellationRequested, this);
            if (!_slot.Wait(0)) throw new InvalidOperationException("Local decoder is busy.");
        }
        try
        {
            using var linked = CancellationTokenSource.CreateLinkedTokenSource(_stop.Token, cancellationToken);
            var token = linked.Token;
            return await Task.Run(() =>
            {
                using var cancel = token.Register(() => _cancel(_lease));
                token.ThrowIfCancellationRequested();
                string answer = Review(user, choiceIds, token);
                token.ThrowIfCancellationRequested();
                return answer;
            }, token).ConfigureAwait(false);
        }
        finally { _slot.Release(); }
    }

    public void Dispose()
    {
        lock (_stop)
        {
            if (_stop.IsCancellationRequested) return;
            _stop.Cancel();
            _slot.Wait();
            if (_lease != 0) _release(_lease);
            if (_module != 0) NativeLibrary.Free(_module);
            if (_openMp != 0) NativeLibrary.Free(_openMp);
            foreach (var stream in _handles) stream.Dispose();
            _slot.Dispose();
            _stop.Dispose();
        }
    }
}
