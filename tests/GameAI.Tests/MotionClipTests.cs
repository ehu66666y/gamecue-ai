using System.Text.Json;
using LSM.GameAI;
using LSM.GameAI.Local;

internal static class MotionClipTests
{
    public static void Run()
    {
        var pack = JsonSerializer.Deserialize<MotionClipPack>(
            File.ReadAllText("godot/data/edge/clips.json"), GameJson.CreateOptions())!;
        var library = new MotionClipLibrary(pack);
        var greet = pack.clips.Single(c => c.id == "greet");
        var nod = greet.channels.Single(c => c.name == "nod");
        if (greet.durationMs != 600) throw new Exception("Unexpected greeting length.");
        foreach (var key in nod.keys)
            if (!library.TrySample("greet", "nod", key.ms, out var actual) || actual != key.value)
                throw new Exception("Failed to reproduce a recorded key.");

        pack.clips = [greet];
        greet.channels = [nod];
        nod.name = "custom.side";
        nod.keys = [new() { ms = 0, value = -1 }, new() { ms = 5, value = 1 }, new() { ms = 600, value = 0 }];
        var snapshot = new MotionClipLibrary(pack);
        nod.keys[1].value = float.NaN;
        if (!snapshot.TrySample("greet", "custom.side", 1.25, out var sample) || sample != -0.5f ||
            !snapshot.TrySample("greet", "custom.side", 302.5, out sample) || sample != 0.5f)
            throw new Exception("Fractional interpolation or snapshot isolation failed.");
        foreach (double time in new[] { double.NaN, double.PositiveInfinity, -0.01, 600.01 })
            if (snapshot.TrySample("greet", "custom.side", time, out sample) || sample != 0f)
                throw new Exception("Invalid playback time accepted.");
        if (snapshot.TrySample("Greet", "custom.side", 1, out _) || snapshot.TrySample("greet", "nod", 1, out _))
            throw new Exception("Unknown clip or channel accepted.");
        long before = GC.GetAllocatedBytesForCurrentThread();
        for (int ms = 0; ms <= 600; ms++)
            if (!snapshot.TrySample("greet", "custom.side", ms, out _)) throw new Exception("Missing sample.");
        if (GC.GetAllocatedBytesForCurrentThread() != before) throw new Exception("Sampling allocated memory.");

        Reject(pack);
        nod.keys[1].value = 1;
        nod.keys[1].ms = 0;
        Reject(pack);
        nod.keys[1].ms = 5;
        greet.channels = [nod, nod];
        Reject(pack);

        var keys = Enumerable.Range(0, 1024).Select(ms => new MotionClipKey { ms = ms }).ToArray();
        greet.durationMs = 1023;
        greet.channels = Enumerable.Range(0, 64)
            .Select(i => new MotionClipChannel { name = "joint." + i, keys = keys }).ToArray();
        _ = new MotionClipLibrary(pack); // Exactly 65536 keys in the pack.
        pack.clips = [greet, new() { id = "extra", durationMs = 1023, channels = [greet.channels[0]] }];
        Reject(pack);
    }

    private static void Reject(MotionClipPack pack)
    {
        try { _ = new MotionClipLibrary(pack); }
        catch (ArgumentException) { return; }
        throw new Exception("Invalid recorded clip accepted.");
    }
}
