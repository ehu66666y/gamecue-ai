using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using LSM.GameAI;

// Each language has a separate process, native lease, label cache and language-specific BGE.
// Hold verified files against modification through final release, including dynamic CPU backends.
internal sealed class NativeHost : IDisposable
{
    private const string Manifest = "51A589FAE03DE7086CF35D48281C28B012CB2F729BC0974ECD3558D504C08100";
    private readonly List<FileStream> _files = [];
    private readonly NativeBundleRuntime _runtime = new();
    private nint _module, _omp;

    [DllImport("kernel32.dll", EntryPoint = "LoadLibraryExW", ExactSpelling = true, CharSet = CharSet.Unicode)]
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    private static extern nint Load(string path, nint reserved, uint flags);

    private string Pin(string path)
    {
        if (File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint)) throw new InvalidDataException();
        var stream = File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read);
        _files.Add(stream);
        return Convert.ToHexString(SHA256.HashData(stream));
    }

    internal void Verify(string dir, string path, string lang)
    {
        if (!NativeBundleRuntime.IsSupported || Environment.GetEnvironmentVariable("GGML_BACKEND_PATH") != null)
            throw new PlatformNotSupportedException();
        string expected = lang switch
        {
            "zh" => "5A88D266870FBD27C6F329DF60DE80E2D4CF3BBD5E6F080BD5C1B2E5ABB12039",
            "en" => "B6A17EA36A2961F946861C805C5E94E2726CA3EB943868D79EE3F9CB75EEF14A",
            _ => throw new InvalidDataException()
        };
        if (Pin(path) != expected) throw new InvalidDataException();
        var lines = new List<string>();
        foreach (string file in Directory.EnumerateFiles(dir, "*.dll").Take(23).Order(StringComparer.Ordinal))
        {
            string hash = Pin(file);
            lines.Add(FormattableString.Invariant($"{Path.GetFileName(file)} {_files[^1].Length} {hash}"));
        }
        if (lines.Count != 22 ||
            Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(string.Join('\n', lines)))) != Manifest)
            throw new InvalidDataException();
    }

    internal ITextEmbedder Open(string dir, string path)
    {
        const uint search = 0x100 | 0x800; // DLL directory and system32 only.
        _omp = Load(Path.Combine(dir, "libomp.dll"), 0, search);
        if (_omp == 0) throw new DllNotFoundException();
        _module = Load(Path.Combine(dir, "GameCueUnity.dll"), 0, search);
        if (_module == 0) throw new DllNotFoundException();
        NativeLibrary.SetDllImportResolver(typeof(NativeBundleRuntime).Assembly,
            (name, _, _) => name == "GameCueUnity" ? _module : 0);
        return _runtime.LoadIntentAsync(path, 2, default).GetAwaiter().GetResult();
    }

    public void Dispose()
    {
        _runtime.Dispose();
        if (_module != 0) NativeLibrary.Free(_module);
        if (_omp != 0) NativeLibrary.Free(_omp);
        foreach (var file in _files) file.Dispose();
    }
}

// Both language processes share one broker. Wait until the oldest of the last 60 calls
// completed more than a minute ago, before opening the next review job's clock.
internal sealed class Pacer(string file)
{
    private readonly Queue<long> _done = new(File.Exists(file)
        ? JsonSerializer.Deserialize<long[]>(File.ReadAllBytes(file))! : []);

    internal long Wait()
    {
        if (_done.Count < 60) return 0;
        long start = Stopwatch.GetTimestamp();
        long prior = _done.Dequeue();
        while (true)
        {
            double remaining = 60200 - Stopwatch.GetElapsedTime(prior).TotalMilliseconds;
            if (remaining <= 0) break;
            Thread.Sleep((int)Math.Ceiling(remaining));
        }
        return Program.Micros(start);
    }

    internal void Complete() => _done.Enqueue(Stopwatch.GetTimestamp());
    internal void Save() => File.WriteAllBytes(file, JsonSerializer.SerializeToUtf8Bytes(_done));
}
