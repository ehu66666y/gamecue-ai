using System;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    // The host owns the engine and disposes it after its last in-flight request.
    public interface IBundleRuntime
    {
        string Name { get; }
        Task<ITextEmbedder> LoadIntentAsync(string path, int threads, CancellationToken token);
        Task<IGameModel> LoadGeneratorAsync(string path, int threads, CancellationToken token);
    }

    [Serializable]
    public sealed class BundleFile
    {
        public string file;
        public long bytes;
        public string sha256;

        /// <summary>Check size and SHA-256 against a trusted manifest without loading a model.</summary>
        public Task<string> VerifyAsync(string directory, CancellationToken token = default)
        {
            string name = file;
            long length = bytes;
            string expected = sha256;
            return Task.Run(() =>
            {
                if (string.IsNullOrEmpty(name) || name.Length > 96 || name.StartsWith(".") ||
                    name.EndsWith(".") || length < 1 || expected == null || expected.Length != 64)
                    throw new InvalidDataException("Invalid model entry.");
                foreach (char c in name)
                    if (!(c >= '0' && c <= '9' || c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' ||
                          c == '-' || c == '_' || c == '.'))
                        throw new InvalidDataException("Only plain asset filenames are accepted.");
                string path = Path.Combine(directory, name);
                if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                    throw new InvalidDataException("Model links are not allowed.");
                using (var input = File.OpenRead(path))
                using (var sha = SHA256.Create())
                {
                    if (input.Length != length) throw new InvalidDataException("Model size mismatch.");
                    var block = new byte[1024 * 1024];
                    int size;
                    while ((size = input.Read(block, 0, block.Length)) > 0)
                    {
                        token.ThrowIfCancellationRequested();
                        sha.TransformBlock(block, 0, size, block, 0);
                    }
                    sha.TransformFinalBlock(Array.Empty<byte>(), 0, 0);
                    if (!string.Equals(expected, BitConverter.ToString(sha.Hash).Replace("-", ""),
                        StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Model digest mismatch.");
                }
                token.ThrowIfCancellationRequested();
                return path;
            }, token);
        }
    }

    // Parse bundle.json with Unity JsonUtility or a serializer configured for public fields.
    [Serializable]
    public sealed class GameBundle
    {
        public int version;
        public string runtime;
        public string storage;
        public int threads;
        public BundleFile intent;
        public BundleFile generate;

        // Supply the game's trusted directory AFTER any platform-specific asset extraction.
        public async Task<GameAIClient> OpenAsync(string directory, IBundleRuntime adapter,
            DeploymentTier tier = DeploymentTier.Auto, GameProfile profile = null,
            Action<string, Exception> onFailure = null, CancellationToken token = default)
        {
            token.ThrowIfCancellationRequested();
            if (tier < DeploymentTier.Auto || tier > DeploymentTier.Generate)
                throw new ArgumentOutOfRangeException(nameof(tier));
            if (tier == DeploymentTier.Offline) return new GameAIClient(profile: profile);
            if (adapter == null) throw new ArgumentNullException(nameof(adapter));
            if (version != 1 || (storage != "packed" && storage != "sidecar") ||
                threads < 1 || threads > 8 || string.IsNullOrEmpty(runtime) || runtime != adapter.Name)
                throw new InvalidDataException("Incompatible bundle or runtime.");
            string root = Path.GetFullPath(directory);
            int budget = threads;
            BundleFile chat = generate;
            ITextEmbedder embedder = null;
            IGameModel model = null;
            if (intent != null)
            {
                try
                {
                    string path = await intent.VerifyAsync(root, token);
                    embedder = await adapter.LoadIntentAsync(path, budget, token)
                        ?? throw new InvalidOperationException("Intent loader returned no provider.");
                }
                catch (Exception ex) when (!(ex is OperationCanceledException))
                {
                    onFailure?.Invoke("intent", ex);
                }
            }
            token.ThrowIfCancellationRequested();
            if (tier != DeploymentTier.Intent && chat != null)
            {
                try
                {
                    string path = await chat.VerifyAsync(root, token);
                    model = await adapter.LoadGeneratorAsync(path, budget, token)
                        ?? throw new InvalidOperationException("Generator loader returned no provider.");
                }
                catch (Exception ex) when (!(ex is OperationCanceledException))
                {
                    onFailure?.Invoke("generate", ex);
                }
            }
            token.ThrowIfCancellationRequested();
            return new GameAIClient(model, profile, embedder == null ? null : new IntentMatcher(embedder), tier);
        }
    }
}
