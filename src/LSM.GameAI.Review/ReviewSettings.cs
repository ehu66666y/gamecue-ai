using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Text;

namespace LSM.GameAI.Review;

internal enum ReviewProvider { Disabled, Cloud, Lan, Gguf }
internal enum ChatProtocol { Schema, JsonObject, Ollama }

// Only a static setting name is safe to display to an operator. Never surface provider exceptions.
internal sealed class InvalidSettingException(string name) : ArgumentException($"Invalid or missing GAMECUE_REVIEW_{name}.");

// No record ToString() or configuration binding. Secrets never enter CLI arguments or replies.
internal sealed class ReviewSettings
{
    internal required int Port { get; init; }
    internal required byte[] Authorization { get; init; }
    internal required ReviewProvider Provider { get; init; }
    internal required int BudgetMs { get; init; }
    internal required int MaxCalls { get; init; }
    internal required int PerMinute { get; init; }
    internal required int Concurrency { get; init; }
    internal Uri? Endpoint { get; private set; }
    internal string? Model { get; private set; }
    internal string? Key { get; private set; }
    internal ChatProtocol Protocol { get; private set; }
    private string? Capability { get; init; }

    // Only exact configured credentials can be recognized here. The caller must still redact PII.
    internal bool ContainsSecret(string? field) => field != null &&
        ((Capability != null && field.Contains(Capability, StringComparison.OrdinalIgnoreCase)) ||
         (Key != null && field.Contains(Key, StringComparison.Ordinal)));

    internal static ReviewSettings Read(Func<string, string?> environment)
    {
        string? Get(string name) => environment("GAMECUE_REVIEW_" + name);
        static InvalidSettingException Invalid(string name) => new(name);
        int Number(string name, int fallback, int min, int max)
        {
            string? value = Get(name);
            if (value == null) return fallback;
            if (!int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out int n) ||
                n < min || n > max) throw Invalid(name);
            return n;
        }
        bool Enabled(string name) => Get(name) switch
        {
            null or "0" => false,
            "1" => true,
            _ => throw Invalid(name)
        };

        string? token = Get("TOKEN");
        if (!ReviewWire.LowerHex(token, 64) || token.Distinct().Count() < 8)
            throw Invalid("TOKEN");
        var provider = !Enabled("ENABLED") ? ReviewProvider.Disabled : Get("PROVIDER") switch
        {
            "cloud" => ReviewProvider.Cloud,
            "lan" => ReviewProvider.Lan,
            "local" => ReviewProvider.Gguf,
            _ => throw Invalid("PROVIDER")
        };
        var settings = new ReviewSettings
        {
            Port = Number("PORT", 19772, 1, 65535),
            Capability = token,
            Authorization = Encoding.ASCII.GetBytes("Bearer " + token),
            Provider = provider,
            BudgetMs = Number("BUDGET_MS", 4000, 1, 10000),
            MaxCalls = Number("MAX_CALLS", 60, 1, 10000),
            PerMinute = Number("PER_MINUTE", 6, 1, 60),
            Concurrency = Number("CONCURRENCY", 1, 1, provider == ReviewProvider.Gguf ? 1 : 4)
        };
        if (provider is ReviewProvider.Disabled or ReviewProvider.Gguf) return settings;

        var url = Get("ENDPOINT");
        if (!Uri.TryCreate(url, UriKind.Absolute, out Uri? endpoint) ||
            !endpoint.IsWellFormedOriginalString() || endpoint.Port is < 1 or > 65535 ||
            endpoint.UserInfo.Length != 0 || endpoint.Query.Length != 0 || endpoint.Fragment.Length != 0 ||
            url.Length > 512 || url.Contains('@') || url.Contains('%') || url.Contains('\\') ||
            !(endpoint.AbsolutePath.EndsWith("/chat/completions", StringComparison.Ordinal) ||
                (provider == ReviewProvider.Lan && endpoint.AbsolutePath == "/api/chat")))
            throw Invalid("ENDPOINT");
        if (provider == ReviewProvider.Cloud)
        {
            if (endpoint.Scheme != Uri.UriSchemeHttps) throw Invalid("ENDPOINT");
        }
        else
        {
            // Only canonical literal private IPv4. A resolver, proxy or redirect cannot widen this list.
            if (!IPAddress.TryParse(endpoint.Host, out var ip) || ip.AddressFamily != AddressFamily.InterNetwork ||
                (!url.StartsWith($"{endpoint.Scheme}://{ip}/", StringComparison.Ordinal) &&
                 !url.StartsWith($"{endpoint.Scheme}://{ip}:{endpoint.Port}/", StringComparison.Ordinal)) ||
                !IsPrivate(ip))
                throw Invalid("ENDPOINT");
            if (endpoint.Scheme != Uri.UriSchemeHttps &&
                (endpoint.Scheme != Uri.UriSchemeHttp || (!ip.Equals(IPAddress.Loopback) && !Enabled("ALLOW_INSECURE_LAN"))))
                throw Invalid("ENDPOINT");
        }

        var model = Get("MODEL");
        if (string.IsNullOrWhiteSpace(model) || model.Length > 160 ||
            model.Any(c => !char.IsAsciiLetterOrDigit(c) && !"._-/:@".Contains(c)) ||
            (provider == ReviewProvider.Lan && (model.EndsWith(":cloud", StringComparison.OrdinalIgnoreCase) ||
                model.EndsWith("-cloud", StringComparison.OrdinalIgnoreCase)))) throw Invalid("MODEL");
        string? key = Get("API_KEY");
        if (string.IsNullOrEmpty(key)) key = null;
        if ((provider == ReviewProvider.Cloud && key == null) ||
            (key != null && (key.Length is < 8 or > 2048 || settings.ContainsSecret(key) ||
                endpoint.Scheme != Uri.UriSchemeHttps ||
                key.Any(c => c is < '!' or > '~'))))
            throw Invalid("API_KEY");
        settings.Protocol = (endpoint.AbsolutePath, Get("FORMAT")) switch
        {
            ("/api/chat", null) => ChatProtocol.Ollama,
            (_, null or "json_schema") when endpoint.AbsolutePath != "/api/chat" => ChatProtocol.Schema,
            (_, "json_object") when endpoint.AbsolutePath != "/api/chat" => ChatProtocol.JsonObject,
            _ => throw Invalid("FORMAT")
        };
        settings.Endpoint = endpoint;
        settings.Key = key;
        settings.Model = model;
        if (settings.ContainsSecret(url)) throw Invalid("ENDPOINT");
        if (settings.ContainsSecret(model)) throw Invalid("MODEL");
        return settings;
    }

    private static bool IsPrivate(IPAddress ip)
    {
        var octets = ip.GetAddressBytes();
        return ip.Equals(IPAddress.Loopback) || octets[0] == 10 ||
            (octets[0] == 172 && octets[1] is >= 16 and <= 31) ||
            (octets[0] == 192 && octets[1] == 168);
    }
}
