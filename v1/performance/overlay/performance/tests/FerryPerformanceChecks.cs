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
        if (ticket == null || ferry.Tick(1, 9) != 0 || ferry.Tick(81, 10) <= 0 ||
            ferry.ConfirmVisible(ticket, 9, true) || ferry.ConfirmVisible(ticket, 10, false) ||
            !ferry.ConfirmVisible(ticket, 10, true) || ferry.Played[0] != FerryMotion.Finger)
            throw new InvalidOperationException("Ferry frame receipt");
        var save = ferry.Capture(81, 9);
        if (!ferry.Restore(save, 0, 9) || ferry.Played.Length != 1 || ferry.Weight != 0)
            throw new InvalidOperationException("Ferry restore");
        Console.WriteLine("FERRY PASS");
    }
}
