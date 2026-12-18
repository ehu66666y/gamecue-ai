using System;
using System.Linq;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // A clarification may carry an offered action, never a conflicting one.
        internal bool SameOperation(string text, TurnContext frame, string prior, string reason)
        {
            if (string.IsNullOrEmpty(text) || text.Length > 256) return false;
            var turn = Mark(Normalize(text),frame);
            if ((reason == "pending_choice" || reason == "narrow_the_choice") &&
                (turn.Names.Count != 1 || turn.Names[0].Ids.Count <= 1 || turn.Actions.Count != 0)) return false;
            return turn.Line.IndexOf('\0') < 0 && turn.Verbs.All(v => v == prior);
        }

        internal long DialogueEpoch => live.CurrentEpoch;
        internal object DialogueVocabulary => glossary;
        internal bool HasVerb(string key) => !string.IsNullOrEmpty(key) &&
            vocabulary.Any(x => x.role == Verb && x.key == key);
    }

    /// <summary>One game-thread stream. A draft invalidates old work before transcription finishes.</summary>
    public sealed class DialoguePort
    {
        public sealed class Draft { internal Draft() {} }

        readonly SpeechReader reader;
        readonly CommandPort commands;
        readonly Func<TurnContext> observe;
        readonly string actor;
        readonly int horizon;
        TurnContext topic, initial, reading;
        string verb = "", subject = "";
        object vocabulary;
        Draft draft;
        int remaining;
        long last = -1, expires, received, epoch;
        bool busy, stopped;

        public CommandPort.View Pending => commands.Pending;
        public bool Running => commands.Running;

        /// <param name="window">Ticks from the original question or the first preview. Follow-ups cannot extend this window.</param>
        public DialoguePort(SpeechReader reader, string actor, Func<TurnContext> observe,
            Func<Interaction,string> check, Func<Interaction,bool> applyAndVerify, int window = 180)
        {
            if (window < 1 || window > 36000) throw new ArgumentOutOfRangeException(nameof(window));
            this.reader = reader ?? throw new ArgumentNullException(nameof(reader));
            this.actor = actor ?? throw new ArgumentNullException(nameof(actor));
            this.observe = observe ?? throw new ArgumentNullException(nameof(observe));
            horizon = window;
            epoch = reader.DialogueEpoch;
            vocabulary = reader.DialogueVocabulary;
            commands = new CommandPort(reader, Read, check, applyAndVerify);
        }

        TurnContext Read()
        {
            var frame = reading ?? observe();
            return stopped || frame == null || frame.Actor != actor || epoch != reader.DialogueEpoch ||
                vocabulary != reader.DialogueVocabulary ? null : frame;
        }

        void Forget() { verb = subject = ""; remaining = 0; topic = null; }
        public void Stop()
        {
            stopped = true;
            draft = null;
            initial = null;
            reading = null;
            Forget();
            commands.Stop();
        }

        // Manual stop can always run. A nested intent must not re-open a callback.
        bool Enter(long tick)
        {
            if (busy) { Stop(); return false; }
            if (epoch != reader.DialogueEpoch || vocabulary != reader.DialogueVocabulary)
            {
                Stop();
                if (epoch != reader.DialogueEpoch) last = -1;
                epoch = reader.DialogueEpoch;
                vocabulary = reader.DialogueVocabulary;
            }
            if (tick < 0 || tick < last || tick > long.MaxValue - horizon) { Stop(); return false; }
            if (tick >= expires) Forget();
            last = tick;
            stopped = false;
            busy = true;
            return true;
        }

        /// <summary>Make a question available, never grant a target. No transcript or answer is saved.</summary>
        public bool Offer(string action, long tick)
        {
            Stop();
            if (!reader.HasVerb(action) || !Enter(tick)) return false;
            try
            {
                var frame = Read();
                if (frame == null || !frame.Items.Any(x => x.Verbs.Contains(action))) return false;
                verb = action;
                topic = frame;
                expires = tick + horizon;
                remaining = 3;
                return true;
            }
            finally { busy = false; }
        }

        /// <summary>Call at input onset. Take the exact handle through asynchronous recognition.</summary>
        public Draft Begin(long tick)
        {
            if (!Enter(tick)) return null;
            commands.Stop();
            initial = null;
            draft = null;
            try
            {
                var frame = Read();
                if (frame == null) return null;
                if (topic != null && !topic.Matches(frame)) Forget();
                received = tick;
                initial = frame;
                return draft = new Draft();
            }
            finally
            {
                busy = false;
                if (draft == null) Stop();
            }
        }

        public CommandPort.View Ask(string text, long tick) => Submit(Begin(tick),text,tick);

        /// <summary>Out-of-order drafts cannot cancel or replace a newer decision.</summary>
        public CommandPort.View Submit(Draft handle, string text, long tick)
        {
            if (handle == null || handle != draft || !Enter(tick)) return new CommandPort.View(null);
            bool keep = false;
            try
            {
                if (handle != draft || initial == null || tick-received >= horizon) return new CommandPort.View(null);
                draft = null;
                reading = Read();
                if (stopped || reading == null || !initial.Matches(reading)) return new CommandPort.View(null);
                initial = null;
                string prior = topic != null && remaining > 0 && topic.Matches(reading) ? verb : "";
                var next = commands.Reply(text,tick,prior,prior == "" ? "" : subject);
                subject = "";
                if (stopped || next.Route == "stale" || epoch != reader.DialogueEpoch) return new CommandPort.View(null);
                keep = true;
                if (next.Route == "preview")
                {
                    if (prior == "") { expires = tick+horizon; remaining = 2; }
                    else --remaining;
                    topic = reading;
                    verb = next.Verb;
                    subject = next.TargetId;
                }
                else if (prior != "" && next.Route == "clarify" &&
                        (next.Reason == "ambiguous" || next.Reason == "which_object" ||
                         next.Reason == "shared_name" || next.Reason == "needs_target" ||
                         next.Reason == "unfinished_edit" || next.Reason == "no_target" ||
                         next.Reason == "pending_object" || next.Reason == "multiple_candidates" ||
                         next.Reason == "ambiguous_reference" || next.Reason == "pending_choice" ||
                         next.Reason == "narrow_the_choice") &&
                        reader.SameOperation(text,reading,prior,next.Reason))
                    --remaining;
                else Forget();
                if (remaining <= 0) Forget();
                return next;
            }
            finally
            {
                busy = false;
                reading = null;
                if (!keep) Stop();
            }
        }

        public bool Confirm(CommandPort.View displayed, long tick) => Transition(displayed,tick,false);
        public bool Settle(CommandPort.View displayed, long tick) => Transition(displayed,tick,true);

        bool Transition(CommandPort.View displayed, long tick, bool settling)
        {
            if (displayed == null || displayed != commands.Pending || commands.Running != settling) return false;
            if (tick >= expires) { Stop(); return false; }
            if (!Enter(tick)) return false;
            bool keep = false;
            try
            {
                if (settling) return commands.Settle(displayed,tick) && !stopped;
                return keep = commands.Confirm(displayed,tick) && !stopped;
            }
            finally { busy = false; if (!keep) Stop(); }
        }
    }
}
