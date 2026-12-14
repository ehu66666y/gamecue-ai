using LSM.GameAI.Review;

internal static partial class ReviewCases
{
    private sealed class FakeClock : TimeProvider
    {
        private long _now;
        public override long TimestampFrequency => TimeSpan.TicksPerSecond;
        public override long GetTimestamp() => _now;
        internal void Advance(int seconds) => _now += TimeSpan.FromSeconds(seconds).Ticks;
    }

    private static async Task LimitsAsync()
    {
        var clock = new FakeClock();
        using var model = new FakeModel(_ => Task.FromResult(Preview));
        var broker = new ReviewBroker(Config(("PER_MINUTE", "2"), ("MAX_CALLS", "3")), model, clock);
        var first = Input();
        Task<ReviewReply> Send(ReviewRequest request) => broker.ReviewAsync(request, clock.GetTimestamp(), default);
        Check((await Send(first)).Reason == "ok", "first review");
        Fallback(await Send(first), "replay", "duplicate id");
        Fallback(await Send(Input(o => { o["id"] = first.Id; o["text"] = "new"; })), "replay", "id reused");
        Fallback(await Send(Input()), "replay", "duplicate content, same actor");
        Check((await Send(Input(o => o["actorHash"] = new string('a', 64)))).Reason == "ok", "actor isolation");
        clock.Advance(59);
        Fallback(await Send(Input()), "limit", "rolling minute");
        clock.Advance(1);
        Check((await Send(Input())).Reason == "ok", "expired duplicate");
        clock.Advance(60);
        Fallback(await Send(Input()), "limit", "lifetime attempts");
        Fallback(await Send(first), "replay", "no replay after expiration");
        Fallback(await broker.ReviewAsync(Input(), 0, default), "timeout", "expired before dispatch");
        Check(model.Sent == 3, "budget counts calls");

        var waiting = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
        using var blocked = new FakeModel(_ => waiting.Task);
        var limited = new ReviewBroker(Config(("CONCURRENCY", "2")), blocked, TimeProvider.System);
        var pending = Enumerable.Range(0, 12).Select(i =>
            Review(limited, Input(o => o["revision"] = i))).ToArray();
        Check(blocked.Sent == 2, "concurrency is bounded");
        waiting.SetResult(Preview);
        var all = await Task.WhenAll(pending);
        Check(all.Count(x => x.Reason == "ok") == 2 && all.Count(x => x.Reason == "limit") == 10,
            "no queued calls");
    }

    private static async Task CancellationAsync()
    {
        var config = Config(("BUDGET_MS", "200"), ("MAX_CALLS", "2"));
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var stopped = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var handler = new FakeHandler(async (_, token) =>
        {
            entered.TrySetResult();
            try { await Task.Delay(Timeout.InfiniteTimeSpan, token); }
            finally { stopped.TrySetResult(); }
            return JsonResponse(Envelope(Preview));
        });
        using var chat = new ChatReviewModel(config, handler);
        var broker = new ReviewBroker(config, chat, TimeProvider.System);
        using var cancelled = new CancellationTokenSource();
        cancelled.Cancel();
        static async Task ExpectCancel(Task<ReviewReply> task)
        {
            try { await task.WaitAsync(TimeSpan.FromSeconds(2)); }
            catch (OperationCanceledException) { Check(true, "cancellation"); return; }
            throw new Exception("Cancellation returned advice.");
        }
        for (int i = 0; i < 12; i++) await ExpectCancel(Review(broker, token: cancelled.Token));
        Check(handler.Sent == 0, "rapid pre-cancel skips dispatch");
        var active = Input();
        using var caller = new CancellationTokenSource();
        var inProgress = Review(broker, active, caller.Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(2));
        caller.Cancel();
        await ExpectCancel(inProgress);
        await stopped.Task.WaitAsync(TimeSpan.FromSeconds(2));
        Fallback(await Review(broker, active), "replay", "cancelled attempt not refunded");

        var dormant = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
        using var ignoresCancel = new FakeModel(_ => dormant.Task);
        var slow = new ReviewBroker(config, ignoresCancel, TimeProvider.System);
        var pending = Review(slow, Input(o => o["deadlineMs"] = 60));
        Fallback(await pending.WaitAsync(TimeSpan.FromSeconds(2)), "timeout", "caller deadline");
        Fallback(await Review(slow, Input(o => o["revision"] = 9)), "limit", "late call holds capacity");
        dormant.SetResult(Preview);
        Check(ignoresCancel.Sent == 1, "late output discarded");

        using var timesOut = new FakeModel(async token =>
        {
            await Task.Delay(Timeout.InfiniteTimeSpan, token);
            return Preview;
        });
        var timed = new ReviewBroker(config, timesOut, TimeProvider.System);
        Fallback(await Review(timed).WaitAsync(TimeSpan.FromSeconds(2)), "timeout", "host deadline");
        Check(timesOut.Sent == 1, "deadline dispatched once");

        var clock = new FakeClock();
        using var late = new FakeModel(_ =>
        {
            clock.Advance(1);
            return Task.FromResult(Preview);
        });
        var missed = new ReviewBroker(config, late, clock);
        Fallback(await missed.ReviewAsync(Input(), clock.GetTimestamp(), default),
            "timeout", "elapsed clock vetoes stale success even before timer callback");
        Check(late.Sent == 1, "late provider completed once");
    }
}
