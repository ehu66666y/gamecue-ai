using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using GameCueSamples;
using LSM.GameAI.Cooperation;

// Only the separately compiled GatedStartup copy sees these pause points.
sealed class Gate
{
    public static Gate Next;
    public readonly ManualResetEventSlim Paused = new ManualResetEventSlim();
    public readonly ManualResetEventSlim Release = new ManualResetEventSlim();
    public readonly ManualResetEventSlim Done = new ManualResetEventSlim();
    readonly string at;
    public int BuildThread, ReadThread, Lines;
    public SpeechHead Built;
    public bool TimedOut;
    public Action Reenter;

    public Gate(string at = "") { this.at = at; }

    public void Line()
    {
        ReadThread = Thread.CurrentThread.ManagedThreadId;
        if (++Lines != 1) return;
        Reenter?.Invoke();
        Pause("line");
    }

    public void Pause(string point)
    {
        if (point != at) return;
        Paused.Set();
        if (!Release.Wait(15000)) TimedOut = true;
    }
}

static class StartupChecks
{
    static void Check(bool ok, string what)
    {
        if (!ok) throw new InvalidOperationException(what);
    }

    static SpeechHead Take(ReaderStartup loader, out Exception error, out int misses,
                           out long takeTicks, out long maxPollTicks)
    {
        long limit = Stopwatch.GetTimestamp() + 15 * Stopwatch.Frequency;
        misses = 0;
        maxPollTicks = 0;
        while (true)
        {
            long mark = Stopwatch.GetTimestamp();
            bool taken = loader.TryTake(out var head, out error);
            takeTicks = Stopwatch.GetTimestamp() - mark;
            maxPollTicks = Math.Max(maxPollTicks, takeTicks);
            if (taken) return head;
            Check(Stopwatch.GetTimestamp() < limit, "Timed out waiting for a result");
            ++misses;
            Thread.Sleep(1); // Console measurement only. In a game poll once on Update.
        }
    }

    // One fresh process per mode. The clock starts with private bytes already in memory.
    static void Measure(byte[] bytes, string mode)
    {
        var loader = new ReaderStartup();
        SpeechHead model = null;
        int misses = 0;
        long takeTicks = 0, maxPollTicks = 0;
        long start = Stopwatch.GetTimestamp();
        if (mode == "direct") model = new SpeechHead(bytes);
        else loader.Begin(bytes, blocking: mode == "blocking");
        long submitted = Stopwatch.GetTimestamp();
        if (mode != "direct")
        {
            model = Take(loader, out var error, out misses, out takeTicks, out maxPollTicks);
            if (error != null) throw error;
        }
        long ready = Stopwatch.GetTimestamp();
        var desk = new LabelDesk();
        var port = desk.Connect(model);
        long connected = Stopwatch.GetTimestamp();
        var view = port.Ask("Label the spool.", 1);
        long answered = Stopwatch.GetTimestamp();
        Check(view == port.Pending && view.Route == "preview" && view.TargetId == "spool" &&
              view.Verb == "label" && !desk.Tagged("spool"), "Unexpected first preview or side effect");
        Check(!loader.HasRequest && !loader.TryTake(out _, out _), "Result was not single use");
        Check(mode != "blocking" || misses == 0, "Blocking load returned early");
        port.Stop();
        Console.WriteLine($"COLD\t{mode}\t{Stopwatch.Frequency}\t{submitted - start}\t{ready - start}" +
                          $"\t{connected - ready}\t{answered - connected}\t{takeTicks}\t{maxPollTicks}" +
                          $"\t{misses}\t{view.Route}\t{view.Verb}\t{view.TargetId}");
    }

