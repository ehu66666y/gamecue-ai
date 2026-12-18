using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;
using Map = System.Collections.Generic.Dictionary<string, object>;
using Items = System.Collections.Generic.List<object>;

namespace LSM.GameAI
{
    // A bounded ASCII subset shared with the Godot version. A general-purpose
    // JSON decoder can silently keep the last of two competing decisions.
    internal sealed class LocalStoryWire
    {
        const string Weeks = "weeks_same_beat_tone_weight";
        readonly string text;
        int at, left = 512;
        static readonly Regex Number = new Regex(@"\G(?:0|[1-9][0-9]*)(?:\.[0-9]+)?");

        LocalStoryWire(string text) { this.text = text; }

        static Map Read(string text)
        {
            var r = new LocalStoryWire(text);
            var data = r.Value(0) as Map;
            r.Space();
            if (data == null || r.at != text.Length) throw new FormatException();
            return data;
        }

        void Space()
        {
            while (at < text.Length && " \r\n\t".IndexOf(text[at]) >= 0) ++at;
        }

        bool Take(char c)
        {
            Space();
            if (at >= text.Length || text[at] != c) return false;
            ++at;
            return true;
        }

        string Quoted(bool key)
        {
            if (!Take('"')) throw new FormatException();
            var s = new StringBuilder();
            while (at < text.Length && s.Length <= 1024)
            {
                char c = text[at++];
                if (c == '"') return s.ToString();
                if (c < ' ' || c > '~') break;
                if (c == '\\')
                {
                    if (key || at == text.Length) break;
                    int escape = "\"\\/nrt".IndexOf(text[at++]);
                    if (escape < 0) break;
                    c = "\"\\/\n\r\t"[escape];
                }
                s.Append(c);
            }
            throw new FormatException();
        }

        object Value(int depth)
        {
            if (depth > 8 || --left < 0) throw new FormatException();
            if (Take('{'))
            {
                var map = new Map(StringComparer.Ordinal);
                if (Take('}')) return map;
                do
                {
                    string key = Quoted(true);
                    if (key.Length == 0 || key.Length > 64 || map.ContainsKey(key) || !Take(':'))
                        throw new FormatException();
                    map.Add(key, Value(depth + 1));
                } while (Take(','));
                if (!Take('}')) throw new FormatException();
                return map;
            }
            if (Take('['))
            {
                var list = new Items();
                if (Take(']')) return list;
                do { list.Add(Value(depth + 1)); } while (Take(','));
                if (!Take(']')) throw new FormatException();
                return list;
            }
            if (at == text.Length) throw new FormatException();
            if (text[at] == '"') return Quoted(false);
            if (string.CompareOrdinal(text, at, "null", 0, 4) == 0) { at += 4; return null; }
            var m = Number.Match(text, at);
            if (!m.Success || m.Length > 24) throw new FormatException();
            at += m.Length;
            if (m.Value.IndexOf('.') >= 0) return double.Parse(m.Value, CultureInfo.InvariantCulture);
            if (!long.TryParse(m.Value, NumberStyles.None, CultureInfo.InvariantCulture, out long n))
                throw new FormatException();
            return n;
        }

        static bool Only(Map row, params string[] names)
        {
            foreach (string key in row.Keys) if (Array.IndexOf(names, key) < 0) return false;
            return true;
        }

        static object Get(Map row, string key) => row.TryGetValue(key, out object value) ? value : null;
        static bool Range(object value, int max) => value is long n && n >= 0 && n <= max;
        static bool Marker(object value) => value is string s && s.Length <= 32 &&
            Regex.IsMatch(s, @"\A[A-Za-z0-9_.-]+\z");

        static bool Context(Map row) => Marker(Get(row, "scene")) && Marker(Get(row, "plot")) &&
            Marker(Get(row, "beat")) && Marker(Get(row, "tone"));

        static bool Unique(Items items)
        {
            var ids = new HashSet<object>();
            foreach (object item in items) if (!Marker(item) || !ids.Add(item)) return false;
            return true;
        }

