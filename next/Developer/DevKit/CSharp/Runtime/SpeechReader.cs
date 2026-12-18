using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    /// <summary>One local command stream per actor. Feed only currently permitted candidates.</summary>
    public sealed partial class SpeechReader
    {
        public sealed class Result
        {
            internal readonly ScopedTurn Receipt;
            readonly string reason, route;
            internal Result(ScopedTurn shown, string detail = null)
            {
                Receipt = shown;
                reason = detail ?? shown.Reason;
                route = shown.Route;
                Token = shown.Token;
                Verb = shown.Verb;
                TargetId = shown.TargetId;
            }
            internal Result(string route, string reason)
            {
                this.route = route;
                this.reason = reason;
                Token = Verb = TargetId = "";
            }
            public string Route => Receipt?.Route ?? route;
            public string Reason => Receipt != null && Receipt.Route != route ? Receipt.Reason : reason;
            public string Token { get; }
            public string Verb { get; }
            public string TargetId { get; }
            public bool CanConfirm => Receipt?.CanConfirm == true;
        }

        static readonly Dictionary<long,long> Anchors = AnchorTable(new long[]
        {
            33L, 6291456L,
            44L, 6291456L,
            46L, 6291456L,
            58L, 6291456L,
            59L, 6291456L,
            63L, 8796099313664L,
            8212L, 6291456L,
            8230L, 6291456L,
            19981L, 17635202826240L,
            19982L, 256L,
            20004L, 17179869184L,
            20010L, 128L,
            20013L, 1073741824L,
            20040L, 34359738368L,
            20182L, 2L,
            20250L, 16777216L,
            20320L, 2199025352836L,
            20457L, 17179869440L,
            20551L, 35184373137408L,
            20808L, 4L,
            20854L, 1073741824L,
            20934L, 17179869184L,
            20986L, 17179869184L,
            20998L, 17179869184L,
            21035L, 8796160131072L,
            21069L, 34359738368L,
            21450L, 256L,
            21478L, 1073741824L,
            21491L, 32769L,
            21495L, 1073741824L,
            21518L, 34359738368L,
            21527L, 34359738368L,
            21542L, 34359738368L,
            21543L, 4L,
            21548L, 1048576L,
            21591L, 70368744177668L,
            21608L, 2L,
            21644L, 8796093022464L,
            21738L, 128L,
            22043L, 4L,
            22238L, 2L,
            22823L, 1073741824L,
            22905L, 2L,
            23427L, 128L,
            23567L, 1073741824L,
            23601L, 137439477888L,
            24038L, 16385L,
            24110L, 70368744177796L,
            24425L, 1073741824L,
            24471L, 34359738368L,
            24555L, 4L,
            25026L, 17179869184L,
            25104L, 549755813888L,
            25110L, 290271069733120L,
            25163L, 12289L,
            25226L, 4L,
            25442L, 8796093022208L,
            25913L, 65552L,
            26041L, 268435456L,
            26089L, 1048576L,
            26152L, 1048576L,
            26368L, 1L,
            26377L, 524288L,
            26469L, 132L,
            27225L, 1073741824L,
            27425L, 2L,
            27599L, 35218731827200L,
            27809L, 17246978048L,
            27973L, 1073741824L,
            28145L, 1073741824L,
            28165L, 17179869184L,
            28784L, 1073741824L,
            28857L, 4L,
            30333L, 1073741824L,
            30340L, 524288L,
            30596L, 1099511627777L,
            31163L, 1L,
            31639L, 8589934592L,
            31881L, 1073741824L,
            32043L, 1073741824L,
            32418L, 1073741824L,
            32511L, 1073741824L,
            33021L, 274877906944L,
            34013L, 1073741824L,
            35201L, 171798691968L,
            35762L, 1048576L,
            35828L, 1048576L,
            35831L, 4L,
            36148L, 1L,
            36319L, 256L,
            36807L, 16777216L,
            36825L, 128L,
            36873L, 137438953472L,
            37027L, 128L,
            37117L, 256L,
            38169L, 549755813888L,
            38738L, 1073741824L,
            38752L, 1L,
            38754L, 268435456L,
            40644L, 1073741824L,
            40657L, 1073741824L,
            57344L, 262148L,
            57345L, 68719477248L,
            6422649L, 12289L,
            6553711L, 2233382993920L,
            6815845L, 1048576L,
            6881382L, 38654705664L,
            6881395L, 34359738368L,
            6881396L, 128L,
            7143525L, 128L,
            7209071L, 8798240571408L,
            7274610L, 290271069733120L,
            1308642827L, 70368744177668L,
            1308645086L, 16777216L,
            1308646298L, 34359738368L,
            1308647307L, 34359738368L,
            1308648820L, 2L,
            1308648934L, 34359738368L,
            1308659063L, 256L,
            1308659789L, 16777216L,
            1308661301L, 16777216L,
            1309240097L, 16777216L,
            1309304249L, 268435456L,
            1309364543L, 4L,
            1309380537L, 562949953421312L,
            1309382498L, 536870912L,
            1309495750L, 67108864L,
            1309496303L, 67108864L,
            1309498361L, 8796093087760L,
            1309499333L, 67108864L,
            1309499635L, 140737488355328L,
            1309500975L, 140737555529744L,
            1309501182L, 67108864L,
            1309504808L, 4398113619968L,
            1309505509L, 17179869184L,
            1309509708L, 4398046511104L,
            1309510017L, 13194206642176L,
            1309510584L, 67108864L,
            1309511689L, 13194139533312L,
            1311002154L, 256L,
            1311009569L, 16777216L,
            1311401736L, 2L,
            1312056822L, 1073741824L,
            1312445797L, 34359738368L,
            1313559117L, 17825792L,
            1313559566L, 34359738368L,
            1314876577L, 67108864L,
            1314883969L, 8796093022208L,
            1317424922L, 34359738368L,
            1317426199L, 34359738368L,
            1317432481L, 34359738368L,
            1320836022L, 2L,
            1321883945L, 16777216L,
            1322144333L, 1048576L,
            1322667756L, 1048576L,
            1323534440L, 1048576L,
            1323651661L, 17825794L,
            1323652110L, 34359738368L,
            1331453599L, 8589934592L,
            1331723993L, 2097152L,
            1331727348L, 8796093022208L,
            1346853250L, 34359738368L,
            1348226895L, 134217728L,
            1348231755L, 134217728L,
            1348234082L, 134217728L,
            1363693069L, 67108864L,
            1366707926L, 8796093022208L,
            1369012032L, 1048576L,
            1371953415L, 16777216L,
            1371956767L, 1099511627777L,
            1373661985L, 34359738368L,
            1377456666L, 16777216L,
            1377460467L, 16777216L,
            1377460813L, 17825794L,
            1378569914L, 2L,
            1378570637L, 67108864L,
            1378570920L, 134217728L,
            1378586633L, 16L,
            1380816738L, 805306368L,
            1386240295L, 1073741824L,
            1387502206L, 4L,
            1396331051L, 34359738368L,
            1397381417L, 2L,
            1402951392L, 34360786944L,
            1402955621L, 1048578L,
            1402958408L, 1073741824L,
            1404788340L, 2L,
            1405636109L, 140737488355328L,
            1406561672L, 67108864L,
            1407421423L, 17592186109968L,
            1407605014L, 8796093022208L,
            1408192229L, 274877906944L,
            1408205053L, 16777216L,
            1408454567L, 562950221856768L,
            1410099255L, 128L,
            1410230172L, 34359738368L,
            1410242402L, 562950758727680L,
            1412204993L, 2L,
            1412205556L, 16777218L,
            1416124148L, 562950221856768L,
            1457414086L, 1048576L,
            1493660968L, 1073741824L,
            1494896197L, 34359738368L,
            1494899729L, 34359738368L,
            1495751606L, 2L,
            1501384205L, 70368744177664L,
            1501384261L, 16777218L,
            1501384911L, 1048576L,
            1501385751L, 70368744177668L,
            1501387012L, 34359738368L,
            1501718428L, 35218732875776L,
            1546741295L, 137438953472L,
            1546750028L, 70368744177668L,
            1575374759L, 562950221856768L,
            1580097497L, 2097156L,
            1580098065L, 2097156L,
            1580752440L, 17825792L,
            1584619064L, 1048576L,
            1584621046L, 17825792L,
            1586793445L, 34359738368L,
            1586843147L, 562950221856768L,
            1594135833L, 65552L,
            1601262797L, 34359738368L,
            1606785147L, 35218731827200L,
            1626559419L, 16777216L,
            1626568324L, 2L,
            1626573185L, 137438953472L,
            1626573812L, 17592186044432L,
            1645235846L, 549755813888L,
            1649119161L, 1L,
            1649236985L, 65552L,
            1649626959L, 8724152320L,
            1649638295L, 16777216L,
            1649644825L, 8796093022208L,
            1655794505L, 17592186044416L,
            1658610264L, 70368746274820L,
            1663596352L, 12289L,
            1667386922L, 65552L,
            1667392016L, 65552L,
            1668189172L, 2L,
            1674596912L, 1048576L,
            1698059998L, 8589934592L,
            1698259472L, 8796093022208L,
            1699040907L, 1048576L,
            1700361860L, 1048576L,
            1702126964L, 16777218L,
            1706062408L, 1073741824L,
            1706643391L, 274877906944L,
            1707184057L, 562950221869059L,
            1709329933L, 140737488355328L,
            1709666888L, 1073741824L,
            1710641177L, 35218731827200L,
            1712223869L, 17179869184L,
            1713920297L, 16777218L,
            1713923674L, 16777218L,
            1714392052L, 17592186044416L,
            1719816284L, 134217728L,
            1727294307L, 65552L,
            1727954639L, 16777218L,
            1728012817L, 70368746274820L,
            1728663226L, 1048578L,
            1728665882L, 2L,
            1730963301L, 16L,
            1801672488L, 16777216L,
            1808755489L, 16777216L,
            1822517001L, 67108864L,
            1822526377L, 67108864L,
            1891202692L, 2L,
            1894157303L, 4L,
            1940936488L, 4L,
            1997240075L, 70368744177664L,
            1997247769L, 65552L,
            2011533395L, 34359738368L,
            2073513606L, 4398046576656L,
            2099746656L, 12289L,
            2127519288L, 16777216L,
            2128175633L, 70368746274820L,
            2147575343L, 17825792L,
            2147575679L, 2L,
            2160874510L, 562949953421312L,
            2165984779L, 12289L,
            2286703639L, 70368744177668L,
            2306952717L, 4L,
            2306952776L, 281474976710912L,
            2306958895L, 35218731827200L,
            2306963076L, 2L,
            2306966193L, 34359738368L,
            2311487167L, 1099511627777L,
            2342819097L, 65552L,
            2343133713L, 70368744177664L,
            2343591831L, 34360786944L,
            2343591878L, 1048576L,
            2343728772L, 2L,
            2346027989L, 70368744177664L,
            2348060615L, 16777216L,
            2348061977L, 8796093087760L,
            2348240736L, 70368746274820L,
            2348258798L, 34359738368L,
            2348503600L, 1048576L,
            2369025856L, 12289L,
            2373352743L, 4L,
            2380222304L, 4096L,
            2380223053L, 12289L,
            2380227089L, 8192L,
            2393597377L, 12289L,
            2393608121L, 562949953433601L,
            2411286026L, 562950758739969L,
            2412203654L, 34359738370L,
            2412204987L, 16777216L,
            2412205079L, 34359738368L,
            2412211361L, 34359738368L,
            2413323823L, 290271069798672L,
            2413324041L, 8796093022208L,
            2415349600L, 1073741824L,
            2416547097L, 8796093022208L,
            2426625073L, 137438953472L,
            2432524183L, 34359738368L,
            2432534604L, 17179869184L,
            2432534913L, 8796093022208L,
            2446088500L, 268435456L,
            2501463686L, 8796093087760L,
            2501468688L, 549755813888L,
            2521075665L, 562950758727680L,
            2525974463L, 128L,
            2526304449L, 562950758727682L,
            2533394817L, 34359738368L,
            2539687889L, 12289L,
            2539812484L, 1073741824L,
            2558157387L, 4L,
            2663084262L, 70643624181892L,
            137445834852L, 17179869184L,
            137446228070L, 268959744L,
            416613924978L, 8589934592L,
            416618250351L, 1048576L,
            416618315881L, 1099511627777L,
            416618315890L, 562950490292224L,
            416618512500L, 34359738368L,
            416618578017L, 536870912L,
            416618578031L, 2L,
            416618643557L, 2097152L,
            416618709095L, 1099511627777L,
            416618709101L, 2L,
            416618905707L, 38672531458L,
            416618905711L, 8589934592L,
            416618905716L, 134217728L,
            416618905719L, 34377564160L,
            416619036711L, 67108864L,
            416619036772L, 8796093022464L,
            416619036783L, 8796093022208L,
            416619167841L, 17179869184L,
            416619298916L, 1048576L,
            416619298917L, 34359738368L,
            416619364462L, 140737488355328L,
            416619429920L, 524288L,
            416619429992L, 571746583379984L,
            416619757673L, 1048576L,
            416619757683L, 4294967296L,
            420913152100L, 65552L,
            420913414246L, 34359738496L,
            420913414248L, 562950758727680L,
            420914069618L, 2281701376L,
            420914069620L, 8796093022464L,
            420914069622L, 562950490292224L,
            420914069625L, 1048576L,
            420914462836L, 8796093022208L,
            420914724896L, 562949953421312L,
            425208119404L, 8589934592L,
            425208119406L, 4L,
            425208119413L, 34359738368L,
            425208381548L, 10938744832L,
            425208381550L, 1099511627777L,
            425208578159L, 154618822656L,
            425208643686L, 17179869184L,
            425208643700L, 4294967296L,
            425208774767L, 2L,
            425208840303L, 12289L,
            425209036917L, 18874372L,
            425209233505L, 8804750065680L,
            429498826852L, 2147483648L,
            429498826856L, 1048576L,
            429498826862L, 67108864L,
            429498826863L, 2214592512L,
            429498826869L, 4L,
            429498826871L, 2097152L,
            429503348833L, 1099511627777L,
            429503348835L, 17179869184L,
            429503348838L, 16L,
            429503610980L, 34376515584L,
            429503807609L, 274877906944L,
            429504004197L, 34359738370L,
            429504200815L, 4398046511104L,
            433798053992L, 137438953472L,
            433798054003L, 274880004228L,
            433798250606L, 67108864L,
            433798578292L, 290288250126592L,
            433798774895L, 536870912L,
            433798774896L, 128L,
            433798840425L, 2L,
            433798905957L, 34359738368L,
            433799037029L, 4294967296L,
            433799037039L, 4294967296L,
            433799168100L, 1048578L,
            433799168101L, 128L,
            433799168109L, 2281701376L,
            433799168121L, 35184372088832L,
            433799233637L, 128L,
            433799233641L, 562950758739969L,
            433799299111L, 2097152L,
            433799299173L, 1048576L,
            433799299177L, 1099511627777L,
            433799299191L, 281492156580096L,
            433799561315L, 8796093022208L,
            433799561328L, 4294967296L,
            433799692389L, 134217728L,
            438088761465L, 35184372088832L,
            438093938805L, 1048576L,
            438094266477L, 16385L,
            438094332018L, 3073L,
            442383728750L, 8796093022208L,
            442383728751L, 65552L,
            442388250656L, 65552L,
            442388250724L, 8589934592L,
            442388250740L, 274877906944L,
            442388512882L, 1048576L,
            442388512886L, 4L,
            442388840559L, 8589934592L,
            442388906016L, 4L,
            446678696047L, 281474976710912L,
            446682955876L, 34377564160L,
            446682955888L, 34359738368L,
            446682955891L, 34376515584L,
            446682955892L, 128L,
            446682955894L, 2508277678080L,
            446683218029L, 128L,
            446683218030L, 35218731827206L,
            446683218036L, 1048576L,
            446683218038L, 524288L,
            446683218041L, 1048576L,
            446683480172L, 34359738368L,
            446683480174L, 524416L,
            446683480179L, 524416L,
            446683873385L, 137438953472L,
            446683873395L, 34359738496L,
            446683873397L, 8804683022352L,
            446683873399L, 35223026794626L,
            446684201069L, 32769L,
            446684266610L, 4L,
            450973663344L, 16L,
            450973663346L, 2L,
            450978054248L, 128L,
            450978119790L, 68157440L,
            450978775140L, 274877906948L,
            450978775141L, 128L,
            450979168355L, 8796093022208L,
            455273807979L, 1048576L,
            455274201203L, 274877906944L,
            459563597926L, 274877906944L,
            459563597945L, 274877906944L,
            459568119920L, 1048576L,
            459568382064L, 4398046511104L,
            459568709743L, 17179869184L,
            463858565233L, 4L,
            463858565241L, 2097152L,
            463862825075L, 1572866L,
            463863021678L, 68157440L,
            463863087206L, 1L,
            463863087220L, 137438953476L,
            463863349355L, 137438953476L,
            463863545967L, 34359738368L,
            463863742582L, 4L,
            463863808032L, 4L,
            468157792359L, 4294967296L,
            468157792363L, 17643725717520L,
            468157792377L, 274877906944L,
            468158054497L, 17763984801808L,
            468158054498L, 1048578L,
            468158054509L, 21492662272L,
            468158054511L, 2L,
            468158709878L, 134217728L,
            468159103091L, 34359738368L,
            472448499831L, 1048576L,
            472448499833L, 2097152L,
            472452890732L, 17179869184L,
            472452956257L, 34359738368L,
            472452956261L, 562950758727680L,
            472452956268L, 2199023255552L,
            472452956271L, 2147483648L,
            472453021793L, 562950758739969L,
            472453021795L, 34359738368L,
            472453021797L, 16777220L,
            472453021801L, 149533581377536L,
            472453021814L, 8807049592832L,
            472453021816L, 524288L,
            472453152869L, 8796093022208L,
            472453415017L, 34359738368L,
            472453611631L, 67108864L,
            472453677168L, 8798240505856L,
            472453677170L, 34359738368L,
            472453677172L, 154481384751104L,
            472453939316L, 8796093087760L,
            472454004837L, 17825792L,
            472454004841L, 17180917760L,
            472454135917L, 2147483648L,
            476743467110L, 2199023255552L,
            476743467118L, 2214592512L,
            476743467119L, 4L,
            476743467123L, 549755813888L,
            476743467124L, 536870912L,
            476743467127L, 137438953472L,
            476748054644L, 17825792L,
            476748382313L, 1099511627777L,
            476748447844L, 134217728L,
            476748578855L, 2214592512L,
            476748578915L, 35218731827200L,
            476748578917L, 524416L,
            476748578932L, 562950758727680L,
            476748841067L, 34359738368L,
            476748841081L, 1048576L,
            476748972136L, 8796093546624L,
            476749037600L, 34359738368L,
            481038434415L, 562950758727680L,
            481042694261L, 2281701376L,
            481043218531L, 137438953472L,
            481043611753L, 128L,
            485338972271L, 4294967296L,
            489628369004L, 16384L,
            489628369006L, 8589934592L,
            489628369010L, 32768L,
            489632628850L, 16777216L,
            489632890977L, 4294967296L,
            489632890982L, 137438953472L,
            489632890993L, 274877906944L,
            489633022053L, 8657043456L,
            489633153127L, 34359738369L,
            489633153135L, 34359738368L,
            489633349737L, 128L,
            489633480809L, 1048576L,
            489633742949L, 65552L,
            489633808485L, 8589934592L,
            489633808495L, 1099511627777L,
            489633873952L, 4L,
            489633874024L, 3073L,
            489633939557L, 34359738368L,
            493923336297L, 35184372088832L,
            493923336302L, 8589934592L,
            493923336308L, 35184372088832L,
            493927596134L, 34359738368L,
            493927596137L, 554068606992L,
            493927596141L, 524288L,
            493927596151L, 16777218L,
            493927596153L, 4294967296L,
            493927858276L, 17825794L,
            493927858277L, 17179869184L,
            493927858291L, 12289L,
            493928054885L, 1048576L,
            493928054895L, 34359738368L,
            493928120418L, 309237645312L,
            493928251493L, 4312793090L,
            493928251507L, 4294967296L,
            493928513645L, 128L,
            493928513650L, 26388279132176L,
            493928775784L, 1099511627777L,
            493928841321L, 34359738368L,
            493928841326L, 67108864L,
            493928906861L, 1048576L,
            493928906864L, 4294967296L,
            493928906866L, 154618822656L,
            498218303598L, 2147483776L,
            498222563435L, 2379411881984L,
            498222563445L, 1048576L,
            498222825580L, 17180917760L,
            498222825592L, 1048576L,
            498223022181L, 128L,
            498223480940L, 17825794L,
            498223480944L, 36708548608L,
            498223874145L, 26388279132176L,
            502513270888L, 35184372088832L,
            502513270891L, 34359738368L,
            502513270893L, 4L,
            502513270894L, 35184372088832L,
            502513270900L, 2097152L,
            502517596268L, 274877906944L,
            502517923943L, 16777216L,
            502518055026L, 34359738368L,
            502518055028L, 2214592512L,
            502518382700L, 8796093022208L,
            502518644851L, 128L,
            502518710389L, 16777216L,
            511103205495L, 17179869184L,
            511107465321L, 2147483664L,
            511107465326L, 137438953476L,
            511107465331L, 34360262656L,
            511107465332L, 16777218L,
            511107727468L, 256L,
            511107727474L, 34359738368L,
            511107924065L, 35223027843074L,
            511107924069L, 38655754240L,
            511107924079L, 38654705664L,
            511107924089L, 38655754242L,
            511107989612L, 34359738372L,
            511108382830L, 34427895814L,
            511108382837L, 34378612740L,
            511108579439L, 8796093087760L,
            515403677728L, 562950758739969L,
            519693140087L, 17179869184L,
            519697662064L, 137438953472L,
            519697662067L, 137438953472L,
            519698317429L, 128L,
            85763216333648L, 70368744177664L,
            85819149733605L, 67108864L,
            85819328334821L, 67108864L,
            85819707117965L, 67108864L,
            85819762039706L, 17179869184L,
            85819815716399L, 281474976710656L,
            85819905627210L, 34359738368L,
            86012336295496L, 34359738370L,
            86974397239066L, 34360786944L,
            86974493979935L, 35184372088832L,
            87275463544785L, 4096L,
            87275463544796L, 1024L,
            88357376583525L, 134217728L,
            89371058066088L, 134217728L,
            89371378077184L, 8589934592L,
            89371811479315L, 8589934592L,
            90024311874125L, 35184372088832L,
            90187032784389L, 256L,
            90273000100003L, 524288L,
            90273271877795L, 524288L,
            90346328248156L, 134217728L,
            90346766171885L, 8589934592L,
            90367698757167L, 35184372088832L,
            90367913643578L, 8589934592L,
            92159078272967L, 2L,
            92180425761997L, 134217728L,
            92287285941271L, 4L,
            97970712176118L, 34359738368L,
            97970712180356L, 34359738368L,
            98394715281789L, 4L,
            101126376945284L, 1099511627777L,
            101367237544321L, 137438953472L,
            103243832315428L, 1073741824L,
            103992095237679L, 65552L,
            104811732233377L, 8589934592L,
            105614559172318L, 34359738368L,
            107826815399556L, 524288L,
            107826882056145L, 8192L,
            107826882056156L, 2048L,
            107827142353167L, 16L,
            107827502020228L, 65552L,
            108848665678278L, 17179869184L,
            108883704309295L, 137438953472L,
            110082513260166L, 17592186044416L,
            110658037245133L, 134217728L,
            112353358997039L, 34359738368L,
            112353370721864L, 34359738368L,
            118074326738361L, 1099511627777L,
            118074489009984L, 1099511627777L,
            131118750011555L, 1099511627777L,
            131827852600879L, 17179869184L,
            132415378581039L, 137438953472L,
            133845397563124L, 5120L,
            133845711152884L, 10240L,
            141825424589053L, 70368744177668L,
            141825526881838L, 274877906944L,
            141826463321952L, 274877906944L,
            151537254758020L, 1073741824L,
            153537800393210L, 17179869184L,
            153882076669487L, 17729624997888L,
            153882589744774L, 17592186044416L,
            155981659006720L, 5120L,
            155981972596480L, 10240L,
            155990248941312L, 1024L,
            155990562531072L, 2048L,
            158369638601210L, 17179869184L,
            159032165365380L, 1073741824L,
            164374297136640L, 17179869184L,
            165542262428906L, 17179869184L,
        });

        // A mask only skips impossible searches. Search the original expression on a hit.
        static long Candidates(string line)
        {
            long window = 0, bits = 42074216L;
            foreach (char unit in line)
            {
                if (Char.IsSurrogate(unit)) return -1;
                window = ((window & 0xffffffffL) << 16) | (long)(uint)unit;
                if (Anchors.TryGetValue(unit, out long a)) bits |= a;
                if (Anchors.TryGetValue(window & 0xffffffffL, out long b)) bits |= b;
                if (Anchors.TryGetValue(window, out long c)) bits |= c;
            }
            return bits;
        }

        const char Verb = '\ue000', Item = '\ue001', Address = '\ue002';
        readonly LiveCommands live;
        readonly SpeechHead head;
        readonly List<(char role, string alias, string key)> vocabulary =
            new List<(char, string, string)>();

        static Dictionary<long,long> AnchorTable(long[] pairs)
        {
            var map = new Dictionary<long,long>(pairs.Length/2);
            for (int i = 0; i < pairs.Length; i += 2) map.Add(pairs[i], pairs[i+1]);
            return map;
        }

        // Initialize once at asset load, without reading any conversation.
        static class ReaderTables
        {
#if (NET6_0_OR_GREATER || (UNITY_2022_3_OR_NEWER && UNITY_STANDALONE_WIN)) && !ENABLE_IL2CPP && !GAMECUE_DEFER_JIT
            // Enter the worker barrier outside a static constructor. Concurrent
            // readers share one load and no background work outlives it.
            static readonly Lazy<bool> Loaded = new Lazy<bool>(Prepare);

            internal static void EnsureLoaded() { _ = Loaded.Value; }

            static bool Prepare()
            {
                var tables = new[]
                {
                    typeof(SpeechReader), typeof(StanceModel), typeof(EditModel),
                    typeof(RoleModel), typeof(LiteralGuard.LineScan), typeof(CommandLanguage),
                    typeof(SpeechSignals), typeof(LexemeRules), typeof(BearingForms),
                    typeof(Edits), typeof(Statement), typeof(Discourse),
                    typeof(Scope), typeof(Focus), typeof(Binding),
                    typeof(Act), typeof(Request), typeof(SegmentHead),
                    typeof(MentionHead), typeof(ExplanationHead), typeof(SpeechActHead),
                    typeof(CommitmentHead),
                };
#if NET6_0_OR_GREATER
                if (!System.Runtime.CompilerServices.RuntimeFeature.IsDynamicCodeSupported)
                {
                    foreach (var table in tables) Load(table);
                    return true;
                }
#endif
                // Preserve serial loading on smaller hosts and outside 64-bit Windows.
                // GAMECUE_DEFER_JIT also keeps the original serial path at build time.
                int cores = Environment.ProcessorCount;
                var limits = Environment.Is64BitOperatingSystem && cores >= 4 && Environment.OSVersion.Platform == PlatformID.Win32NT
                    ? new System.Threading.Tasks.ParallelOptions
                    {
                        TaskScheduler = System.Threading.Tasks.TaskScheduler.Default,
                        MaxDegreeOfParallelism = Math.Min(4, cores / 2)
                    } : null;
                if (limits == null)
                {
                    foreach (var table in tables) Load(table);
#if !NET6_0_OR_GREATER
                    return true;
#endif
                }
                else
                    System.Threading.Tasks.Parallel.ForEach(tables, limits, Load);

                const System.Reflection.BindingFlags flags =
                    System.Reflection.BindingFlags.DeclaredOnly | System.Reflection.BindingFlags.Public |
                    System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance |
                    System.Reflection.BindingFlags.Static;
                var methods = new List<System.Reflection.MethodInfo>();
                foreach (var type in new[]
                {
                    typeof(SpeechReader), typeof(CommandLanguage), typeof(LiteralGuard),
                    typeof(SpeechHead), typeof(LiveCommands), typeof(SpeechGlossary),
                    typeof(InteractionSession), typeof(ScopedTurns), typeof(LiteralGuard.LineScan),
                    typeof(CommitmentHead), typeof(SegmentHead), typeof(MentionHead),
                    typeof(SpeechActHead),
                })
                    methods.AddRange(type.GetMethods(flags));
                if (limits == null)
                {
                    foreach (var method in methods) PrepareMethod(method);
                }
                else
                    System.Threading.Tasks.Parallel.ForEach(methods, limits, PrepareMethod);
                return true;
            }

            static void Load(Type type) =>
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(type.TypeHandle);

            static void PrepareMethod(System.Reflection.MethodInfo method)
            {
                if (method.ContainsGenericParameters || method.IsAbstract) return;
                try
                {
#if NET6_0_OR_GREATER
                    System.Runtime.CompilerServices.RuntimeHelpers.PrepareMethod(method.MethodHandle);
#else
                    // Windows Unity Mono materializes the method here. Discard
                    // the address immediately without calling or retaining it.
                    _ = method.MethodHandle.GetFunctionPointer();
#endif
                }
                catch (NotSupportedException) { } // Leave that method to the ordinary first call.
            }
#else
            static ReaderTables()
            {
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(SpeechReader).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(StanceModel).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(EditModel).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(RoleModel).TypeHandle);
                LiteralGuard.LineScan.EnsureLoaded();
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(CommandLanguage).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(SpeechSignals).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(LexemeRules).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(BearingForms).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(Edits).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(Statement).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(Discourse).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(Scope).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(Focus).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(Binding).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(Act).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(Request).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(SegmentHead).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(MentionHead).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(ExplanationHead).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(SpeechActHead).TypeHandle);
                System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(CommitmentHead).TypeHandle);
            }

            internal static void EnsureLoaded() { }
