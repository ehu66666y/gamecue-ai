using System;
using System.Collections.Generic;
using System.IO;
using GameCue.ForecastExample;
using LSM.GameAI.Cooperation;
using Journal = LSM.GameAI.Cooperation.ClueJournal;

static class SightChecks
{
    const int View = ObservationForecast.EastMask;
    static readonly List<string> Passed = new List<string>();

    static void Check(string name, bool ok)
    {
        if (!ok) throw new InvalidOperationException(name);
        Passed.Add(name);
    }

    static BeaconDesk Desk(Journal.Session room) => new BeaconDesk(4, 2, 1, room, 7, 18, 2);

    static ObservationForecast.Hint East(BeaconDesk desk)
    {
        var gate = desk.Forecast;
        var ticket = gate.Begin(7, 2, 10, View);
        if (!gate.Predict(ticket, 7, 2, 18, 10, new float[] { 1, 0 }))
            throw new InvalidOperationException("prediction");
        var h = gate.Observe(ticket, 7, 2, 18, 11, 11, View, new float[] { 0, 1 });
        if (!gate.Current(h, 7, 2, 11, View) || h.Response != "look" || h.Direction != Journal.East)
            throw new InvalidOperationException("east forecast");
        return h;
    }

    static void DeskChecks()
    {
        Check("example", BeaconDesk.Example() == "look,skip");
        var room = new Journal.Session(12);
        var desk = Desk(room);
        var h = East(desk);
        var other = new Attention(4, 1, 1, room);
        int note = other.Observe(11, 3, Journal.Sight, Journal.East, 2);
        int relay = desk.Focus.Tell(other, note, 11);
        var peer = desk.Focus.Read(2, 11);
        Check("relay_is_live", relay > 0 && desk.Focus.Current(peer, 11) && peer.Evidence == relay &&
            peer.Response == "look" && peer.Direction == h.Direction && peer.ObservedAt == h.ObservedAt);
        Check("relay_rejected", !desk.CanLook(h, 7, 2, 11, View, peer, relay));

        int id = desk.ObserveSight(11, 2, Journal.East, 2);
        var sight = desk.Focus.Read(2, 11);
        Check("sight_after_relay", desk.CanLook(h, 7, 2, 11, View, sight, id));
        Check("wrong_sequence", !desk.CanLook(h, 7, 2, 11, View, sight, relay));
        Check("foreign_user", !desk.CanLook(h, 8, 2, 100, View, sight, id) &&
            desk.CanLook(h, 7, 2, 11, View, sight, id));
        Check("retracted_sight", desk.Focus.Retract(id, 11) != null &&
            !desk.CanLook(h, 7, 2, 11, View, sight, id));
        var fallback = desk.Focus.Read(2, 11);
        Check("relay_after_retraction", desk.Focus.Current(fallback, 11) && fallback.Evidence == relay &&
            !desk.CanLook(h, 7, 2, 11, View, fallback, id) &&
            !desk.CanLook(h, 7, 2, 11, View, fallback, relay));

        desk = Desk(room);
        h = East(desk);
        id = desk.Focus.Observe(11, 2, Journal.Sight, Journal.East, 2);
        Check("unregistered_sight", id > 0 && !desk.CanLook(h, 7, 2, 11, View, desk.Focus.Read(2, 11), id));
        id = desk.ObserveSight(11, 2, Journal.North, 3);
        Check("wrong_direction", id > 0 && !desk.CanLook(h, 7, 2, 11, View, desk.Focus.Read(3, 11), id));

        desk = Desk(room);
        id = desk.ObserveSight(10, 3, Journal.East, 2);
        h = East(desk);
        sight = desk.Focus.Read(2, 11);
        Check("wrong_tick", desk.Focus.Current(sight, 11) && !desk.CanLook(h, 7, 2, 11, View, sight, id));

        desk = Desk(room);
        h = East(desk);
        id = desk.ObserveSight(11, 1, Journal.East, 2);
        sight = desk.Focus.Read(2, 11);
        var foreign = Desk(new Journal.Session(12));
        int sameId = foreign.ObserveSight(11, 1, Journal.East, 2);
        Check("foreign_sight", sameId == id &&
            !desk.CanLook(h, 7, 2, 11, View, foreign.Focus.Read(2, 11), id));
        Check("sight_expiry", desk.CanLook(h, 7, 2, 11, View, sight, id) &&
            desk.Forecast.Current(h, 7, 2, 12, View) && !desk.CanLook(h, 7, 2, 12, View, sight, id));

        desk = Desk(room);
        h = East(desk);
        id = desk.ObserveSight(11, 3, Journal.East, 2);
        sight = desk.Focus.Read(2, 11);
        Check("forecast_expiry", desk.CanLook(h, 7, 2, 11, View, sight, id) &&
            desk.Focus.Current(sight, 13) && !desk.CanLook(h, 7, 2, 13, View, sight, id));

        desk = Desk(room);
        h = East(desk);
        id = desk.ObserveSight(11, 3, Journal.East, 2);
        sight = desk.Focus.Read(2, 11);
        for (int i = 1; i < Journal.Capacity; ++i)
            desk.Focus.Observe(11, 3, Journal.Sound, Journal.North, 3);
        relay = desk.Focus.Tell(other, note, 11);
        peer = desk.Focus.Read(2, 11);
        Check("ring_reuse", relay == id + Journal.Capacity && desk.Focus.Current(peer, 11) &&
            peer.Evidence == relay && !desk.CanLook(h, 7, 2, 11, View, peer, relay) &&
            !desk.CanLook(h, 7, 2, 11, View, sight, id));
    }

    static void PeerChecks()
    {
        var room = new Journal.Session(12);
        var owner = new Attention(4, 2, 1, room);
        int local = owner.Observe(11, 2, Journal.Sight, Journal.East, 2);
        var sight = owner.Read(2, 11);
        void Reject(string label, Attention source, int id)
        {
            Check(label, id > 0 && owner.Tell(source, id, 100) == 0 && owner.Current(sight, 11));
        }
        void Misdirected(string label, Attention source)
        {
            Reject(label, source, source.Observe(11, 100, Journal.Sight, Journal.East, 2));
        }
        Reject("self", owner, local);
        Misdirected("same_actor", new Attention(4, 2, 1, room));
        Misdirected("wrong_world", new Attention(5, 1, 1, room));
        Misdirected("wrong_revision", new Attention(4, 1, 2, room));
        Misdirected("wrong_session", new Attention(4, 1, 1, new Journal.Session(12)));
        var sender = new Attention(4, 1, 1, room);
        int withdrawn = sender.Observe(11, 100, Journal.Sight, Journal.East, 2);
        Check("withdrawal", sender.Retract(withdrawn, 11) != null);
        Reject("withdrawn_report", sender, withdrawn);
        int fresh = sender.Observe(11, 3, Journal.Sight, Journal.North, 3);
        int received = owner.Tell(sender, fresh, 11);
        var preview = owner.Read(3, 11);
        Check("valid_peer", received > 0 && owner.Current(preview, 11) &&
            preview.Evidence == received && preview.Direction == Journal.North && owner.Current(sight, 11));
    }

    static void Main(string[] args)
    {
        DeskChecks();
        if (args[0] == "current") PeerChecks();
        File.WriteAllLines(args[1], Passed);
        Console.WriteLine("FORECAST_OK");
    }
}
