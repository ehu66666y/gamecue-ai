using System;
using System.Collections.Generic;

namespace LSM.GameAI
{
    public static class GameTask
    {
        public const string Dialogue = "dialogue";
        public const string Bark = "bark";
        public const string Hint = "hint";
        public const string Recap = "recap";
        public const string Choice = "choice";
        public const string Intent = "intent";
        public const string Custom = "custom";
    }

    // Public fields are intentional: the same files work with Unity JsonUtility and the HTTP bridge.
    [Serializable]
    public sealed class GameOption
    {
        public string id;
        public string label;
    }

    [Serializable]
    public sealed class GameRoute
    {
        public string id;
        public string label;
        public string text;
    }

    [Serializable]
    public sealed class GameCue
    {
        public string id;
        public string kind;
        public string language;
        public string persona;
        public string instruction;
        public string context;
        public string input;
        public string fallback;
        public GameOption[] options;
        public GameRoute[] routes;
        internal bool SelectsOption => kind == GameTask.Choice || kind == GameTask.Intent;

        public GameCue Copy()
        {
            var copy = (GameCue)MemberwiseClone();
            if (options != null)
            {
                copy.options = new GameOption[options.Length];
                for (int i = 0; i < options.Length; i++)
                {
                    var option = options[i];
                    if (option != null)
                        copy.options[i] = new GameOption { id = option.id, label = option.label };
                }
            }
            if (routes != null)
            {
                copy.routes = new GameRoute[routes.Length];
                for (int i = 0; i < routes.Length; i++)
                {
                    var route = routes[i];
                    if (route != null)
                        copy.routes[i] = new GameRoute { id = route.id, label = route.label, text = route.text };
                }
            }
            return copy;
        }

        public void Validate()
        {
            Rules.Identifier(id, 64, "id");
            if (language != null)
            {
                Rules.Identifier(language, 35, "language");
                foreach (string part in language.Split('-'))
                    if (part.Length == 0 || part.Length > 8 || part.Contains("_") || part.Contains("."))
                        throw new ArgumentException("Expected a language tag such as en or zh-Hans.");
            }
            Rules.Field(persona, 384, "persona");
            Rules.Field(instruction, 384, "instruction");
            Rules.Field(context, 4096, "context");
            Rules.Field(input, 1024, "input");
            if (!Rules.PlainLine(fallback, 384))
                throw new ArgumentException("fallback must be one nonempty plain-text line (max 384).");
            if (routes != null && routes.Length > 0)
            {
                if (SelectsOption || routes.Length < 2 || routes.Length > 8)
                    throw new ArgumentException("Text cues accept 2 to 8 routes.");
                var ids = new HashSet<string>(StringComparer.Ordinal);
                foreach (var route in routes)
                {
                    if (route == null) throw new ArgumentException("Missing route.");
                    Rules.Identifier(route.id, 16, "route.id");
                    if (!ids.Add(route.id) || !Rules.PlainLine(route.label, 80) ||
                        !Rules.PlainLine(route.text, 384))
                        throw new ArgumentException("Duplicate route.id or invalid route.label/route.text.");
                }
            }

            switch (kind)
            {
                case GameTask.Intent:
                    if (string.IsNullOrWhiteSpace(input)) throw new ArgumentException("intent requires input.");
                    ValidateOptions();
                    return;
                case GameTask.Choice:
                    ValidateOptions();
                    return;
                case GameTask.Custom:
                    if (string.IsNullOrWhiteSpace(instruction))
                        throw new ArgumentException("custom requires instruction.");
                    break;
                case GameTask.Dialogue:
                case GameTask.Bark:
                case GameTask.Hint:
                case GameTask.Recap:
                    break;
                default:
                    throw new ArgumentException("Unknown or missing kind.");
            }

            if (options != null && options.Length != 0)
                throw new ArgumentException("Only choice and intent accept options.");
        }

        private void ValidateOptions()
        {
            if (options == null || options.Length < 2 || options.Length > 8)
                throw new ArgumentException("Expected 2 to 8 options.");

            var ids = new HashSet<string>(StringComparer.Ordinal);
            foreach (var option in options)
            {
                if (option == null) throw new ArgumentException("Missing option.");
                Rules.Identifier(option.id, 16, "option.id");
                if (!Rules.PlainLine(option.label, 80))
                    throw new ArgumentException("Invalid option.label (max 80).");
                if (!ids.Add(option.id)) throw new ArgumentException("Duplicate option.id.");
            }
            if (!ids.Contains(fallback)) throw new ArgumentException("fallback must be an option.id.");
        }
    }

    [Serializable]
    public sealed class CuePack
    {
        public GameCue[] cues;

        public void Validate()
        {
            if (cues == null || cues.Length == 0) throw new ArgumentException("Empty cue pack.");
            var ids = new HashSet<string>(StringComparer.Ordinal);
            for (int i = 0; i < cues.Length; i++)
            {
                var cue = cues[i];
                if (cue == null) throw new ArgumentException("Null cue at index " + i + ".");
                try { cue.Validate(); }
                catch (ArgumentException error)
                {
                    throw new ArgumentException("cues[" + i + "]: " + error.Message, error);
                }
                if (!ids.Add(cue.id)) throw new ArgumentException("Duplicate cue.id at index " + i + ".");
            }
        }

        // Return a copy so runtime edits never overwrite the authored defaults.
        public GameCue Get(string id)
        {
            foreach (var cue in cues)
                if (cue.id == id) return cue.Copy();
            throw new KeyNotFoundException("Cue not found.");
        }
    }

    internal static class Rules
    {
        internal static void Identifier(string value, int limit, string name)
        {
            if (string.IsNullOrEmpty(value) || value.Length > limit)
                throw new ArgumentException("Invalid " + name + " (max " + limit + ").");
            foreach (char c in value)
            {
                if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                    (c >= '0' && c <= '9') || c == '_' || c == '-' || c == '.') continue;
                throw new ArgumentException("Invalid characters in " + name + ".");
            }
        }

        internal static void Field(string value, int limit, string name)
        {
            if (value == null) return;
            if (value.Length > limit || !ValidUnicode(value, true))
                throw new ArgumentException("Invalid " + name + " (max " + limit + ").");
        }

        internal static bool PlainLine(string text, int limit)
        {
            return !string.IsNullOrWhiteSpace(text) && text.Length <= limit &&
                   text.IndexOf('<') < 0 && text.IndexOf('>') < 0 &&
                   !text.Contains("```") && ValidUnicode(text, false);
        }

        private static bool ValidUnicode(string value, bool multiline)
        {
            for (int i = 0; i < value.Length; i++)
            {
                char c = value[i];
                if (multiline && (c == '\n' || c == '\r' || c == '\t')) continue;
                if (char.IsControl(c) || c == '\u2028' || c == '\u2029' ||
                    (c >= '\u202a' && c <= '\u202e') || (c >= '\u2066' && c <= '\u2069'))
                    return false;
                if (!char.IsSurrogate(c)) continue;
                if (!char.IsSurrogatePair(value, i)) return false;
                i++;
            }
            return true;
        }
    }
}
