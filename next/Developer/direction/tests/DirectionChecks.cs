using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Threading;
using LSM.GameAI;
using Frame = LSM.GameAI.GestureDirection.Frame;

static class DirectionChecks
{
    static string _prompt, _wire;
    static volatile bool _entered;

    static void Check(bool ok)
    {
        if (!ok) throw new InvalidOperationException("Direction check failed");
    }

    static string Provider(string instructions, string prompt, int count, int budget, Func<bool> stopped)
    {
        if (instructions != StoryAdvisor.Instructions || budget <= 0 || count < 1 || count > 8)
            return "bad provider input";
        _prompt = prompt;
        _entered = true;
        if (_wire == "wait")
        {
            while (!stopped()) Thread.Sleep(1);
            return "{\"choice\":1}";
        }
        return _wire;
    }

    static string[] Ids(string text) => text == "" ? Array.Empty<string>() : text.Split(',');
    static string Save(string x) => x.Replace("\n", "~");
    static void Wait(Func<bool> ready)
    {
        var watch = Stopwatch.StartNew();
        while (!ready() && watch.ElapsedMilliseconds < 4000) Thread.Sleep(1);
        Check(ready());
    }

    static void Shared(StoryWorker worker)
    {
        Wait(() => worker.Ready);
        var a = new GestureDirection("w","s","one",new[]{"nod"},new[]{"key/warm"});
        var b = new GestureDirection("w","s","two",new[]{"nod"},new[]{"key/warm"});
        var frame = new Frame("one","room","plot","key","warm",0,true,false);
        var other = new Frame("two","room","plot","key","warm",0,true,false);
        _wire = "{\"choice\":1}";
        var old = a.Begin(worker,0,frame);
        Check(old != null && !a.AdvanceIdle(0));
        Wait(() => {
            a.Tick(old,0,frame,.8f,.4f,.1f,.6f,.7f);
            return a.Status == "prepared";
        });
        _entered = false;
        _wire = "wait";
        var second = b.Begin(worker,0,other);
        Wait(() => _entered);
        Check(a.End(old) && !b.End(old) && worker.Busy && b.End(second));
        Wait(() => worker.Ready);
        _wire = "{\"choice\":1}";
        var next = a.Begin(worker,500,frame);
        Check(next != null && !a.End(old) && !a.End(second));
        Wait(() => {
            a.Tick(next,500,frame,.8f,.4f,.1f,.6f,.7f);
            return a.Status == "prepared";
        });
        frame = new Frame("one","room","plot","key","warm",0,true,true);
        a.Tick(next,520,frame,.8f,.4f,.1f,.6f,.7f);
        Check(a.Tick(next,600,frame,.8f,.4f,.1f,.6f,.7f)>0 &&
            !a.ConfirmVisible(old,600,frame) && !a.ConfirmVisible(second,600,frame) &&
            a.ConfirmVisible(next,600,frame) && a.End(next) && a.AdvanceIdle(604800600) &&
            !a.ExportMemory().Contains("played") && a.ExportTrends().EndsWith("\n1|0|1"));
    }

    static string Run(StoryWorker worker, string[] p)
    {
        Wait(() => worker.Ready);
        string mode = p[12];
        string[] ids = Ids(p[0]);
        var actor = new GestureDirection("world","slot","actor",ids,Ids(p[1]),p[2]=="1",Ids(p[3]));
        ids[0] = "tampered";
        Check(actor.ImportMemory(p[8].Replace("~","\n"),p[9].Replace("~","\n"),0));
        Dictionary<string,int> scores = null;
        if (p[10] != "-")
        {
            scores = new Dictionary<string,int>();
            foreach (string s in Ids(p[10]))
            {
                var pair = s.Split(':');
                scores.Add(pair[0],int.Parse(pair[1]));
            }
        }
        _entered = false;
        _prompt = "";
        _wire = p[11];
        var preview = new Frame("actor",p[4],p[5],p[6],p[7],7,mode != "deny",false);
        var turn = actor.Begin(worker,0,preview,scores,mode == "wall" ? 100 : 3500,p[13]);
        string original = turn?.Prompt ?? "";
        scores?.Clear();
        string result = "";
        if (turn != null)
        {
            turn.Choices[0] = "tampered";
            if (mode == "cancel")
            {
                Wait(() => _entered);
                Check(actor.End(turn) && !actor.End(turn));
                Wait(() => worker.Ready);
            }
            else if (mode == "wall")
            {
                Wait(() => _entered);
                Thread.Sleep(120);
                actor.Tick(turn,0,preview,.8f,.4f,.1f,.6f,.7f);
                Wait(() => worker.Ready);
            }
            else
            {
                Wait(() => {
                    if (actor.Status != "waiting") return true;
                    Check(actor.Tick(turn,0,preview,.8f,.4f,.1f,.6f,.7f)==0);
                    return actor.Status != "waiting";
                });
                Check(!actor.ConfirmVisible(turn,0,preview) && actor.Weight == 0);
                if (mode == "corrupt")
                {
                    Check(!actor.ImportMemory("wrong",actor.ExportTrends(),0));
                    Check(actor.Begin(worker,0,preview)==null);
                }
                if (mode == "clear") Check(actor.ClearMemory(0));
                var live = new Frame(mode == "other" ? "other" : "actor",p[4],
                    mode == "plot" ? "changed" : p[5],p[6],p[7],mode == "revision" ? 8 : 7,
                    mode != "veto",true);
                int now = mode == "late" ? 3500 : 10;
                Check(actor.Tick(turn,now,live,mode=="pose" ? float.NaN : .8f,.4f,.1f,.6f,.7f,
                    1,mode == "witness") == 0);
                if (actor.Status == "playing")
                {
                    result = actor.Gesture;
                    Check(!actor.ConfirmVisible(turn,now,live));
                    if (mode == "rollback") actor.Tick(turn,0,live,.8f,.4f,.1f,.6f,.7f);
                    else if (mode == "stopped") actor.Tick(turn,80,preview,.8f,.4f,.1f,.6f,.7f);
                    else if (mode == "receipt_late") actor.Tick(turn,2010,live,.8f,.4f,.1f,.6f,.7f);
                    else if (mode == "unseen") actor.Tick(turn,1600,live,.8f,.4f,.1f,.6f,.7f);
                    else
                    {
                        Check(actor.Tick(turn,80,live,.8f,.4f,.1f,.6f,.7f)>0);
                        Check(!actor.ConfirmVisible(turn,79,live));
                        if (mode == "hidden")
                            live = new Frame("actor",p[4],p[5],p[6],p[7],7,false,true);
                        Check(actor.ConfirmVisible(turn,80,live) == (mode != "hidden"));
                        Check(!actor.ConfirmVisible(turn,80,live));
                    }
                }
            }
        }
        return string.Join("\t",actor.Status,result,original,_prompt,Save(actor.ExportMemory()),
            Save(actor.ExportTrends()));
    }

    public static void Main(string[] args)
    {
        using var worker = new StoryWorker();
        Check(worker.StartProvider(Provider));
        Shared(worker);
        using var output = new StreamWriter(args[1],false,new UTF8Encoding(false));
        output.WriteLine(StoryAdvisor.Instructions);
        foreach (string line in File.ReadAllLines(args[0]))
            output.WriteLine(Run(worker,line.Split('\t')));
        Console.WriteLine("DIRECTION_OK");
    }
}
