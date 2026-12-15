using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using LSM.GameAI;

class StoryWorkerChecks
{
    static readonly Stopwatch Clock = Stopwatch.StartNew();
    static long Now => Clock.ElapsedMilliseconds;
    static long Us => Clock.ElapsedTicks * 1000000 / Stopwatch.Frequency;
    static int _checks;
    static long _peak;

    static void Check(bool condition, string message)
    {
        if (!condition) throw new Exception(message);
        _checks++;
    }

    static void Record(params object[] values) => Console.WriteLine("STAGE\t" + string.Join("\t", values));

    static void Wait(StoryWorker worker, int ms = 18000)
    {
        long end = Now + ms;
        while (!worker.Ready && worker.Error == "" && Now < end) Thread.Sleep(1);
        Check(worker.Ready, "Worker not ready: " + worker.Error);
    }

    static StoryWorker.Reply Response(StoryWorker worker, int job)
    {
        long end = Now + 6500;
        while (Now < end)
        {
            long start = Us;
            var reply = worker.Poll();
            _peak = Math.Max(_peak, Us - start);
            if (reply != null)
            {
                Check(reply.Job == job && !worker.Busy && worker.Poll() == null, "job mismatch or replay");
                return reply;
            }
            Thread.Sleep(1);
        }
        throw new Exception("Reply timeout");
    }

    static void BadStart(string directory, string seal, string reason)
    {
        using (var worker = new StoryWorker())
        {
            Check(worker.Start(directory, seal), "missing start");
            long end = Now + 3000;
            while (worker.Error == "" && Now < end) Thread.Sleep(1);
            Check(worker.Error == reason && !worker.Ready, "startup error " + worker.Error);
        }
    }

    static void Providers()
    {
        int host = Thread.CurrentThread.ManagedThreadId;
        using (var worker = new StoryWorker())
        {
            Check(worker.StartProvider((instructions, prompt, count, ms, stopped) =>
            {
                if (host == Thread.CurrentThread.ManagedThreadId) return "wrong-thread";
                if (prompt == "throw") throw new InvalidOperationException();
                if (prompt == "delay") while (!stopped()) Thread.Sleep(1);
                if (prompt == "empty") return "";
                return prompt == "delay" ? "{\"choice\":1}" : prompt;
            }), "start provider");
            Wait(worker);
            Check(worker.Submit("role", "bad\nline", 1) == 0 &&
                  worker.Submit("role", new string('s', 4097), 1) == 0 &&
                  worker.Submit("role", "x", 9) == 0 && worker.Submit("role", "", 1) == 0,
                  "bounds");
            foreach (string bad in new[] { "empty", "{}", "{\"choice\":3}", "{\"choice\":true}",
                      "{\"choice\":0,\"choice\":1}", "{\"choice\":1}x", new string('X', 65) })
            {
                var reply = Response(worker, worker.Submit("role", bad, 2));
                Check(reply.Error == "invalid" && reply.Wire == "", "accepted invalid choice");
            }
            Check(Response(worker, worker.Submit("role", "throw", 1)).Error == "provider", "provider error");
            int job = worker.Submit("role", "delay", 1, 20);
            Check(Response(worker, job).Error == "timeout", "deadline ignored");
            Wait(worker, 1000);
            job = worker.Submit("role", "delay", 1);
            Thread.Sleep(10);
            worker.Cancel();
            Wait(worker, 1000);
            Check(!worker.Busy && worker.Poll() == null, "stale callback");
            int next = worker.Submit("role", "{\"choice\":2}", 2);
            Check(next > job && Response(worker, next).Wire == "{\"choice\":2}", "provider recovery");
            job = worker.Submit("role", "{\"choice\":1}", 1, 15);
            Thread.Sleep(30);
            Check(Response(worker, job).Error == "timeout", "late polling accepted");
        }
    }

