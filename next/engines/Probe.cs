using System;
using System.IO;
using GameCueSamples;
using LSM.GameAI.Cooperation;

static class Probe
{
    static void Require(bool result, string context)
    {
        if (!result) throw new InvalidOperationException(context);
    }

    static void Main(string[] args)
    {
        var reader = new SpeechHead(File.ReadAllBytes(args[0]));
        foreach (string text in new[] { "Label the spool rack.", "给线轴架贴签。" })
        {
            var desk = new LabelDesk();
            var port = desk.Connect(reader);
            Require(port.Ask(text, 1).Route != "preview", "hidden target");
            desk.ToggleRack();
            var first = port.Ask(text, 2);
            Require(first.TargetId == "rack" && port.Confirm(first, 3), "reservation");
            port.Stop();
            Require(!port.Settle(first, 4) && !desk.Tagged("rack"), "interrupted reservation");

            var replaced = port.Ask(text, 5);
            desk.ReplaceItems();
            Require(!port.Confirm(replaced, 6), "replacement");
            var final = port.Ask(text, 7);
            Require(port.Confirm(final, 8) && !desk.Tagged("rack"), "no early write");
            Require(port.Settle(final, 9) && desk.Tagged("rack") && !desk.Tagged("spool"), "wrong target");
            Require(!port.Settle(final, 10), "repeated settlement");
        }
        Console.WriteLine("GAMECUE_DESK_OK 2 languages");
    }
}
