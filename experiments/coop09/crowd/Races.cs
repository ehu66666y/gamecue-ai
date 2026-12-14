using System;
using System.IO;
using LSM.GameAI;

sealed partial class Manifest
{
    enum Ending { Recorded, LostAck, Stopped, Revoked, Covered, NewParcel, NewWorker, Expired }

    // The schedule defines the expected outcome without asking the claim board for a winner.
    sealed class Lane
    {
        internal readonly int Slot, Version, Expected;
        internal readonly Ending End;
        internal int Eligible, Winner, Effects;
        internal bool Recorded, Permitted = true;

        internal Lane(int round, int lane)
        {
            if (round < 2)
            {
                Slot = Size - 8;
                Version = 2 + round;
                Expected = round + 1;
                End = round == 0 ? Ending.LostAck : Ending.Recorded;
            }
            else
            {
                int phase = round - 2;
                Slot = lane * 2048;
                Version = 2 + phase * 2;
                // Tied lanes take successive seats. Odd lanes have one designated priority seat.
                Expected = 8 * lane + 1 + (lane % 2 == 0 ? phase : (phase + lane) % 4);
                End = (Ending)((phase + lane) % 8);
            }
        }
    }

    int bids, awards, writes, verified, lost, replayBlocks, denied, guards, staleWrites, duplicateWrites;

    static int Priority(int round, int a)
    {
        if (round < 2) return 1;
        int group = (a - 1) / 8, position = (a - 1) % 8;
        if (position >= 4) return 3; // every superseded request would beat the live ones
        return group % 2 == 1 && position == (group + round - 2) % 4 ? 2 : 1;
    }

    void Offer(int round, int a, Lane lane)
    {
        int position = round < 2 ? -1 : (a - 1) % 8;
        // Even changing an unrelated *visible* neighbor must invalidate the old display.
        if (position == 6)
        {
            int neighbor = (a - 1) * 256 + round * 8 + 1;
            Publish(neighbor, store[neighbor].Generation + 1);
        }
        var frame = Look(a, lane.Slot, round, position == 7);
        Check(!room.Offer(a, shown[a], previous[a], 3), "accepted a prior sample");
        bool ok = room.Offer(a, shown[a], frame, Priority(round, a), lane.End == Ending.Expired ? 2 : 6);
        Check(ok == (position < 6), "offer did not reflect current membership");
        if (!ok) return;
        ++bids;
        Check(!room.Offer(a, shown[a], frame, 3, 300), "duplicate extended a lease");
        // A late packet must neither supersede the fresh frame nor cancel a valid claim.
        bool oldTime = a % 2 == 0;
        var late = room.Senses(a).Sample(names[a], Epoch, revision[a], oldTime ? tick - 1 : tick,
            oldTime ? seq[a] + 1 : seq[a],
            Array.Empty<Percept>(), Array.Empty<ObservedItem>());
        Check(!late.Valid && late.Reason == "stale", "late observation");
        ++droppedPackets;
        if (position == 5)
            room.Interrupt(a);
        else if (position == 4)
            Look(a, lane.Slot, round, true); // obstructed between offer and arbitration
        else
            ++lane.Eligible;
    }

    string Guard(Interaction command, int actor, Lane lane)
    {
        ++guards;
        Check(actor == lane.Expected && command.Actor == names[actor] && command.Verb == "audit" &&
            command.Epoch == Epoch && command.Target.Id == store[lane.Slot].Id &&
            command.Target.Generation == lane.Version && store[lane.Slot].Generation == lane.Version,
            "invalid command reached guard");
        if (lane.Permitted) return "";
        ++denied;
        return "access_changed";
    }

    bool Mark(Interaction command, Lane lane)
    {
        ref Parcel entry = ref store[lane.Slot];
        if (!lane.Permitted || command.Target.Generation != entry.Generation || command.Target.Id != entry.Id ||
            command.Actor != names[lane.Winner] || (lane.End != Ending.Recorded && lane.End != Ending.LostAck))
            ++staleWrites;
        if (entry.Marked >= entry.Generation) ++duplicateWrites;
        Check(staleWrites == 0 && duplicateWrites == 0, "unsafe write");
        entry.Marked = entry.Generation;
        ++writes;
        ++lane.Effects;
        return lane.End != Ending.LostAck;
    }

    static string NeverGuard(Interaction command) => throw new InvalidOperationException("old guard invoked");
    static bool NeverWrite(Interaction command) => throw new InvalidOperationException("old write invoked");