    static void Cases(StoryWorker worker)
    {
        foreach (string line in File.ReadAllLines("cases.tsv"))
        {
            string[] f = line.Split('\t');
            var gestures = f[0] == "multi" ? new[] { "index_raise", "small_nod" } : new[] { "index_raise" };
            var advisor = new StoryAdvisor("world", "private_save", "private_actor", gestures, false, new[] { f[5] });
            if (f[6] == "1")
            {
                Check(advisor.Update(0, "shop", "first_visit", "welcome", "warm"), "previous frame");
                var old = advisor.Request(0);
                // Fixture only. Seed a previously confirmed movement through public host calls.
                Check(advisor.Resolve(old, 1, "{\"choice\":1}", true) == "index_raise" &&
                      advisor.Report(old, 2, true), "previous receipt");
            }
            Check(advisor.Update(25002, f[1], f[2], f[3], f[4]), "current frame");
            var ticket = advisor.Request(25002, 6000);
            Check(ticket != null && !ticket.Prompt.Contains("private_"), "ticket");
            long start = Us;
            int job = worker.Submit(StoryAdvisor.Instructions, ticket.Prompt, ticket.Choices.Length);
            long submit = Us - start;
            Check(job > 0 && worker.Busy && worker.Submit("role", "busy", 1) == 0, "queue");
            var result = Response(worker, job);
            Check(result.Error == "" && result.Wire.Length == 12, "bad reply: " + result.Error);
            int choice = result.Wire[10] - '0';
            string allowed = advisor.Resolve(ticket, 25002 + result.ElapsedMs, result.Wire, true);
            Check(allowed == (choice == 0 ? "" : gestures[choice - 1]), "resolution");
            using (var hash = SHA256.Create())
            {
                var bytes = Encoding.UTF8.GetBytes(StoryAdvisor.Instructions + "\n" + ticket.Prompt);
                string sha = BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
                Record("case", f[0], choice, result.ElapsedMs, submit, sha);
            }
        }
    }

    static void Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        string directory = args[0];
        BadStart(Path.Combine(directory, "missing"), "", "missing");
        BadStart(directory, new string('0', 64), "checksum");
        Providers();
        using (var worker = new StoryWorker())
        {
            long start = Us;
            Check(worker.Start(directory), "warmup");
            Thread.Sleep(50);
            start = Us;
            worker.Close();
            Record("metric", "close_loading_us", Us - start);
            Check(!worker.Ready && !worker.Busy && !worker.Start(directory), "closed");
        }
        using (var worker = new StoryWorker())
        {
            long start = Us;
            Check(worker.Start(directory), "start");
            Record("metric", "start_us", Us - start);
            Wait(worker);
            Record("metric", "load_us", Us - start);
            var child = (Process)typeof(StoryWorker).GetField("_process",
                System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).GetValue(worker);
            Check(child.StandardInput.Encoding.CodePage == 20127 &&
                child.StandardInput.Encoding.GetPreamble().Length == 0, "ASCII pipe without BOM");
            Cases(worker);
            int job = worker.Submit("role", new string('a', 3000), 1);
            Thread.Sleep(15);
            start = Us;
            worker.Cancel();
            Record("metric", "cancel_us", Us - start);
            Wait(worker, 1000);
            Record("metric", "cancel_ready_us", Us - start);
            Check(job > 0 && worker.Poll() == null, "canceled result");
            job = worker.Submit("role", new string('a', 3000), 1, 10);
            Check(Response(worker, job).Error == "timeout", "native deadline");
            Wait(worker, 1000);
            job = worker.Submit("role", "test", 1);
            Check(Response(worker, job).Error == "", "post-cancel recovery");
            Check(worker.Submit("role", new string('a', 3000), 1) > 0, "last submit");
            Thread.Sleep(15);
            start = Us;
            worker.Close();
            Record("metric", "close_running_us", Us - start);
            Check(!worker.Ready && !worker.Busy && worker.Poll() == null, "closing");
        }
        Record("metric", "peak_poll_us", _peak);
        Record("done", _checks);
    }
}
