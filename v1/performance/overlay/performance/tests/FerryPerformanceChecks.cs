using System;
using GameCueSamples;
using Frame = LSM.GameAI.GestureDirection.Frame;

static class FerryPerformanceChecks
{
    public static void Run(string profile)
    {
        var ferry = new FerryMotion("fen", "pier", "guide", profile, true, true);
        var delivery = new FerryDelivery(.89f, .55f, .14f, .42f, .85f);
        var line = new Frame("guide", "shop", "lost_property", "explain", "emphatic", 1, true, true);
        ferry.HandBusy = true;
        if (ferry.Begin(null, 0, line, delivery, 3500) != null || ferry.Status != "blocked")
            throw new InvalidOperationException("Occupied hand");
        ferry.HandBusy = false;
        line = new Frame("guide", "shop", "lost_property", "explain", "emphatic", 2, true, true);
        var ticket = ferry.Begin(null, 1, line, delivery, 3500);
        var older = new Frame("guide", "shop", "lost_property", "explain", "emphatic", 1, true, false);
        var foreign = new Frame("other", "shop", "lost_property", "explain", "emphatic", 3, true, true);
        if (ticket == null || ferry.Begin(null, 0, older, delivery, 3500) != null ||
            ferry.Begin(null, 2, foreign, delivery, 3500) != null ||
            ferry.Begin(null, 3, line, delivery, 3500) != null || ferry.Line != ticket ||
            ferry.Tick(1, 9) != 0 || ferry.Tick(81, 10) <= 0 ||
            ferry.Begin(null, 82, line, delivery, 3500) != null || ferry.Line != ticket ||
            ferry.ConfirmVisible(ticket, 9, true) || ferry.ConfirmVisible(ticket, 10, false) ||
            !ferry.ConfirmVisible(ticket, 10, true) || ferry.Played[0] != FerryMotion.Finger)
            throw new InvalidOperationException("Ferry frame receipt");
        var denied = new Frame("guide", "shop", "lost_property", "explain", "emphatic", 2, true, false);
        if (ferry.Begin(null, 82, denied, delivery, 3500) != null || ferry.Line != null ||
            ferry.ConfirmVisible(ticket, 10, true) || ferry.Weight != 0)
            throw new InvalidOperationException("Ferry same-revision revocation");
        var save = ferry.Capture(82, 9);
        if (!ferry.Restore(save, 0, 9) || ferry.Played.Length != 1 || ferry.Weight != 0)
            throw new InvalidOperationException("Ferry restore");
        Console.WriteLine("FERRY PASS");
    }
}
