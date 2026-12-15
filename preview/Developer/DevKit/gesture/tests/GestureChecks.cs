using System;
using System.Globalization;
using System.IO;
using LSM.GameAI;

// Execute check.py's scenarios against the public API. Emit binary32 samples and state flags.
internal static class GestureChecks
{
    private static int I(string s) => int.Parse(s, CultureInfo.InvariantCulture);
    private static long T(string s) => long.Parse(s, CultureInfo.InvariantCulture);
    private static float F(string s) => s == "nan" ? float.NaN :
        s == "inf" ? float.PositiveInfinity : float.Parse(s, CultureInfo.InvariantCulture);

    public static void Main()
    {
        GesturePlayer g = null;
        int count = 0;
        using (var sink = new BinaryWriter(File.Open("trace.bin", FileMode.CreateNew)))
        {
            foreach (string line in File.ReadLines("cases.csv"))
            {
                var col = line.Split(',');
                float result;
                switch (col[0])
                {
                    case "new":
                        int revision = I(col[1]), seed = I(col[2]);
                        byte[] model = col[3] == "default" ? null : File.ReadAllBytes(col[3] + ".bytes");
                        g = new GesturePlayer(revision, model, seed);
                        if (model != null) Array.Clear(model, 0, model.Length);
                        result = g.IsReady ? 1f : 0f;
                        break;
                    case "start":
                        result = g.TryStart(I(col[1]), I(col[2]), T(col[3]), F(col[4]), F(col[5]),
                            F(col[6]), F(col[7]), F(col[8]), I(col[9])) ? 1f : 0f;
                        break;
                    case "sample":
                        result = g.Sample(I(col[1]), T(col[2]));
                        break;
                    case "release":
                        result = g.Release(I(col[1]), T(col[2]), I(col[3])) ? 1f : 0f;
                        break;
                    case "reset":
                        result = g.Reset(I(col[1])) ? 1f : 0f;
                        break;
                    case "stop":
                        g.Stop();
                        result = 0f;
                        break;
                    default:
                        throw new InvalidDataException("Unknown test operation");
                }
                if (!(result >= 0 && result <= 1)) throw new InvalidDataException(line);
                sink.Write(result);
                sink.Write(g.Active);
                sink.Write(g.IsReady);
                ++count;
            }
        }
        Console.WriteLine("GESTURE_OK " + count);
    }
}
