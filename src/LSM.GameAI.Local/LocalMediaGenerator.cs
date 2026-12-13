using System.Text.Json;

namespace LSM.GameAI.Local;

/// <summary>Talks to a game-owned adapter, never to a model URL supplied by game content.</summary>
public sealed class LocalMediaGenerator : IMediaGenerator, IDisposable
{
    private readonly LoopbackEndpoint _endpoint;

    public LocalMediaGenerator(int port) => _endpoint = new LoopbackEndpoint(port, 4096);

    public async Task<string> GenerateAsync(MediaPrompt prompt, CancellationToken cancellationToken)
    {
        var body = new
        {
            id = prompt.Id, kind = prompt.Kind, prompt = prompt.Prompt, inputAssetId = prompt.InputAssetId,
            width = prompt.Width, height = prompt.Height, seed = prompt.Seed, frames = prompt.Frames, fps = prompt.Fps
        };
        using var doc = await _endpoint.SendAsync("media/generate", body, cancellationToken).ConfigureAwait(false);
        var response = doc.RootElement;
        if (response.ValueKind != JsonValueKind.Object || response.EnumerateObject().Count() != 3 ||
            !response.TryGetProperty("id", out var id) || id.ValueKind != JsonValueKind.String || id.GetString() != prompt.Id ||
            !response.TryGetProperty("kind", out var kind) || kind.ValueKind != JsonValueKind.String || kind.GetString() != prompt.Kind ||
            !response.TryGetProperty("assetId", out var asset) || asset.ValueKind != JsonValueKind.String)
            return "";
        return asset.GetString() ?? "";
    }

    public void Dispose() => _endpoint.Dispose();
}
