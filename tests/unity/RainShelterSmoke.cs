using System;
using System.Collections.Generic;
using System.Linq;
using LSM.GameAI;
using LSM.GameAI.Unity;

// Managed test. Sensor geometry and the ledger are real. Only the host's
// collider result and object handles are supplied here instead of Unity APIs.
static class RainShelterSmoke
{
    sealed class Pier
    {
        readonly PerceptionCone cone = new PerceptionCone(8, 94, 9, 1);
        readonly string[] ids = { "red", "blue" };
        internal readonly long[] generation = { 1, 2 };
        internal readonly object[] objects = { new object(), new object() };
        internal readonly bool[] opened = new bool[2];
        internal bool closed = true, turned, far, permitted = true, replay, failed;
        internal int effects;
        internal readonly RainShelterSession room;

        internal Pier()
        {
            room = new RainShelterSession(Scan, id => objects[Array.IndexOf(ids, id)], command =>
            {
                ++effects;
                if (failed) return false;
                opened[Array.IndexOf(ids, command.Target.Id)] = true;
                return true;
            });
            room.Chime();
        }

        internal void Raise()
        {
            closed = false;
            room.Changed(false);
        }

        PerceptionFrame Scan(RainShelterSession state, bool pulse)
        {
            if (replay) return state.View;
            var evidence = new List<Percept>();
            var live = new List<ObservedItem>();
            float facing = turned ? -1 : 1;
            float z = far ? -4 : -1.95f;
            for (int i = 0; i < ids.Length; ++i)
            {
                var item = new ObservedItem(ids[i], generation[i], ids[i], new[] { "open" }, new[] { "umbrella" });
                var sight = cone.See(item, (2.2f - z) * facing, (i == 0 ? -1.85f : 1.85f) * facing,
                    permitted && !opened[i], closed, .12f);
                if (sight == null) continue;
                evidence.Add(sight);
                if (sight.Item != null) live.Add(sight.Item);
            }
            if (pulse) evidence.Add(cone.Hear((2.15f - z) * facing, -2.84f * facing, closed, 100, .06f));
            return state.Senses.Sample(RainShelterSession.Actor, state.Epoch, state.Revision, state.Tick,
                state.Sequence, evidence.ToArray(), live.ToArray());
        }
    }

    static int checks;
    static void Check(bool ok, string message)
    {
        ++checks;
        if (!ok) throw new Exception(message);
    }

    static void Senses()
    {
        var p = new Pier();
        var r = p.room;
        Check(r.View.Items.Length == 0 && r.View.Next == "listen", "A sound must not identify a target.");
        Check(r.Sound.Item == null && r.Sound.Direction == "unknown" && r.Sound.Strength > 0 &&
            r.Sound.Strength < Percept.Localized, "Blocked chime leaked a direction.");
        Check(!r.Preview("red") && r.Current == null, "A hidden requested color became actionable.");
        r.Advance(25);
        Check(r.Sound == null && r.View.Cues.Count == 0, "The pulse was retagged.");
        p.Raise();
        Check(r.View.Items.Length == 2 && r.View.Next == "ask", "Two visible umbrellas should require a choice.");
        r.Chime();
        Check(r.View.ForSignal().Items.Length == 0 && r.Sound.Direction == "left", "Sound identified a visible umbrella.");
        Check(!r.Preview("") && r.Status == "choose", "A blank choice guessed a target.");
        p.far = true;
        r.Changed(false);
        Check(r.View.Items.Length == 0 && r.View.Cues.Count == 2 && r.View.Cues.All(c => c.Kind == "glimpse" && c.Item == null),
            "A weak silhouette kept its identity.");
        Check(!r.Preview("blue"), "A glimpse could be opened.");
        p.turned = true;
        r.Changed(false);
        Check(r.View.Next == "reobserve" && r.View.Items.Length == 0, "Memory restored identity after turning.");
        r.Advance(104);
        Check(r.View.Age == 79 && r.View.Confidence > 0, "Last sight expired early.");
        r.Advance(105);
        Check(r.View.MemoryCount == 0 && r.View.Next == "abstain", "An 8-second trace remained active.");
    }

    static void Revoke(Action<Pier> change, string why)
    {
        var p = new Pier();
        p.Raise();
        var r = p.room;
        Check(r.Preview("red"), "Missing starting preview.");
        var old = r.Current;
        change(p);
        Check(!r.Confirm(old) && r.Current == null && p.effects == 0, why);
    }

