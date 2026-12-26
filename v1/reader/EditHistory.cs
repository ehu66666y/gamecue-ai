using System;
using System.Collections.Generic;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class DialoguePort
    {
        // Only IDs of distinct, still pending choices. No tokens, presenter objects,
        // speech, callbacks, authorizations, save data or cross-actor information.
        struct Choice
        {
            internal string Verb, Target;
        }

        readonly List<Choice> trail = new List<Choice>(3);
        int followups = 2;

        /// <summary>Set the number of replies in one fixed time window. Revokes outstanding work.</summary>
        public bool ConfigureEdits(int limit)
        {
            Stop();
            if (busy || limit < 2 || limit > 16) return false;
            followups = limit;
            return true;
        }

        /// <summary>Request a fresh preview. Always check the returned view.</summary>
        public CommandPort.View RevisitPrevious(long tick) => Ask("restore my previous choice", tick);
        public CommandPort.View RevisitFirst(long tick) => Ask("restore my original choice", tick);

        CommandPort.View ReadEdit(string text, long tick, string prior)
        {
            string edit = SpeechReader.EditWord(text);
            if (edit == "")
                return commands.Reply(text, tick, prior, prior == "" ? "" : subject);
            if (edit == "cancel")
                return new CommandPort.View(new SpeechReader.Result("cancel", "withdraw_edit"));

            // Begin already retired the old receipt. An absent history may not
            // be interpreted as a spatial or ordinal selection from the room.
            if (prior == "" || subject == "" || trail.Count < 2)
                return new CommandPort.View(new SpeechReader.Result("clarify", "no_previous_choice"));
            int index = edit == "first" ? 0 : trail.Count - 2;
            var back = trail[index];
            trail.RemoveRange(index + 1, trail.Count - index - 1);
            return commands.Reply(text, tick, back.Verb, "", back.Target);
        }

        void Remember(CommandPort.View choice)
        {
            if (trail.Count > 0)
            {
                var lastChoice = trail[trail.Count - 1];
                if (lastChoice.Verb == choice.Verb && lastChoice.Target == choice.TargetId) return;
            }
            trail.Add(new Choice { Verb = choice.Verb, Target = choice.TargetId });
        }
    }

    public sealed partial class SpeechReader
    {
        static readonly Dictionary<string, string> EditWords = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            // EDIT_WORDS
        };

        internal static string EditWord(string text)
        {
            if (string.IsNullOrEmpty(text) || text.Length > 96) return "";
            string clean = text.Trim().TrimEnd('!', '.', '！', '。').TrimEnd().ToLowerInvariant();
            return EditWords.TryGetValue(clean, out string value) ? value : "";
        }

        internal bool CanEnterDialogue(long tick) => live.CanEnterDialogue(tick);
        internal bool Owns(Result shown) => shown != null && shown == Current && live.Owns(shown.Receipt);
        internal bool LimitPreview(long until) => Owns(Current) && live.LimitPreview(until);

        internal Result RevisitPreview(TurnContext frame, long tick, string op, string id)
        {
            // The matching topic already identified an instance. Its display name
            // may be shared by several actors or may itself sound like a command.
            // Issue checks the declared action and the current observation again.
            return Current = new Result(live.Issue(frame, tick, op, id, "revisit_choice"));
        }
    }
}
