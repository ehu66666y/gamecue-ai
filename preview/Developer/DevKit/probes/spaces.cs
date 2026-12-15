using System;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

public sealed class Spacing
{
    static void Main()
    {
        var frame = new TurnContext("keeper",1,Array.Empty<ObservedItem>());
        int checks = 0;
        foreach (string input in new[]{ "\tbin","bin\n","a\tb","bin\u0085","\u0085bin",
                 "\u2029line","a\u2028b","\u00A0","\u3000","\u2003\u2002" })
        {
            bool refused = false;
            try { new SpeechGlossary(new[]{input}); }
            catch (ArgumentException) { refused = true; }
            if (!refused) throw new Exception("invalid name accepted");
            ++checks;
        }
        foreach (string space in new[]{ "\u00a0", "\u1680", "\u2005", "\u200a", "\u202f", "\u205f", "\u3000" })
        {
            var book = new SpeechGlossary(new[]{space+"bin"+space+"key"+space,"bin key"});
            if (book.Count != 1 || !book.Missing("pick bin key", frame) ||
                !book.Missing("pick bin"+space+"key",frame) || book.Missing("pick bin keyboard",frame))
                throw new Exception("spacing");
            ++checks;
        }
        Console.WriteLine("SPACING " + checks);
    }
}
