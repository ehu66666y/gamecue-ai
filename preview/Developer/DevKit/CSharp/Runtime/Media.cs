using System;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    public static class MediaKind
    {
        public const string Image = "image";
        public const string Video = "video";
    }

    [Serializable]
    public sealed class MediaRequest
    {
        public string id;
        public string kind;
        public string prompt;
        public string inputAssetId;
        public int width;
        public int height;
        public int seed;
        public int frames;
        public int fps;
        public string fallbackAssetId;

        internal static bool IsAssetId(string value)
        {
            if (value == "." || value == "..") return false;
            try { Rules.Identifier(value, 64, "assetId"); return true; }
            catch (ArgumentException) { return false; }
        }

        public void Validate()
        {
            Rules.Identifier(id, 64, "id");
            if (!IsAssetId(fallbackAssetId) || (inputAssetId != null && !IsAssetId(inputAssetId)))
                throw new ArgumentException("Expected a game asset ID.");
            if (!Rules.PlainLine(prompt, 1024))
                throw new ArgumentException("Expected a one-line media prompt (max 1024).");
            if (width < 1 || width > 4096 || height < 1 || height > 4096 || seed < 0)
                throw new ArgumentException("Invalid media size or seed.");
            if (kind == MediaKind.Image && frames == 0 && fps == 0) return;
            if (kind == MediaKind.Video && fps >= 1 && fps <= 60 &&
                frames >= 2 && frames <= 600 && frames <= 30 * fps) return;
            throw new ArgumentException("Images use zero frames/fps. Video requires 1-60 fps, 2-600 frames and at most 30 seconds.");
        }
    }

    // Immutable provider input. Fallbacks belong to the host and never enter the model request.
    public sealed class MediaPrompt
    {
        public string Id { get; }
        public string Kind { get; }
        public string Prompt { get; }
        public string InputAssetId { get; }
        public int Width { get; }
        public int Height { get; }
        public int Seed { get; }
        public int Frames { get; }
        public int Fps { get; }

        internal MediaPrompt(MediaRequest request)
        {
            Id = request.id;
            Kind = request.kind;
            Prompt = request.prompt;
            InputAssetId = request.inputAssetId;
            Width = request.width;
            Height = request.height;
            Seed = request.seed;
            Frames = request.frames;
            Fps = request.fps;
        }
    }

    public interface IMediaGenerator
    {
        // Return promptly. Register the completed asset in the game's catalog before returning its ID.
        Task<string> GenerateAsync(MediaPrompt prompt, CancellationToken cancellationToken);
    }

    public sealed class MediaReply
    {
        public string Id { get; }
        public string Kind { get; }
        public string AssetId { get; }
        public ReplyReason Reason { get; }
        public string Tier => Reason == ReplyReason.Ok ? "generate" : "offline";
        public string Source => Reason == ReplyReason.Ok ? "model" : "fallback";
        public long ElapsedMs { get; }

        internal MediaReply(MediaPrompt prompt, string assetId, ReplyReason reason, long elapsedMs)
        {
            Id = prompt.Id;
            Kind = prompt.Kind;
            AssetId = assetId;
            Reason = reason;
            ElapsedMs = elapsedMs;
        }
    }

    public sealed class MediaClient
    {
        private readonly IMediaGenerator _images;
        private readonly IMediaGenerator _videos;
        private readonly int _timeoutMs;
        private readonly ProviderSlot _slot = new ProviderSlot();

        public MediaClient(IMediaGenerator images = null, IMediaGenerator videos = null,
            int timeoutMs = 30000, DeploymentTier tier = DeploymentTier.Auto)
        {
            if (timeoutMs < 1 || timeoutMs > 120000) throw new ArgumentOutOfRangeException(nameof(timeoutMs));
            if (tier < DeploymentTier.Auto || tier > DeploymentTier.Generate)
                throw new ArgumentOutOfRangeException(nameof(tier));
            if (tier == DeploymentTier.Auto || tier == DeploymentTier.Generate)
            {
                _images = images;
                _videos = videos;
            }
            _timeoutMs = timeoutMs;
        }

        public async Task<MediaReply> GenerateAsync(MediaRequest request, DeploymentTier tier = DeploymentTier.Auto,
            CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (request == null) throw new ArgumentNullException(nameof(request));
            if (tier < DeploymentTier.Auto || tier > DeploymentTier.Generate)
                throw new ArgumentOutOfRangeException(nameof(tier));
            request.Validate();
            var prompt = new MediaPrompt(request);
            var fallback = request.fallbackAssetId;
            var provider = prompt.Kind == MediaKind.Image ? _images : _videos;
            if (provider == null || tier == DeploymentTier.Offline || tier == DeploymentTier.Intent)
                return new MediaReply(prompt, fallback, ReplyReason.Offline, 0);

            var clock = Stopwatch.StartNew();
            var result = await _slot.RunAsync(token => provider.GenerateAsync(prompt, token),
                _timeoutMs, cancellationToken);
            cancellationToken.ThrowIfCancellationRequested();
            var reason = result.Reason;
            if (reason == ReplyReason.Ok && !MediaRequest.IsAssetId(result.Value)) reason = ReplyReason.InvalidOutput;
            return new MediaReply(prompt, reason == ReplyReason.Ok ? result.Value : fallback, reason, clock.ElapsedMilliseconds);
        }
    }
}
