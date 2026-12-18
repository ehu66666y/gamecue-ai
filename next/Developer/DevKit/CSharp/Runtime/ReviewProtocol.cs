using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Net.Http.Headers;
using System.Text;

namespace LSM.GameAI
{
    // The broker emits a flat ASCII reply with no free-form strings. Restrict the grammar to
    // that subset so every key, value and duplicate can be checked even on Unity Mono.
    internal static class ReviewProtocol
    {
        internal const int MaxReplyBytes = 512;
        const int MaxBodyBytes = 32 * 1024;
        static readonly CultureInfo Invariant = CultureInfo.InvariantCulture;
        static readonly char[] White = { ' ', '\n', '\r', '\t' };

        static bool Hex(string value, int length) => value?.Length == length &&
            value.All(c => (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'));

        internal static bool ValidToken(string value) => Hex(value, 64) && value.Distinct().Count() >= 8;

        static bool Language(string value) => !string.IsNullOrEmpty(value) && value.Length <= 35 &&
            value.Split('-').All(part => part.Length >= 1 && part.Length <= 8 &&
                part.All(c => (c >= '0' && c <= '9') || (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')));

        static bool SingleLine(string value, int limit)
        {
            if (value == null || value.Length > limit || string.IsNullOrWhiteSpace(value)) return false;
            for (int i = 0; i < value.Length; i++)
            {
                char c = value[i];
                if (char.IsControl(c) || (c >= '\u2028' && c <= '\u202e') || (c >= '\u2066' && c <= '\u2069'))
                    return false;
                if (!char.IsSurrogate(c)) continue;
                if (!char.IsSurrogatePair(value, i)) return false;
                i++;
            }
            return true;
        }

        static bool ChoiceId(string id, int count) =>
            id?.Length == 2 && id[0] == 'c' && id[1] >= '1' && id[1] <= '0' + count;

        internal static bool Kind(string kind) => kind == "bring" || kind == "visit" || kind == "light" ||
            kind == "dialogue" || kind == "inspect" || kind == "follow" || kind == "gesture" || kind == "custom";

        // SingleLine rejects every JSON control character and isolated UTF-16 surrogate.
        static string Escape(string value) => value.Replace("\\", "\\\\").Replace("\"", "\\\"");

        internal static byte[] Encode(ReviewRequest request)
        {
            int count = request.Choices.Count;
            if (!Hex(request.Id, 32) || request.Revision < 0 || request.DeadlineMs < 1 ||
                request.DeadlineMs > 10000 || !Language(request.Lang) || !SingleLine(request.Text, 1024) ||
                count < 1 || count > 8) return null;
            var ids = new HashSet<string>(StringComparer.Ordinal);
            var ranks = new HashSet<int>();
            var json = new StringBuilder(512);
            json.Append("{\"id\":\"").Append(request.Id)
                .Append("\",\"revision\":").Append(request.Revision.ToString(Invariant))
                .Append(",\"text\":\"").Append(Escape(request.Text))
                .Append("\",\"lang\":\"").Append(request.Lang)
                .Append("\",\"deadlineMs\":").Append(request.DeadlineMs.ToString(Invariant))
                .Append(",\"choices\":[");
            foreach (var choice in request.Choices)
            {
                if (choice == null || !ChoiceId(choice.Id, count) || !ids.Add(choice.Id) ||
                    !SingleLine(choice.Label, 120) || !Kind(choice.Kind) ||
                    choice.Rank < 1 || choice.Rank > count || !ranks.Add(choice.Rank)) return null;
                if (ids.Count > 1) json.Append(',');
                json.Append("{\"id\":\"").Append(choice.Id)
                    .Append("\",\"label\":\"").Append(Escape(choice.Label))
                    .Append("\",\"kind\":\"").Append(choice.Kind)
                    .Append("\",\"rank\":").Append(choice.Rank.ToString(Invariant)).Append('}');
            }
            string body = json.Append("]}").ToString();
            return Encoding.UTF8.GetByteCount(body) <= MaxBodyBytes ? Encoding.UTF8.GetBytes(body) : null;
        }

        internal static bool JsonHeaders(HttpContentHeaders headers)
        {
            if (headers.Contains("Content-Encoding") || headers.ContentLength > MaxReplyBytes ||
                !headers.TryGetValues("Content-Type", out var values) || values.Count() != 1) return false;
            var type = headers.ContentType;
            return type?.MediaType?.Equals("application/json", StringComparison.OrdinalIgnoreCase) == true &&
                (type.Parameters.Count == 0 || (type.Parameters.Count == 1 &&
                    type.CharSet?.Trim('"').Equals("utf-8", StringComparison.OrdinalIgnoreCase) == true));
        }

        static string Unquote(string text) =>
            text.Length >= 2 && text[0] == '"' && text[text.Length - 1] == '"'
                ? text.Substring(1, text.Length - 2) : null;

        internal static ReviewReply Decode(ReviewRequest request, byte[] buffer, int length)
        {
            string text = Encoding.ASCII.GetString(buffer, 0, length).Trim(White);
            if (text.Length < 2 || text[0] != '{' || text[text.Length - 1] != '}') return null;
            var fields = new Dictionary<string, string>(StringComparer.Ordinal);
            // No allowed key or value contains a colon, comma, quote, escape, or embedded space.
            // Compare each token literally. Revision must be the unquoted canonical integer.
            foreach (string item in text.Substring(1, text.Length - 2).Split(','))
            {
                string[] pair = item.Split(':');
                if (pair.Length != 2 || fields.Count == 6) return null;
                string key = Unquote(pair[0].Trim(White));
                if (key == null || fields.ContainsKey(key)) return null;
                string value = pair[1].Trim(White);
                if (key == "revision")
                {
                    if (value != request.Revision.ToString(Invariant)) return null;
                }
                else if ((value = Unquote(value)) == null) return null;
                fields.Add(key, value);
            }
            bool hasChoice = fields.TryGetValue("choiceId", out string choice);
            if (fields.Count != (hasChoice ? 6 : 5) || !fields.ContainsKey("revision") ||
                !fields.TryGetValue("id", out string id) || id != request.Id ||
                !fields.TryGetValue("decision", out string decision) ||
                !fields.TryGetValue("source", out string source) ||
                !fields.TryGetValue("reason", out string reason)) return null;
            if (source == "local")
            {
                if (decision != "abstain" || hasChoice || !(reason == "disabled" || reason == "timeout" ||
                    reason == "limit" || reason == "replay" || reason == "invalid" || reason == "unavailable"))
                    return null;
            }
            else
            {
                if (reason != "ok" || !(source == "remote" || source == "lan" || source == "gguf")) return null;
                if (decision == "preview")
                {
                    // Encoding already established that each c1 through cN occurs exactly once.
                    if (!ChoiceId(choice, request.Choices.Count)) return null;
                }
                else if (hasChoice || !(decision == "clarify" || decision == "abstain")) return null;
            }
            return new ReviewReply(id, request.Revision, decision, choice, source, reason);
        }
    }
}
