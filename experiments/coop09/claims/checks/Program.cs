using System;
using System.IO;
using System.Text;
using System.Globalization;
using LSM.GameAI.Cooperation;

class Program
{
    // Test-only transcripts use numbered references. Production leases have no number.
    static int Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        var tokens = new ClaimBoard.Lease[2048];
        var world = new ClaimBoard(1, 8, 12);
        using (var log = new StreamWriter(args[1], false, new UTF8Encoding(false)))
        foreach (string raw in File.ReadLines(args[0]))
        {
            string[] parts = raw.Split(' ');
            int N(int i) => int.Parse(parts[i], NumberStyles.Integer, CultureInfo.InvariantCulture);
            string Flag(bool value) => value ? "1" : "0";
            string result;
            switch (parts[0])
            {
                case "new":
                    world = new ClaimBoard(N(1), N(2), N(3));
                    result = "ok";
                    break;
                case "publish": result = Flag(world.Publish(N(1),N(2),N(3),N(4) == 1,N(5))); break;
                case "offer": result = world.Offer(N(1),N(2),N(3),N(4),N(5),N(6),N(7),N(8)); break;
                case "resolve": result = world.Resolve(N(1),N(2)).ToString(); break;
                case "advance": result = Flag(world.Advance(N(1),N(2))); break;
                case "withdraw": result = Flag(world.Withdraw(N(1),N(2),N(3))); break;
                case "reset": result = Flag(world.Reset(N(1))); break;
                case "get":
                    tokens[N(1)] = world.LeaseFor(N(2),N(3),N(4),N(5));
                    result = Flag(tokens[N(1)] != null);
                    break;
                case "matches": result = Flag(world.Matches(tokens[N(1)],N(2),N(3),N(4),N(5),N(6))); break;
                case "spend": result = Flag(world.Spend(tokens[N(1)],N(2),N(3),N(4),N(5),N(6))); break;
                default: throw new InvalidDataException("unknown step");
            }
            log.WriteLine($"{result} {world.Epoch} {world.Now} {world.Held}");
        }
        return 0;
    }
}
