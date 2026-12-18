using System;
using System.IO;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

// This class exists only in the temporary fault-injection executable.
public static class ClockFault
{
    public static int Point;
    public static int Hits;
    public static void Checkpoint(int point)
    {
        if (point!=Point) return;
        ++Hits;
        throw new RegexMatchTimeoutException();
    }
}

public static class ExpiryProbe
{
    static int writes, checks;
    static void Require(bool value, string code)
    {
        ++checks;
        if (!value) throw new Exception("deadline invariant " + code + " failed in phase " + ClockFault.Point);
    }

    public static void Main()
    {
        string[] stops={"Stop!","Hold it there. Nobody's cleared the ropes yet.","Please wait a second.",
            "Cancel that; I need to see the ledger.","等等！我再看看。","请先别动。","全部撤销。","停手"};
        string[] uncertain={"Mark the tile.", "Never mind the dust, mark the tile.","Did you say stop?",
            "The next sign says 'stop'.","取消是哪个键？","把瓷片标记一下。","Stopwatch time?", "先别动手柄的设置。"};
        var subject=new ObservedItem("tile",1,"tile",new[]{"mark"},Array.Empty<string>(),new[]{"瓷片"},1,.6f);
        var other=new ObservedItem("pebble",1,"pebble",new[]{"mark"},Array.Empty<string>(),new[]{"卵石"},2,.7f);
        var frame=new TurnContext("clerk",1,new[]{subject,other});
        var head=new SpeechHead(File.ReadAllBytes("speech.bin"));
        var reader=new SpeechReader(head,new InteractionSession(1),
            new Dictionary<string,string[]> { {"mark",new[]{"mark","标记"}} });
        reader.SetGlossary(new SpeechGlossary(new[]{"tile","pebble","瓷片","卵石"}));
        var port=new DialoguePort(reader,frame.Actor,()=>frame,_=>"",_=>{ ++writes; return true; });
        long tick=0;
        int cases=0;
        foreach (int point in new[]{1,2,3,4})
        foreach (bool reserve in new[]{false,true})
        foreach (bool stop in new[]{false,true})
        foreach (string text in stop ? stops : uncertain)
        {
            var first=port.Ask("Mark the tile.",++tick);
            Require(first.Route=="preview" && first.TargetId=="tile","setup");
            if (reserve) Require(port.Confirm(first,++tick),"reservation");
            int before=ClockFault.Hits;
            ClockFault.Point=point;
            var next=port.Ask(text,++tick);
            Require(before+1==ClockFault.Hits, "fault count");
            Require(next.Route==(stop ? "cancel" : "clarify"), "intent");
            Require(next.Reason=="timeout" && next.Verb=="" && next.TargetId=="","observable failure");
            ClockFault.Point=0;
            Require(!port.Running && port.Pending==null,"retired");
            Require(!port.Confirm(first,++tick) && !port.Settle(first,++tick),"expired");
            Require(!port.Confirm(next,++tick) && !port.Settle(next,++tick),"no replacement");
            Require(port.Ask("The pebble.",++tick).Route!="preview","no inherited verb");
            Require(writes==0,"no effects");
            port.Stop();
            ++cases;
        }
        var ok=port.Ask("Mark the pebble.",++tick);
        Require(ok.Route=="preview" && ok.TargetId=="pebble" && port.Confirm(ok,++tick),"recovery");
        Require(port.Settle(ok,++tick) && !port.Settle(ok,++tick) && writes==1,"commit once");
        Console.WriteLine("DEADLINE_OK " + cases + " hits=" + ClockFault.Hits + " checks=" + checks);
    }
}
