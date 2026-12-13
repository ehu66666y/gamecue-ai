using System;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    public interface IGameModel
    {
        // Initiate work without blocking the calling thread. Return only the final assistant text.
        Task<string> GenerateAsync(ModelPrompt prompt, CancellationToken cancellationToken);
    }

    public sealed class DelegateModel : IGameModel
    {
        private readonly Func<ModelPrompt, CancellationToken, Task<string>> _generate;

        public DelegateModel(Func<ModelPrompt, CancellationToken, Task<string>> generate)
        {
            _generate = generate ?? throw new ArgumentNullException(nameof(generate));
        }

        // Only for native backends that allow calls from a worker thread.
        public static DelegateModel FromBlocking(Func<ModelPrompt, CancellationToken, string> generate)
        {
            if (generate == null) throw new ArgumentNullException(nameof(generate));
            return new DelegateModel((prompt, token) => Task.Run(() => generate(prompt, token), token));
        }

        public Task<string> GenerateAsync(ModelPrompt prompt, CancellationToken cancellationToken)
            => _generate(prompt, cancellationToken);
    }

    public sealed class ModelPrompt
    {
        public string System { get; }
        public string User { get; }
        public int MaxTokens { get; }
        public float Temperature { get; }

        internal ModelPrompt(string system, string user, int maxTokens, float temperature)
        {
            System = system;
            User = user;
            MaxTokens = maxTokens;
            Temperature = temperature;
        }
    }

    public sealed class GameProfile
    {
        public static GameProfile Pocket { get; } = new GameProfile(640, 48, 96, 2500);
        public static GameProfile Standard { get; } = new GameProfile(1600, 96, 192, 4500);
        public static GameProfile Authoring { get; } = new GameProfile(4096, 192, 384, 30000);

        public int MaxPromptChars { get; }
        public int MaxTokens { get; }
        public int MaxReplyChars { get; }
        public int TimeoutMs { get; }

        public GameProfile(int maxPromptChars, int maxTokens, int maxReplyChars, int timeoutMs)
        {
            if (maxPromptChars < 1 || maxPromptChars > 16384)
                throw new ArgumentOutOfRangeException(nameof(maxPromptChars));
            if (maxTokens < 1 || maxTokens > 1024)
                throw new ArgumentOutOfRangeException(nameof(maxTokens));
            if (maxReplyChars < 1 || maxReplyChars > 384)
                throw new ArgumentOutOfRangeException(nameof(maxReplyChars));
            if (timeoutMs < 1 || timeoutMs > 120000)
                throw new ArgumentOutOfRangeException(nameof(timeoutMs));
            MaxPromptChars = maxPromptChars;
            MaxTokens = maxTokens;
            MaxReplyChars = maxReplyChars;
            TimeoutMs = timeoutMs;
        }
    }

    public enum DeploymentTier
    {
        Auto, Offline, Intent, Generate
    }

    public enum ReplyReason
    {
        Ok, Offline, Busy, PromptTooLong, Timeout, BackendError, InvalidOutput, LowConfidence, Halted
    }

    public sealed class GameReply
    {
        public string Id { get; }
        public string Text { get; }
        public string ChoiceId { get; }
        public string Source => Reason == ReplyReason.Ok ? "model" : "fallback";
        public string Tier { get; }
        public string RouteId { get; }
        public ReplyReason? GenerationFailure { get; }
        public ReplyReason Reason { get; }
        public long ElapsedMs { get; }

        internal GameReply(GameCue cue, string value, ReplyReason reason, long elapsedMs,
            string tier = "offline", string routeId = null, ReplyReason? generationFailure = null)
        {
            Id = cue.id;
            Tier = tier;
            RouteId = routeId;
            GenerationFailure = generationFailure;
            if (cue.SelectsOption) ChoiceId = value;
            else Text = value;
            Reason = reason;
            ElapsedMs = elapsedMs;
        }
    }
}