    static void Deadlines()
    {
        foreach (int delay in new[] { 0, 76, 99 })
        {
            var p = new Pier();
            p.Raise();
            var r = p.room;
            Check(r.Preview("red"), "No preview for deadline test.");
            var request = r.Current;
            r.Advance(delay);
            Check(r.TooLate == (delay >= 76), "Incorrect interruption-window warning.");
            Check(r.Confirm(request), "An unexpired confirmation should enter the interruption window.");
            r.Advance(100);
            Check(r.Status == "expired" && request.Reason == "expired" && r.Current == null && p.effects == 0,
                "Fast-forward or late confirmation extended the original evidence.");
            r.Advance(124);
            Check(!r.Confirm(request) && p.effects == 0, "A late callback reopened an expired umbrella.");
        }
        var due = new Pier();
        due.Raise();
        var room = due.room;
        Check(room.Preview("blue") && room.Confirm(room.Current), "No action at the input boundary.");
        room.Advance(24, false);
        Check(room.Remaining == 0 && due.effects == 0, "Committed before the final frame's input.");
        room.Cancel();
        room.Advance(24);
        Check(due.effects == 0 && room.Status == "cancelled", "Final-frame withdrawal did not win.");
    }

    static void Main()
    {
        Senses();
        Deadlines();
        Revoke(p => p.closed = true, "No fresh occlusion check.");
        Revoke(p => p.permitted = false, "Permission was not refreshed.");
        Revoke(p => ++p.generation[0], "Reused identifier kept consent.");
        Revoke(p => p.objects[0] = new object(), "Different handle with the same generation kept consent.");
        Revoke(p => p.replay = true, "A replayed observation was accepted.");
        Revoke(p => p.room.Cancel("edited"), "Editing retained a receipt.");
        Revoke(p => p.room.Preview("unknown"), "An invalid replacement kept the previous target.");
        Revoke(p => p.room.Reset(), "Reset retained an old epoch.");
        Revoke(p => p.room.Advance(100), "A ten-second preview did not expire.");

        var p = new Pier();
        p.Raise();
        var r = p.room;
        Check(r.Preview("红伞"), "Chinese red selection failed.");
        var old = r.Current;
        Check(r.Preview("blue umbrella"), "English blue selection failed.");
        var fresh = r.Current;
        Check(!r.Confirm(old) && r.Current == fresh && fresh.State == "preview", "Old release consumed the replacement.");
        Check(r.Confirm(fresh) && !r.Confirm(fresh) && p.effects == 0, "Confirmation must be manual and single-use.");
        r.Advance(23);
        Check(fresh.State == "running" && p.effects == 0, "An effect arrived before 2.4 seconds.");
        p.closed = true;
        r.Advance(24);
        Check(r.Current == null && p.effects == 0, "Settlement ignored a new obstruction.");
        p.Raise();
        r.Preview("red");
        r.Confirm(r.Current);
        p.permitted = false;
        r.Advance(48);
        Check(r.Current == null && p.effects == 0, "Settlement ignored a revoked permission.");
        r.Changed(true);
        Check(r.View.MemoryCount == 0, "A new permission context retained private memory.");
        p.permitted = true;
        r.Changed(true);
        r.Preview("蓝");
        r.Confirm(r.Current);
        r.Cancel("edited");
        r.Advance(72);
        Check(p.effects == 0, "A new input failed to stop an action.");
        Check(r.Preview("red"), "No preview after cancellation.");
        r.Advance(147);
        Check(!r.TooLate && r.Confirm(r.Current), "Rejected a confirmation that can finish before expiry.");
        r.Advance(171, false);
        Check(p.effects == 0, "The final input frame was skipped.");
        r.Advance(171);
        Check(p.effects == 1 && p.opened[0] && !p.opened[1] && r.Status == "opened", "Wrong or missing verified effect.");
        Check(!r.Preview("red") && r.Preview("伞") && r.Current.Target.Id == "blue", "The opened prop remained actionable.");
        p.failed = true;
        old = r.Current;
        r.Confirm(old);
        r.Advance(195);
        Check(old.State == "failed" && !p.opened[1] && r.Current == null && r.Status != "opened",
            "A failed world effect was reported as successful.");
        Console.WriteLine("GAMECUE_RAIN_SHELTER_MONO checks=" + checks);
    }
}
