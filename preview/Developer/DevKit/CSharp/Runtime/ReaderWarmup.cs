using System;
using System.Collections.Generic;

namespace LSM.GameAI.Cooperation
{
    /// <summary>Optional loading-time exercise. Never pass the game's ledger or its own observations.</summary>
    public static class ReaderWarmup
    {
        public static void Run(SpeechHead sharedHead)
        {
            var catalog = new Dictionary<string,string[]> { {"mark",new[]{"mark","标记"}} };
            var reader = new SpeechReader(sharedHead, new InteractionSession(1), catalog);
            reader.SetGlossary(new SpeechGlossary(new[]{"tile","tile tray","pebble","瓷片","瓷片盘","卵石"}));
            var items = new[] {
                new ObservedItem("tile",1,"tile",new[]{"mark"},Array.Empty<string>(),new[]{"瓷片"},1,0.6f),
                new ObservedItem("pebble",1,"pebble",new[]{"mark"},Array.Empty<string>(),new[]{"卵石"},2,0.7f)
            };
            var view = new TurnContext("rehearsal",1,items);
            string[] phrases = { "Mark the tile.", "标记卵石。", "Mark the tile tray.", "取消。", "Mark the one closest to you.",
                                 "Is it normal to mark a tile?", "先别标记瓷片。", "The pebble, please." };
            for (int i=0; i<phrases.Length; ++i)
            {
                reader.Ask(phrases[i],view,i+1,i==phrases.Length-1 ? "mark" : "");
                reader.Invalidate();
            }
            var port = new DialoguePort(reader,view.Actor,() => view,_ => "",_ => false);
            var prior = port.Ask("Mark the tile.",10);
            port.Confirm(prior,11);
            var next = port.Ask("Actually, mark the pebble.",12);
            port.Confirm(next,13);
            port.Ask("标记它。",14);
            port.Ask("标记瓷片，不对，标记卵石。",15);
            port.Ask("Cancel that.",16);
            port.Stop();
            // Include the edit verifier's model load and optional JIT work.
            sharedHead.Scores("\ue003wait, please \ue000 it instead",true,true,false,true);
            port.Ask("Mark the tile.",17);
            port.Ask("Wait, please mark it instead.",18);
            port.Stop();
        }
    }
}
