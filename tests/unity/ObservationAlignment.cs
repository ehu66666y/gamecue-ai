using System;
using LSM.GameAI;
using LSM.GameAI.Samples;
using UnityEngine;

// Compile with Samples~/Harbor/SceneAffordance.cs and the real UnityEngine
// Core and Physics modules. The geometry runs under Mono without a scene.
static class ObservationAlignment
{
    static int checks;

    static void Check(bool ok, string reason)
    {
        checks++;
        if (!ok) throw new Exception(reason);
    }

    static void Verify(Vector3 offset, Vector3 forward, float expected)
    {
        Check(SceneAffordance.TryMeasure(offset, forward, 100, out var distance, out var alignment),
            "Valid direction rejected.");
        var item = new ObservedItem("door", 1, "Door", new[] { "visit" }, Array.Empty<string>(),
            distance: distance, alignment: alignment);
        Check(item.Distance == offset.magnitude && Math.Abs(item.Alignment - expected) < 1e-6f,
            "Unexpected range or alignment.");
    }

    public static void Main()
    {
        // A 45-degree yaw and offset (3,0,3) produce a raw dot of 1.00000012 on Unity 2022.3.
        var yaw = new Quaternion(0, (float)Math.Sin(Math.PI / 8), 0, (float)Math.Cos(Math.PI / 8));
        var forward = yaw * Vector3.forward;
        var offset = new Vector3(3, 0, 3);
        Verify(offset, forward, 1);
        Verify(-offset, forward, -1);
        Verify(Vector3.up, forward, 0);
        Verify(Vector3.zero, forward, 0);
        Check(!SceneAffordance.TryMeasure(offset, forward, 1, out _, out _), "Range exceeded.");
        foreach (float bad in new[] { float.NaN, float.PositiveInfinity, float.NegativeInfinity })
        {
            var invalid = new Vector3(bad, 0, 0);
            Check(!SceneAffordance.TryMeasure(invalid, forward, 10, out _, out _), "Invalid offset.");
            Check(!SceneAffordance.TryMeasure(offset, invalid, 10, out _, out _), "Invalid direction.");
            Check(!SceneAffordance.TryMeasure(offset, forward, bad, out _, out _), "Invalid radius.");
        }
        bool rejected = false;
        try
        {
            new ObservedItem("door", 1, "Door", new[] { "visit" }, Array.Empty<string>(), alignment: 1.0001f);
        }
        catch (ArgumentException) { rejected = true; }
        Check(rejected, "The ledger must reject malformed input.");
        Console.WriteLine("GAMECUE_OBSERVATION_ALIGNMENT checks=" + checks);
    }
}
