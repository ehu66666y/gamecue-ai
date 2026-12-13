using System;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    public sealed class GameAIClient
    {
        private readonly InferenceSlot _generation;
        private readonly InferenceSlot _matching;
        private readonly GameProfile _profile;
        private int _busy;

        public DeploymentTier Tier { get; }

        // A tier is a ceiling. Auto uses only providers explicitly registered by the host.
        public GameAIClient(IGameModel model = null, GameProfile profile = null, IntentMatcher intents = null,
            DeploymentTier tier = DeploymentTier.Auto)
        {
            if (tier < DeploymentTier.Auto || tier > DeploymentTier.Generate)
                throw new ArgumentOutOfRangeException(nameof(tier));
            _profile = profile ?? GameProfile.Pocket;
            if ((tier == DeploymentTier.Auto || tier == DeploymentTier.Generate) && model != null)
                _generation = new InferenceSlot(model, null, _profile);
            if (tier != DeploymentTier.Offline && intents != null)
                _matching = new InferenceSlot(null, intents, _profile);
            Tier = _generation != null ? DeploymentTier.Generate :
                _matching != null ? DeploymentTier.Intent : DeploymentTier.Offline;
        }

        public Task<GameReply> RunAsync(GameCue cue, CancellationToken cancellationToken = default)
            => RunWithTierAsync(cue, DeploymentTier.Auto, cancellationToken);

        // A per-event cap can restrict the configured deployment, never activate extra providers.
        public async Task<GameReply> RunWithTierAsync(GameCue cue, DeploymentTier tier,
            CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (tier < DeploymentTier.Auto || tier > DeploymentTier.Generate)
                throw new ArgumentOutOfRangeException(nameof(tier));
            if (cue == null) throw new ArgumentNullException(nameof(cue));
            cue.Validate();
            var clock = Stopwatch.StartNew();

            GameReply Fallback(ReplyReason reason) =>
                new GameReply(cue, cue.fallback, reason, clock.ElapsedMilliseconds);

            bool intent = cue.kind == GameTask.Intent;
            bool generate = !intent && _generation != null &&
                (tier == DeploymentTier.Auto || tier == DeploymentTier.Generate);
            bool match = tier != DeploymentTier.Offline && _matching != null && (intent || (cue.routes != null && cue.routes.Length > 0 &&
                !string.IsNullOrWhiteSpace(cue.input)));
            if (!generate && !match) return Fallback(ReplyReason.Offline);
            if (Interlocked.CompareExchange(ref _busy, 1, 0) != 0) return Fallback(ReplyReason.Busy);
            try
            {
                // Keep one immutable event across both attempts, including its reviewed responses.
                cue = cue.Copy();
                ReplyReason? failure = null;
                if (generate)
                {
                    // Reserve a quarter of one total deadline for retrieval when it can help.
                    int window = match ? Math.Max(1, _profile.TimeoutMs * 3 / 4) : _profile.TimeoutMs;
                    var answer = await _generation.AttemptAsync(cue, window, cancellationToken);
                    cancellationToken.ThrowIfCancellationRequested();
                    if (answer.Reason == ReplyReason.Ok)
                        return new GameReply(cue, answer.Value, ReplyReason.Ok, clock.ElapsedMilliseconds, "generate");
                    if (!match) return Fallback(answer.Reason);
                    failure = answer.Reason;
                }

                GameCue query = cue;
                if (!intent)
                {
                    var options = new GameOption[cue.routes.Length];
                    for (int i = 0; i < options.Length; i++)
                        options[i] = new GameOption { id = cue.routes[i].id, label = cue.routes[i].label };
                    query = new GameCue { kind = GameTask.Intent, input = cue.input, options = options };
                }
                long left = _profile.TimeoutMs - clock.ElapsedMilliseconds;
                if (left <= 0) return new GameReply(cue, cue.fallback, ReplyReason.Timeout,
                    clock.ElapsedMilliseconds, generationFailure: failure);
                var result = await _matching.AttemptAsync(query, (int)left, cancellationToken);
                cancellationToken.ThrowIfCancellationRequested();
                if (result.Reason != ReplyReason.Ok)
                    return new GameReply(cue, cue.fallback, result.Reason, clock.ElapsedMilliseconds,
                        generationFailure: failure);
                if (intent)
                    return new GameReply(cue, result.Value, ReplyReason.Ok, clock.ElapsedMilliseconds, "intent");
                foreach (var route in cue.routes)
                    if (route.id == result.Value)
                        return new GameReply(cue, route.text, ReplyReason.Ok, clock.ElapsedMilliseconds,
                            "intent", route.id, failure);
                return Fallback(ReplyReason.InvalidOutput);
            }
            finally { Volatile.Write(ref _busy, 0); }
        }
    }

    // Slots are separate so a timed-out generator cannot prevent a short embedding lookup.
    internal sealed class InferenceSlot
    {
        private readonly IGameModel _model;
        private readonly IntentMatcher _intents;
        private readonly GameProfile _profile;
        private int _busy;

        internal InferenceSlot(IGameModel model, IntentMatcher intents, GameProfile profile)
        {
            _model = model;
            _intents = intents;
            _profile = profile;
        }

        internal async Task<(string Value, ReplyReason Reason)> AttemptAsync(
            GameCue cue, int timeoutMs, CancellationToken cancellationToken)
        {
            if (Interlocked.CompareExchange(ref _busy, 1, 0) != 0) return (null, ReplyReason.Busy);
            var clock = Stopwatch.StartNew();
            bool intent = _intents != null;
            Task<string> work = null;
            CancellationTokenSource budget = null;
            try
            {
                var prompt = intent ? null : Prompts.Build(cue, _profile);
                int length = intent ? IntentMatcher.InputLength(cue) : prompt.System.Length + prompt.User.Length;
                if (length > _profile.MaxPromptChars)
                    return (null, ReplyReason.PromptTooLong);

                budget = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
                var expired = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
                budget.CancelAfter(timeoutMs);
                work = intent ? _intents.SelectAsync(cue, budget.Token) : InvokeAsync(prompt, budget.Token);
                using (budget.Token.Register(() => expired.TrySetResult(true)))
                {
                    await Task.WhenAny(work, expired.Task).ConfigureAwait(false);
                }
                cancellationToken.ThrowIfCancellationRequested();
                if (budget.IsCancellationRequested || clock.ElapsedMilliseconds >= timeoutMs)
                    return (null, ReplyReason.Timeout);

                string value = (await work.ConfigureAwait(false))?.Trim();
                cancellationToken.ThrowIfCancellationRequested();
                if (intent && value == null) return (null, ReplyReason.LowConfidence);
                if (!Prompts.Accept(cue, value, _profile))
                    return (null, ReplyReason.InvalidOutput);
                return (value, ReplyReason.Ok);
            }
            catch (Exception ex) when (!(ex is OutOfMemoryException))
            {
                cancellationToken.ThrowIfCancellationRequested();
                return (null, budget != null && budget.IsCancellationRequested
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
