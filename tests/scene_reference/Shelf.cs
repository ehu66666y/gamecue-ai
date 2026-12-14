using System;
using LSM.GameAI;

// The host pairs today's permitted offers with their public appearance and grid cell.
// Positions describe this sample shelf. A moving scene supplies the fresh cells instead.
public static class Shelf
{
    public static ReviewVote Propose(ReviewRequest current, ReviewChoice brassDisk,
        ReviewChoice glassRing, ReviewChoice glassDisk)
    {
        var brass = new[] { "brass", "黄铜" };
        var glass = new[] { "glass", "玻璃" };
        var disk = new[] { "disk", "disc", "圆片" };
        var ring = new[] { "ring", "环" };
        var rows = new[]
        {
            SceneReference.Publish(current, brassDisk, new[] { brass, disk }, 0, 1),
            SceneReference.Publish(current, glassRing, new[] { glass, ring }, 0, 0),
            SceneReference.Publish(current, glassDisk, new[] { glass, disk }, 1, 1)
        };
        if (Array.Exists(rows, row => row == null)) return null;
        Array.Sort(rows, (a, b) => a.Rank.CompareTo(b.Rank));
        return SceneReference.Vote(current, rows, new[] { "sample", "样本" }, new[] { "inspect", "检查" });
    }
}
