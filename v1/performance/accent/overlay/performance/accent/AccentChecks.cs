// Test-only console program. The same locally built executable doubles as a pipe fixture on Windows.
using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using LSM.GameAI;

static class AccentChecks
{
    const string Expected = "Read the situation. Is this a strong moment for emphasis? " +
        "The current tone of voice is the main clue. Answer only Yes or No.";

    static void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
    }

    static string Instructions(string[] row) => row[1] == "story" ? StoryAdvisor.Instructions : "custom";

    // Inspect actual bytes before replying. Reject a BOM, non-ASCII data, extra fields or a raw fallback.
    static string Line(Stream input)
    {
        var result = new StringBuilder();
        while (true)
        {
            int b = input.ReadByte();
            if (b < 0 || b == 10) return result.ToString();
            Check((b == 9 || b >= 32 && b < 127) && result.Length < 6240, "framing");
            result.Append((char)b);
        }
    }

    static void Fixture()
    {
        string folder = AppContext.BaseDirectory;
        bool accent = new DirectoryInfo(folder).Name == "accent";
        var rows = File.ReadAllLines(Path.Combine(folder, "vectors.tsv"));
        Console.OutputEncoding = new UTF8Encoding(false);
        Console.Out.NewLine = "\n";
        using var input = new BufferedStream(Console.OpenStandardInput(), 2048);
        Console.WriteLine("ready");
        while (true)
        {
            string line = Line(input);
            if (line == "" || line == "stop") return;
            if (line == "cancel") { Console.WriteLine("cancelled"); continue; }
            var fields = line.Split('\t');
            Check(fields.Length == 5, "field count");
            int job = int.Parse(fields[0]);
            var row = rows[job - 1].Split('\t');
            bool project = accent && row[0] == "1";
            int budget = int.Parse(fields[2]);
            Check(row[0] == fields[1] && budget > 0 && budget <= (row[4] == "timeout" ? 100 : 5000),
                  "count or deadline");
            Check(!project || row[3] != "-", "invalid ticket reached process");
            Check(fields[3] == (project ? Expected : Instructions(row)), "instructions");
            Check(fields[4] == (project ? row[3] : row[2]), "payload");
            if (row[4] == "vote") Console.WriteLine(job + "\t{\"choice\":" + row[0] + "}");
            // Hold timeout/cancel jobs until the original cancellation fence is received.
        }
    }

    static void Await(Func<bool> condition)
    {
        Check(SpinWait.SpinUntil(condition, 8000), "worker did not settle");
    }

    static void WindowsPipe(string[] rows, bool accent)
    {
        string path = Path.GetFullPath(accent ? "accent" : "standard");
        string pin = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(Path.Combine(path, "StoryWorker.exe"))));
        if (accent)
        {
            using var bad = new StoryWorker();
            Check(bad.StartAccent(path, new string('0', 64)), "bad seal launch");
            Await(() => bad.Error != "" || bad.Ready);
            Check(bad.Error == "checksum" && !bad.Ready, "seal bypassed");
        }
        using var worker = new StoryWorker();
        Check(accent ? worker.StartAccent(path, pin) : worker.Start(path, pin), "launch");
        for (int i = 0; i < rows.Length; ++i)
        {
            Await(() => worker.Ready || worker.Error != "");
            Check(worker.Ready, "startup or recovery: " + worker.Error);
            var row = rows[i].Split('\t');
            int job = worker.Submit(Instructions(row), row[2], int.Parse(row[0]), row[4] == "timeout" ? 100 : 5000);
            Check(job == i + 1, "submit");
            string error = accent && row[0] == "1" && row[3] == "-" ? "invalid" : "";
            if (row[4] == "cancel")
            {
                Thread.Sleep(20);
                Check(worker.CancelJob(job), "cancel");
                error = "cancelled";
            }
            if (row[4] == "timeout") error = "timeout";
            StoryWorker.Reply reply = null;
            Await(() => (reply = worker.PollJob(job)) != null);
            string wanted = error == "" ? "{\"choice\":" + row[0] + "}" : "";
            Check(reply.Job == job && reply.Error == error && reply.Wire == wanted,
                  "job " + job + " returned " + reply.Error);
        }
    }

    static void Main(string[] args)
    {
        if (args.Length == 1 && int.TryParse(args[0], out _)) { Fixture(); return; }
        var rows = File.ReadAllLines("vectors.tsv");
        Check(LocalStoryWire.AccentInstructions == Expected, "instruction bytes");
        Check(LocalStoryWire.Accent(StoryAdvisor.Instructions, "") == "", "empty prompt");
        string tooLong = rows[0].Split('\t')[2].PadRight(4097);
        Check(LocalStoryWire.Accent(StoryAdvisor.Instructions, tooLong) == "", "oversized prompt");
        foreach (string line in rows)
        {
            var row = line.Split('\t');
            string result = LocalStoryWire.Accent(Instructions(row), row[2]);
            Check(result == (row[3] == "-" ? "" : row[3]), "projection");
        }
        using (var worker = new StoryWorker())
        {
            Check(!worker.StartAccent("relative"), "relative directory");
            Check(worker.StartProvider((instructions, text, count, budget, stop) =>
                instructions == "custom" && text == "raw" && count == 1 && !stop()
                    ? "{\"choice\":0}" : ""), "provider launch");
            Await(() => worker.Ready);
            Check(worker.Submit("custom", "raw", 0) == 0, "zero candidates");
            Check(worker.Submit(StoryAdvisor.Instructions, tooLong, 1) == 0, "oversized submission");
            int job = worker.Submit("custom", "raw", 1);
            StoryWorker.Reply reply = null;
            Await(() => (reply = worker.PollJob(job)) != null);
            Check(reply.Wire == "{\"choice\":0}" && reply.Error == "", "provider changed");
        }
        bool windows = OperatingSystem.IsWindows();
        if (windows) { WindowsPipe(rows, true); WindowsPipe(rows, false); }
        Console.WriteLine("ACCENT PASS " + rows.Length + " pipe=" + (windows ? "1" : "0"));
    }
}
