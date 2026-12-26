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
            if (text.Length <= 192)
            {
                if (Clause.KeepPrior.IsMatch(text)) return "prior_unconfirmed";
                if (Clause.CancelPrior.IsMatch(text)) return "closing_withdrawal";
                if (Clause.EarlierTask.IsMatch(text)) return "prior_disposition";
            }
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
            if (input == null || context == null || input.Length > 256 || input.Length == 0 ||
                reply.Reason == "invalid" || reply.Reason == "timeout" || reply.Reason == "stale" ||
                (reply.Route != "preview" && reply.Route != "none" && reply.Route != "clarify" && reply.Route != "cancel"))
                return reply;
            try
            {
                var text = normalized ?? Normalize(input);
                if (boundary == null) boundary = CheckBoundary(text);
                // A postponed previous task cannot grant permission for a
                // replacement. Prove a complete new request on the live turn
                // before overriding a stop that belongs to the previous one.
                if (boundary == "prior_disposition")
                {
                    var choice = parsed ?? Mark(text,context);
                    if (Clause.RejectBoth.IsMatch(choice.Line))
                        return Current = Hold("closing_withdrawal","cancel");
                    if (choice.Collision || reply.Reason == "alias_collision")
                        return Current = Hold("unresolved_replacement");
                    if (choice.Actions.Count != 1 || choice.Names.Count != 1 ||
                        choice.Verbs.Count != 1 || choice.Targets.Count != 1 ||
                        !Clause.NewRequest.IsMatch(choice.Line))
                        return Current = Hold("unclear_prior_scope");
                    var id = choice.Targets.First();
                    var verb = choice.Verbs.First();
                    if (string.IsNullOrEmpty(offeredVerb) || string.IsNullOrEmpty(subject) ||
                        (id == subject && verb == offeredVerb))
                        return Current = Hold("unclear_prior_scope");
                    return Current = BindEditPair(verb,id,"replaces_deferred",text,context,tick);
                }
                if ((boundary == "" || boundary == "reported_turn" || boundary == "resolved") &&
                    normalized != null && text.Length <= 192 && Clause.QuoteHint.IsMatch(text))
                {
                    if (parsed == null) parsed = Mark(text,context);
                    var fresh = AfterQuote(parsed,text,context,tick,reply);
                    if (fresh != null) return Current = fresh;
                }
                if (boundary == "incomplete_revision" && glossary != null && text.Length <= 192 &&
                    !string.IsNullOrEmpty(subject) && !string.IsNullOrEmpty(offeredVerb) &&
                    reply.Reason != "alias_collision")
                {
                    var corrected = parsed ?? Mark(text,context);
                    if (!corrected.Collision && corrected.Names.Count == 1 && corrected.Actions.Count == 0 &&
                        !corrected.Targets.Contains(subject) && Clause.CleftEdit.IsMatch(corrected.Line))
                        return Current = BindEditPair(offeredVerb,corrected.Targets.First(),"clarified_subject",text,context,tick);
                }
                if (SealedTurn(boundary) && boundary != "resolved") return Current = FinishBoundary(boundary);
                if ((boundary == "" || boundary == "await_signal") && glossary != null &&
                    string.IsNullOrEmpty(subject) && string.IsNullOrEmpty(offeredVerb) &&
                    text.Length <= 192 && Clause.OutcomeHint.IsMatch(text))
                {
                    if (parsed == null) parsed = Mark(text,context);
                    var effect = OutcomeRequest(parsed,text,context,tick,reply,boundary == "await_signal");
                    if (effect != null) return Current = effect;
                }
                if (boundary == "await_signal")
                {
                    // Defer only the old operation when the player explicitly
                    // names both duties in the same unexpired dialogue.
                    if (glossary != null && !string.IsNullOrEmpty(subject) && !string.IsNullOrEmpty(offeredVerb) &&
                        text.Length <= 192 && text.Contains("再") && Clause.ResumeHint.IsMatch(text))
                    {
                        var shift = parsed ?? Mark(text,context);
                        if (shift.Names.Count == 0 && shift.Actions.Count == 2 &&
                            Clause.DeferPriorOperator.IsMatch(shift.Line))
                        {
                            var result = ResumeRequest(shift,text,context,tick,offeredVerb,subject,reply);
                            if (result != null) return Current = result;
                        }
                    }
                    if (reply.Reason == "deferred" && string.IsNullOrEmpty(subject) &&
                        string.IsNullOrEmpty(offeredVerb) && Clause.LaterTask.IsMatch(text))
                        return Current = Hold(boundary);
                    return reply.Route == "preview" ? Current = Hold(boundary) : reply;
                }
                if (reply.Route == "cancel" && Clause.AsideHint.IsMatch(text) && Clause.Aside.IsMatch(text))
                    return Current = Hold("background_statement","none");
                if (Clause.StanceHint.IsMatch(text))
                {
                    if (Clause.NoAuthority.IsMatch(text)) return Current = Hold("withheld_permission","cancel");
                    // A withdrawal is already binding. Do not let a later
                    // clause recovery resurrect speech the speaker disowned.
                    if (Clause.Framing.IsMatch(text))
                        return Current = reply.Route == "cancel" ? reply : Hold("staged_speech","none");
                    if (Clause.Undecided.IsMatch(text))
                        return Current = reply.Route == "cancel" ? reply : Hold("speaker_undecided");
                }
                if (Clause.ModeHint.IsMatch(text))
                {
                    if (parsed == null) parsed = Mark(text,context);
                    if (parsed.Actions.Count > 0)
                    {
                        var polarity = GuardPredicate(parsed,text,context,tick,reply);
                        if (polarity != null) return Current = polarity;
                    }
                }
                if (text.Length <= 192 && glossary != null && Clause.ResumeHint.IsMatch(text))
                {
                    if (parsed == null) parsed = Mark(text,context);
                    var resumed = ResumeRequest(parsed,text,context,tick,offeredVerb ?? "",subject ?? "",reply);
                    if (resumed != null) return Current = resumed;
                }
                if (Clause.RolesHint.IsMatch(text) || Clause.AllocationHint.IsMatch(text) || Clause.BackgroundHint.IsMatch(text))
                {
                    if (parsed == null) parsed = Mark(text,context);
                    var role = ReadRoles(parsed,text,context,tick,offeredVerb ?? "",subject ?? "",reply);
                    if (role != null) return Current = role;
                }
                if (!string.IsNullOrEmpty(subject) && !string.IsNullOrEmpty(offeredVerb) &&
                    Clause.CarryHint.IsMatch(text))
                {
                    if (parsed == null) parsed = Mark(text,context);
                    var change = ChangeChoice(parsed,text,context,tick,offeredVerb,subject,reply);
                    if (change != null) return Current = change;
                }
                if (Clause.RejectCue.IsMatch(text))
                {
                    var guarded = OperandGuard(text, context, tick, offeredVerb ?? "", reply, ref parsed);
                    if (guarded != null) return Current = guarded;
                }
                if (Clause.Reconsider.IsMatch(text))
                {
                    var corrected = Reconsider(text, context, tick, offeredVerb ?? "", subject ?? "", reply, ref parsed);
                    if (corrected != null) return Current = corrected;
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