    static void Interleave(string name, byte[] oldBytes, byte[] replacement, string at, bool sync)
    {
        int owner = Thread.CurrentThread.ManagedThreadId;
        var loader = new GatedStartup();
        var old = Gate.Next = new Gate(at);
        loader.Begin(oldBytes);
        var fresh = Gate.Next = new Gate();
        try
        {
            Check(old.Paused.Wait(10000), "No pause in " + name);
            Check(old.BuildThread != owner && old.BuildThread != 0, "Construction on owner");
            Check(loader.HasRequest && !loader.TryTake(out var pending, out var error) &&
                  pending == null && error == null, "Partial result escaped");
            if (replacement == null)
            {
                loader.Cancel();
                loader.Cancel();
                Check(!loader.HasRequest, "Cancel did not detach immediately");
            }
            else
            {
                loader.Begin(replacement, blocking: sync);
                Check(fresh.Done.Wait(10000) && fresh.Lines == 15 && fresh.Built != null &&
                      fresh.ReadThread == fresh.BuildThread && (fresh.BuildThread == owner) == sync,
                      "Replacement did not finish on the expected thread");
            }
        }
        finally { old.Release.Set(); }

        Check(old.Done.Wait(10000) && !old.TimedOut, "Stale worker failed to stop");
        Check(old.Lines == (at == "line" ? 1 : old.Built == null ? 0 : 15), "Unexpected cancellation boundary");
        Check(old.Lines == 0 || old.BuildThread == old.ReadThread, "Worker hopped threads");
        if (replacement != null)
            Check(loader.TryTake(out var latest, out var failure) && latest == fresh.Built &&
                  failure == null && latest != old.Built, "Stale result won");
        Check(!loader.HasRequest && !loader.TryTake(out _, out _), "Late result became visible");
        Console.WriteLine($"RACE\t{name}\t{owner}\t{old.BuildThread}\t{old.ReadThread}\t{old.Lines}" +
                          $"\t{fresh.BuildThread}\t{fresh.ReadThread}\t{fresh.Lines}");
    }

    static void Lifecycle(byte[] bytes)
    {
        var bad = (byte[])bytes.Clone();
        bad[bad.Length - 1] ^= 1;
        var loader = new ReaderStartup();
        Check(!loader.HasRequest && !loader.TryTake(out _, out _), "Not idle");
        loader.Begin((byte[])bytes.Clone());
        loader.Cancel();
        Check(!loader.TryTake(out _, out _), "Cancelled request leaked");
        loader.Begin(bad);
        Check(Take(loader, out var error, out _, out _, out _) == null && error is InvalidDataException,
              "Bad checksum did not surface on the owner");
        Check(!loader.TryTake(out _, out _), "Repeated error");
        loader.Begin((byte[])bytes.Clone(), blocking: true);
        Check(loader.HasRequest && loader.TryTake(out var first, out error) && first != null &&
              error == null, "Retry after error failed");
        loader.Begin((byte[])bytes.Clone(), blocking: true);
        loader.Cancel();
        Check(!loader.HasRequest && !loader.TryTake(out _, out _), "Completed cancellation leaked");
        loader.Begin((byte[])bytes.Clone(), blocking: true);
        try { loader.Begin(null); throw new Exception("Null accepted"); }
        catch (ArgumentNullException) { }
        Check(!loader.HasRequest, "Invalid replacement left the previous model accessible");
        Console.WriteLine("PASS\tcancel_corrupt_retry");

        // Force a nested Begin on the owner stack before the outer blocking call can return.
        var nested = new GatedStartup();
        var outer = Gate.Next = new Gate();
        var inner = new Gate();
        outer.Reenter = () => {
            Gate.Next = inner;
            nested.Begin((byte[])bytes.Clone(), blocking: true);
        };
        nested.Begin((byte[])bytes.Clone(), blocking: true);
        Check(outer.Lines == 1 && inner.Lines == 15 && nested.TryTake(out var winning, out error) &&
              winning == inner.Built && winning != outer.Built && error == null && !nested.HasRequest,
              "Nested request lost to the outer call");
        Console.WriteLine("PASS\tblocking_reentry");

        Interleave("cancel_during_warm", bytes, null, "line", false);
        Interleave("reload_during_warm", bytes, (byte[])bytes.Clone(), "line", false);
        Interleave("late_success", bytes, (byte[])bytes.Clone(), "publish", true);
        Interleave("late_failure", bad, (byte[])bytes.Clone(), "publish", true);
    }

    static void Main(string[] args)
    {
        if (args[0] == "version")
        {
            Console.WriteLine(FileVersionInfo.GetVersionInfo(args[1]).ProductVersion);
            return;
        }
        var bytes = File.ReadAllBytes("GameCueLab.bytes");
        if (args[0] == "lifecycle") Lifecycle(bytes);
        else Measure(bytes, args[0]);
    }
}
