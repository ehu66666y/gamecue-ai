using System;
using System.Collections.Generic;
using System.Linq;

namespace LSM.GameAI.Cooperation
{
    /// <summary>One position sample. Generation binds it to a specific observed instance.</summary>
    public readonly struct ReferencePoint
    {
        public readonly string Id;
        public readonly long Generation;
        public readonly double X, Y, Z;
        public ReferencePoint(string id, long generation, double x, double y, double z = 0)
        {
            Id = id;
            Generation = generation;
            X = x; Y = y; Z = z;
        }

        internal bool Valid => Id != null && Generation > 0 &&
            Math.Abs(X) <= 1e12 && Math.Abs(Y) <= 1e12 && Math.Abs(Z) <= 1e12;

        internal double Distance(ReferencePoint p)
        {
            double x = X-p.X, y = Y-p.Y, z = Z-p.Z;
            return Math.Sqrt(x*x + y*y + z*z);
        }
    }

    /// <summary>
    /// One actor's permitted, current observation and a small, explicit set of
    /// possible antecedents. Never substitute actor distance for missing evidence.
    /// Use the same local units for positions and absolute separation tolerance.
    /// </summary>
    public sealed class ReferenceFrame
    {
        public TurnContext Context { get; }
        public long ObservedAt { get; }
        public long Expires { get; }
        public double Tolerance { get; }
        public IReadOnlyList<string> References { get; }
        readonly Dictionary<string,ReferencePoint> positions = new Dictionary<string,ReferencePoint>();
        readonly bool valid;

        public ReferenceFrame(TurnContext frame, long observedAt, long expires, ReferencePoint[] points,
            string[] references, double tolerance = 0.001)
        {
            Context = frame;
            ObservedAt = observedAt;
            Expires = expires;
            Tolerance = tolerance;
            References = Array.Empty<string>();
            if (frame == null || observedAt < 0 || expires <= observedAt || !(tolerance >= 0 && tolerance <= 1e12) ||
                points == null || points.Length > frame.Items.Count || references == null || references.Length > 8) return;
            var publicIds = frame.Items.ToDictionary(o => o.Id, o => o.Generation);
            foreach (var p in points)
            {
                if (!p.Valid || !publicIds.TryGetValue(p.Id, out var generation) ||
                    p.Generation != generation || positions.ContainsKey(p.Id)) return;
                positions.Add(p.Id,p);
            }
            if (references.Any(id => id == null || !publicIds.ContainsKey(id)) ||
                references.Distinct().Count() != references.Length) return;
            References = Array.AsReadOnly(references.OrderBy(x => x, StringComparer.Ordinal).ToArray());
            valid = true;
        }

        internal bool Fresh(long tick) => valid && ObservedAt <= tick && tick < Expires;

        // Do not let a new sample with the same scene revision extend an older
        // question or silently move its anchor. Roster iteration order is immaterial.
        internal bool Matches(ReferenceFrame other) =>
            other != null && valid && other.valid && ObservedAt == other.ObservedAt && Expires == other.Expires &&
            Tolerance == other.Tolerance && References.SequenceEqual(other.References) &&
            Context.Matches(other.Context) && positions.Count == other.positions.Count &&
            positions.All(p => other.positions.TryGetValue(p.Key, out var v) && p.Value.Generation == v.Generation &&
                p.Value.X == v.X && p.Value.Y == v.Y && p.Value.Z == v.Z);

        // If all plausible references imply the same short list, ask directly
        // about the objects. Otherwise first ask what "it" referred to.
        internal (string Reason, string[] Options) Resolve(string action, string anchor = "")
        {
            string[] empty = Array.Empty<string>();
            if (References.Count == 0) return ("missing_reference",empty);
            if (anchor.Length != 0 && !References.Contains(anchor)) return ("unknown_reference",empty);
            var options = anchor.Length == 0 ? References.ToArray() : new[] { anchor };
            var eligible = Context.Items.Where(item => item.Verbs.Contains(action)).ToArray();
            string[] agreed = null;
            foreach (string id in options)
            {
                if (!positions.TryGetValue(id,out var origin)) return ("need_position",empty);
                var candidates = new List<(string Id,double Distance)>();
                double best = double.PositiveInfinity;
                foreach (var item in eligible)
                {
                    if (item.Id == id) continue;
                    if (!positions.TryGetValue(item.Id,out var point)) return ("need_position",empty);
                    double d = origin.Distance(point);
                    candidates.Add((item.Id,d));
                    best = Math.Min(best,d);
                }
                if (candidates.Count == 0) return ("no_candidate",empty);
                var nearest = candidates.Where(p => p.Distance - best <= Tolerance)
                    .Select(p => p.Id).OrderBy(x => x, StringComparer.Ordinal).ToArray();
                if (agreed != null && !agreed.SequenceEqual(nearest)) return ("which_reference",options);
                agreed = nearest;
            }
            if (agreed.Length > 8) return ("narrow_scope",empty);
            return (agreed.Length == 1 ? "relative_nearest" : "which_object",agreed);
        }

        internal string Label(string id) => Context.Items.First(o => o.Id == id).Label;
    }
}
