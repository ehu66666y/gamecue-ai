using System;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    public sealed partial class GameAIClient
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
        public Task<GameReply> RunWithTierAsync(GameCue cue, DeploymentTier tier,
            CancellationToken cancellationToken = default)
            => RunCoreAsync(cue, tier, false, cancellationToken);

        public async Task<ControlReply> DecideAsync(ControlRequest request, DeploymentTier tier = DeploymentTier.Auto,
            CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (request == null) throw new ArgumentNullException(nameof(request));
            if (tier < DeploymentTier.Auto || tier > DeploymentTier.Generate)
                throw new ArgumentOutOfRangeException(nameof(tier));
            var cue = request.ToCue();
            var snapshot = request.Copy();
            if (snapshot.ShouldHalt())
                return new ControlReply(snapshot, new GameReply(cue, cue.fallback, ReplyReason.Halted, 0));
            var decision = await RunCoreAsync(cue, tier, true, cancellationToken);
            cancellationToken.ThrowIfCancellationRequested();
            return new ControlReply(snapshot, decision);
        }

        private async Task<GameReply> RunCoreAsync(GameCue cue, DeploymentTier tier, bool control,
            CancellationToken cancellationToken)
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
            bool hasLabels = control || (cue.routes != null && cue.routes.Length > 0);
            bool match = tier != DeploymentTier.Offline && _matching != null &&
                (intent || (hasLabels && !string.IsNullOrWhiteSpace(cue.input)));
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
                if (control)
                    query = new GameCue { kind = GameTask.Intent, input = cue.input, options = cue.options };
                else if (!intent)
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
                if (intent || control)
                    return new GameReply(cue, result.Value, ReplyReason.Ok, clock.ElapsedMilliseconds,
                        "intent", generationFailure: failure);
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
        private readonly ProviderSlot _slot = new ProviderSlot();

        internal InferenceSlot(IGameModel model, IntentMatcher intents, GameProfile profile)
        {
            _model = model;
            _intents = intents;
            _profile = profile;
        }

        internal Task<(string[] Value, ReplyReason Reason)> FindAsync(SearchRequest request, CancellationToken token)
            => _slot.RunAsync(ct => _intents.FindAsync(request, ct), _profile.TimeoutMs, token);

        internal async Task<(string Value, ReplyReason Reason)> AttemptAsync(
            GameCue cue, int timeoutMs, CancellationToken cancellationToken)
        {
            bool intent = _intents != null;
            var prompt = intent ? null : Prompts.Build(cue, _profile);
            int length = intent ? IntentMatcher.InputLength(cue) : prompt.System.Length + prompt.User.Length;
            if (length > _profile.MaxPromptChars)
                return (null, ReplyReason.PromptTooLong);

            var result = await _slot.RunAsync(token => intent ? _intents.SelectAsync(cue, token)
                : _model.GenerateAsync(prompt, token), timeoutMs, cancellationToken).ConfigureAwait(false);
            if (result.Reason != ReplyReason.Ok) return result;
            string value = result.Value?.Trim();
            if (intent && value == null) return (null, ReplyReason.LowConfidence);
            if (!Prompts.Accept(cue, value, _profile)) return (null, ReplyReason.InvalidOutput);
            return (value, ReplyReason.Ok);
        }
    }

    // Media shares the deadline and late-completion rules, never a dialogue slot.
    internal sealed class ProviderSlot
    {
        private int _busy;

        internal async Task<(T Value, ReplyReason Reason)> RunAsync<T>(
            Func<CancellationToken, Task<T>> invoke, int timeoutMs, CancellationToken cancellationToken) where T : class
        {
            if (Interlocked.CompareExchange(ref _busy, 1, 0) != 0) return (null, ReplyReason.Busy);
            var clock = Stopwatch.StartNew();
            Task<T> work = null;
            CancellationTokenSource budget = null;
            try
            {
                budget = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
                var expired = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
                budget.CancelAfter(timeoutMs);
                budget.Token.ThrowIfCancellationRequested();
                work = invoke(budget.Token);
                using (budget.Token.Register(() => expired.TrySetResult(true)))
                {
                    await Task.WhenAny(work, expired.Task).ConfigureAwait(false);
                }
                cancellationToken.ThrowIfCancellationRequested();
                if (budget.IsCancellationRequested || clock.ElapsedMilliseconds >= timeoutMs)
                    return (null, ReplyReason.Timeout);

                T value = await work.ConfigureAwait(false);
                cancellationToken.ThrowIfCancellationRequested();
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

        private async Task DrainAsync(Task work, CancellationTokenSource budget)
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
