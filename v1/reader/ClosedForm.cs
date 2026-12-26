namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // The first read has already checked the clock, live permissions,
        // missing aliases and controls. Skip discourse repair only if the
        // final literal slots and the preview agree, with no residual text.
        static bool ClosedForm(Result shown, Utterance u, string offered, string subject)
        {
            if (u == null || u.Collision || u.Line.Length > 96 || !shown.CanConfirm) return false;
            int a = u.Actions.Count, n = u.Names.Count;
            if (a > 2 || n > 2 || (a == 0 && n == 0) ||
                (a == 0 ? offered != shown.Verb : !u.Actions[a-1].Ids.Contains(shown.Verb)) ||
                (n == 0 ? subject != shown.TargetId : !u.Names[n-1].Ids.Contains(shown.TargetId))) return false;
            if (a > 1 || n > 1) return Latest.Correction.IsMatch(u.Line) || Clause.CorrectionEnd.IsMatch(u.Line);
            if (a == 0) return Latest.Choice.IsMatch(u.Line);
            if (n == 0) return Latest.Pronoun.IsMatch(u.Line);
            return Latest.Simple.IsMatch(u.Line);
        }
    }
}
