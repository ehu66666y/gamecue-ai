using System;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

namespace GameCueSamples
{
    // One row of cells. The player can take control between any two moves.
    public class Courier : MotionPort.IHost
    {
        public const int Gate = 3;
        public int Cell, AutoDirection, Writes, Brakes, Verifications;
        public bool Visible = true, Permitted = true;
        public long Revision = 1, Generation = 1;
        public readonly string Actor;

        public Courier(string actor = "courier") { Actor = actor; }

        public MotionPort Connect(SpeechHead model, InteractionSession sharedWorld)
        {
            return new MotionPort(this, model, sharedWorld, Actor, new[] { "walk to", "前往" },
                new SpeechGlossary(new[] { "gate", "大门" }), ttl: 30);
        }

        public virtual TurnContext Observe()
        {
            var gate = new ObservedItem("gate", Generation, "gate", new[] { "walk" },
                Array.Empty<string>(), new[] { "大门" });
            return new TurnContext(Actor, Revision,
                Visible && Permitted ? new[] { gate } : Array.Empty<ObservedItem>());
        }

        public virtual bool Allowed(MotionPort.Goal goal) =>
            goal.Actor == Actor && goal.Verb == "walk" && goal.TargetId == "gate" &&
            goal.Generation == Generation && Permitted && Visible;

        public virtual MotionPort.Progress Move(MotionPort.Goal goal, Func<bool> canWrite)
        {
            int direction = Math.Sign(Gate - Cell);
            if (direction == 0 || !canWrite()) return MotionPort.Progress.Failed;
            AutoDirection = direction;
            Cell += direction;
            Writes++;
            return Cell == Gate ? MotionPort.Progress.Arrived : MotionPort.Progress.Moved;
        }

        public virtual bool Halt()
        {
            Brakes++;
            AutoDirection = 0;
            return AutoDirection == 0;
        }

        public virtual bool Verify(MotionPort.Goal goal)
        {
            Verifications++;
            return Allowed(goal) && Cell == Gate && AutoDirection == 0;
        }
    }
}
