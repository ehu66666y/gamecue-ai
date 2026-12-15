using System;
using System.Text.RegularExpressions;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        /// <summary>Use only for a visible question such as "Which one should I set aside?"
        /// Bare refusals still withdraw. No state is retained across questions.</summary>
        public Result AskExclusion(string text, TurnContext frame, long tick, string offeredVerb)
        {
            var ordinary = Ask(text,frame,tick,offeredVerb);
            if (String.IsNullOrWhiteSpace(offeredVerb) || glossary == null || frame == null ||
                ordinary.Route != "cancel" && ordinary.Route != "none" ||
                String.IsNullOrWhiteSpace(text) || text.Length > 256) return ordinary;
            try
            {
                var u = Mark(Normalize(text),frame);
                if (u.Actions.Count != 0 || u.Collision || u.Names.Count > 1) return ordinary;
                if (u.Names.Count == 1 && S.ProofExcludeName.IsMatch(u.Line))
                    return Ask(u.Names[0].Alias,frame,tick,offeredVerb);
                if (u.Names.Count != 0) return ordinary;
                if (S.ProofExcludeLeft.IsMatch(u.Line)) return Ask(Queries[0],frame,tick,offeredVerb);
                if (S.ProofExcludeRight.IsMatch(u.Line)) return Ask(Queries[1],frame,tick,offeredVerb);
                return ordinary;
            }
            catch (RegexMatchTimeoutException) { return Current = Hold("timeout"); }
        }
    }
}
