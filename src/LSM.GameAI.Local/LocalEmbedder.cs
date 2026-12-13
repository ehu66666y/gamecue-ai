using System.Text.Json;

namespace LSM.GameAI.Local;

public sealed class LocalEmbedder : ITextEmbedder, IDisposable
{
    private readonly LoopbackEndpoint _endpoint;

    public LocalEmbedder(string model, int port = 8081)
        => _endpoint = new LoopbackEndpoint(model, port, 512 * 1024);

    public async Task<float[][]> EmbedAsync(string[] texts, CancellationToken cancellationToken)
    {
        if (texts.Length is < 1 or > 9) throw new ArgumentOutOfRangeException(nameof(texts));
        var body = new { model = _endpoint.Model, input = texts, encoding_format = "float" };
        using var doc = await _endpoint.SendAsync("embeddings", body, cancellationToken).ConfigureAwait(false);
        var data = doc.RootElement.GetProperty("data");
        if (data.GetArrayLength() != texts.Length) throw new JsonException("Invalid embedding count.");
        var result = new float[texts.Length][];
        foreach (var item in data.EnumerateArray())
        {
            int index = item.GetProperty("index").GetInt32();
            if (index < 0 || index >= texts.Length || result[index] != null)
                throw new JsonException("Missing or duplicated embedding index.");
            var vector = item.GetProperty("embedding");
            int size = vector.GetArrayLength();
            if (size is < 1 or > 2048) throw new JsonException("Unsupported embedding dimensions.");
            var values = result[index] = new float[size];
            int j = 0;
            foreach (var x in vector.EnumerateArray()) values[j++] = x.GetSingle();
        }
        return result;
    }

    public void Dispose() => _endpoint.Dispose();
}
