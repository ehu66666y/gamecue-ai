using System;
using System.Collections.Generic;
using System.Linq;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // A phrasal verb may wrap a noun, e.g. “put the parcel down”.
        // Rejoin only a complete verb declared by the host. No regex is built
        // from the player's input, the object's name or the verb list.
        string Across(string line, Span noun, bool closed = false)
        {
            if (!S.PhraseJoinedObject.IsMatch(line)) return "";
            string left = line.Substring(0,noun.Position).TrimEnd();
            int at = left.LastIndexOf(' ');
            var article = left.Substring(at + 1);
            if (article == "the" || article == "a" || article == "my" || article == "that" ||
                article == "your" || article == "this")
                left = at < 0 ? "" : left.Substring(0, at);
            string right = line.Substring(noun.Position + 1).TrimStart();
            if (closed && right.StartsWith("one ",StringComparison.Ordinal)) right = right.Substring(4);
            string match = "";
            foreach (var entry in vocabulary)
            {
                if (entry.role != Verb) continue;
                string verb = entry.alias;
                for (int cut = verb.IndexOf(' '); cut > 0; cut = verb.IndexOf(' ', cut + 1))
                {
                    int tail = verb.Length - cut - 1;
                    if (cut > left.Length || tail > right.Length ||
                        (cut < left.Length && Word(left[left.Length-cut-1])) ||
                        (tail < right.Length && Word(right[tail])) ||
                        String.CompareOrdinal(left,left.Length-cut,verb,0,cut) != 0 ||
                        String.CompareOrdinal(right,0,verb,cut+1,tail) != 0) continue;
                    if (!S.PhraseLead.IsMatch(left.Substring(0,left.Length-cut))) continue;
                    if (closed && !S.ProofActionTail.IsMatch(right.Substring(tail))) continue;
                    if (match.Length > 0 && match != entry.key) return "";
                    match = entry.key;
                }
            }
            return match;
        }

        // If the live frame itself shows that a short alias is only the
        // beginning of a name, do not discard adjacent unknown qualifiers.
        static bool Fragment(Span member, string line, TurnContext frame)
        {
            if (!S.PhraseContinuation.IsMatch(line.Substring(member.Position+1))) return false;
            string prefix = member.Alias;
            bool Extends(string label)
            {
                string folded = Normalize(label);
                return folded.Length > prefix.Length && folded.StartsWith(prefix,StringComparison.Ordinal) &&
                    !(Word(prefix[prefix.Length-1]) && Word(folded[prefix.Length]));
            }
            foreach (var item in frame.Items)
                if (member.Ids.Contains(item.Id) && (Extends(item.Label) || item.Names.Any(Extends))) return true;
            return false;
        }

        // A relative comparison ("most centred") is a different question
        // from "under the crosshair". Require two permitted forward options
        // and a unique winner. Absolute gaze retains the original 0.9 cutoff.
        Result CompareFacing(TurnContext frame, long tick, string verb, Span category)
        {
            ObservedItem best = null;
            double top = 0, second = 0;
            foreach (var item in frame.Items)
            {
                if (item.Alignment <= 0 || !item.Verbs.Contains(verb) ||
                    (category != null && !category.Ids.Contains(item.Id))) continue;
                if (item.Alignment > top)
                {
                    second = top;
                    top = item.Alignment;
                    best = item;
                }
                else if (item.Alignment > second) second = item.Alignment;
            }
            if (best == null || second <= 0 || top-second <= 0.001) return Hold("ambiguous");
            var proof = live.Ask(best.Label,frame,tick,verb);
            if (proof.Route != "preview" || proof.Verb != verb || proof.TargetId != best.Id)
                return Hold("unconfirmed");
            return new Result(proof,"relative_alignment");
        }

        // A public noun can disappear from an explicitly retracted clause.
        // Only a complete, visible replacement after a single restart may
        // survive. Never strip a modifier from the final name or invent a verb.
        Result Restart(string text, TurnContext frame, long tick, string prior)
        {
            if (glossary == null) return null;
            var split = S.PhraseRestart.Match(text);
            if (!split.Success || split.NextMatch().Success ||
                S.PhraseQuoted.IsMatch(text) || S.PhraseAttribution.IsMatch(text) ||
                S.PhrasePauseNow.IsMatch(text) || S.Terminal.IsMatch(text) ||
                S.PhraseNegated.IsMatch(text)) return null;
            string earlier = text.Substring(0,split.Index);
            string final = text.Substring(split.Index + split.Length);
            if (earlier.Trim().Length == 0 || final.Trim().Length == 0 ||
                !glossary.Missing(earlier,frame) || glossary.Missing(final,frame)) return null;
            var chosen = Mark(final,frame);
            if (chosen.Collision || chosen.Names.Count != 1 ||
                !S.PhraseFinalNoun.IsMatch(chosen.Line)) return null;
            var before = Mark(earlier,frame);
            if (before.Verbs.Count != 1 || before.Actions.Count != 1 ||
                (!S.PhraseDirectVerb.IsMatch(before.Line) && !S.PhraseFreshClause.IsMatch(before.Line)) ||
                S.Query.IsMatch(before.Line) || S.NonDirective.IsMatch(before.Line) ||
                S.PhraseFinished.IsMatch(before.Line)) return null;
            string action = before.Verbs.First();
            if (action == "" || prior != "" && prior != action) return null;
            var noun = chosen.Names[0];
            var receipt = live.Ask(noun.Alias,frame,tick,action);
            if (receipt.Route != "preview" || receipt.Verb != action || !noun.Ids.Contains(receipt.TargetId))
                return Hold("unconfirmed");
            return new Result(receipt,"restarted");
        }

        // Return null to let the original reader decide. Never create a receipt
        // here. A revised interpretation has to survive a fresh scoped read and
        // the enclosing public-vocabulary check before it can be displayed.
        static readonly Dictionary<long,long> PhraseAnchors = new Dictionary<long,long>
        {
            { 34L, 524288L },
            { 39L, 524288L },
            { 8220L, 524288L },
            { 8221L, 524288L },
            { 12300L, 524288L },
            { 12301L, 524288L },
            { 12302L, 524288L },
            { 12303L, 524288L },
            { 19981L, 8388608L },
            { 19996L, 1024L },
            { 20013L, 144L },
            { 20037L, 4194304L },
            { 20040L, 8388608L },
            { 20102L, 2048L },
            { 20182L, 17301504L },
            { 20551L, 524290L },
            { 20570L, 131072L },
            { 20572L, 131072L },
            { 20877L, 147456L },
            { 20934L, 16L },
            { 20960L, 4196352L },
            { 20998L, 4194304L },
            { 21018L, 2048L },
            { 21035L, 16384L },
            { 21069L, 8389632L },
            { 21271L, 1024L },
            { 21335L, 1024L },
            { 21453L, 512L },
            { 21491L, 33653760L },
            { 21518L, 8389632L },
            { 21527L, 8388608L },
            { 21542L, 8388608L },
            { 21543L, 1048576L },
            { 21548L, 64L },
            { 21591L, 1048576L },
            { 21608L, 20971520L },
            { 21644L, 32768L },
            { 21681L, 1052672L },
            { 21710L, 512L },
            { 21734L, 512L },
            { 21834L, 512L },
            { 22114L, 512L },
            { 22238L, 16777216L },
            { 22810L, 4194304L },
            { 22823L, 1024L },
            { 22825L, 4194304L },
            { 22905L, 17301504L },
            { 23567L, 1024L },
            { 24038L, 33620992L },
            { 24110L, 1052672L },
            { 24180L, 4194304L },
            { 24471L, 8388608L },
            { 25110L, 32768L },
            { 25163L, 33554432L },
            { 25343L, 131072L },
            { 25351L, 262144L },
            { 25442L, 512L },
            { 25764L, 134365184L },
            { 25913L, 513L },
            { 26032L, 1024L },
            { 26041L, 4L },
            { 26087L, 1024L },
            { 26102L, 4194304L },
            { 26368L, 33619968L },
            { 26376L, 4194304L },
            { 27425L, 16777216L },
            { 27491L, 16L },
            { 27599L, 8388610L },
            { 27973L, 1024L },
            { 28145L, 1024L },
            { 28784L, 1024L },
            { 29468L, 256L },
            { 29997L, 16384L },
            { 30333L, 1024L },
            { 30452L, 16L },
            { 30495L, 2097152L },
            { 30596L, 33554448L },
            { 31163L, 33619968L },
            { 31186L, 4194304L },
            { 32043L, 1024L },
            { 32418L, 1024L },
            { 32511L, 1024L },
            { 34013L, 1024L },
            { 35199L, 1024L },
            { 35201L, 8388608L },
            { 35828L, 64L },
            { 35831L, 1052672L },
            { 36148L, 33554432L },
            { 36807L, 2048L },
            { 36828L, 65536L },
            { 37027L, 262144L },
            { 37329L, 1024L },
            { 38134L, 1024L },
            { 38169L, 512L },
            { 38382L, 64L },
            { 38388L, 128L },
            { 38590L, 2048L },
            { 38752L, 33554432L },
            { 38754L, 4L },
            { 40644L, 1024L },
            { 40657L, 1024L },
            { 57345L, 32L },
            { 6422649L, 33562624L },
            { 6553711L, 8388608L },
            { 6881382L, 8388608L },
            { 6881395L, 8390656L },
            { 7209071L, 16385L },
            { 7274610L, 256L },
            { 1308642827L, 1048576L },
            { 1308646298L, 8388608L },
            { 1308647307L, 8388608L },
            { 1308648820L, 16777216L },
            { 1308648934L, 8388608L },
            { 1308659063L, 256L },
            { 1309304249L, 4L },
            { 1309305633L, 4194304L },
            { 1309316962L, 8192L },
            { 1309369785L, 8192L },
            { 1309495750L, 16384L },
            { 1309498361L, 513L },
            { 1309499333L, 16384L },
            { 1309499635L, 16384L },
            { 1309500975L, 1L },
            { 1309504808L, 16384L },
            { 1309510017L, 16384L },
            { 1311002154L, 256L },
            { 1311401736L, 16777216L },
            { 1311610356L, 128L },
            { 1312445797L, 8388608L },
            { 1313559566L, 8388608L },
            { 1314884536L, 256L },
            { 1317424922L, 8388608L },
            { 1317426199L, 8390656L },
            { 1317432481L, 8390656L },
            { 1320836022L, 16777216L },
            { 1321883945L, 2097152L },
            { 1323651661L, 16777216L },
            { 1323652110L, 8388608L },
            { 1331453599L, 134217728L },
            { 1331717989L, 4096L },
            { 1334531045L, 524288L },
            { 1346853250L, 8388608L },
            { 1348226895L, 67108864L },
            { 1348231755L, 67108864L },
            { 1348234082L, 67108864L },
            { 1363693069L, 134234112L },
            { 1369012032L, 524288L },
            { 1371956767L, 33554432L },
            { 1373654570L, 2048L },
            { 1373661985L, 8390656L },
            { 1373663417L, 2097152L },
            { 1373665746L, 2048L },
            { 1377456666L, 4196352L },
            { 1377460813L, 23332864L },
            { 1378569862L, 131072L },
            { 1378569914L, 16777216L },
            { 1378570637L, 16384L },
            { 1378570920L, 67239936L },
            { 1378586633L, 1L },
            { 1380816738L, 8196L },
            { 1387502206L, 1048576L },
            { 1396331051L, 8388608L },
            { 1397381417L, 16777216L },
            { 1402951392L, 8388608L },
            { 1402955621L, 18876416L },
            { 1404788340L, 16777216L },
            { 1406561672L, 134365184L },
            { 1407421423L, 1L },
            { 1407934993L, 64L },
            { 1408205053L, 256L },
            { 1408273357L, 524288L },
            { 1408454567L, 8196L },
            { 1408470969L, 8192L },
            { 1410230172L, 8388608L },
            { 1410242402L, 8196L },
            { 1412204993L, 16777216L },
            { 1412205556L, 18874432L },
            { 1416124148L, 4L },
            { 1424641578L, 256L },
            { 1424658892L, 2097152L },
            { 1459513351L, 4196352L },
            { 1494061040L, 524288L },
            { 1494896197L, 12584960L },
            { 1494899729L, 10487808L },
            { 1494914431L, 2048L },
            { 1495751606L, 16777216L },
            { 1496419621L, 2048L },
            { 1501384261L, 16777216L },
            { 1501384911L, 2097408L },
            { 1501385751L, 1048576L },
            { 1501387012L, 8388608L },
            { 1501718428L, 8912898L },
            { 1535929301L, 2048L },
            { 1543083874L, 8192L },
            { 1548045869L, 128L },
            { 1575374759L, 8196L },
            { 1575375859L, 8192L },
            { 1575391161L, 8192L },
            { 1576173263L, 4196352L },
            { 1586793445L, 8389120L },
            { 1586843147L, 8196L },
            { 1594135833L, 1L },
            { 1595233271L, 524288L },
            { 1601262797L, 8388608L },
            { 1606785147L, 8388610L },
            { 1626568324L, 16777216L },
            { 1626573737L, 64L },
            { 1626573812L, 1L },
            { 1629456841L, 2097152L },
            { 1645236895L, 2048L },
            { 1645301530L, 524288L },
            { 1645302088L, 524288L },
            { 1645302298L, 4194304L },
            { 1645307749L, 524288L },
            { 1645317077L, 524288L },
            { 1645641733L, 256L },
            { 1649108794L, 2097152L },
            { 1649119161L, 33554432L },
            { 1649236985L, 513L },
            { 1649239599L, 512L },
            { 1649626959L, 201457664L },
            { 1658610264L, 1052672L },
            { 1661572270L, 4196352L },
            { 1663596352L, 33554432L },
            { 1667386922L, 1L },
            { 1667392016L, 1L },
            { 1668189172L, 16777216L },
            { 1671794641L, 128L },
            { 1674606906L, 4196352L },
            { 1679725849L, 512L },
            { 1698059998L, 134217728L },
            { 1698073913L, 4196352L },
            { 1700356625L, 524288L },
            { 1702126964L, 16777216L },
            { 1707184057L, 50339844L },
            { 1709531095L, 4196352L },
            { 1709792305L, 4196352L },
            { 1710641177L, 8388610L },
            { 1712216361L, 2097152L },
            { 1713920297L, 23070720L },
            { 1713923674L, 16777216L },
            { 1719816284L, 67108864L },
            { 1719828243L, 16384L },
            { 1727294307L, 513L },
            { 1727954639L, 16777216L },
            { 1728012817L, 1052672L },
            { 1728663226L, 16777280L },
            { 1728665882L, 16777216L },
            { 1730963301L, 1L },
            { 1745313751L, 4196352L },
            { 1801670189L, 16L },
            { 1801671090L, 16L },
            { 1801680651L, 16L },
            { 1891202692L, 16777216L },
            { 1924554753L, 4196352L },
            { 1967953762L, 4196352L },
            { 1988399267L, 262144L },
            { 1995405120L, 16L },
            { 1997247769L, 1L },
            { 2000704610L, 2048L },
            { 2011533395L, 8388608L },
            { 2064739195L, 2097152L },
            { 2068413257L, 131072L },
            { 2073513606L, 134365185L },
            { 2099746656L, 33554432L },
            { 2128175633L, 1052672L },
            { 2147575679L, 16777216L },
            { 2160874510L, 8192L },
            { 2165984779L, 33554432L },
            { 2192674105L, 4196352L },
            { 2212254549L, 4196352L },
            { 2286703639L, 1048576L },
            { 2306952776L, 256L },
            { 2306958895L, 8912898L },
            { 2306963076L, 16777216L },
            { 2306966193L, 8388608L },
            { 2306970801L, 4196352L },
            { 2311487167L, 33554448L },
            { 2311675799L, 2097152L },
            { 2342819097L, 1L },
            { 2343128928L, 1048576L },
            { 2343133713L, 64L },
            { 2343591765L, 4196352L },
            { 2343591831L, 8388608L },
            { 2343728772L, 16777216L },
            { 2346027989L, 1048576L },
            { 2348059009L, 64L },
            { 2348060615L, 524288L },
            { 2348061977L, 1L },
            { 2348258798L, 8388608L },
            { 2348911529L, 64L },
            { 2369025856L, 33554432L },
            { 2380223053L, 33554432L },
            { 2393597377L, 33554432L },
            { 2393608121L, 33554432L },
            { 2406241354L, 64L },
            { 2406256624L, 524288L },
            { 2411286026L, 33562628L },
            { 2412203654L, 25167872L },
            { 2412205079L, 8388608L },
            { 2412211361L, 8388608L },
            { 2413323823L, 33537L },
            { 2413330685L, 2048L },
            { 2413518502L, 4196352L },
            { 2416530666L, 256L },
            { 2416547961L, 4196352L },
            { 2432524183L, 8388608L },
            { 2432534913L, 256L },
            { 2446088500L, 4L },
            { 2501463686L, 1L },
            { 2521075665L, 8196L },
            { 2526304449L, 16785412L },
            { 2533394817L, 8388608L },
            { 2539687889L, 33554432L },
            { 2539808541L, 16L },
            { 2663084262L, 1052672L },
            { 3758263284L, 524288L },
            { 137445310573L, 64L },
            { 137445441637L, 128L },
            { 137446228070L, 262148L },
            { 416618250341L, 64L },
            { 416618315881L, 33554448L },
            { 416618381427L, 524288L },
            { 416618512500L, 8388608L },
            { 416618578031L, 16779264L },
            { 416618643557L, 1060880L },
            { 416618709095L, 33554432L },
            { 416618709101L, 16777232L },
            { 416618905707L, 25165824L },
            { 416618905711L, 16384L },
            { 416618905714L, 2048L },
            { 416618905716L, 67108864L },
            { 416618905719L, 8388608L },
            { 416619036711L, 2304L },
            { 416619036769L, 2048L },
            { 416619036772L, 256L },
            { 416619036779L, 134217728L },
            { 416619036789L, 64L },
            { 416619298917L, 8390656L },
            { 416619298919L, 1024L },
            { 416619429992L, 8705L },
            { 416619757683L, 526336L },
            { 420913152100L, 1L },
            { 420913414246L, 8388608L },
            { 420913414248L, 73732L },
            { 420913676391L, 1024L },
            { 420913872993L, 1024L },
            { 420913873013L, 1024L },
            { 420914069618L, 201457664L },
            { 420914069620L, 256L },
            { 420914069622L, 8192L },
            { 420914462836L, 256L },
            { 425208119404L, 134348800L },
            { 425208119413L, 8388608L },
            { 425208381548L, 201474048L },
            { 425208381550L, 33554576L },
            { 425208774767L, 16777216L },
            { 425208840303L, 33554432L },
            { 425209036917L, 1048576L },
            { 425209233505L, 134349313L },
            { 429498826850L, 64L },
            { 429498826852L, 134217728L },
            { 429498826863L, 134234112L },
            { 429498826871L, 1052672L },
            { 429503086706L, 1024L },
            { 429503348833L, 33554432L },
            { 429503348838L, 1L },
            { 429503610979L, 4196352L },
            { 429503610980L, 10487808L },
            { 429504004197L, 27265024L },
            { 429504004206L, 134217728L },
            { 433793794159L, 262144L },
            { 433793794169L, 2097152L },
            { 433798054003L, 1048576L },
            { 433798054006L, 131072L },
            { 433798316142L, 64L },
            { 433798578292L, 262400L },
            { 433798774895L, 8192L },
            { 433798840425L, 16777216L },
            { 433798905957L, 8388608L },
            { 433798905973L, 4196352L },
            { 433799037029L, 64L },
            { 433799168100L, 16779264L },
            { 433799168109L, 67239936L },
            { 433799168121L, 2L },
            { 433799233641L, 33562628L },
            { 433799299111L, 1052672L },
            { 433799299177L, 33554448L },
            { 433799299188L, 64L },
            { 433799299191L, 256L },
            { 433799561315L, 256L },
            { 433799561328L, 524288L },
            { 433799692389L, 67108864L },
            { 438088761453L, 65536L },
            { 438088761455L, 134217728L },
            { 438088761459L, 16L },
            { 438088761462L, 16L },
            { 438088761465L, 1048578L },
            { 438093021298L, 65536L },
            { 438093545586L, 512L },
            { 438094266477L, 33554432L },
            { 438094332018L, 33619968L },
            { 442383728751L, 1L },
            { 442388250656L, 1L },
            { 442388250724L, 134234112L },
            { 442388840559L, 134217728L },
            { 442388906092L, 1024L },
            { 442388906100L, 2048L },
            { 442389102693L, 1024L },
            { 446682955876L, 10487808L },
            { 446682955888L, 8388608L },
            { 446682955891L, 8390656L },
            { 446682955894L, 8390656L },
            { 446683218030L, 27787266L },
            { 446683218035L, 32768L },
            { 446683218038L, 262144L },
            { 446683480172L, 8388608L },
            { 446683480174L, 262144L },
            { 446683480179L, 2097152L },
            { 446683480180L, 1024L },
            { 446683873312L, 2097152L },
            { 446683873395L, 8388864L },
            { 446683873397L, 16897L },
            { 446683873399L, 27787266L },
            { 446684201069L, 33619968L },
            { 446684201075L, 16L },
            { 450973663335L, 1048576L },
            { 450973663336L, 2097152L },
            { 450973663338L, 2097152L },
            { 450973663344L, 65L },
            { 450973663346L, 16777216L },
            { 450978054248L, 256L },
            { 450978054255L, 4196352L },
            { 450978185316L, 2048L },
            { 450978250784L, 524288L },
            { 450978316398L, 64L },
            { 450978644086L, 1024L },
            { 459568382064L, 16384L },
            { 463858565241L, 1048576L },
            { 463862825075L, 16779264L },
            { 463863021678L, 2048L },
            { 463863087206L, 33653760L },
            { 463863349351L, 1024L },
            { 463863545967L, 8388608L },
            { 463863742567L, 4196416L },
            { 468157792359L, 524288L },
            { 468157792363L, 8389121L },
            { 468157792364L, 1024L },
            { 468157792377L, 1048832L },
            { 468158054497L, 8389185L },
            { 468158054498L, 16777216L },
            { 468158054511L, 16777216L },
            { 468158709878L, 67108864L },
            { 468159103091L, 8388608L },
            { 468159365152L, 2097152L },
            { 468159365235L, 2048L },
            { 472448499831L, 1052672L },
            { 472448499833L, 1048576L },
            { 472452759656L, 512L },
            { 472452956257L, 8388608L },
            { 472452956261L, 8196L },
            { 472453021793L, 33628164L },
            { 472453021795L, 8388608L },
            { 472453021814L, 201474048L },
            { 472453021815L, 1024L },
            { 472453283955L, 2048L },
            { 472453414944L, 2097152L },
            { 472453415017L, 8388608L },
            { 472453677168L, 512L },
            { 472453677170L, 8388608L },
            { 472453677172L, 16640L },
            { 472453939316L, 513L },
            { 472454004841L, 524352L },
            { 472454332514L, 2097152L },
            { 472454332527L, 2097152L },
            { 476743467116L, 16384L },
            { 476743467118L, 134365184L },
            { 476748382313L, 33554448L },
            { 476748382323L, 2097152L },
            { 476748447844L, 67240960L },
            { 476748513389L, 524288L },
            { 476748578855L, 134365184L },
            { 476748578915L, 8388610L },
            { 476748578932L, 8212L },
            { 476748710004L, 4196352L },
            { 476748841067L, 8388608L },
            { 476748972133L, 64L },
            { 476748972137L, 64L },
            { 476749037600L, 8392704L },
            { 481038434415L, 8196L },
            { 481042694261L, 67125248L },
            { 481043415155L, 1048576L },
            { 481043611753L, 16L },
            { 485338972271L, 64L },
            { 489628369005L, 1048576L },
            { 489632825459L, 524288L },
            { 489632890919L, 2097152L },
            { 489632890977L, 524288L },
            { 489632890980L, 1024L },
            { 489632890994L, 65536L },
            { 489633022053L, 147456L },
            { 489633153127L, 41944064L },
            { 489633153135L, 8388608L },
            { 489633349737L, 2048L },
            { 489633546343L, 4196352L },
            { 489633546356L, 524288L },
            { 489633742949L, 1L },
            { 489633808495L, 33554432L },
            { 489633874024L, 33554432L },
            { 489633939555L, 64L },
            { 489633939557L, 8388608L },
            { 493923336297L, 2L },
            { 493923336302L, 134217728L },
            { 493923336308L, 2097154L },
            { 493927596134L, 8388608L },
            { 493927596135L, 64L },
            { 493927596137L, 524289L },
            { 493927596141L, 262144L },
            { 493927596151L, 16779264L },
            { 493927596153L, 64L },
            { 493927858208L, 4096L },
            { 493927858276L, 16779264L },
            { 493927858290L, 65536L },
            { 493927858291L, 33619968L },
            { 493928054881L, 1048576L },
            { 493928054895L, 8388608L },
            { 493928120418L, 8388608L },
            { 493928120420L, 65536L },
            { 493928251493L, 17301504L },
            { 493928513650L, 513L },
            { 493928775784L, 33554448L },
            { 493928841321L, 8388608L },
            { 493928906864L, 524288L },
            { 493928906866L, 256L },
            { 498218303599L, 262144L },
            { 498218303605L, 1048576L },
            { 498222563435L, 8388608L },
            { 498222825592L, 64L },
            { 498223480940L, 16777280L },
            { 498223480943L, 2048L },
            { 498223480944L, 209862656L },
            { 498223808623L, 4196352L },
            { 498223874145L, 513L },
            { 498223874163L, 4196352L },
            { 498223874164L, 64L },
            { 502513270883L, 1048576L },
            { 502513270888L, 2L },
            { 502513270891L, 8388608L },
            { 502513270893L, 1048576L },
            { 502513270894L, 2L },
            { 502513270900L, 1052672L },
            { 502518055026L, 8388608L },
            { 511103205473L, 1048576L },
            { 511107465321L, 147457L },
            { 511107465331L, 8390656L },
            { 511107465332L, 16779264L },
            { 511107727468L, 1048576L },
            { 511107727474L, 8390656L },
            { 511107924065L, 27787266L },
            { 511107924069L, 8388608L },
            { 511107924079L, 8912896L },
            { 511107924089L, 27787264L },
            { 511107989612L, 8388608L },
            { 511108382830L, 27262976L },
            { 511108382834L, 524288L },
            { 511108382837L, 9437184L },
            { 511108579439L, 513L },
            { 515403677728L, 33562628L },
            { 519697662060L, 1024L },
            { 519697662068L, 131072L },
            { 85806653994628L, 262144L },
            { 85807396442521L, 524288L },
            { 85819587388975L, 256L },
            { 85819707117190L, 134348800L },
            { 85819707118248L, 131072L },
            { 85819762039706L, 256L },
            { 85819905627210L, 8388608L },
            { 85820048494214L, 134348800L },
            { 86012336295496L, 27265024L },
            { 86974397239066L, 8390656L },
            { 86974493979935L, 2L },
            { 87276083508868L, 524288L },
            { 88357376583525L, 201326592L },
            { 89370988990554L, 134217728L },
            { 89371058066088L, 201326592L },
            { 90024311874125L, 2L },
            { 90346231189126L, 131072L },
            { 90346288023628L, 134217728L },
            { 90346328248156L, 67108864L },
            { 90346766171885L, 134217728L },
            { 90367698757167L, 2L },
            { 90367913643578L, 134217728L },
            { 92159078272967L, 16777216L },
            { 92180425761997L, 67108864L },
            { 92287285941271L, 1048576L },
            { 92679149543953L, 524288L },
            { 95512979329421L, 131072L },
            { 97970712176118L, 8388608L },
            { 97970712180356L, 8388608L },
            { 98394715281789L, 3145728L },
            { 101126376945284L, 33554432L },
            { 101366902067161L, 134217728L },
            { 103296090998955L, 4194304L },
            { 103992095237679L, 1L },
            { 104811732233377L, 134217728L },
            { 105614559170182L, 2097152L },
            { 105614559172318L, 8388608L },
            { 106598102830455L, 256L },
            { 107826463271713L, 2048L },
            { 107826478075674L, 524288L },
            { 107826525919495L, 524288L },
            { 107826803604375L, 524288L },
            { 107826868358132L, 512L },
            { 107827142353167L, 1L },
            { 107827502020228L, 1L },
            { 108109933210580L, 524288L },
            { 108883749793903L, 4196352L },
            { 109747038227444L, 524288L },
            { 110658037245133L, 67108864L },
            { 112035829879244L, 524288L },
            { 112353358997039L, 10485760L },
            { 112353370721864L, 8388608L },
            { 112418507869754L, 4194304L },
            { 113684798000651L, 1048576L },
            { 118074326738361L, 33554432L },
            { 118074489009984L, 33554432L },
            { 130891501758309L, 2097152L },
            { 131118750011555L, 33554432L },
            { 135554771471883L, 131072L },
            { 135554771483465L, 16384L },
            { 141825424589053L, 1048576L },
            { 151485942746669L, 16L },
            { 153589634257943L, 524288L },
            { 153881397776838L, 256L },
            { 159031084540147L, 64L },
            { 166448705664644L, 16L },
        };

        // A mask only skips impossible searches. Search the original expression on a hit.
        static long PhraseCandidates(string line)
        {
            long window = 0, bits = 268435464L;
            foreach (char unit in line)
            {
                if (Char.IsSurrogate(unit)) return -1;
                window = ((window & 0xffffffffL) << 16) | (long)(uint)unit;
                if (PhraseAnchors.TryGetValue(unit, out long a)) bits |= a;
                if (PhraseAnchors.TryGetValue(window & 0xffffffffL, out long b)) bits |= b;
                if (PhraseAnchors.TryGetValue(window, out long c)) bits |= c;
            }
            return bits;
        }

        Result Compose(ScopedTurn first, Utterance u, TurnContext frame, long tick, string prior,
            double p, double c)
        {
            string line = u.Line;
            long mask = PhraseCandidates(line);
            int n = u.Names.Count, a = u.Actions.Count;
            bool request = ((mask & 1048576L) != 0 && S.PhraseRequest.IsMatch(line));
            bool fresh = a > 0 && ((mask & 4096L) != 0 && S.PhraseFreshClause.IsMatch(line));
            bool pause = ((mask & 131072L) != 0 && S.PhrasePauseNow.IsMatch(line));

            if (((mask & 524288L) != 0 && S.PhraseQuoted.IsMatch(line))) return null;
            if (pause || ((mask & 67108864L) != 0 && S.Stop.IsMatch(line)) || ((mask & 134217728L) != 0 && S.Terminal.IsMatch(line))) return null;
            if (n == 1 && glossary == null && Fragment(u.Names[0],line,frame)) return Hold("partial_name");
            if (n != 0 && ((mask & 8192L) != 0 && S.PhraseLandmark.IsMatch(line))) return Hold("outside");
            if (n == 0 && ((mask & 32768L) != 0 && S.PhraseOpposed.IsMatch(line))) return Hold("axes");
            if (((mask & 64L) != 0 && S.PhraseAttribution.IsMatch(line))) return Hold("mention","none");
            if (!fresh && !request && a > 0 && n <= 1 && ((mask & 4194304L) != 0 && S.PhraseStatus.IsMatch(line)))
                return Hold("observed","none");
            if (n == 0 && prior != "" && !request && p < -1 && c < -1 &&
                ((mask & 2097152L) != 0 && S.PhraseSmallTalk.IsMatch(line)) && !((mask & 33554432L) != 0 && S.Spatial.IsMatch(line)) && !((mask & 262144L) != 0 && S.PhrasePointing.IsMatch(line)) &&
                !((mask & 16384L) != 0 && S.PhraseNegated.IsMatch(line))) return Hold("conversation","none");
            if (u.Verbs.Count > 1 ||
                first.Reason == "verb_collision" || first.Reason == "unavailable" ||
                first.Reason == "missing_axis" || first.Reason == "undecided") return null;

            if ((!fresh && ((mask & 2048L) != 0 && S.PhraseFinished.IsMatch(line))) || S.NonDirective.IsMatch(line) ||
                ((mask & 4L) != 0 && S.LookElsewhere.IsMatch(line))) return null;
            string action = a > 0 ? u.Verbs.First() : prior;
            if (n == 1 && a == 0 && !u.Collision)
            {
                string joined = Across(line,u.Names[0]);
                if (joined != "")
                {
                    if (prior != "" && prior != joined) return Hold("different_action");
                    action = joined;
                    a = 1;
                    request = true;
                }
            }
            if (action == "" || prior != "" && action != prior || ((mask & 16384L) != 0 && S.PhraseNegated.IsMatch(line))) return null;

            // A line-of-sight choice uses the host-provided alignment. A short
            // category name cannot silently pull the choice outside that set.
            if (u.Targets.Count == 0 && n <= 1 && ((mask & 16L) != 0 && S.PhraseAhead.IsMatch(line)))
            {
                if (!request && ((mask & 8388608L) != 0 && S.Query.IsMatch(line))) return null;
                if (((mask & 65536L) != 0 && S.PhraseOtherAxis.IsMatch(line))) return Hold("axes");
                if (((mask & 128L) != 0 && S.PhraseComparative.IsMatch(line))) return CompareFacing(frame,tick,action,n == 0 ? null : u.Names[0]);
                if (first.Route == "preview" && first.Reason == "gaze" && first.Verb == action &&
                    (n == 0 || u.Names[0].Ids.Contains(first.TargetId))) return new Result(first);
                var seen = live.Ask(Queries[6],frame,tick,action);
                if (seen.Route != "preview" || seen.Verb != action || seen.Reason != "gaze" ||
                    (n == 1 && !u.Names[0].Ids.Contains(seen.TargetId))) return Hold("unconfirmed");
                return new Result(seen,"alignment");
            }
            if (n == 0 || n > 2 || u.Collision || ((mask & 256L) != 0 && S.PhraseConflict.IsMatch(line)) ||
                ((mask & 1024L) != 0 && S.PhraseDanglingNoun.IsMatch(line))) return null;

            var member = u.Names[n-1];
            string left = line.Substring(0,member.Position).TrimEnd();
            if (S.Prefix.IsMatch(left) || n == 1 && !S.Boundary.IsMatch(left) &&
                !S.PhraseTopic.IsMatch(left) && u.Actions.Count == a) return null;
            string target = member.Ids.First();
            bool replacement = n == 2 && u.Targets.Count == 2 && ((mask & 512L) != 0 && S.PhraseCorrection.IsMatch(line)) &&
                p > 0.6 && c > 0;
            if (n == 2 && !replacement) return null;
            if (first.Route == "preview" && (first.Verb != action || first.TargetId != target))
                return replacement ? Hold("check_repair") : null;
            if (S.MissingTail.IsMatch(line.Substring(member.Position + 1))) return null;

            if (!replacement)
            {
                if (((mask & 1L) != 0 && S.Correction.IsMatch(line)) || ((mask & 2L) != 0 && S.Hypothetical.IsMatch(line)) ||
                    S.Tripwire.IsMatch(line)) return null;
                // An offer supplies a missing verb, not permission. Read a fully
                // stated action without that cue if the two votes were weak.
                if (prior != "" && u.Actions.Count > 0 && (p <= 1 || c <= 0) && request)
                {
                    var independent = head.Scores(line,false);
                    p = independent[0] - Other(independent,0);
                    c = independent[5] - Other(independent,5);
                    if (p <= 0 || c <= 0) return null;
                }
                bool stated = a > 0 && (fresh || request || p > 2 && c > 1);
                bool answer = prior != "" && ((mask & 32L) != 0 && S.PhraseAnswer.IsMatch(line)) && p > 0 && c > -0.5;
                if (!stated && !answer) return null;
                if (a > 0 && !request && !fresh && (((mask & 8388608L) != 0 && S.Query.IsMatch(line)) ||
                    ((mask & 16777216L) != 0 && S.Report.IsMatch(line)) || S.NonDirective.IsMatch(line))) return null;
                if (glossary == null && first.Route != "preview") return null;
            }
            if (first.Route == "preview") return new Result(first);
            var ticket = live.Ask(member.Alias,frame,tick,action);
            if (ticket.Route != "preview" || ticket.Verb != action || ticket.TargetId != target)
                return Hold("unconfirmed");
            return new Result(ticket,replacement ? "replaced" : "composed");
        }
    }
}