    void Settle(Lane lane, int round)
    {
        int a = lane.Winner;
        switch (lane.End)
        {
            case Ending.Stopped: room.Interrupt(a); break;
            case Ending.NewParcel: Publish(lane.Slot, lane.Version + 1); break;
            case Ending.NewWorker: ReplaceWorker(a, previous[a], shown[a]); break;
        }
        int held = room.Held;
        var frame = Look(a, lane.Slot, round, lane.End == Ending.Covered);
        if (lane.End == Ending.Covered) Check(room.Held == held - 1, "covered lease persisted");
        if (lane.End == Ending.Revoked) lane.Permitted = false; // after the sighting, before the guard
        lane.Recorded = room.Settle(a, shown[a], frame, c => Guard(c, a, lane), c => Mark(c, lane));
        bool written = lane.End == Ending.Recorded || lane.End == Ending.LostAck;
        Check(lane.Recorded == (lane.End == Ending.Recorded) && lane.Effects == (written ? 1 : 0),
            "unexpected mark or acknowledgement");
        Check(!room.Settle(a, shown[a], frame, NeverGuard, NeverWrite), "duplicate receipt");
        if (!written) return;
        if (lane.Recorded) ++verified;
        else ++lost;

        // Simulate a stale upstream listing after an actual write. No host close has run yet.
        // Reject both a same-generation publication and an entirely new approval.
        var listing = Look(a, lane.Slot, round);
        var retry = room.Commands(a).Ask(Phrase, listing);
        Check(retry.CanConfirm && retry.TargetId == store[lane.Slot].Id &&
            !room.Publish(retry.TargetId, lane.Version, true, tick) &&
            !room.Offer(a, retry, Look(a, lane.Slot, round)), "spent generation was reopened");
        ++replayBlocks;
    }

    void Race(int round, BinaryWriter log)
    {
        int count = round < 2 ? 1 : 32;
        var lanes = new Lane[count];
        for (int i = 0; i < count; ++i)
        {
            var lane = lanes[i] = new Lane(round, i);
            if (lane.Version > 2) Publish(lane.Slot, lane.Version);
            Check(store[lane.Slot].Generation == lane.Version && store[lane.Slot].Marked < lane.Version,
                "unexpected reuse");
        }
        Lane For(int a) => lanes[count == 1 ? 0 : (a - 1) / 8];
        var earlier = (ScopedTurn[])shown.Clone();
        QueueAll();
        Drain(a =>
        {
            Lane lane = For(a);
            previous[a] = Look(a, lane.Slot, round);
            shown[a] = room.Commands(a).Ask(Phrase, previous[a]);
            Check(shown[a].CanConfirm && shown[a].TargetId == store[lane.Slot].Id, "wrong preview");
        });

        Advance();
        for (int i = 0; i < Workers; ++i)
        {
            int a = At(i, Workers) + 1;
            Offer(round, a, For(a));
        }
        Check(room.Resolve(tick) == count && room.Held == count && room.Resolve(tick) == -1, "arbitration");
        Advance();
        for (int i = 0; i < Workers; ++i)
        {
            int a = At(i, Workers) + 1;
            Lane lane = For(a);
            var view = Look(a, lane.Slot, round);
            bool confirmed = room.Confirm(a, shown[a], view, c => Guard(c, a, lane));
            Check(confirmed == (a == lane.Expected), "wrong contender began");
            if (earlier[a] != null)
                Check(!room.Settle(a, earlier[a], view, NeverGuard, NeverWrite), "earlier approval spent");
            if (!confirmed) continue;
            Check(lane.Winner == 0, "two winners");
            lane.Winner = a;
            ++awards;
        }

        Advance();
        for (int i = 0; i < count; ++i) Settle(lanes[At(i, count)], round);
        Check(room.Held == 0, "orphaned lease");
        for (int i = 0; i < count; ++i)
        {
            Lane r = lanes[i];
            Check(r.Eligible == (count == 1 ? Workers : 4), "wrong pool");
            // Canonical lane order. Omit runtime-local receipt tokens and user text.
            foreach (int value in new[] { round, i, r.Slot, r.Version, r.Eligible, r.Winner, (int)r.End,
                r.Effects, r.Recorded ? 1 : 0, store[r.Slot].Generation }) log.Write(value);
        }
    }

    string Summary(string hash)
    {
        Check(bids == 1280 && droppedPackets == bids && awards == 130 && guards == 180 && denied == 16 &&
            writes == 34 && verified == 17 && lost == 17 && replayBlocks == writes, "host totals");
        return $"sha256={hash} actors={Workers} changed={changed} looks={queue.DispatchedCount} " +
            $"cancelled={queue.CancelledCount} expired={queue.ExpiredCount} hints={hints} " +
            $"replacements={replacements} late={droppedPackets} bids={bids} " +
            $"awards={awards} writes={writes} verified={verified} lost={lost} reopen_blocked={replayBlocks} " +
            $"stale_writes={staleWrites} duplicate_writes={duplicateWrites}";
    }
}
