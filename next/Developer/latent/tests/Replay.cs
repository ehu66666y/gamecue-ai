using System;
using System.IO;
using LSM.GameAI.Cooperation;

static class Replay
{
    static int[] Readings(string s) => s == "-" ? Array.Empty<int>() :
        Array.ConvertAll(s.Split(','), int.Parse);

    static void Check(bool ok)
    {
        if (!ok) throw new Exception("TideProbe invariant failed");
    }

    static void Guards()
    {
        var bytes = File.ReadAllBytes("learned.bin");
        foreach (var bad in Directory.GetFiles(".", "reject*.bin"))
            Check(!new TideProbe(1, 1, File.ReadAllBytes(bad)).Ready);
        Check(!new TideProbe(0, 1, bytes).Ready && !new TideProbe(1, 257, bytes).Ready);
        Check(!new TideProbe(1, 1, null).Ready);
        var sample = new TideProbe(7, 2, bytes);
        int[] start = {1024, 0, 1024, 0, 1024, 0, 1024, 0};
        int[] observed = {724, 724, 724, 724, -724, 724, -724, 724};
        var first = sample.Begin(10, 3, start);
        var result = sample.Observe(first, 11, 11, 3, observed);
        Check(sample.Current(result, 11, 3) && result.Response == "look" &&
            result.Direction == 2 && result.Deviation == 996);
        sample.Close();
        var probe = new TideProbe(1, 1, bytes);
        var foreign = new TideProbe(1, 1, bytes);
        Array.Clear(bytes, 0, bytes.Length);
        int[] x = {1024, 0, 1024, 0};
        Check(probe.Begin(0, 1, null) == null && probe.Begin(1, 1, new int[4]) == null);
        Check(probe.Begin(2, 1, new int[8]) == null && probe.Begin(3, 3, x) == null);
        Check(probe.Begin(4, 1, new int[]{4097, 0, 0, 0}) == null);
        var t = probe.Begin(5, 1, x);
        Check(t != null && probe.Observe(t, 6, 8, 1, x) == null);
        Check(probe.Observe(t, 6, 6, 1, x) == null);
        t = probe.Begin(9, 1, x);
        Check(probe.Observe(t, 9, 10, 1, x) == null && probe.Observe(t, 10, 10, 1, x) == null);
        t = probe.Begin(11, 1, x);
        Check(probe.Observe(t, 12, 12, 1, new int[8]) == null);
        Check(probe.Observe(t, 12, 12, 1, x) == null);
        t = probe.Begin(13, 1, x);
        Check(probe.Revoke(t) && probe.Observe(t, 14, 14, 1, x) == null);
        var old = probe.Begin(15, 1, x);
        t = probe.Begin(16, 1, x);
        Check(probe.Observe(old, 16, 16, 1, x) == null);
        Check(probe.Observe(foreign.Begin(16, 1, x), 17, 17, 1, x) == null);
        var hint = probe.Observe(t, 17, 17, 1, x);
        Check(probe.Current(hint, 17, 1) && !probe.Current(hint, 17, 0) && !probe.Current(hint, 17, 1));
        t = probe.Begin(18, 1, x);
        hint = probe.Observe(t, 19, 19, 1, x);
        Check(probe.Current(hint, 20, 1) && !probe.Current(hint, 21, 1) && !probe.Current(hint, 19, 1));
        t = probe.Begin(22, 1, x);
        Check(probe.Observe(t, 23, 23, 1, new int[]{-4097, 0, 0, 0}) == null);
        t = probe.Begin(24, 1, x);
        probe.Close();
        Check(!probe.Ready && probe.Begin(25, 1, x) == null && probe.Observe(t, 25, 25, 1, x) == null);
        foreign.Close();
    }

    public static void Main()
    {
        Guards();
        int rows = 0;
        foreach (var name in new[]{"learned", "persist", "ridge", "paired"})
        {
            var probe = new TideProbe(17, 3, File.ReadAllBytes(name + ".bin"));
            Check(probe.Ready);
            foreach (string row in File.ReadLines(name + ".tsv"))
            {
                var fields = row.Split('\t');
                var source = int.Parse(fields[0]);
                var target = int.Parse(fields[2]);
                var t = probe.Begin(rows, source, Readings(fields[1]));
                Check((t != null) == (source > 0));
                string actual = "none/no_source/0/-1";
                if (t != null)
                {
                    var h = probe.Observe(t, rows + 1, rows + 1, target, Readings(fields[3]));
                    Check(probe.Current(h, rows + 1, target));
                    actual = $"{h.Response}/{h.Reason}/{h.Direction}/{h.Deviation}";
                }
                if (actual != fields[4])
                    throw new Exception($"row {rows}: expected {fields[4]}, got {actual}");
                rows++;
            }
            probe.Close();
        }
        Console.WriteLine($"TIDE_OK {rows}");
    }
}
