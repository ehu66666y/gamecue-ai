using System;
using System.IO;
using LSM.GameAI;
using LSM.GameAI.Cooperation;
using GameCueSamples;

static class UndoChecks
{
    static SpeechHead model;
    static void Check(bool ok) { if (!ok) throw new Exception("Undo invariant failed"); }

    sealed class Probe : Mixer
    {
        public string Fault;
        public int Attempts;
        public Func<bool> Delayed;
        public Interaction Original;
        public Probe(string fault, string actor = "dj", InteractionSession world = null)
            : base(model, world ?? new InteractionSession(1), actor)
        {
            Fault = fault;
            Reversible = fault != "opt_out" && fault != "foreign_owner" && fault != "no_change";
        }

        protected override bool ApplyAndVerify(Interaction a)
        {
            Original = a;
            if (!base.ApplyAndVerify(a)) return false;
            if (Fault == "double_record") Check(!Undo.Record(World, a, 65, 0, Revision));
            if (Fault == "foreign_owner") Check(!Undo.Record(new InteractionSession(1), a, 65, 0, Revision));
            if (Fault == "no_change") Check(!Undo.Record(World, a, 0, 0, Revision));
            if (Fault == "stopped_settlement") commands.Stop();
            if (Fault == "nested_settlement") Check(Undo.Review(3) == null);
            return Fault != "forward_unverified";
        }

        protected override bool CanRestore(UndoPort.Change c)
        {
            if (Fault == "nested_review") Check(Undo.Review(4) == null);
            if (Fault == "nested_permission") Check(!Undo.Confirm(c, 5));
            if (Fault == "changed_during_review") World.Reset(2);
            return base.CanRestore(c);
        }

        protected override bool RestoreAndVerify(UndoPort.Change c, Func<bool> canWrite)
        {
            ++Attempts;
            Delayed = canWrite;
            if (Fault == "no_guard") return true;
            if (Fault == "failed_restore") return false;
            if (Fault == "nested_restore") Check(!Undo.Confirm(c, 5));
            if (Fault == "late_denial") RestoreAllowed = false;
            if (Fault == "late_aba") { SetLevel(30); SetLevel(0); }
            if (Fault == "takeover") Undo.Invalidate();
            bool ok = base.RestoreAndVerify(c, canWrite);
            if (ok) Check(!canWrite());
            return ok && Fault != "missing_ack";
        }
    }

    static CommandPort.View Start(Probe game, string line, int tick = 1)
    {
        var view = game.Ask(line, tick);
        Check(view.Route == "preview" && view.Verb == "mute" && view.TargetId == "music");
        Check(game.Confirm(view, tick + 1));
        return view;
    }

    static Interaction Occupy(Probe game, string actor)
    {
        var item = new ObservedItem("music", 1, "music", new[] { "mix" }, Array.Empty<string>());
        var claim = game.World.Observe(actor, 4, new[] { item });
        Check(game.World.Propose(claim, "mix", new[] { "music" }) && game.World.Confirm(claim, _ => ""));
        return claim;
    }

