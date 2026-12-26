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

    const string Delivery = "GCVM1\nQuiet-2.0\t-\nRest\t?\nquick\t+\n";
    const string Soft = " The speaker sounds subdued and gentle.";
    const string Loud = " The speaker sounds emphatic and lively.";
    static string Pin(string source) => Convert.ToHexString(SHA256.HashData(
        Encoding.UTF8.GetBytes(source))).ToLowerInvariant();

    const string Context = "GCVM2\no:alert\t+\no:grief\t-\no:wind\t?\np:deal\t+\np:funeral\t-\nt:bold\t++\nt:bright\t+\nt:calm\t-\nt:plain\t?\nt:subdued\t--\n";
    const string ContextSystem = "Consider what just happened, the stakes, and the speaker's tone. " +
                                 "Is this a moment for emphasis? Answer only Yes or No.";

    const string Change = "GCVM3\t30\t60\no:alert\t+\t80\no:ash\t?\t-30\no:dust\t?\t0\no:fade\t?\t-29\no:faint\t?\t-61\no:fire\t?\t30\no:flame\t?\t65\no:grief\t-\t-100\no:peak\t+\t2000\np:after\t?\t-45\np:before\t?\t0\np:call\t+\t60\np:loss\t-\t-80\nt:bold\t++\t110\nt:cool\t-\t-16\nt:dull\t--\t-50\nt:plain\t?\t0\n";

    static void CheckChange(string[] rows)
    {
        var table = LocalStoryWire.ReadDelivery(Change, Pin(Change));
        Check(table != null && table[":shift"] == 30 && table[":seconds"] == 60 &&
            table[":t:dull"] == -50 && table["t:dull"] == -2, "change map");
        foreach (string line in rows)
        {
            var row = line.Split('\t');
            string result = LocalStoryWire.Accent(Instructions(row), row[2], table);
            Check(result == row[3], "change projection: " + result + " expected " + row[3] + " " + row[2]);
        }
        foreach (var bad in new[] {
            "GCVM3\t0\t60\nt:x\t+\t1\n",
            "GCVM3\t30\t0\nt:x\t?\t0\n",
            "GCVM3\t30\t301\nt:x\t?\t0\n",
            "GCVM3\t4001\t1\nt:x\t?\t0\n",
            "GCVM3\t30\t1\t2\nt:x\t?\t0\n",
            "GCVM3\t1\t1\nt:x\t?\n",
            "GCVM2\nt:x\t?\t0\n",
            "GCVM3\t1\t1\nt:x\t?\t-0\n",
            "GCVM3\t1\t1\nt:x\t?\t0.0\n",
            "GCVM3\t1\t1\nt:x\t?\t+1\n",
            "GCVM3\t1\t1\nt:x\t?\t010\n",
            "GCVM3\t1\t1\nt:x\t?\t-2001\n",
            "GCVM3\t1\t1\nt:x\t?\t2001\n",
            "GCVM3\t1\t1\nt:x\t?\t1\t-\n",
            "GCVM3\t1\t1\nt:x\t?\t1 \n",
            "GCVM3\t1\t1\nt:x\t?\t-\n",
            "GCVM3\t1\t1\nt:x\t?\thello\n"
        }) Check(LocalStoryWire.ReadDelivery(bad, Pin(bad)) == null, "bad change table");
        Check(LocalStoryWire.ReadDelivery(Change.Replace("-61", "-62"), Pin(Change)) == null, "change pin");
    }

    static void CheckContext(string[] rows)
    {
        var table = LocalStoryWire.ReadDelivery(Context, Pin(Context));
        Check(table != null && table.Count == 11 && table["t:subdued"] == -2, "context map");
        Check(LocalStoryWire.ContextInstructions == ContextSystem, "context system");
        foreach (string line in rows)
        {
            var row = line.Split('\t');
            string result = LocalStoryWire.Accent(Instructions(row), row[2], table);
            Check(result == (row[3] == "-" ? "" : row[3]), "context projection: " + row[2]);
        }
        foreach (string bad in new[] { "A\t+", "o:\t?", "x:door\t?", "p:a:b\t?", "o:first\t--",
                         "p:other\t++", "t:x\t+++", "t:z\t-\np:a\t+", "p:x\t?\np:x\t+", "o:人\t?" })
        {
            string text = "GCVM2\n" + bad + "\n";
            Check(LocalStoryWire.ReadDelivery(text, Pin(text)) == null, "invalid context table");
        }
        Check(LocalStoryWire.ReadDelivery(Context.Replace("alert", "alarm"), Pin(Context)) == null, "changed map");
    }

    static void CheckDelivery(string[] row)
    {
        var cues = LocalStoryWire.ReadDelivery(Delivery, Pin(Delivery));
        Check(cues != null && cues.Count == 3 && cues["Quiet-2.0"] == -1 && cues["Rest"] == 0 &&
              cues["quick"] == 1, "mapped tone");
        foreach (string cue in new[] { "Rest", "quick", "Quick", "Quiet-2.0" })
        {
            var prompt = row[2].Replace("Quiet-2.0", cue);
            string projected = row[3].Replace("Quiet-2.0", cue);
            string suffix = cue == "quick" ? Loud : cue == "Quiet-2.0" ? Soft : "";
            Check(LocalStoryWire.Accent(Instructions(row), prompt, cues) == projected + suffix, "hint " + cue);
            Check(LocalStoryWire.Accent("custom", prompt, cues) == "", "provider scope");
        }
        foreach (string text in new[] {
            "GCVM0\nA\t-\n", "GCVM1\n", "GCVM1\nA\t+", "GCVM1\nA\t+\nA\t-\n", "GCVM1\nB\t?\nA\t+\n",
            "GCVM1\n中文\t+\n", "GCVM1\n\t?\n", "GCVM1\nA\t1\n", "GCVM1\nA\t+\tcmd\n",
            "GCVM1\nA\t+\n\n", "GCVM1\nA\t+\r\n", "GCVM1\n../X\t-\n",
            "GCVM1\n" + new string('a', 33) + "\t+\n"
        }) Check(LocalStoryWire.ReadDelivery(text, Pin(text)) == null, "invalid map accepted");
        var b = new StringBuilder("GCVM1\n");
        for (int i = 0; i < 4096; ++i) b.Append($"K{i:D4}\t+\n");
        string maximum = b.ToString();
        Check(LocalStoryWire.ReadDelivery(maximum, Pin(maximum))?.Count == 4096, "max length");
        string oversized = maximum + "K4096\t?\n";
        Check(LocalStoryWire.ReadDelivery(oversized, Pin(oversized)) == null, "entry bound");
        Check(LocalStoryWire.ReadDelivery(Delivery, Pin(Delivery).ToUpperInvariant()) == null, "pin case");
        Check(LocalStoryWire.ReadDelivery(Delivery.Replace("\t-", "\t+"), Pin(Delivery)) == null, "tamper");
    }

    static void Fixture()
    {
        string folder = AppContext.BaseDirectory;
        string mode = new DirectoryInfo(folder).Name;
        bool accent = mode == "accent" || mode == "directed" || mode == "context" || mode == "change";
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
            Check(fields[3] == (project ? (mode == "context" || mode == "change" ? ContextSystem : Expected) : Instructions(row)), "instructions");
            string payload = project ? row[3] : row[2];
            if (project && mode == "directed" && payload.EndsWith(" Tone: Quiet-2.0.", StringComparison.Ordinal))
                payload += Soft;
            Check(fields[4] == payload, "payload " + mode + " " + job);
            if (row[4] == "vote") Console.WriteLine(job + "\t{\"choice\":" + row[0] + "}");
            // Hold timeout/cancel jobs until the original cancellation fence is received.
        }
    }

    static void Await(Func<bool> condition)
    {
        Check(SpinWait.SpinUntil(condition, 8000), "worker did not settle");
    }

    static void WindowsPipe(string[] rows, bool accent, bool directed = false, bool context = false, bool change = false)
    {
        string map = change ? Change : context ? Context : Delivery;
        string path = Path.GetFullPath(change ? "change" : context ? "context" : directed ? "directed" : accent ? "accent" : "standard");
        string pin = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(Path.Combine(path, "StoryWorker.exe"))));
        if (accent)
        {
            using var bad = new StoryWorker();
            Check(bad.StartAccent(path, new string('0', 64)), "bad seal launch");
            Await(() => bad.Error != "" || bad.Ready);
            Check(bad.Error == "checksum" && !bad.Ready, "seal bypassed");
        }
        using var worker = new StoryWorker();
        Check(!worker.StartDirected(path, pin, Delivery, new string('0', 64)), "delivery pin accepted");
        Check(directed ? worker.StartDirected(path, pin, map, Pin(map)) :
              accent ? worker.StartAccent(path, pin) : worker.Start(path, pin), "launch");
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
        var context = File.ReadAllLines("context.tsv");
        CheckContext(context);
        var change = File.ReadAllLines("change.tsv");
        CheckChange(change);
        CheckDelivery(rows[0].Split('\t'));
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
        if (windows) { WindowsPipe(rows, true); WindowsPipe(rows, false); WindowsPipe(rows, true, true);
                       WindowsPipe(context, true, true, true);
                       WindowsPipe(change, true, true, change: true); }
        Console.WriteLine("ACCENT PASS " + rows.Length + " pipe=" + (windows ? "1" : "0"));
    }
}
