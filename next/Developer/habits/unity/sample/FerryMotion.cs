using System;
using LSM.GameAI;
using UnityEngine;
using Frame = LSM.GameAI.GestureDirection.Frame;
using Ticket = LSM.GameAI.StoryAdvisor.Ticket;

namespace GameCueSamples
{
    /// <summary>Host-authored delivery. The embedded GesturePlayer predicts the curve.</summary>
    public readonly struct FerryDelivery
    {
        public readonly float Emphasis, Pace, Fatigue, Familiarity, Energy;
        public readonly int Repeats;

        public FerryDelivery(float emphasis, float pace, float fatigue, float familiarity, float energy,
            int repeats = 1)
        {
            Emphasis = emphasis;
            Pace = pace;
            Fatigue = fatigue;
            Familiarity = familiarity;
            Energy = energy;
            Repeats = repeats;
        }

        static bool Unit(float x) => x >= 0 && x <= 1;
        internal bool Valid => Unit(Emphasis) && Unit(Pace) && Unit(Fatigue) && Unit(Familiarity) &&
            Unit(Energy) && Repeats >= 1 && Repeats <= 3;
    }

    /// <summary>One actor. All methods run on the game thread. No Unity object or worker ownership.</summary>
    internal sealed class FerryMotion
    {
        public const string Finger = "index_raise", Nod = "small_nod";
        readonly GestureRetention _actor;
        Frame _frame;
        FerryDelivery _delivery;
        long _sampleMs;
        int _sampleFrame;

        public FerryMotion(string world, string slot, string speaker, string profile, bool allowRepeat)
        {
            _actor = new GestureRetention(world, slot, speaker, new[] { Finger, Nod },
                new[] { "thanks_the_cloud_ferryman/grateful", "explains_the_mooring_rule/clear",
                    "listens_for_the_tide_bell/intent" }, profile, allowRepeat, new[] { "polite", "direct" });
        }

        public bool Ready => _actor.Ready;
        public Ticket Line { get; private set; }
        public string Status => _actor.Status;
        public string[] Played => _actor.Played;
        public string Gesture => _actor.Gesture;
        public float Weight => _actor.Weight;

        public Ticket Begin(StoryWorker worker, long nowMs, Frame frame, FerryDelivery delivery)
        {
            Interrupt();
            if (!delivery.Valid) return null;
            _delivery = delivery;
            _frame = frame;
            _sampleMs = nowMs;
            return Line = _actor.Begin(worker, nowMs, frame);
        }

        // Invalidate even between LateUpdate and a render callback. Only a preview may become speech.
        public bool UpdateLine(Ticket line, Frame frame)
        {
            if (line == null || line != Line) return false;
            if (frame.Revision != _frame.Revision || frame.Speaker != _frame.Speaker ||
                frame.Scene != _frame.Scene || frame.Plot != _frame.Plot || frame.Beat != _frame.Beat ||
                frame.Tone != _frame.Tone || !frame.Allowed || _frame.Speaking && !frame.Speaking)
            {
                Interrupt();
                return false;
            }
            _frame = frame;
            return true;
        }

        public float Tick(long nowMs, int renderFrame)
        {
            if (Line == null) return 0;
            _sampleMs = nowMs;
            _sampleFrame = renderFrame;
            float weight = _actor.Tick(Line, nowMs, _frame, _delivery.Emphasis, _delivery.Pace,
                _delivery.Fatigue, _delivery.Familiarity, _delivery.Energy, _delivery.Repeats);
            RetireIfDone();
            return weight;
        }

        void RetireIfDone()
        {
            if (Status != "waiting" && Status != "prepared" && Status != "playing" && Status != "visible")
                Line = null;
        }

        public bool ConfirmVisible(Ticket line, int renderFrame, bool contributed)
        {
            if (!contributed || line == null || line != Line || renderFrame != _sampleFrame) return false;
            bool recorded = _actor.ConfirmVisible(line, _sampleMs, _frame);
            RetireIfDone();
            return recorded;
        }

        public void Interrupt()
        {
            if (Line != null) _actor.Interrupt();
            Line = null;
        }

        public string Capture(long nowMs, long checkpoint) =>
            _actor.Capture(Line == null ? nowMs : _sampleMs, checkpoint);

        public bool Restore(string snapshot, long nowMs, long checkpoint)
        {
            Line = null;
            return _actor.Restore(snapshot, nowMs, checkpoint);
        }
    }

    // Keep the animated base and the exact transform read back after writing. A later IK or
    // animation pass may have taken ownership by the time we release the joint.
    internal struct FerryRotation
    {
        Quaternion _before, _written;
        bool _owned;

        public static bool Valid(Vector3 axis, float degrees) =>
            axis.sqrMagnitude > 1e-8f && axis.sqrMagnitude < 1e8f &&
            Math.Abs(degrees) >= .2f && Math.Abs(degrees) <= 30;

        public static bool TryPose(Quaternion current, Vector3 axis, float degrees, float weight,
            out Quaternion pose)
        {
            pose = current;
            if (!Valid(axis, degrees) || !(weight > 0 && weight <= 1) ||
                !(Math.Abs(Quaternion.Dot(current, current) - 1) < .001f)) return false;
            double half = degrees * weight * Math.PI / 360;
            float scale = (float)(Math.Sin(half) / Math.Sqrt(axis.sqrMagnitude));
            pose = current * new Quaternion(axis.x * scale, axis.y * scale, axis.z * scale,
                (float)Math.Cos(half));
            return true;
        }

        public void Record(Quaternion before, Quaternion written)
        {
            _before = before;
            _written = written;
            _owned = true;
        }

        // Quaternion.operator== uses an angular tolerance. Do not overwrite another small adjustment.
        bool Owns(Quaternion current) => _owned && current.Equals(_written);

        public bool Contributes(Quaternion current) =>
            Owns(current) && Math.Abs(Quaternion.Dot(_before, current)) < .999999f;

        public bool Release(Quaternion current, out Quaternion value)
        {
            bool ours = Owns(current);
            value = ours ? _before : current;
            _owned = false;
            return ours;
        }
    }
}
