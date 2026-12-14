using System;
using System.Linq;

namespace LSM.GameAI
{
    // Engine-independent geometry. Pass actor-local offsets, never a scene-wide list of identities.
    public sealed class PerceptionCone
    {
        public float SightRange { get; }
        public float FieldOfView { get; }
        public float HearingRange { get; }
        public float ProximityRange { get; }
        private readonly float minAlignment;

        public PerceptionCone(float sightRange, float fieldOfView, float hearingRange, float proximityRange)
        {
            if (!Radius(sightRange) || !Radius(hearingRange) || !Radius(proximityRange) ||
                !(fieldOfView > 0 && fieldOfView <= 360)) throw new ArgumentException("Invalid sensor geometry.");
            SightRange = sightRange;
            FieldOfView = fieldOfView;
            HearingRange = hearingRange;
            ProximityRange = proximityRange;
            minAlignment = fieldOfView == 180 ? 0 : (float)Math.Cos(fieldOfView * Math.PI / 360);
        }

        private static bool Radius(float x) => x >= 0 && x < float.PositiveInfinity;

        private static float Length(float forward, float right, float up) =>
            (float)Math.Sqrt((double)forward * forward + (double)right * right + (double)up * up);

        private static string Sector(float forward, float right, float distance)
        {
            if (Math.Abs(right) > 0.35f * distance) return right < 0 ? "left" : "right";
            return forward > 0 ? "front" : "unknown";
        }

        private int Project(float forward, float right, float up, out float distance, out float alignment)
        {
            distance = Length(forward, right, up);
            alignment = 0;
            if (SightRange == 0 || !(distance <= SightRange)) return 0;
            alignment = distance > 0 ? Math.Min(1, Math.Max(-1, forward / distance)) : 1;
            return alignment < minAlignment ? 0 : 100 - (int)(distance / SightRange * 40);
        }

        public bool CanSee(float forward, float right, bool occluded, float up = 0) =>
            !occluded && Project(forward, right, up, out _, out _) >= Percept.Clear;

        // Null = no evidence. A faint outer silhouette has no Item, even if the host knows its name.
        public Percept See(ObservedItem item, float forward, float right, bool allowed, bool occluded, float up = 0)
        {
            if (item == null || !allowed || occluded) return null;
            int strength = Project(forward, right, up, out float distance, out float alignment);
            if (strength == 0) return null;
            string sector = Sector(forward, right, distance);
            if (strength < Percept.Clear) return Percept.Glimpse(sector, strength);
            var view = new ObservedItem(item.Id, item.Generation, item.Label, item.Verbs.ToArray(),
                item.Tags.ToArray(), item.Names.ToArray(), distance, alignment);
            return Percept.Sight(view, strength, sector);
        }

        public Percept Hear(float forward, float right, bool occluded, int strength = 100, float up = 0)
        {
            float distance = Length(forward, right, up);
            if (strength < 1 || strength > 100 || !(distance < HearingRange)) return null;
            int level = (int)(strength * (1 - distance / HearingRange));
            if (occluded) level /= 2;
            return level < 1 ? null : Percept.Sound(occluded ? "unknown" : Sector(forward, right, distance), level);
        }

        public Percept Nearby(float forward, float right, int strength = 100, float up = 0, bool occluded = false)
        {
            float distance = Length(forward, right, up);
            if (strength < 1 || strength > 100 || !(distance < ProximityRange)) return null;
            int level = (int)(strength * (1 - distance / ProximityRange));
            if (occluded) level /= 2;
            return level < 1 ? null : Percept.Proximity(occluded ? "unknown" : Sector(forward, right, distance), level);
        }
    }
}
