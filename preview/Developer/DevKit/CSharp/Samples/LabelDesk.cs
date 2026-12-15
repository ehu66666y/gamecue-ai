using System;
using System.Collections.Generic;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

namespace GameCueSamples
{
    // A small, in-memory game world. The UI can change the desk between steps.
    public sealed class LabelDesk
    {
        public const int TtlMs = 30000;
        readonly InteractionSession world = new InteractionSession(1);
        readonly HashSet<string> labels = new HashSet<string>();
        long revision = 1, generation = 1;
        public bool RackHere { get; private set; }
        public bool Allowed { get; private set; } = true;
        public bool Tagged(string id) => labels.Contains(id);

        public CommandPort Connect(SpeechHead model, string actor = "keeper")
        {
            var verbs = new Dictionary<string, string[]> { { "label", new[] { "label", "贴签" } } };
            var reader = new SpeechReader(model, world, verbs, new[] { "May", "小梅" }, TtlMs);
            reader.SetGlossary(new SpeechGlossary(new[]
                { "spool", "spool rack", "lantern", "线轴", "线轴架", "灯笼" }));
            return new CommandPort(reader, () => Observe(actor),
                action => Check(action, actor), action => ApplyAndVerify(action, actor));
        }

        public void ToggleRack()
        {
            RackHere = !RackHere;
            ++revision;
        }

        public void TogglePermission()
        {
            Allowed = !Allowed;
            ++revision;
        }

        public void ReplaceItems()
        {
            labels.Clear();
            ++generation;
            ++revision;
        }

        bool Available(string id) => Allowed && !Tagged(id) &&
            (id == "spool" || id == "lantern" || (id == "rack" && RackHere));

        TurnContext Observe(string actor)
        {
            var items = new List<ObservedItem>();
            var distances = new Dictionary<string, float>();
            var horizontal = new Dictionary<string, float>();
            void Add(string id, string label, string alias, float distance, float alignment, float player, float x)
            {
                if (!Available(id)) return;
                items.Add(new ObservedItem(id, generation, label, new[] { "label" },
                    Array.Empty<string>(), new[] { alias }, distance, alignment));
                distances.Add(id, player);
                horizontal.Add(id, x);
            }
            Add("spool", "spool", "线轴", 1, .4f, 3, -.35f);
            Add("lantern", "lantern", "灯笼", 3, .8f, 1, .21f);
            Add("rack", "spool rack", "线轴架", 2, .8f, 2, .14f);
            return new TurnContext(actor, revision, items.ToArray(), distances, horizontal);
        }

        string Check(Interaction action, string actor) =>
            action.Actor == actor && action.Verb == "label" && action.Target.Generation == generation &&
            Available(action.Target.Id) ? "" : "unavailable";

        bool ApplyAndVerify(Interaction action, string actor)
        {
            if (action.State != "running" || Check(action, actor) != "") return false;
            string id = action.Target.Id;
            if (!labels.Add(id)) return false;
            ++revision;
            return Tagged(id);
        }
    }
}
