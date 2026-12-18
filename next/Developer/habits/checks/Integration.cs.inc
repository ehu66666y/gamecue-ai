using System;
using System.Collections.Generic;
using System.Threading;
using LSM.GameAI;

static class Integration
{
    public static void Run(string[] choices, string[] p, Dictionary<string, int> scores, string id)
    {
        foreach (bool accept in new[] { false, true })
        using (var worker = new StoryWorker())
        {
            string wire = accept ? "{\"choice\":1}" : "{\"choice\":0}";
            if (!worker.StartProvider((_, prompt, count, ms, stop) =>
                count == 1 && prompt.Contains("\"choices\":[\"" + id + "\"]") ? wire : "invalid") ||
                !SpinWait.SpinUntil(() => worker.Ready, 3000)) throw new Exception("Provider not ready");
            var actor = new GestureDirection("stage", "save", "actor", choices, Array.Empty<string>());
            var frame = new GestureDirection.Frame("actor", "hall", p[2], p[3], p[4], 1, true, true);
            if (actor.Begin(worker, 0, frame, new Dictionary<string, int>()) != null ||
                actor.Status != "guarded" || !worker.Ready) throw new Exception("Empty scores submitted");
            var ticket = actor.Begin(worker, 5000, frame, scores);
            if (ticket == null) throw new Exception("No ticket");
            for (int i = 0; i < 500 && actor.Status == "waiting"; ++i)
            {
                actor.Tick(ticket, 5000, frame, .8f, .4f, .1f, .6f, .7f);
                Thread.Sleep(1);
            }
            if (actor.Status != (accept ? "playing" : "still") || actor.Gesture != (accept ? id : ""))
                throw new Exception("Unexpected direction result " + actor.Status);
            actor.Interrupt();
        }
    }
}
