using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using GameCue.ForecastExample;
using Gate = LSM.GameAI.Cooperation.ObservationForecast;

static class Replay
{
    static readonly Dictionary<string, Gate> Gates = new Dictionary<string, Gate>();
    static readonly Dictionary<string, Gate.Ticket> Tickets = new Dictionary<string, Gate.Ticket>();
    static readonly Dictionary<string, Gate.Hint> Hints = new Dictionary<string, Gate.Hint>();

    static string Yes(bool ok) => ok ? "yes" : "no";

    static float[] Vectors(string text)
    {
        if (text == "null") return null;
        if (text == "-") return Array.Empty<float>();
        return Array.ConvertAll(text.Split(','), value => float.Parse(value, CultureInfo.InvariantCulture));
    }

    static string Step(string line)
    {
        var p = line.Split(' ');
        int N(int i) => int.Parse(p[i], CultureInfo.InvariantCulture);
        if (p[0] == "desk") return BeaconDesk.Example();
        if (p[0] == "gate")
        {
            Gates[p[1]] = new Gate(N(2), N(3), N(4), N(5), N(6), N(7), N(8), N(9));
            return Yes(Gates[p[1]].Ready);
        }
        var gate = Gates[p[1]];
        switch (p[0])
        {
            case "begin":
                var ticket = Tickets[p[2]] = gate.Begin(N(3), N(4), N(5), N(6));
                return ticket == null ? "none" : $"{ticket.Source},{ticket.Due},{ticket.Expires},{ticket.Visible}";
            case "predict":
                float[] v = Vectors(p[7]);
                bool accepted = gate.Predict(Tickets[p[2]], N(3), N(4), N(5), N(6), v);
                if (v != null) Array.Clear(v, 0, v.Length); // Simulate a reused encoder buffer.
                return Yes(accepted);
            case "observe":
                var h = Hints[p[3]] = gate.Observe(Tickets[p[2]], N(4), N(5), N(6), N(7), N(8),
                    N(9), Vectors(p[10]));
                return h == null ? "none" :
                    $"{h.Response},{h.Reason},{h.Direction},{h.Deviation},{h.ObservedAt},{h.Expires}";
            case "current":
                return Yes(gate.Current(Hints[p[2]], N(3), N(4), N(5), N(6)));
            case "revoke":
                return Yes(gate.Revoke(Tickets[p[2]], N(3), N(4)));
            case "close":
                gate.Close();
                return Yes(gate.Ready);
            default:
                throw new InvalidDataException(p[0]);
        }
    }

    static void Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        using var trace = new StreamWriter(args[1]);
        foreach (string line in File.ReadLines(args[0])) trace.WriteLine(Step(line));
        Console.WriteLine("FORECAST_OK");
    }
}
