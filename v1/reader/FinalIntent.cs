using System;
using System.Linq;
using System.Text.RegularExpressions;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // Read the whole message before releasing the ticket. Earlier clauses
        // can explain a choice but cannot overrule an explicit last withdrawal.
        static class Latest
        {
// V1_PATTERNS
        }

        // Validate the live frame first. A transcript that cannot authorize
        // an effect need not pass through every ranking and repair head.
        static string CheckBoundary(string text)
        {
            if (Latest.Detached.IsMatch(text))
                return Clause.Disown.IsMatch(text) ? "closing_withdrawal" : "reported_turn";
            var revoke = Latest.Veto.Match(text);
            if (!revoke.Success) revoke = Latest.Interrupt.Match(text);
            if (revoke.Success && (revoke.Index == 0 || !Latest.Reported.IsMatch(text.Substring(0,revoke.Index))))
                return "closing_withdrawal";
            if (Latest.Partial.IsMatch(text)) return "incomplete_revision";
            return Latest.Deferred.IsMatch(text) ? "await_signal" : "";
        }

        static bool SealedTurn(string boundary) => !string.IsNullOrEmpty(boundary) && boundary != "await_signal";
        Result FinishBoundary(string boundary) => Hold(boundary, boundary == "closing_withdrawal" ?
            "cancel" : boundary == "reported_turn" ? "none" : "clarify");

        internal Result Answer(string input, TurnContext context, long tick, string offeredVerb, string subject)
        {
            var reply = ReadCandidate(input, context, tick, offeredVerb, subject, out var parsed, out var normalized, out var boundary);
            if (SealedTurn(boundary) && boundary != "resolved") return reply;
            if (input == null || context == null || input.Length > 256 || input.Length == 0 ||
                reply.Reason == "invalid" || reply.Reason == "timeout" || reply.Reason == "stale" ||
                (reply.Route != "preview" && reply.Route != "none" && reply.Route != "clarify" && reply.Route != "cancel"))
                return reply;
            try
            {
                var text = normalized ?? Normalize(input);
                if (boundary == null) boundary = CheckBoundary(text);
                if (SealedTurn(boundary) && boundary != "resolved") return Current = FinishBoundary(boundary);
                if (boundary == "await_signal")
                    return reply.Route == "preview" ? Current = Hold(boundary) : reply;
                if (Clause.RejectCue.IsMatch(text))
                {
                    var guarded = OperandGuard(text, context, tick, offeredVerb ?? "", reply, ref parsed);
                    if (guarded != null) return Current = guarded;
                }
                if (boundary == "resolved" || glossary == null || text.Length > 192) return reply;
                if (Latest.Pivot.IsMatch(text) && !Latest.Indirect.IsMatch(text))
                {
                    var part = text;
                    if (reply.Reason == "alias_collision" || Latest.Barrier.IsMatch(text))
                    {
                        var start = Latest.Fresh.Match(text);
                        if (!start.Success) return reply;
                        part = text.Substring(start.Index + start.Length);
                        if (Latest.Barrier.IsMatch(part)) return reply;
                    }
                    var scoped = (parsed == null || part != text) ? Mark(part, context) : parsed;
                    var edit = FinalReplacement(scoped, part, context, tick, reply);
                    if (edit != null) return Current = edit;
                }
                if (reply.Reason == "alias_collision") return reply;
                if (reply.Route == "cancel" && reply.Reason == "withdrawn" && string.IsNullOrEmpty(subject))
                {
                    var unresolved = parsed ?? Mark(text, context);
                    if (unresolved.Actions.Count == 1 &&
                        (unresolved.Names.Count == 0 && Latest.Unbound.IsMatch(unresolved.Line) ||
                         Latest.Precaution.IsMatch(unresolved.Line) && glossary.Missing(text, context)))
                        return Current = Hold("request_without_topic");
                }
                if (reply.Route != "preview" && reply.Reason != "final_withdrawal" &&
                    reply.Reason != "withdrawn_tail" && reply.Reason != "last_sentence" &&
                    reply.Reason != "group_withdrawal" && reply.Reason != "closing_withdrawal" &&
                    reply.Reason != "unavailable" && reply.Reason != "not_available" &&
                    reply.Reason != "unseen_landmark" && reply.Reason != "missing_selection" &&
                    reply.Reason != "condition_unverified" && reply.Reason != "pending_authorization")
                {
                    if (parsed == null && (text.Contains(",") || text.Contains("."))) parsed = Mark(text, context);
                    if (parsed != null)
                    {
                        var recovered = SecondReading(parsed, text, context, tick, offeredVerb ?? "", subject ?? "");
                        if (recovered != null) return Current = recovered;
                    }
                }
                return reply;
            }
            catch (RegexMatchTimeoutException) { return ExpireRead(input); }
        }

        Result FinalReplacement(Utterance u, string text, TurnContext frame, long tick, Result candidate)
        {
            if (u.Actions.Count == 0 || u.Names.Count == 0) return null;
            var change = Latest.Replace.Match(u.Line);
            if (!change.Success) return null;
            var op = u.Actions[u.Actions.Count - 1];
            var name = u.Names[u.Names.Count - 1];
            if (op.Position < change.Index || name.Position < change.Index ||
                op.Ids.Count != 1 || name.Ids.Count != 1 || u.Line.IndexOf('\0') >= 0 ||
                glossary.Missing(text, frame))
                return Hold("unresolved_replacement");
            var verb = op.Ids.First();
            var id = name.Ids.First();
            if (candidate.Route == "preview" && candidate.Verb == verb && candidate.TargetId == id)
                return candidate;
            return BindEditPair(verb, id, "last_complete_request", text, frame, tick);
        }
    }
}
