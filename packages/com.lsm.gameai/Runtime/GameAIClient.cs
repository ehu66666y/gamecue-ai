using System;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    public sealed class GameAIClient
    {
        private readonly IGameModel _model;
        private readonly IntentMatcher _intents;
        private readonly GameProfile _profile;
        private int _busy;

        // Share one client per inference session. No history, disk writes or network by default.
        public GameAIClient(IGameModel model = null, GameProfile profile = null, IntentMatcher intents = null)
        {
            _model = model;
            _intents = intents;
            _profile = profile ?? GameProfile.Pocket;
        }

        public async Task<GameReply> RunAsync(GameCue cue, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (cue == null) throw new ArgumentNullException(nameof(cue));
            cue.Validate();
            var clock = Stopwatch.StartNew();

            GameReply Fallback(ReplyReason reason) =>
                new GameReply(cue, cue.fallback, reason, clock.ElapsedMilliseconds);

            bool intent = cue.kind == GameTask.Intent;
            if (intent ? _intents == null : _model == null) return Fallback(ReplyReason.Offline);
            if (Interlocked.CompareExchange(ref _busy, 1, 0) != 0) return Fallback(ReplyReason.Busy);

            Task<string> work = null;
            CancellationTokenSource budget = null;
            try
            {
                // Freeze the option whitelist and fallback before yielding to the engine.
                cue = cue.Copy();
                var prompt = intent ? null : Prompts.Build(cue, _profile);
                int length = intent ? IntentMatcher.InputLength(cue) : prompt.System.Length + prompt.User.Length;
                if (length > _profile.MaxPromptChars)
                    return Fallback(ReplyReason.PromptTooLong);

                budget = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
                var expired = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
                budget.CancelAfter(_profile.TimeoutMs);
                work = intent ? _intents.SelectAsync(cue, budget.Token) : InvokeAsync(prompt, budget.Token);
                using (budget.Token.Register(() => expired.TrySetResult(true)))
                {
                    await Task.WhenAny(work, expired.Task).ConfigureAwait(false);
                }
                cancellationToken.ThrowIfCancellationRequested();
                if (budget.IsCancellationRequested || clock.ElapsedMilliseconds >= _profile.TimeoutMs)
                    return Fallback(ReplyReason.Timeout);

                string value = (await work.ConfigureAwait(false))?.Trim();
                cancellationToken.ThrowIfCancellationRequested();
                if (intent && value == null) return Fallback(ReplyReason.LowConfidence);
                if (!Prompts.Accept(cue, value, _profile))
                    return Fallback(ReplyReason.InvalidOutput);
                return new GameReply(cue, value, ReplyReason.Ok, clock.ElapsedMilliseconds);
            }
            catch (Exception ex) when (!(ex is OutOfMemoryException))
            {
                cancellationToken.ThrowIfCancellationRequested();
                return Fallback(budget != null && budget.IsCancellationRequested
                    ? ReplyReason.Timeout : ReplyReason.BackendError);
            }
            finally
            {
                if (work != null && !work.IsCompleted)
                {
                    // A native provider may ignore cancellation. Keep its slot until it really exits.
                    _ = DrainAsync(work, budget);
                }
                else
                {
                    if (work != null && work.IsFaulted) _ = work.Exception;
                    budget?.Dispose();
                    Volatile.Write(ref _busy, 0);
                }
            }
        }

        private async Task<string> InvokeAsync(ModelPrompt prompt, CancellationToken token)
        {
            token.ThrowIfCancellationRequested();
            return await _model.GenerateAsync(prompt, token).ConfigureAwait(false);
        }

        private async Task DrainAsync(Task<string> work, CancellationTokenSource budget)
        {
            try { await work.ConfigureAwait(false); }
            catch (Exception ex) when (!(ex is OutOfMemoryException))
            {
                // The caller has left or already received the fallback. Never publish a late reply.
            }
            finally
            {
                budget.Dispose();
                Volatile.Write(ref _busy, 0);
            }
        }
    }
}
