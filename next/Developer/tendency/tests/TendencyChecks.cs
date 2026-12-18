using System;
using System.IO;
using System.Collections.Generic;
using System.Threading;
using System.Diagnostics;
using LSM.GameAI;
using Frame = LSM.GameAI.GestureDirection.Frame;

static class TendencyChecks
{
    static int calls;
    static readonly List<string> Prompts = new List<string>();
    static void Check(bool ok, string name)
    {
        if (!ok) throw new InvalidOperationException(name);
    }

    static string[] List(string text) => text.Length == 0 ? Array.Empty<string>() : text.Split(',');
    static Dictionary<string,int> Map(string text)
    {
        var map = new Dictionary<string,int>(StringComparer.Ordinal);
        foreach (var entry in List(text))
        {
            string[] pair = entry.Split(':');
            map.Add(pair[0],int.Parse(pair[1]));
        }
        return map;
    }

    static void Wait(Func<bool> done, string reason)
    {
        var watch = Stopwatch.StartNew();
        while (!done() && watch.ElapsedMilliseconds < 2500) Thread.Sleep(1);
        Check(done(),reason);
    }

    // Synthetic replies only. The native executable and any local service stay offline.
    static string Reply(string instructions,string prompt,int n,int ms,Func<bool> stopped)
    {
        Interlocked.Increment(ref calls);
        if (stopped() || n != 1 || ms < 1 || ms > 2400 ||
            !prompt.Contains("\"choices\":[\"z_tilt\"]")) return "invalid";
        Prompts.Add(prompt);
        return calls % 2 == 1 ? "{\"choice\":0}" : "{\"choice\":1}";
    }

    static Frame Line(int revision,bool talk=false,bool allowed=true) =>
        new Frame("glazier","wind_tunnel","pressure_drop","studies_fracture","focused",revision,allowed,talk);

    static void Flow(bool reverse)
    {
        int initial = calls;
        var ids = List("a_cover,h_listen,z_tilt");
        if (reverse) Array.Reverse(ids);
        var direction = new GestureDirection("mill","day7","glazier",ids,
            new[]{"studies_fracture/focused"},true);
        var prefs = Map("a_cover:500,z_tilt:500");
        var allowed = Map("a_cover:5,z_tilt:5");
        var history = new[]{"a_cover"};
        var quiet = GestureTendency.Choose(ids,Map(""),allowed,history,2700,300,250);
        var tie = GestureTendency.Choose(ids,prefs,allowed,List(""),2700,300,250);
        var shortLine = GestureTendency.Choose(ids,prefs,allowed,history,399,300,250);
        var review = GestureTendency.Choose(ids,prefs,allowed,history,2700,300,250);
        Check(GestureTendency.Choose(ids,null,allowed,history,2000,10,5).Reason=="invalid","null scores");
        Check(review.Begin(direction,null,0,Line(0))==null,"offline");
        string before = direction.ExportMemory();
        using (var worker = new StoryWorker())
        {
            Check(worker.StartProvider(Reply),"test provider");
            Wait(()=>worker.Ready,"ready");
            Check(quiet.Begin(direction,worker,10,Line(1))==null,"empty");
            Check(tie.Begin(direction,worker,11,Line(2))==null,"tie");
            Check(shortLine.Begin(direction,worker,12,Line(3))==null,"budget");
            Check(review.Begin(direction,worker,13,Line(4,false,false))==null,"permission");
            Check(calls==initial && direction.ExportMemory()==before,"skip side effects");
            var turn = review.Begin(direction,worker,14,Line(5));
            Check(turn!=null,"skip consumed a ticket");
            Wait(()=>{
                direction.Tick(turn,14,Line(5),.7f,.4f,.2f,.6f,.8f);
                return direction.Status=="prepared";
            },"first preview");
            Check(direction.ExportMemory()==before,"early reply recorded");
            direction.Tick(turn,80,Line(5,true),.7f,.4f,.2f,.6f,.8f,1,true);
            string still = direction.ExportMemory();
            Check(direction.Status=="still" && still!=before && calls==initial+1,"deliberate still");
            Check(review.Begin(direction,worker,100,Line(6))==null,"decision gap");
            var ready = review.Begin(direction,worker,2300,Line(7));
            Check(ready!=null,"next line");
            Wait(()=>{
                direction.Tick(ready,2300,Line(7),.7f,.4f,.2f,.6f,.8f);
                return direction.Status=="prepared";
            },"second preview");
            string prior = direction.ExportMemory();
            Check(quiet.Begin(direction,worker,2320,Line(8))==null,"skip should cancel");
            Check(direction.Tick(ready,2320,Line(7,true),.7f,.4f,.2f,.6f,.8f)==0 &&
                !direction.ConfirmVisible(ready,2320,Line(7,true)) && calls==initial+2,"stale callback");
            Check(prior.Contains("none|2220|") &&
                prior.Replace("none|2220|","none|2240|")==direction.ExportMemory(),"interruption recorded a pose");
        }
    }

    static void TimeSelection()
    {
        var ids = List("a_cover,h_listen,z_tilt,p_lean,j_face,d_study,u_watch,s_sway");
        var weights = new Dictionary<string,int>();
        var played = new string[64];
        for (int i=0; i<played.Length; i++)
        {
            played[i] = ids[i%8];
            weights[played[i]] = 500;
        }
        long t0 = Stopwatch.GetTimestamp();
        for (int i=0; i<2048; i++)
            Check(GestureTendency.Choose(ids,weights,weights,played,1200,100,200).Candidate==ids[0],"recency");
        long ticks = Stopwatch.GetTimestamp()-t0;
        File.WriteAllText("us.txt",(ticks*1000000L/Stopwatch.Frequency).ToString());
    }

    static void Main()
    {
        var output = new List<string>();
        foreach (string line in File.ReadAllLines("cases.tsv"))
        {
            string[] v = line.Split('\t');
            var plan = GestureTendency.Choose(List(v[0]),Map(v[1]),Map(v[2]),List(v[3]),
                int.Parse(v[4]),int.Parse(v[5]),int.Parse(v[6]));
            output.Add(string.Join("|",plan.Reason,plan.Candidate,plan.Score,plan.TtlMs));
        }
        Flow(false);
        Flow(true);
        Check(Prompts.Count==4 && Prompts[0]==Prompts[2] && Prompts[1]==Prompts[3] &&
            Prompts[0]!=Prompts[1] && Prompts[1].Contains("weeks_same_beat_tone_weight"),"projection order");
        File.WriteAllLines("prompts.txt",Prompts);
        TimeSelection();
        File.WriteAllLines("out.txt",output);
        Console.WriteLine("TENDENCY_OK");
    }
}
