using System;
using System.Linq;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // These models were fitted on related data. A majority is NOT a
        // probability. It can withhold an interpretation, never invent a slot.
        static bool RequestVote(double[] scores) =>
            scores[0] >= Math.Max(scores[1], Math.Max(scores[2], scores[3])) + 0.20;

        bool Supported(Utterance u, string offered, string subject)
        {
            int phase = subject.Length > 0 ? 2 : offered.Length > 0 ? 1 : 0;
            int votes = RequestVote(Request.Scores(u.Line, phase, false)) ? 1 : 0;
            if (RequestVote(SpeechActHead.Shared.Scores(u.Line, phase, false))) votes++;
            if (votes == 2) return true;
            double[] prior = head.Scores(u.Line, offered != "", true);
            if (prior[0] >= Other(prior,0) + 0.20) votes++;
            if (prior[5] >= Other(prior,5) + 0.20) votes++;
            return votes >= 2;
        }

        // Every positive form is anchored over masked spans. Unrecognized
        // predicates, ambiguous aliases and unknown landmarks cannot be rescued
        // merely because the preceding request has an outstanding verb.
        Result SecondReading(Utterance u, string text, TurnContext frame, long tick, string offered, string subject)
        {
            string line = u.Line;
            int a = u.Actions.Count, n = u.Names.Count;
            if (u.Collision || n > 2 || a > 2 || line.Length > 112 || line.Length < 4 ||
                (a == 0 && offered == "") || (n == 0 && a == 0 && line.Length < 6)) return null;
            bool direct = n > 0 && a > 0 && u.Targets.Count == 1 && u.Verbs.Count == 1 &&
                Latest.Direct.IsMatch(line);
            bool select = n == 1 && a == 0 && offered != "" && Latest.Selection.IsMatch(line);
            bool axis = n == 0 && a <= 1 && Latest.Point.IsMatch(line);
            bool amend = !direct && !select && !axis && (n > 0 || subject != "") &&
                Latest.Amend.IsMatch(line);
            if (!direct && !select && !axis && !amend) return null;
            if (Latest.Indirect.IsMatch(line) || Latest.Danger.IsMatch(line) ||
                glossary.Missing(text, frame) || !Supported(u, offered, subject)) return null;

            string op = a == 0 ? offered : u.Actions[a-1].Ids.First();
            if (axis)
            {
                int direction = Request.Direction(line);
                if (direction < 0) return null;
                var fresh = live.Ask(Queries[direction], frame, tick, op);
                if (fresh.Route == "preview" && fresh.Verb == op && fresh.Reason == Reasons[direction])
                    return new Result(fresh, "scoped_direction");
                return Hold("unresolved_direction");
            }
            string id = n == 0 ? subject : u.Names[n-1].Ids.First();
            if (amend && n > 0)
            {
                if (a == 1 && n == 2 && Latest.ExcludeLast.IsMatch(line))
                    id = u.Names[0].Ids.First();
                else if (a > 0 && n == 1 && Latest.RejectedName.IsMatch(line))
                    return null;
            }
            if (id == "" || op == "") return null;
            return BindEditPair(op, id, direct ? "scoped_request" : select ? "scoped_choice" : "scoped_revision",
                text, frame, tick);
        }
    }
}
