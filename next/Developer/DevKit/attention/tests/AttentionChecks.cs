using System;
using System.IO;
using System.Text;
using LSM.GameAI.Cooperation;
using Journal = LSM.GameAI.Cooperation.ClueJournal;

sealed class AttentionChecks
{
    static int checks;
    static void Expect(bool value)
    {
        if (!value) throw new Exception("attention check " + checks);
        ++checks;
    }

    static void Main(string[] args)
    {
        using var log=new StreamWriter(args[0],false,new UTF8Encoding(false));
        log.WriteLine("category,direction,source,tied,recall,replay,expired");
        for (int c=0; c<16; ++c)
        for (int d=1; d<=4; ++d)
        for (int s=1; s<=2; ++s)
        {
            int other = 1 + d%4, second = (c+5)%16;
            var space = new Journal.Session(12);
            var a = new Attention(4,1,1,space);
            var b = new Attention(4,2,1,space);
            var z = new Attention(4,3,1,space);
            var foreign = new Attention(4,2,1,new Journal.Session(12));
            int seen = a.Observe(10,12,s,d,c);
            Expect(seen == 1 && foreign.Tell(a,seen,12) == 0);
            int hint=b.Tell(a,seen,12);
            Expect((hint!=0)==(s==Journal.Sight));
            Expect(z.Tell(b,hint,12)==0);
            if (s==Journal.Sound)
            {
                Expect(b.Read(c,12)==null);
                hint=b.Observe(12,10,s,d,c);
            }
            var shown=b.Read(c,12);
            Expect(shown.Direction==d && shown.Response==(s==1 ? "look" : "listen"));
            Expect(shown.ObservedAt==(s==1 ? 10:12) && shown.ReceivedAt==12 && shown.Expires==22);
            Expect(!a.Current(shown,12) && !foreign.Current(shown,12));
            var unrelated=b.Observe(13,40,Journal.Sound,other,second);
            var keep=b.Read(second,13);
            Expect(unrelated!=0 && b.Current(shown,13));
            var msg=a.Retract(seen,14);
            Expect(msg!=null && a.Read(c,14)==null && z.Tell(a,seen,14)==0);
            Expect(b.Current(shown,14) && !b.NotifyRetraction(msg,13));
            for (int k=0; k<18; ++k) Expect(a.Observe(14,9,Journal.Sight,other,c)!=0);
            bool recalled=b.NotifyRetraction(msg,15);
            Expect(recalled==(s==1));
            Expect(!b.NotifyRetraction(msg,15) && !foreign.NotifyRetraction(msg,15));
            if (s==2) Expect(b.Retract(hint,15)!=null);
            Expect(!b.Current(shown,15) && b.Read(c,15)==null && b.Current(keep,15));
            Expect(b.Observe(16,4,Journal.Sight,d,c)!=0);
            var first=b.Read(c,16);
            Expect(b.Current(first,16) && b.Observe(16,1,Journal.Sight,other,c)!=0);
            var tie=b.Read(c,16);
            Expect(tie.Response=="ask" && tie.Direction==0 && !b.Current(tie,16));
            Expect(!b.Current(first,16) && !b.Current(first,17));
            var fresh=b.Read(c,17);
            Expect(fresh.Direction==d && b.Current(fresh,17));
            Expect(!b.Current(fresh,16) && b.Current(fresh,19) && !b.Current(fresh,20));
            Expect(b.Current(keep,20) && b.Observe(20,1,Journal.Sound,d,c)!=0);
            var low=b.Read(c,20);
            Expect(b.Observe(20,1,Journal.Sight,other,c)!=0);
            Expect(b.Read(c,20).Direction==other && !b.Current(low,20) && b.Read(c,21)==null);
            for (int i=0; i<16; ++i) Expect(b.Observe(21,3,Journal.Sight,other,c)!=0);
            Expect(!b.Current(keep,21) && !b.Current(shown,22));
            Expect(b.Read(-1,22)==null && b.Read(c,24)==null);
            log.WriteLine($"{c},{d},{s},{tie.Response},{(recalled?1:0)},{(b.Current(first,24)?1:0)},{(b.Read(c,24)==null?1:0)}");
        }
        Console.WriteLine("ATTENTION_OK 128 " + checks);
    }
}
