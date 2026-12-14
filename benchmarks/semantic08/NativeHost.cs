using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;

// C ABI 1 in the stock Unity 0.7.0 x64 CPU package. One lease per worker process.
// Keep modules and their verified, read-locked files loaded through gc_release.
internal sealed class NativeHost : IDisposable
{
    private const string Manifest = "51A589FAE03DE7086CF35D48281C28B012CB2F729BC0974ECD3558D504C08100";
    private readonly List<FileStream> _files = [];
    private readonly byte[] _output = new byte[8192];
    private nint _module, _omp;
    private ulong _lease;
    private int _dimension;

    [DllImport("kernel32.dll", EntryPoint = "LoadLibraryExW", ExactSpelling = true, CharSet = CharSet.Unicode)]
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    private static extern nint Load(string path, nint reserved, uint flags);

    [DllImport("GameCueUnity", CallingConvention = CallingConvention.Cdecl)]
    private static extern int gc_abi();
    [DllImport("GameCueUnity", CallingConvention = CallingConvention.Cdecl)]
    private static extern ulong gc_acquire();
    [DllImport("GameCueUnity", CallingConvention = CallingConvention.Cdecl)]
    private static extern int gc_call(ulong lease, int op, byte[] first, int n,
        byte[] second, int m, int param, [Out] byte[] output, int capacity);
    [DllImport("GameCueUnity", CallingConvention = CallingConvention.Cdecl)]
    private static extern void gc_release(ulong lease);

    private string Pin(string path)
    {
        if (File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint)) throw new InvalidDataException();
        var stream = File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read);
        _files.Add(stream);
        return Convert.ToHexString(SHA256.HashData(stream));
    }

    internal void Verify(string dir, string path, string model)
    {
        if (!OperatingSystem.IsWindows() || RuntimeInformation.ProcessArchitecture != Architecture.X64 ||
            Environment.GetEnvironmentVariable("GGML_BACKEND_PATH") != null ||
            !Path.IsPathFullyQualified(dir) || !Path.IsPathFullyQualified(path))
            throw new PlatformNotSupportedException();
        (string expected, int dimension) = model switch
        {
            "zh" => ("5A88D266870FBD27C6F329DF60DE80E2D4CF3BBD5E6F080BD5C1B2E5ABB12039", 512),
            "en" => ("B6A17EA36A2961F946861C805C5E94E2726CA3EB943868D79EE3F9CB75EEF14A", 384),
            _ => throw new InvalidDataException()
        };
        _dimension = dimension;
        if (Pin(path) != expected) throw new InvalidDataException("Model hash");
        var lines = new List<string>();
        foreach (string file in Directory.EnumerateFiles(dir, "*.dll").Take(23).Order(StringComparer.Ordinal))
        {
            string hash = Pin(file);
            lines.Add(FormattableString.Invariant($"{Path.GetFileName(file)} {_files[^1].Length} {hash}"));
        }
        if (lines.Count != 22 ||
            Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(string.Join('\n', lines)))) != Manifest)
            throw new InvalidDataException("Native manifest");
    }

    internal void Open(string dir, string path)
    {
        const uint search = 0x100 | 0x800; // DLL directory and system32 only
        _omp = Load(Path.Combine(dir, "libomp.dll"), 0, search);
        if (_omp == 0) throw new DllNotFoundException();
        _module = Load(Path.Combine(dir, "GameCueUnity.dll"), 0, search);
        if (_module == 0) throw new DllNotFoundException();
        NativeLibrary.SetDllImportResolver(typeof(NativeHost).Assembly,
            (name, _, _) => name == "GameCueUnity" ? _module : 0);
        if (gc_abi() != 1 || (_lease = gc_acquire()) == 0) throw new InvalidOperationException();
        if (Encoding.ASCII.GetString(Call(1, path, 2)) != "ready") throw new InvalidOperationException();
    }

    private ReadOnlySpan<byte> Call(int op, string text, int threads)
    {
        byte[] bytes = Encoding.UTF8.GetBytes(text);
        if (bytes.Length is 0 or > 4096) throw new InvalidDataException("Input size");
        int n = gc_call(_lease, op, bytes, bytes.Length, [], 0, threads, _output, _output.Length);
        if (n <= 0 || n > _output.Length) throw new InvalidDataException($"Native error {n}");
        return _output.AsSpan(0, n);
    }

    internal float[] Encode(string text)
    {
        var bytes = Call(3, text, 0);
        if (bytes.Length != _dimension * 4) throw new InvalidDataException("Dimensions");
        var vector = MemoryMarshal.Cast<byte, float>(bytes).ToArray();
        if (!vector.All(float.IsFinite) || !vector.Any(x => x != 0)) throw new InvalidDataException("Vector");
        return vector;
    }

    public void Dispose()
    {
        if (_lease != 0) gc_release(_lease);
        if (_module != 0) NativeLibrary.Free(_module);
        if (_omp != 0) NativeLibrary.Free(_omp);
        foreach (var file in _files) file.Dispose();
    }
}
