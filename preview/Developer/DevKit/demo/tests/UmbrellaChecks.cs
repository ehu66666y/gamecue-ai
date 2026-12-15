using System;
using System.IO;
using System.Linq;
using GameCueSamples;
using LSM.GameAI.Cooperation;

static class UmbrellaChecks
{
    static int checks;
    static SpeechHead model;

    static void Need(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
        ++checks;
    }

    static void Layout()
    {
        var boxes = UmbrellaLayout.Boxes.Values.ToArray();
        for (int i = 0; i < boxes.Length; ++i)
        {
            var b = boxes[i];
            Need(b[0] >= 0 && b[1] >= 0 && b[2] > 0 && b[3] > 0 &&
                b[0] + b[2] <= 960 && b[1] + b[3] <= 620, "inside page");
            for (int j = 0; j < i; ++j)
            {
                var a = boxes[j];
                Need(a[0]+a[2] <= b[0] || b[0]+b[2] <= a[0] ||
                    a[1]+a[3] <= b[1] || b[1]+b[3] <= a[1], "disjoint controls");
            }
        }
        foreach (int x in new[] { 112, 480, 848 })
            Need(x - 78 >= 28 && x + 78 <= 932 && Math.Abs(x - UmbrellaCounter.RedX) > 164 &&
                Math.Abs(x - UmbrellaCounter.BlueX) > 164, "separate markers");
    }

    static void Test(string text)
    {
        var c = new UmbrellaCounter(model);
        c.Ask(text, 1);
        Need(c.State == "which_reference" && c.Pending.Options.Count == 2, "ask which reference " + c.State);
        var question = c.Pending;
        c.Reserve(question, 2);
        c.HandOver(question, 2);
        Need(!c.Running && c.Writes == 0, "no question effect");
        c.Choose(question, c.ChoiceIndex(0), 3);
        var preview = c.Pending;
        Need(c.State == "preview" && preview.TargetId == "red", "left marker");
        c.Choose(question, 1, 4);
        c.HandOver(preview, 4);
        Need(c.Pending == preview && !c.Running && c.Writes == 0, "late choice");
        c.Reserve(preview, 5);
        Need(c.State == "reserved" && c.Running && c.Hand == "" && c.OnRack("red"), "reservation only");
        c.Change("swap");
        Need(c.Pending == null && c.CanReplay, "retired");
        c.Replay(6);
        Need(c.State == "rejected" && !c.CanReplay && c.Writes == 0, "stale settle");
        c.Ask(text, 7);
        Need(c.Pending.Options[c.ChoiceIndex(0)] == "b", "left option follows moved marker");
        c.Change("b");
        c.Replay(8);
        Need(c.State == "rejected" && c.Writes == 0, "stale choice");
        var sample = c.Observe();
        Need(!sample.References.Contains("b") && sample.Context.Items.All(i => i.Id != "b" && i.Label != "tree"),
            "hidden name omitted");
        c.Ask(text, 9);
        Need(c.Pending.TargetId == "blue" && c.State == "preview", "swapped anchor");
        c.Change("a");
        c.Replay(10);
        Need(c.State == "rejected" && c.Writes == 0, "stale confirmation");
        c.Ask(text, 11);
        Need(c.State == "missing_reference" && c.Pending == null && c.Observe().References.Count == 0, "no guess");
        c.Change("tie");
        c.Ask(text, 12);
        Need(c.State == "which_object" && c.Pending.Options[c.ChoiceIndex(1)] == "blue", "tie");
        c.Choose(c.Pending, c.ChoiceIndex(1), 13);
        c.Reserve(c.Pending, 14);
        var selected = c.Pending;
        c.HandOver(preview, 15);
        Need(c.Running && c.Pending == selected && c.Writes == 0, "stale press after replacement");
        c.HandOver(selected, 16);
        c.HandOver(selected, 17);
        Need(c.State == "verified" && c.Hand == "blue" && !c.OnRack("blue") &&
            c.OnRack("red") && c.Writes == 1, "one verified change");
        c.Change("reset");
        Need(c.OnRack("blue") && c.OnRack("red") && c.Hand == "" && c.A && c.B, "restock");
        c.Ask(text, 18);
        c.Expire(18 + UmbrellaCounter.Lifetime);
        Need(c.Pending == null && c.State == "expired", "expire question");
        c.Change("b");
        c.Ask(text, 31000);
        var old = c.Pending;
        c.Reserve(old, 31001);
        c.Stop();
        c.HandOver(old, 31002);
        Need(c.State == "cancel" && c.Pending == null && c.Writes == 1, "direct stop");
        c.Ask(text, 31003);
        c.Reserve(c.Pending, 31004);
        c.Ask("Stop!", 31005);
        Need(c.State == "cancel" && !c.Running && c.Pending == null && c.Writes == 1, "written stop");
        c.Ask(new string('x', 257), 31006);
        Need(c.State == "too_long" && c.Pending == null, "whole line rejected");
        c.Ask(text, 31007);
        c.Reserve(c.Pending, 31008);
        c.HandOver(c.Pending, 31007 + UmbrellaCounter.Lifetime);
        Need(c.State == "stale" && c.Pending == null && c.Writes == 1, "deadline at final gate");
    }

    public static void Main()
    {
        model = new SpeechHead(File.ReadAllBytes("speech.bin"));
        Layout();
        Test(UmbrellaCounter.Chinese);
        Test(UmbrellaCounter.English);
        Console.WriteLine("RAIN_COUNTER checks=" + checks);
    }
}