        // Only the two advisor prompt formats may cross the socket. No raw
        // dialogue, world/actor/save identity, tokens or extension fields.
        internal static bool Permitted(string instructions, string prompt, int count)
        {
            if (instructions != StoryAdvisor.Instructions || string.IsNullOrEmpty(prompt) ||
                prompt.Length > 4096 || prompt.IndexOf('\\') >= 0 || count < 1 || count > 8) return false;
            var p = Read(prompt);
            if (!Only(p, "v","traits","choices","recent","habits","scene","plot","beat","tone",Weeks) ||
                !Context(p) || !Equals(Get(p, "v"), 1L) ||
                !(Get(p, "traits") is Items traits) || traits.Count > 8 || !Unique(traits) ||
                !(Get(p, "choices") is Items choices) || choices.Count != count || !Unique(choices) ||
                choices.Contains("none") || !(Get(p, "recent") is Items recent) || recent.Count > 6 ||
                !(Get(p, "habits") is Items habits) || habits.Count > 9) return false;
            foreach (object item in recent)
            {
                if (!(item is Map r) || r.Count != 7 || !Context(r) || !Marker(Get(r, "id")) ||
                    !Range(Get(r, "age_s"), 604800) || !(Get(r, "kind") is string kind) ||
                    kind != "observed" && kind != "played" && kind != "none") return false;
            }
            var seen = new HashSet<object>();
            foreach (object item in habits)
            {
                if (!(item is Map h) || h.Count != 3 || !Marker(Get(h, "id")) || !seen.Add(h["id"]) ||
                    !Range(Get(h, "count"), 16) || !Range(Get(h, "weight"), 16000)) return false;
            }
            if (!seen.Contains("none")) return false;
            foreach (object id in choices) if (!seen.Contains(id)) return false;
            if (!p.ContainsKey(Weeks)) return true;
            if (!(p[Weeks] is Map weights) || weights.Count != count + 1) return false;
            foreach (var pair in weights)
                if (pair.Key != "none" && !choices.Contains(pair.Key) || !Range(pair.Value, 9180)) return false;
            return true;
        }

        static bool Metadata(object value, bool inner = false)
        {
            if (value is Map fields)
            {
                foreach (var field in fields)
                    if (!Regex.IsMatch(field.Key, @"\A[a-z0-9_]+\z") ||
                        field.Key == "choices" || field.Key == "choice" || field.Key == "message" ||
                        field.Key == "content" || field.Key == "tool_calls" || field.Key == "tools" ||
                        field.Key == "function_call" || !Metadata(field.Value, true)) return false;
                return true;
            }
            return value == null || inner && (value is long || value is double);
        }

        internal static string Reply(string body, string model, int count)
        {
            var response = Read(body);
            if (!Only(response, "id","choices","created","model","object","system_fingerprint",
                    "service_tier","usage","timings") ||
                !Equals(Get(response, "model"), model) ||
                response.ContainsKey("object") && !Equals(response["object"], "chat.completion") ||
                response.ContainsKey("created") && !(response["created"] is long) ||
                !Metadata(Get(response, "usage")) || !Metadata(Get(response, "timings"))) return "";
            foreach (string key in new[] { "id", "system_fingerprint", "service_tier" })
                if (Get(response, key) != null && !(response[key] is string)) return "";
            if (!(Get(response, "choices") is Items list) || list.Count != 1 || !(list[0] is Map result) ||
                !Only(result, "index","finish_reason","message","logprobs") ||
                !Equals(Get(result, "index"), 0L) || !Equals(Get(result, "finish_reason"), "stop") ||
                Get(result, "logprobs") != null || !(Get(result, "message") is Map message) ||
                !Only(message, "role","content","refusal") || Get(message, "refusal") != null ||
                !Equals(Get(message, "role"), "assistant") ||
                !(Get(message, "content") is string content) || content.Length > 64) return "";
            var answer = Read(content);
            if (answer.Count != 1 || !Range(Get(answer, "choice"), count)) return "";
            return "{\"choice\":" + ((long)answer["choice"]).ToString(CultureInfo.InvariantCulture) + "}";
        }
    }
}
