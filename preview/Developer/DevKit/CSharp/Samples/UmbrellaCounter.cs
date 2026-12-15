using System;
using System.Collections.Generic;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

namespace GameCueSamples
{
    // Screen positions and distance checks use the same horizontal axis.
    public sealed class UmbrellaCounter
    {
        public const long Lifetime = 30000;
        public const string English = "Hand me the one nearest to it.";
        public const string Chinese = "递给我离它近的那一把";
        public const int RedX = 294, BlueX = 666;
        readonly ReferencePort port;
        readonly HashSet<string> rack = new HashSet<string> { "red", "blue" };
        ReferencePort.View retired;
        bool wasReserved, swapped, centered;
        long revision = 1, generation = 1, observed;

        public bool A { get; private set; } = true;
        public bool B { get; private set; } = true;
        public int AX => centered && A ? 480 : swapped ? 848 : 112;
        public int BX => centered && B ? 480 : swapped ? 112 : 848;
        public string Hand { get; private set; } = "";
        public string State { get; private set; } = "ready";
        public int Writes { get; private set; }
        public ReferencePort.View Pending => port.Pending;
        public bool Running => port.Running;
        public bool CanReplay => retired != null && Pending == null;
        public long Deadline => observed + Lifetime;
        public bool OnRack(string id) => rack.Contains(id);

        int Center(string id) => id == "a" ? AX : id == "b" ? BX : id == "red" ? RedX : BlueX;

        public int ChoiceIndex(int side) => Pending != null && Pending.Options.Count == 2 &&
            Center(Pending.Options[0]) > Center(Pending.Options[1]) ? 1 - side : side;

        public UmbrellaCounter(SpeechHead model)
        {
            var verbs = new Dictionary<string, string[]> { { "give", new[] { "递给我", "递", "give", "bring", "hand" } } };
            var reader = new SpeechReader(model, new InteractionSession(1), verbs, ttl: (int)Lifetime);
            reader.SetGlossary(new SpeechGlossary(new[] { "umbrella", "red umbrella", "blue umbrella", "红伞", "蓝伞" }));
            port = new ReferencePort(reader, Observe, Guard, Deliver);
        }

        public ReferenceFrame Observe()
        {
            var items = new List<ObservedItem>();
            var points = new List<ReferencePoint>();
            var refs = new List<string>();
            void Add(string id, string label, string name, int x, bool anchor)
            {
                items.Add(new ObservedItem(id, generation, label, new[] { anchor ? "inspect" : "give" },
                    Array.Empty<string>(), new[] { name }));
                points.Add(new ReferencePoint(id, generation, x, 0));
                if (anchor) refs.Add(id);
            }
            if (Hand == "")
            {
                Add("red", "red umbrella", "红伞", RedX, false);
                Add("blue", "blue umbrella", "蓝伞", BlueX, false);
            }
            if (A) Add("a", "lantern", "灯笼", AX, true);
            if (B) Add("b", "tree", "盆栽", BX, true);
            return new ReferenceFrame(new TurnContext("attendant", revision, items.ToArray()),
                observed, Deadline, points.ToArray(), refs.ToArray());
        }

        string Guard(Interaction action) => action.Actor == "attendant" && action.Verb == "give" &&
            action.Target.Generation == generation && Hand == "" &&
            OnRack(action.Target.Id) ? "" : "denied";

        bool Deliver(Interaction action)
        {
            if (action.State != "running" || Guard(action) != "" || !rack.Remove(action.Target.Id)) return false;
            Hand = action.Target.Id;
            revision++;
            Writes++;
            return Hand == action.Target.Id && !OnRack(Hand) && rack.Count == 1;
        }

        void Show(ReferencePort.View view)
        {
            State = view.Route == "preview" ? "preview" :
                view.Options.Count != 0 || view.Reason == "missing_reference" ||
                view.Reason == "too_long" ? view.Reason : view.Route;
        }

        public void Ask(string line, long tick)
        {
            if (Hand != "") return;
            retired = null;
            observed = tick;
            Show(port.Ask(line, tick));
        }

        public void Choose(ReferencePort.View question, int index, long tick)
        {
            if (question == null || question != Pending || index < 0 || index >= question.Options.Count) return;
            Show(port.Select(question, question.Options[index], tick));
        }

        public void Reserve(ReferencePort.View displayed, long tick)
        {
            if (displayed != null && displayed == Pending && displayed.Route == "preview" && !Running)
                State = port.Confirm(displayed, tick) ? "reserved" : "stale";
        }

        public void HandOver(ReferencePort.View displayed, long tick)
        {
            if (displayed != null && displayed == Pending && Running)
                State = port.Settle(displayed, tick) ? "verified" : "stale";
        }

        public void Stop(string reason = "cancel")
        {
            port.Stop();
            retired = null;
            if (Hand == "") State = reason;
        }

        public void Expire(long tick)
        {
            if (Pending != null && tick >= Deadline) Stop("expired");
        }

        public void Change(string mode)
        {
            if (mode != "reset" && Hand != "") return;
            if (Pending != null)
            {
                retired = Pending;
                wasReserved = Running;
            }
            port.Stop();
            revision++;
            centered = false;
            State = "changed";
            switch (mode)
            {
                case "a": A = !A; break;
                case "b": B = !B; break;
                case "swap": swapped = !swapped; break;
                case "tie":
                    if (!B) A = true;
                    B = !A;
                    centered = true;
                    break;
                case "reset":
                    retired = null;
                    if (Hand != "") rack.Add(Hand);
                    Hand = "";
                    A = B = true;
                    swapped = false;
                    generation++;
                    State = "ready";
                    break;
                default: throw new ArgumentException(nameof(mode));
            }
        }

        // Explicitly replay a retired press after a change. Never look up a replacement.
        public void Replay(long tick)
        {
            if (!CanReplay) return;
            var old = retired;
            retired = null;
            bool rejected = old.Options.Count > 0 ? port.Select(old, old.Options[0], tick).Route == "stale" :
                wasReserved ? !port.Settle(old, tick) : !port.Confirm(old, tick);
            port.Stop();
            State = rejected ? "rejected" : "error";
        }
    }
}