    static void Run(string test)
    {
        var game = new Probe(test == "nested_permission" ? "" : test);
        var u = game.Undo;
        var command = Start(game, test == "chinese" ? "静音音乐" : "mute music");
        Check(u.Review(2) == null && !u.Confirm(null, 2) && game.Level == 65);
        if (test == "cancel_pending") game.Ask("cancel", 3);
        bool forward = game.Settle(command, 3);
        Check(!u.Confirm(null, 3));
        if (test == "review_denied") game.RestoreAllowed = false;
        if (test == "duplicate_settle") Check(!game.Settle(command, 3));
        if (test == "record_replay") Check(!u.Record(game.World, game.Original, 65, 0, game.Revision));
        var view = u.Review(4);
        bool reviewed = view != null, restored = false;
        if (reviewed)
        {
            Check(view.Actor == "dj" && view.Verb == "mute" && view.TargetId == "music" &&
                view.Generation == 1 && view.Epoch == 1 && view.Before == 65 && view.After == 0 &&
                view.Revision == 2 && view.Expires == 33 && game.Level == 0 && game.Revision == 2);
            long tick = 5;
            Interaction occupied = null;
            switch (test)
            {
                case "permission": game.RestoreAllowed = false; break;
                case "actor_lost": game.Allowed = false; break;
                case "opt_out_late": game.Reversible = false; break;
                case "generation": game.ReplaceChannel(); break;
                case "value": game.SetLevel(42); break;
                case "unversioned":
                    // Simulate a broken third-party slider bypassing the versioned setter.
                    typeof(Mixer).GetProperty("Level").SetValue(game, 42L);
                    break;
                case "aba": game.SetLevel(30); game.SetLevel(0); break;
                case "reset": game.World.Reset(2); break;
                case "deadline": tick = 33; Check(u.Review(32) == view); break;
                case "last_tick": tick = 32; break;
                case "rewind": tick = 3; break;
                case "world_ahead": game.World.Advance(6); break;
                case "input": game.Begin(5); break;
                case "cancel_text": game.Ask("cancel", 5); break;
                case "undo_text": game.Ask("undo", 5); break;
                case "stop": game.Stop(); break;
                case "actor_busy": occupied = Occupy(game, game.Actor); break;
                case "target_busy": occupied = Occupy(game, "other"); break;
                case "unrelated_cancel": Check(game.World.Cancel(Occupy(game, "other"))); break;
                case "nested_permission": game.Fault = test; break;
                case "other_world":
                case "other_actor":
                    bool shared = test == "other_actor";
                    var other = shared ? new Probe("", "other", game.World) : new Probe("");
                    int start = shared ? 3 : 1;
                    Check(other.Settle(Start(other, "mute music", start), start + 2));
                    var foreign = other.Undo.Review(5);
                    Check(foreign != null && !u.Confirm(foreign, 5) && !other.Undo.Confirm(view, 5));
                    break;
                case "copy":
                    var clone = (UndoPort.Change)typeof(object).GetMethod("MemberwiseClone",
                        System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)
                        .Invoke(view, null);
                    Check(clone != view && !u.Confirm(clone, 5));
                    break;
                case "newer":
                    game.SetLevel(42);
                    Check(game.Settle(Start(game, "mute music", 5), 7));
                    var newer = u.Review(8);
                    Check(newer != null && newer.Before == 42 && !u.Confirm(view, 9));
                    view = newer;
                    tick = 9;
                    break;
            }
            restored = u.Confirm(view, tick);
            Check(!u.Confirm(view, tick) && !u.Confirm(view, tick + 1));
            if (occupied != null) Check(occupied.State == "running" && game.World.Cancel(occupied));
        }
        Check(u.Review(10) == null && (game.Delayed == null || !game.Delayed()));
        Console.WriteLine($"UNDO {test} {(forward ? 1 : 0)} {(reviewed ? 1 : 0)} {(restored ? 1 : 0)} " +
            $"{game.Level} {game.Revision} {game.Attempts}");
    }

    public static void Main()
    {
        foreach (var words in new[] {
            "撤销", "撤回", "撤销上一步", "撤回上一步",
            "撤销刚才的调整", "撤销上次调整", "撤销刚才那次调整", "撤销刚才这一步",
            "把刚才那步撤了", "撤掉上一步", "退回上一步", "还原上一步",
            "undo", "undo that", "undo it", "undo the last change",
            "undo last change", "undo my last change", "revert the last change", "revert that change",
            "undo that last step", "undo that please", "please undo that", "please undo",
            "请撤销", "帮我撤销上一步", "请撤销上一步"
        }) Check(UndoPort.RequestsReview(" " + words.ToUpperInvariant() + "！ "));
        foreach (var words in new[] {
            "不要撤销", "别撤", "你撤销了吗？", "他说撤销",
            "撤销？", "取消", "为什么要撤销", "我要你撤销另一个",
            "撤销钢琴", "撤销。算了。", "undo?", "do not undo",
            "undo that other one", "how do i undo", "undo and mute", "undo never mind",
            "just kidding", "cancel", "wait", "undo that last step after lunch",
            " undo that! no", "forget that", "please stop"
        }) Check(!UndoPort.RequestsReview(words));
        Check(!UndoPort.RequestsReview(null) && !UndoPort.RequestsReview("Undo\n") &&
              !UndoPort.RequestsReview("undo" + new string('.',80)));
        model = new SpeechHead(File.ReadAllBytes("speech.bin"));
        foreach (var name in File.ReadAllLines("cases.txt")) Run(name);
        Console.WriteLine("GAMECUE_UNDO_OK");
    }
}