#endif
        }

        public SpeechReader(SpeechHead head, InteractionSession ledger, IDictionary<string,string[]> verbs,
            string[] addresses = null, int ttl = 300)
        {
            this.head = head ?? throw new ArgumentNullException(nameof(head));
            live = new LiveCommands(ledger, verbs, addresses, ttl);
            ReaderTables.EnsureLoaded();
            foreach (var pair in verbs)
                foreach (var word in pair.Value) vocabulary.Add((Verb, Normalize(word), pair.Key));
            BuildPhraseIndex();
            foreach (var word in addresses ?? Array.Empty<string>()) vocabulary.Add((Address, Normalize(word), ""));
        }

        public Result Current { get; private set; }

        public void Invalidate() { Current = null; live.Invalidate(); }
        public bool Confirm(Result shown, TurnContext frame, long tick, Func<Interaction,string> guard) =>
            shown != null && shown == Current && shown.CanConfirm && live.Confirm(shown.Receipt,frame,tick,guard) && Current == shown;
        public bool Settle(Result shown, TurnContext frame, long tick, Func<Interaction,string> guard, Func<Interaction,bool> apply) =>
            shown != null && shown == Current && shown.Receipt != null && live.Settle(shown.Receipt,frame,tick,guard,apply) && Current == shown;

        static string Normalize(string s) => CommandLanguage.Normalize(s);

        sealed class Span
        {
            internal int Position;
            internal char Role;
            internal string Alias;
            internal readonly HashSet<string> Ids = new HashSet<string>(StringComparer.Ordinal);
        }

        sealed class Utterance
        {
            internal string Line;
            internal LiteralGuard.LineScan Scan;
            internal readonly List<Span> Names = new List<Span>(), Actions = new List<Span>();
            internal readonly HashSet<string> Targets = new HashSet<string>(StringComparer.Ordinal);
            internal readonly HashSet<string> Verbs = new HashSet<string>(StringComparer.Ordinal);
            internal bool Collision;
        }

        static bool Word(char c) => c >= 'a' && c <= 'z' || c >= '0' && c <= '9' || c == '_';

        // Match whole, literal aliases. A shared form remains a set until the host reader resolves it.
        Utterance Mark(string text, TurnContext context, bool includeMissing = false)
        {
            var hits = new Span[text.Length];
            void Tag(char role, string alias, string key)
            {
                if (alias.Length == 0) return;
                for (int i = 0; (i = text.IndexOf(alias,i,StringComparison.Ordinal)) >= 0; ++i)
                {
                    int end = i+alias.Length;
                    if (i > 0 && Word(text[i-1]) && Word(text[i]) ||
                        end < text.Length && Word(text[end-1]) && Word(text[end])) continue;
                    var hit = hits[i];
                    if (hit == null || hit.Alias.Length < alias.Length)
                        hits[i] = hit = new Span { Role = role, Alias = alias };
                    if (hit.Alias.Length != alias.Length) continue;
                    if (role != hit.Role) hit.Role = '\0';
                    hit.Ids.Add(key);
                }
            }
            ulong pairs = CommandLanguage.InitialPairs(text);
            foreach (var v in vocabulary)
                if (CommandLanguage.CandidatePair(pairs, v.alias)) Tag(v.role, v.alias, v.key);
            foreach (var item in context.Items)
            {
                foreach (string term in item.LiteralNames)
                    if (CommandLanguage.CandidatePair(pairs, term)) Tag(Item, term, item.Id);
            }
            var line = new StringBuilder(text.Length);
            var u = new Utterance();
            for (int p = 0; p < text.Length;)
            {
                Span hit = hits[p];
                if (includeMissing)
                {
                    string term = glossary.Longest(text,p);
                    if (term != null && (hit == null || hit.Alias.Length < term.Length))
                        hit = new Span { Role = Item, Alias = term };
                }
                if (hit == null) { line.Append(text[p++]); continue; }
                hit.Position = line.Length;
                line.Append(hit.Role);
                if (hit.Role == '\0' || hit.Ids.Count != 1) u.Collision = true;
                if (hit.Role == Verb)
                {
                    u.Actions.Add(hit);
                    u.Verbs.UnionWith(hit.Ids);
                }
                if (hit.Role == Item)
                {
                    u.Names.Add(hit);
                    if (hit.Ids.Count == 1) u.Targets.Add(hit.Ids.First());
                }
                p += hit.Alias.Length;
            }
            u.Line = line.ToString();
            if (glossary!=null && u.Actions.Count==0 && u.Names.Count==1 && !u.Collision)
                Pred13Tag(u,text);
            u.Scan = new LiteralGuard.LineScan(u.Line);
            return u;
        }

        SpeechGlossary glossary;
        /// <summary>Changing vocabulary always retires the current receipt. Null disables the extra check.</summary>
        public void SetGlossary(SpeechGlossary book)
        {
            Invalidate();
            glossary = book;
        }

        Result ReadLine(string input, TurnContext context, long tick, string offeredVerb, out Utterance parsed, out string foldedRequest)
        {
            var shown = Inspect(input, context, tick, offeredVerb, out parsed, out foldedRequest);
            if (shown.Reason == "continuation" || shown.Reason == "quoted_turn") return shown;
            if (shown.Route == "cancel" && !String.IsNullOrWhiteSpace(input) && input.Length <= 256)
            {
                try
                {
                    var text = (foldedRequest ??= Normalize(input));
                    if (S.PhraseContinue.IsMatch(text)) return Current = Hold("continuation","none");
                    if (S.PhrasePlainHistory.IsMatch(text) && !S.PhrasePauseNow.IsMatch(text) &&
                        (!S.Terminal.IsMatch(text) || S.PhraseReportedStop.IsMatch(text)))
                        return Current = Hold("observed","none");
                }
                catch (RegexMatchTimeoutException) { return Current=Hold("timeout"); }
            }
            if (shown.Route != "preview" && shown.Route != "none" && shown.Route != "clarify" ||
                shown.Reason == "invalid" || shown.Reason == "timeout" || shown.Reason == "alias_collision" ||
                String.IsNullOrWhiteSpace(input) || input.Length > 256) return shown;
            try
            {
                var folded = (foldedRequest ??= Normalize(input));
                if (S.EndTurn.IsMatch(folded) && !S.NoOrder.IsMatch(folded) &&
                    (shown.Route != "preview" || S.Terminal.IsMatch(folded)))
                    return Current = Hold("interruption","cancel");
                if (S.PhraseTakeover.IsMatch(folded)) return Current = Hold("takeover","cancel");
                if (S.PhraseContinue.IsMatch(folded)) return Current = Hold("continuation","none");
                var revised = Restart(folded,context,tick,offeredVerb);
                if (revised != null) return Current = revised;
                if (shown.Route != "preview") return shown;
                if (S.StateOnly.IsMatch(folded) && !S.ExplicitAsk.IsMatch(folded))
                    return Current = Hold("state","none");
                if (glossary != null && glossary.Missing(input,context))
                    return Current = Hold("check_reference");
                return shown;
            }
            catch (RegexMatchTimeoutException) { return Current = Hold("timeout"); }
        }

        Result Inspect(string input, TurnContext context, long tick, string offeredVerb, out Utterance parsed, out string foldedRequest)
        {
            parsed = null;
            foldedRequest = null;
            Current = null;
            var first = live.Ask(input, context, tick, offeredVerb);
            if (first.Route != "preview" && first.Route != "none" && first.Route != "clarify" && first.Route != "cancel" ||
                first.Reason == "invalid" || first.Reason == "timeout" || first.Reason == "alias_collision")
                return Current = new Result(first);
            try
            {
                // Mono and PCRE disagree on ASCII/Han word boundaries. Test on the
                // original line, before a neighboring host alias can hide a veto.
                string text = (foldedRequest ??= Normalize(input));
                var control = ControlTurn(text,first.Route);
                if (control != null) return Current = control;
                if (first.Route == "cancel")
                {
                    var turn = parsed = Mark(text,context);
                    if (S.ScopeAgree.IsMatch(turn.Line) || S.ScopeSelfRepair.IsMatch(turn.Line))
                    {
                        var scoped = ScopeOfRequest(first,turn,context,tick,offeredVerb,
                            head.Scores(turn.Line,offeredVerb != "",true),true);
                        if (scoped != null) return Current = scoped;
                    }
                    if (S.ClauseIndependent.IsMatch(turn.Line) || S.ClauseSpatial.IsMatch(turn.Line) ||
                        S.ClauseChange.IsMatch(turn.Line))
                    {
                        var standalone = Segments(first,turn,context,tick,offeredVerb,
                            head.Scores(turn.Line,offeredVerb != "",true),true);
                        if (standalone != null) return Current = standalone;
                    }
                    if (S.RoleNext.IsMatch(turn.Line) || S.RoleAside.IsMatch(turn.Line) || S.RoleUnresolved.IsMatch(turn.Line))
                    {
                        var correction = Adjudicate(first,turn,context,tick,offeredVerb,
                            head.Scores(turn.Line,offeredVerb != "" && turn.Actions.Count == 0,true),true);
                        if (correction != null) return Current = correction;
                    }
                    var revision = ResolveTurn(turn,context,tick,offeredVerb,true);
                    return Current = revision ?? new Result(first);
                }
                if (S.MixedStop.IsMatch(text)) return Current = Hold("withdrawn","cancel");
                if (S.MixedMention.IsMatch(text)) return Current = Hold("mention","none");
                return Current = Evaluate(first, parsed = Mark(text, context), context, tick, offeredVerb);
            }
            catch (RegexMatchTimeoutException) { return Current = Hold("timeout"); }
        }

        Result Hold(string reason, string route = "clarify")
        {
            live.Invalidate();
            return new Result(route, reason);
        }

        static readonly LiteralGuard[] Axes = { S.Left,S.Right,S.ActorNear,S.ActorFar,S.PlayerNear,S.PlayerFar,S.Direction };
        static readonly string[] Queries = { "the leftmost one", "the rightmost one", "the one closest to you",
            "the one farthest from you", "the one closest to me", "the one farthest from me","the one under the crosshair" };
        static readonly string[] Reasons = { "left","right","actor_near","actor_far","player_near","player_far","gaze" };

        static double Other(double[] v,int p) =>
            Math.Max(Math.Max(v[p+1],v[p+2]),Math.Max(v[p+3],v[p+4]));

        // A learned score may veto or request a second read. It cannot choose an ID or mint a ticket.
        Result Evaluate(ScopedTurn first, Utterance u, TurnContext context, long tick, string prior)
        {
            var line = u.Line;
            var score = head.Scores(line,prior != "",true);
            var bounded = ScopeOfRequest(first,u,context,tick,prior,score,false);
            if (bounded != null) return bounded;
            var segment = Segments(first,u,context,tick,prior,score,false);
            if (segment != null) return segment;
            var learned = Adjudicate(first,u,context,tick,prior,score,false);
            if (learned != null) return learned;
            var revision = ResolveTurn(u,context,tick,prior,false);
            if (revision != null) return revision;
            long gate = Candidates(line);
            double p = score[0] - Other(score,0), c = score[5] - Other(score,5);
            var decision = Compose(first,u,context,tick,prior,p,c);
            if (decision != null) return decision;
            bool Said(LiteralGuard test) => test.IsMatch(line);
            bool Qualified(Span noun)
            {
                string left = line.Substring(0,noun.Position).TrimEnd();
                return !S.Boundary.IsMatch(left) || S.Prefix.IsMatch(left) ||
                    S.MissingTail.IsMatch(line.Substring(noun.Position+1));
            }
            int n = u.Names.Count, a = u.Actions.Count;
            int verbAt = a == 0 ? -1 : u.Actions[a-1].Position;
            int itemAt = n == 0 ? -1 : u.Names[n-1].Position;
            bool several = u.Targets.Count > 1;
            bool dangling = itemAt >= 0 && verbAt > itemAt && S.Dangling.IsMatch(line.Substring(verbAt+1))
                && (a > 1 || S.IncompleteLink.IsMatch(line.Substring(itemAt+1)));
            bool direct = ((gate & 4L) != 0 && Said(S.Direct)), command = ((gate & 2097152L) != 0 && Said(S.Explicit)), report = ((gate & 2L) != 0 && Said(S.Report));
            var original = new Result(first);
            // A quotation can contain a perfect command. It is never a new request.
            // A known noun does not turn a question into an instruction. No override
            // for a previous rejection, invalid turn, explicit stop or a host veto.
            if (((gate & 134217728L) != 0 && Said(S.Stop)) || (((gate & 8589934592L) != 0 && Said(S.Retract)) && !several &&
                score[2] > score[0] && score[7] > score[5] &&
                score[2] > score[3] && score[7] > score[8])) return Hold("withdrawn","cancel");
            if (((gate & 140737488355328L) != 0 && Said(S.DoubleNo))) return Hold("both_rejected","none");
            if ((a > 0 || n > 0) && ((gate & 281474976710656L) != 0 && Said(S.NotChosen)) && !Said(S.NonDirective) &&
                !(several && ((gate & 17592186044416L) != 0 && Said(S.Resume)))) return Hold("alternatives");
            if (n == 0 && (a > 0 || first.Route == "preview" || prior != "" && ((gate & 1L) != 0 && Said(S.Spatial))) &&
                ((gate & 562949953421312L) != 0 && Said(S.UnknownLandmark))) return Hold("unseen_landmark");
            if (((prior != "" && n == 0 && a == 0) || several) && ((gate & 17179869184L) != 0 && Said(S.Indecision))) return Hold("not_sure");
            if (((gate & 34359738368L) != 0 && Said(S.Query)) && !((gate & 274877906944L) != 0 && Said(S.Courtesy)) && !(several && ((gate & 17592186044416L) != 0 && Said(S.Resume))) &&
                !(a == 1 && p > 2 && c > 1 && ((gate & 70368744177664L) != 0 && Said(S.RequestFocus)) && !((gate & 35184372088832L) != 0 && Said(S.Hypothetical))))
                return Hold("information","none");
            if (((gate & 67108864L) != 0 && Said(S.Refusal)) || Said(S.NonDirective))
                return first.Route == "preview" ? Hold("mention","none") : original;
            if (n > 0 && ((gate & 268435456L) != 0 && Said(S.LookElsewhere))) return Hold("outside");

            // Reread only unambiguous choices. Even with two positive votes it is the
            // host that has to issue a fresh, target-specific receipt.
            if (!u.Collision && u.Verbs.Count <= 1 && !dangling &&
                first.Reason != "unavailable" && first.Reason != "verb_collision" &&
                first.Reason != "ambiguous" && first.Reason != "unresolved_order" &&
                first.Reason != "missing_axis" && first.Reason != "undecided")
            {
                string active = a == 0 ? prior : u.Verbs.First();
                Result SelectAlias(Span member, string detail)
                {
                    var issue = live.Ask(member.Alias,context,tick,active);
                    if (issue.Route != "preview" || issue.Verb != active ||
                        !member.Ids.SetEquals(new[] { issue.TargetId })) return Hold("unconfirmed");
                    return new Result(issue,detail);
                }
                if (active != "" && (prior == "" || active == prior))
                {
                    if (prior != "" && a == 0 && n == 2 && several && p > 1 && c > 1)
                    {
                        if (((gate & 549755813888L) != 0 && Said(S.Retrospect)) || ((gate & 2199023255552L) != 0 && Said(S.Reserved))) return SelectAlias(u.Names[0],"assignment");
                        if (((gate & 4398046511104L) != 0 && Said(S.ReplaceOffer))) return SelectAlias(u.Names[1],"replacement");
                    }
                    if (n == 1 && a == 0 && prior != "" && ((gate & 68719476736L) != 0 && Said(S.Choice)) && ((gate & 137438953472L) != 0 && Said(S.StrongChoice)) &&
                        !((gate & 8796093022208L) != 0 && Said(S.OfferVeto)) && !Said(S.Tripwire) &&
                        !S.MissingTail.IsMatch(line.Substring(itemAt+1)) && p > -0.7 && c > -1.4 &&
                        score[2] < score[0]-1 && score[7] < score[5]-1)
                        return SelectAlias(u.Names[0],"selection");
                    if (n == 1 && a == 1 && first.Route != "preview" && ((gate & 274877906944L) != 0 && Said(S.Courtesy)) &&
                        !Said(S.Reject) && !Said(S.Tripwire) && !((gate & 16L) != 0 && Said(S.Correction)) && !report &&
                        !Qualified(u.Names[0]) && p > 0.3 && c > 0.3)
                        return SelectAlias(u.Names[0],"request");
                }
            }
            // A weak direction cannot disambiguate a shared name.
            if (n > 0 && u.Targets.Count == 0 && u.Collision && !S.Spatial.IsMatch(line,u.Scan) && !S.PublicAxis.IsMatch(line,u.Scan))
            {
                if (first.Route == "preview" && u.Names.Any(x =>
                    context.Items.Count(it => x.Ids.Contains(it.Id) && it.Verbs.Contains(first.Verb)) > 1))
                    return Hold("shared_name");
                if (first.Route == "none" && (prior != "" || a > 0) && !report &&
                    !S.NoOrder.IsMatch(line,u.Scan) && !S.StateOnly.IsMatch(line,u.Scan) && score[3] < score[1]+2)
                    return Hold("ambiguous_reference");
            }
            if (first.Route == "preview")
            {
                if (!several && Said(S.Tripwire)) return Hold("veto","none");
                if (!command && !several && p < 1 && ((gate & 16777216L) != 0 && Said(S.FixedReport)) && !((gate & 512L) != 0 && Said(S.Standalone)))
                    return Hold("description","none");
                if (!direct && (score[3]-score[0] > 0.2 && score[8] > score[5] ||
                    report && !(p >= 2.5 && (several || ((gate & 512L) != 0 && Said(S.Standalone))))))
                    return Hold("report","none");
                if (score[2] > score[0]+1 && score[7] > score[5]+1 && Said(S.Reject))
                    return Hold("withdrawn","cancel");
                if (first.Reason == "name")
                {
                    var named = u.Names.Where(x => x.Ids.Contains(first.TargetId)).ToArray();
                    if (named.Length == 0 || Qualified(named[named.Length-1]))
                        return Hold("modifier");
                    if (!several && ((gate & 65536L) != 0 && Said(S.Changed)) && (score[9] > score[5]-1 || S.Changed.IsMatch(line.Substring(itemAt+1))))
                        return Hold("incomplete_repair");
                    if (dangling) return Hold("unbound");
                }
                else if (n == 0 && !((gate & 1L) != 0 && Said(S.Spatial)) && score[9] > score[5]-2) return Hold("weak_axis");
                return original;
            }
            if (Said(S.Tripwire) || !several && Said(S.Reject) || dangling) return original;
            bool none = first.Route == "none";
            if (none && n == 0 && prior != "" && ((gate & 524288L) != 0 && Said(S.Deictic)) && !((gate & 1L) != 0 && Said(S.Spatial))) return Hold("reference");
            if (!none && score[3]-score[0] > 2 && score[8]-score[5] > 1 &&
                score[3] > score[1]+1 && !direct && ((gate & 1048576L) != 0 && Said(S.Context))) return Hold("aside","none");
            switch (first.Reason)
            {
                case "verb_collision": case "unavailable": case "unresolved_order": case "missing_axis":
                case "ambiguous": case "undecided": return original;
            }
            if ((report || p < 1 && ((gate & 16777216L) != 0 && Said(S.FixedReport))) && !command &&
                !(several && ((gate & 16L) != 0 && Said(S.Correction)) || prior != "" && p > 3.5 && ((gate & 512L) != 0 && Said(S.Standalone)))) return original;
            if (u.Verbs.Count > 1 || u.Collision) return original;
            string op = a > 0 ? u.Verbs.First() : prior;
            if (op == "" || prior != "" && op != prior) return original;

            Result Recheck(string query, string reason, string target, string axis)
            {
                ScopedTurn fresh = live.Ask(query,context,tick,op);
                if (fresh.Route != "preview" || fresh.Verb != op ||
                    (target != "" ? fresh.TargetId != target : fresh.Reason != axis)) return Hold("unconfirmed");
                return new Result(fresh,reason);
            }
            if (n == 0)
            {
                if (p >= -0.6 && c >= -0.8 && ((gate & 1L) != 0 && Said(S.Spatial)))
                {
                    int axis = -1;
                    for (int i = 0; i < Axes.Length; ++i)
                        if (Said(Axes[i])) { if (axis >= 0) return Hold("axes"); axis = i; }
                    if (axis >= 0) return Recheck(Queries[axis],"axis","",Reasons[axis]);
                }
                if (none && (!((gate & 1048576L) != 0 && Said(S.Context)) || command) &&
                    (Said(S.Unresolved) && score[1] > score[3]-0.5 || score[1] > score[3]+1 && ((gate & 128L) != 0 && Said(S.Referential)) || direct)
                    && Math.Max(score[2],score[3]) < Math.Max(score[0],score[1])+2) return Hold("unspecified");
                return original;
            }
            var last = u.Names[n-1];
            if (several)
            {
                if (u.Targets.Count == 2 && p > 0 && c > -0.3 && !((gate & 256L) != 0 && Said(S.Alternate)) &&
                    (((gate & 16L) != 0 && Said(S.Correction)) || itemAt > verbAt && verbAt > u.Names[0].Position && p > 2 && c > 1.5 && ((gate & 262144L) != 0 && Said(S.Switch))))
                {
                    if (u.Names[0].Ids.SetEquals(last.Ids) || Qualified(last)) return original;
                    return Recheck(last.Alias,"amended",last.Ids.First(),"");
                }
                if (none && Said(S.Unresolved) && (((gate & 256L) != 0 && Said(S.Alternate)) || score[1] >= score[3])) return Hold("several");
                return original;
            }
            if (n == 1 && a <= 1 && p > 0 && c > 0 && !Qualified(last) && !((gate & 16L) != 0 && Said(S.Correction)) &&
                !(p < 1.25 && !command && ((gate & 1048576L) != 0 && Said(S.Context))) && (direct || prior != "" && ((gate & 512L) != 0 && Said(S.Standalone)) || p > 2 && c > 2))
                return Recheck(last.Alias,"direct",last.Ids.First(),"");
            return original;
        }

        // A lookup, never an instruction. Call only for a fresh, unoffered
        // utterance without literal actions. Every witness must agree on one ID.
        static class LexemeRules
        {
            static Regex Build(string rule) =>
                new Regex(rule, RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
            internal static readonly Regex Han = Build("[一-鿿]");
            internal static readonly Regex Contrast = Build("(?:^|[ ,.!?;:])(?:rather than|instead of|as opposed to|or|but|then|and then)(?=[ ,.!?;:]|$)|而不是|而非|还是|或者|改成|换成|然后|接着");
            internal static readonly Regex Request = Build("^(?:(?:|(?:oh|hey|ah|well)(?: (?:man|there))?|ok(?:ay)?|please)[ ,:!]+){0,2}(?:(?:could|can|will|would|do) (?:you|we) |let's |how about we |i (?:need|want) you to )?(?:please |just |kindly )?([a-z][a-z' ]{1,128})(?:[,!?;:.…—]|$)");
            internal static readonly Regex Across = Build("^([a-z]+) (?:(?:the|a|an|this|that|my|our|your) )?(?:|one (?:(?:on|at|to) (?:the )?(?:far )?(?:left|right)|(?:nearest|closest|farthest|furthest) to (?:you|me)|(?:that )?(?:i'm|i am|you're|you are|we're|we are) [a-z]+ing at)) (.+)$");
            internal static readonly Regex Insert = Build("^([a-z]+(?: (?:me|us))?) (?:me|us|straight|right) (.+)$");
            internal static readonly Regex Inflect = Build("^(?:mind ([a-z]{2,})ing (.+)|(?:get|have) (?:(?:the|a|an|this|that|my|our|your) )?(?:|one (?:(?:on|at|to) (?:the )?(?:far )?(?:left|right)|(?:nearest|closest|farthest|furthest) to (?:you|me)|(?:that )?(?:i'm|i am|you're|you are|we're|we are) [a-z]+ing at)) ([a-z]{2,})ed(?: |$))");
            internal static readonly Regex Object = Build("^(?:(?:the|a|an|this|that|my|our|your) )?(?:|one (?:(?:on|at|to) (?:the )?(?:far )?(?:left|right)|(?:nearest|closest|farthest|furthest) to (?:you|me)|(?:that )?(?:i'm|i am|you're|you are|we're|we are) [a-z]+ing at))$");
            internal static readonly Regex Degree = Build("^(?:a (?:little|bit|lot)|slightly|somewhat|much|even) ([a-z]{3,}er|(?:more|less) [a-z]{3,})(?: (?:please|now|for me|for us))?$");
            internal static readonly Regex Nominal = Build("^(?:give|get|provide|perform|do|run|make|take) (?:(?:me|us) )?(?:a|an) ([a-z]{5,})(?:al|ment|ing|ion) (?:on|of|for|to) (?:(?:the|a|an|this|that|my|our|your) )?(?:|one (?:(?:on|at|to) (?:the )?(?:far )?(?:left|right)|(?:nearest|closest|farthest|furthest) to (?:you|me)|(?:that )?(?:i'm|i am|you're|you are|we're|we are) [a-z]+ing at))(?: (?:please|now|for me|for us))?$");
            internal static readonly Regex Modified = Build("^(?:a|an) ([a-z]{3,}) ([a-z]{3,})(?: (?:please|now|for me|for us))?$");
            internal static readonly Regex Possessive = Build("^((?:in|on|into|onto|over|under|with|at|to|for|from|of|out|off)) (my|our) ([a-z]{3,})(?: (?:please|now|for me|for us))?$");
            internal static readonly Regex Directional = Build("^([a-z]+) ((?:[a-z]+ ){0,2}[a-z]{3,}) (in|on)to (?:(?:the|a|an|this|that|my|our|your) )?(?:|one (?:(?:on|at|to) (?:the )?(?:far )?(?:left|right)|(?:nearest|closest|farthest|furthest) to (?:you|me)|(?:that )?(?:i'm|i am|you're|you are|we're|we are) [a-z]+ing at))(?: (?:please|now|for me|for us))?$");
            internal static readonly Regex Particle = Build("^([a-z]+) (?:a|an|the|some) ([a-z]{3,}) (out|off|away|up|down|in|apart|back) (?:(?:in|on|into|onto|over|under|with|at|to|for|from|of|out|off) )?(?:(?:the|a|an|this|that|my|our|your) )?(?:|one (?:(?:on|at|to) (?:the )?(?:far )?(?:left|right)|(?:nearest|closest|farthest|furthest) to (?:you|me)|(?:that )?(?:i'm|i am|you're|you are|we're|we are) [a-z]+ing at))(?: |$)");
            internal static readonly Regex Quantity = Build("^((?:more|less|some|extra|another) [a-z]{3,} (?:in|on|into|onto|over|under|with|at|to|for|from|of|out|off)) (?:(?:the|a|an|this|that|my|our|your) )?(?:|one (?:(?:on|at|to) (?:the )?(?:far )?(?:left|right)|(?:nearest|closest|farthest|furthest) to (?:you|me)|(?:that )?(?:i'm|i am|you're|you are|we're|we are) [a-z]+ing at))(?: (?:please|for me|for us|now))?$");
            internal static readonly Regex Light = Build("^(?:get|have|try) (?:(?:a|an|the) ([a-z]{4,}) ((?:in|on|into|onto|over|under|with|at|to|for|from|of|out|off)) (?:(?:the|a|an|this|that|my|our|your) )?(?:|one (?:(?:on|at|to) (?:the )?(?:far )?(?:left|right)|(?:nearest|closest|farthest|furthest) to (?:you|me)|(?:that )?(?:i'm|i am|you're|you are|we're|we are) [a-z]+ing at))|(?:(?:the|a|an|this|that|my|our|your) )?(?:|one (?:(?:on|at|to) (?:the )?(?:far )?(?:left|right)|(?:nearest|closest|farthest|furthest) to (?:you|me)|(?:that )?(?:i'm|i am|you're|you are|we're|we are) [a-z]+ing at)) ((?:in|on|into|onto|over|under|with|at|to|for|from|of|out|off)) ([a-z]{4,}))(?: (?:please|for me|for us|now))?$");
            internal static readonly Regex Gap = Build("(?:一下|一点|一些|给我|帮我|替我|的|[个点些上下都])");
            internal static readonly Regex Lead = Build("(?:^|[,;:!?]|请|麻烦|拜托|能不能|给我|帮我|替我|先|再|把|[里外上下前后左右旁边](?:面|边|头|侧|方)?|^(?:[ ,]*)?(?:请|麻烦|你|帮我)?(?:给|把|替|为)(?:用|拿|借助|通过)(?:(?![不别没勿刚想要过了])[一-鿿]){1,4})$");
            internal static readonly Regex Result = Build("(?:给我|帮我)?([一-鿿])(干净|清楚|整齐|完整|完毕|好|光|完)(?:[吧呗嘛啦呀啊哦呢]*[,!?;:.…—]|$)");
            internal static readonly Regex Done = Build("^(?:[ ,]*)?(?:请|麻烦|能不能|帮我|给我)?把([一-鿿])(了)[吧呗][,.!?]*$");
            internal static readonly Regex Count = Build("^(?:[ ,]*)?(?:请|麻烦|帮我|给我)?((?:(?![不别没勿])[一-鿿]){1,4}一)([个枚份件把支块张条套双只台颗本片根位处杯层串])[吧呗嘛]?[,.!?]*$");
            internal static readonly Regex Counted = Build("一[个枚份件把支块张条套双只台颗本片根位处杯层串]$");
        }

        // The setup pass indexes literal aliases only. An empty value means
        // different host verbs share this key; the first registration never wins.
        static class PhraseRules
        {
            static Regex Build(string pattern) =>
                new Regex(pattern, RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
            internal static readonly Regex Hazard = Build("(?<![a-z0-9_])(?:not|no|never|nor|without|neither|except|if|unless|when|after|later|until|cancel|wait|stop|forget|skip|ignore|hold|undo|instead|maybe|whether|only|joking|kidding|pretend|imagine|said|says|asked|saw|heard|meant|already|wouldn't|shouldn't|don't|didn't|won't|mustn't|can't|couldn't|isn't|hasn't|wasn't)(?![a-z0-9_])|[不别没勿莫甭禁缓撤停否或若嘛吗么]|取消|算了|先等|等下|待会|以后|再说|刚才|已经|还在|正在|假如|如果|万一|要是|除非|之前|之后|时候|自己|我来|打算|昨天|[问讲喊说]|想要|想让|应该|[\"“”‘’「」『』]");
            internal static readonly Regex Latin = Build("^[a-z][a-z '-]{1,63}$");
            internal static readonly Regex Han = Build("^[一-鿿]{2,16}$");
            internal static readonly Regex Article = Build("(?<![a-z0-9'-])(?:(?:some|a little|a few|a (?:bit|touch|couple|piece|strip|pinch|dash|layer|slice|drop|coat|splash) of)|a (?:good|quick|gentle|thorough)|a|an|the|this|that|it|its)(?: |$)");
            internal static readonly Regex English = Build("^(?:(?:|ok(?:ay)?|hey|oh|please)[ ,:!]{1,4}){0,2}(?:(?:go (?:ahead|on)(?: and|,)?|(?:could|can|would|will) you|let's|i (?:want|need) you to) )?(?:just |please |kindly )?([a-z][a-z '-]{1,108}?)(?: (?:for me|for us|right now|now|right away|please))?(?:, (?:stat|please|thanks|thank you|right away))?(?:, )?(?:[.!?]?|(?:[.,!] (?:(?:just )?enough to |(?:i'm|he's|she's|we're|it's) [a-z]{2,15}ing )[a-z '-]{1,55}[.!]?))$");
            internal static readonly Regex OrderTail = Build(" (?:first|instead|as is|this time|for now)$");
            internal static readonly Regex Owner = Build("(?<![a-z0-9_])(?:(?:my|our|your|his|her|their) )?(?:'s|')?(?![a-z0-9_])");
            internal static readonly Regex Gerund = Build("^[a-z]{2,23}ing ");
            internal static readonly Regex Adjunct = Build(" (?:before|while) [a-z][a-z '-]{1,50}$");
            internal static readonly Regex Repeat = Build("^(?:(?:|ok(?:ay)?|hey|oh|please)[ ,:!]{1,4}){0,2}(?:(?:go (?:ahead|on)(?: and|,)?|(?:could|can|would|will) you|let's|i (?:want|need) you to) )?(?:just |please |kindly )? (?:earned|deserves|has earned|needs) (?:a|an) ([a-z][a-z'-]{1,23}), (?:please )?([a-z][a-z'-]{1,23}) (?:him|her|it|them) one[.!]?$");
            internal static readonly Regex Passive = Build("^(?:(?:get|have)  ([a-z]{2,23})ed(?: ([a-z -]{2,32}))?|mind ([a-z]{2,23})ing ([a-z '-]{1,48})|(?:i'd|we'd|i would|we would|i|we) (?:like|want) ([a-z][a-z'-]{1,23}(?: [a-z][a-z'-]{1,23})?) ([a-z]{2,23})ed (?:on|over|under|onto|into|in|at|to|for|with) )$");
            internal static readonly Regex Ask = Build("^(?:(?:|please|hey|oh|ok(?:ay)?)[ ,:!]{1,4}){0,2}(?:could|can|will|would) you ");
            internal static readonly Regex Quantified = Build("^(?:some|a little|a few|a (?:bit|touch|couple|piece|strip|pinch|dash|layer|slice|drop|coat|splash) of) ");
            internal static readonly Regex Resource = Build("^([a-z][a-z'-]{1,23}) ((?:on|over|under|onto|into|in|at|to|for|with))(?: ([a-z][a-z'-]{1,23}) (?:of|on|in|for))? $");
            internal static readonly Regex Transfer = Build("^(?:throw|put|place|add|bring|toss|lay|drop|send|give|hand|pass) ([a-z][a-z'-]{1,23}) ((?:on|over|under|onto|into|in|at|to|for|with)) $");
            internal static readonly Regex Remove = Build("^(?:get|take|pull) ([a-z][a-z'-]{1,23}) (?:off|out of) $");
            internal static readonly Regex Remover = Build("^(?:remove|lift|strip|clear|erase|delete|discard|detach|extract) ");
            internal static readonly Regex Giver = Build("^(?:give|feed|send|offer|bring|add|put|pass|hand|pour|supply|deliver|provide) ");
            internal static readonly Regex Part = Build("^([a-z][a-z'-]{1,23} ([a-z][a-z'-]{1,23})) (?:on|of|for|to) $");
            internal static readonly Regex Attribute = Build("^([a-z][a-z'-]{1,23}) ([a-z][a-z'-]{1,23}) ([a-z][a-z'-]{1,23}) ((?:on|over|under|onto|into|in|at|to|for|with)) $");
            internal static readonly Regex Share = Build("^(?:toss|hand|give|pass|bring|send|offer|feed)  ([a-z][a-z'-]{1,23})$");
            internal static readonly Regex Solo = Build("^(?:(?:give|show|get) (?:me|us)|hear|listen to|see)  (?:by itself|on own|alone)$");
            internal static readonly Regex State = Build("^(?:, )? (on|off)(?: for (?:now|the moment))?,? please[.!]?(?: (?:he's|she's|it's|i'm|we're|they're) [a-z '-]{1,44}[.!]?)?$");
            internal static readonly Regex Chinese = Build("^(?:[ ,:!]{0,3})?(?:(?:请你?|麻烦你?|劳驾|拜托|能不能|帮忙|帮我|替我|给我|先|再|就|赶快|赶紧)){0,3}([把将帮给替为往在对]?)(?:[里外上下旁](?:面|边|头)?)?(?:([一-鿿]{0,14}), *)??(?:(?:请你?|麻烦你?|劳驾|拜托|试着|记得|帮忙|帮我|替我|给我|给它|给|先|再|就|轻轻地?|慢慢地?|斜着|横着|竖着)){0,4}([把将的]?)([一-鿿]{2,16}?)(?:就[好行]|就可以|吧|呀|啊|呗|啦|哦)?(?:, *(?:|(?:就?像|如同|它老|它总|因为)[一-鿿]{1,16}))?[.!]?$");
            internal static readonly Regex HanGap = Build("^([一-鿿]{1,4}?)(?:它的|他的|她的|的?|一下|一点儿?|一些|[一几两俩这那]?[个枚份件把支块张条套双只台颗本片根位处杯层串道朵圈面滴点些碗撮斤勺壶口袋瓶卷排组段粒束盘对包次遍身](?:([一-鿿])\\2的)?)([一-鿿]{1,10})$");
            internal static readonly Regex HanBefore = Build("^(?:[ ,:!]{0,3})?(?:(?:请你?|麻烦你?|劳驾|拜托|能不能|帮忙|帮我|替我|给我|先|再|就|赶快|赶紧)){0,3}([一-鿿]{2,14})给(?:就[好行]|就可以|吧|呀|啊|呗|一下吧|啦|哦)?(?:, *)?[.!]?$");
            internal static readonly Regex HanDirect = Build("^(?:[ ,:!]{0,3})?(?:(?:请你?|麻烦你?|劳驾|拜托|能不能|帮忙|帮我|替我|给我|先|再|就|赶快|赶紧)){0,3}[给帮替为对]?([一-鿿]{2,16}?)(?:就[好行]|就可以|吧|呀|啊|呗|一下吧|啦|哦)?(?:, *)?[.!]?$");
            internal static readonly Regex HanFirst = Build("^(?:[ ,:!]{0,3})?(?:(?:请你?|麻烦你?|劳驾|拜托|能不能|帮忙|帮我|替我|给我|先|再|就|赶快|赶紧)){0,3}([一-鿿]{1,16})(?:就[好行]|就可以|吧|呀|啊|呗|一下吧|啦|哦)?(?:, *)?[.!]?$");
            internal static readonly Regex HanDirection = Build("^(?:[ ,:!]{0,3})?(?:(?:请你?|麻烦你?|劳驾|拜托|能不能|帮忙|帮我|替我|给我|先|再|就|赶快|赶紧)){0,3}(?:把|将)?([一-鿿]{1,2})(?:过来|过去|起来|下来|下去|上来|上去)([一-鿿]{1,3})(?:就[好行]|就可以|吧|呀|啊|呗|一下吧|啦|哦)?(?:, *)?[.!]?$");
            internal static readonly Regex HanAcross = Build("^(?:[ ,:!]{0,3})?(?:(?:请你?|麻烦你?|劳驾|拜托|能不能|帮忙|帮我|替我|给我|先|再|就|赶快|赶紧)){0,3}([一-鿿]{1,5}?)(?:一下|下)?(?:的|[一几两]?[个枚份件把支块张条套双只台颗本片根位处杯层串道朵圈面滴点些碗撮斤勺壶口袋瓶卷排组段粒束盘对包次遍身])?([一-鿿]{1,8}?)(?:当[一-鿿]{2,4})?(?:就[好行]|就可以|吧|呀|啊|呗|一下吧|啦|哦)?(?:, *)?[.!]?$");
            internal static readonly Regex HanPossess = Build("^那(?:一?[个枚份件把支块张条套双只台颗本片根位处杯层串道朵圈面滴点些碗撮斤勺壶口袋瓶卷排组段粒束盘对包次遍身])([一-鿿]{1,5})([一-鿿])一\\2$");
            internal static readonly Regex HanShort = Build("^(?:[ ,:!]{0,3})?(?:(?:请你?|麻烦你?|劳驾|拜托|能不能|帮忙|帮我|替我|给我|先|再|就|赶快|赶紧)){0,3}(?:给|把|替|为)?(?:[这那]一?[个枚份件把支块张条套双只台颗本片根位处杯层串道朵圈面滴点些碗撮斤勺壶口袋瓶卷排组段粒束盘对包次遍身][一-鿿]{1,4})?(?:请你?|劳驾|帮忙|帮我|麻烦你?|替我)([一-鿿])一下(?:就[好行]|就可以|吧|呀|啊|呗|一下吧|啦|哦)?(?:, *)?[.!]?$");
            internal static readonly Regex HanRare = Build("^[^给把加上下来走开关去到在有做用弄看说请要是好动装改选拿打放带换]$");
            internal static readonly Regex HanNeed = Build("^(?:还|正)?(?:缺|差|少|漏)(?:了)?(?:一?[个枚份件把支块张条套双只台颗本片根位处杯层串道朵圈面滴点些碗撮斤勺壶口袋瓶卷排组段粒束盘对包次遍身]|俩|两[个枚份件把支块张条套双只台颗本片根位处杯层串道朵圈面滴点些碗撮斤勺壶口袋瓶卷排组段粒束盘对包次遍身]|几[个枚份件把支块张条套双只台颗本片根位处杯层串道朵圈面滴点些碗撮斤勺壶口袋瓶卷排组段粒束盘对包次遍身])?([一-鿿])[一-鿿]{1,4}$");
            internal static readonly Regex HanAxis = Build("(?:(?:离|距离)[你我](?:最|更)?[远近]的?那(?:一?[个只件张条块支台把辆盏枚位本盒]))");
        }

        // Prefixes keep evidence separate: e/c = whole EN/ZH phrase, l = literal
        // spelling, t = tail, d/g = removal/transfer complement, w/r = unique
        // word and repeated witness, h/p = short/long prefix, f/q = result/count.
        readonly Dictionary<string,string> phraseIndex = new Dictionary<string,string>(StringComparer.Ordinal);

        static string PhraseWords(string s) => PhraseRules.Article.Replace(s, "")
            .Replace(" by themselves", " by itself").Replace(" by himself", " by itself")
            .Replace(" by herself", " by itself").Trim();

        void BuildPhraseIndex()
        {
            var first = new Dictionary<string,string>(StringComparer.Ordinal);
            void Add(string key, string id)
            {
                if (phraseIndex.TryGetValue(key, out string old) && old != id) id = "";
                phraseIndex[key] = id;
            }
            void Record(string key, string form, string id)
            {
                Add("w" + key, id);
                if (!first.TryGetValue(key, out string old)) first[key] = form;
                else if (old != form) Add("r" + key, id);
            }
            foreach (var e in vocabulary)
            {
                if (e.role != Verb) continue;
                string term = e.alias;
                if (PhraseRules.Han.IsMatch(term))
                {
                    Add("c" + term, e.key);
                    string root = term.Substring(0,1);
                    Record(root, term, e.key);
                    Record(root + term[term.Length-1], term, e.key);
                    var gap = PhraseRules.HanGap.Match(term);
                    string reduced = gap.Success ? gap.Groups[1].Value + gap.Groups[3].Value : term;
                    phraseIndex["z" + term] = reduced;
                    Add("q" + term, e.key);
                    if (reduced != term) Add("q" + reduced, e.key);
                    if (term.Length == 2 && "好妥完净平掉齐上".IndexOf(term[1]) >= 0)
                        Add("f" + root, e.key);
                    if (term.Length >= 3) Add("p" + term.Substring(0,3), e.key);
                    Add("h" + term.Substring(0,2), e.key);
                    continue;
                }
                if (!PhraseRules.Latin.IsMatch(term)) continue;
                string form = PhraseWords(term);
                if (form.Length < 2) continue;
                phraseIndex["l" + term] = form;
                Add("e" + form, e.key);
                foreach (string word in form.Split(' '))
                    if (word.Length >= 3) Record(word, form, e.key);
                int at = form.IndexOf(' ');
                if (at < 0) continue;
                string tail = form.Substring(at+1);
                Add("t" + tail, e.key);
                if (PhraseRules.Remover.IsMatch(form)) Add("d" + tail, e.key);
                if (PhraseRules.Giver.IsMatch(form)) Add("g" + tail, e.key);
            }
        }

        string PhraseKey(string key) => phraseIndex.TryGetValue(key, out string id) ? id : "";

        bool AmbiguousPhrase(string term) =>
            phraseIndex.TryGetValue("l" + term, out string key) && PhraseKey("e" + key) == "" ||
            phraseIndex.TryGetValue("z" + term, out string reduced) && PhraseKey("q" + reduced) == "";

        // A rare content word must have two independent forms, a unique
        // owner, and a compatible construction under that same owner.
        string PhraseSupport(string word, string evidence)
        {
            string id = PhraseKey("w" + word);
            return id != "" && id == PhraseKey("r" + word) && id == PhraseKey(evidence) ? id : "";
        }

        void PhraseVote(HashSet<string> ids, string key)
        {
            if (phraseIndex.TryGetValue(key, out string id)) ids.Add(id);
        }

        string PhraseInflect(Match m)
        {
            string root = m.Groups[1].Value + m.Groups[3].Value + m.Groups[6].Value;
            string tail = (m.Groups[2].Value + m.Groups[4].Value.Replace(Item.ToString(),"") +
                m.Groups[5].Value).Trim();
            if (tail.Length > 0) tail = " " + tail;
            int i = root.Length-1;
            var ids = new HashSet<string>(StringComparer.Ordinal);
            PhraseVote(ids,"e" + root + tail);
            PhraseVote(ids,"e" + root + "e" + tail);
            if (root[i] == root[i-1]) PhraseVote(ids,"e" + root.Substring(0,i) + tail);
            if (root[i] == 'i') PhraseVote(ids,"e" + root.Substring(0,i) + "y" + tail);
            return ids.Count == 1 ? ids.First() : "";
        }

        string EnglishPhrase(string line, bool validated)
        {
            var m = PhraseRules.English.Match(line);
            if (!m.Success)
            {
                var state = PhraseRules.State.Match(line);
                if (state.Success)
                {
                    string particle = state.Groups[1].Value;
                    string owner = PhraseKey("t" + particle);
                    return owner == PhraseKey("eswitch " + particle) &&
                        owner == PhraseKey("eturn " + particle) ? owner : "";
                }
                var repeat = PhraseRules.Repeat.Match(line);
                if (!repeat.Success) return "";
                string noun = repeat.Groups[1].Value;
                return PhraseSupport(noun, "e" + repeat.Groups[2].Value + " " + noun);
            }
            string body = m.Groups[1].Value;
            bool amount = PhraseRules.Quantified.IsMatch(body);
            if (validated) body = PhraseRules.OrderTail.Replace(body, "");
            body = PhraseWords(PhraseRules.Owner.Replace(PhraseRules.Adjunct.Replace(body, ""), Item.ToString()));
            int slot = body.IndexOf(Item);
            if (slot < 0 || slot > 0 && body[slot-1] != ' ' ||
                slot+1 < body.Length && body[slot+1] != ' ') return "";
            string key = body.Replace(" \ue001", "").Replace("\ue001 ", "");
            if ((key.Contains(" ") || validated && slot > 0) &&
                phraseIndex.TryGetValue("e" + key, out string exact)) return exact;
            // An isolated gerund is only available to a caller that has
            // already resolved the surrounding request (e.g. a correction).
            if (validated && PhraseRules.Gerund.IsMatch(body)) body = "mind " + body;
            var passive = PhraseRules.Passive.Match(body);
            if (passive.Success) return PhraseInflect(passive);
            if (amount)
            {
                var resource = PhraseRules.Resource.Match(body);
                if (!resource.Success) return "";
                string word = resource.Groups[1].Value, prep = resource.Groups[2].Value;
                string id = PhraseSupport(word, prep == "for" || prep == "to" ? "g" + word :
                    "t" + word + " " + prep);
                string part = resource.Groups[3].Value;
                return part == "" || PhraseKey("w" + part) == id ? id : "";
            }
            var a = PhraseRules.Part.Match(body);
            if (a.Success)
            {
                string id = PhraseKey("e" + a.Groups[1].Value);
                return id == PhraseKey("w" + a.Groups[2].Value) ? id : "";
            }
            var p = PhraseRules.Attribute.Match(body);
            if (p.Success)
            {
                string noun = p.Groups[3].Value;
                string id = PhraseKey("e" + p.Groups[1].Value + " " + noun + " " + p.Groups[4].Value);
                return id == PhraseKey("e" + p.Groups[2].Value + " " + noun) ? id : "";
            }
            var t = PhraseRules.Transfer.Match(body);
            if (t.Success) return PhraseSupport(t.Groups[1].Value, "t" + t.Groups[1].Value + " " + t.Groups[2].Value);
            var r = PhraseRules.Remove.Match(body);
            if (r.Success) return PhraseSupport(r.Groups[1].Value, "d" + r.Groups[1].Value);
            var v = PhraseRules.Share.Match(body);
            if (v.Success) return PhraseSupport(v.Groups[1].Value, "g" + v.Groups[1].Value);
            if (PhraseRules.Solo.IsMatch(body))
            {
                string id = PhraseKey("talone");
                if (id != "" && (id == PhraseKey("tby itself") || id == PhraseKey("ton own"))) return id;
            }
            if (key.Contains(" down by ")) return PhraseKey("e" + key.Replace(" down by ", " by "));
            return "";
        }

        // A fronted complement must be fully accounted for by reordering
        // two contiguous pieces. Prefer a complete result before dropping one
        // resultative particle. All cuts of the same strength must agree.
        string ReversePhrase(string body, bool done)
        {
            var ids = new HashSet<string>(StringComparer.Ordinal);
            for (int pass = 0; pass < 2; pass++)
            {
                for (int i = 1; i < body.Length && i <= 6; ++i)
                {
                    string tail = body.Substring(0,i), root = body.Substring(i);
                    PhraseVote(ids,"c" + root + tail);
                    if (root.Length > 1 && root[0] == '给') PhraseVote(ids,"c" + root.Substring(1) + tail);
                }
                if (ids.Count > 0) return ids.Count == 1 ? ids.First() : "";
                if (body.Length < 3 || "上好顺完".IndexOf(body[body.Length-1]) < 0 &&
                    !(done && body[body.Length-1] == '了')) break;
                body = body.Substring(0,body.Length-1);
            }
            return "";
        }

        string ChinesePhrase(string line, bool validated)
        {
            if (validated)
            {
                var first = PhraseRules.HanFirst.Match(line);
                if (first.Success && phraseIndex.TryGetValue("c" + first.Groups[1].Value, out string candidate))
                    return candidate;
                var direction = PhraseRules.HanDirection.Match(line);
                if (direction.Success)
                {
                    string a = direction.Groups[1].Value, b = direction.Groups[2].Value;
                    string id = PhraseKey("c" + a + b);
                    return id == PhraseKey("c" + a + "着" + b) ? id : "";
                }
            }
            var across = PhraseRules.HanAcross.Match(line);
            if (across.Success)
            {
                string head = across.Groups[1].Value, tail = across.Groups[2].Value;
                if (phraseIndex.TryGetValue("q" + head + tail, out string exact)) return exact;
                if (head.Length == 2 && head[0] == head[1]) return PhraseKey("c" + head[0] + tail);
            }
            var before = PhraseRules.HanBefore.Match(line);
            if (before.Success) return ReversePhrase(before.Groups[1].Value, false);
            // 给, 上 and 下 can themselves be the initial character of a
            // declared verb. Test the whole reading before treating them as particles.
            var direct = validated ? PhraseRules.HanDirect.Match(line) : Match.Empty;
            if (direct.Success)
            {
                string word = direct.Groups[1].Value;
                if (phraseIndex.TryGetValue("c" + word, out string literalWord)) return literalWord;
                var count = PhraseRules.HanGap.Match(word);
                if (count.Success && phraseIndex.TryGetValue("q" + count.Groups[1].Value +
                    count.Groups[3].Value, out string counted)) return counted;
            }
            var single = PhraseRules.HanShort.Match(line);
            if (single.Success)
            {
                string head = single.Groups[1].Value;
                return PhraseRules.HanRare.IsMatch(head) ? PhraseSupport(head, "f" + head) : "";
            }
            var m = PhraseRules.Chinese.Match(line);
            if (!m.Success) return "";
            string body = m.Groups[4].Value, lead = m.Groups[1].Value, join = m.Groups[3].Value;
            if (validated && join == "" && phraseIndex.TryGetValue("c" + body, out string literal)) return literal;
            bool front = lead == "把" || lead == "将" || join != "";
            if (front)
            {
                if (phraseIndex.TryGetValue("c把" + body, out string exact)) return exact;
                var poss = PhraseRules.HanPossess.Match(body);
                if (poss.Success) return PhraseKey("c" + poss.Groups[2].Value + poss.Groups[1].Value);
                bool commanded = validated || line.Contains("先") || line.Contains("请") ||
                    line.Contains("帮") || line.Contains("了吧") || line.Contains("了,");
                return ReversePhrase(body, commanded && (lead == "把" || lead == "将"));
            }
            var gap = PhraseRules.HanGap.Match(body);
            if (gap.Success)
            {
                string full = gap.Groups[1].Value + gap.Groups[3].Value;
                return PhraseKey("q" + full);
            }
            if (body.Length == 3 && body[1] == '下')
            {
                string both = body.Substring(0,1) + body[2];
                return PhraseSupport(both, "c" + both);
            }
            if (body.Length == 2 && body[1] == '上')
            {
                var need = PhraseRules.HanNeed.Match(m.Groups[2].Value);
                if (need.Success)
                {
                    string noun = need.Groups[1].Value;
                    string id = PhraseSupport(body.Substring(0,1), "p" + body + noun);
                    return id == PhraseKey("h" + body[0] + noun) ? id : "";
                }
            }
            return "";
        }

        // This interface only identifies a registered verb for a single
        // already-grounded slot. Its caller owns intent, authority and target.
        string PhraseVerb(string line) => ReadPhrase(line,true);

        string ReadPhrase(string line, bool validated)
        {
            if (line.Length < 2 || line.Length > 256 || line.IndexOf(Verb) >= 0 ||
                line.IndexOf('\0') >= 0 || line.IndexOf(Item) < 0 ||
                line.IndexOf(Item) != line.LastIndexOf(Item)) return "";
            return LexemeRules.Han.IsMatch(line) ? ChinesePhrase(line,validated) : EnglishPhrase(line,validated);
        }

        string LookupPhrase(string line, bool han, string known)
        {
            if (known != "" || PhraseRules.Hazard.IsMatch(line)) return known;
            if (line.IndexOf(Item) < 0 && han) line = PhraseRules.HanAxis.Replace(line, Item.ToString(), 1);
            if (!han && line.EndsWith("?", StringComparison.Ordinal) && !PhraseRules.Ask.IsMatch(line)) return "";
            return ReadPhrase(line,false);
        }


        string LexemeVerb(string line)
        {
            if (line.Length < 2 || line.Length > 160 || line.IndexOf(Verb) >= 0 ||
                line.IndexOf(Item) != line.LastIndexOf(Item) ||
                LexemeRules.Contrast.IsMatch(line)) return "";
            bool han = LexemeRules.Han.IsMatch(line);
            string known = han ? LexemeHan(line) : LexemeLatin(line);
            return LookupPhrase(line, han, known);
        }

        string LexemeHan(string line)
        {
            // Deleting a particle must join two pieces of ONE complete alias.
            // Never remove material before or after the alias to manufacture a match.
            var gaps = new List<(string joined, int cut, bool direction)>();
            foreach (Match m in LexemeRules.Gap.Matches(line))
            {
                int cut = m.Index;
                if (cut > 0 && cut + m.Length < line.Length)
                    gaps.Add((line.Remove(cut, m.Length), cut, m.Value == "上" || m.Value == "下"));
            }
            var result = LexemeRules.Result.Match(line);
            if (!result.Success) result = LexemeRules.Done.Match(line);
            bool counted = false;
            if (!result.Success && line.IndexOf('一') >= 0)
            {
                result = LexemeRules.Count.Match(line);
                counted = result.Success;
            }
            if (gaps.Count == 0 && !result.Success) return "";
            string root = result.Groups[1].Value, suffix = result.Groups[2].Value;
            string owner = "", first = "", match = "";
            bool varied = false, sameResult = false;
            foreach (var entry in vocabulary)
            {
                string term = entry.alias;
                if (entry.role != Verb || term.Length < 2 || term[0] < '一' || term[0] > '鿿') continue;
                foreach (var gap in gaps)
                {
                    if (gap.direction && term.Length < 3) continue;
                    int start = gap.joined.IndexOf(term, Math.Max(0, gap.cut + 1 - term.Length),
                        StringComparison.Ordinal);
                    if (start < 0 || start >= gap.cut ||
                        !LexemeRules.Lead.IsMatch(gap.joined.Substring(0, start))) continue;
                    if (AmbiguousPhrase(term)) return "";
                    if (match != "" && match != entry.key) return "";
                    match = entry.key;
                }
                if (!result.Success || !term.StartsWith(root, StringComparison.Ordinal)) continue;
                if (owner != "" && owner != entry.key) return "";
                owner = entry.key;
                if (term.Length != root.Length + 1 || counted && !LexemeRules.Counted.IsMatch(term)) continue;
                if (first == "") first = term;
                else if (first != term) varied = true;
            }
            // A single character alone is never a verb. Require two distinct
            // completions plus the requested result or classifier on another root.
            if (!varied) return match;
            foreach (var entry in vocabulary)
            {
                string term = entry.alias;
                if (entry.role != Verb || entry.key != owner || term.StartsWith(root, StringComparison.Ordinal)) continue;
                if (counted ? term.Length >= 3 && term.EndsWith("一" + suffix, StringComparison.Ordinal)
                            : term.Length == 1 + suffix.Length && term.EndsWith(suffix, StringComparison.Ordinal))
                {
                    sameResult = true;
                    break;
                }
            }
            return sameResult ? (match == "" || match == owner ? owner : "") : match;
        }

        static void LexemeForms(HashSet<string> forms, string head, string tail)
        {
            if (tail == "") { forms.Add(head); return; }
            // Include at least one whole word from beyond the object/insert.
            string probe = head + " " + tail;
            int at = head.Length;
            for (int i = 0; i < 8; i++)
            {
                at = probe.IndexOf(' ', at + 1);
                if (at < 0) { forms.Add(probe); break; }
                forms.Add(probe.Substring(0, at));
            }
        }

        // A modifier may be shared by unrelated actions. First require a unique
        // complete construction, then check its companion within that one ID.
        bool LexemeWitness(HashSet<string> forms, string body, Match across)
        {
            string first, second = "", cue, relation;
            if (across.Success)
            {
                string head = across.Groups[1].Value, tail = across.Groups[2].Value;
                var degree = LexemeRules.Degree.Match(tail);
                if (degree.Success)
                {
                    forms.Add(head + " " + degree.Groups[1].Value);
                    forms.Add(head + " it " + degree.Groups[1].Value);
                    return true;
                }
                var modified = LexemeRules.Modified.Match(tail);
                if (modified.Success)
                {
                    first = head + " a " + modified.Groups[2].Value;
                    second = head + " an " + modified.Groups[2].Value;
                    cue = " " + modified.Groups[1].Value + " ";
                    relation = "word";
                }
                else
                {
                    var possessive = LexemeRules.Possessive.Match(tail);
                    if (!possessive.Success) return true;
                    string prefix = head + " " + possessive.Groups[1].Value + " ";
                    first = prefix + possessive.Groups[3].Value;
                    cue = prefix + possessive.Groups[2].Value + " ";
                    relation = "prefix";
                }
            }
            else
            {
                var nominal = LexemeRules.Nominal.Match(body);
                if (nominal.Success)
                {
                    first = cue = nominal.Groups[1].Value;
                    second = first + "e";
                    relation = "inflection";
                }
                else
                {
                    var direction = LexemeRules.Directional.Match(body);
                    if (!direction.Success) return true;
                    string part = " " + direction.Groups[2].Value + " " + direction.Groups[3].Value;
                    first = direction.Groups[1].Value + part;
                    cue = part + "to";
                    relation = "suffix";
                }
            }
            string owner = "";
            foreach (var entry in vocabulary)
            {
                if (entry.role != Verb || entry.alias != first && entry.alias != second) continue;
                if (owner != "" && owner != entry.key) return false;
                owner = entry.key;
            }
            if (owner == "") return true;
            foreach (var entry in vocabulary)
            {
                if (entry.role != Verb || entry.key != owner) continue;
                string term = entry.alias;
                if (relation == "word" && (" " + term + " ").Contains(cue) ||
                    relation == "prefix" && term.StartsWith(cue, StringComparison.Ordinal) ||
                    relation == "suffix" && term.EndsWith(cue, StringComparison.Ordinal) ||
                    relation == "inflection" && (term == cue + "s" || term == cue + "es" ||
                        term == cue + "ed" || term == cue + "ing"))
                {
                    forms.Add(first);
                    if (second != "") forms.Add(second);
                    break;
                }
            }
            return true;
        }

        string LexemeLatin(string line)
        {
            var request = LexemeRules.Request.Match(line);
            if (!request.Success) return "";
            string body = request.Groups[1].Value.TrimEnd();
            var forms = new HashSet<string>(StringComparer.Ordinal);
            var across = LexemeRules.Across.Match(body);
            if (!LexemeWitness(forms, body, across)) return "";
            if (across.Success)
            {
                LexemeForms(forms, across.Groups[1].Value, across.Groups[2].Value);
                LexemeForms(forms, across.Groups[1].Value + " it", across.Groups[2].Value);
            }
            var insert = LexemeRules.Insert.Match(body);
            if (insert.Success)
                LexemeForms(forms, insert.Groups[1].Value, insert.Groups[2].Value);
            // Inflections are licensed only by a request for a gerund or a
            // causative passive. Standalone reports in the past tense stay out.
            var inflect = LexemeRules.Inflect.Match(body);
            if (inflect.Success)
            {
                string stem = inflect.Groups[1].Value + inflect.Groups[3].Value;
                string tail = inflect.Groups[2].Value;
                if (tail != "" && LexemeRules.Object.IsMatch(tail)) tail = "";
                int last = stem.Length - 1;
                LexemeForms(forms, stem, tail);
                LexemeForms(forms, stem + "e", tail);
                if (stem[last] == stem[last - 1])
                    LexemeForms(forms, stem.Substring(0, last), tail);
                if (stem[last] == 'i')
                    LexemeForms(forms, stem.Substring(0, last) + "y", tail);
            }

            var particle = LexemeRules.Particle.Match(body);
            var light = LexemeRules.Light.Match(body);
            string quantity = LexemeRules.Quantity.Match(body).Groups[1].Value;
            if (forms.Count == 0 && !particle.Success && !light.Success && quantity == "") return "";
            string word = "", end = "", pair = "";
            if (particle.Success)
            {
                word = particle.Groups[2].Value;
                pair = particle.Groups[1].Value + " " + particle.Groups[3].Value;
            }
            if (light.Success)
            {
                word = light.Groups[1].Value + light.Groups[4].Value;
                end = " " + light.Groups[1].Value + light.Groups[3].Value + " " +
                    light.Groups[2].Value + light.Groups[4].Value;
            }
            string match = "", witness = "", support = "";
            bool varied = false, joined = false;
            foreach (var entry in vocabulary)
            {
                string term = entry.alias;
                if (entry.role != Verb || term.Length == 0 || term[0] < 'a' || term[0] > 'z') continue;
                bool complete = forms.Contains(term) || quantity != "" &&
                    term.IndexOf(' ') == term.Length - quantity.Length - 1 &&
                    term.EndsWith(" " + quantity, StringComparison.Ordinal);
                if (complete)
                {
                    if (AmbiguousPhrase(term)) return "";
                    if (match != "" && match != entry.key) return "";
                    match = entry.key;
                }
                if (word == "") continue;
                if (term == pair || end != "" && term.EndsWith(end, StringComparison.Ordinal))
                {
                    if (witness != "" && witness != entry.key) return "";
                    witness = entry.key;
                }
                if (!(" " + term + " ").Contains(" " + word + " ")) continue;
                if (support != "" && support != entry.key) return "";
                support = entry.key;
                if (pair != "") joined = true;
                else if (!term.EndsWith(end, StringComparison.Ordinal)) varied = true;
            }
            if (witness == "" || support != witness || !(joined || varied)) return match;
            return match == "" || match == witness ? witness : "";
        }

    }
}
