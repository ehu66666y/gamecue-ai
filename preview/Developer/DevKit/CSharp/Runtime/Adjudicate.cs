using System;
using System.Linq;
using System.Collections.Generic;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // All three heads share tokenization. A class is never a verb, target,
        // permission or action. Never replace an expired or unobserved name.
        static bool Top(double[] x, int start, int winner, double margin = 0)
        {
            for (int j = 0; j < 5; ++j)
                if (j != winner && x[start+winner] <= x[start+j]+margin) return false;
            return true;
        }

        Result NamedChoice(Span name, string reason, TurnContext frame, long tick, string action)
        {
            var fresh = live.Ask(name.Alias,frame,tick,action);
            if (fresh.Route != "preview" || fresh.Verb != action || !name.Ids.SetEquals(new[]{fresh.TargetId}))
                return Hold("unconfirmed");
            return new Result(fresh,reason);
        }

        // Smaller cosine means a larger turn. Absolute gaze and a relative
        // comparison have different thresholds. Ties never use roster order.
        Result OffCentre(Span category, TurnContext frame, long tick, string verb)
        {
            ObservedItem choice = null;
            double best = 2, next = 2;
            foreach (var item in frame.Items)
            {
                if (!item.Verbs.Contains(verb) || (category != null && !category.Ids.Contains(item.Id))) continue;
                if (item.Alignment < best)
                {
                    next = best;
                    best = item.Alignment;
                    choice = item;
                }
                else if (item.Alignment < next) next = item.Alignment;
            }
            if (choice == null || next > 1 || next-best <= 0.001) return Hold("ambiguous");
            var proof = live.Ask(choice.Label,frame,tick,verb);
            if (proof.Route != "preview" || proof.Verb != verb || proof.TargetId != choice.Id)
                return Hold("unconfirmed");
            return new Result(proof,"off_centre");
        }

        static readonly Dictionary<long,long> ScopeAnchors = new Dictionary<long,long>
        {
            { 63L, 327681L },
            { 19978L, 2L },
            { 19981L, 537264128L },
            { 20182L, 33554432L },
            { 20320L, 8L },
            { 20462L, 8192L },
            { 20551L, 68719476736L },
            { 20559L, 524288L },
            { 20808L, 4096L },
            { 20877L, 16392L },
            { 20960L, 2147483649L },
            { 21035L, 69256609808L },
            { 21069L, 2L },
            { 21152L, 8192L },
            { 21160L, 8192L },
            { 21448L, 2147483648L },
            { 21464L, 2147483648L },
            { 21478L, 16512L },
            { 21491L, 41943040L },
            { 21527L, 65537L },
            { 21543L, 8589934592L },
            { 21571L, 131072L },
            { 21591L, 8589934592L },
            { 21710L, 131072L },
            { 21834L, 131072L },
            { 21999L, 4096L },
            { 22043L, 8589934592L },
            { 22810L, 16384L },
            { 22905L, 33554432L },
            { 22909L, 1073745920L },
            { 23427L, 33555456L },
            { 23545L, 135168L },
            { 23601L, 5120L },
            { 24038L, 16777216L },
            { 24110L, 8L },
            { 24324L, 8192L },
            { 24402L, 512L },
            { 24456L, 512L },
            { 24536L, 256L },
            { 25104L, 4096L },
            { 25402L, 512L },
            { 25442L, 8192L },
            { 25764L, 16L },
            { 26152L, 2L },
            { 26159L, 512L },
            { 26469L, 73728L },
            { 28431L, 256L },
            { 29997L, 16L },
            { 30041L, 16L },
            { 30495L, 512L },
            { 31561L, 2048L },
            { 34892L, 1073745920L },
            { 34917L, 8192L },
            { 34987L, 2147483648L },
            { 35797L, 8192L },
            { 35830L, 131072L },
            { 35831L, 8L },
            { 36817L, 6291456L },
            { 36824L, 2147483648L },
            { 36825L, 4096L },
            { 36828L, 824633720832L },
            { 37117L, 2147483648L },
            { 38500L, 33554432L },
            { 57344L, 17179869184L },
            { 2556004L, 4096L },
            { 2556019L, 4294967808L },
            { 6553711L, 4096L },
            { 6881382L, 68719804416L },
            { 6881395L, 512L },
            { 7209071L, 68719869968L },
            { 7274603L, 4096L },
            { 7274610L, 68753358848L },
            { 1308653300L, 2147483648L },
            { 1309101568L, 68719542272L },
            { 1309496303L, 2147483648L },
            { 1309497642L, 512L },
            { 1309498361L, 34359738368L },
            { 1309499140L, 16L },
            { 1309499333L, 16L },
            { 1309500975L, 34359771136L },
            { 1309504808L, 16L },
            { 1309507837L, 70866960384L },
            { 1309510017L, 69189271568L },
            { 1309510569L, 2147483648L },
            { 1309510584L, 68719476736L },
            { 1309511689L, 32768L },
            { 1309532160L, 262160L },
            { 1312445797L, 1L },
            { 1313559117L, 2L },
            { 1314884581L, 8192L },
            { 1323651661L, 2L },
            { 1323653398L, 33554432L },
            { 1326993736L, 4096L },
            { 1331453599L, 536870912L },
            { 1331717989L, 1073741832L },
            { 1343382896L, 33554432L },
            { 1346853250L, 65536L },
            { 1348226571L, 537133056L },
            { 1363693069L, 262160L },
            { 1363694123L, 536870912L },
            { 1363705561L, 131072L },
            { 1363708289L, 4294967296L },
            { 1364020870L, 536870912L },
            { 1365807357L, 2147483648L },
            { 1366711198L, 131072L },
            { 1377456666L, 2147483650L },
            { 1377460813L, 65538L },
            { 1378579752L, 32768L },
            { 1378580100L, 33554432L },
            { 1378586633L, 32768L },
            { 1386766923L, 1073741824L },
            { 1387502206L, 4L },
            { 1400065919L, 68719476736L },
            { 1404785703L, 1073741824L },
            { 1406235568L, 256L },
            { 1406561672L, 537133072L },
            { 1406689175L, 2147483648L },
            { 1407421423L, 34359869440L },
            { 1407879553L, 4096L },
            { 1408192229L, 1073745920L },
            { 1412204993L, 256L },
            { 1420906220L, 4096L },
            { 1436314402L, 66048L },
            { 1446278370L, 131072L },
            { 1462260970L, 65536L },
            { 1494896197L, 2147483649L },
            { 1494899729L, 2147483649L },
            { 1501384205L, 8589934592L },
            { 1501384326L, 4128L },
            { 1501384911L, 328192L },
            { 1501385751L, 8589934592L },
            { 1501385826L, 65536L },
            { 1501402814L, 512L },
            { 1501718428L, 68719542272L },
            { 1543065222L, 32L },
            { 1543075648L, 1048576L },
            { 1546738045L, 4096L },
            { 1546738563L, 1073741824L },
            { 1546741295L, 4294967296L },
            { 1546745128L, 4294967296L },
            { 1546746775L, 68719476736L },
            { 1546750337L, 4294967296L },
            { 1546752009L, 4294967296L },
            { 1549684366L, 512L },
            { 1576173263L, 2147549698L },
            { 1580097497L, 68L },
            { 1580098065L, 4164L },
            { 1586793445L, 8192L },
            { 1593858507L, 1073741824L },
            { 1594119207L, 1073741824L },
            { 1594130703L, 256L },
            { 1599301110L, 2L },
            { 1603752264L, 4096L },
            { 1609271681L, 8192L },
            { 1611550280L, 65536L },
            { 1626573185L, 4096L },
            { 1645235725L, 8589934592L },
            { 1645237271L, 8589934592L },
            { 1645306099L, 4096L },
            { 1645306641L, 4096L },
            { 1645307657L, 512L },
            { 1645316481L, 4294971392L },
            { 1645318153L, 4294971392L },
            { 1649119161L, 6291456L },
            { 1649626959L, 16L },
            { 1653821263L, 256L },
            { 1660898858L, 4096L },
            { 1667386922L, 131072L },
            { 1667392016L, 34359869440L },
            { 1670551140L, 32768L },
            { 1698059998L, 536870928L },
            { 1698259472L, 34359869440L },
            { 1698586371L, 16L },
            { 1707184057L, 6291456L },
            { 1709206741L, 2147483648L },
            { 1709792305L, 2147483648L },
            { 1713923674L, 65536L },
            { 1714376544L, 2L },
            { 1714381329L, 2L },
            { 1727294307L, 131072L },
            { 1728012817L, 12L },
            { 1728073229L, 524288L },
            { 1728073807L, 524288L },
            { 1728076058L, 524288L },
            { 1728663082L, 512L },
            { 1728671929L, 512L },
            { 1728679879L, 512L },
            { 1729984320L, 1048576L },
            { 1734692394L, 4096L },
            { 1734693927L, 1073741824L },
            { 1809092483L, 8192L },
            { 1822518485L, 2147483648L },
            { 1940936488L, 8L },
            { 1968797504L, 262144L },
            { 1988382455L, 512L },
            { 1988383783L, 4096L },
            { 1988393070L, 512L },
            { 1997230640L, 256L },
            { 1997240128L, 512L },
            { 1997244865L, 256L },
            { 2000707456L, 1048576L },
            { 2000709405L, 1048576L },
            { 2020498330L, 1073741824L },
            { 2020498334L, 512L },
            { 2024821296L, 256L },
            { 2024830784L, 256L },
            { 2066501129L, 33554432L },
            { 2066501260L, 33554432L },
            { 2068401946L, 537001984L },
            { 2068402736L, 68719542272L },
            { 2068413257L, 131072L },
            { 2073513606L, 537264144L },
            { 2128175633L, 4294971404L },
            { 2129100525L, 1073741824L },
            { 2164085798L, 65536L },
            { 2166001593L, 6291456L },
            { 2218610187L, 256L },
            { 2286702093L, 8589934592L },
            { 2286703639L, 8589934592L },
            { 2306958895L, 68719542272L },
            { 2311163847L, 512L },
            { 2311675799L, 512L },
            { 2342816710L, 512L },
            { 2343064460L, 512L },
            { 2343591831L, 512L },
            { 2346027989L, 4096L },
            { 2348060615L, 65536L },
            { 2348061977L, 131072L },
            { 2348240736L, 68L },
            { 2348911604L, 65536L },
            { 2381549511L, 536870912L },
            { 2389529136L, 256L },
            { 2393608121L, 6291456L },
            { 2411286026L, 6291456L },
            { 2413323823L, 135168L },
            { 2413383999L, 2097152L },
            { 2413388426L, 8L },
            { 2413389359L, 2L },
            { 2413390625L, 8L },
            { 2413399993L, 2097152L },
            { 2413400524L, 2097152L },
            { 2426621482L, 1073741824L },
            { 2426622271L, 4194304L },
            { 2426625073L, 135176L },
            { 2426626577L, 4096L },
            { 2426627631L, 2L },
            { 2426638265L, 4194304L },
            { 2426638796L, 4194304L },
            { 2446157669L, 131072L },
            { 2501463686L, 34359869440L },
            { 2523174750L, 65536L },
            { 2525974463L, 1073741824L },
            { 2533394817L, 8192L },
            { 2539803213L, 6291456L },
            { 2663084262L, 72L },
            { 3758096416L, 8L },
            { 3758117927L, 1073741824L },
            { 3758153729L, 4294967296L },
            { 3758161952L, 8L },
            { 137445834867L, 4294967296L },
            { 137446424681L, 8388608L },
            { 137446752367L, 4096L },
            { 141197049888L, 2L },
            { 416613924979L, 16384L },
            { 416618250355L, 1073745920L },
            { 416618512486L, 256L },
            { 416618512500L, 67584L },
            { 416618578017L, 8L },
            { 416618643557L, 1073741824L },
            { 416618709095L, 1048576L },
            { 416618905714L, 2147549186L },
            { 416619036711L, 68719476736L },
            { 416619036783L, 20480L },
            { 416619167841L, 640L },
            { 416619298916L, 65536L },
            { 416619298930L, 1073741824L },
            { 416619429927L, 536870944L },
            { 416619429989L, 512L },
            { 416619429992L, 131072L },
            { 416619692137L, 524288L },
            { 420913152114L, 2147483648L },
            { 420913414246L, 65536L },
            { 420913414248L, 33554432L },
            { 420914069618L, 16L },
            { 420914069620L, 536870912L },
            { 420914462836L, 32768L },
            { 425208119406L, 4L },
            { 425208381548L, 69256609808L },
            { 425208381550L, 524288L },
            { 425208578159L, 4294971392L },
            { 425208774767L, 8589938688L },
            { 425209036910L, 33554432L },
            { 425209036917L, 76L },
            { 425209233505L, 131072L },
            { 429498826850L, 4096L },
            { 429498826863L, 570720256L },
            { 429503348838L, 4096L },
            { 429503348854L, 524288L },
            { 429503610979L, 2147483648L },
            { 429503610980L, 1L },
            { 429503610994L, 1572864L },
            { 429504004128L, 1073742848L },
            { 429504004197L, 1L },
            { 433793794148L, 1073741824L },
            { 433793794151L, 32L },
            { 433793794159L, 4096L },
            { 433798053992L, 4096L },
            { 433798054003L, 4096L },
            { 433798054006L, 537165840L },
            { 433798316141L, 66048L },
            { 433798316142L, 66048L },
            { 433798578292L, 68753358848L },
            { 433798840425L, 65536L },
            { 433798840432L, 2147483648L },
            { 433798905967L, 536870928L },
            { 433798905973L, 2147483648L },
            { 433799168100L, 262146L },
            { 433799168102L, 32L },
            { 433799233641L, 33554432L },
            { 433799299111L, 4104L },
            { 433799299173L, 2147483648L },
            { 433799561315L, 68753063936L },
            { 438088761459L, 524288L },
            { 438093283429L, 512L },
            { 438093545582L, 4096L },
            { 442388250724L, 537002000L },
            { 442388250740L, 4096L },
            { 442388512886L, 4294971392L },
            { 442388840549L, 524288L },
            { 442388840559L, 262144L },
            { 442388906016L, 4294972416L },
            { 442388906094L, 2147483648L },
            { 442388906095L, 536875040L },
            { 442388906100L, 32L },
            { 442389102693L, 32L },
            { 442389299301L, 65536L },
            { 446682955876L, 66050L },
            { 446682955891L, 512L },
            { 446682955894L, 65570L },
            { 446683218030L, 68753098792L },
            { 446683218036L, 65536L },
            { 446683480178L, 33554432L },
            { 446683873312L, 1L },
            { 446683873397L, 262176L },
            { 446683873399L, 1L },
            { 450973663336L, 2L },
            { 450974122092L, 4096L },
            { 450978054255L, 2147483648L },
            { 450978250784L, 2048L },
            { 450978709605L, 2L },
            { 450978775147L, 8589934592L },
            { 450979102752L, 1L },
            { 450979102835L, 256L },
            { 450979168355L, 2147614720L },
            { 450979430501L, 131072L },
            { 455274201203L, 2147487754L },
            { 459568119909L, 262160L },
            { 459568382064L, 69256642576L },
            { 463858565223L, 4294967296L },
            { 463858565225L, 536870912L },
            { 463858565232L, 536870912L },
            { 463858565234L, 4096L },
            { 463858565241L, 64L },
            { 463862825075L, 2L },
            { 463862825076L, 327680L },
            { 463863021678L, 68719476736L },
            { 463863087206L, 50331648L },
            { 463863349355L, 66052L },
            { 463863742575L, 66048L },
            { 463863742582L, 66048L },
            { 463863939177L, 4096L },
            { 468153532519L, 536870912L },
            { 468153532521L, 1073741824L },
            { 468153532525L, 549755813888L },
            { 468153532537L, 274877906944L },
            { 468157792363L, 4295102464L },
            { 468157792377L, 327680L },
            { 468158054497L, 131072L },
            { 468158054509L, 66048L },
            { 468158054514L, 2147483648L },
            { 468158316647L, 65536L },
            { 468158709874L, 20480L },
            { 472448499833L, 72L },
            { 472452759656L, 16L },
            { 472452956271L, 16L },
            { 472453021793L, 3298541174784L },
            { 472453021797L, 4096L },
            { 472453021814L, 69256642576L },
            { 472453152876L, 524288L },
            { 472453414944L, 65536L },
            { 472453677168L, 16L },
            { 472453677172L, 69256642576L },
            { 472453677175L, 8L },
            { 472453939316L, 135168L },
            { 472454004841L, 68719806464L },
            { 472454004850L, 524288L },
            { 476743467110L, 1073741824L },
            { 476743467116L, 2147483648L },
            { 476743467118L, 69726371856L },
            { 476743467127L, 131072L },
            { 476747858021L, 1073741824L },
            { 476748382305L, 4096L },
            { 476748382323L, 2L },
            { 476748447844L, 262160L },
            { 476748578855L, 69189533712L },
            { 476748578915L, 65538L },
            { 476748578917L, 4096L },
            { 476748578924L, 68719478784L },
            { 476748710004L, 2147483648L },
            { 476748972136L, 33554432L },
            { 476749037684L, 2147483648L },
            { 476749168750L, 66048L },
            { 481042694259L, 536870928L },
            { 481043218531L, 4096L },
            { 481043677281L, 2L },
            { 489632890992L, 2L },
            { 489632890994L, 3298534883328L },
            { 489632890998L, 2L },
            { 489633022053L, 537133328L },
            { 489633153127L, 4096L },
            { 489633546347L, 2147483648L },
            { 493923336292L, 5368713216L },
            { 493923336303L, 1024L },
            { 493927596130L, 2147483648L },
            { 493927596137L, 65536L },
            { 493927596151L, 66048L },
            { 493927858208L, 12L },
            { 493927858276L, 66050L },
            { 493927858290L, 3298541174784L },
            { 493927858291L, 3298541174784L },
            { 493928513568L, 8L },
            { 493928513650L, 131072L },
            { 493928513653L, 1073745920L },
            { 493928775784L, 524288L },
            { 493928775785L, 2147483648L },
            { 493928841321L, 2147483648L },
            { 493928906866L, 1073745920L },
            { 493929169005L, 2147483648L },
            { 498218303591L, 536870912L },
            { 498218303599L, 1073746944L },
            { 498222563435L, 4294971392L },
            { 498223480943L, 2147483648L },
            { 498223480944L, 69256609808L },
            { 498223677561L, 4096L },
            { 498223808623L, 2147483648L },
            { 498223874145L, 131072L },
            { 498223874163L, 2147483648L },
            { 502513270893L, 64L },
            { 502513270900L, 4L },
            { 502513729650L, 1048576L },
            { 502518382700L, 68719806464L },
            { 502518644846L, 2148007936L },
            { 502518710373L, 4096L },
            { 511107465321L, 393232L },
            { 511107465326L, 135168L },
            { 511107465331L, 66048L },
            { 511107727474L, 66048L },
            { 511107924065L, 1L },
            { 511107924069L, 1L },
            { 511107924089L, 1L },
            { 511107989612L, 4L },
            { 511108382830L, 77309476864L },
            { 511108382837L, 76L },
            { 511108579439L, 131072L },
            { 515403677728L, 33554432L },
            { 519693140067L, 8589934660L },
            { 519693140080L, 4096L },
            { 519697662064L, 4096L },
            { 519697662067L, 1073745920L },
            { 85819104791480L, 2147483648L },
            { 85819243254088L, 65536L },
            { 85819368114561L, 469762048L },
            { 85819439145729L, 2147483648L },
            { 85819707117190L, 536870912L },
            { 85820048504104L, 32768L },
            { 85820048510985L, 32768L },
            { 85820274936193L, 469762048L },
            { 86012336295496L, 1L },
            { 86587854053647L, 1L },
            { 86974397239066L, 1L },
            { 87275899538957L, 4L },
            { 87275899543086L, 4L },
            { 88219937755196L, 1L },
            { 89371273616259L, 4096L },
            { 90346250139456L, 536870912L },
            { 90367913643578L, 536870912L },
            { 92287285939725L, 8589934592L },
            { 92287285941271L, 8589934592L },
            { 92550328706917L, 65536L },
            { 98103660275456L, 524288L },
            { 98394715281789L, 8589934592L },
            { 101367237532547L, 32L },
            { 101367949774378L, 1073741824L },
            { 103845040508488L, 1L },
            { 103992095237679L, 131072L },
            { 104811732233377L, 536870912L },
            { 105614559170182L, 1L },
            { 105614559172318L, 1L },
            { 106718469257024L, 1L },
            { 107826468841225L, 512L },
            { 107826477616698L, 65536L },
            { 107826780524941L, 4L },
            { 107826780539265L, 4L },
            { 107826868358132L, 131072L },
            { 107826881920719L, 2L },
            { 107827497557911L, 2L },
            { 107827502020228L, 34359738368L },
            { 107827502028057L, 34359738368L },
            { 108698682281824L, 4L },
            { 111296800055567L, 16L },
            { 111882014396579L, 33554432L },
            { 112354462879274L, 32L },
            { 113289673592392L, 1L },
            { 113290243559631L, 65536L },
            { 119440131648725L, 2147483648L },
            { 119441260976280L, 1073745920L },
            { 124134724886489L, 4L },
            { 130891501758309L, 512L },
            { 135430217427745L, 2L },
            { 139472118305831L, 4096L },
            { 149861308401740L, 8589934592L },
            { 151188453284913L, 4096L },
            { 151188453296513L, 65536L },
            { 151485623004003L, 1048576L },
            { 153882589744774L, 34359738368L },
            { 158159590095767L, 262144L },
            { 159031081193791L, 2L },
            { 159031174975212L, 4096L },
            { 174527890214752L, 4L },
            { 246296708702209L, 2147483648L },
        };

        // A mask only skips impossible searches. Search the original expression on a hit.
        static long ScopeCandidates(string line)
        {
            long window = 0, bits = 137438953472L;
            foreach (char unit in line)
            {
                if (Char.IsSurrogate(unit)) return -1;
                window = ((window & 0xffffffffL) << 16) | (long)(uint)unit;
                if (ScopeAnchors.TryGetValue(unit, out long a)) bits |= a;
                if (ScopeAnchors.TryGetValue(window & 0xffffffffL, out long b)) bits |= b;
                if (ScopeAnchors.TryGetValue(window, out long c)) bits |= c;
            }
            return bits;
        }

        Result Viewpoint(long scope, Utterance u, TurnContext frame, long tick, string action)
        {
            string line = u.Line;
            bool opposite = ((scope & 524288L) != 0 && S.RoleOffCentre.IsMatch(line)), straight = ((scope & 1048576L) != 0 && S.RoleStraight.IsMatch(line));
            bool me = ((scope & 2097152L) != 0 && S.RoleAtMe.IsMatch(line)) || ((scope & 2199023255552L) != 0 && S.ProofNearestMe.IsMatch(line));
            bool you = ((scope & 4194304L) != 0 && S.RoleAtYou.IsMatch(line)) || ((scope & 1099511627776L) != 0 && S.ProofNearestYou.IsMatch(line));
            bool meFar = ((scope & 549755813888L) != 0 && S.ProofAtMeFar.IsMatch(line)), youFar = ((scope & 274877906944L) != 0 && S.ProofAtYouFar.IsMatch(line));
            bool east = ((scope & 8388608L) != 0 && S.RoleEast.IsMatch(line)), west = ((scope & 16777216L) != 0 && S.RoleWest.IsMatch(line));
            if (S.ClauseSpatial.IsMatch(line))
            {
                bool centre = S.ClauseCentre.IsMatch(line);
                straight |= centre;
                east |= S.ClauseEast.IsMatch(line);
                west |= S.ClauseWest.IsMatch(line);
                meFar |= S.ClauseFarMe.IsMatch(line);
                youFar |= S.ClauseFarYou.IsMatch(line);
            }
            int count = (opposite?1:0)+(straight?1:0)+(me?1:0)+(you?1:0)+(east?1:0)+(west?1:0)+(meFar?1:0)+(youFar?1:0);
            if (count == 0) return null;
            if (count != 1 || ((scope & 33554432L) != 0 && S.RoleBlockedAxis.IsMatch(line)) || S.PhraseOpposed.IsMatch(line))
                return Hold("axes");
            Span category = u.Names.Count == 0 ? null : u.Names[0];
            if (opposite) return OffCentre(category,frame,tick,action);
            int axis = meFar ? 5 : youFar ? 3 : me ? 4 : you ? 2 : east ? 1 : west ? 0 : 6;
            var fresh = live.Ask(Queries[axis],frame,tick,action);
            if (fresh.Route != "preview" || fresh.Verb != action || fresh.Reason != Reasons[axis] ||
                category != null && !category.Ids.Contains(fresh.TargetId)) return Hold("unconfirmed");
            return new Result(fresh,"viewpoint");
        }

        // Return null to delegate to the original reader. A verified, narrow
        // new clause can follow an idiom that looked like a cancellation.
        Result Adjudicate(ScopedTurn first, Utterance u, TurnContext frame, long tick,
            string prior, double[] x, bool canceled)
        {
            string line = u.Line;
            int n = u.Names.Count, a = u.Actions.Count;
            long scope = ScopeCandidates(line);
            bool answer = prior != "";
            if (canceled && ((scope & 128L) != 0 && S.RoleUnresolved.IsMatch(line))) return Hold("which_object");
            bool aside = n == 1 && a == 1 && !u.Collision && ((scope & 256L) != 0 && S.RoleAside.IsMatch(line));
            bool next = aside || canceled && n == 1 && !u.Collision && ((scope & 32L) != 0 && S.RoleNext.IsMatch(line));
            if (canceled && !next) return null;
            bool request = ((scope & 4L) != 0 && S.RoleRequest.IsMatch(line));
            bool fresh = ((scope & 8L) != 0 && S.RoleFresh.IsMatch(line));
            if (!next && !fresh && (((scope & 1L) != 0 && S.RoleFact.IsMatch(line)) || ((scope & 2L) != 0 && S.RolePast.IsMatch(line))) &&
                !S.PhrasePauseNow.IsMatch(line)) return Hold("factual","none");
            if (S.PhraseQuoted.IsMatch(line) || S.PhraseAttribution.IsMatch(line)) return null;
            if (!next)
            {
                var evidence = Evidence(scope,first,u,frame,tick,prior,x,request,fresh);
                if (evidence != null) return evidence;
            }
            // A fully stated imperative supplies its own verb. A redundant
            // offered verb is not evidence that the player is only answering.
            if ((!next && request || aside) && n == 1 && a == 1 && answer && u.Verbs.Contains(prior))
                x = head.Scores(line,false,true);
            if (!next && !S.PhrasePauseNow.IsMatch(line) &&
                (((scope & 2048L) != 0 && S.RoleDeferred.IsMatch(line)) || (n == 1 && a == 0 && !u.Collision && ((scope & 512L) != 0 && S.RoleAssertion.IsMatch(line))
                && !((scope & 1024L) != 0 && S.RoleSelectAgain.IsMatch(line))))) return Hold("statement","none");
            bool yes = Top(x,10,0), pair = Top(x,0,0) && Top(x,5,0);
            if (!next && !request && !fresh && n <= 1 && Top(x,10,2) && Top(x,0,2) && Top(x,5,2)
                && ((scope & 16L) != 0 && S.RoleStopHint.IsMatch(line))) return Hold("withdrawn","cancel");
            if (!next && !request && !fresh && n <= 1 && Top(x,10,3,1) &&
                (Top(x,0,3) || Top(x,5,3)) && first.Route != "preview" && !((scope & 16L) != 0 && S.RoleStopHint.IsMatch(line)))
                return Hold("conversation","none");
            if (glossary == null || u.Verbs.Count > 1 || a > 0 && u.Verbs.Count != 1 ||
                first.Reason == "verb_collision" || first.Reason == "missing_axis") return null;
            string action = a == 0 ? prior : u.Verbs.First();
            if (action == "" || answer && action != prior) return null;
            if (next && yes && pair) return NamedChoice(u.Names[0],"fresh_directive",frame,tick,action);
            if (next || S.EdgeRelation.IsMatch(line) || S.EdgeExternal.IsMatch(line)) return null;
            if (n <= 1 && u.Targets.Count == 0 && (yes || pair) && !S.PhraseNegated.IsMatch(line) &&
                !S.Tripwire.IsMatch(line) && (!line.Contains("?") || request))
                return Viewpoint(scope,u,frame,tick,action);
            if (n == 0 || n > 3 || u.Targets.Count == 0) return null;
            var last = u.Names[n-1];
            if (last.Ids.Count != 1 || Fragment(last,line,frame) && !S.RolePredicate.IsMatch(line.Substring(last.Position)) ||
                S.MissingTail.IsMatch(line.Substring(last.Position+1))) return null;
            string id = last.Ids.First();
            if (n >= 2 && u.Targets.Count == 2 && u.Names[0].Ids.Count == 1 && !u.Names[0].Ids.Contains(id)
                && (n == 2 || u.Names[1].Ids.Contains(id)) && Top(x,10,1,1.25) &&
                ((scope & 131072L) != 0 && S.RoleRecant.IsMatch(line)) && !S.RoleNegativeTarget.IsMatch(line.Substring(u.Names[0].Position+1)) && !S.RoleEndVeto.IsMatch(line.Substring(last.Position+1)) &&
                !line.Contains("?") && !S.PhrasePauseNow.IsMatch(line) && !S.EdgeBoth.IsMatch(line))
            {
                if (first.Route == "preview" && first.TargetId != id) return Hold("check_repair");
                return NamedChoice(last,"corrected_choice",frame,tick,action);
            }
            if (n != 1 || a > 1 || u.Collision || first.Route == "preview" && !((scope & 16384L) != 0 && S.RoleExtra.IsMatch(line)) && !((scope & 64L) != 0 && S.RoleCourteous.IsMatch(line)) || !(yes || a == 0 && ((scope & 1024L) != 0 && S.RoleSelectAgain.IsMatch(line))) || !pair ||
                S.Tripwire.IsMatch(line) || S.PhraseNegated.IsMatch(line) ||
                ((scope & 2L) != 0 && S.RolePast.IsMatch(line)) || ((scope & 1L) != 0 && S.RoleFact.IsMatch(line))) return null;
            if (a == 0 && answer && ((scope & 4096L) != 0 && S.RoleAnswer.IsMatch(line)) && !((scope & 65536L) != 0 && S.RoleNoChoice.IsMatch(line)))
                return NamedChoice(last,"offer_reply",frame,tick,action);
            if (a == 1 && (request || fresh) && Top(x,10,0,0.5) && !S.NonDirective.IsMatch(line))
                return NamedChoice(last,"direct_request",frame,tick,action);
            return null;
        }
    }
}
