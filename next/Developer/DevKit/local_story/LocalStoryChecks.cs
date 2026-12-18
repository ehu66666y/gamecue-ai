using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using LSM.GameAI;

// The driver alone waits or reads fixtures. The runtime is polled by the game.
static class LocalStoryChecks
{
    const string Model = "studio/local-8b:q4";
    const string Instructions = StoryAdvisor.Instructions;
    static readonly string[] Catalog = { "nod", "wave" };
    static void Check(bool pass, string what)
    {
        if (!pass) throw new InvalidDataException(what);
    }

    static void Wait(Func<bool> done, string what, int limit = 4000)
    {
        var clock = Stopwatch.StartNew();
        while (!done())
        {
            Check(clock.ElapsedMilliseconds < limit, what);
            Thread.Sleep(1);
        }
    }

    static StoryWorker.Reply Read(StoryWorker worker, int job, string name)
    {
        StoryWorker.Reply reply = null;
        Wait(() => (reply = worker.Poll()) != null, "no reply " + name);
        Check(reply.Job == job && worker.Poll() == null && !worker.Busy, "reply identity " + name);
        Wait(() => worker.Ready, "not ready " + name, 500);
        return reply;
    }

    static void CheckPrivacy(StoryWorker worker, int port)
    {
        foreach (var bad in new[] { "", "a\r\nX:y", "two words", "https://example.invalid", "../m", "a//b",
                                     "/model", "a?key=x", new string('m', 97) })
            Check(!LocalStory.Start(worker, port, bad), "model validation");
        Check(!LocalStory.Start(worker, 0, Model) && !LocalStory.Start(worker, 65536, Model), "port range");
        var advisor = new StoryAdvisor("private_world", "private_save", "private_actor", Catalog);
        Check(advisor.Update(0, "private", "lost", "arrive", "warm"), "advisor");
        var prompt = advisor.Request(0).Prompt;
        Check(worker.Submit(Instructions, prompt, 2) == 0 && LocalStory.Start(worker, port, Model), "opt in");
        Wait(() => worker.Ready, "provider launch");
        Check(!LocalStory.Start(worker, port, Model), "second start");
        Check(worker.Submit(Instructions, new string('m', 4097), 2) == 0, "prompt length");
        void Reject(string instructions, string body, int count)
        {
            int id = worker.Submit(instructions, body, count);
            Check(id > 0, "invalid fixture");
            var reply = Read(worker, id, "private");
            Check(reply.Wire == "" && reply.Error == "invalid", "unapproved prompt");
        }
        Reject("private_instructions", prompt, 2);
        Reject(Instructions, prompt, 1);
        Reject(Instructions, "private_player_text", 2);
        Reject(Instructions, prompt.Replace("\"v\":1", "\"v\":1,\"v\":1"), 2);
        Reject(Instructions, prompt.Replace("\"v\":1", "\"v\":1,\"save\":\"private_save\""), 2);
        Reject(Instructions, prompt.Replace("\"nod\"", "\"private text\""), 2);
        Reject(Instructions, prompt.Replace("\"count\":0", "\"count\":0,\"actor\":\"private_actor\""), 2);
        Reject(Instructions, prompt.Replace("\"nod\"", "\"wave\""), 2);
        Console.WriteLine("LOCAL privacy");
    }

    static void Case(StoryWorker worker, string name, int expected)
    {
        var story = new GestureRecollection("private_world", "private_save", "private_actor",
            Catalog, new[] { "arrive/warm" }, true, new[] { "calm" });
        Check(story.Update(0, name, "lost", "arrive", "warm"), name);
        if (name == "weekly")
        {
            var first = story.Request(0);
            Check(story.Resolve(first, 0, "{\"choice\":1}", true) == "nod" &&
                story.Report(first, 0, true), "history seed");
        }
        Check(story.Observe(3000, "door"), name);
        var ticket = story.Request(3000);
        var prompt = story.Prompt(ticket, 3000);
        var before = story.MemorySummary();
        var trends = story.ExportTrends();
        var clock = Stopwatch.StartNew();
        int job = worker.Submit(Instructions, prompt, ticket.Choices.Length, name == "timeout" ? 180 : 3000);
        Check(job > 0 && worker.Busy && worker.Submit(Instructions, prompt, 2) == 0, "single flight " + name);
        if (name == "cancel" || name == "close")
        {
            Wait(() => File.Exists("seen-" + name), "no request " + name, 1000);
            Check(clock.ElapsedMilliseconds < 1000 && worker.Poll() == null, "blocked submit " + name);
            clock.Restart();
            story.Interrupt();
            if (name == "cancel")
            {
                worker.Cancel();
                Wait(() => worker.Ready, "cancel", 500);
            }
            else worker.Close();
            Check(clock.ElapsedMilliseconds < 500 && !worker.Busy && worker.Poll() == null &&
                !story.Pending(ticket, 3000) && story.MemorySummary() == before, "abandon " + name);
        }
        else
        {
            var reply = Read(worker, job, name);
            if (name == "timeout") Check(clock.ElapsedMilliseconds < 1000 && reply.Error == "timeout", name);
            if (expected < 0)
                Check(reply.Error == (name == "timeout" ? "timeout" : "invalid") && reply.Wire == "", "accepted " + name);
            else
                Check(reply.Error == "" && reply.Wire == "{\"choice\":" + expected + "}", "rejected " + name);
            if (name == "scene_changed") story.Update(3000, "elsewhere", "lost", "arrive", "warm");
            long now = name == "expired" ? 6500 : 3000;
            if (name == "expired")
            {
                Check(!story.Pending(ticket, now), name);
                before = story.MemorySummary();
                trends = story.ExportTrends();
            }
            bool permitted = name != "denied" && name != "denied_zero";
            string gesture = story.Resolve(ticket, now, reply.Wire, permitted);
            bool allowed = expected > 0 && permitted && name != "scene_changed" && name != "expired";
            Check(gesture == (allowed ? Catalog[expected - 1] : "") &&
                story.Resolve(ticket, now, reply.Wire, true) == "", "host decision " + name);
            bool played = name != "not_played";
            Check(story.Report(ticket, now, played) == allowed && !story.Report(ticket, now, true), "ack " + name);
            Check((story.MemorySummary() != before) == (allowed && played || permitted && expected == 0), "memory " + name);
            Check((story.ExportTrends() != trends) == (allowed && played), "trends " + name);
        }
        Console.WriteLine("LOCAL " + name);
    }

    public static void Main()
    {
        using var worker = new StoryWorker();
        CheckPrivacy(worker, int.Parse(File.ReadAllText("port.txt")));
        foreach (var line in File.ReadAllLines("cases.txt"))
        {
            var pair = line.Split(' ');
            Case(worker, pair[0], int.Parse(pair[1]));
        }
        Console.WriteLine("GAMECUE_LOCAL_OK");
    }
}
