using LSM.GameAI.Cooperation;

namespace GameCue.ForecastExample
{
    // A direction must be independently justified by this actor's original sight.
    public sealed class BeaconDesk
    {
        public ObservationForecast Forecast { get; }
        public Attention Focus { get; }
        readonly int[] directSight = new int[ClueJournal.Capacity];

        public BeaconDesk(int world, int actor, int revision, ClueJournal.Session room,
            int user, int space, int width)
        {
            Forecast = new ObservationForecast(user, actor, space, width);
            Focus = new Attention(world, actor, revision, room);
        }

        // Call only for a sight the host independently verified for this actor.
        // A relayed clue also says "look", but never receives a slot here.
        public int ObserveSight(int tick, int ttl, int direction, int category)
        {
            int id = Focus.Observe(tick, ttl, ClueJournal.Sight, direction, category);
            if (id > 0) directSight[(id - 1) % directSight.Length] = id;
            return id;
        }

        public bool CanLook(ObservationForecast.Hint hint, int user, int actor, int now,
            int visible, Attention.Suggestion sight, int directSightId)
        {
            return Forecast.Current(hint, user, actor, now, visible) && hint.Response == "look" &&
                directSightId > 0 && directSight[(directSightId - 1) % directSight.Length] == directSightId &&
                Focus.Current(sight, now) && sight.Evidence == directSightId &&
                sight.Response == "look" && sight.ObservedAt == hint.ObservedAt &&
                sight.Direction == hint.Direction;
        }

        // Synthetic inputs only. The host already saw the east lamp at tick 11.
        public static string Example()
        {
            var desk = new BeaconDesk(4, 2, 1, new ClueJournal.Session(12), 7, 18, 2);
            var gate = desk.Forecast;
            int view = ObservationForecast.NorthMask | ObservationForecast.EastMask;
            var ticket = gate.Begin(7, 2, 10, view);
            if (ticket == null || !gate.Predict(ticket, 7, 2, 18, 10, new float[] { 1, 0, 0, 1 }))
                return "skip";
            int id = desk.ObserveSight(11, 2, ClueJournal.East, 2);
            var sight = desk.Focus.Read(2, 11);
            var hint = gate.Observe(ticket, 7, 2, 18, 11, 11, view, new float[] { 1, 0, 1, 0 });
            bool before = desk.CanLook(hint, 7, 2, 11, view, sight, id);
            desk.Focus.Retract(id, 11);
            bool after = desk.CanLook(hint, 7, 2, 11, view, sight, id);
            gate.Revoke(ticket, 7, 2);
            gate.Close();
            return (before ? "look" : "skip") + "," + (after ? "look" : "skip");
        }
    }
}
