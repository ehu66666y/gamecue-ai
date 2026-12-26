using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

static class ClassProbe
{
    static readonly string[] Nouns = { "Mint", "Lily", "Vase", "薄荷", "百合", "瓷瓶" };
    static readonly string[] Empty = Array.Empty<string>();

    static void Require(bool ok, string note)
    {
        if (!ok) throw new Exception(note);
    }

    static void Reject(IDictionary<string,string> map, string[] nouns = null)
    {
        try { new SpeechGlossary(nouns ?? Nouns, Empty, map); }
        catch (ArgumentException) { return; }
        throw new Exception("Invalid glossary accepted");
    }

    static SpeechGlossary Vocabulary()
    {
        var many = new Dictionary<string,string>();
        for (int i=0; i<256; ++i) many.Add("group"+i,"Ab_9.-");
        Require(new SpeechGlossary(Nouns,Empty,many).Count == Nouns.Length,"limit");
        many.Add("overflow","flora");
        Reject(many);
        Reject(null);
        Reject(new Dictionary<string,string> {{"Plant","flora"},{" plant ","decor"}});
        foreach (string term in new[] {"", "  ", "Mint", "薄荷", "plant\n", "one", "left", "two plants", "两盆植物",
                                        "some?thing", "a\ue000", "b\ue001", "c\ue002", "d\ue003", "bad\u2028noun",
                                        new string('x',32) + " " + new string('y',32)})
            Reject(new Dictionary<string,string> {{term,"flora"}});
        foreach (string tag in new[] {null, "", "bad tag", "植物", "a/b", "a\ue003", new string('x',65)})
            Reject(new Dictionary<string,string> {{"plant",tag}});
        var map = new Dictionary<string,string> {
            {" PlAnt ","flora"}, {"植物","flora"}, {"绿植","flora"}, {"Potted\u3000 Plant","flora"},
            {new string('x',31) + " " + new string('y',32), new string('F',64)}
        };
        Reject(map,new[] {"bad\ue003"});
        var book = new SpeechGlossary(Nouns,Empty,map);
        map["植物"] = "decor";
        map.Clear();
        Require(book.Count == Nouns.Length,"aliases became names");
        return book;
    }

    static float Number(string s) => float.Parse(s,CultureInfo.InvariantCulture);

    static TurnContext Frame(string[] fields)
    {
        var items = new List<ObservedItem>();
        var player = new Dictionary<string,float>();
        var axis = new Dictionary<string,float>();
        foreach (string row in fields.Skip(3))
        {
            string[] i = row.Split(';');
            if (i[5] != "") axis.Add(i[0],Number(i[5]));
            if (i[7] != "") player.Add(i[0],Number(i[7]));
            items.Add(new ObservedItem(i[0],1,i[1],i[4].Split(','),i[3].Split(new[] {','},StringSplitOptions.RemoveEmptyEntries),new[] { i[2] },
                                      Number(i[6]),Number(i[8])));
        }
        return new TurnContext("helper",1,items.ToArray(),player,axis);
    }

    static void Main()
    {
        var head = new SpeechHead(File.ReadAllBytes("speech.bin"));
        var ledger = new InteractionSession(8);
        var verbs = new Dictionary<string,string[]> {
            {"inspect",new[] {"inspect","检查"}}, {"move",new[] {"move","移动"}}
        };
        var reader = new SpeechReader(head,ledger,verbs);
        var book = Vocabulary();
        var books = new Dictionary<string,SpeechGlossary> {
            {"tag",book}, {"live",null}, {"old",new SpeechGlossary(Nouns)},
            {"empty",new SpeechGlossary(Nouns,Empty,new Dictionary<string,string>())}
        };
        long tick = 0;
        var lines = File.ReadAllLines("cases.tsv");
        foreach (var line in lines)
        {
            var fields = line.Split('\t');
            reader.SetGlossary(books[fields[0]]);
            var result = reader.Ask(fields[2],Frame(fields),++tick,fields[1]);
            Console.WriteLine("OBS "+result.Route+"|"+result.Verb+"|"+result.TargetId+"|"+result.Reason);
        }
        reader.SetGlossary(book);
        var original = Frame(lines[0].Split('\t'));
        var changed = Frame(lines[0].Replace("herb,flora","herb").Split('\t'));
        var frame = original;
        int writes = 0;
        bool denied = false;
        var port = new CommandPort(reader,() => frame, _ => denied ? "denied" : "", action => {
            ++writes;
            Require(action.Verb == "inspect" && action.Target.Id == "a","wrong write");
            return true;
        });
        CommandPort.View Preview()
        {
            var view = port.Ask("Inspect the leftmost plant.",++tick);
            Require(view.Reason == "spatial_tag" && view.TargetId == "a" && writes == 0,"preview");
            return view;
        }
        var shown = Preview();
        reader.SetGlossary(book);
        Require(!port.Confirm(shown,++tick),"reinstalled vocabulary");
        shown = Preview();
        frame = changed;
        Require(!port.Confirm(shown,++tick),"changed tag");
        frame = original;
        shown = Preview();
        denied = true;
        Require(!port.Confirm(shown,++tick),"permission");
        denied = false;
        shown = Preview();
        Require(port.Confirm(shown,++tick) && writes == 0,"reservation");
        frame = changed;
        Require(!port.Settle(shown,++tick),"changed after confirmation");
        frame = original;
        shown = Preview();
        Require(port.Confirm(shown,++tick),"reserve for replacement");
        reader.SetGlossary(books["empty"]);
        Require(!port.Settle(shown,++tick),"replaced vocabulary");
        reader.SetGlossary(book);
        shown = Preview();
        Require(port.Confirm(shown,++tick) && port.Ask("Cancel.",++tick).Route == "cancel" &&
                !port.Settle(shown,++tick),"cancellation");
        shown = Preview();
        Require(port.Confirm(shown,++tick) && writes == 0 && port.Settle(shown,++tick) &&
                !port.Settle(shown,++tick) && writes == 1,"one confirmed write");
        Console.WriteLine("CLASSES PASS");
    }
}
