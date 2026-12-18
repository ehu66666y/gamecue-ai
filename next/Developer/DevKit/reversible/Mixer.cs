using System;
using System.Collections.Generic;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

namespace GameCueSamples
{
    // One local music channel in an in-memory game. Install no "undo" verb.
    public class Mixer
    {
        public readonly InteractionSession World;
        public readonly UndoPort Undo;
        public readonly string Actor;
        protected readonly DialoguePort commands;
        public long Level { get; private set; } = 65;
        public long Revision { get; private set; } = 1;
        public long Generation { get; private set; } = 1;
        public bool Allowed = true, RestoreAllowed = true, Reversible = true;

        public Mixer(SpeechHead model, InteractionSession world, string actor = "dj")
        {
            World = world;
            Actor = actor;
            var verbs = new Dictionary<string, string[]> { { "mute", new[] { "mute", "静音" } } };
            var reader = new SpeechReader(model, world, verbs);
            reader.SetGlossary(new SpeechGlossary(new[] { "music", "音乐" }));
            commands = new DialoguePort(reader, actor, Observe, Check, ApplyAndVerify);
            Undo = new UndoPort(world, actor, commands.Settle, CanRestore, RestoreAndVerify, window: 30);
        }

        // Clear at input onset, even if recognition later fails or returns "cancel".
        public DialoguePort.Draft Begin(long tick)
        {
            Undo.Invalidate();
            return commands.Begin(tick);
        }

        public CommandPort.View Submit(DialoguePort.Draft draft, string text, long tick)
            => commands.Submit(draft, text, tick);
        public CommandPort.View Ask(string text, long tick) => Submit(Begin(tick), text, tick);
        public bool Confirm(CommandPort.View shown, long tick) => commands.Confirm(shown, tick);
        public bool Settle(CommandPort.View shown, long tick) => Undo.Settle(shown, tick);
        public void Stop() { Undo.Invalidate(); commands.Stop(); }

        // Every writer, including external sliders, advances this version even on A -> B -> A.
        public bool SetLevel(long value)
        {
            if (value < 0 || value > 100 || Revision == long.MaxValue) return false;
            Level = value;
            ++Revision;
            return Level == value;
        }

        public void ReplaceChannel() { Generation = checked(Generation + 1); }

        TurnContext Observe()
        {
            var music = new ObservedItem("music", Generation, "music", new[] { "mute" },
                Array.Empty<string>(), new[] { "音乐" });
            return new TurnContext(Actor, Revision, Allowed && Level > 0 ? new[] { music } : Array.Empty<ObservedItem>());
        }

        string Check(Interaction a) => Allowed && a.Actor == Actor && a.Epoch == World.Epoch &&
            a.Verb == "mute" && a.Target.Id == "music" && a.Target.Generation == Generation && Level > 0
            ? "" : "unavailable";

        protected virtual bool ApplyAndVerify(Interaction a)
        {
            if (a.State != "running" || Check(a) != "") return false;
            long before = Level;
            if (!SetLevel(0) || Level != 0) return false;
            // Only this local, reversible setting is eligible. Staging is optional.
            if (Reversible) Undo.Record(World, a, before, Level, Revision);
            return true;
        }

        protected virtual bool CanRestore(UndoPort.Change c) =>
            Allowed && RestoreAllowed && Reversible && c.Actor == Actor && c.Epoch == World.Epoch &&
            c.Verb == "mute" && c.TargetId == "music" && c.Generation == Generation &&
            c.Revision == Revision && c.After == Level && c.Before > 0 && c.Before <= 100;

        protected virtual bool RestoreAndVerify(UndoPort.Change c, Func<bool> canWrite)
        {
            // Atomic on the game thread. No yields, signals or other callbacks between check and write.
            if (!CanRestore(c) || !canWrite()) return false;
            return SetLevel(c.Before) && Level == c.Before && Revision == c.Revision + 1;
        }
    }
}
