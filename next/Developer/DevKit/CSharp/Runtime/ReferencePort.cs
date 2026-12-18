using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        internal long CurrentEpoch => live.CurrentEpoch;
        internal long CurrentTick => live.CurrentTick;

        // Called only on the same already-validated input that returned
        // missing_reference or missing_axis. An English or Chinese whole-turn
        // relative expression is required before consulting anchor geometry.
        internal string RelativeAction(string text, TurnContext frame, string offered)
        {
            try
            {
                if (glossary!=null && glossary.Missing(text,frame)) return "";
                var u = Mark(Normalize(text),frame);
                if (u.Collision || u.Names.Count != 0 || u.Actions.Count > 1 ||
                    !SpeechSignals.EdgeRelative.IsMatch(u.Line)) return "";
                if (u.Actions.Count == 0) return offered;
                string action = u.Verbs.Single();
                return offered == "" || offered == action ? action : "";
            }
            catch (RegexMatchTimeoutException) { return ""; }
        }
    }

    /// <summary>
    /// Optional single-actor adapter for object-relative requests. Bind it to
    /// an exclusive reader and a single game thread. A question, a preview, a
    /// reservation and a verified effect are distinct states.
    /// </summary>
    public sealed class ReferencePort
    {
        public sealed class View
        {
            public string Route { get; }
            public string Reason { get; }
            public string Verb { get; }
            public string TargetId { get; }
            public IReadOnlyList<string> Options { get; }
            internal View(string route, string reason, CommandPort.View preview = null, string[] options = null)
            {
                Route = route;
                Reason = reason;
                Verb = preview?.Verb ?? "";
                TargetId = preview?.TargetId ?? "";
                Options = Array.AsReadOnly(options ?? Array.Empty<string>());
            }
        }

        readonly SpeechReader reader;
        readonly CommandPort port;
        readonly Func<ReferenceFrame> observe;
        ReferenceFrame bound, sampled;
        CommandPort.View receipt;
        string verb;
        long now = -1;
        long epoch;
        bool busy, stopped;
        public View Pending { get; private set; }
        public bool Running => port.Running;

        public ReferencePort(SpeechReader reader, Func<ReferenceFrame> observe,
            Func<Interaction,string> check, Func<Interaction,bool> applyAndVerify)
        {
            this.reader = reader ?? throw new ArgumentNullException(nameof(reader));
            this.observe = observe ?? throw new ArgumentNullException(nameof(observe));
            if (check == null) throw new ArgumentNullException(nameof(check));
            port = new CommandPort(reader, Read, interaction => {
                string reason = check(interaction);
                if (reason != "" || stopped) return reason != "" ? reason : "cancelled";
                return Read() != null ? "" : "changed";
            }, applyAndVerify);
        }

        public void Stop()
        {
            stopped = true;
            sampled = bound = null;
            Pending = null;
            receipt = null;
            verb = "";
            port.Stop();
        }

        TurnContext Read()
        {
            if (stopped) return null;
            sampled = observe();
            if (stopped || reader.CurrentEpoch != epoch || now < reader.CurrentTick ||
                sampled == null || !sampled.Fresh(now) ||
                bound != null && !bound.Matches(sampled)) return null;
            return sampled.Context;
        }

        View Reject(string reason, string route = "stale")
        {
            Stop();
            return new View(route,reason);
        }

        bool Start(long tick)
        {
            if (busy || tick < 0 || tick < now) { Stop(); return false; }
            busy = true;
            now = tick;
            stopped = false;
            return true;
        }

        /// <summary>Any new input retires the old question, preview or reservation.</summary>
        public View Ask(string text, long tick, string offeredVerb = "")
        {
            Stop();
            if (!Start(tick)) return new View("stale","invalid_tick");
            try
            {
                epoch = reader.CurrentEpoch;
                var shown = port.Ask(text,tick,offeredVerb);
                if (stopped || sampled == null) return Reject(shown.Reason);
                bound = sampled;
                if (shown.Route == "preview")
                {
                    receipt = shown;
                    return Pending = new View("preview",shown.Reason,shown);
                }
                if (shown.Route != "clarify" || (shown.Reason != "missing_reference" &&
                    shown.Reason != "missing_axis"))
                    return Reject(shown.Reason,shown.Route);
                verb = reader.RelativeAction(text,bound.Context,offeredVerb ?? "");
                if (verb == "") return Reject(shown.Reason,"clarify");
                return Resolve("");
            }
            catch { Stop(); throw; }
            finally { busy = false; }
        }

        View Resolve(string anchor)
        {
            var selection = bound.Resolve(verb,anchor);
            if (selection.Reason == "relative_nearest") return Propose(selection.Options[0]);
            if (selection.Options.Length == 0) return Reject(selection.Reason,"clarify");
            return Pending = new View("clarify",selection.Reason,null,selection.Options);
        }

        View Propose(string target)
        {
            // Re-read the public label through the ordinary gate. A shared,
            // missing, stale or action-like label cannot mint a custom ticket.
            var shown = port.Ask(bound.Label(target),now,verb);
            if (stopped || shown.Route == "stale") return Reject("changed");
            if (shown.Route != "preview" || shown.TargetId != target || shown.Verb != verb)
                return Reject("unconfirmed","clarify");
            receipt = shown;
            return Pending = new View("preview","relative_nearest",shown);
        }

        /// <summary>Explicit selection from the exact question shown to the player.</summary>
        public View Select(View question, string id, long tick)
        {
            if (busy) return Reject("reentrant");
            if (question == null || Pending != question || question.Route != "clarify")
                return new View("stale","old_question");
            if (!Start(tick)) return new View("stale","invalid_tick");
            try
            {
                if (!question.Options.Contains(id) || Read() == null) return Reject("changed");
                Pending = null;
                return question.Reason == "which_reference" ? Resolve(id) : Propose(id);
            }
            catch { Stop(); throw; }
            finally { busy = false; }
        }

        public bool Confirm(View displayed, long tick) => Advance(displayed,tick,false);
        public bool Settle(View displayed, long tick) => Advance(displayed,tick,true);

        bool Advance(View displayed, long tick, bool settle)
        {
            if (busy) { Stop(); return false; }
            if (displayed == null || displayed != Pending || displayed.Route != "preview" ||
                Running != settle || !Start(tick)) return false;
            bool keep = false;
            try
            {
                if (settle) return port.Settle(receipt,tick) && !stopped;
                keep = port.Confirm(receipt,tick) && !stopped;
                return keep;
            }
            finally
            {
                busy = false;
                if (!keep) Stop();
            }
        }
    }
}
