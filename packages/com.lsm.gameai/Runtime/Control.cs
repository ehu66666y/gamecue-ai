using System;

namespace LSM.GameAI
{
    // The engine owns the action table. Only id and label are sent to the text model.
    [Serializable]
    public sealed class ControlOption
    {
        public string id;
        public string label;
        public string action;
        public string targetId;
        public float pace;

        internal void Validate(bool fallback)
        {
            bool moving = action == "walk" || action == "run" || action == "follow";
            bool stopped = action == "stop" || action == "idle";
            if (!moving && !stopped && action != "face" && action != "interact")
                throw new ArgumentException("Unknown control action.");
            if (fallback && !stopped)
                throw new ArgumentException("Control fallback must be stop or idle.");
            if (moving ? !(pace > 0 && pace <= 1) : pace != 0)
                throw new ArgumentException("Movement requires pace in (0, 1]. Other actions require zero.");
            if (!stopped) Rules.Identifier(targetId, 64, "targetId");
            else if (targetId != null) throw new ArgumentException("Stop and idle have no target.");
        }

        internal ControlOption Copy() => (ControlOption)MemberwiseClone();
    }

    [Serializable]
    public sealed class ControlRequest
    {
        public string id;
        public string actorId;
        public int revision;
        public string language;
        public string context;
        public string input;
        public string[] haltOn;
        public string fallback;
        public ControlOption[] options;

        public void Validate() => ToCue();

        internal bool ShouldHalt()
        {
            if (haltOn == null || input == null) return false;
            foreach (var phrase in haltOn)
                if (input.IndexOf(phrase, StringComparison.OrdinalIgnoreCase) >= 0) return true;
            return false;
        }

        internal GameCue ToCue()
        {
            Rules.Identifier(actorId, 64, "actorId");
            if (revision < 0) throw new ArgumentException("Negative control revision.");
            if (haltOn != null)
            {
                if (haltOn.Length > 32) throw new ArgumentException("Too many halt phrases.");
                foreach (var phrase in haltOn)
                    if (!Rules.PlainLine(phrase, 48)) throw new ArgumentException("Invalid halt phrase.");
            }
            if (options == null || options.Length < 2 || options.Length > 8)
                throw new ArgumentException("Expected 2 to 8 control options.");
            var cue = new GameCue
            {
                id = id, kind = GameTask.Choice, language = language, context = context,
                input = input, fallback = fallback, options = new GameOption[options.Length]
            };
            for (int i = 0; i < options.Length; ++i)
            {
                var option = options[i] ?? throw new ArgumentException("Missing control option.");
                option.Validate(option.id == fallback);
                cue.options[i] = new GameOption { id = option.id, label = option.label };
            }
            cue.Validate();
            return cue;
        }

        internal ControlRequest Copy()
        {
            var copy = (ControlRequest)MemberwiseClone();
            copy.haltOn = (string[])haltOn?.Clone();
            copy.options = Array.ConvertAll(options, item => item.Copy());
            return copy;
        }
    }

    public sealed class ControlReply
    {
        public string Id { get; }
        public string ActorId { get; }
        public int Revision { get; }
        public string ChoiceId { get; }
        public string Action { get; }
        public string TargetId { get; }
        public float Pace { get; }
        public string Source { get; }
        public string Tier { get; }
        public ReplyReason Reason { get; }
        public ReplyReason? GenerationFailure { get; }
        public long ElapsedMs { get; }

        public bool IsCurrent(string actorId, int revision) => ActorId == actorId && Revision == revision;

        internal ControlReply(ControlRequest snapshot, GameReply decision)
        {
            var selected = Array.Find(snapshot.options, option => option.id == decision.ChoiceId)
                ?? throw new InvalidOperationException("Choice outside the control table.");
            Id = snapshot.id;
            ActorId = snapshot.actorId;
            Revision = snapshot.revision;
            ChoiceId = selected.id;
            Action = selected.action;
            TargetId = selected.targetId;
            Pace = selected.pace;
            Source = decision.Source;
            Tier = decision.Tier;
            Reason = decision.Reason;
            GenerationFailure = decision.GenerationFailure;
            ElapsedMs = decision.ElapsedMs;
        }
    }
}
