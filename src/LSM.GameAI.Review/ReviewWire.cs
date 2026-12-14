using System.Diagnostics.CodeAnalysis;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace LSM.GameAI.Review;

internal sealed class ReviewChoice
{
    public required string Id { get; init; }
    public required string Label { get; init; }
    public required string Kind { get; init; }
    public required int Rank { get; init; }
}

internal sealed class ReviewRequest
{
    public required string Id { get; init; }
    public required int Revision { get; init; }
    [DisallowNull] public string? ActorHash { get; init; }
    public required string Lang { get; init; }
    public required int DeadlineMs { get; init; }
    public required string Text { get; init; }
    public required ReviewChoice[] Choices { get; init; }

    internal ReviewReply Fallback(string reason) => new(Id, Revision, ActorHash, "abstain", null, "local", reason);
}

internal sealed record ReviewReply(string Id, int Revision, string? ActorHash, string Decision,
    string? ChoiceId, string Source, string Reason);

internal static class ReviewWire
{
    internal const int MaxBody = 32 * 1024;
    internal const int MaxUserBytes = 8 * 1024;
    internal const int MaxDecisionBytes = 256;
    internal static readonly JsonSerializerOptions Json = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        AllowDuplicateProperties = false,
        RespectNullableAnnotations = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
        MaxDepth = 6,
        // This JSON is only sent as application/json or a message string, never embedded in HTML.
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping
    };

    internal static bool LowerHex([NotNullWhen(true)] string? value, int length) =>
        value?.Length == length && value.All(char.IsAsciiHexDigitLower);

    internal static bool JsonContentType(MediaTypeHeaderValue? type) =>
        type?.MediaType?.Equals("application/json", StringComparison.OrdinalIgnoreCase) == true &&
        (type.Parameters.Count == 0 || (type.Parameters.Count == 1 &&
            type.CharSet?.Trim('"').Equals("utf-8", StringComparison.OrdinalIgnoreCase) == true));

    internal static async Task<ReadOnlyMemory<byte>> ReadBoundedAsync(Stream body, int max, CancellationToken token)
    {
        var buffer = new byte[max + 1];
        int n = await body.ReadAtLeastAsync(buffer, buffer.Length, throwOnEndOfStream: false, token);
        if (n > max) throw new JsonException();
        return buffer.AsMemory(0, n);
    }

    private static bool SingleLine(string value, int max) =>
        value.Length <= max && !string.IsNullOrWhiteSpace(value) &&
        !value.Any(c => char.IsControl(c) || c is '\u2028' or '\u2029' or >= '\u202a' and <= '\u202e'
            or >= '\u2066' and <= '\u2069');

    internal static ReviewRequest Parse(ReadOnlySpan<byte> utf8)
    {
        if (utf8.Length > MaxBody) throw new JsonException();
        var request = JsonSerializer.Deserialize<ReviewRequest>(utf8, Json) ?? throw new JsonException();
        if (!LowerHex(request.Id, 32) || request.Revision < 0 ||
            (request.ActorHash != null && !LowerHex(request.ActorHash, 64)) ||
            request.DeadlineMs is < 1 or > 10000 || !SingleLine(request.Text, 1024) ||
            request.Lang.Length is < 1 or > 35 ||
            request.Lang.Split('-').Any(s => s.Length is < 1 or > 8 || !s.All(char.IsAsciiLetterOrDigit)) ||
            request.Choices.Length is < 1 or > 8)
            throw new JsonException();
        int count = request.Choices.Length;
        var ids = new HashSet<string>(StringComparer.Ordinal);
        var ranks = new HashSet<int>();
        foreach (var choice in request.Choices)
        {
            if (choice == null || choice.Id.Length != 2 || choice.Id[0] != 'c' ||
                choice.Id[1] < '1' || choice.Id[1] > '0' + count || !ids.Add(choice.Id) ||
                !SingleLine(choice.Label, 120) || choice.Rank < 1 || choice.Rank > count ||
                !ranks.Add(choice.Rank) ||
                choice.Kind is not ("bring" or "visit" or "light" or "dialogue" or "inspect" or
                    "follow" or "gesture" or "custom"))
                throw new JsonException();
        }
        return request;
    }

    // Only these fields may cross the provider boundary. Never serialize the original envelope.
    internal static string Prompt(ReviewRequest request)
    {
        string message = JsonSerializer.Serialize(new
        {
            request.Lang,
            request.Text,
            choices = request.Choices.OrderBy(c => c.Id, StringComparer.Ordinal)
                .Select(c => new { c.Id, c.Label, c.Kind, c.Rank })
        }, Json);
        if (Encoding.UTF8.GetByteCount(message) > MaxUserBytes) throw new JsonException();
        return message;
    }

    private sealed class Decision
    {
        [JsonPropertyName("decision")] public required string DecisionValue { get; init; }
        public required string? ChoiceId { get; init; }
    }

    internal static ReviewReply ValidateAnswer(ReviewRequest request, string answer, string source)
    {
        if (answer == null || answer.Length > MaxDecisionBytes || Encoding.UTF8.GetByteCount(answer) > MaxDecisionBytes)
            throw new JsonException();
        var response = JsonSerializer.Deserialize<Decision>(answer, Json) ?? throw new JsonException();
        bool valid = response.DecisionValue switch
        {
            "preview" => request.Choices.Any(c => c.Id == response.ChoiceId),
            "clarify" or "abstain" => response.ChoiceId == null,
            _ => false
        };
        if (!valid) throw new JsonException();
        return new(request.Id, request.Revision, request.ActorHash,
            response.DecisionValue, response.ChoiceId, source, "ok");
    }
}
