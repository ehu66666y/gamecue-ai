using System;
using System.Collections.Generic;
using System.IO;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

static class EpochProbe
{
    static int errors, checks;

    static void Expect(bool value, string name)
    {
        ++checks;
        if (value) return;
        ++errors;
        Console.WriteLine("FAIL " + name);
    }

    static int Main()
    {
        var words = File.ReadAllLines("lines.txt");
        var head = new SpeechHead(File.ReadAllBytes("speech.bin"));
        var ledger = new InteractionSession(8);
        var schema = new Dictionary<string,string[]> { { "mark", new[] { "mark" } } };
        var reader = new SpeechReader(head, ledger, schema);
        var book = new SpeechGlossary(new[] { "tinspool", "rusktray" });
        reader.SetGlossary(book);
        void Switch()
        {
            reader.SetGlossary(null);
            reader.SetGlossary(book);
        }

        var items = new[] {
            new ObservedItem("a", 1, "tinspool", schema["mark"], Array.Empty<string>()),
            new ObservedItem("b", 1, "rusktray", schema["mark"], Array.Empty<string>())
        };
        var frame = new TurnContext("tester", 1, items);
        bool duringRead = false, duringCheck = false;
        int writes = 0, restores = 0;
        UndoPort undo = null;
        var port = new DialoguePort(reader, frame.Actor, () => {
            if (duringRead) Switch();
            return frame;
        }, action => {
            if (duringCheck) Switch();
            return "";
        }, action => {
            ++writes;
            return undo.Record(ledger, action, 0, 1, writes);
        });
        undo = new UndoPort(ledger, frame.Actor, port.Settle, change => true, (change, canWrite) => {
            if (!canWrite()) return false;
            ++restores;
            return true;
        });

        void Pair(long t)
        {
            port.Stop();
            Expect(port.Ask(words[0], t).TargetId == "a" && port.Ask(words[1], t + 1).TargetId == "b", "pair");
        }

        Pair(1);
        var draft = port.Begin(3);
        Switch();
        Expect(port.Submit(draft, words[3], 4).Route == "stale", "ABA draft");
        Expect(port.Pending == null && !port.Running, "ABA draft left a preview");
        Pair(5);
        Switch();
        Expect(port.RevisitFirst(7).Reason == "no_previous_choice", "ABA history");
        Expect(port.Offer("mark", 8), "offer");
        Switch();
        Expect(port.Ask(words[2], 9).Route != "preview", "ABA topic");

        draft = port.Begin(10);
        reader.SetGlossary(book);
        Expect(port.Submit(draft, words[0], 11).Route == "stale", "same vocabulary");
        draft = port.Begin(12);
        duringRead = true;
        Expect(port.Submit(draft, words[0], 13).Route == "stale", "ABA inside observation");
        Expect(port.Begin(14) == null, "ABA inside begin");
        duringRead = false;
        draft = port.Begin(15);
        frame = new TurnContext("tester", 2, items);
        Expect(port.Submit(draft, words[0], 16).Route == "stale", "different scene revision");

        var view = port.Ask(words[0], 17);
        Switch();
        Expect(port.Pending == null && !port.Confirm(view, 18), "stale confirmation");
        view = port.Ask(words[0], 19);
        Expect(port.Confirm(view, 20), "reserve");
        Switch();
        Expect(!port.Running && port.Pending == null, "retired reservation");
        Expect(!undo.Settle(view, 21) && undo.Review(22) == null && writes == 0, "stale settlement");
        view = port.Ask(words[0], 23);
        Expect(port.Confirm(view, 24), "reserve before guard");
        duringCheck = true;
        Expect(!undo.Settle(view, 25) && writes == 0, "ABA inside guard");
        duringCheck = false;

        Pair(26);
        Expect(port.Ask(words[4], 28).Route == "cancel" && port.RevisitPrevious(29).Reason == "no_previous_choice",
            "cancel clears choices");
        draft = port.Begin(30);
        Switch();
        Expect(port.Begin(1) == null, "same ledger rollback");
        draft = port.Begin(31);
        ledger.Reset(9);
        Expect(port.Submit(draft, words[0], 1000).Route == "stale", "old world input");
        Pair(1);
        view = port.RevisitPrevious(3);
        Expect(view.TargetId == "a" && port.Confirm(view, 4) && undo.Settle(view, 5), "new world commit");
        var change = undo.Review(6);
        Expect(change != null && writes == 1, "undo staged");
        ledger.Reset(10);
        Expect(!undo.Confirm(change, 7) && restores == 0, "stale undo");

        draft = port.Begin(1);
        Switch();
        var fresh = port.Begin(2);
        Expect(fresh != null && port.Submit(draft, words[1], 1000).Route == "stale", "late draft");
        var final = port.Submit(fresh, words[0], 3);
        Expect(!port.Confirm(view, 4) && port.Confirm(final, 4) && undo.Settle(final, 5), "reused port");
        Expect(!port.Settle(final, 6) && writes == 2, "one write per commit");
        change = undo.Review(6);
        Expect(undo.Confirm(change, 7) && !undo.Confirm(change, 8) && restores == 1, "fresh undo once");
        Expect(port.Offer("mark", 9) && port.Ask(words[2], 10).TargetId == "a", "fresh question");
        Expect(!port.ConfigureEdits(1) && port.Pending == null, "invalid edit depth retires preview");
        draft = port.Begin(11);
        port.Stop();
        Expect(port.Submit(draft, words[0], 12).Route == "stale" && writes == 2, "manual stop");
        for (int i = 0; i < 128; ++i) Switch();
        Expect(port.Ask(words[1], 13).TargetId == "b", "fresh preview after repeated changes");
        port.Stop();
        if (errors != 0) return 1;
        Console.WriteLine($"EPOCH PASS {checks} checks, {writes} writes, {restores} restore");
        return 0;
    }
}
