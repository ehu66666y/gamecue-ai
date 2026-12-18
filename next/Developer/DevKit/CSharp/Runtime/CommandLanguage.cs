using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace LSM.GameAI
{
    /// <summary>
    /// Pure suggestion for a host-defined scene. Supply the current permitted
    /// objects on every call. Use LiveCommands to bind a suggestion to a receipt.
    /// No world IDs, labels or thresholds are learned from a test scene.
    /// </summary>
    public sealed class CommandLanguage
    {
        const char Verb = '\ue000', Noun = '\ue001', Address = '\ue002';
        readonly HashSet<string> actions = new HashSet<string>(StringComparer.Ordinal);
        readonly bool strictReference;
        readonly List<(string Alias, char Kind, string Id)> vocabulary =
            new List<(string, char, string)>();

        // BEGIN command_grammar.py
        internal static bool IsLiteralStop(string text) => text.Length <= 64 && Patterns[0][0].IsMatch(text);
        static readonly LiteralGuard[][] Patterns =
        {
            new LiteralGuard[] { // halt
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:please|hey)[, ]+)?(?:(?=[acfhnpsuw不住停先别取打撤等算都])(?:stop|stop it|cancel|abort|hold on|never mind|nevermind|pause|halt|freeze|wait|stop now|undo|cancel that|forget it|no thanks|hold it|nope|not now|nvm|停|停止|停一下|停下|停手|取消|撤回|撤销|等会|等等|等一下|算了|不要了|不必了|不用了|先别|算啦|住手|打住|别动|别碰|先别动|都别动|先停))[ ,.!]*(?:(?=[p了吧啊啦])(?:please|吧|啦|了|啊))?[ ,.!]*\\Z", 40, "abort|cancel|forget it|freeze|halt|hold it|hold on|never mind|nevermind|no thanks|nope|not now|nvm|pause|stop|undo|wait|不必了|不用了|不要了|住手|停|先别|别动|别碰|取消|打住|撤回|撤销|等一下|等会|等等|算了|算啦"),
            },
            new LiteralGuard[] { // report
                new LiteralGuard("(?<![a-z])(?:(?=[abcehijklmnopqrstuwy])(?:if|unless|suppose|supposing|imagine|hypothetical(?:ly)?|in case|would happen|pretend|remember|recall|probably|used to|once upon|last (?:time|night|week)|yesterday|earlier|before|ago|tomorrow|tonight|later|eventually|someday|next (?:time|week)|after(?! all)|when(?! you (?:get a|have a|can))|once we|as soon as|in a (?:minute|while)|said|says?|asked|asking|told|shouted|yelled|wrote|written|heard|saw|reckons?|requested|suggests?|suggested|quote|repeat|read(?:s)?|example|tutorial|command|instructions?|orders|word(?:s|ing)?|phrase|line|means(?! to)|text|joking|kidding|story|(?:he|she|they|) (?:(?=[cdhimsw])(?:will|wants?|can|could|should|might|would|had|did|is|was))|i (?:(?=[cdgmstuw])(?:did|was|might|could|should|usually|think(?! i(?:'ll| will) (?:go|take|pick|choose))|wonder|guess|will(?! take| choose| go with)))|i'll(?! (?:take|choose|go (?:with|for)))|you (?:were|had|did|used to)|we (?:(?=[cdhmsuw])(?:can|could|should|might|will|would|had|did|used))))\\b", 40, "\u0002after\u0003|\u0002ago\u0003|\u0002as soon as\u0003|\u0002asked\u0003|\u0002asking\u0003|\u0002before\u0003|\u0002command\u0003|\u0002earlier\u0003|\u0002eventually\u0003|\u0002example\u0003|\u0002he can\u0003|\u0002he could\u0003|\u0002he did\u0003|\u0002he had\u0003|\u0002he is\u0003|\u0002he might\u0003|\u0002he should\u0003|\u0002he want\u0003|\u0002he wants\u0003|\u0002he was\u0003|\u0002he will\u0003|\u0002he would\u0003|\u0002heard\u0003|\u0002hypothetical|\u0002i could\u0003|\u0002i did\u0003|\u0002i guess\u0003|\u0002i might\u0003|\u0002i should\u0003|\u0002i think\u0003|\u0002i usually\u0003|\u0002i was\u0003|\u0002i will\u0003|\u0002i wonder\u0003|\u0002i'll\u0003|\u0002if\u0003|\u0002imagine\u0003|\u0002in a minute\u0003|\u0002in a while\u0003|\u0002in case\u0003|\u0002instruction|\u0002joking\u0003|\u0002kidding\u0003|\u0002last |\u0002later\u0003|\u0002line\u0003|\u0002means\u0003|\u0002next |\u0002once upon\u0003|\u0002once we\u0003|\u0002orders\u0003|\u0002phrase\u0003|\u0002pretend\u0003|\u0002probably\u0003|\u0002quote\u0003|\u0002read\u0003|\u0002reads\u0003|\u0002recall\u0003|\u0002reckon|\u0002remember\u0003|\u0002repeat\u0003|\u0002requested\u0003|\u0002said\u0003|\u0002saw\u0003|\u0002say\u0003|\u0002says\u0003|\u0002she can\u0003|\u0002she could\u0003|\u0002she did\u0003|\u0002she had\u0003|\u0002she is\u0003|\u0002she might\u0003|\u0002she should\u0003|\u0002she want\u0003|\u0002she wants\u0003|\u0002she was\u0003|\u0002she will\u0003|\u0002she would\u0003|\u0002shouted\u0003|\u0002someday\u0003|\u0002story\u0003|\u0002suggest|\u0002suppose\u0003|\u0002supposing\u0003|\u0002text\u0003|\u0002they can\u0003|\u0002they could\u0003|\u0002they did\u0003|\u0002they had\u0003|\u0002they is\u0003|\u0002they might\u0003|\u0002they should\u0003|\u0002they want\u0003|\u0002they wants\u0003|\u0002they was\u0003|\u0002they will\u0003|\u0002they would\u0003|\u0002told\u0003|\u0002tomorrow\u0003|\u0002tonight\u0003|\u0002tutorial\u0003|\u0002unless\u0003|\u0002used to\u0003|\u0002we can\u0003|\u0002we could\u0003|\u0002we did\u0003|\u0002we had\u0003|\u0002we might\u0003|\u0002we should\u0003|\u0002we used\u0003|\u0002we will\u0003|\u0002we would\u0003|\u0002when\u0003|\u0002word|\u0002would happen\u0003|\u0002written\u0003|\u0002wrote\u0003|\u0002yelled\u0003|\u0002yesterday\u0003|\u0002you |\u0002 can\u0003|\u0002 could\u0003|\u0002 did\u0003|\u0002 had\u0003|\u0002 is\u0003|\u0002 might\u0003|\u0002 should\u0003|\u0002 want\u0003|\u0002 wants\u0003|\u0002 was\u0003|\u0002 will\u0003|\u0002 would\u0003", -1, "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"),
                new LiteralGuard("(?:^| )'[^']{1,120}'(?:$|[ ,.!?])", 40, "\u0001'| '"),
                new LiteralGuard("(?:(?=[他别同她它旁有队])(?:他|她|它|有人|别人|他们|旁人||队长|队友|同伴|同桌)).{0,6}(?:(?=[叫喊建想提老要让说负问])(?:说|问|要我|让我|想让我|想|叫我|喊|提到|老是|建议|要求|负责))|我说的", 40, "叫我|喊|建议|想|提到|老是|要我|要求|让我|说|负责|问"),
                new LiteralGuard("刚才.{0,9}(?:(?=[叫喊让说问])(?:说|问|喊|让|叫))|如果|还没到|上周|指令", 40, "上周|刚才|如果|指令|还没到"),
                new LiteralGuard("[\"“”‘’「」『』]|写着|听见", 40, "\"|‘|’|“|”|「|」|『|』|写着|听见"),
                new LiteralGuard("等.{1,10}再|一会[儿再]|明天|以后|上次|待会|假如|有人在|测试一下|我还以为|有人说|人家说|开玩笑|照着念|我说过|我在想|负责\ue000|回头再|之后再|过一阵|假设|万一|倘若|比方|譬如|比如|据说|据称|听到|早先|曾经|写了|台词|复述|口令|命令|举例|模仿|转述|这句|这话|能说|等到|后天|稍后|过会|晚点", 40, "一会儿|一会再|万一|上次|举例|之后再|人家说|以后|倘若|假如|假设|写了|口令|台词|后天|听到|命令|回头再|复述|开玩笑|待会|我在想|我说过|我还以为|据称|据说|早先|明天|晚点|曾经|有人在|有人说|模仿|比如|比方|测试一下|照着念|稍后|等|能说|譬如|负责|转述|过一阵|过会|这句|这话"),
                new LiteralGuard("要是|上回|昨天|之前|昨晚|记得|听说|下次", 40, "上回|下次|之前|听说|昨天|昨晚|要是|记得"),
            },
            new LiteralGuard[] { // inquiry
                new LiteralGuard("(?<![a-z])(?:(?=[acdefhistw])(?:who|whose|what|which|where|why|how|whether|did|does|do i|do we|is (?:(?=[it])(?:it|that|the|this|there||))|are (?:we|they|there)|has|have you|was|were|can (?:i|we)|could (?:i|we)|should (?:i|we)|will (?:it|there|the|)|would (?:it|that)|tell me|explain|translate|do you (?:know|think|remember)|worth|already|finished))\\b", 40, "\u0002already\u0003|\u0002are there\u0003|\u0002are they\u0003|\u0002are we\u0003|\u0002can i\u0003|\u0002can we\u0003|\u0002could |\u0002did\u0003|\u0002do i\u0003|\u0002do we\u0003|\u0002do you |\u0002does\u0003|\u0002explain\u0003|\u0002finished\u0003|\u0002has\u0003|\u0002have you\u0003|\u0002how\u0003|\u0002is |\u0002should |\u0002tell me\u0003|\u0002translate\u0003|\u0002was\u0003|\u0002were\u0003|\u0002what\u0003|\u0002where\u0003|\u0002whether\u0003|\u0002which\u0003|\u0002who\u0003|\u0002whose\u0003|\u0002why\u0003|\u0002will |\u0002worth\u0003|\u0002would "),
                new LiteralGuard("(?:|).{0,6}(?:(?=[了代会声多好完很步没真行过需])(?:了吗|过吗|过没|了没|完没|了吧|好了吗|好没|没有|行不通|会怎样|需[要不]|多久|多少|代价|步骤|声音|真好|很漂亮))|有没有", 40, "了吗|了吧|了没|代价|会怎样|声音|多久|多少|好没|完没|很漂亮|步骤|没有|真好|行不通|过吗|过没|需不|需要"),
                new LiteralGuard("哪[个里儿些家种]|知道|为啥|哪边", 40, "为啥|哪个|哪些|哪儿|哪家|哪种|哪边|哪里|知道"),
                new LiteralGuard("几[点时个]|怎么|啥", 40, "几个|几时|几点|啥|怎么"),
                new LiteralGuard("会不会.{0,10}(?:(?=[不出变响坏有])(?:出|有|不|坏|响|变))|请问.{0,16}有人|意思|能不能告诉|干吗要|问一下|哪一|怎样|如何|哪里|问问|听懂|解释|翻译", 40, "会不会|听懂|哪一|哪里|如何|干吗要|怎样|意思|翻译|能不能告诉|解释|请问|问一下|问问"),
                new LiteralGuard("[吗么]来着|\ue000过.{0,12}没", 40, "么来着|吗来着|过"),
                new LiteralGuard("是[谁否]|谁|什么|为什么", 40, "什么|是否|谁"),
            },
            new LiteralGuard[] { // polite
                new LiteralGuard("(?<![a-z])(?:(?=[cdfgipw])(?:could i get you to|can i get you to|would you mind|would you please|could you|can you|will you|please|could we have you|i need you to|i want you to|do me a favor|go ahead|for me|i(?:'d| would) like|i(?:'ll| will) (?:go with|take|choose)))\\b", 40, "\u0002can i get you to\u0003|\u0002can you\u0003|\u0002could i get you to\u0003|\u0002could we have you\u0003|\u0002could you\u0003|\u0002do me a favor\u0003|\u0002for me\u0003|\u0002go ahead\u0003|\u0002i need you to\u0003|\u0002i want you to\u0003|\u0002i will |\u0002i would like\u0003|\u0002i'd like\u0003|\u0002i'll |\u0002please\u0003|\u0002will you\u0003|\u0002would you mind\u0003|\u0002would you please\u0003"),
                new LiteralGuard("(?:(?=[一劳可吧呗好就帮我拜方来给能行要试请需麻])(?:能不能|可以|能|方便|麻烦|帮|请|拜托|劳驾|行[吗不]|好[吗不]|给我|来一下|一下|试试|试一下|吧|呗|需要你|要你|就[选要用它]|我[要选])).{0,56}(?:|)", 40, "一下|劳驾|可以|吧|呗|好不|好吗|就它|就用|就要|就选|帮|我要|我选|拜托|方便|给我|能|行不|行吗|要你|试试|请|麻烦"),
                new LiteralGuard("(?:|).{0,42}(?:(?=[一可吧呗好成行])(?:可以[吗么不]|行[吗么不]|好吗|成吗|一下|吧|呗))", 40, "一下|可以不|可以么|可以吗|吧|呗|好吗|成吗|行不|行么|行吗"),
            },
            new LiteralGuard[] { // no_request
                new LiteralGuard("(?<![a-z])(?:(?=[adehikstwy])(?:why|who|how|what|where|which|when|did|does|have you|shall i|should i|tell me|explain|thought|wonder|knows?|do you (?:know|think|remember)|already|yesterday|actually happened|the fact that|is (?:it|there)|i also|i just|i (?:always|often)|i have|i've))\\b", 40, "\u0002actually happened\u0003|\u0002already\u0003|\u0002did\u0003|\u0002do you |\u0002does\u0003|\u0002explain\u0003|\u0002have you\u0003|\u0002how\u0003|\u0002i also\u0003|\u0002i always\u0003|\u0002i have\u0003|\u0002i just\u0003|\u0002i often\u0003|\u0002i've\u0003|\u0002is it\u0003|\u0002is there\u0003|\u0002know|\u0002shall i\u0003|\u0002should i\u0003|\u0002tell me\u0003|\u0002the fact that\u0003|\u0002thought\u0003|\u0002what\u0003|\u0002when\u0003|\u0002where\u0003|\u0002which\u0003|\u0002who\u0003|\u0002why\u0003|\u0002wonder\u0003|\u0002yesterday\u0003"),
                new LiteralGuard("刚[刚才]", 40, "刚刚|刚才"),
                new LiteralGuard("哪[个一]|哪儿|知道|为啥", 40, "为啥|哪一|哪个|哪儿|知道"),
                new LiteralGuard("怎么|啥", 40, "啥|怎么"),
                new LiteralGuard("好像|有没有|请问.{0,16}有人|了啊|我去|我自己\ue000|告诉我|完成了|结束了|我来\ue000|哪里|多久|哪种|几时|解释|之后|经常|总是|了呀|没法|总算", 40, "之后|了呀|了啊|几时|告诉我|哪种|哪里|多久|好像|完成了|总是|总算|我去|我来|我自己|有没有|没法|经常|结束了|解释|请问"),
                new LiteralGuard("已经|什么|为什么|我已经|多少|过了", 40, "什么|多少|已经|过了"),
                new LiteralGuard("谁|意思|以前|我在", 40, "以前|意思|我在|谁"),
            },
            new LiteralGuard[] { // descriptive
                new LiteralGuard("(?<![a-z])(?:(?=[abfgiklmorstuw])(?:the (?:first |last |second )? of|(?:(?=[abfgklmos])(?:own|kept|owns|bought|sold|found|saw|lost|broke|gave|admire|missing))|looks?|seems?|smells?|sounds?(?! (?:(?=[fgop])(?:good|great|fine|okay|perfect)))|feels?|reminds?|belongs?|used to be|was|were|is my|is so|is a|is the|isn't|aren't|my favou?rite|too bad|love|like the (?:way|look|sound)))\\b", 40, "\u0002admire\u0003|\u0002aren't\u0003|\u0002belong|\u0002bought\u0003|\u0002broke\u0003|\u0002feel\u0003|\u0002feels\u0003|\u0002found\u0003|\u0002gave\u0003|\u0002is a\u0003|\u0002is my\u0003|\u0002is so\u0003|\u0002is the\u0003|\u0002isn't\u0003|\u0002kept\u0003|\u0002like the |\u0002look\u0003|\u0002looks\u0003|\u0002lost\u0003|\u0002love\u0003|\u0002missing\u0003|\u0002my favo|\u0002own\u0003|\u0002owns\u0003|\u0002remind|\u0002saw\u0003|\u0002seem\u0003|\u0002seems\u0003|\u0002smell|\u0002sold\u0003|\u0002sound|\u0002the first  of\u0003|\u0002the last  of\u0003|\u0002the second  of\u0003|\u0002the  of\u0003|\u0002too bad\u0003|\u0002used to be\u0003|\u0002was\u0003|\u0002were\u0003"),
                new LiteralGuard("(?:|).{0,10}(?:(?=[不了令价像在太好很感挺有真让跟颜])(?:在(?:(?=[外屋旁这里隔])(?:隔壁|旁边的|屋里|外面|这里吗|里面))|颜色|颜色真|很[好漂亮像大难]|[像挺真太真好][好漂亮贵远近有大]|令人|感觉|价钱|有点|好看|不赖|让我想|跟.{0,6}一样|了呢))", 40, "一样|不赖|了呢|令人|价钱|像亮|像大|像好|像有|像漂|像贵|像近|像远|在外面|在屋里|在旁边的|在这里吗|在里面|在隔壁|太亮|太大|太好|太有|太漂|太贵|太近|太远|好亮|好大|好好|好有|好漂|好看|好贵|好近|好远|很亮|很像|很大|很好|很漂|很难|感觉|挺亮|挺大|挺好|挺有|挺漂|挺贵|挺近|挺远|有点|真亮|真大|真好|真有|真漂|真贵|真近|真远|让我想|颜色"),
                new LiteralGuard("喜欢.{0,10}\ue001|讨厌.{0,10}\ue001", 40, "喜欢|讨厌"),
            },
            new LiteralGuard[] { // stop
                new LiteralGuard("(?<![a-z])(?:(?=[abcdfhilmnoprstuw])(?:stop|cancel|abort|freeze|pause|halt|undo|withdraw|retract|disregard|stand down|pull back|back off|back out|forget (?:(?=[ait])(?:it|that|this|about it|the whole))|call (?:that|it|this) off|call off|scratch (?:it|that|this)|never ?mind|nvm|nope|no thanks|no thank you|nah|neither|nothing|changed my mind|on hold|hold (?:(?=[eiotu])(?:on|up|off|it|that|everything))|wait(?: a (?:sec|second|moment))?|drop (?:it|that|this|the whole thing)|let it be|hands off|leave it be|forget the whole thing|cancel my|skip(?: it| that| this)?|leave (?:(?=[eit])(?:it|that|them|those|everything))|as (?:it is|is|you were)|take (?:it|that|this) back|no need|myself|not (?:now|yet|anymore|today)|off the list|i'm good|i'm fine|not interested|cut it out|false alarm|stay put))\\b", 40, "\u0002abort\u0003|\u0002as is\u0003|\u0002as it is\u0003|\u0002as you were\u0003|\u0002back off\u0003|\u0002back out\u0003|\u0002call |\u0002cancel\u0003|\u0002cancel my\u0003|\u0002changed my mind\u0003|\u0002cut it out\u0003|\u0002disregard\u0003|\u0002drop |\u0002false alarm\u0003|\u0002forget |\u0002freeze\u0003|\u0002halt\u0003|\u0002hands off\u0003|\u0002hold |\u0002i'm fine\u0003|\u0002i'm good\u0003|\u0002leave |\u0002let it be\u0003|\u0002myself\u0003|\u0002nah\u0003|\u0002neither\u0003|\u0002never|\u0002no need\u0003|\u0002no thank you\u0003|\u0002no thanks\u0003|\u0002nope\u0003|\u0002not anymore\u0003|\u0002not interested\u0003|\u0002not now\u0003|\u0002not today\u0003|\u0002not yet\u0003|\u0002nothing\u0003|\u0002nvm\u0003|\u0002off the list\u0003|\u0002on hold\u0003|\u0002pause\u0003|\u0002pull back\u0003|\u0002retract\u0003|\u0002scratch |\u0002skip|\u0002stand down\u0003|\u0002stay put\u0003|\u0002stop\u0003|\u0002take |\u0002undo\u0003|\u0002wait|\u0002withdraw\u0003"),
                new LiteralGuard("等[等下会一]", 40, "等一|等下|等会|等等"),
                new LiteralGuard("算[了啦咯吧]|不算数?", 40, "不算|算了|算吧|算咯|算啦"),
                new LiteralGuard("(?:^|[ ,.!])停(?:$|[ ,.!])|停[一下下来手住止着了吧]|暂时不|还是别|别动|别干|保持现状|先打住|不继续|不做了|别继续|缓一缓|没必要|不要了|不干了|不需要|不麻烦|不要再|回去吧|回来吧|不作数|当没说|我来吧|先这样|先搁|撤了|撤单|搁置|先缓|不办|作罢|先撤|收回|反悔|稍等|打断|中止|终止|放弃|别管|别弄|别做|别去|别忙|别急|住手|缓缓|不必|不弄|不搞|不玩|不选", 40, "\u0001停| 停|!停|,停|.停|不作数|不做了|不办|不干了|不弄|不必|不搞|不玩|不继续|不要了|不要再|不选|不需要|不麻烦|中止|住手|作罢|保持现状|停一|停下|停了|停住|停吧|停手|停来|停止|停着|先打住|先搁|先撤|先缓|先这样|别做|别动|别去|别干|别弄|别忙|别急|别管|别继续|反悔|回去吧|回来吧|当没说|我来吧|打断|搁置|撤了|撤单|收回|放弃|暂时不|没必要|稍等|终止|缓一缓|缓缓|还是别"),
                new LiteralGuard("取消|先不|取消掉|原样", 40, "先不|原样|取消"),
                new LiteralGuard("改主意|打住|撤回|撤销|都别|都不", 40, "打住|撤回|撤销|改主意|都不|都别"),
                new LiteralGuard("先放[一下]|我[自一]己来|当我没|不用了|撤掉|先放放|先放着|作废|别碰", 40, "不用了|作废|先放一|先放下|先放放|先放着|别碰|当我没|我一己来|我自己来|撤掉"),
            },
            new LiteralGuard[] { // negative
                new LiteralGuard("(?<![a-z])(?:(?=[acdeilnrsw])(?:no|not|never|don't|dont|do not|won't|can't|cannot|wouldn't|shouldn't|anything but|except|leave|without|avoid|rather than|instead of))\\b", 40, "\u0002anything but\u0003|\u0002avoid\u0003|\u0002can't\u0003|\u0002cannot\u0003|\u0002do not\u0003|\u0002don't\u0003|\u0002dont\u0003|\u0002except\u0003|\u0002instead of\u0003|\u0002leave\u0003|\u0002never\u0003|\u0002no\u0003|\u0002not\u0003|\u0002rather than\u0003|\u0002shouldn't\u0003|\u0002without\u0003|\u0002won't\u0003|\u0002wouldn't\u0003"),
                new LiteralGuard("别|先别", 40, "别"),
                new LiteralGuard("不用", 40, "不用"),
                new LiteralGuard("(?<!能)不能|不需要|不可以|千万别|不准|不必|不许|不想|别再|莫要|还不|别再|勿", 40, "不准|不可以|不必|不想|不能|不许|不需要|别再|勿|千万别|莫要|还不"),
                new LiteralGuard("不\ue000", 40, "不"),
                new LiteralGuard("免了|不要", 40, "不要|免了"),
            },
            new LiteralGuard[] { // revoke
                new LiteralGuard("^(?:please )?(?:(?=[acdfinrsuw])(?:cancel|forget|never mind|ignore|abort|stop|disregard|retract|scratch|drop|undo|withdraw)) (?:my |that |the |this )?(?:last |previous |earlier |old )?(?:(?=[ciortw])(?:request|command|instruction|words|order|thing|what i (?:just )?said))", 40, "command|instruction|order|request|thing|what i |words"),
                new LiteralGuard("^(?:(?=[cilouy不刚别等])(?:别当真|别往下|等一等.{0,8}(?:别|先不)|刚才.{0,8}(?:(?=[作别取当撤无])(?:无效|作废|别理|取消|撤回|撤了|当我没|当没说))|(?:不|别)要?执行|(?:you know what[, .]*|on second thought[, .]*)(?:(?=[cdfhlns])(?:forget|leave|stop|hold on|drop|never ?mind|cancel))|undo what i|i take (?:it|that) back|let's not|cancel my last))", 40, "\u0001cancel my last|\u0001i take |\u0001let's not|\u0001on second thought|\u0001undo what i|\u0001you know what|\u0001不执行|\u0001不要执行|\u0001刚才|\u0001别当真|\u0001别往下|\u0001别执行|\u0001别要执行|\u0001等一等"),
                new LiteralGuard("^(?:(?=[作停先别取忘忽打撤收算])(?:撤[回销]|取消|撤掉|作废|打住|停手|停下|别再|别执行|忘了|收回|别理|忽略|算了|先别)).{0,18}(?:(?=[上刚前口命我指请])(?:刚才|前面|上一个|命令|口令|指令|请求|我说))", 40, "\u0001作废|\u0001停下|\u0001停手|\u0001先别|\u0001别再|\u0001别执行|\u0001别理|\u0001取消|\u0001忘了|\u0001忽略|\u0001打住|\u0001撤回|\u0001撤掉|\u0001撤销|\u0001收回|\u0001算了"),
            },
            new LiteralGuard[] { // repair
                new LiteralGuard("(?:|).{0,32}(?<![a-z])(?:(?=[abchimnorstw])(?:no[, ]|nope|wait|i (?:meant|mean)|sorry|make (?:it|that)|actually|hold on|on second thought|change (?:that|it|of)|switch (?:that|it|to)|rather go|correction|cancel that|scratch (?:it|that)|wrong one|i take that back|but (?:do|please|go)|i[' ]d rather|or rather|then again|i changed my mind))\\b.{0,32}(?:|)", 40, "\u0002actually\u0003|\u0002but do\u0003|\u0002but go\u0003|\u0002but please\u0003|\u0002cancel that\u0003|\u0002change |\u0002correction\u0003|\u0002hold on\u0003|\u0002i changed my mind\u0003|\u0002i d rather\u0003|\u0002i mean|\u0002i take that back\u0003|\u0002i'd rather\u0003|\u0002make |\u0002no |\u0002no,|\u0002nope\u0003|\u0002on second thought\u0003|\u0002or rather\u0003|\u0002rather go\u0003|\u0002scratch |\u0002sorry\u0003|\u0002switch |\u0002then again\u0003|\u0002wait\u0003|\u0002wrong one\u0003"),
                new LiteralGuard("(?:|).{0,26}(?:(?=[ ,不其应我才换改等算说还重错，])(?:不对|错了|说错|改成|换成|改为|改要|改选|改用|重新|换[个一下]|其实|还[是得]|等等|算了[ ,]|应该是|我[是想]说|我要的是|我说的是|我的意思|不[, .]|[, ]不[, .]|[，,]要|[, ]是|[, ]就|才对|不如|[ ,]选|[ ,]换|[ ,]改)).{0,28}(?:|)", 40, " 就| 换| 改| 是| 选|,就|,换|,改|,是|,要|,选|不 |不,|不.|不如|不对|其实|应该是|我想说|我是说|我的意思|我要的是|我说的是|才对|换一|换下|换个|换成|改为|改成|改用|改要|改选|等等|算了 |算了,|说错|还得|还是|重新|错了|，要"),
                new LiteralGuard(".{0,36}.{0,12}(?:(?=[ir好才])(?:才对|好了|instead\\b|rather\\b|is what i meant))", 40, "instead\u0003|is what i meant|rather\u0003|好了|才对"),
            },
            new LiteralGuard[] { // prefer_last
                new LiteralGuard("(?<![a-z])(?:(?=[adefilnrs])(?:not|don't|dont|do not|skip|anything but|except|instead of|rather than|forget|avoid|leave|ignore|no))\\b.{0,26}.{0,28}", 40, "\u0002anything but\u0003|\u0002avoid\u0003|\u0002do not\u0003|\u0002don't\u0003|\u0002dont\u0003|\u0002except\u0003|\u0002forget\u0003|\u0002ignore\u0003|\u0002instead of\u0003|\u0002leave\u0003|\u0002no\u0003|\u0002not\u0003|\u0002rather than\u0003|\u0002skip\u0003"),
                new LiteralGuard("(?:(?=[不先别忽排放跳除])(?:不是|别[用选拿要]?|不选|不要|排除|不用|不[要是]|除了?|先不|不用管|放过|跳过|忽略)).{0,12}.{0,25}", 40, "不是|不用|不要|不选|先不|别|忽略|放过|跳过|除"),
                new LiteralGuard(".{0,10}(?:(?=[不先免别算错])(?:算了|不要|别动|不对|不用|错了|免了|先放|先不|不行)).{0,18}", 40, "不对|不用|不行|不要|先不|先放|免了|别动|算了|错了"),
            },
            new LiteralGuard[] { // prefer_first
                new LiteralGuard(".{0,28}(?<![a-z])(?:(?=[abdefilnrs])(?:not|don't|dont|do not|skip|except|instead of|rather than|forget|avoid|leave|ignore|but not|anything but))\\b.{0,30}", 40, "\u0002anything but\u0003|\u0002avoid\u0003|\u0002but not\u0003|\u0002do not\u0003|\u0002don't\u0003|\u0002dont\u0003|\u0002except\u0003|\u0002forget\u0003|\u0002ignore\u0003|\u0002instead of\u0003|\u0002leave\u0003|\u0002not\u0003|\u0002rather than\u0003|\u0002skip\u0003"),
                new LiteralGuard(".{0,18}(?:(?=[不别忽排放而除])(?:不是|而非|别[用选拿要]?|不要|不用|不[是选]|排除|除了?|放过|忽略|不包括)).{0,14}", 40, "不包括|不是|不用|不要|不选|别|忽略|放过|而非|除"),
            },
            new LiteralGuard[] { // exclude
                new LiteralGuard("(?:(?=[不别排除])(?:不是|排除|除了|不要选|别选|不选|不要用|别用|不[是要])).{0,10}.{0,22}(?:(?=[其另换那随])(?:另|那|其[余他]|换|其他|随便))", 40, "不是|不要|不选|别用|别选|排除|除了"),
                new LiteralGuard("(?<![a-z])(?:(?=[aenot])(?:anything but|except|other than|excluding|not (?:the )?.{0,12}(?:the )?other|(?:the )?other.{0,18}not (?:the )?))", 40, "\u0002anything but|\u0002except|\u0002excluding|\u0002not the |\u0002not |\u0002other|\u0002the other"),
                new LiteralGuard("(?:(?=[另换来用要选])(?:换|另|选|来|要|用)).{0,14}(?:不是|非|排除)", 40, "不是|排除|非"),
                new LiteralGuard("除了?\ue001(?:以外|之外|外)", 40, "除了之外|除了以外|除了外|除之外|除以外|除外"),
            },
            new LiteralGuard[] { // many
                new LiteralGuard("(?<![a-z])(?:(?=[abeoprsw])(?:or|both|either|any|each|whichever|whatever|all|every|everything|anything|something|some|random|other one|one of (?:them|these|those)|pick one|anyone))\\b", 40, "\u0002all\u0003|\u0002any\u0003|\u0002anyone\u0003|\u0002anything\u0003|\u0002both\u0003|\u0002each\u0003|\u0002either\u0003|\u0002every\u0003|\u0002everything\u0003|\u0002one of th|\u0002or\u0003|\u0002other one\u0003|\u0002pick one\u0003|\u0002random\u0003|\u0002some\u0003|\u0002something\u0003|\u0002whatever\u0003|\u0002whichever\u0003"),
                new LiteralGuard("还是.{0,6}[呢?]", 40, "还是"),
                new LiteralGuard("两[个只件台边]|都\ue000", 40, "两个|两件|两只|两台|两边|都"),
                new LiteralGuard("(?<![我咱你他她它们])俩|随[便意]|或者|都行|随你|任意|全部|统统|分别|挨个", 40, "任意|俩|全部|分别|或者|挨个|统统|都行|随你|随便|随意"),
                new LiteralGuard("每一?[个只件台]|二选一|一起", 40, "一起|二选一|每一个|每一件|每一只|每一台|每个|每件|每只|每台"),
            },
            new LiteralGuard[] { // uncertain
                new LiteralGuard("(?<![a-z])(?:(?=[cdhimnpu])(?:not sure|can't decide|haven't decided|i don't know|dunno|maybe|perhaps|possibly|not certain|not decided|unsure))\\b", 40, "\u0002can't decide\u0003|\u0002dunno\u0003|\u0002haven't decided\u0003|\u0002i don't know\u0003|\u0002maybe\u0003|\u0002not certain\u0003|\u0002not decided\u0003|\u0002not sure\u0003|\u0002perhaps\u0003|\u0002possibly\u0003|\u0002unsure\u0003"),
                new LiteralGuard("没想好|我不知[道得]选|纠结|我也不知道|还没决定|不确定|说不定|弄不清|没搞清|选不出|也许", 40, "不确定|也许|弄不清|我不知得选|我不知道选|我也不知道|没想好|没搞清|纠结|说不定|还没决定|选不出"),
            },
            new LiteralGuard[] { // left
                new LiteralGuard("(?<![a-z])(?:left(?:most| hand| side)?|furthest left|far left)\\b", 40, "\u0002far left\u0003|\u0002furthest left\u0003|\u0002left"),
                new LiteralGuard("左[边側侧面手方端首起]|左[头前后]|最左|靠左|左的", 40, "左侧|左側|左前|左后|左头|左手|左方|左的|左端|左起|左边|左面|左首|最左|靠左"),
                new LiteralGuard("偏左", 40, "偏左"),
            },
            new LiteralGuard[] { // right
                new LiteralGuard("(?<![a-z])(?<!all )(?<!you're )(?<!that's )(?<!quite )(?<!, )(?:right(?:most| hand| side)?(?! (?:(?=[abhinotu])(?:now|away|here|there|out|back|next|by|beside|in|over|under|at)))|far right)\\b", 40, "\u0002far right\u0003|\u0002right"),
                new LiteralGuard("右[边側侧面手方端首起]|右[头前后]|最右|靠右|右的", 40, "右侧|右側|右前|右后|右头|右手|右方|右的|右端|右起|右边|右面|右首|最右|靠右"),
                new LiteralGuard("偏右", 40, "偏右"),
            },
            new LiteralGuard[] { // close
                new LiteralGuard("(?<![a-z])(?:(?=[abcelmnorty])(?:nearest|nearer|near|close(?:r|st)?|nearby|next to|beside|right by|by (?:me|you|)|(?:your|my) (?:end|side|feet|hand)|at hand|easiest|least (?:walking|steps|effort)|this side|over here|by (?:my|your)))\\b", 40, "\u0002at hand\u0003|\u0002beside\u0003|\u0002by me\u0003|\u0002by my\u0003|\u0002by you\u0003|\u0002by your\u0003|\u0002by |\u0002close|\u0002easiest\u0003|\u0002least |\u0002my |\u0002near\u0003|\u0002nearby\u0003|\u0002nearer\u0003|\u0002nearest\u0003|\u0002next to\u0003|\u0002over here\u0003|\u0002right by\u0003|\u0002this side\u0003|\u0002your "),
                new LiteralGuard("这[边头侧]", 40, "这侧|这头|这边"),
                new LiteralGuard("手[边旁头]|手边|顺手", 40, "手头|手旁|手边|顺手"),
                new LiteralGuard("近|跟前", 40, "跟前|近"),
                new LiteralGuard("身[边旁前]|边上", 40, "身前|身旁|身边|边上"),
                new LiteralGuard("你那[边头侧]|旁[边側侧]|眼前|不用走|靠着|紧挨|脚边", 40, "不用走|你那侧|你那头|你那边|旁侧|旁側|旁边|眼前|紧挨|脚边|靠着"),
                new LiteralGuard("挨[着我你]|最靠", 40, "挨你|挨我|挨着|最靠"),
            },
            new LiteralGuard[] { // far
                new LiteralGuard("(?<![a-z])(?:(?=[flmo])(?:far(?:ther|thest)?|furthest|further|most distant|more distant|other end|longest walk))\\b", 40, "\u0002far\u0003|\u0002farther\u0003|\u0002farthest\u0003|\u0002further\u0003|\u0002furthest\u0003|\u0002longest walk\u0003|\u0002more distant\u0003|\u0002most distant\u0003|\u0002other end\u0003"),
                new LiteralGuard("远", 40, "远"),
                new LiteralGuard("那头尽头", 40, "那头尽头"),
            },
            new LiteralGuard[] { // player
                new LiteralGuard("(?<![a-z])(?:(?=[bcfmnotw])(?:to me|from me|by me|near me|nearest me|closer me|beside me|on me|my (?:(?=[efhlprs])(?:side|end|feet|spot|position|hand|left|right))|where i|this side|over here|(?:(?=[bfnt])(?:to|from|near|by|next to|beside)) (?:the )?player))\\b", 40, "\u0002beside me\u0003|\u0002beside player\u0003|\u0002beside the player\u0003|\u0002by me\u0003|\u0002by player\u0003|\u0002by the player\u0003|\u0002closer me\u0003|\u0002from me\u0003|\u0002from player\u0003|\u0002from the player\u0003|\u0002my |\u0002near me\u0003|\u0002near player\u0003|\u0002near the player\u0003|\u0002nearest me\u0003|\u0002next to player\u0003|\u0002next to the player\u0003|\u0002on me\u0003|\u0002over here\u0003|\u0002this side\u0003|\u0002to me\u0003|\u0002to player\u0003|\u0002to the player\u0003|\u0002where i\u0003"),
                new LiteralGuard("我(?:的)?(?:(?=[右头左手旁的眼站脚跟身近这远面])(?:身|旁|面前|手|跟前|脚|这里|这儿|头|这|左|右|近|远|眼前|的位置|站))|这[边头侧]", 40, "我右|我头|我左|我手|我旁|我的位置|我的右|我的头|我的左|我的手|我的旁|我的的位置|我的眼前|我的站|我的脚|我的跟前|我的身|我的近|我的这|我的远|我的面前|我眼前|我站|我脚|我跟前|我身|我近|我这|我远|我面前|这侧|这头|这边"),
                new LiteralGuard("(?:(?=[从到向在对就挨接比离绕落贴距跟近远邻靠])(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在))我", 40, "从我|到我|向我|在我|对我|就我|挨我|比我|离我|绕我|贴我|距我|跟我|近我|邻我|靠我"),
                new LiteralGuard("(?:离|距).?玩家", 40, "玩家"),
            },
            new LiteralGuard[] { // actor
                new LiteralGuard("(?<![a-z])(?:(?=[bcfmnot])(?:to|from|by|near|nearest|beside|closest|for|on|me and)) (?:you\\b|)", 40, "\u0002beside you|\u0002beside |\u0002by you|\u0002by |\u0002closest you|\u0002closest |\u0002for you|\u0002for |\u0002from you|\u0002from |\u0002me and you|\u0002me and |\u0002near you|\u0002near |\u0002nearest you|\u0002nearest |\u0002on you|\u0002on |\u0002to you|\u0002to "),
                new LiteralGuard("(?:你|您|)(?:的)?(?:(?=[右左手旁的眼站脚跟身近远那面])(?:身|旁|面前|手|跟前|脚|那里|那儿|那|左|右|近|远|眼前|的位置|站))", 40, "你|您|"),
                new LiteralGuard("(?:(?=[从到向在对就挨接比离绕落贴距跟近远邻靠])(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在))(?:你|您|)", 40, "从你|从您|从|到你|到您|到|向你|向您|向|在你|在您|在|对你|对您|对|就你|就您|就|挨你|挨您|挨|比你|比您|比|离你|离您|离|绕你|绕您|绕|贴你|贴您|贴|距你|距您|距|跟你|跟您|跟|近你|近您|近|邻你|邻您|邻|靠你|靠您|靠"),
                new LiteralGuard("(?<![a-z])(?:your (?:(?=[efhlprs])(?:side|end|feet|spot|position|hand|left|right))|where you|'s (?:side|end|feet|position))\\b", 40, "\u0002where you\u0003|\u0002your |\u0002's "),
            },
            new LiteralGuard[] { // looking
                new LiteralGuard("(?<![a-z])(?:under|in|on|at) (?:the |your |my )?(?:(?=[crs])(?:crosshair|sights|reticle|cursor|centre of the screen))", 40, "centre of the screen|crosshair|cursor|reticle|sights"),
                new LiteralGuard("(?:(?=[iwy])(?:i am|i'm|you're|you are|we're|i'm currently|you're currently)) (?:looking|aiming|pointing|staring) at\\b|(?<![a-z])i(?:'m| am) (?:looking|staring|pointing) at\\b", 40, "aiming|looking|pointing|staring"),
                new LiteralGuard("我(?:正|在|正[在盯])?(?:看着|盯着|对着|指着)", 40, "我在对着|我在指着|我在盯着|我在看着|我对着|我指着|我正在对着|我正在指着|我正在盯着|我正在看着|我正对着|我正指着|我正盯对着|我正盯指着|我正盯盯着|我正盯看着|我正盯着|我正看着|我盯着|我看着"),
                new LiteralGuard("(?:(?=[你在对就我指正瞄那])(?:你|我|就|在|那个|正|[瞄指]着|对着)).{0,4}(?:(?=[准对正盯看瞄视])(?:准星[里中内上]|正对着|对准的|瞄准的|瞄着的|视线中|盯着的|看着的))|我视线", 40, "准星上|准星中|准星内|准星里|对准的|我视线|正对着|盯着的|看着的|瞄准的|瞄着的|视线中"),
            },
            new LiteralGuard[] { // polite_when
                new LiteralGuard("^when you (?:get a chance|have a moment|can)[, ]+(?:\ue002[, ]*)?(?:please )?\ue000", 40, "\u0001when you "),
            },
            new LiteralGuard[] { // history
                new LiteralGuard("刚[刚才]", 40, "刚刚|刚才"),
                new LiteralGuard("last time", 40, "last time"),
                new LiteralGuard("昨[天晚]|我记得", 40, "我记得|昨天|昨晚"),
                new LiteralGuard("used to", 40, "used to"),
                new LiteralGuard("上回|以前", 40, "上回|以前"),
                new LiteralGuard("之前|上次", 40, "上次|之前"),
                new LiteralGuard("once upon|曾经", 40, "once upon|曾经"),
            },
            new LiteralGuard[] { // whichever_near
                new LiteralGuard("(?:whichever|which one).{0,30}(?:(?=[cflnr])(?:nearest|closest|furthest|farthest|leftmost|rightmost))", 40, "which one|whichever"),
                new LiteralGuard("哪.{0,8}最[近远]", 40, "最近|最远"),
                new LiteralGuard("最[近远].{0,10}就哪", 40, "就哪"),
            },
            new LiteralGuard[] { // relative_query
                new LiteralGuard("(?:to|from|near|by) where (?:you|i)(?:(?=[ '])(?:'re|'m| are| am| stand))", 40, "by where |from where |near where |to where "),
                new LiteralGuard("哪.{0,10}最[近远].{0,8}就.{0,5}哪", 40, "最近|最远"),
                new LiteralGuard("when you get a chance", 40, "when you get a chance"),
                new LiteralGuard("(?:[你我]|\ue002)离哪.{0,9}最[近远].{0,8}就哪", 40, "你离哪|我离哪|离哪"),
            },
            new LiteralGuard[] { // resume
                new LiteralGuard("(?:算[了啦]|免了|不要了|不用了)[, .]*(?:(?=[先就拿挑换改来要还选])(?:就|还是|改|选|挑|要|来|换|先|拿)).{0,6}", 40, "不用了|不要了|免了|算了|算啦"),
            },
            new LiteralGuard[] { // near_me_not_you
                new LiteralGuard("不.{0,7}你.{0,7}近.{0,10}我.{0,4}近", 40, "不"),
                new LiteralGuard("not .{0,15}(?:by|near|to) you.{0,24}(?:by|near|to) me|(?:to|by|near|beside) me[, ]+not (?:to |by )?you", 40, "by you|near you|not you|to you"),
            },
            new LiteralGuard[] { // near_you_not_me
                new LiteralGuard("不.{0,7}我.{0,7}近.{0,10}你.{0,4}近", 40, "不"),
                new LiteralGuard("not .{0,15}(?:by|near|to) me.{0,24}(?:by|near|to) you|(?:to|by|near|beside) you[, ]+not (?:to |by )?me", 40, "beside you|by you|near you|to you"),
            },
            new LiteralGuard[] { // background
                new LiteralGuard("(?<![a-z])(?:(?=[fhiklmortuwy])(?:that's right|that is right|right about|right answer|right thing|is (?:(?=[befhmty])(?:heavy|broken|empty|full|here|there|mine|yours))|used|took|yesterday|was|were|months? ago|last year|went|failed|has been|keeps|old one is))\\b", 40, "\u0002failed\u0003|\u0002has been\u0003|\u0002is broken\u0003|\u0002is empty\u0003|\u0002is full\u0003|\u0002is heavy\u0003|\u0002is here\u0003|\u0002is mine\u0003|\u0002is there\u0003|\u0002is yours\u0003|\u0002keeps\u0003|\u0002last year\u0003|\u0002month|\u0002old one is\u0003|\u0002right about\u0003|\u0002right answer\u0003|\u0002right thing\u0003|\u0002that is right\u0003|\u0002that's right\u0003|\u0002took\u0003|\u0002used\u0003|\u0002was\u0003|\u0002went\u0003|\u0002were\u0003|\u0002yesterday\u0003"),
                new LiteralGuard("^(?:(?=[histw])(?:i|we|they|he|she)) (?:(?=[bgklmprst])(?:met|put|bought|remember|left|saw|got|think(?! i(?:'ll| will))|know))", 40, "\u0001he bought|\u0001he got|\u0001he know|\u0001he left|\u0001he met|\u0001he put|\u0001he remember|\u0001he saw|\u0001he think|\u0001i bought|\u0001i got|\u0001i know|\u0001i left|\u0001i met|\u0001i put|\u0001i remember|\u0001i saw|\u0001i think|\u0001she bought|\u0001she got|\u0001she know|\u0001she left|\u0001she met|\u0001she put|\u0001she remember|\u0001she saw|\u0001she think|\u0001they bought|\u0001they got|\u0001they know|\u0001they left|\u0001they met|\u0001they put|\u0001they remember|\u0001they saw|\u0001they think|\u0001we bought|\u0001we got|\u0001we know|\u0001we left|\u0001we met|\u0001we put|\u0001we remember|\u0001we saw|\u0001we think"),
                new LiteralGuard("还?在(?:这个|那个)?(?:(?=[外旁这那里])(?:旁边|那边|这边|外面|里面))[啊呀呢吧吗]?", 40, "在外面|在旁边|在这个外面|在这个旁边|在这个这边|在这个那边|在这个里面|在这边|在那个外面|在那个旁边|在那个这边|在那个那边|在那个里面|在那边|在里面"),
                new LiteralGuard("看[见到].{0,10}(?:\ue000|\ue001)", 40, "看到|看见"),
                new LiteralGuard("附近有", 40, "附近有"),
            },
            new LiteralGuard[] { // bare_no
                new LiteralGuard("^(?:(?=[dln不别算])(?:no|don't|do not|not that|don't (?:touch|do) (?:that|it)(?: after all)?|let's not|not either|不|不了|不行|不要|别|不用|算啦|不必))[ ,.!]*$", 40, "\u0001do not|\u0001don't|\u0001let's not|\u0001no|\u0001不|\u0001别|\u0001算啦"),
            },
            new LiteralGuard[] { // terminal
                new LiteralGuard("(?:|).{0,64}(?:(?=[cdfhlnsw不作停别取就当撤算还])(?:算了|停下|停手|停一下|撤回|取消|别动|别弄|不做了|作废|别[再去]|不用了|还是别|就这样|不要了|当我没说|(?<![a-z])(?:(?=[cdfhlnsw])(?:stop|wait|cancel|forget it|no thanks|never ?mind|hold on|scratch that|drop it|don't do it|not now|stand down|changed my mind|leave it))))(?:[ ,.!]*(?:(?=[fpt了吧啊谢])(?:please|thanks|for now|谢谢|了|吧|啊)))?[ ,.!]*$", 40, "\u0002cancel|\u0002changed my mind|\u0002don't do it|\u0002drop it|\u0002forget it|\u0002hold on|\u0002leave it|\u0002never|\u0002no thanks|\u0002not now|\u0002scratch that|\u0002stand down|\u0002stop|\u0002wait|不做了|不用了|不要了|作废|停一下|停下|停手|别再|别动|别去|别弄|取消|就这样|当我没说|撤回|算了|还是别"),
                new LiteralGuard("(?:别|不用|不要).{0,14}\ue001.{0,10}(?:别|不用|不要).{0,14}\ue001", 40, "不用|不要|别"),
                new LiteralGuard("(?:don't|do not|never).{0,24}\ue001.{0,20}(?:don't|do not|never).{0,24}\ue001", 40, "do not|don't|never"),
            },
            new LiteralGuard[] { // remote_clause
                new LiteralGuard("(?<![a-z])(?:(?=[bilnopstuwy])(?:what if|unless|if(?! (?:there's time|you (?:(?=[cdpw])(?:could|would|can|please|don't mind))|that helps|possible))|suppose|imagine|tomorrow|next time|yesterday|last week|later on|next week|once we|when (?:(?=[histw])(?:he|she|we|i|the))|you said|they said|they told|i heard|i remember|i'd never|wonder whether|pretend|story about|before i said|if i said|they think))\\b", 40, "\u0002before i said\u0003|\u0002i heard\u0003|\u0002i remember\u0003|\u0002i'd never\u0003|\u0002if\u0003|\u0002if i said\u0003|\u0002imagine\u0003|\u0002last week\u0003|\u0002later on\u0003|\u0002next time\u0003|\u0002next week\u0003|\u0002once we\u0003|\u0002pretend\u0003|\u0002story about\u0003|\u0002suppose\u0003|\u0002they said\u0003|\u0002they think\u0003|\u0002they told\u0003|\u0002tomorrow\u0003|\u0002unless\u0003|\u0002what if\u0003|\u0002when |\u0002wonder whether\u0003|\u0002yesterday\u0003|\u0002you said\u0003"),
                new LiteralGuard("(?<![a-z])(?:(?=[ahimstw])(?:someone|he|she|they|a friend|my friend||we|i)) (?:(?=[amorstw])(?:told|asked|reported|ordered|said to|shouted|suggested|wants me|mentioned|tells|asks|wrote|saw))", 40, "asked|asks|mentioned|ordered|reported|said to|saw|shouted|suggested|tells|told|wants me|wrote"),
                new LiteralGuard("^.{0,12}(?:(?=[万下以倘假刚前只如当明昨晚来稍等要])(?:要是|只要|假[若使]|倘若|如果|万一|当.+?时|等.{1,8}(?:再|后)|明天|下次|以后|来年|稍后|晚点|刚刚听|昨天|前[天年]|下回))", 40, "万一|下回|下次|以后|倘若|假使|假若|刚刚听|前天|前年|只要|如果|当|明天|昨天|晚点|来年|稍后|等|要是"),
                new LiteralGuard("[他她它](?:(?=[叫喊想要让说问])(?:让|说|要我|叫|喊|问|想要))", 40, "他叫|他喊|他想要|他要我|他让|他说|他问|她叫|她喊|她想要|她要我|她让|她说|她问|它叫|它喊|它想要|它要我|它让|它说|它问"),
                new LiteralGuard("[他说她]刚才(?:说|问)|是不是", 40, "他刚才说|他刚才问|她刚才说|她刚才问|是不是|说刚才说|说刚才问"),
                new LiteralGuard("[队同][友事伴].{0,8}(?:(?=[叫喊让说问])(?:说|叫|让|问|喊))|了吗[?？]?$|了没[?？]?$|人家[说讲要]|别人[让要求叫]", 40, "了吗\u0003|了吗?\u0003|了吗？\u0003|了没\u0003|了没?\u0003|了没？\u0003|人家要|人家讲|人家说|别人叫|别人求|别人要|别人让|同事|同伴|同友|队事|队伴|队友"),
                new LiteralGuard("有人(?:(?=[写叫喊在让说问])(?:说|问|叫|喊|写|让|在))|谁[说让]", 40, "有人写|有人叫|有人喊|有人在|有人让|有人说|有人问|谁让|谁说"),
            },
            new LiteralGuard[] { // past_event
                new LiteralGuard("(?<![a-z])(?:(?=[dghilpstwy])(?:i(?:'m| am) (?:(?=[adghmpstw])(?:planning|going|saving|about|thinking|hoping|waiting|supposed|trying|doing|meant))|i (?:(?=[ghiprtuw])(?:plan|intend|hope|promised|tried|used|was going|was planning|had to|got to|remember|watched))|(?:(?=[hstw])(?:she|he|they|someone|we)) (?:(?=[aejs])(?:just|even|always|already|actually|suggested))|have you|were you|did you|you (?:(?=[aejor])(?:once|already|just|ever|always|remember))|last (?:year|time|month)|planning to|(?:do|did) you (?:see|hear|know)|gonna|in the past|was supposed|i used to|want(?:s|ed) (?:(?=[hmtu])(?:me|us|him|her|them)) to))\\b", 40, "\u0002did you\u0003|\u0002did you |\u0002do you |\u0002gonna\u0003|\u0002have you\u0003|\u0002i am |\u0002i got to\u0003|\u0002i had to\u0003|\u0002i hope\u0003|\u0002i intend\u0003|\u0002i plan\u0003|\u0002i promised\u0003|\u0002i remember\u0003|\u0002i tried\u0003|\u0002i used\u0003|\u0002i used to\u0003|\u0002i was going\u0003|\u0002i was planning\u0003|\u0002i watched\u0003|\u0002i'm |\u0002in the past\u0003|\u0002last |\u0002planning to\u0003|\u0002wanted |\u0002wants |\u0002was supposed\u0003|\u0002were you\u0003|\u0002you |actually\u0003|already\u0003|always\u0003|even\u0003|just\u0003|suggested\u0003"),
                new LiteralGuard("(?:|).{0,12}(?:(?=[了完弄过])(?:了[没吗么吧?]|完了|过了|过没|过[这种这那]|弄完|了没))", 40, "了?|了么|了吗|了吧|了没|完了|弄完|过了|过没|过种|过这|过那"),
                new LiteralGuard("(?:(?=[上之刚早昨])(?:刚刚?|刚才|之前|上次|昨天|早就|刚刚才)).{0,18}(?:(?=[不你就已怎是有没谁])(?:是不是|有没有|没|已经|怎么|就|谁|不是|你|))", 40, "上次|之前|刚|早就|昨天"),
                new LiteralGuard("我.{0,12}(?:(?=[下以再待打明有等])(?:打算|以后|有空|再|等下|待会儿|明天|下次)).{0,15}|我打算", 40, "我"),
                new LiteralGuard("等.{0,15}(?:(?=[之再到好完时结跑过])(?:跑完|结束|完成|好了|到了|过了|之后|再|时候))|小时候", 40, "小时候|等"),
                new LiteralGuard("我自己(?:(?=[会想打能要])(?:会|能|想|要|打算))|还记得|早些时候|那时候|印象里|我见过|我看过|我听过|我计划|听过", 40, "印象里|听过|我看过|我自己|我见过|我计划|早些时候|还记得|那时候"),
                new LiteralGuard("我准备|原来|以前", 40, "以前|原来|我准备"),
            },
            new LiteralGuard[] { // quoted_event
                new LiteralGuard("(?<![a-z])(?:(?=[aehipqrstw])(?:someone said|they said|she said|he said|he says|she says|asked me|told me|i heard|heard you|repeat after|read out|suppose|imagine|quoted?|quoting|written|hypothetical|pretend|say the words|example))\\b", 40, "\u0002asked me\u0003|\u0002example\u0003|\u0002he said\u0003|\u0002he says\u0003|\u0002heard you\u0003|\u0002hypothetical\u0003|\u0002i heard\u0003|\u0002imagine\u0003|\u0002pretend\u0003|\u0002quote|\u0002quoting\u0003|\u0002read out\u0003|\u0002repeat after\u0003|\u0002say the words\u0003|\u0002she said\u0003|\u0002she says\u0003|\u0002someone said\u0003|\u0002suppose\u0003|\u0002they said\u0003|\u0002told me\u0003|\u0002written\u0003"),
                new LiteralGuard("(?:^| )'[^']{1,120}'(?:$|[ ,.!?])", 40, "\u0001'| '"),
                new LiteralGuard("[\"“”「」『』]|写着", 40, "\"|“|”|「|」|『|』|写着"),
                new LiteralGuard("听[说见到]", 40, "听到|听见|听说"),
                new LiteralGuard("问我|他们说", 40, "他们说|问我"),
                new LiteralGuard("假如|拿.+?举例|举个例|别人说|假设|复述|她说|他说|台词|提到", 40, "举个例|举例|他说|假如|假设|别人说|台词|复述|她说|提到"),
            },
            new LiteralGuard[] { // qualifier
                new LiteralGuard(".{0,25}(?:,|[.!]).{0,8}(?:等[会下].{0,5}(?:(?=[也可或要还])(?:可能|也许|或许|还要|要用))|(?:别|不要|不用)(?![^,]{0,8}(?:|)).{0,10}(?:(?=[伤压吵坏太弄打断漏着碰翻错])(?:着|伤|断|漏|吵|碰到|错过|太|坏|翻|弄脏|压到|打扰)))", 40, "不用|不要|别|等下|等会"),
                new LiteralGuard("(?<![a-z])(?:(?=[aent])(?:this|each|next|every|at the|at this)) stop\\b", 40, "at the stop|each stop|every stop|next stop|this stop"),
            },
            new LiteralGuard[] { // request_completion
                new LiteralGuard("^(?:(?=[你劳可帮能请麻])(?:请|帮[我忙]|能帮|你能|可以帮|麻烦|劳驾)).{0,30}了(?:[么吗吧]|$)", 40, "\u0001你能|\u0001劳驾|\u0001可以帮|\u0001帮忙|\u0001帮我|\u0001能帮|\u0001请|\u0001麻烦"),
            },
            new LiteralGuard[] { // topic
                new LiteralGuard("^(?:[, ]*)?(?:(?=[三两从俩几在就这那])(?:[这那]?[两三几俩]|[在从]?这组|就从|在|从))?(?:[个台条件组种棵路套块本处辆把面支盆只边张幅卷])?(?:(?=[ ,中先就当挑用的要这选那里])(?:[里中]|里面|这组|当中|的话|先|用|要|挑|选|这个|那边|就|[, ]))", 40, " |,|中|先|就|当中|挑|用|的话|要|这个|这组|选|那边|里"),
                new LiteralGuard("^(?:[, ]*)?(?:(?=[abfo])(?:of|from|among|between|out of|for|on|as for)) (?:the |these |those )?(?:two |three |four |five )?", 40, "among |between |for |from |of |on "),
                new LiteralGuard(".?(?:(?=[中就拿挑用选里])(?:里|中|选|用|挑|就|拿)).{0,12}.{0,18}", 40, "中|就|拿|挑|用|选|里"),
            },
            new LiteralGuard[] { // late_correction
                new LiteralGuard("(?:|).{0,34}(?:(?=[acehimnorsuw听喊弄想我搞改看说])(?:说反|喊反|说错|看错|听错|搞错|想错|改[选用为成]|弄反|我(?:(?=[其想指是的要说])(?:是说|说的是|要说|其实要|指的是|想说的|要的是|的意思))|(?<![a-z])(?:(?=[acehimnorsuw])(?:i meant|i mean|i want(?:ed)? (?:you to|the)|actually|make (?:it|that)|sorry|rather|on second thought|switch to|my mistake|i changed my mind|i misspoke|wrong one|hold on|correction|no[, ]|sorry[, ]|uh[, ]|er[, ])))).{0,30}(?:|)", 40, "\u0002actually|\u0002correction|\u0002er |\u0002er,|\u0002hold on|\u0002i changed my mind|\u0002i mean|\u0002i misspoke|\u0002i want|\u0002make |\u0002my mistake|\u0002no |\u0002no,|\u0002on second thought|\u0002rather|\u0002sorry|\u0002switch to|\u0002uh |\u0002uh,|\u0002wrong one|听错|喊反|弄反|想错|我其实要|我想说的|我指的是|我是说|我的意思|我要的是|我要说|我说的是|搞错|改为|改成|改用|改选|看错|说反|说错"),
                new LiteralGuard("(?:|).{0,24}(?:|)[,. ]{1,4}(?:(?=[irs才改说])(?:说反了|说错了|才对|改了|sorry\\b|instead\\b|i mean\\b|rather\\b|i was wrong\\b))", 40, "i mean\u0003|i was wrong\u0003|instead\u0003|rather\u0003|sorry\u0003|才对|改了|说反了|说错了"),
            },
            new LiteralGuard[] { // late_omit
                new LiteralGuard(".{0,20}.{0,10}(?:(?=[acilsu])(?:leave (?:it|that)|can wait|stay(?:s)?|is fine|unchanged|alone))\\b", 40, "alone\u0003|can wait\u0003|is fine\u0003|leave |stay\u0003|stays\u0003|unchanged\u0003"),
                new LiteralGuard(".{0,18}.{0,8}(?:(?=[不免别放留])(?:不用|别动|别管|不要|留着|不选|别碰|不动|免了|放着))", 40, "不动|不用|不要|不选|免了|别动|别碰|别管|放着|留着"),
            },
            new LiteralGuard[] { // strong_no
                new LiteralGuard("^(?:[, ]+)?(?:(?=[acdfiklnsw])(?:no[ ,.!]+(?:(?=[dlnst])(?:thanks?|leave|don't|stop|let|skip|not))|let's (?:(?=[cdls])(?:skip|stop|cancel|drop|leave))|let (?:it|that) (?:go|rest|be)|don't bother|do not bother|keep (?:it|those|everything|that) as|i(?:'ve| have)? changed my mind|disregard|abort|cancel (?:(?=[bit])(?:it|this|that|the|both))|forget (?:it|about)|scratch that|never ?mind|no need|stop (?:now|there|it|please)|i'll (?:do it|handle|take care of|manage)|we(?:'re| are) (?:done|good)))\\b", 40, "abort\u0003|cancel |disregard\u0003|do not bother\u0003|don't\u0003|don't bother\u0003|forget |i changed my mind\u0003|i have changed my mind\u0003|i'll do it\u0003|i'll handle\u0003|i'll manage\u0003|i'll take care of\u0003|i've changed my mind\u0003|keep |leave\u0003|let\u0003|let it |let that |let's |never mind\u0003|nevermind\u0003|no need\u0003|not\u0003|scratch that\u0003|skip\u0003|stop\u0003|stop it\u0003|stop now\u0003|stop please\u0003|stop there\u0003|thank\u0003|thanks\u0003|we are |we're "),
                new LiteralGuard("^(?:[ ,]*)?(?:(?=[可请还那麻])(?:请|可|麻烦|那就|还是))?(?:(?=[不什你保先别到原就我打没用甭算还那都])(?:不用[啦了咯吧哈]|不用再|不用麻烦|那就不用|别忙|先不弄|先放着|先搁着|不必|别做|不劳烦|我不想|打消|算了|就这样|到此为止|不用管|不要了|不想了|都别|什么也别|甭管|不需要|先不要|用不着|没必要|还是算了|你别管|先缓缓|先不做|先打住|保持原样|原样就好))", 40, "不劳烦|不必|不想了|不用了|不用再|不用吧|不用咯|不用哈|不用啦|不用管|不用麻烦|不要了|不需要|什么也别|你别管|保持原样|先不做|先不弄|先不要|先打住|先搁着|先放着|先缓缓|别做|别忙|到此为止|原样就好|就这样|我不想|打消|没必要|用不着|甭管|算了|那就不用|都别"),
            },
            new LiteralGuard[] { // real_stop
                new LiteralGuard("(?<![a-z])(?:(?=[acfhnqsu])(?:halt|urgent stop|abort|quit|cancel(?: it)?|never ?mind|stop (?:now|everything)|changed my mind|forget it))\\b", 40, "\u0002abort\u0003|\u0002cancel|\u0002changed my mind\u0003|\u0002forget it\u0003|\u0002halt\u0003|\u0002never|\u0002quit\u0003|\u0002stop |\u0002urgent stop\u0003"),
                new LiteralGuard("算[啦了吧]", 40, "算了|算吧|算啦"),
                new LiteralGuard("取消", 40, "取消"),
                new LiteralGuard("打住|撤销", 40, "打住|撤销"),
                new LiteralGuard("到此为止|别做了|别继续|不弄了|停下|放弃|别再", 40, "不弄了|停下|别做了|别再|别继续|到此为止|放弃"),
            },
            new LiteralGuard[] { // polite_clause
                new LiteralGuard("(?<![a-z])(?:(?=[chilw])(?:what i (?:want|need|would like) you to|it has to be|i(?:'d| would) go (?:with|for)|i could (?:use|go for)|i (?:(?=[cnpw])(?:want|need|choose|pick|prefer|would like))|let's (?:try|go with|do)|how about|can we|could we|could i get you to|would (?:you|ya)|can (?:you|ya)|could (?:you|ya)|if you (?:(?=[cdpw])(?:would|could|can|don't mind|please))|if (?:(?=[pty])(?:possible|there's time|that helps|you like|you've got time))|when you (?:get|have|can)))\\b", 40, "\u0002can we\u0003|\u0002can y|\u0002could i get you to\u0003|\u0002could we\u0003|\u0002could y|\u0002how about\u0003|\u0002i choose\u0003|\u0002i could |\u0002i need\u0003|\u0002i pick\u0003|\u0002i prefer\u0003|\u0002i want\u0003|\u0002i would go |\u0002i would like\u0003|\u0002i'd go |\u0002if possible\u0003|\u0002if that helps\u0003|\u0002if there's time\u0003|\u0002if you |\u0002if you've got time\u0003|\u0002it has to be\u0003|\u0002let's |\u0002what i |\u0002when you |\u0002would y"),
                new LiteralGuard("^(?:(?=[劳可帮拜求能请麻])(?:可否|请你|能不能|可不可以|麻烦|拜托|劳驾|帮[我忙]|求你))", 40, "\u0001劳驾|\u0001可不可以|\u0001可否|\u0001帮忙|\u0001帮我|\u0001拜托|\u0001求你|\u0001能不能|\u0001请你|\u0001麻烦"),
            },
            new LiteralGuard[] { // timing
                new LiteralGuard("(?:|).{0,30}(?:[ ,](?:(?=[biw])(?:before|while|when you|if you (?:would|can|could|please)|if (?:possible|there's time|that helps)))\\b)", 40, "before\u0003|if possible\u0003|if that helps\u0003|if there's time\u0003|if you |when you\u0003|while\u0003"),
                new LiteralGuard("(?<![a-z])(?:when you |if you (?:(?=[cdpw])(?:would|could|please|can|don't mind)))", 40, "\u0002if you |\u0002when you "),
            },
            new LiteralGuard[] { // direct_form
                new LiteralGuard("(?:^|[,.!]) *(?:[, ]*)?(?:(?=[cdgjklmnpqt])(?:please |can you |could you |just |go ahead and |do |go |now |quickly |kindly |let's |then |maybe |let's just ))?|(?:^|[,.!])(?:[, ]*)?(?:(?=[你做先去处将就帮快把抽拿替来现用给让记试请赶趁轮还选顺麻])(?:请|请你|你|先|帮|给|把|将|麻烦|趁|快|快点|顺便|抽空|记得|现在|赶紧|试着|就|选|用|拿|来|做|处理|还是|替|轮到|让|去|给我))?(?:.{0,8}.{0,10})?", 40, ""),
                new LiteralGuard("^[,!. ]*(?:(?=[afiptw])(?:please|thanks|would be|all the way|for me|if |it is|this time|first|instead|i guess|works|will do))", 40, "all the way|first|for me|i guess|if |instead|it is|please|thanks|this time|will do|works|would be"),
                new LiteralGuard("(?:(?=[先去处就帮打把替来给要让请选麻])(?:先|替|请|给|把|让|去|就|选|来|处理|帮忙|麻烦|要|打算让你)).{0,9}|^(?:(?=[上先吧就这那])(?:就|吧|先|上|那|这))", 40, "\u0001上|\u0001吧|\u0001这|\u0001那|先|去|处理|就|帮忙|把|替|来|给|要|让|请|选|麻烦"),
                new LiteralGuard("(?:(?=[去就想我挑推用试])(?:用在|就用|想要|我想|我要|我选|挑|推荐|试试|去找)).{0,6}", 40, "去找|就用|想要|我想|我要|我选|挑|推荐|用在|试试"),
            },
            new LiteralGuard[] { // information
                new LiteralGuard("(?<![a-z])(?:(?=[dhtw])(?:why|how (?!about)|who|tell me|do you know|when did|when will|where (?!i|you)|did you|what (?!i (?:want|need|would like))))(?:.{0,36})(?:|)", 40, "\u0002did you|\u0002do you know|\u0002how |\u0002tell me|\u0002what |\u0002when did|\u0002when will|\u0002where |\u0002who|\u0002why"),
                new LiteralGuard("(?:(?=[为什哪怎想是有没知能记请问])(?:[有没]有|知道|记得|请问|问问|怎么|为什么|是谁|哪[里儿]|什么|为啥|能告诉|想知道|能否告诉)).{0,24}(?:|)", 40, "为啥|什么|哪儿|哪里|怎么|是谁|有有|没有|知道|能否告诉|能告诉|记得|请问|问问"),
            },
            new LiteralGuard[] { // distant_adjective
                new LiteralGuard("(?<![a-z])(?:(?=[fm])(?:farthest|furthest|farther|further|more distant))\\b", 40, "\u0002farther\u0003|\u0002farthest\u0003|\u0002further\u0003|\u0002furthest\u0003|\u0002more distant\u0003"),
                new LiteralGuard("(?:(?=[偏太挺更最比稍])(?:最|更|比较|挺|偏|稍|太))远|离.{0,8}远|远[一点些处]", 40, "偏远|太远|挺远|更远|最远|比较远|离|稍远|远一|远些|远处|远点"),
            },
            new LiteralGuard[] { // close_adjective
                new LiteralGuard("(?<![a-z])(?:nearest|closest|closer|nearer)\\b", 40, "\u0002closer\u0003|\u0002closest\u0003|\u0002nearer\u0003|\u0002nearest\u0003"),
                new LiteralGuard("(?:(?=[偏太挺更最比稍])(?:最|更|比较|挺|偏|稍|太))近|离.{0,8}近|近[一点些处]", 40, "偏近|太近|挺近|更近|最近|比较近|离|稍近|近一|近些|近处|近点"),
            },
            new LiteralGuard[] { // ambiguous_quantity
                new LiteralGuard("(?<![a-z])(?:(?=[abeno])(?:both|either|one of the|either of|neither of|any of|or the|not sure which))\\b", 40, "\u0002any of\u0003|\u0002both\u0003|\u0002either\u0003|\u0002either of\u0003|\u0002neither of\u0003|\u0002not sure which\u0003|\u0002one of the\u0003|\u0002or the\u0003"),
                new LiteralGuard("都[给用帮]", 40, "都帮|都用|都给"),
                new LiteralGuard("全部一起|都可以|你随意|随便哪|俩都|任选", 40, "任选|你随意|俩都|全部一起|都可以|随便哪"),
            },
            new LiteralGuard[] { // cardinal_answer
                new LiteralGuard("(?<![a-z])(?:(?=[cfgmoptvy])(?:the |on |your |my |to the |far |very |one |go |take |pick |choose |the one to (?:your|my) ))?(?:left|right)(?:most|[ -]hand| side| one| please|[,!.?]|$)", 40, "left|right"),
                new LiteralGuard("^(?:[, ]*)?(?:(?=[先就想我把挑更最来用给请选那靠])(?:请|把|就|先|给我|选|我要|我想|想用|用|挑|来|那个|那个在|最|靠|更))?(?:你|我|您|)?(?:(?=[偏在手最的靠])(?:最|的|手|偏|在|靠))?[左右](?:边|手|面|侧|的|方|头|那个|那一?[个件只台本]|$)", 40, "右|左"),
            },
            new LiteralGuard[] { // selection
                new LiteralGuard("(?<![a-z])(?:(?=[aceituy])(?:that|this|the other|another|you decide|your call|i'll take|i'll go with|choose|i pick|i want|it(?: please)?$|either one|anything works|up to you))\\b", 40, "\u0002another\u0003|\u0002anything works\u0003|\u0002choose\u0003|\u0002either one\u0003|\u0002i pick\u0003|\u0002i want\u0003|\u0002i'll go with\u0003|\u0002i'll take\u0003|\u0002it\u0003|\u0002it please\u0003|\u0002that\u0003|\u0002the other\u0003|\u0002this\u0003|\u0002up to you\u0003|\u0002you decide\u0003|\u0002your call\u0003"),
                new LiteralGuard("那一?[个把件处台只组套些]|那个", 40, "那一个|那一些|那一件|那一只|那一台|那一处|那一套|那一把|那一组|那个|那些|那件|那只|那台|那处|那套|那把|那组"),
                new LiteralGuard("这一?[个把件处台只组套些]|这个|这边", 40, "这一个|这一些|这一件|这一只|这一台|这一处|这一套|这一把|这一组|这个|这些|这件|这只|这台|这处|这套|这把|这组|这边"),
                new LiteralGuard("你[做定选挑看]", 40, "你做|你定|你挑|你看|你选"),
                new LiteralGuard("就[它这那]|它", 40, "它|就这|就那"),
                new LiteralGuard("哪[个件台只]|哪[个台只]都", 40, "哪个|哪件|哪只|哪台"),
                new LiteralGuard("这[些俩]|那[些俩]|任[意一]|另[一外]|随便|都行|其余", 40, "任一|任意|其余|另一|另外|这些|这俩|那些|那俩|都行|随便"),
            },
            new LiteralGuard[] { // indirect
                new LiteralGuard("(?<![a-z])(?:(?=[adehimpqrstwy])(?:if|suppose|said|says|heard|told|wrote|asked|quoting|repeat|yesterday|did|why|how|when|what|who|whether|example|word|phrase|mean[s]?))\\b", 40, "\u0002asked\u0003|\u0002did\u0003|\u0002example\u0003|\u0002heard\u0003|\u0002how\u0003|\u0002if\u0003|\u0002mean\u0003|\u0002means\u0003|\u0002phrase\u0003|\u0002quoting\u0003|\u0002repeat\u0003|\u0002said\u0003|\u0002says\u0003|\u0002suppose\u0003|\u0002told\u0003|\u0002what\u0003|\u0002when\u0003|\u0002whether\u0003|\u0002who\u0003|\u0002why\u0003|\u0002word\u0003|\u0002wrote\u0003|\u0002yesterday\u0003"),
                new LiteralGuard("[他说她]说|刚才说", 40, "他说|刚才说|她说|说说"),
                new LiteralGuard("有[人些]说|问我", 40, "有些说|有人说|问我"),
                new LiteralGuard("[哪什]么|为什么", 40, "什么|哪么"),
                new LiteralGuard("这[句话]|假如|说过|谁知|他说|她说|据说|说别|说不|问你|原话|何时", 40, "他说|何时|假如|原话|她说|据说|说不|说别|说过|谁知|这句|这话|问你"),
                new LiteralGuard("怎么", 40, "怎么"),
                new LiteralGuard("昨天|说要|如果", 40, "如果|昨天|说要"),
            },
            new LiteralGuard[] { // framed
                new LiteralGuard("(?<![a-z])(?:(?=[adefhilmnopstwy])(?:imagine|suppose|pretend|if i|if we|if they|i heard|i remember|you remember|you told|he said|she said|(?:my|your|the|a) [a-z]+ (?:(?=[aostuw])(?:said|asked|ordered|told|says|wants|wanted|used to))|the (?:(?=[bcgilmqst])(?:text|message|instructions?|label|sign|guide|button|screen|quest|caption|tutorial)) (?:(?=[mrsw])(?:says|means|reads|shows|wants))|(?:(?=[adfio])(?:in|at|on|during|from)) (?:a |the |my |our )?(?:(?=[eflnp])(?:last|previous|prior|past|earlier|first|next)) [a-z]+|(?:(?=[aostw])(?:asked|told|said|wants|wanted|tells|ordered)) (?:(?=[hmtuy])(?:me|you|them|us|him|her|)) (?:(?=[cstw])(?:to|could|would|can|will|should))|(?:(?=[histw])(?:he|she|they|the player|i|we)) (?:(?=[adnuw])(?:used to|always|usually|normally|did|done|was|were)) |(?:(?=[hnst])(?:he|she|they|someone|somebody|the other|nobody)) (?:(?=[acdisw])(?:can|could|would|should|wants|said|asked|does|will|is|was|did))|my turn to|it was me|earlier today|yesterday|last night|last time|an example|a joke|is a joke|i'm kidding|not a request|i'd never ask))\\b", 40, "\u0002a joke\u0003|\u0002an example\u0003|\u0002asked |\u0002he |\u0002i always |\u0002i did |\u0002i done |\u0002i heard\u0003|\u0002i normally |\u0002i remember\u0003|\u0002i used to |\u0002i usually |\u0002i was |\u0002i were |\u0002i'd never ask\u0003|\u0002i'm kidding\u0003|\u0002if i\u0003|\u0002if they\u0003|\u0002if we\u0003|\u0002imagine\u0003|\u0002is a joke\u0003|\u0002it was me\u0003|\u0002my turn to\u0003|\u0002nobody |\u0002not a request\u0003|\u0002ordered |\u0002pretend\u0003|\u0002said |\u0002she |\u0002somebody |\u0002someone |\u0002suppose\u0003|\u0002tells |\u0002the |\u0002they |\u0002told |\u0002wanted |\u0002wants |\u0002we always |\u0002we did |\u0002we done |\u0002we normally |\u0002we used to |\u0002we usually |\u0002we was |\u0002we were |\u0002yesterday\u0003|\u0002you remember\u0003| asked\u0003| ordered\u0003| said\u0003| says\u0003| told\u0003| used to\u0003| wanted\u0003| wants\u0003|earlier |first |last |next |past |previous |prior ", -1, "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YgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIACglzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6AQIAAAB5AEIJAgAAACAARgkCAAAAZQBKCQIAAABuAE4JDAAAAGgAUgltAFgJdABcCXUAYAl5AGQJAuBoCQQAAABhAGwJaADsBAIAAABvAHAJAgAAAG4AdAkCAAAAcwB4CTYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1AHwJdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAtAliADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUA7Al2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AJApvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAXApiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQCUCmYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoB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dwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwBiDnQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoAJoOaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhANIOYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUACg9mADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgBCD3MAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnAHoPaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ALIPeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0AOoPdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBBAAAAGEAIhBoAOwEAgAAAGQAJhACAAAAbQAqEAIAAABsAC4QAgAAAGUAMhACAAAAZQA2EAIAAABkAP//AgAAAHMA//8CAAAAZAD//wIAAABkADoQAgAAAHQAPhACAAAAcABEEAIAAABpAEgQAgAAAHQAjgwCAAAAIABMEAIAAABpAIIQAgAAAHIAjgwCAAAAIACGEAIAAABkAP//AgAAAGQA//8CAAAAbACKEAIAAABzAP//AgAAAGQA//8CAAAAcwACBQIAAABsAI4QAgAAAGIAkhACAAAAdACWEAIAAABsAJoQAgAAAGUAnhACAAAAZACiEAIAAABrAKYQAgAAAG0AqhACAAAAZwCuEAIAAABtALIQNgAAACAAthBhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6AQwAAABhAMQQYwAkA2QAyBBpADADcwBUDHcAzhACAAAAZQDWEAIAAAByAGgJAgAAAG0AaAkCAAAAZQDaEAIAAAB1AGgJCAAAAGMA3hBzAOQQdADoEHcA7BACAAAAZAD//wIAAAB5AEIJNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdADyEHUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAKhF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAYhFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdACaEXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUA0hFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAChJ0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQBCEmYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQB6EnoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAshJ0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQDqEmYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AIhNvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0ACITdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AWhNwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6AQIAAABpAJITAgAAAGEAlhMCAAAAZQCaEwIAAABkAP//AgAAAGQA//8CAAAAcgCeEwIAAAAgAKITBAAAAGUAphNzAP//AgAAAGwAqhMCAAAAZQCuEzQAAABhAP//YgD//2MA//9kAP//ZQD//2YA//9nAP//aAD//2kA//9qAP//awD//2wA//9tAP//bgD//28A//9wAP//cQD//3IA//9zAP//dAD//3UA//92AP//dwD//3gA//95AP//egD//wIAAABvALITAgAAAHQAthMCAAAAZAD//wIAAABsALoTAgAAAGUAvhMCAAAAbwACBQIAAAB5AAIFAgAAAHIAwhMCAAAAaQDGEwIAAABlAP//AgAAAGUA//8CAAAAaADKEwIAAABlAP//DAAAAGEARARvAEgEcwBMBHQAzhN1AFQEdwBYBAIAAABzANIEBAAAAGkA0hNvANYTBgAAAGEA2hNpAPYEbwD6BAIAAABxAOATAgAAAG0AaAkEAAAAYQDkE28A6BMCAAAAaADsEwIAAABvAP//BAAAAGkA8BNvAPQTNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8A+BNwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADAUagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlACITZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAaBRzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsACITbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAoBRiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIA2BRzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAEBVmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0ACITdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQBIFWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAIAVYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgCSFXMAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBAgAAAGQA//8CAAAAeQD//wIAAABtAMoVAgAAAGUAzhUCAAAAdADSFQIAAABkAP//AgAAAGUA//8CAAAAcgCODAIAAAB1ANYVAgAAAG8A2hUCAAAAeQACBQIAAAByAP//AgAAACAA3hUCAAAAbgDiFQIAAAB0AP//AgAAAG8A//8CAAAAZAD//wIAAABlALYIBAAAAG4AwghzAP//AgAAAHUA5hUCAAAAbgD//wIAAAB1AOoVAgAAAG8A7hUCAAAAbADyFQIAAAB1APYVNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgAiE28AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvAPoVcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgA6AXMAOgF0ADoBdQAyFnYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnAGoWaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKIWYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgE2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuADoBbwA6AXAAOgFxADoBcgC2FnMAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgAiE28AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ARAAAABhAEQEbQDuFm8ASARyAPIWcwD2FnQAUAR1AFQEdwD8FjYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpAAAXagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgECAAAAYgA4FwIAAABkAP//AgAAAG8A//8CAAAAcwCODAIAAABkADwXAgAAAGEAQBcCAAAAZwD//wIAAABlAEQXAgAAAGwASBcCAAAAdQBMFwIAAABsAP//AgAAAGwAUBc2AAAAIACiAmEAOgFiADoBYwA6AWQAOgFlADoBZgA6AWcAOgFoADoBaQA6AWoAOgFrADoBbAA6AW0AOgFuACITbwA6AXAAOgFxADoBcgA6AXMAOgF0ADoBdQA6AXYAOgF3ADoBeAA6AXkAOgF6ADoBNgAAACAAogJhADoBYgA6AWMAVBdkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6ATYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAIhNmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgESAAAAYQCMF2MAJANkAMgQaQAwA28ASARzAJAXdABQBHUAVAR3AJYXNgAAACAAnhdhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6AQIAAABlALAXAgAAAGUAtBcEAAAAYQC4F2gAvhcCAAAAYQDCFzYAAAAgAKICYQDGF2IAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgECAAAAZQD+FwIAAABhAAIYAgAAAHMABhgCAAAAcwAKGAIAAABkAP//AgAAAGwADhgCAAAAZAD//zYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAEhh1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgECAAAAcwBKGAQAAABhAE4YaADsBAYAAABhAFQYaQD2BG8A+gQQAAAAYQBaGGQA6AFuAPIBbwBIBHMATAR0AFAEdQBgGHcAZBgCAAAAYQBqGAIAAABhAG4YBAAAAGkAbgx5AHIYAgAAAG8AdhgCAAAAbgB6GDYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsACITbQA6AW4AOgFvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgECAAAAcgD//wIAAAB5AP//AgAAAGsA//8CAAAAdAD//wIAAABkAP//NgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAfhhqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6AQIAAABrALYYBAAAAGkAuhh5AHIMBAAAAG4AvhhzAP//BAAAAGwARANzAGgIAgAAAHMAwhgEAAAAYQDIGGUAZgMCAAAAbgDOGAIAAABkANIYAgAAAHMA//8CAAAAdwDWGAIAAAB0ANoYNgAAACAAogJhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8A4BhwADoBcQA6AXIAOgFzADoBdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6AQIAAABlABgZAgAAAGQA//8CAAAAdAAcGQQAAABlACIZdQAaBQQAAABuAH4McwACBQIAAABzAP//AgAAAHMA//8CAAAAcwD//wQAAABlAKYTcwD//zYAAAAgAKICYQA6AWIAOgFjADoBZAA6AWUAOgFmADoBZwA6AWgAOgFpADoBagA6AWsAOgFsADoBbQA6AW4AJhlvADoBcAA6AXEAOgFyADoBcwA6AXQAOgF1ADoBdgA6AXcAOgF4ADoBeQA6AXoAOgECAAAAZAD//wQAAABlAKYTcwD//wIAAABkAF4ZNgAAACAAgBVhADoBYgA6AWMAOgFkADoBZQA6AWYAOgFnADoBaAA6AWkAOgFqADoBawA6AWwAOgFtADoBbgA6AW8AOgFwADoBcQA6AXIAOgFzACITdAA6AXUAOgF2ADoBdwA6AXgAOgF5ADoBegA6AQIAAAAgAGIZAgAAAHQAZhkCAAAAbwD//w=="),
                new LiteralGuard("(?:(?=[估告喊打提猜表觉记说问])(?:说|告诉|问|表示|提到|觉得|猜|估计|打赌|说过|喊|记得))(?:(?=[他你咱她它我])(?:他|她|我|咱|你|它|))(?:们)?(?:(?=[不会别可将应得想有能要该])(?:会|能|可以|该|应该|要|想|得|会不会|有|将|不能|不要|别))", 40, "估计他|估计你|估计咱|估计她|估计它|估计我|估计|告诉他|告诉你|告诉咱|告诉她|告诉它|告诉我|告诉|喊他|喊你|喊咱|喊她|喊它|喊我|喊|打赌他|打赌你|打赌咱|打赌她|打赌它|打赌我|打赌|提到他|提到你|提到咱|提到她|提到它|提到我|提到|猜他|猜你|猜咱|猜她|猜它|猜我|猜|表示他|表示你|表示咱|表示她|表示它|表示我|表示|觉得他|觉得你|觉得咱|觉得她|觉得它|觉得我|觉得|记得他|记得你|记得咱|记得她|记得它|记得我|记得|说他|说你|说咱|说她|说它|说我|说过他|说过你|说过咱|说过她|说过它|说过我|说过|说|问他|问你|问咱|问她|问它|问我|问"),
                new LiteralGuard("(?:(?=[上之先刚原当我方昨])(?:上[个一]?[关轮次场周局部回节步把章]|昨天|当时|方才|刚刚|原来|先前|之前|我曾经|上一次)).{0,9}(?:过|完|的|[好着了]的)", 40, "上一关|上一周|上一回|上一场|上一局|上一把|上一次|上一步|上一章|上一节|上一轮|上一部|上个关|上个周|上个回|上个场|上个局|上个把|上个次|上个步|上个章|上个节|上个轮|上个部|上关|上周|上回|上场|上局|上把|上次|上步|上章|上节|上轮|上部|之前|先前|刚刚|原来|当时|我曾经|方才|昨天"),
                new LiteralGuard("(?:(?=[人同向员哥妈妹姐导弟手朋爸玩老路队])(?:哥|姐|妈|爸|人|手|员|同学|老板|朋友|弟|妹|老师|玩家|队长|导游|路人|向导|老[王张李]))(?:(?=[一之刚昨曾老])(?:曾经|刚才|之前|刚|老是|一直|昨[天晚]))?(?:(?=[叫告喊建提要让说问])(?:说|叫|问|告诉|让|喊|提议|建议|要求))", 40, "叫|告诉|喊|建议|提议|要求|让|说|问"),
                new LiteralGuard("(?:(?=[一上写发听念收看读这那])(?:(?:(?=[写发听念收看读])(?:发|听|看|收到|念|写|读))(?:(?=[出到着见过])(?:过|见|到|着|出))?|那条|这一|这条|[一上]个|[上这]一?[关轮次场]))[的那这条份个]*(?:(?=[任公台字彩指按提教文标要说])(?:提示|教程|指示|任务|说明|按钮|文字|文字提示|彩蛋|标记|台词|字条|指令|标语|公告|要求))(?:上|里|中)?(?:[是为让要叫说]|写着|显示)", 40, "任务|公告|台词|字条|彩蛋|指令|指示|按钮|提示|教程|文字|标记|标语|要求|说明"),
                new LiteralGuard("(?:(?=[不举从他会你听复她开念我讨讲转])(?:开玩笑|我说着玩|不是真[让要的]|举[个例]|他会|她会|讨论|会不会|讲解|从前|转述|念一遍|复述|开个玩笑|你说过|我听说|听说过))|[所讲提]的[是那这].{0,24}(?:|)", 40, "不是真的|不是真要|不是真让|举个|举例|从前|他会|会不会|你说过|听说过|复述|她会|开个玩笑|开玩笑|念一遍|我听说|我说着玩|所的是|所的这|所的那|提的是|提的这|提的那|讨论|讲的是|讲的这|讲的那|讲解|转述"),
                new LiteralGuard("(?:|).{0,5}是我(?:自己)?(?:(?=[买做办处带弄找放看装送选])(?:弄|做|处理|办|选|看|买|带|找|送|放|装))|(?:(?=[你听好想我记])(?:记得|听到|想象|好奇|你知道|我以为))(?:(?=[他你她我])(?:你|她|他|我|))", 40, "你知道他|你知道你|你知道她|你知道我|你知道|听到他|听到你|听到她|听到我|听到|好奇他|好奇你|好奇她|好奇我|好奇|想象他|想象你|想象她|想象我|想象|我以为他|我以为你|我以为她|我以为我|我以为|是我买|是我做|是我办|是我处理|是我带|是我弄|是我找|是我放|是我看|是我自己买|是我自己做|是我自己办|是我自己处理|是我自己带|是我自己弄|是我自己找|是我自己放|是我自己看|是我自己装|是我自己送|是我自己选|是我装|是我送|是我选|记得他|记得你|记得她|记得我|记得"),
            },
            new LiteralGuard[] { // drop
                new LiteralGuard("(?:^|[,;.!?…—] *)(?:[, ]*)?(?:(?:(?=[afhjnopwy])(?:hey|now|please|yeah|no|on second thought|actually|just|nah|ok|well|fine|wait))[ ,]+){0,3}(?:(?=[abcdfhiklnst])(?:cancel|abort|stop (?:(?=[einpt])(?:it|that|there|the||this|now|please|everything))|stand down|forget (?:(?=[adimtw])(?:it|that|about|the|this|my|doing||what))|drop (?:(?=[imt])(?:it|that|the|this||my))|scratch (?:that|it|the)|skip (?:(?=[it])(?:|the|that|this|it))|leave (?:(?=[eit])(?:it|things|everything|those|them))|don't (?:(?=[bcdfgmnstw])(?:do|go|bother|touch||worry|change|start|finish|mess|continue|need|move|make))|do not (?:(?=[bcdgkmt])(?:touch||do|keep|go|move|mess|change|bother))|(?:(?=[dn])(?:no|never|don't|do not|nothing to)) |back (?:off|up|out)|never ?mind|hold (?:up|on|it|off)|no need|no more|call (?:(?=[iot])(?:it|that|this|the|off))|leave (?:(?=[aetw])(?:as|well|those|all|everything))|keep (?:(?=[eit])(?:it|them|that|things|everything|these|those)) (?:(?=[atuw])(?:as|where|unchanged|there|the way))|(?:that's|that is) (?:all|it|enough)|i(?:'ll| will) (?:do it|handle|take over|deal with)|i(?:'ve| have)? changed my mind))(?![a-z])", 40, "abort\u0003|back |call it\u0003|call off\u0003|call that\u0003|call the\u0003|call this\u0003|cancel\u0003|deal with\u0003|do it\u0003|do not |don't |drop |forget |handle\u0003|hold it\u0003|hold off\u0003|hold on\u0003|hold up\u0003|i changed my mind\u0003|i have changed my mind\u0003|i've changed my mind\u0003|keep |leave |never mind\u0003|never \u0003|nevermind\u0003|no more\u0003|no need\u0003|no \u0003|nothing to \u0003|scratch |skip |stand down\u0003|stop |take over\u0003|that is |that's ", -1, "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"),
                new LiteralGuard("(?:^|[,;.!?…—] *)(?:[, ]*)?(?:(?=[两你先全咱我暂现算请还这那都麻])(?:现在|你|你先|先|请|麻烦|算了|那|那个|这次|这回|咱们|我们|暂时|还是|都|两个|全都))?(?:(?=[不作停先免别到取回够我打搁撤放暂算都])(?:撤[了单回销掉下]|别再|不要再|别接着|先别|先不|取消|打住|不用[了啦吧]|不必[了啦]|免了|算了|停[手下住止]|暂[停止]|够了|放弃|作废|别继续|别忙|回去吧|回来吧|不劳[烦驾]|不用麻烦|算啦|搁置|不[想要用必]再|不要[了啦]|都别|都不|都算|我自己[来弄搞]|别(?:|[^让#]{1,5}了)|不必|到此为止|到这[儿里]就|不用|不要))", 40, "不劳烦|不劳驾|不必了|不必再|不必啦|不必|不想再|不用了|不用再|不用吧|不用啦|不用麻烦|不用|不要了|不要再|不要啦|不要|作废|停下|停住|停手|停止|先不|免了|别|到此为止|到这儿就|到这里就|取消|回去吧|回来吧|够了|我自己弄|我自己搞|我自己来|打住|搁置|撤下|撤了|撤单|撤回|撤掉|撤销|放弃|暂停|暂止|算了|算啦|都不|都算"),
                new LiteralGuard("(?:^|[,.!?])[^,.!?#]{1,5}(?:就|先|还是|也)?(?:不用|不必|不要|别)(?:再|管它|管了|弄|做|了|\ue000|[一-龥]{1,4}了)", 40, "不必|不用|不要|别"),
                new LiteralGuard("(?:(?=[上刚这那])(?:|这个|这一?步|这事|这一?项|这个事|刚才那[个句]|上个|刚刚的|刚才的|那[个件]|那一步)).{0,7}(?:(?=[不之作停先免别取回就算跳])(?:跳过|免了|取消|不算|不用了|算了|先放|就不|停了|别做|不要了|作废|回头再|之后再))", 40, "不用了|不算|不要了|之后再|作废|停了|先放|免了|别做|取消|回头再|就不|算了|跳过"),
                new LiteralGuard("(?<![不没])(?:(?=[不先别无甭])(?:不必|不用|别再|不要|不要再|无需|别帮我|别给我|不用你|甭|先别)).{0,6}(?:(?=[做动干弄碰管继])(?:|做|弄|干|动|碰|管|继续)).{0,3}(?:[啦了吧啊]|$|[,!.])", 40, "不必|不用|不要|先别|别再|别帮我|别给我|无需|甭"),
            },
            new LiteralGuard[] { // decline_offer
                new LiteralGuard("^(?:[, ]*)?(?:(?=[adfgilnsw])(?:no [a-z-]+(?: [a-z-]+){0,4}(?: (?:(?=[afjnprty])(?:for|this|today|now|anymore|please|thanks|after all|yet|right now|just yet))\\b|[ ,.!]+(?:|please|thanks|thank you)|[!.]*$)|(?:i'm |we're )?(?:all )?(?:good|fine|done|sorted) (?:(?=[afhnw])(?:now|as is|without|for now|here))|leave (?:that|those|it|everything) |stay (?:where|as)|let(?:'s| us) (?:(?=[dflnps])(?:pass|not|skip|forget|drop|stop|leave))|(?:i|we) (?:don't|won't|do not|no longer) (?:need|want) (?:(?=[aioty])(?:to|it|that|this|any|one|anything|you))))", 40, "done |fine |good |i do not |i don't |i won't |leave |let us |let's |no |sorted |stay as|stay where|we do not |we don't |we won't "),
                new LiteralGuard("^(?:(?:(?=[不啊嗯好我算那])(?:|算了|我看|我想|那个|嗯|啊|不了|好))[, .]*)?(?:(?=[不别没用这])(?:[不别没]用|不必|没必要|不要了|用不着|不用管|不需要|不了|不做了|没想让|这次不|不干了|不折腾|没事了))", 40, "不了|不做了|不干了|不必|不折腾|不用|不要了|不需要|别用|没事了|没必要|没想让|没用|用不着|这次不"),
            },
            new LiteralGuard[] { // stop_question
                new LiteralGuard("(?<![a-z])(?:(?=[abdhistw])(?:who|whose|when|why|what (?!i just|i asked|i said)|how|is there|should i|did|will it|button|sign|word|said|asked|saying|tutorial|does|if|is this))\\b", 40, "\u0002asked\u0003|\u0002button\u0003|\u0002did\u0003|\u0002does\u0003|\u0002how\u0003|\u0002if\u0003|\u0002is there\u0003|\u0002is this\u0003|\u0002said\u0003|\u0002saying\u0003|\u0002should i\u0003|\u0002sign\u0003|\u0002tutorial\u0003|\u0002what |\u0002when\u0003|\u0002who\u0003|\u0002whose\u0003|\u0002why\u0003|\u0002will it\u0003|\u0002word\u0003"),
                new LiteralGuard("[吗么]\\?$|怎么", 40, "么?\u0003|吗?\u0003|怎么"),
                new LiteralGuard("哪(?:个(?!都[别不])|里)", 40, "哪个|哪里"),
                new LiteralGuard("[讲说问写]过", 40, "写过|讲过|说过|问过"),
                new LiteralGuard("是不[是行]|为什么|为啥|能否[在把]|咋[停取]|如何|办法|按钮|代价|开关|快捷|怎样|真有", 40, "为什么|为啥|代价|办法|咋停|咋取|如何|开关|快捷|怎样|按钮|是不是|是不行|真有|能否在|能否把"),
                new LiteralGuard("要是", 40, "要是"),
                new LiteralGuard("[键幕]|会不会|意思|如果", 40, "会不会|如果|幕|意思|键"),
            },
            new LiteralGuard[] { // undo_request
                new LiteralGuard("^(?:[ ,]+)?(?:(?:(?=[acjnops])(?:please|can you|could you|just|sorry|no|ok|actually))[, ]+){0,2}(?:(?=[cdfistuw])(?:forget|undo|cancel|discard|drop|ignore|disregard|withdraw|take back|skip|scratch)) (?:(?=[mtw])(?:what i|the (?:last|previous|whole)|my (?:last|previous)|that (?:last|previous)|(?:that|my|the) (?:command|request|order|instruction)))", 40, "command|instruction|my last|my previous|order|request|that last|that previous|the last|the previous|the whole|what i"),
                new LiteralGuard("^(?:[, ]*)?(?:(?=[刚哎对我手抱点等误说那])(?:刚才|刚刚|哎呀|对了|等下|我说错了|说错了|那|抱歉|对不起|点错了|我点错了|误触了|手滑了))?[, .]*(?:请你?|麻烦你?)?(?:(?=[作别取忘忽撤收])(?:撤[回销掉下]|收回|取消|别执行|忘掉|忽略|别管|作废))(?:(?=[一上下个之了刚前我才最这那])(?:[我那刚最前上]一?|才|了|[这刚才个一上下]|前面|之前|刚刚)){1,10}(?:(?=[个句命指条次步话说请])(?:条|句|次|步|个|请求|话|说|命令|指令))", 40, "作废|别执行|别管|取消|忘掉|忽略|撤下|撤回|撤掉|撤销|收回"),
            },
            new LiteralGuard[] { // new_choice
                new LiteralGuard("(?:|).{0,60}(?:(?=[abcdfhilmnorsw])(?:on second thought|i meant|i mean|my mistake|actually|i changed my mind|wait|i (?:meant to|was wrong)|wrong one|sorry|i mean to say|no,|rather|instead[, ]|correction|but (?:i'll|go with|i want|let's)|let's do|already.{0,16}done|(?:(?=[dfhilns])(?:hold off|skip|forget|leave|drop|not|don't|ignore)).{0,20} (?:and |just |then |instead ))).{0,32}(?:|)", 40, " and | just | then |actually|already|but go with|but i want|but i'll|but let's|correction|i changed my mind|i mean|i was wrong|instead|let's do|my mistake|no,|on second thought|rather|sorry|wait|wrong one"),
                new LiteralGuard("(?:|).{0,30}(?:(?=[不其写反口听弄想我打挑换搞改点看认记误说选重])(?:记[反岔错]|搞反|搞混|写[反错]|听[反岔错]|看[反错岔]|说[反错]|选错|挑错|点错|打错|口误|认错|弄[混错反]|想[岔错]|改[为用拿挑成选]|打住.{0,4}换|我的意思[是就]|我[改要]的是|重来|我是说|我的锅|不[对是][啊呀了,!.]|改口|其实是|反了|换个|误触|改主意|不对劲[, ])).{0,23}(?:|)", 40, "不对!|不对,|不对.|不对了|不对劲 |不对劲,|不对呀|不对啊|不是!|不是,|不是.|不是了|不是呀|不是啊|其实是|写反|写错|反了|口误|听反|听岔|听错|弄反|弄混|弄错|想岔|想错|我改的是|我是说|我的意思|我的锅|我要的是|打住|打错|挑错|换个|搞反|搞混|改为|改主意|改口|改成|改拿|改挑|改用|改选|点错|看反|看岔|看错|认错|记反|记岔|记错|误触|说反|说错|选错|重来"),
                new LiteralGuard("(?:|).{0,15}(?:[别不先暂]?(?:(?=[不先别放没用算])(?:用不了|不用|不要|没用|算了|放着|别管了?|别选|先放|别动|不管|别拿|别碰|别弄))|[好干做弄过]了|已经.{0,6}了)[,!. ]{1,3}(?:(?=[你先再去只就帮我把换接改来现直给要请轮过还那重])(?:那|我|还是|再|来|就|你|过去|去|先|只|重新|要|换|把|给|接着|轮到|直接|请|帮|改|现在)).{0,10}(?:|)", 40, "不用|不管|不要|做了|先放|别动|别弄|别拿|别碰|别管|别选|好了|已经|干了|弄了|放着|没用|用不了|算了|过了"),
                new LiteralGuard("(?:(?=[adfhilns])(?:don't|do not|skip|hold off|stop|forget|don't bother|leave|avoid|drop|ignore|abandon|no need)).{0,16}(?:|).{0,12}(?:and |[,.;!] *)(?:(?=[gijlnopr])(?:just|only|let's|go|please|now|instead|rather|)).{0,24}(?:|)", 40, "abandon|avoid|do not|don't|drop|forget|hold off|ignore|leave|no need|skip|stop"),
                new LiteralGuard("(?:(?=[不先别取放无暂跳])(?:别|不用|不要|暂时不|不再|先别|先不|无需|跳过|取消|放弃|不必)).{0,8}.{0,6}[,!. ]{1,3}(?:(?=[你先再去只就帮我把拿换改直给要试请麻])(?:就|你|我|只|给|拿|去|再|要|换|直接|把|先|改|麻烦|请|帮|试试)).{0,9}", 40, "不再|不必|不用|不要|先不|别|取消|放弃|无需|暂时不|跳过"),
                new LiteralGuard(".{0,16}(?:(?=[cdfit])(?:done|finished|taken care of|can wait|is fine|is good))[,.! ]{1,4}(?:(?=[dgjnopt])(?:only|just|now|go|then|please|try|do)).{0,14}", 40, "can wait|done|finished|is fine|is good|taken care of"),
                new LiteralGuard("\ue001.{0,60}\ue001(?: this time| instead| rather| please instead)\\b", 40, " instead\u0003| please instead\u0003| rather\u0003| this time\u0003"),
            },
            new LiteralGuard[] { // new_denial
                new LiteralGuard("(?:[,!.;] | and | but )(?:(?=[cdfhilnsu])(?:i(?:'ve| have)? changed my mind|hold (?:it|up|off|on)|forget it|stop|don't|never mind|no thanks|not now|cancel|neither|forget that|leave it|don't do it|undo|i'll do it))(?![a-z])[^#]{0,72}$", 40, "cancel\u0003|don't\u0003|don't do it\u0003|forget it\u0003|forget that\u0003|hold it\u0003|hold off\u0003|hold on\u0003|hold up\u0003|i changed my mind\u0003|i have changed my mind\u0003|i'll do it\u0003|i've changed my mind\u0003|leave it\u0003|neither\u0003|never mind\u0003|no thanks\u0003|not now\u0003|stop\u0003|undo\u0003"),
                new LiteralGuard("[,!.;](?:(?=[你我还那])(?:还是|那|那个|我看|你|我))?(?:(?=[不先别到取当打换暂等算还])(?:取消|先别|算[啦了]|等等|[别不]再|先停|换个话题|先等等|暂时别|到此为止|还是算了|当我没说|不必了|先不用了|不要了|打住))(?:[^#]{0,84})$", 40, "不再|不必了|不要了|先不用了|先停|先别|别再|到此为止|取消|当我没说|打住|换个话题|暂时别|等等|算了|算啦"),
            },
            new LiteralGuard[] { // reported_request
                new LiteralGuard("(?:(?=[ahimst])(?:i heard|someone said|he said|she said|they said|told me|my friend asked|asked for)).{0,40}(?:|).{0,23}[.!,] (?:and |but |now )?(?:(?=[cijlpw])(?:i (?:want|need|would like) you to |please |just |would you |can you |could you |let's ))", 40, "asked for|he said|i heard|my friend asked|someone said|they said|told me"),
                new LiteralGuard("(?:(?=[人他听她有])(?:听[说到]|[人他她]说|[他她]让|有[人些]|[他她]问)).{0,30}(?:|).{0,8}[,.;!?](?:(?=[不但其可现那])(?:不过|但是|但|可是|其实|现在|那|那就))?(?:(?=[你我请麻])(?:我(?:(?=[希想要请需])(?:需要|想让|要|希望|想请|请))你|请你|你帮我|麻烦你|我要的是)).{0,14}", 40, "你帮我|我希望你|我想让你|我要你|我要的是|我需要你|请你|麻烦你"),
            },
            new LiteralGuard[] { // old_target
                new LiteralGuard(".{0,20}.{0,8}(?:[的我那这个件]*)(?:(?=[不做先别好完已弄拿放有用留算过])(?:有了|有过|用过|[做弄完好过拿]了|已经|[别不]要|放回|放着|先不|算了|不要了|不需要|留着))", 40, "不要|不需要|做了|先不|别要|好了|完了|已经|弄了|拿了|放回|放着|有了|有过|用过|留着|算了|过了"),
                new LiteralGuard(".{0,40}.{0,14}(?:(?=[filnsw])(?:not|we already have|i (?:have|have got|already have)|leave|skip|forget)) (?:the )?", 40, "forget the |forget |i already have the |i already have |i have got the |i have got |i have the |i have |leave the |leave |not the |not |skip the |skip |we already have the |we already have "),
            },
            new LiteralGuard[] { // polite_tail
                new LiteralGuard("(?:|).{0,26}(?:if (?:(?=[ipty])(?:you don't mind|you can|you like|possible|it's (?:ok|fine|alright)|you've got time|there's time|you could|you would))|if that's (?:(?=[afop])(?:ok|okay|possible|fine|alright)))\\b", 40, "it's alright\u0003|it's fine\u0003|it's ok\u0003|possible\u0003|that's |there's time\u0003|you can\u0003|you could\u0003|you don't mind\u0003|you like\u0003|you would\u0003|you've got time\u0003"),
                new LiteralGuard("(?:|).{0,8}(?:(?=[你可如拜有没要麻])(?:要是方便|要是有空|如果可以|如果方便|麻烦了|拜托[了你]|你看行吗|有空的话|没问题的话|可以的话))", 40, "你看行吗|可以的话|如果可以|如果方便|拜托了|拜托你|有空的话|没问题的话|要是方便|要是有空|麻烦了"),
            },
            new LiteralGuard[] { // restrictive
                new LiteralGuard("(?:|).{0,27}[,!.](?:(?=[不也你千可小尽注记请])(?:你|也|不过|尽量|可|千万|请|注意|记得|小心))?(?:(?=[不别可])(?:不要|别|不用|别让|别把|不要把|可别|别给))(?![^,.!]{0,12}[#])[^,.!]{0,9}(?:(?=[丢乱伤压吵坏弄成搞摔断混湿漏烫皱破碎碰翻脏裂让错])(?:[错坏碎乱脏断裂摔弄压碰皱混漏湿伤破翻丢吵烫]|搞混|混淆|成别的|让它|让他))", 40, "不用|不要|别"),
                new LiteralGuard("(?:|).{0,35}(?:don't|do not|try not to|without) (?:(?=[bcdfhlmrst])(?:let|break|crack|tear|bend|miss|forget|hurt|scratch|bump|damage|spill|touch anything else|ruin|disturb|mix up|mess up|drop))\\b", 40, "do not |don't |try not to |without "),
                new LiteralGuard("(?:|).{0,16}(?:我[看去管在]|我来|你管|我会).{0,5}(?:(?=[其别另])(?:别处|别的|另一|其他|其余))", 40, "其他|其余|别处|别的|另一"),
            },
            new LiteralGuard[] { // independent
                new LiteralGuard(".{0,38}[!?.,;] (?:[, ]*)?(?:(?:(?=[ajnopstw])(?:then |so |anyway |well |still |just |ok |now |please ))*(?:(?:can|will|would|could) you (?:please |just )?|i (?:need|want) you to )? (?:it|that|this|the one)(?: for me| please| now| again| first| |[?,!.]|$))", 40, " it| that| the one| this"),
                new LiteralGuard("(?:.{0,8}[?.,;!]|[问看]看?.{0,12}.{0,12}[?.,;!]|[想知]知道.{0,9}.{0,10}[?.,;!])(?:(?=[你先再去就帮把接来直给要试请还那麻])(?:那|那就|就|请|给|你|帮|去|来|试着|把|先|麻烦|要|接着|再|还是|直接)).{0,8}(?:吧|呗|[下啊嘛呀]|一下|试试|看看|好[吗不]|给我|行吗|了?[吧呢]|[!.]|$)", 40, "!|,|.|;|?|想知道|看|知知道|问"),
                new LiteralGuard("^(?:[, ]*)?(?:(?=[cgjlptw])(?:let's |please |just |go ahead and |go |will you |can you |could you |then ))? (?:(?=[amot])(?:a |that |this |the |our |my ))?.{0,31}(?: (?:so|so that|because|while) (?:we|i|you) |[,!.] (?:(?=[iltw])(?:i'll|i will|we'll|we will|let's see|then i'll|then i can|i can|i want to|we can)))", 40, " because i | because we | because you | so i | so that i | so that we | so that you | so we | so you | while i | while we | while you |! i can|! i want to|! i will|! i'll|! let's see|! then i can|! then i'll|! we can|! we will|! we'll|, i can|, i want to|, i will|, i'll|, let's see|, then i can|, then i'll|, we can|, we will|, we'll|. i can|. i want to|. i will|. i'll|. let's see|. then i can|. then i'll|. we can|. we will|. we'll"),
                new LiteralGuard("^(?:(?=[什怎想我测还这问])(?:怎么|什么|想知道|问一下|还不清楚|测测|我不知道|我想知道|这))?.{0,6}.{0,12}[?;,.!](?:(?=[你帮给请那麻])(?:那|那就|麻烦|你来|你帮忙|你给|请你|帮我|给我)).{0,6}", 40, "!你帮忙|!你来|!你给|!帮我|!给我|!请你|!那|!麻烦|,你帮忙|,你来|,你给|,帮我|,给我|,请你|,那|,麻烦|.你帮忙|.你来|.你给|.帮我|.给我|.请你|.那|.麻烦|;你帮忙|;你来|;你给|;帮我|;给我|;请你|;那|;麻烦|?你帮忙|?你来|?你给|?帮我|?给我|?请你|?那|?麻烦"),
                new LiteralGuard("^(?:[ ,]*)?(?:(?=[chjlpw])(?:probably best to|we'd better|why not|let's|let us|can we|how about we|just)) (?:(?=[cdgpt])(?:do|choose|pick|take|try|go with|)) (?:the |a |that |this )?(?:\\b| |[,.!?]|$)", 40, "can we |how about we |just |let us |let's |probably best to |we'd better |why not "),
                new LiteralGuard("(?:(?=[准可好安开搞正没设轮随])(?:准备好|安排好|设置好|正合适|没问题|好了|搞定|可以了|可以开始|随时|没意见|轮到我|开始吧)).{0,14}[,!.](?:(?=[你先就帮快把来现给请那])(?:现在|你|那|那就|快|把|就|来|先|请|帮|给))?[^,.!]{0,5}(?:.{0,5}|.{0,6})", 40, "准备好|可以了|可以开始|好了|安排好|开始吧|搞定|正合适|没意见|没问题|设置好|轮到我|随时"),
            },
            new LiteralGuard[] { // qualify_choice
                new LiteralGuard("^(?:[, ]*)?(?:(?=[就我来用给要试还选那])(?:要|试试|选|用|就要|就|我选|给我|来|还是|那就))?(?:(?=[优先可吧呀啊啦好就])(?:吧|呀|啊|啦|就[行好]|就它|就够了|好了|可以了|优先|先来|就这个))(?:[,!.]|$)(?:[我你它他她]|那|不[知晓]|就|好|行|先|挺|正|想|等会|$)", 40, "优先|先来|可以了|吧|呀|啊|啦|好了|就够了|就好|就它|就行|就这个"),
                new LiteralGuard("(?:|).{0,14}(?:(?=[aorw])(?:all the way|right over|over there|all the way over|way over)) (?:on |to |at )?(?:your |my |the )?(?:left|right)\\b", 40, "left\u0003|right\u0003"),
                new LiteralGuard("^[,. ]*(?:上[一回轮次]|之前|刚才|先前).{0,8}(?:(?=[不作取弄当搞点选错])(?:不算|[弄错点选]错|作废|取消|当我没说|搞混))", 40, "上一|上回|上次|上轮|之前|先前|刚才"),
                new LiteralGuard("^(?:[ ,]*)?(?:(?=[你在就我找挑最给要请这选那靠])(?:我|你|这个|那个|就|请|挑|选|找|靠|最|要|在|给我))?(?:(?=[准台屏画界舞视镜])(?:画面|屏幕|准星|镜头|界面|视野|舞台|台面|画框))(?:中|上|里|的)?(?:最|靠|偏|正)?[左右](?:(?=[侧手端边面])(?:边|面|侧|端|手))?.{0,6}(?:那[个只件]|那个|就行|一点|吧|就好|就它|那一|[!.]|$)", 40, "准星|台面|屏幕|画框|画面|界面|舞台|视野|镜头"),
            },
            new LiteralGuard[] { // current
                new LiteralGuard("^(?:\ue002[, ]*)?(?:i am asking (?:for|you to)|what i want is|i'm asking you to|i meant to say) (?:the )?(?:\ue000|\ue001)", 40, "i am asking |i meant to say|i'm asking you to|what i want is"),
                new LiteralGuard("^(?:[, ]*)?(?:(?=[我要])(?:我说的[才就]?是|我的意思是|我指的?是|我说错了[, ]*其实是|要的[就才]?是))(?:|)", 40, "我指是|我指的是|我的意思是|我说的就是|我说的才是|我说的是|我说错了|要的就是|要的才是|要的是"),
            },
            new LiteralGuard[] { // gaze_item
                new LiteralGuard("(?<![a-z])(?:under|in|on|at) (?:the |your |my )?(?:(?=[crs])(?:crosshair|sights|reticle|cursor|centre of the screen))", 40, "centre of the screen|crosshair|cursor|reticle|sights"),
                new LiteralGuard("(?:(?=[iwy])(?:i am|i'm|you're|you are|we're|i'm currently|you're currently)) (?:looking|aiming|pointing|staring) at\\b", 40, "aiming|looking|pointing|staring"),
                new LiteralGuard("(?:(?=[你在对就我指正瞄那])(?:你|我|就|在|那个|正|[瞄指]着|对着)).{0,4}(?:(?=[准对正盯看瞄视])(?:准星[里中内上]|正对着|对准的|瞄准的|瞄着的|视线中|盯着的|看着的))", 40, "准星上|准星中|准星内|准星里|对准的|正对着|盯着的|看着的|瞄准的|瞄着的|视线中"),
            },
            new LiteralGuard[] { // relative_order
                new LiteralGuard("(?<![a-z])(?:(?=[otw])(?:whichever|the one|whatever|which one|of (?:the )?(?:two|both))).{0,25}(?:(?=[cfn])(?:closer|further|farther|nearer|nearest|furthest|closest|farthest))\\b", 40, "\u0002of both|\u0002of the both|\u0002of the two|\u0002of two|\u0002the one|\u0002whatever|\u0002which one|\u0002whichever"),
            },
            new LiteralGuard[] { // self_or_report
                new LiteralGuard("(?<![a-z])(?:(?=[ghimstwy])(?:(?:(?=[histw])(?:he|she|they|we|i))'(?:ll|d) (?!go (?:with|for)|take|choose|have|like|pick|rather|prefer)[a-z]*.{0,8}|(?:(?=[it])(?:it's|it is|that's|that is|it would be)) (?:(?=[cefghinpt])(?:nice|cool|good|fun|easy|interesting|possible|hard|time for me)) to|(?:(?=[itwy])(?:you've|you|i|i've|we|they)) (?:(?=[achimnopsuw])(?:already|were going to|used to|promised|might|need to|intend to|have to|ought to|plan to|had to|will|am going to|should i|can i)) (?!you |pick |take |choose |go (?:with|for) )|i(?:'m| am) (?:(?=[cgpst])(?:planning|going|thinking|supposed|trying|considering))|i (?:(?=[dhptw])(?:prefer to|want to|decided to|tried to|hope to|was planning to))|(?:(?=[gimstw])(?:going to|supposed to|my job to|i thought|i was about to|taught me to|we wanted to))|(?:is|would) it (?:be )?(?:(?=[ehops])(?:possible|safe|ok|okay|hard|easy)) (?:for me )?to))\\b", 40, "\u0002going to\u0003|\u0002he'd |\u0002he'll |\u0002i am |\u0002i decided to\u0003|\u0002i hope to\u0003|\u0002i prefer to\u0003|\u0002i thought\u0003|\u0002i tried to\u0003|\u0002i want to\u0003|\u0002i was about to\u0003|\u0002i was planning to\u0003|\u0002i'd |\u0002i'll |\u0002i'm |\u0002is it |\u0002it is |\u0002it would be |\u0002it's |\u0002my job to\u0003|\u0002she'd |\u0002she'll |\u0002supposed to\u0003|\u0002taught me to\u0003|\u0002that is |\u0002that's |\u0002they'd |\u0002they'll |\u0002we wanted to\u0003|\u0002we'd |\u0002we'll |\u0002would it |already|am going to|can i|had to|have to|intend to|might|need to|ought to|plan to|promised|should i|used to|were going to|will"),
                new LiteralGuard("(?<![a-z])(?:(?=[histw])(?:he|she|they|we|i))'(?:ll|d) (?!like|choose|pick|go (?:with|for)|take|rather|prefer)(?:.{0,12} )?", 40, "\u0002he'd |\u0002he'll |\u0002i'd |\u0002i'll |\u0002she'd |\u0002she'll |\u0002they'd |\u0002they'll |\u0002we'd |\u0002we'll "),
                new LiteralGuard("(?:(?=[上人他传你刚别前告她它家屏我指提是有本标老路那])(?:[他她你我它](?:(?=[上之刚原昨本自])(?:本来|原来|上一[次个回]|昨天|刚刚|刚才|自己|之前|刚))?(?:(?=[不决叫希心想打期觉认说])(?:[希期]望|想让(?!)|想叫|心想|打算|打算让|认为|觉得|[想决]定要|说过|想要你|叫过你|不愿意|不想让))|告示|提示|指示牌|标语|传言|屏幕上写|有人说|[老路别人家]说要|[上前那]一[次关场局回].{0,6}(?:(?=[你做叫要让说])(?:让你|叫你|要求你|你[在想]|[做说]过))|我正在|那是我|是我在|我已经|你刚刚?[才在]?|他正在|他[在曾]|她[在曾]|刚好[你我]|本来打算|刚才我))(?![，。,.!])[^,.!]{0,16}(?:|)", 40, "上一关|上一回|上一场|上一局|上一次|不愿意|人说要|他在|他曾|他正在|传言|你刚|决定要|刚好你|刚好我|刚才我|别说要|前一关|前一回|前一场|前一局|前一次|叫过你|告示|她在|她曾|家说要|屏幕上写|希望|心想|想叫|想定要|想要你|想让|我已经|我正在|打算|指示牌|提示|是我在|有人说|期望|标语|老说要|觉得|认为|说过|路说要|那一关|那一回|那一场|那一局|那一次|那是我"),
                new LiteralGuard("(?:(?=[他咱她我])(?:我[要能想去就]?[来能]|我会|我自己|咱自己|我刚才?|我不能|我能不能|我[想在]学|我可以|我们可以|我[一自]个人|我[在要]考虑|他[要想]|她[要想]|我也要|我[本来原]*打算))(?:(?=[一上亲会允先去可在学将就想把来正给自要让负过])(?:上去|先|去|让我|过来|给|把|要|会|想|允许|自己|亲自|负责|一个人|正|在|将|就|正在|可以|要不要|一下|来|学会)){0,4}[^,!.]{0,12}", 40, "他想|他要|咱自己|她想|她要|我一个人|我不能|我也要|我们可以|我会|我刚|我去来|我去能|我可以|我在学|我在考虑|我就来|我就能|我想学|我想来|我想能|我来|我能|我自个人|我自己|我要来|我要考虑|我要能|打算"),
                new LiteralGuard("(?<![a-z])(?:(?=[histw])(?:i|we|they|he|she)) (?:(?=[ahinopw])(?:need to|hope to|have to|ought to|am going to|are going to|want to|plan to|wanted to|intend to)) (?:|.{1,13} )", 40, "am going to|are going to|have to|hope to|intend to|need to|ought to|plan to|want to|wanted to"),
                new LiteralGuard("(?:(?=[什会你我是该谁])(?:你确定|你觉[得着]|你[有能]没有|你不是已经|谁会|会不会|该不该|是不是|什么时[候间]|我怎么|我怎样|我[要想]学会)).{0,18}", 40, "什么时候|什么时间|会不会|你不是已经|你有没有|你确定|你能没有|你觉得|你觉着|我怎么|我怎样|我想学会|我要学会|是不是|该不该|谁会"),
                new LiteralGuard("(?:(?=[可告帮怎我本能请顺])(?:我[在想]学|怎么学|本人|告诉我|能否|可以|顺便|帮我|请你|我想请你)).{0,6}(?:(?=[分教翻解说转问])(?:翻译|解释|教我|说说|问问|转达|说明|分析))", 40, "可以|告诉我|帮我|怎么学|我在学|我想学|本人|能否|请你|顺便"),
            },
            new LiteralGuard[] { // no_authority
                new LiteralGuard("(?<![a-z])(?:(?:i|we) (?:(?=[dhnw])(?:didn't|don't|have not|did not|do not|never|haven't|wouldn't|won't)) (?:even |actually |really )?(?:(?=[aghilmnostw])(?:say|mean|want|let|intend|need|ask|tell|have(?! (?:much |enough |any )?(?:time|long)\\b)|give|order|authorize|allow))|(?:nobody|no one) (?:(?=[astw])(?:said|asked|told|wants|would|should))|(?:you|we|they) (?:(?=[achms])(?:can't|cannot|may not|shouldn't|must not|mustn't|aren't allowed|are not allowed|aren't supposed to|are not supposed to|should not|have no right))|(?:(?=[finwy])(?:without permission|not your turn|not supposed to|not allowed to|isn't up to you|never told|forbidden|i forbid|who told you|you have no permission)))\\b", 40, "\u0002forbidden\u0003|\u0002i did not |\u0002i didn't |\u0002i do not |\u0002i don't |\u0002i forbid\u0003|\u0002i have not |\u0002i haven't |\u0002i never |\u0002i won't |\u0002i wouldn't |\u0002isn't up to you\u0003|\u0002never told\u0003|\u0002no one |\u0002nobody |\u0002not allowed to\u0003|\u0002not supposed to\u0003|\u0002not your turn\u0003|\u0002we did not |\u0002we didn't |\u0002we do not |\u0002we don't |\u0002we have not |\u0002we haven't |\u0002we never |\u0002we won't |\u0002we wouldn't |\u0002who told you\u0003|\u0002without permission\u0003|\u0002you have no permission\u0003|are not allowed\u0003|are not supposed to\u0003|aren't allowed\u0003|aren't supposed to\u0003|can't\u0003|cannot\u0003|have no right\u0003|may not\u0003|must not\u0003|mustn't\u0003|should not\u0003|shouldn't\u0003"),
                new LiteralGuard("(?:(?=[不你别千我无根没禁谁])(?:[没不]有?(?:(?=[允叫同喊想打要让说请])(?:叫你|允许你|让你|喊你|要你|说过|说要|请你|同意|要求你|打算让|想让|让他|让她))|别(?:给我|再帮我|替我)|你(?:没[有做]?|[不未]能|不[可准许该要必]|没有权限)|我[不没](?:需要|希望|想让)你|别擅自|禁止|不许|(?<!能)不能|千万[别不]|[别不]让(?:|他|她)|(?<!可)不可以|根本没|我从[不没]|谁准你|无权)).{0,24}(?:|)", 40, "不允许你|不叫你|不可以|不同意|不喊你|不想让|不打算让|不有允许你|不有叫你|不有同意|不有喊你|不有想让|不有打算让|不有要你|不有要求你|不有让他|不有让你|不有让她|不有说要|不有说过|不有请你|不能|不要你|不要求你|不让他|不让你|不让她|不让|不许|不说要|不说过|不请你|你不准|你不可|你不必|你不要|你不该|你未能|你没|别再帮我|别擅自|别替我|别给我|别让他|别让她|别让|千万不|千万别|我不希望你|我不需要你|我从不|我从没|我没希望你|我没需要你|无权|根本没|没允许你|没叫你|没同意|没喊你|没想让|没打算让|没有允许你|没有叫你|没有同意|没有喊你|没有想让|没有打算让|没有要你|没有要求你|没有让他|没有让你|没有让她|没有说要|没有说过|没有请你|没要你|没要求你|没让他|没让你|没让她|没说要|没说过|没请你|禁止|谁准你"),
            },
            new LiteralGuard[] { // final_side
                new LiteralGuard("(?<![a-z])(?:(?:(?=[dfilnrs])(?:not|forget|skip|ignore|leave|don't|instead of|rather than)).{0,22}(?:left|right).{0,24}(?:right|left)|(?:left|right).{0,21}(?:(?=[abijmnprsw])(?:no[,! ]|wait|sorry|rather|i meant|actually|instead[, ]|i mean|i need you|i want you|please|just|my bad|but do)).{0,22}(?:left|right))\\b", 40, "\u0002left|\u0002right|left\u0003|right\u0003"),
                new LiteralGuard("[左右].{0,18}(?:(?=[不别口弄我拿换改算而记说请还选])(?:选错|记错|不对|口误|拿错|换成|说反|弄反|改成|改为|改选|改要|算了|不要|不用|别动|我要你|请你|我选|还是拿|而是)).{0,14}[左右]", 40, "不对|不用|不要|别动|口误|弄反|我要你|我选|拿错|换成|改为|改成|改要|改选|算了|而是|记错|说反|请你|还是拿|选错"),
                new LiteralGuard("(?:(?=[不别排])(?:不选|别选|不要|不是|不用|排除|别拿|别管)).{0,8}[左右].{0,16}[左右]", 40, "不是|不用|不要|不选|别拿|别管|别选|排除"),
            },
            new LiteralGuard[] { // first_side
                new LiteralGuard("(?<![a-z])(?:left|right).{0,20}(?:(?=[dfilnrs])(?:not|instead of|rather than|skip|don't|forget|leave)).{0,16}(?:left|right)\\b", 40, "\u0002left|\u0002right"),
                new LiteralGuard("[左右].{0,14}(?:(?=[不别排而])(?:别选|不要|不是|不用(?![^,.]{0,10},)|别拿|别管|而非|别动|不选|排除))[^,.]{0,7}[左右]", 40, "不是|不用|不要|不选|别动|别拿|别管|别选|排除|而非"),
            },
            new LiteralGuard[] { // last_is_right
                new LiteralGuard("(?<![a-z])left\\b.{0,60}\\bright\\b(?!.*\\bleft\\b)", 40, "\u0002right\u0003"),
                new LiteralGuard("左(?![^右]*左)[^左右]{0,48}右[^左右]*$", 40, "左"),
            },
            new LiteralGuard[] { // repeated_verb
                new LiteralGuard(".{0,13}(?:(?=[inr不别改])(?:不是|不要|别用|改为|not|rather than|instead of)).{0,9}.{0,16}", 40, "instead of|not|rather than|不是|不要|别用|改为"),
            },
            new LiteralGuard[] { // contradict
                new LiteralGuard("(?<![a-z])(?:(?=[acdehiw])(?:what if|how (?:(?=[cdsw])(?:can|would|should|do|does))|why|if i|did you|are you|who|example|does the|when did|can i ask|how come))\\b", 40, "\u0002are you\u0003|\u0002can i ask\u0003|\u0002did you\u0003|\u0002does the\u0003|\u0002example\u0003|\u0002how |\u0002if i\u0003|\u0002what if\u0003|\u0002when did\u0003|\u0002who\u0003|\u0002why\u0003"),
                new LiteralGuard("谁[让教]", 40, "谁教|谁让"),
                new LiteralGuard("怎么", 40, "怎么"),
                new LiteralGuard("为什么|上次", 40, "上次|为什么"),
                new LiteralGuard("什么时候|下次|为啥|来年", 40, "下次|为啥|什么时候|来年"),
            },
            new LiteralGuard[] { // independent_switch
                new LiteralGuard("(?:|).{0,40}(?:[.!?] |, (?:but |then |actually |so )|, )(?:(?=[bcgilpt])(?:i'll |please |but |then |could you |can you |let's |i want you to |i mean |i would like |i'll just |go ahead and ))?(?:(?=[cgmp])(?:go with |make it |choose |pick | )).{0,13}", 40, "! |, |. |? "),
                new LiteralGuard("(?:|).{0,14}[,.!](?:(?=[你先去就帮我改给请还那])(?:我|你|那我|那|还是|改成|请你|就|先|帮我|给我|去))[^,.!?]{0,7}(?:|)", 40, "!你|!先|!去|!就|!帮我|!我|!改成|!给我|!请你|!还是|!那|,你|,先|,去|,就|,帮我|,我|,改成|,给我|,请你|,还是|,那|.你|.先|.去|.就|.帮我|.我|.改成|.给我|.请你|.还是|.那"),
            },
            new LiteralGuard[] { // handoff
                new LiteralGuard("^(?:,? )?(?:(?=[dfhlnps])(?:hold off|don't bother|skip|forget about|forget|stop|pause|never mind|no need|leave)) [^,.!]{1,32}(?: and |[.!] |, )(?:(?=[cgijnptw])(?:just |now |then |please |instead |go |could you |will you ))?", 40, "don't bother |forget |hold off |leave |never mind |no need |pause |skip |stop "),
                new LiteralGuard("^(?:[, ]*)?(?:(?=[不先取暂现缓])(?:先别|暂时别|现在别|不用|不必|取消|缓缓)).{0,8}[,.!](?:(?=[先去就帮把换改替来直给要试还那])(?:那就|先|改|还|换|直接|去|来|给|帮|要|替|把|就|试试)).{0,12}", 40, "不必|不用|先别|取消|暂时别|现在别|缓缓"),
            },
            new LiteralGuard[] { // multi_time
                new LiteralGuard(".{0,10}[,.!].{0,4}(?:(?=[下之以后回待明])(?:明[天晚]|以后|待会|后面|下[次回]|之后|回头)).{0,14}", 40, "下回|下次|之后|以后|后面|回头|待会|明天|明晚"),
                new LiteralGuard(".{0,26}(?:[,.!] | and )(?:(?=[ilnt])(?:then |later |next |tomorrow |in a while )).{0,20}", 40, " and in a while | and later | and next | and then | and tomorrow |! in a while |! later |! next |! then |! tomorrow |, in a while |, later |, next |, then |, tomorrow |. in a while |. later |. next |. then |. tomorrow "),
            },
            new LiteralGuard[] { // non_directive
                new LiteralGuard("^(?:[ ,]*)?(?:(?=[acdhirstwy])(?:you (?:(?=[acdnou])(?:can (?!just |go ahead )|didn't |did not |never |often |usually |always ))|(?:would|could|did) you ever |(?:i|we) (?:(?=[ahlmow])(?:would never|wish|hate it when|like it when|love it when|wonder if|always|once|have to|managed to)) |(?:(?=[ahrst])(?:ask|tell|show|teach|remind|help)) (?:(?=[hmsty])(?:him|her|them|your|my|someone|)) |what (?:does|is|did) |(?:that|this) (?:says|means|reads) |(?:how|why|when|where) (?:(?=[cdsw])(?:did|do|would|could|should)) (?:you|he|they|she) (?!go about )|i (?:don't|didn't) (?:(?=[hkrst])(?:remember|recall|see|think|hear|know)) |as an example|if you (?:(?=[dehnw])(?:ever |were |did |have to |need to |want to ))))", 40, "as an example|ask her |ask him |ask my |ask someone |ask them |ask your |ask  |could you ever |did you ever |help her |help him |help my |help someone |help them |help your |help  |how could |how did |how do |how should |how would |i always |i didn't |i don't |i hate it when |i have to |i like it when |i love it when |i managed to |i once |i wish |i wonder if |i would never |if you |remind her |remind him |remind my |remind someone |remind them |remind your |remind  |show her |show him |show my |show someone |show them |show your |show  |teach her |teach him |teach my |teach someone |teach them |teach your |teach  |tell her |tell him |tell my |tell someone |tell them |tell your |tell  |that means |that reads |that says |this means |this reads |this says |we always |we hate it when |we have to |we like it when |we love it when |we managed to |we once |we wish |we wonder if |we would never |what did |what does |what is |when could |when did |when do |when should |when would |where could |where did |where do |where should |where would |why could |why did |why do |why should |why would |would you ever |you always |you can |you did not |you didn't |you never |you often |you usually "),
                new LiteralGuard("^(?:[, ]*)?(?:(?=[他以你刚可告嗯她已帮我提教本给能要讲请跟转还这那麻])(?:[嗯那我你他她]?[可还]?[以能]?(?:(?=[可帮给能要请麻])(?:帮我|请你|能不能|麻烦|可以|能|请|给我|要不))?(?:(?=[告提教讲跟转])(?:教[会下]?我|告诉[他她]|转告|跟[他她]说|讲[讲解]|提醒我))|我(?:(?=[会先决准只可在得想能要计需])(?:需要|先|想|可以|能|会|要|决定|得|只好|只能|在|计划|准备|先去|先来))?(?:(?=[也亲去学自])(?:自己|去|学|也想学|亲自))|(?:已经|刚刚|我已经)?请(?:别人|人|他|她)|[他她]告诉|本来.{0,6}[让喊叫]|那时|要不要我|你有办法|这是要|我(?:也|还)?(?:会|能)(?!请|让|麻烦|找你|拜托)|你(?:(?=[从刚没现])(?:从没|没能|没有|没有去|刚才|现[在正]在))))[^,.!?]{0,32}(?:|)", 40, "他告诉|你从没|你刚才|你有办法|你没有|你没能|你现在在|你现正在|告诉他|告诉她|她告诉|我也会|我也想学|我也能|我亲自|我会|我先也想学|我先亲自|我先去|我先学|我先来也想学|我先来亲自|我先来去|我先来学|我先来自己|我先自己|我决定也想学|我决定亲自|我决定去|我决定学|我决定自己|我准备也想学|我准备亲自|我准备去|我准备学|我准备自己|我去|我只好也想学|我只好亲自|我只好去|我只好学|我只好自己|我只能也想学|我只能亲自|我只能去|我只能学|我只能自己|我可以也想学|我可以亲自|我可以去|我可以学|我可以自己|我在也想学|我在亲自|我在去|我在学|我在自己|我学|我得也想学|我得亲自|我得去|我得学|我得自己|我想也想学|我想亲自|我想去|我想学|我想自己|我能|我自己|我要也想学|我要亲自|我要去|我要学|我要自己|我计划也想学|我计划亲自|我计划去|我计划学|我计划自己|我还会|我还能|我需要也想学|我需要亲自|我需要去|我需要学|我需要自己|提醒我|教下我|教会我|教我|本来|要不要我|讲解|讲讲|请人|请他|请别人|请她|跟他说|跟她说|转告|这是要|那时"),
            },
            new LiteralGuard[] { // forbidden
                new LiteralGuard("^(?:[ ,]*)?(?:please |just )?(?:(?=[dinwy])(?:never(?! ?mind)|don't ever|do not ever|i never asked|nobody|we would never|we didn't ask|no one told|you're forbidden|you aren't allowed|you can't|i didn't mean to|not asking|don't bother to actually|no need to actually))(?![a-z])", 40, "do not ever\u0003|don't bother to actually\u0003|don't ever\u0003|i didn't mean to\u0003|i never asked\u0003|never\u0003|no need to actually\u0003|no one told\u0003|nobody\u0003|not asking\u0003|we didn't ask\u0003|you aren't allowed\u0003|you can't\u0003|you're forbidden\u0003"),
                new LiteralGuard("(?:(?=[不你先别千可我没禁能])(?:不是[要让叫]|没有人[让准叫]|不想麻烦|我没让|没[有]?让你|[别不]要你|我没叫你|我不(?:希望|想)你|我不需要你|不准|禁止|不许|能不能不要|可[以]?别|千万别|别想|别不用|不要不用|[不别]再不用|先不不用|不必不用|你别不用|别替我)).{0,26}(?:|)", 40, "不再不用|不准|不必不用|不想麻烦|不是叫|不是要|不是让|不要不用|不要你|不许|先不不用|别不用|别再不用|别想|别替我|别要你|千万别|可以别|可别|我不希望你|我不想你|我不需要你|我没叫你|我没让|没有人准|没有人叫|没有人让|没有让你|没让你|禁止|能不能不要"),
            },
            new LiteralGuard[] { // cancel_all
                new LiteralGuard("(?<![a-z])(?:(?=[bcdfn])(?:neither|nothing at all|don't (?:do|) (?:anything|any)|both (?:off|out)|cancel (?:both|everything|all)|forget both|none of (?:them|those|these)))\\b", 40, "\u0002both o|\u0002cancel |\u0002don't |\u0002forget both\u0003|\u0002neither\u0003|\u0002none of th|\u0002nothing at all\u0003"),
                new LiteralGuard("(?:(?=[一两什俩全哪每谁这那])(?:(?:(?=[一两什俩全哪每这那])(?:[两那这]个|两个|全部|俩|一个|[哪每一][个件只台]|什么))[一也]?(?:都|也)[先]?[别不](?:[用要去拿做选动碰]|)|俩都不|谁都别|[哪什]么都[不别]|一个[也都]别))", 40, "也不|也先不|也先别|也别|都不|都先不|都先别|都别"),
            },
            new LiteralGuard[] { // terminal_withdrawal
                new LiteralGuard("(?:^|[,.!?;—] *)(?:(?:(?=[abehjnopsuwy])(?:no|wait|actually|sorry|um|uh|but|except|oh|oops|on second thought|nah|okay|please|just|well|now|hey|yeah))[ ,.!]+){0,4}(?:(?=[bcdfhijklnsuw])(?:don't|do not|i take (?:it|that) back|i changed my mind|i've changed my mind|just kidding|kidding|i'm kidding|i was joking|cancel|cancel that|cancel it|stop|stop it|don't touch (?:anything|it|that)|forget it|scratch that|stand down|leave it|hold still|never ?mind|ignore that|i'll do it myself|i will do it myself|let it be|leave it alone|let's not|undo it|undo that|no thanks|no thank you|skip it|no more|wait|keep it as is|hold it|back off|not anymore|not now))(?:(?=[ !,.])(?: please| for now| after all| now|, please| thanks|[,.! ])){0,9}$", 40, "back off|cancel|do not|don't|forget it|hold it|hold still|i changed my mind|i take |i was joking|i will do it myself|i'll do it myself|i've changed my mind|ignore that|keep it as is|kidding|leave it|let it be|let's not|never mind|nevermind|no more|no thank you|no thanks|not anymore|not now|scratch that|skip it|stand down|stop|undo it|undo that|wait"),
                new LiteralGuard("(?:[,.!;?…— ]|然后|现在|但|先|就|再|啊|算了|还?是|忽然|突然|我又|^)(?:(?=[不今但你先刚哎嗯就我暂真请还这那])(?:不好意思|你|我|请|那个|那|这次|真|就|先|嗯|还是|暂时|今天|但是|不过|哎呀|刚刚|我看|那个))?(?:(?=[不作保停免别取够开当我打换撤收放等算说都])(?:停[一]?下|打住|停手|别[碰动拿管弄做继续去了]|取消|撤销|撤回|收回|撤了|算[啦了吧]|当我没说|别[再要]做|等一下|等等|不用了|不用干了|免了|说着玩|开[个的]?玩笑|都[不别][干用碰动要管]|不想要了|不要了|够了|放着吧|换[个一]话题|作废|保持原样|别当真|我来就好|我[来自己]{1,3}[弄做搞来]|别执行|我反悔了|说错了算了))(?:(?=[ !,.~…一了你先刚吧哈啊啦嘛它就的着而那])(?:刚才的|那句话|刚刚的|着|一下|就好|它|你|啊|了|吧|嘛|的|啦|哈|先|[,.!~… ]|而已)){0,8}$", 40, "不想要了|不用了|不用干了|不要了|作废|保持原样|停一下|停下|停手|免了|别了|别做|别再做|别动|别去|别弄|别当真|别执行|别拿|别碰|别管|别继|别续|别要做|取消|够了|开个玩笑|开玩笑|开的玩笑|我|打住|换一话题|换个话题|撤了|撤回|撤销|收回|放着吧|等一下|等等|算了|算吧|算啦|说着玩|都不动|都不干|都不用|都不碰|都不管|都不要|都别干|都别用|都别要"),
            },
            new LiteralGuard[] { // manner
                new LiteralGuard("^(?:[ ,]*)?(?!.*(?:(?=[cdinsw])(?:never|not |don't|can't|if i|want to|should i|who ))).{0,32}.{0,40}(?:, (?:please, )?(?:(?=[ijnt])(?:no rush|that's all|that is all|if you can|nothing else|just that|no hurry))| before (?:i|we) (?:leave|go|get back|start))[, .!?]*$", 40, " before |if you can|just that|no hurry|no rush|nothing else|that is all|that's all"),
                new LiteralGuard("(?:\ue000|\ue001)[^,.!?]{0,12}[,!.;](?:如果|要是|假如)(?:可以|方便|有空)(?:的话|就好|就行|就这么办)?[,!.?]*$", 40, "!假如可以|!假如方便|!假如有空|!如果可以|!如果方便|!如果有空|!要是可以|!要是方便|!要是有空|,假如可以|,假如方便|,假如有空|,如果可以|,如果方便|,如果有空|,要是可以|,要是方便|,要是有空|.假如可以|.假如方便|.假如有空|.如果可以|.如果方便|.如果有空|.要是可以|.要是方便|.要是有空|;假如可以|;假如方便|;假如有空|;如果可以|;如果方便|;如果有空|;要是可以|;要是方便|;要是有空"),
            },
            new LiteralGuard[] { // stacked
                new LiteralGuard("(?:(?=[不先别])(?:[别不]|不用再|不必|不要|先别)).{0,3}(?:不用|先).{0,12}(?:|).{0,10}(?:然后|接着|再|).{0,12}(?:|)", 40, "不用|先"),
                new LiteralGuard("(?:\ue000|\ue001|left|right).{0,20}(?: then |, and | followed by | at the same time as ).{0,18}(?:\ue000|\ue001|other one|the other)", 40, " at the same time as | followed by | then |, and "),
                new LiteralGuard("(?:\ue000|\ue001).{0,6}(?:然后|接着|[，,]再).{0,8}(?:\ue000|\ue001)", 40, ",再|接着|然后|，再"),
            },
            new LiteralGuard[] { // reported_predicate
                new LiteralGuard("(?<![a-z])(?!(?:(?=[jmnprtwy])(?:no|you|now|just|please|really|me|that|what|the|your|we'd)) )(?:[a-z]{1,24}|) (?:(?=[acdefhnorsu])(?:never |didn't |did not |hadn't |had not |doesn't |has not |don't |regularly |often |used to |couldn't |could not |could |apparently |also |already |actually |nearly |usually |always |still |frequently |finally |eventually )){0,3}(?:(?=[acdefhilmnoprtw])(?:forgot|planned|tried|attempted|managed|wanted|failed|promised|intended|wished|hopes?|expected|agreed|refused|claimed|(?:(?=[aiw])(?:am|is|are|was|were)) (?:(?=[aglprtw])(?:about|ready|planning|learning|going|trying|willing|likely))|needs?|likes?|prefers?|loves?|hates?|remembered|learned|learnt|offered|had|was told|pretended|meant|didn't mean|didn't want)) to (?:[a-z]{1,16} ){0,4}", 40, "agreed to |am about to |am going to |am learning to |am likely to |am planning to |am ready to |am trying to |am willing to |are about to |are going to |are learning to |are likely to |are planning to |are ready to |are trying to |are willing to |attempted to |claimed to |didn't mean to |didn't want to |expected to |failed to |forgot to |had to |hate to |hates to |hope to |hopes to |intended to |is about to |is going to |is learning to |is likely to |is planning to |is ready to |is trying to |is willing to |learned to |learnt to |like to |likes to |love to |loves to |managed to |meant to |need to |needs to |offered to |planned to |prefer to |prefers to |pretended to |promised to |refused to |remembered to |tried to |wanted to |was about to |was going to |was learning to |was likely to |was planning to |was ready to |was told to |was trying to |was willing to |were about to |were going to |were learning to |were likely to |were planning to |were ready to |were trying to |were willing to |wished to "),
                new LiteralGuard("(?:(?=[之从似偶原叫听告好学居平应开忘总昨曾最没第练经老试说过])(?:没学会|学会|学着|练习|试过|曾尝试|开始学|听说|听到|第一次试着|经常|偶尔|平时|老是|总是|总喜欢|过去会|原本想|应该会|从来没|最近在|似乎在|好像在|昨天还|居然想|说过要|忘[记了]|之前还|试图|告诉我要|叫我去))[^,!.?;…]{0,10}", 40, "之前还|从来没|似乎在|偶尔|原本想|叫我去|听到|听说|告诉我要|好像在|学会|学着|居然想|平时|应该会|开始学|忘了|忘记|总喜欢|总是|昨天还|曾尝试|最近在|第一次试着|练习|经常|老是|试图|试过|说过要|过去会"),
            },
            new LiteralGuard[] { // noun_topic
                new LiteralGuard("^(?:[ ,]*)?(?:(?:(?=[ahjouwy])(?:hey|well|just|oh|actually|um|uh|wow|yeah|huh))[, .]+)?(?:(?=[amt])(?:the |that |this |my |a |an ))?(?: one)?[,!;. …]+(?:(?:(?=[hosuw])(?:oh|well|hey|um|uh|so|okay|wow))[, .]+){0,2}(?:(?=[acdefhilmtwy])(?:wh(?:(?=[aeioy])(?:at|y|ere|o|en|ose|ich))|how|is|am|are|was|were|could it|can it|has|have|does|do you|did|will it|won't|would (?:it|that|this|you say)|you know (?:why|where|what)|explain|tell me|let me know|talking about|(?:that|this|it|they) (?:(?=[achilnrsuw])(?:is|was|looks?|smells?|has|had|really|seems?|used to|sounds?|costs?|needs?|are|were|has|used))|(?:it|this|that)'s (?!the one|my (?:pick|choice))|(?:first|last) time (?:seeing|i|we)|my (?:(?=[bdfmps])(?:brother|friend|sister|family|partner|mom|dad))|i (?:(?=[fhjlrstuw])(?:heard|thought|saw|remember|wonder|forgot|like|love|was (?:joking|wondering)|just meant|used to))|we (?:saw|had|were)))\\b", 40, "am\u0003|are\u0003|can it\u0003|could it\u0003|did\u0003|do you\u0003|does\u0003|explain\u0003|first time |has\u0003|have\u0003|how\u0003|i forgot\u0003|i heard\u0003|i just meant\u0003|i like\u0003|i love\u0003|i remember\u0003|i saw\u0003|i thought\u0003|i used to\u0003|i was joking\u0003|i was wondering\u0003|i wonder\u0003|is\u0003|it cost\u0003|it costs\u0003|it had\u0003|it look\u0003|it looks\u0003|it need\u0003|it needs\u0003|it really\u0003|it seem\u0003|it seems\u0003|it smell\u0003|it smells\u0003|it sound\u0003|it sounds\u0003|it used\u0003|it used to\u0003|it's |last time |let me know\u0003|my brother\u0003|my dad\u0003|my family\u0003|my friend\u0003|my mom\u0003|my partner\u0003|my sister\u0003|talking about\u0003|tell me\u0003|that cost\u0003|that costs\u0003|that had\u0003|that look\u0003|that looks\u0003|that need\u0003|that needs\u0003|that really\u0003|that seem\u0003|that seems\u0003|that smell\u0003|that smells\u0003|that sound\u0003|that sounds\u0003|that used\u0003|that used to\u0003|that's |they cost\u0003|they costs\u0003|they had\u0003|they look\u0003|they looks\u0003|they need\u0003|they needs\u0003|they really\u0003|they seem\u0003|they seems\u0003|they smell\u0003|they smells\u0003|they sound\u0003|they sounds\u0003|they used\u0003|they used to\u0003|this cost\u0003|this costs\u0003|this had\u0003|this look\u0003|this looks\u0003|this need\u0003|this needs\u0003|this really\u0003|this seem\u0003|this seems\u0003|this smell\u0003|this smells\u0003|this sound\u0003|this sounds\u0003|this used\u0003|this used to\u0003|this's |was\u0003|we had\u0003|we saw\u0003|were\u0003|what\u0003|when\u0003|where\u0003|which\u0003|who\u0003|whose\u0003|why\u0003|will it\u0003|won't\u0003|would |you know wh"),
                new LiteralGuard("^(?:[ ,]*)?(?:(?:(?=[哇哎哦啊喔嗯嘿欸诶这那])(?:嗯|哎呀|哦|喔|那个|这个|那只|这只|那个|哇|嘿|诶|欸|啊))[ ,.…]*){0,3}[呢呀啊]*[,!.;… ]+(?:[嗯哦哇嘿呀哎呃哈 ]*[,. ]*)?(?:(?=[一为之什以你几刚只可听咋哪啥太好就开很怎我挺昨有现看真能蛮要说谁还这那随])(?:怎么|咋|还有|还在|一共有|谁|啥|什么|为什么|哪|有.{0,4}(?:么|吗|几|用)|这是什么|几|啥时|你.{0,8}[吗么]|(?:(?=[之以刚昨现])(?:现在|昨天|以前|之前|刚才))?(?:还|能|可以|要).{0,9}(?:[吗么]|几|多少)|那是|这是|我(?:(?=[同哥妈妹姐弟朋爸])(?:爸|妈|哥|姐|朋友|同学|弟|妹))|(?:我)?(?:就是|就|只是)?(?:随口|说着玩|开个玩笑)|(?:(?=[听看还])(?:还|看着|看起来|听着|听起来))?(?:(?=[太好很挺有真蛮])(?:蛮|很|挺|太|真|真是|好像|有点|好[漂可美看大贵新重]))))", 40, " |!|,|.|;|…"),
            },
            new LiteralGuard[] { // answer_head
                new LiteralGuard("^(?:[ ,]*)?(?:(?:(?=[acdgijlmnoptuwy])(?:no|um|uh|yeah|yes|okay|ok|well|actually|definitely|i think|just|try|use|choose|please|i'll (?:take|have|pick)|i choose|i want|give me|go (?:with|for)|let's go (?:with|for)|(?:it(?:'s| has) )?got(?:ta| to) be|i'm (?:going|sticking) with|make (?:that|it)|let's (?:(?=[cdgptu])(?:give|get|use|try|do|take|choose|pick))))[, .…]+){0,3}(?:(?:the|that|this) )?(?: one)?(?:$|[,!.…;]| (?:(?=[bfghimopqstw])(?:(?:for|on) (?:the |this |that |a )?(?:(?=[fgmnoprt])(?:one|round|pass|time|go|turn|run|first|now|me|that))|(?:over )?(?:here|there|by the)|gets (?:the |this |my )|(?:would|will|should) be |please|quick|(?:this|that) (?:one|round|time|turn)|(?:one )?(?:more|going|first)|this time|(?:if|when) you ))(?:.*)|'s (?:the one|my (?:choice|pick)))|^(?:[, ]*)?(?:(?:(?=[先只呃哎哦唔啊嗯好对就我挑来没第给行要诶还这选那])(?:嗯|呃|哦|行|唔|啊|诶|哎|那|好|好吧|对|好的|没错|就是|还是|先|要|给|就|只|来|我选|我要|我这|选|挑|第一个选|那就|这回|这次|这个|这件|这块|这只|这本|这台|那把|那件|那台|那只|那本|那根|那条|那一[件台条把只]))[ ,.…]*){0,4}[《【(]?[》】)]?(?:(?=[一个了件份先卷双只台吧呀呗呢哈哟哦啊啦嘛块套好对就张才把支本条来枚架根棵段没瓶盆盏盘种组罐袋辆这那])(?:这|那|一|对|个|[台份把卷张只件本条盆根组支罐段棵袋块枚辆种套架盏瓶盘双]|好了|才对|没错|就[好行它对]|先来|来一[个套件把]|[啦吧哈呢了啊呀呗嘛哦哟])){0,5}(?:[,!…;.](?![好真太像有很]).*|$)", 40, "", -1, "AgBcAFgAAAAoAF4AYQBiAGMAZgBkAGoAZwBuAGkAdABqAHwAbACAAG0AhABuAIgAbwCMAHAAkAB0AJQAdQCaAHcAogB5AKYACjBeABAwXgBIUaoA6lOqAENUqgDOVKoA5lSqABRVqgBKVaoA71WqAH1Z7AD5W6oAMVwyARFidgERY6oAZWeqAKFsfgEse4IB2X6qAEyIqgCBiaoA9ouqANiPhgHZj4oBCZCqAKOQnAEB4OwBAuBkAgAAAAACAAAAAeDAAgIAAABjADQDAgAAAGgAOAMCAAAAZQA8AwQAAABpAEADbwBEAwYAAAAgAEoDJwBSA3QAWAMCAAAAdQBeAwIAAABlAGIDAgAAAGEAZgMCAAAAbwBqAwIAAABrAHQDAgAAAGwAgAMEAAAAaACEA3IAjAMGAAAAaABqA20AagNzAJADAgAAAGUAlAMCAAAAZQCYA0AAAAAgAKoAKABeACwAqgAuAKoAJiCqAAowXgAQMF4ASFGqAOpTqgBDVKoAzlSqAOZUqgAUVaoASlWqAO9VqgB9WewA+VuqADFcMgERYnYBEWOqAGVnqgChbH4BLHuCAdl+qgBMiKoAgYmqAPaLqgDYj4YB2Y+KAQmQqgCjkJwBAeDAAkQAAAAgAKoAKABeACwAqgAuAKoAJiCqAAowXgAQMF4ASFGqAOpTqgAnVKoAQ1SqAM5UqgDmVKoAFFWqAEpVqgDvVaoAfVnsAPlbqgAxXDIBEWJ2ARFjqgBlZ6oAoWx+AYR2qgAse4IB2X6qAEyIqgCBiaoA9ouqANiPhgHZj4oBCZCqAKOQnAEB4MACQgAAACAAqgAoAF4ALACqAC4AqgAmIKoACjBeABAwXgBIUaoA6lOqAENUqgDOVKoA5lSqABRVqgBKVaoA71WqAH1Z7AD5W6oAMVwyARFidgERY6oAL2aqAGVnqgChbH4BLHuCAdl+qgBMiKoAgYmqAPaLqgDYj4YB2Y+KAQmQqgCjkJwBAeDAAgYAAACBiaoA2Y+qAAmQqgACAAAAGZWqAAIAAAAATp4DAgAAAC9mqgAQAAAAKk6qAPZOqgDqU6oA8FOqAN5WqgBXV6oALGeqACFrqgBOAAAAIACqACgAXgAsAKoALgCqACYgqgAKMF4AEDBeAABOogP2TqoASFGqAOpTqgDwU6oAQ1SqAM5UqgDmVKoAFFWqAEpVqgDvVaoAfVnsAPlbqgAxXDIBEWJ2AYpiqgARY6oALGeqAGFnqgBlZ6oAOWiqAKFsfgEse4IB2X6qAEyIqgCBiaoA9ouqANiPhgHZj4oBCZCqAKOQnAEB4MACdwAAACAArgMhAP//JwDIAykAzAMsAP//LgD//zsA//8mIP//CzDMAxEwzAMATswDKk7MA4ZOzAP2TswD/U7MA0hROgR3U8wDzFPMA+pTzAPwU8wDJ1TMA0BUzANXVMwDYlTMA8hUzAPfVMwD5lTMA0pVzANmVcwDG1bMA1dXzANXWcwDfVk+BPlbzAMxXEIEIF/MA01iTASKYswDL2XMAyxnzANhZ8wDZWdQBJpnzAO2Z8wDOWjMA/VozAO1a8wDoWxUBPZ0zAPGdswDz3bMA9h2zAPNecwDxH7MA1B/zAOLiMwDho/MA9mPzAOjkMwDWgAAACAAZAIoAF4ALABkAmEAYgBjAGYAZABqAGcAbgBpAHQAagB8AGwAgABtAIQAbgCIAG8AjABwAJAAdACUAHUAmgB3AKIAeQCmAAowXgAQMF4ASFGqAOpTqgBDVKoAzlSqAOZUqgAUVaoASlWqAO9VqgB9WewA+VuqADFcMgERYnYBEWOqAGVnqgChbH4BLHuCAdl+qgBMiKoAgYmqAPaLqgDYj4YB2Y+KAQmQqgCjkJwBAeDsAXMAAAAhAP//KQDMAywA//8uAP//OwD//yYg//8LMMwDETDMAwBOzAMqTswDhk7MA/ZOzAP9TswDSFE6BHdTzAPMU8wD6lPMA/BTzAMnVMwDQFTMA1dUzANiVMwDyFTMA99UzAPmVMwDSlXMA2ZVzAMbVswDV1fMA1dZzAN9WT4E+VvMAzFcQgQgX8wDTWJMBIpizAMvZcwDLGfMA2FnzANlZ1AEmmfMA7ZnzAM5aMwD9WjMA7VrzAOhbFQE9nTMA8Z2zAPPdswD2HbMA815zAPEfswDUH/MA4uIzAOGj8wD2Y/MA6OQzAMCAAAAdABYBAIAAABvAFwEAgAAAGYAYAQCAAAAdgBkBAQAAAAgAGgEdABuBAYAAABjAHQEdAB4BHcAfAQEAAAAbACABG0AhAQEAAAAIACIBCcAjAQCAAAAcwCQBAIAAAB0AJQEAgAAAGsAmAQIAAAAIACcBCwAnAQuAJwEJiCcBAoAAAAgAJwELACcBC4AnARhAMYEJiCcBAIAAABlAMoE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"),
            },
            new LiteralGuard[] { // head_disclaimer
                new LiteralGuard("^(?:(?=[上之从以刚前当昨那])(?:(?:上一?|上上|那一?|前一?)(?:(?=[关周回场局把次趟轮])(?:轮|次|回|局|场|把|周|关|趟))|刚刚|以前|从前|之前|昨天|上次|前天|当时|刚才))(?:(?=[他你她它我的])(?:的|我|我们|你|你们|他|她|他们|它|))*[^,;!.]{0,12}(?:|).{0,32}(?:(?=[一之了以完已得的着过])(?:[过得着了完]|以前|的时候|之后|已经|之前|一下))[^,;!.]{0,16}[!.?]*$", 40, "\u0001上一关|\u0001上一周|\u0001上一回|\u0001上一场|\u0001上一局|\u0001上一把|\u0001上一次|\u0001上一趟|\u0001上一轮|\u0001上上关|\u0001上上周|\u0001上上回|\u0001上上场|\u0001上上局|\u0001上上把|\u0001上上次|\u0001上上趟|\u0001上上轮|\u0001上关|\u0001上周|\u0001上回|\u0001上场|\u0001上局|\u0001上把|\u0001上次|\u0001上趟|\u0001上轮|\u0001之前|\u0001从前|\u0001以前|\u0001刚刚|\u0001刚才|\u0001前一关|\u0001前一周|\u0001前一回|\u0001前一场|\u0001前一局|\u0001前一把|\u0001前一次|\u0001前一趟|\u0001前一轮|\u0001前关|\u0001前周|\u0001前回|\u0001前场|\u0001前天|\u0001前局|\u0001前把|\u0001前次|\u0001前趟|\u0001前轮|\u0001当时|\u0001昨天|\u0001那一关|\u0001那一周|\u0001那一回|\u0001那一场|\u0001那一局|\u0001那一把|\u0001那一次|\u0001那一趟|\u0001那一轮|\u0001那关|\u0001那周|\u0001那回|\u0001那场|\u0001那局|\u0001那把|\u0001那次|\u0001那趟|\u0001那轮"),
                new LiteralGuard("(?<![a-z])(?:(?=[ahmnosty])(?:she|he|they||somebody|someone|nobody|(?:(?=[amoty])(?:that|the|a|my|our|your)) [a-z]{1,20})) (?:(?=[dhnsw])(?:never |did not |didn't |wouldn't |shouldn't |would not |hadn't |hasn't |haven't |won't |don't |doesn't |does not |do not ))(?:(?:(?=[aenortu])(?:ever|usually|normally|often|always|really|actually|even|exactly|typically)) )?(?:(?:(?=[aeilmnoprstw])(?:ask|tell|want|mean|say|order|send|allow|need|expect|promise|recommend|think|intend|suggest|advise|agree|plan|propose|like|remember|recall))[a-z]* )", 40, " did not | didn't | do not | does not | doesn't | don't | hadn't | hasn't | haven't | never | shouldn't | won't | would not | wouldn't "),
                new LiteralGuard("(?<![a-z])(?:(?=[belpu])(?:previously|last (?:(?=[gmrstwy])(?:round|time|year|game|shift|season|month|week))|earlier (?:on|today)|back then|used to)) .{0,30}(?:|)", 40, "\u0002back then|\u0002earlier |\u0002last |\u0002previously|\u0002used to"),
                new LiteralGuard("^(?:(?=[他咱她我])(?:我|他|他们|她|咱们|我们|))?(?:(?=[估大好想感猜觉认记说])(?:觉得|认为|记得|感觉|猜|估计|想起|好像|大概|说过))(?:(?=[从似可大好已都])(?:好像|可能|已经|大概|都|从来|似乎))?(?:没(?:有)?|不(?:(?=[会可必是用能要需])(?:用|要|能|必|是|会|可能|需要))|无须).{0,16}", 40, "\u0001他们估计|\u0001他们大概|\u0001他们好像|\u0001他们想起|\u0001他们感觉|\u0001他们猜|\u0001他们觉得|\u0001他们认为|\u0001他们记得|\u0001他们说过|\u0001他估计|\u0001他大概|\u0001他好像|\u0001他想起|\u0001他感觉|\u0001他猜|\u0001他觉得|\u0001他认为|\u0001他记得|\u0001他说过|\u0001估计|\u0001咱们估计|\u0001咱们大概|\u0001咱们好像|\u0001咱们想起|\u0001咱们感觉|\u0001咱们猜|\u0001咱们觉得|\u0001咱们认为|\u0001咱们记得|\u0001咱们说过|\u0001大概|\u0001她估计|\u0001她大概|\u0001她好像|\u0001她想起|\u0001她感觉|\u0001她猜|\u0001她觉得|\u0001她认为|\u0001她记得|\u0001她说过|\u0001好像|\u0001想起|\u0001感觉|\u0001我们估计|\u0001我们大概|\u0001我们好像|\u0001我们想起|\u0001我们感觉|\u0001我们猜|\u0001我们觉得|\u0001我们认为|\u0001我们记得|\u0001我们说过|\u0001我估计|\u0001我大概|\u0001我好像|\u0001我想起|\u0001我感觉|\u0001我猜|\u0001我觉得|\u0001我认为|\u0001我记得|\u0001我说过|\u0001猜|\u0001觉得|\u0001认为|\u0001记得|\u0001说过|\u0001估计|\u0001大概|\u0001好像|\u0001想起|\u0001感觉|\u0001猜|\u0001觉得|\u0001认为|\u0001记得|\u0001说过"),
                new LiteralGuard("(?<![a-z])(?:(?=[histwy])(?:i|we|he|she|they|you|)) (?:(?=[dn])(?:never|don't|do not|doesn't|didn't)) (?:really )?(?:(?=[anotu])(?:normally|often|typically|usually|always)) .{0,19}", 40, "always |normally |often |typically |usually "),
            },
            new LiteralGuard[] { // independent_withdrawal
                new LiteralGuard("(?:^|[ ,;…!.])(?:[ ,]*)?(?:(?:(?=[ahjnoprw])(?:oh|no|nah|actually|okay|all right|well|right|just|please|wait|hang on|hold it))[ ,;.!]+){0,3}(?:(?=[cdfhilnrstuw])(?:(?:(?=[cdfirstuw])(?:scrap|cancel|drop|strike|scratch|forget|take back|disregard|withdraw|undo|retract|ignore|skip|ditch)) (?:what i (?:just |already )?(?:said|asked(?: for)?|requested|told you)|(?:that|this|the|my)(?: (?:last|previous|earlier))?(?: (?:one|request|[a-z]+))?|(?:that )?i (?:ever )?(?:asked|said (?:anything|something|it)))|never ?mind|stop (?:right )?now|hold it|let's (?:skip|forget|drop) it))(?:[, ]+(?:(?=[afprt])(?:|please|thanks|for now|after all|right now|actually|all of it))){0,3}(?:[.,;!.…]+ *(?:(?:(?=[aghilmnpstwy])(?:i|we|it|that's|he|she|you|they|there|the|my|let's|let me|something|probably|wrong|no|not|too|sorry|thanks|it's|gotta|got|all|need|that))(?:[a-z ',-]{0,74})?))?[.,!… ]*$", 40, "cancel |disregard |ditch |drop |forget |hold it|ignore |let's |never mind|nevermind|retract |scrap |scratch |skip |stop now|stop right now|strike |take back |undo |withdraw "),
                new LiteralGuard("(?:^|[,;!.…])(?:(?=[你先可就我暂现还这那都])(?:我看|那个|还是|先|现在|你|这回|暂时|可以|就|都)){0,3}(?:(?=[不先])(?:不必|不需要|不用|不要|先不|不想|不准))[^ ?!.;,…]{0,9}[了啦咯吧哈啊](?:[,;!.…](?:(?=[你保先咱够太就已怕我挺暂有没现留等算谢这那都马])(?:这样|我|等|都|有|现在|算|留|那就|就|谢|先|咱|已经|没|没事|保持|够|你|太|暂时|挺|怕|马上))[^?]{0,28})?[。.!, …]*$", 40, "不准|不必|不想|不用|不要|不需要|先不"),
            },
            new LiteralGuard[] { // other_objects
                new LiteralGuard("(?:|).{0,11}[,.;!… ]+(?:(?=[其别剩])(?:其余|剩下|其它|其他|别))(?:(?=[几的那])(?:的|那些|几个|那几件|那些东西))?(?:(?=[不先就暂都])(?:都|先|就|暂且|暂时|不用|先别)){0,3}(?:(?=[不先免别放留算])(?:不(?:(?=[做动弄必理用碰管要])(?:要|用|动|管|做|弄|必|理|碰))|别(?:管|动|弄|碰)|放(?:着|一放|放)|先不管|算了|免了|留着))[了啦吧哈啊]*[. ,!…]*$", 40, "不做|不动|不弄|不必|不理|不用|不碰|不管|不要|免了|别动|别弄|别碰|别管|放一放|放放|放着|留着|算了"),
                new LiteralGuard("(?<![a-z])(?:(?=[dfils])(?:leave|ignore|forget|don't touch|don't bother with|skip)) (?:all )?(?:the )?(?:other ones|rest|others|everything else)(?: alone| as is| for now| please)*[. ,!…]*$", 40, "\u0002don't bother with |\u0002don't touch |\u0002forget |\u0002ignore |\u0002leave |\u0002skip "),
            },
            new LiteralGuard[] { // revoke_choice
                new LiteralGuard("(?:[的吧啊那一只把个件 ,!…;.]*)(?:[诶哎啊嗯呃哦唔不]*不是[, ]+|(?:(?=[不哎哦啊搞改等说选错])(?:哦不|不(?=[ ,!…;.])|不不|哎不|啊不|等等?|不对|等会儿?|等一下|错了|啊不是|说错了|选错了|搞错了|改口|哎不是))[ ,!…;.]*(?:(?=[就应我挑换改是来要还选])(?:换|改|来|要|就|选|挑|换成|改成|是|我的意思|我(?:要|想|说|指)|还是|我选|应该|改选)))[^]{0,18}", 40, "不|改口|等|错了"),
                new LiteralGuard("(?:(?=[不先别放])(?:不(?:是|要|想)|别|不要|不用|先不|放弃))(?:(?=[做刚弄挑用要这选那])(?:要|选|挑|用|弄|做|那个|那台|那样|这次|刚才说的))?.{0,14}(?:(?=[反应我换改来用要选])(?:我(?:(?=[想指要说选])(?:说|要|指|选|想))(?:(?=[找挑的看要说选])(?:说|要|的|找|看|挑|选))*是|换成|改选|改成|应该是|应该用|换一个|来|换|用|选|要|反过来|我指))", 40, "不想做|不想刚才说的|不想弄|不想挑|不想用|不想要|不想这次|不想选|不想那个|不想那台|不想那样|不想|不是做|不是刚才说的|不是弄|不是挑|不是用|不是要|不是这次|不是选|不是那个|不是那台|不是那样|不是|不用做|不用刚才说的|不用弄|不用挑|不用用|不用要|不用这次|不用选|不用那个|不用那台|不用那样|不用|不要做|不要刚才说的|不要弄|不要挑|不要用|不要要|不要这次|不要选|不要那个|不要那台|不要那样|不要|先不做|先不刚才说的|先不弄|先不挑|先不这次|先不选|先不那个|先不那台|先不那样|先不|别做|别刚才说的|别弄|别挑|别用|别要|别这次|别选|别那个|别那台|别那样|别|放弃做|放弃刚才说的|放弃弄|放弃挑|放弃用|放弃要|放弃这次|放弃选|放弃那个|放弃那台|放弃那样|放弃"),
                new LiteralGuard("(?:.{0,28}.{0,48}|.{0,18}(?:(?=[aeimorsuw])(?:wait|sorry|meant|actually|oops|rather|instead|er,|uh,)).{0,24})[,.!;… ]+(?:(?=[dfilns])(?:not|instead of|don't|skip|forget|leave)) (?:the |that |this )?(?: one)?[ ,!.…]*$", 40, "don't that |don't the |don't this |don't |forget that |forget the |forget this |forget |instead of that |instead of the |instead of this |instead of |leave that |leave the |leave this |leave |not that |not the |not this |not |skip that |skip the |skip this |skip "),
                new LiteralGuard("[.!?,;… ]+(?:no[.,! ]+){1,3}(?:(?:(?=[cdfilnos])(?:leave|skip|forget|scratch|ignore|not|drop|disregard|cancel|omit)) (?:that|it|that one|this one)(?: alone| out| now)?[.!?,;… ]+)(?:.{0,15} )? (?:the |that |this )?", 40, "cancel it|cancel that|cancel this one|disregard it|disregard that|disregard this one|drop it|drop that|drop this one|forget it|forget that|forget this one|ignore it|ignore that|ignore this one|leave it|leave that|leave this one|not it|not that|not this one|omit it|omit that|omit this one|scratch it|scratch that|scratch this one|skip it|skip that|skip this one"),
                new LiteralGuard("(?:i (?:(?=[impw])(?:was going|meant|intended|planned|wanted)) to (?:(?=[achpst])(?:say|ask for|have|take|choose|pick)) ).{0,16}.{0,14}(?:(?=[cgilmpt])(?:give me|let's do|i'll take|make (?:it|that)|go with|pick|choose|try|)) (?:the )?(?: instead| this time| after all| please)*[.! ]*$", 40, "i intended to |i meant to |i planned to |i wanted to |i was going to "),
            },
            new LiteralGuard[] { // deictic_answer
                new LiteralGuard("(?:^|[ ,.])(?:please )?(?:(?=[cdgilptu])(?:use |pick |do |give me |try |i'll take |choose |let's (?:try|do) |i mean |go with ))?(?:(?:the )?same (?:one|thing) as (?:last time|before)|the one (?:(?=[bfio])(?:i (?:(?=[chmpsu])(?:mentioned|pointed|meant|had|used|said|chose|picked))|over there|from (?:before|earlier)|back there|in (?:there|here)))|(?:that|this) (?:one|there|[a-z]{2,20}(?: one)?[, .!]*(?:you know|please|from (?:earlier|before))))(?:[ ,!…;.?]|$)", 40, "before|last time|that |the one |this "),
                new LiteralGuard("(?:(?=[他你她我])(?:我|你|他|她|))(?:(?=[刚头手拿指旁桌脚说跟身边那面])(?:手[上里头中]|边上|旁边|刚才指的|说的|拿着的|指着的|那边|脚边|跟前|面前|桌上|身上|头上))(?:的)?(?:这|那)(?:一|几)?[个台份把卷张只件本条盆根组支罐段棵袋块枚辆种套架盏瓶盘双匹]", 40, "他刚才指的|他头上|他手上|他手中|他手头|他手里|他拿着的|他指着的|他旁边|他桌上|他脚边|他说的|他跟前|他身上|他边上|他那边|他面前|你刚才指的|你头上|你手上|你手中|你手头|你手里|你拿着的|你指着的|你旁边|你桌上|你脚边|你说的|你跟前|你身上|你边上|你那边|你面前|她刚才指的|她头上|她手上|她手中|她手头|她手里|她拿着的|她指着的|她旁边|她桌上|她脚边|她说的|她跟前|她身上|她边上|她那边|她面前|我刚才指的|我头上|我手上|我手中|我手头|我手里|我拿着的|我指着的|我旁边|我桌上|我脚边|我说的|我跟前|我身上|我边上|我那边|我面前|刚才指的|头上|手上|手中|手头|手里|拿着的|指着的|旁边|桌上|脚边|说的|跟前|身上|边上|那边|面前"),
                new LiteralGuard("^(?:[ ,]*)?(?:(?=[和就照跟还])(?:跟|和|还跟|还和|就照|就跟|照))(?:(?=[上之刚原昨])(?:之前|刚才|上回|上次|原来|昨天))(?:的|一样)", 40, "和上回一样|和上回的|和上次一样|和上次的|和之前一样|和之前的|和刚才一样|和刚才的|和原来一样|和原来的|和昨天一样|和昨天的|照上回一样|照上回的|照上次一样|照上次的|照之前一样|照之前的|照刚才一样|照刚才的|照原来一样|照原来的|照昨天一样|照昨天的|跟上回一样|跟上回的|跟上次一样|跟上次的|跟之前一样|跟之前的|跟刚才一样|跟刚才的|跟原来一样|跟原来的|跟昨天一样|跟昨天的"),
            },
            new LiteralGuard[] { // count_left
                new LiteralGuard("(?:first|1st) (?:one )?(?:counting )?(?:from|on) (?:the |your |my )?left\\b", 40, "1st counting from |1st counting on |1st from |1st on |1st one counting from |1st one counting on |1st one from |1st one on |first counting from |first counting on |first from |first on |first one counting from |first one counting on |first one from |first one on "),
                new LiteralGuard("从左(?:(?=[侧头手边面])(?:边|侧|面|手|头))?(?:向|到|往)?右?[数起算边]*第?[一1](?![0-9])", 40, "从左"),
            },
            new LiteralGuard[] { // count_right
                new LiteralGuard("(?:first|1st) (?:one )?(?:counting )?(?:from|on) (?:the |your |my )?right\\b", 40, "right"),
                new LiteralGuard("从右(?:(?=[侧头手边面])(?:边|侧|面|手|头))?(?:向|到|往)?左?[数起算边]*第?[一1](?![0-9])", 40, "从右"),
            },
            new LiteralGuard[] { // edge_answer
                new LiteralGuard("(?:(?=[偏最正贴靠])(?:最|靠|偏|正|贴着))[左右](?:(?=[一侧头手方的端第起边那面])(?:边|侧|手|头|面|端|方|起|那|第|的|一))", 40, "偏右|偏左|最右|最左|正右|正左|贴着右|贴着左|靠右|靠左"),
                new LiteralGuard("(?<![a-z])all the way (?:on|over|to|over on) (?:the |your |my )?(?:left|right)\\b", 40, "\u0002all the way "),
            },
            new LiteralGuard[] { // withdraw_speech
                new LiteralGuard("(?:\\A|[ ,!?.;…—])(?:forget|ignore|disregard) (?:that )?i (?:ever )?(?:spoke|said (?:it|anything|something)|asked)(?:[, ]+(?:thanks|please))?[ !?.…]*\\Z", 40, "disregard|forget|ignore"),
            },
            new LiteralGuard[] { // trailing_veto
                new LiteralGuard("(?:\\A|[ ,!?.;…—])(?:(?:(?=[abhjnopsuw])(?:please|just|hey|actually|sorry|oh|nah|nope|no|on second thought|wait|okay|well|um|uh|but|hang on))[ ,.!]+){0,3}(?:(?=[cdfhilnopsuw])(?:(?:wait|hold|hang)(?: on| up)(?: (?:a |one )?(?:(?=[bms])(?:moment|sec|second|minute|bit)))?|(?:(?=[cdfipsuw])(?:skip|cancel|forget|ignore|scratch|disregard|drop|undo|withdraw|stop|pause))(?:(?=[ ])(?: it| this| that| everything| those| both| (?:the |my )?(?:last|previous|whole) (?:(?=[bcoprt])(?:one|bit|part|request|thing|order|command))))|(?:on second thought|nah|nope)[, ]+(?:no(?: thanks)?|(?:i'm |we're )?(?:all )?(?:good|fine|ok|okay))|i(?:'ve| have)? (?:take|took|am taking) (?:it|that|everything) back|i(?:'ve| have)? changed my mind|leave (?:(?=[beit])(?:it|that|them|both|things|everything)) (?:alone|be|as is|where (?:it is|they are))|ignore me|cancel|wait|stop|never ?mind|(?:don't|do not)(?: (?:do (?:that|it|anything)|bother|touch (?:that|it|anything)))?))(?:[, ]+(?:(?=[afinpt])(?:now|for now|for the moment|please|thanks|after all|(?:it(?:'s| is)|that's) (?:fine|okay|ok)|(?:i'll|i will) (?:do|handle) (?:it|this|that)(?: myself)?))){0,3}[ !?.…]*\\Z", 40, "cancel|disregard |do not|don't|drop |forget |hang on|hang up|hold on|hold up|i am taking |i changed my mind|i have am taking |i have changed my mind|i have take |i have took |i take |i took |i've am taking |i've changed my mind|i've take |i've took |ignore |leave |nah|never mind|nevermind|nope|on second thought|pause |scratch |skip |stop|undo |wait|withdraw ", -1, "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"),
                new LiteralGuard("(?:\\A|[ ,!?.;…—]|了|吧|只|个|把|(?<!其余)(?<!剩下)(?<!其他)(?<!其它)(?<!别)的)(?:(?:(?=[不停先其别哎就等算请还那都])(?:哎呀|哎|那个|算了|算啦|停|等等|等下|等会儿?|不对|不用|别了|不急|不|先|还是|就|都|其实|请))[, ]*){0,4}(?:(?:(?=[今先暂现还这])(?:先|暂时|现在|这次|今天|这回|还是))?(?:(?=[上不交停先刚前剩我打放没给这])(?:停{1,4}(?:(?=[一下住手])(?:下|一下|一停|住|手))?|打住|先不动|没事(?:了|啦)|先?放(?:在)?(?:(?=[一原回着这那])(?:这|那|这边|那边|原处|一边|那里|这里|回去|着))(?:儿|里)?|不(?:(?=[必用要需麻])(?:要|用|必|需要|麻烦))(?:(?=[了你做动啦帮])(?:了|啦|做了|动了|帮了|你了))|(?:这件事|剩下的|这次)?(?:交)?给?我(?:来|自己|自己来)(?:(?=[做办动处就弄搞])(?:就行|就好|就可以|动手|处理|搞定|弄|办|做))|我(?:又|已经)?(?:反悔|改(?:了)?主意|改变主意)|(?:刚刚|刚才|前面|上面)(?:的|说的|那句|我说的)?(?:就|都)?当我没说))[了啊哈啦吧哦呀嘛呢呗]{0,3}|别(?:(?=[做动去弄忙拿碰管继])(?:继续|去|动|拿|忙|做|弄|碰|管))(?:了|啦)?)[ !?.…]*\\Z", 40, "上面就当我没说|上面当我没说|上面我说的就当我没说|上面我说的当我没说|上面我说的都当我没说|上面的就当我没说|上面的当我没说|上面的都当我没说|上面说的就当我没说|上面说的当我没说|上面说的都当我没说|上面那句就当我没说|上面那句当我没说|上面那句都当我没说|上面都当我没说|不必了|不必你了|不必做了|不必动了|不必啦|不必帮了|不用了|不用你了|不用做了|不用动了|不用啦|不用帮了|不要了|不要你了|不要做了|不要动了|不要啦|不要帮了|不需要了|不需要你了|不需要做了|不需要动了|不需要啦|不需要帮了|不麻烦了|不麻烦你了|不麻烦做了|不麻烦动了|不麻烦啦|不麻烦帮了|停|先不动|刚刚就当我没说|刚刚当我没说|刚刚我说的就当我没说|刚刚我说的当我没说|刚刚我说的都当我没说|刚刚的就当我没说|刚刚的当我没说|刚刚的都当我没说|刚刚说的就当我没说|刚刚说的当我没说|刚刚说的都当我没说|刚刚那句就当我没说|刚刚那句当我没说|刚刚那句都当我没说|刚刚都当我没说|刚才就当我没说|刚才当我没说|刚才我说的就当我没说|刚才我说的当我没说|刚才我说的都当我没说|刚才的就当我没说|刚才的当我没说|刚才的都当我没说|刚才说的就当我没说|刚才说的当我没说|刚才说的都当我没说|刚才那句就当我没说|刚才那句当我没说|刚才那句都当我没说|刚才都当我没说|别做|别动|别去|别弄|别忙|别拿|别碰|别管|别继续|前面就当我没说|前面当我没说|前面我说的就当我没说|前面我说的当我没说|前面我说的都当我没说|前面的就当我没说|前面的当我没说|前面的都当我没说|前面说的就当我没说|前面说的当我没说|前面说的都当我没说|前面那句就当我没说|前面那句当我没说|前面那句都当我没说|前面都当我没说|我又反悔|我又改主意|我又改了主意|我又改变主意|我反悔|我已经反悔|我已经改主意|我已经改了主意|我已经改变主意|我改主意|我改了主意|我改变主意|我来|我自己|打住|放一边|放原处|放回去|放在一边|放在原处|放在回去|放在着|放在这|放在那|放着|放这|放那|没事了|没事啦"),
            },
            new LiteralGuard[] { // withdraw_now
                new LiteralGuard("(?:^|[,;.!?…—] *)(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?=[bcdfhijklnpstuwy上不之先刚别前就暂现目还这])(?:(?:please |just |you (?:can|may) )?(?:(?=[cdfistuw])(?:scratch|strike|forget|cancel|drop|ignore|withdraw|take back|disregard|undo)) (?:(?=[imtw])(?:it all|that one|that order|my (?:previous|last|earlier) (?:(?=[cimor])(?:instruction|request|message|order|command))|what i (?:just )?(?:said|asked)))|(?:no[, ]+)?(?:keep|leave) (?:(?=[beit])(?:both|everything|things|them|it)) (?:as (?:it is|they are)|where (?:it is|they are)|alone)|(?:i would|i'd) rather not (?:do|have|try) (?:this|that|it)|(?:you can )?(?:stand down|hold off|hold up|back off)|(?:let's|we (?:can|should)|please) (?:skip|drop|forget|ditch) (?:this|that|it|the whole thing)|(?:no need to|don't bother)(?: | with| to)? (?:anything|either|either of them)|(?:(?=[暂现目这])(?:暂时|现在|目前|这回|这次))?(?:先|还是|就先)?(?:(?=[不先别])(?:不麻烦你|不劳烦你|不查了|不做了|不用帮忙|别忙了|别管了|先放一放|别继续|不继续))|(?:(?=[上之刚前])(?:刚才|刚刚|前面|之前|上面))(?:说的|的)?(?:(?=[话那])(?:话|那[句个条项次]|那个要求|那件事|那道命令|那条要求))(?:就|先|全都)?(?:(?=[不作取撤收算])(?:算了|作废|不算|撤回|收回|取消))))(?:[ ,]+(?:(?=[aefilpr])(?:for now|after all|right now|please|entirely||let me think(?: about it)?|i(?:'ll| will) do it)))*(?:[了啦吧哈啊哦呀]*)(?:[, ]+(?:(?=[我等辛])(?:|等我回来|我再想想|我再想一想|我来就好|辛苦了)))?[ !?.…]*\\Z", 40, "back off|don't bother|hold off|hold up|i would rather not |i'd rather not |it all|keep |leave |let's |my earlier |my last |my previous |no need to|please |stand down|that one|that order|we can |we should |what i |上面|不做了|不劳烦你|不查了|不用帮忙|不继续|不麻烦你|之前|先放一放|刚刚|刚才|别忙了|别管了|别继续|前面", -1, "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"),
            },
            new LiteralGuard[] { // conditional_effect
                new LiteralGuard("(?<![a-z])(?<!you )(?:(?=[cdhimsw])(?:would|could|might|can|will|does|did|should|is|was|has)) (?:(?:(?=[amty])(?:the |a |an |your |my ))(?:|)|[a-z]{2,24}ing (?:the )?| (?:the )?)(?:[, ]|$)", 40, "\u0002can |\u0002could |\u0002did |\u0002does |\u0002has |\u0002is |\u0002might |\u0002should |\u0002was |\u0002will |\u0002would "),
                new LiteralGuard("(?<![a-z])(?:(?=[adhist])(?:i(?:'d| would) like to know|i (?:wonder|was wondering) (?:why|when|whether)|i wonder if|are you (?:sure|aware)|do you remember|(?:he|she|they|) (?:(?=[aoptw])(?:promised|offered|agreed|wanted|tried)) to))\\b", 40, "\u0002are you |\u0002do you remember\u0003|\u0002i was wondering wh|\u0002i wonder if\u0003|\u0002i wonder wh|\u0002i would like to know\u0003|\u0002i'd like to know\u0003|agreed|offered|promised|tried|wanted"),
                new LiteralGuard("(?:(?:(?=[代咋在好怎是有用还长])(?:有几|有多|有没|是不是|有没有|有哪些|怎么样|是啥|咋样|在哪儿|好不好|还在不在|用了多久|代表什么|长什么样)).{0,9}[?么吗呢]?|(?:(?=[不想记])(?:不清楚|想知道|记不清|记不起来|想不起来)).{0,10})[!?.]*\\Z", 40, "不清楚|代表什么|咋样|在哪儿|好不好|怎么样|想不起来|想知道|是不是|是啥|有几|有哪些|有多|有没|用了多久|记不清|记不起来|还在不在|长什么样"),
                new LiteralGuard("(?:这|那|哪)(?:[句段行条]|个词)(?:(?=[命字指提文消要话])(?:话|字|消息|指令|命令|文字|提示|要求)).{0,16}.{0,20}(?:[么吗嘛?]|对不对)", 40, "哪个词|哪句|哪条|哪段|哪行|这个词|这句|这条|这段|这行|那个词|那句|那条|那段|那行"),
                new LiteralGuard("(?:(?=[万举假如比要设])(?:要是|如果|假设|假如|万一|设想|举例|比方))(?:(?=[你叫可我有给要让])(?:我|你|有|让|叫|要|给|可以||)).{0,48}", 40, "万一|举例|假如|假设|如果|比方|要是|设想"),
            },
            new LiteralGuard[] { // offer_choice
                new LiteralGuard("(?:(?=[ !,.?cdghijlmoprst…先定就帮想拿指挑换整来用给要试说还这选那])(?:(?:^|[ ,.!?…])(?:[ ,]*)?(?:(?=[jmt])(?:that |this |the |just |maybe |the one ))?(?:|left|right)(?: one)? (?:(?:would|will|should|could) (?:do|be (?:(?=[fgnp])(?:nice|great|fine|good|perfect)))|(?:sounds?|works?|looks?|seems?) (?:(?=[bfglpr])(?:for me|like (?:a plan|a good (?:option|choice))|right|fine|good|great|perfect|best))|is (?:the one|fine|my (?:pick|choice)))|(?<![a-z])(?:(?=[cdghilmops])(?:(?:(?=[gls])(?:go|going|stick|sticking|let's go)) (?:with|for)|i(?:'d| would| will|'ll)? (?:(?=[clmptw])(?:like|prefer|take|pick|choose|want|mean))|get(?: me)?|give(?: me)?|choose|pick|i say|how about|make (?:it|that)|only|do|do me|let's (?:try|do|take|pick))) (?:(?=[ajt])(?:the |just |this |that |a ))?(?:(?=[cfno])(?:|one\\b|nearest|closer|further|farther|farthest|closest))|(?:(?=[就帮想指挑换来给要说还这选那])(?:选|挑|要|指|说|换|想|给我|帮我|来|还是|那就|就先|这回|这次))(?:(?=[一就指是来用的要选])(?:的|是|来|一下|就|选|用|要|指))(?:(?=[一个只把这那])(?:那|这|个|只|把|一))?(?:了|呀|吧|啊)?|(?:(?=[先定就拿挑换整来用给要试还选那])(?:选|挑|要|用|拿|给我|整|就|来|先|还是|那就|定|试试|换成))(?:(?=[这那])(?:这个|那个|这把|那把|这只|那只))?(?:[ ,.!]|了|吧|优先|就|好|$)|(?:一个|那[个件只把]|这[个件只把])?(?:(?=[也优先准可听好就得最正没行麻])(?:就[够好可行对它是]|也[行成好可]|最好|麻烦了|优先|先[来试拿]|听[着起]来?[挺还不很]|好啦|得了|行了|正好|准没错|可以|没错))|(?:\\A|[ ,.!?…])(?:[ ,]*)?(?:(?=[jot])(?:the |that |this |just |only |one ))?(?:(?: one)?|那一?[个件只把]|这一?[个件只把])(?:[, .!]+(?:(?=[fipt就拜谢麻])(?:then|it is|this time|please|first|for me|for now|thanks|thank you||就它了|麻烦了|拜托了|谢谢))){0,3}))[ !?.…]*\\Z", 40, "\u0002choose |\u0002do |\u0002get |\u0002give |\u0002go for |\u0002go with |\u0002going for |\u0002going with |\u0002how about |\u0002i choose |\u0002i like |\u0002i mean |\u0002i pick |\u0002i prefer |\u0002i say |\u0002i take |\u0002i want |\u0002i'd choose |\u0002i'd like |\u0002i'd mean |\u0002i'd pick |\u0002i'd prefer |\u0002i'd take |\u0002i'd want |\u0002i'll choose |\u0002i'll like |\u0002i'll mean |\u0002i'll pick |\u0002i'll prefer |\u0002i'll take |\u0002i'll want |\u0002let's do |\u0002let's go for |\u0002let's go with |\u0002let's pick |\u0002let's take |\u0002let's try |\u0002make it |\u0002make that |\u0002only |\u0002pick |\u0002stick for |\u0002stick with |\u0002sticking for |\u0002sticking with |could |is fine|is my choice|is my pick|is the one|look |looks |seem |seems |should |sound |sounds |will |work |works |would |也可|也好|也成|也行|先|可以|听着不|听着很|听着挺|听着还|听起不|听起很|听起挺|听起还|好啦|定|就|得了|拿|挑|换成|整|最好|来|正好|没错|用|给我|行了|要|试试|还是|这一个|这一件|这一只|这一把|这个|这件|这只|这把|选|那一个|那一件|那一只|那一把|那个|那件|那只|那把|麻烦了|", -1, "AgBWAFIAAAAgAKIAIQCiACwAogAuAKIAPwCiAGMAuABkALwAZwDAAGgAyABpAMwAagDSAGwA1gBtANoAbwDeAHAA4gByAOYAcwDqAHQA7gAmIKIASFHyAJpb8gAxXPoALl4EAfNgCAH/YvIAB2MIARFjHAFiYzYBdGXyAGVnHAEodfIA2X5MAYGJHAHVi1AB9IsIAdiPVAHZj1gBCZAcAaOQaAEB4HYBAuCmAUoAAAAgAKIAIQCiACwAogAuAKIAPwCiAGMAuABkALwAZwDAAGgAyABpAMwAbAC+AW0AwgFvAMYBcADiAHMA6gAmIKIASFHyAJpb8gAxXPoALl4EAfNgCAH/YvIAB2MIARFjHAFiYzYBdGXyAGVnHAEodfIA2X5MAYGJHAHVi1AB9IsIAdiPVAHZj8oBCZAcAaOQ0AEB4NQBFAAAAGoA0gBsAPgBbQD8AW8AAAJyAOYAdADuANmPBAKjkBACAeAcAgLgpgECAAAAaAAqAgIAAABvAC4CBgAAAGUAMgJpADYCbwA6AgIAAABvAEACBAAAACAARAInAFQCAgAAAHUAWgICAAAAZQBeAgIAAABhAGQCAgAAAG4AagICAAAAaQBwAgIAAABpAHQCAgAAAHQAeAICAAAAaAB8AgYAAADZj4QCo5CMAgHglAIIAAAASFEIAdmPhAKjkIwCAeCUAgIAAAARYggBEgAAAABOqAIxXKwCB2OsAi9mrAJlZ6wCKHWsAoR2rAKBiawCCZCsAhgAAAAATqgCMVysAgdjrAIvZqwCZWesAih1rAKEdqwCgYmsAtmPhAIJkKwCo5CMAgHglAIUAAAAAE6oAjFcrAIQYvIAB2OsAi9mrAJlZ6wCKHWsAoR2rAKBiawCCZCsAgIAAAARYhwBAgAAANWL8gACAAAAL2YcAQ4AAAAATrwCKk7GAvZOxgLqU8YC3lYIAYpixgIhawgBDAAAAABO1AIqTsYC9k7GAupTxgIxXBwBimLGAi8AAAAgAN4CIQAIAywAKAMuAAgDPwBEAyYgRAMATlADX05UAxhPXgNIUWIDxlFqA+9TbgMsVHIDfVl4AzFcfAOXX4wDAGeQA2NrlAOhbJgDTIicA9mPoAOjkKoDu560AxYAAAAgAKYBLACmAWoA0gBsAPgBbQD8AW8AAAJyAOYAdADuANmPBAKjkBACAeAcAgIAAABlALgDAgAAAGEAvAMCAAAAbgDAAwQAAADeVggBIWsIAQIAAAAxXBwBIgAAAABOUANfTlQDGE9eA0hRYgPGUWoD71NuAyxUcgN9WXgDMVx8A5dfjAMAZ5ADY2uUA6FsmANMiJwD2Y+gA6OQqgO7nrQDAgAAAGUAxAMCAAAAYQDIAwIAAABuAMwDCgAAAABOvAIqTsYC9k7GAupTxgKKYsYCCgAAAABO1AIqTsYC9k7GAupTxgKKYsYCDQAAACAA3gIhAAgDLAAoAy4ACAM/AEQDJiBEAwIAAABvANIDAgAAACAA1gMCAAAAdADqAwIAAAB2AO4DBAAAACAA8gNpAPgDAgAAAHcA/AMOAAAAYwAABGwABARtAAgEcAAMBHMAEgR0ABYEdwAaBAQAAABkACIEbAAmBAIAAABzACoEBAAAAGYALgR0ADIEBAAAAGsANgR5ADoEBAAAAGUAPgRsAEIEAgAAAGMARgQCAAAAZwBKBAIAAABpAE4EBgAAAGEAUgRlAFYEaQBaBAYAAAAqTl4E6lNeBIpiXgQGAAAAKk5eBOpTXgSKYl4EEwAAACAARAMhAEQDLABEAy4ARAOGTkQDGE9iBCdURAN9WUQDMVxEAwIAAAALTqwCDgAAAABOZgQqTmYE6lNmBIpiZgTZj2YEo5BmBAHgagQIAAAAKk7GAvZOxgLqU8YCimLGAg0AAAAgAAgDIQAIAywAKAMuAAgDPwBEAyYgRAMIAAAAKk7GAvZOxgLqU8YCimLGAikAAAAgAAgDIQAIAywAKAMuAAgDPwBEA2MAfgRmAIIEaQCIBGwAjgRvAJIEcACWBHMAmgR0AKIEdwCmBCYgRAMxXKwE3GKwBCKMtAS7nrgEAuDGAh8AAAAgAAgDIQAIAywAKAMuAAgDPwBEA2YAggRpALwEcACWBHQAogQmIEQDMVysBNxisAQijLQEu564BALgxgIaAAAAIAAoAyEAKAMsACgDLgAoA2YAggRpALwEcACWBHQAogQxXKwE3GKwBCKMtAS7nrgEAuDGAgsAAAAgAEQDIQBEAy4ARAM/AEQDJiBEAwIAAAAqTsAECAAAAO9TRAN9WUQDEGJEA0yIRAMCAAAASFFEAwYAAAD/YkQDZWdEA9WLRAMCAAAAoWzeBAIAAADlTkQDBAAAAEB34gR3jeIEAgAAAGZVRAMOAAAA71NEAx9ZRAN9WUQDg1tEA/lbRAMvZkQDTIhEAwIAAACGTkQDAgAAAH1ZRAMCAAAAfVlEAwIAAAAZlUQDAgAAAIZORAMIAAAAKk7ABPZOwATqU8AEimLABAgAAAAqTsAE9k7ABOpTwASKYsAEAgAAAOZw7gQCAAAAdAAyBAIAAABrADYEAgAAAGwA8gQCAAAAZgAuBAIAAAB5ADoEBAAAAGUAPgRsAPYEAgAAAG8A+gQSAAAAYQD+BGMAAgVmAAYFagAMBW0AEAVuABQFbwAYBXQAHAUB4EQDAgAAACAAIAUCAAAAZQA0BQQAAABmADgFdwA8BQIAAABuAEAFAgAAACAARAUCAAAAaABIBQIAAABpAEwFAgAAAGUAUAUEAAAAaQBUBXIAWAUCAAAAYQBcBQIAAABhAGAFBgAAAGEAZAVpAGgFbwBsBQIAAAAgAHAFAgAAAGwAIgQCAAAAdAB+BQIAAAB0AIIFAgAAACcAhgUCAAAAZQCKBQIAAABiAI4FAgAAACAAkgUCAAAAeQCaBQIAAABrAJ4FAgAAAGgAogUCAAAAYwCmBQIAAAB0AKoFAgAAACAArgUCAAAAcwC8BQIAAAAB4JQCAgAAAEhRRAMCAAAAAeBqBBMAAAAgAEQDIQBEAy4ARAM/AEQDJiBEA4ZORAMnVEQDQFREA0pVRAMCAAAAbwDABQQAAABpAMQFbwDIBQQAAABzAMwFdADQBQIAAABvANQFAgAAAG4A2AUCAAAAbADcBQYAAABlAOAFaADkBW8A6AUCAAAAaADsBQQAAABpAPQFbwD4BQIAAACDW/4FAgAAAFhiAgYCAAAAIozGAgIAAADmcAYGAgAAAHQA0AUcAAAAX05UAxhPXgNIUWIDxlFqA+9TbgMsVHIDfVl4AzFcfAOXX4wDAGeQA2NrlAOhbJgDTIicA7uetAMCAAAAGZVEAwoAAAANTkQDiF9EAzpjRANlZwoG2I9EAwIAAACGTkQDAgAAAHkAngUCAAAAeQAUBgIAAABzABgGAgAAACAAHAYCAAAAbAAoBgQAAABhACwGdQAwBgIAAAB1ADQGAgAAAGUAngUCAAAAZQA4BgIAAABuADwGAgAAAGgAQAYSAAAAYQD+BGMAAgVmAAYFagAMBW0ASAZuABQFbwAYBXQAHAUB4EQDAgAAACAATAYCAAAAbwBgBgIAAABpAGQGAgAAAGcAaAYCAAAAYQBsBgIAAABvAHAGAgAAAGsAdAYCAAAAYQB4BgIAAABjAHwGAgAAAGUAgAYCAAAAeQCeBQIAAABrAIQGAgAAAG4AiAYCAAAAbACMBgIAAAB1AJAGDAAAAGMAAARsAAQEbQAIBHAADAR0ABYEdwCUBgIAAAAgAJgGAgAAACAApAYCAAAAcwCyBgIAAAAgALYGAgAAAGUAvAYGAAAA2Y8EAqOQEAIB4MAGAgAAACAAzgYCAAAAIADkBgIAAAB0AIIFAgAAAGsA9gYCAAAAIACYBgwAAABsAPgBbwD8BnIA5gDZjwQCo5AQAgHgHAICAAAAIACYBgIAAAB1AAAHAgAAAHIABAcCAAAAcgAIBwIAAAAgAAwHAgAAACAAFAcCAAAAbwAYBwIAAABlABwHAgAAAGUAKgcCAAAAZQAuBwIAAABvADIHAgAAAHUANgcGAAAAYQA6B2UAPgdpAEIHAgAAAGwARgcEAAAAcgBKB3UATgcCAAAAhk7GAgIAAACGTsYCAgAAAIZOxgIIAAAADU5EA4hfRAM6Y0QD2I9EAwIAAAAgAJIFAgAAAGUAngUKAAAAYwACBWYABgVuABQFbwAYBQHgRAMCAAAAbwBSBwIAAAByAFYHAgAAAHIAWgcCAAAAcwBeBwIAAABhAGIHAgAAAGUARAMGAAAAYQBmB2UAagdpAG4HAgAAAGUAngUSAAAAYQD+BGMAAgVmAAYFagAMBW0AcgduABQFbwAYBXQAHAUB4EQDAgAAAHIAngUCAAAAdAB2BwIAAAAgAPIDAgAAAGIAegcCAAAAbwB+BwIAAABlAJ4FAgAAAG4AngUCAAAAawCeBQIAAABmAIIHAgAAAGUAngUCAAAAdACeBQIAAABsACIEAgAAAGwAhgcCAAAAYQBkBQoAAABsAPgBcgDmANmPBAKjkBACAeAcAgwAAABjAH4EaQCKB2wAjgRvAI4HcwCaBHcApgQCAAAAIACSBwQAAABpAJwHdACgBwIAAAAgAKQHDQAAACAArAchAAgDLAAoAy4ACAM/AEQDJiBEAxQAAABhAP4EYwACBWYABgVqAAwFbgAUBW8AGAV0ABwF2Y8EAqOQEAIB4MAGEAAAAGEA/gRjAAIFZgAGBWoADAVuABQFbwAYBXQAHAUB4EQDBAAAACAA8gNpAM4HAgAAAG4A0gcCAAAAbADWBwIAAABzANoHAgAAACAA3gcGAAAAZgDkB20A6Ad0AOwHAgAAAGkA8AcCAAAAawD0Bw0AAAAgAPoHIQAIAywAKAMuAAgDPwBEAyYgRAMCAAAAYQAiCAIAAABtACYIAgAAAHUALAgCAAAAbgAwCAIAAABuADQIAgAAAG4AxgICAAAAcwA4CAIAAABsADwIAgAAAGsAQAgCAAAAbABGCAIAAABzAEoIAgAAAHQATggCAAAAdABSCAIAAAB0AFYIAgAAAHIAWggCAAAAdABeCAIAAAAgABwGAgAAAHMAYggCAAAAZQCeBQIAAABoAJ4FAgAAAG8AZggCAAAAcwBqCAIAAABlAG4IAgAAAGQAIgQCAAAAcwDMBQIAAABuAHIICAAAAGQAdghnAHoIcAB+CHQAgggCAAAAdACeBQIAAABoAIgIBgAAAGwA+AFyAOYAAeCCBSEAAAAgAAgDIQAIAywAKAMuAAgDPwBEA2YAggRpALwEbwCMCHAAlgR0AKIEJiBEAzFcrATcYrAEIoy0BLueuAQC4MYCAgAAAG4AkAgCAAAAZQCUCAIAAABkADwIAgAAAHQAxgIEAAAAbQCYCG4AnAgCAAAAaQCgCAIAAAB5AKQIAgAAAGgAqAgCAAAAcwDGAgQAAAAgAKwIcwC6CCcAAAAgAAgDIQAIAywAKAMuAAgDPwBEA2MAfgRmAIIEaQCIBGwAjgRwAJYEcwCaBHQAogR3AKYEJiBEAzFcrATcYrAEIoy0BLueuAQC4MYCAgAAAHMAvggEAAAAIACsCHMAuggCAAAAbADCCAIAAABkAMYIAgAAAGsAzAgCAAAAIADSCAIAAAAgANYIBAAAACAArAhzALoIAgAAAGQAPAgCAAAAZQDcCAIAAABoAOIIAgAAAGgA5ggCAAAAIAAcBgIAAABlAOoIAgAAACAAHAYCAAAAIAAcBgIAAAB1AO4IAgAAAGUAngUCAAAAcgCeBQIAAABlAPIIAgAAAG8AngUCAAAAbwBoBgIAAABpAPYIBAAAAGEA+ghyAP4IAgAAAGEAAgkCAAAAbgAGCQIAAABnAGgGAgAAACAApAcCAAAAZQDGAgIAAABvAAoJAgAAAG4ADgkCAAAAIAASCQIAAABlABgJDAAAAGIAHAlmACAJZwAmCWwALAlwADAJcgA0CQIAAAAgAKwIAgAAAGUAxgICAAAAZAA8CAQAAAAgAKwIcwC6CAQAAAAgADgJcwDGAgIAAAB0ADwJBAAAAGIAQAlkAEQJBAAAAHIARANzAEgJAgAAAGUATAkCAAAAZQBSCQIAAABzAFYJAgAAAHQAngUCAAAAIABaCQIAAABjAGYJAgAAAGsAagkCAAAAeQCeBQIAAAB0AJ4FAgAAAGUAxgICAAAAdwDGAgIAAABlAEQDBAAAAGMAbglwAHIJAgAAACAAdgkCAAAAZQB6CQQAAABpAH4JbwCCCQQAAABvAIYJcgCKCQIAAABpAI4JAgAAAGUAkgkCAAAAaQCWCQIAAAB5AJoJAgAAAGkAngkCAAAAZQCiCQIAAABvAEQDAgAAAHQARAMEAAAAcgBEA3MApgkCAAAAcgBEAwIAAAB0AEQDCgAAAGMAfgRpAIoHbACOBHMAmgR3AKYEAgAAAGsAngUCAAAAZQCeBQIAAABoAKoJAgAAAGkArgkCAAAAbwCyCQIAAABzALYJAgAAAG4AugkCAAAAcgC+CQIAAABvAMIJAgAAAGUAxgkCAAAAawDKCQIAAAByAM4JAgAAAGcA0gkCAAAAbwDWCQIAAABtANoJAgAAACAA3gkCAAAAdABEAwIAAABvAOgJAgAAAGMA7AkCAAAAbgDwCQIAAAB0AEQDAgAAAGUARAMCAAAAIAD0CQIAAABkAEQDAgAAAGEA+AkCAAAAZQD8CQIAAABmAAAKAgAAAGgABAoCAAAAdQDGAgIAAABlAMYCCAAAAGYACApnAAwKbgASCnAAFgoCAAAAaQAaCgIAAABrAEQDAgAAAGUARAMCAAAAbQAeCgIAAAB0AEQDAgAAACAAIgoCAAAAZQAmCgIAAAB0AEQDAgAAAGkAKgoEAAAAbwAuCnIAMgoCAAAAaQA2CgIAAABlADoKAgAAAGMAPgoCAAAAZQBEAwIAAABhAEIKAgAAAGMARgoCAAAAbgBKCgIAAABvAE4KAgAAAGUAUgoCAAAAYwBWCgIAAAByAFoKAgAAAGUARAMCAAAAIABeCgIAAAB0AEQDAgAAAGUARAMCAAAAZABEAwIAAABhAGQKAgAAAGUARAMCAAAAZgBoCgQAAABnAGwKcABwCgIAAAB0AEQDAgAAAGUAdAoCAAAAbwB4CgIAAABsAHwKAgAAAGMAgAoCAAAAbwCECgIAAABhAIgKAgAAAHQARAMCAAAAZACMCgIAAABuAEQDAgAAACAAkAoEAAAAYwCWCm8AmgoCAAAAaACeCgIAAABwAKIKAgAAAG8ApgoCAAAAdACqCgIAAABpAK4KAgAAAGkAsgoCAAAAYwC2CgIAAABvALoKAgAAAGUARAMCAAAAbgBEAw=="),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?:(?=[只就我挑换本给要请这选那])(?:就是|这次是|就它|那就是|我说的就是|本轮是|就那|只要|请选|选|挑|要|就|给我|换给我|这两|那两))[^,.!?]{0,9}(?:(?=[一了优吧呀呢啊就才那都])(?:吧|啊|呀|呢|都要|了|优先|才对|一个|那只|就行)){0,3}|(?:(?:(?=[cgilpst])(?:pick|choose|take|select|get|give me|i choose|i mean|i want|i'll take|let's do|go with|let's go with)) )?(?:the |this |that |a )? (?:(?=[abinouw])(?:in|at|behind|below|on|by|next to|under|over|beside|between|with|inside|outside)) (?:the |a )?[a-z -]{1,22})[ !?.…]*\\Z", 40, "就|挑|本轮是|给我|要|这两|这次是|选|那两| at | behind | below | beside | between | by | in | inside | next to | on | outside | over | under | with "),
            },
            new LiteralGuard[] { // progress_report
                new LiteralGuard("(?:^|[ ,.!?])(?:(?:你|您)(?:(?=[们刚已是现还这])(?:们|现在|刚才|这会儿|还|是不是|已经)){0,3}(?:正?在|开始|准备好).{0,12}.{0,16}(?:(?=[?么吗呢嘛没])(?:么|没|吗|[嘛呢]|\\?))|(?:(?=[估似好看])(?:似乎|好像|看来|看起来|估计))?(?:(?=[不无没])(?:没法|没办法|不能够|不方便|无法|不可能|不具备)).{0,9}|(?:do you (?:(?=[hlprt])(?:like|prefer|love|think|recall|remember|hate))|i (?:swear|believe)|(?:you )?think (?:the )? (?:(?=[cimw])(?:is|may|could|might|will))|(?:are|were) you (?:currently |still |just )?) )", 40, "are you |do you |i believe|i swear|think |were you |不具备|不可能|不方便|不能够|准备好|在|开始|无法|没办法|没法"),
            },
            new LiteralGuard[] { // property_statement
                new LiteralGuard("(?<![a-z])(?:(?:(?=[at])(?:that|this|the|a|an)) [a-z ]{1,30}(?:(?=[binou])(?:of|on|in|under|near|by|next to|below)) (?:the )? (?:(?=[fhilsuw])(?:looks?|is|was|sounds?|feels?|has|used to))|(?:i|we) (?:really |(?:(?=[ajkqs])(?:quite|kind of|kinda|sort of|absolutely|just)) )?(?:(?=[ahlmnrs])(?:like|love|hate|adore|noticed?|remember|saw|miss|admire)) (?:the [a-z ]{1,24} (?:on|of) )?(?:the )?|[a-z]{2,24}ing (?:the )? (?:(?=[cimsw])(?:would|could|might|will|can|should|is|was)) )", 40, "\u0002a |\u0002an |\u0002that |\u0002the |\u0002this |admire |adore |hate |ing the  |ing  |like |love |miss |notice |noticed |remember |saw "),
                new LiteralGuard("(?:[的上里这那边面]*)(?:.{0,8}(?:(?=[不似变听在坏太好居掉摸有漏看真竟裂褪闻])(?:看[起着上]|听起|听着|摸[起着]|闻[起着]|真[香漂美可好难特亮重旧棒绝大有酷]|好[看酷帅香萌美绝可爱]|太[香美贵便重沉旧大响长矮慢轻亮好]|好像|似乎|好[看美重]极了|有点|居然|竟然|有些|漏水|坏了|褪色|裂了|掉色|变色|在响|在动|不见了)))", 40, "不见了|似乎|变色|听着|听起|在动|在响|坏了|太亮|太便|太响|太大|太好|太慢|太旧|太沉|太矮|太美|太贵|太轻|太重|太长|太香|好像|好可|好帅|好爱|好看|好绝|好美|好萌|好酷|好重极了|好香|居然|掉色|摸着|摸起|有些|有点|漏水|看上|看着|看起|真亮|真可|真大|真好|真旧|真有|真棒|真漂|真特|真绝|真美|真酷|真重|真难|真香|竟然|裂了|褪色|闻着|闻起"),
                new LiteralGuard("(?: one)? (?:(?=[bcfhilnrstw])(?:is |was |has |had |looks? |feels? |sounds? (?!(?:good|fine|right|great)\\b)|smells? |seems? |reminds? |belongs? |tastes? |needs? |costs? ))", 40, " belong | belongs | cost | costs | feel | feels | had | has | is | look | looks | need | needs | one belong | one belongs | one cost | one costs | one feel | one feels | one had | one has | one is | one look | one looks | one need | one needs | one remind | one reminds | one seem | one seems | one smell | one smells | one sound | one sounds | one taste | one tastes | one was | remind | reminds | seem | seems | smell | smells | sound | sounds | taste | tastes | was "),
            },
            new LiteralGuard[] { // renewed_request
                new LiteralGuard("(?:\\A(?:wait (?:a (?:sec|second|minute)|one (?:sec|second|minute))[, ]+)?|[.!?;…] *)(?:(?:(?=[ahnow])(?:|hey|okay|now|actually|well))[ ,]*){0,2}(?:(?:(?=[clpw])(?:please|(?:can|will|would|could) you(?: please)?|let's|could i (?:ask|trouble) you to|can i get you to|would you mind)) (?:just |now |quickly |also )? (?:the |that |this |a )?(?: (?:(?=[afnprtw])(?:again|for me|for us|please|first|now|today|real quick|right away|as well|when you can)))*|(?:(?=[劳拜方能请麻])(?:请|麻烦|拜托|劳驾|劳烦|能否|能不能|能不能请|方便|能麻烦))(?:你|您)?(?:(?=[一也先再将帮把替来给能请顺])(?:来|先|顺便|再|也|替我|给我|帮忙|帮我|帮我们|帮咱们|给我们|替我们|把|将|能|请|一下)){0,6}(?:(?:(?=[一下个那])(?:一下|下|个|一遍|一眼|那只|那个|那把|那份))?|(?:(?=[也先再给顺])(?:也|先|再|给我|给|顺便))?)(?:(?=[一下了可吧呀呗哈啊啦嘛好成行])(?:一下|下|一回|好|了|吧|哈|呗|啊|呀|嘛|啦|好吗|成吗|可以吗|行吗|行不)){0,4})[ !?.…]*\\Z", 40, "can i get you to|can you|could i |could you|let's|please|will you|would you|劳烦|劳驾|拜托|方便|能不能|能否|请|麻烦"),
            },
            new LiteralGuard[] { // polite_framing
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?=[劳另帮拜记请还顺麻])(?:顺便|顺手|另外|还要|麻烦|请|帮忙|帮我|劳烦|拜托|记得))(?:[你您我了呀先也帮忙就下把用再请 ,]{0,10})(?:[给还也都再先去顺便帮忙]{0,4}|[一下那这只个把台张]{0,5})(?:了|一下|好){0,2}[吧哈啊呀呗啦嘛][ !?.…]*\\Z", 40, "劳烦|另外|帮忙|帮我|拜托|记得|请|还要|顺便|顺手|麻烦"),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:any chance (?:of |you (?:could|can|would) )|could i (?:ask|trouble|bother) you to |(?:i'd|i would) (?:really )?appreciate it if you (?:could|would) |(?:could|can) you (?:do me |do us )?a (?:quick )?favou?r and )(?:just |please |possibly )? (?:the |that |this )?(?:[, ]+(?:(?=[afinopt])(?:please|if possible|thanks|thank you|for (?:me|us)||this time|now|once more|again)))*[ !?.…]*\\Z", 40, "any chance |can you |could i |could you |i would appreciate it if you|i would really appreciate it if you|i'd appreciate it if you|i'd really appreciate it if you"),
            },
            new LiteralGuard[] { // narrow_reply
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?=[ijlopt])(?:just |only |the |i'll take |i want |let's (?:do|try|go with) |please )){0,3}(?:(?: one)?|(?:one )?(?:to (?:your|my|the) (?:left|right)|(?:nearest|closest|furthest|farthest)(?: to| from)? (?:you|me)))(?:[, .!]+(?:(?=[acfinpt])(?:(?:if (?:it(?:'s| is)|that(?:'s| is)) (?:(?=[afo])(?:okay|ok|fine|all right|alright))|if (?:you (?:could|can)|possible|you don't mind|that's doable))|nothing else|no others|and no other|for (?:me|now)|please|thanks|thank you|appreciate it||(?:i'm )?curious (?:what|how) [a-z ]{1,27})))*[ !?.…]*\\Z", 40, "closest|farthest|furthest|nearest|to my |to the |to your |"),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?:(?=[先劳就我拜给要请还这选那麻])(?:这回|那就|就|要|我要|那|先|还是|那个|那只|那把|这把|这个|这只|我选|我指的是|我挑|我想要|我说的是|选|请|给我|麻烦|拜托|劳驾))[, ]*){0,4}(?:|(?:(?=[偏右在左最正靠])(?:最|在|靠|左手|右手|正|偏)){0,2}(?:左|右)[手边侧面方的头]*(?:(?=[这那])(?:那个|那只|那件|那台|那把|那边|那种|这一只|这个|这个的))?|(?:离|靠|最靠)[你我](?:(?=[最近远那])(?:最近|最远|那只|最近的|近一点|远一点|近一些|远一些))(?:的|那个)*)(?:(?=[吧呀呗哈哦啊啦好就的这那])(?:[的啊吧呀哈啦呗哦]|那个|好了|就好|这一只|那一只|那一个)){0,5}(?:[,! ]+(?:(?=[其别剩谢辛麻])(?:|谢谢[你您啦啊]*|辛苦[你您啦啊了]*|麻烦了|(?:(?=[其别剩])(?:别的|其他的?|其它的?|其余的?|剩下的?))(?:都|就|先|暂时)*(?:(?=[不别放算])(?:不要|不管|不用管|不用|放着|别动|算了))[了吧啊]*)))*[ !?.…]*\\Z", 40, "右|左|离你最近|离你最远|离你近一些|离你近一点|离你远一些|离你远一点|离你那只|离我最近|离我最远|离我近一些|离我近一点|离我远一些|离我远一点|离我那只|靠你最近|靠你最远|靠你近一些|靠你近一点|靠你远一些|靠你远一点|靠你那只|靠我最近|靠我最远|靠我近一些|靠我近一点|靠我远一些|靠我远一点|靠我那只|"),
            },
            new LiteralGuard[] { // final_repair
                new LiteralGuard("[^]{0,25}(?:(?=[cimostw不其口哦嘴应我打抱按换搞改认让说还选重])(?:口误|说岔|说拧|嘴瓢|选错|按错|说错|搞反|认反|打错|搞错|让我重选|重来|重新选|选反|抱歉|不好意思|不对|哦不|我的意思是|其实我想|我想说|我指的是|我选的是|我要的[是就]|应该是|还是换|改主意|换成|改成|改选|\\b(?:(?=[cimostw])(?:sorry|i (?:meant|mean)|my (?:mistake|bad)|wrong (?:way|one|order|item)|oops|whoops|correction|change (?:my (?:choice|pick)|that|it) to|on second thought|make (?:that|it)|the other way (?:round|around)))\\b))[^]{0,28}(?:[ ,]*(?:(?=[ioprt吧呀啊就才那])(?:那个|那把|那一只|吧|呀|啊|才对|才是|就好|instead|please|thanks|rather|one|)))*[ !?.…]*\\Z", 40, "\u0002change |\u0002correction\u0003|\u0002i mean|\u0002make |\u0002my bad\u0003|\u0002my mistake\u0003|\u0002on second thought\u0003|\u0002oops\u0003|\u0002sorry\u0003|\u0002the other way |\u0002whoops\u0003|\u0002wrong |不好意思|不对|其实我想|口误|哦不|嘴瓢|应该是|我想说|我指的是|我的意思是|我要的就|我要的是|我选的是|打错|抱歉|按错|换成|搞反|搞错|改主意|改成|改选|认反|让我重选|说岔|说拧|说错|还是换|选反|选错|重新选|重来"),
            },
            new LiteralGuard[] { // counted
                new LiteralGuard("第[ ]*(?:[一二两三四五六七八九十百零〇]+|[0-9]+)(?![一二两三四五六七八九十百零〇0-9]|次|天|(?:(?=[关回场局段组轮])(?:场|轮|回|组|关|局|段))[了啦啊呵吧哈][,.!…])|(?<![a-z0-9])(?:[0-9]+(?:st|nd|rd|th)|(?<!a )(?<!one )second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth|twentieth)(?![a-z0-9]| (?:(?=[aglt])(?:time|ago|later|thought|thoughts|guess))\\b)", 40, "nd|rd|st|th|第"),
            },
            new LiteralGuard[] { // order_left
                new LiteralGuard("(?<!往)(?<!向)(?<!到)从?左(?:起|(?:(?=[侧头手边面])(?:边|侧|手|面|头))?(?:往|向|到)右(?:数|看|算)?|(?:(?=[侧头手边面])(?:边|侧|手|面|头))?(?:数|算)(?:起|过来)?)", 40, "左"),
            },
            new LiteralGuard[] { // order_right
                new LiteralGuard("(?<!往)(?<!向)(?<!到)从?右(?:起|(?:(?=[侧头手边面])(?:边|侧|手|面|头))?(?:往|向|到)左(?:数|看|算)?|(?:(?=[侧头手边面])(?:边|侧|手|面|头))?(?:数|算)(?:起|过来)?)", 40, "右"),
            },
            new LiteralGuard[] { // literal_second
                new LiteralGuard("(?:(?=[aghjosw])(?:a|one|just a|wait a|spare a|give me a|hold on a)) second(?:[,.! ]|$)", 40, "a second|one second"),
            },
            new LiteralGuard[] { // transit
                new LiteralGuard(" (?:(?=[not])(?:this|the next|next|the last|our next|our last)) stop[ !?.…]*\\Z", 40, " next stop| our last stop| the last stop| this stop"),
            },
            new LiteralGuard[] { // spoken_veto
                new LiteralGuard("(?:^|[,;.!?…— ]+)(?:(?:(?=[ajnopruw])(?:wait|nope|oh|actually|never mind|nah|no|okay|um|please|really|just))[, ]+){0,3}(?:(?=[dhijklmnostw])(?:i (?:didn't|did not|don't|do not) mean (?:it|that|that request)|i(?:'ll| will) (?:do (?:that|it)|handle (?:that|it)|take (?:that|it) from here)(?: myself)?|let(?:'s| us) not(?: do (?:that|it))?|(?:just |only |i(?:'m| am| was) (?:just |only )?)?(?:kidding|joking|messing (?:about|around)|teasing)|(?:don't|dont|do not)(?: (?:(?=[cdmst])(?:touch|do|move|try|take|change|start|continue|make))(?: (?:(?=[ait])(?:that|it|this|a thing|anything)))?)?|(?:wait|hang on|hold on)(?: (?:a |one )?(?:sec|second|moment|minute))?|stop|no more|no thanks|never ?mind|scrap (?:it|that)))(?:[ ,]+(?:(?=[afnoprty])(?:again|please|now|yet|for now|anymore|thanks|thank you||though|really|actually|after all|okay|fine|right now))){0,3}[ !?.…]*\\Z", 40, "do not|don't|dont|hang on|hold on|i did not mean |i didn't mean |i will |i'll |joking|kidding|let us not|let's not|messing a|never mind|nevermind|no more|no thanks|scrap |stop|teasing|wait"),
                new LiteralGuard("(?:^|[ ,!?;.…—])(?:(?:(?=[不你先别哎就暂现等算请还这那都])(?:等等|不|不用|算了|算啦|先|那|暂时|还是|别|就|请|哎|哎呀|都|现在|你|这次))[, ]*){0,4}(?:(?=[不住停别开我打搁放没说逗闹])(?:(?:(?=[我])(?:我|我只|我就是|我是|我只是))?(?:(?=[开没说逗闹])(?:说错了|开玩笑|开个玩笑|说着玩|说说而已|闹着玩|逗你玩|逗你呢|没说要你[做弄拿动管碰]|没让你[做弄拿动管碰]))|住手|打住|停手|停|别|别忙|不要|不用|不必(?:麻烦)?|不要[动管碰弄做]|搁着|放着|不要再[动管碰弄做]|别再[动管碰弄做]))(?:(?=[了吧呀呢哈啊啦嘛就玩的着而])(?:着|玩|就好|就行|而已|的|呢|啦|哈|啊|吧|呀|嘛|了)){0,4}(?:[, ]*(?:谢谢|麻烦了|))?[ !?.…]*\\Z", 40, "不必|不用|不要|住手|停|别|开个玩笑|开玩笑|打住|搁着|放着|没让你|没说要你|说着玩|说说而已|说错了|逗你呢|逗你玩|闹着玩"),
            },
            new LiteralGuard[] { // speech_source
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?=[dhimstwy])(?:did (?:(?=[histwy])(?:you|she|he|they|we|i)) (?:ever |really |just )?(?:say|tell|give|ask)|(?:(?=[hmstwy])(?:she|he|they|we|you|(?:my|the) [a-z]{1,18})) (?:(?=[abcimostw])(?:suggests?|suggested|insists?|insisted|ordered|asked|believes?|wanted|mentioned|claims?|claimed|says?|said|thought|thinks?))|i (?:never|didn't|did not) (?:(?=[ast])(?:say|said|ask|asked|tell|told))|i (?:asked|wanted|told|need) (?:(?=[hst])(?:her|him|them|somebody|someone)) to|do not(?: |,)(?=|)))(?= ||)", 40, " asked| believe| claim| insist| mentioned| ordered| said| say| suggest| think| thought| wanted|did he |did i |did she |did they |did we |did you |do not |do not,|i did not |i didn't |i need |i never |i told "),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?:[一-龥]{1,5}|)(?:(?=[上之刚当])(?:刚|刚才|刚刚|上次|刚刚还|之前|当时))?(?:(?=[以叫告对建提曾表让说问])(?:问了?我|对[我你他她]说|说过吗|说[你我他她]?要|建议|表示|曾说|以为|提议|告诉我|(?<!没)说(?!的)[, :]*|让你|叫你))|(?:(?=[他你假千她如我是])(?:我说过吗|假如|如果|是否|我不希望你|是不是你说|你是不是说|千万不要|他要|她要|我听说)))[^]{0,48}(?:|)", 40, "他要|以为|假如|千万不要|叫你|告诉我|她要|如果|建议|我不希望你|提议|是否|表示|让你|说|问了我|问我"),
            },
            new LiteralGuard[] { // withdraw_turn
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?:(?=[停先慢等])(?:等一下|等一等|等会儿?|等下|等等|停一下|等我一下|慢着|先等等|停|停停))[ ,.!…]*)?(?:(?=[今先暂现这])(?:先|暂时|现在|这回|今天|这次|暂且))?(?:(?=[不别甭])(?:别|甭|不要|不用|不必|不))(?:(?=[再去帮忙急把替给])(?:急着|再|去|忙着|急于|给我|替我|帮我|把))?(?:)?[了啦哈啊吧]*(?:[,! .…]+(?:我|让我|等我|先让我)(?:(?=[先再得想来自要还])(?:还|先|再|自己|想|要|得|来)){0,3}(?:(?=[决听弄想查比看考试问])(?:想|看|问|弄|听|查|比较|弄清楚|决定|考虑|试))[^]{0,42})?[ !?.…]*\\Z", 40, "不|别|甭"),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?=[cilps])(?:let's |let us |(?:can|could|shall|should) we (?:just )?|please |i(?:'d like| want) to ))?(?:(?=[acdfprsw])(?:scrap|scrub|cancel|call off|forget|drop|abandon|scratch|ditch|skip|retract|withdraw|put off|pass on)) (?:(?=[aceijlmoprtw])(?:it|that|this|everything|the whole thing|(?:that |the |my )?(?:last |previous |whole |entire )?(?:(?=[cijloprt])(?:idea|thing|plan|request|order|command|choice|one|job|task|lot))|about (?:that |this |it |it all |doing | |[a-z]+ing )?(?:(?=[aeit])(?:any(?:thing)?|every(?:thing)?|it|that|this|the whole thing))))(?:[, ]+(?:(?=[afopt])(?:altogether|after all|for now|for today|please|thanks|okay|ok|))){0,3}[ !?.…]*\\Z", 40, "abandon |call off |cancel |ditch |drop |forget |pass on |put off |retract |scrap |scratch |scrub |skip |withdraw "),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?:(?=[这那])(?:这个|那个|这次|这回|))?(?:(?=[这那])(?:|这一步|这件事|这个|那件事|那一步))(?:(?=[先就暂还这])(?:就|还是|暂时|先|这次)){0,3}(?:(?=[不免别略省算跳])(?:免|免掉|不必|省|算|别做|略过|跳过|不用|省掉|不需要|不做|不弄|不干))(?:(?=[了吧呀咯哈啊啦喽])(?:了|啦|吧|哈|啊|咯|喽|呀)){0,3}|(?:(?=[今先暂现这])(?:这次|今天|现在|这回|先|暂时))?不(?:要|用|必)?(?:|[一-龥]{1,4})[了啦])(?:[,! .…]+(?:(?=[不先多谢麻])(?:先这样|谢谢|谢谢你|多谢|麻烦了|不用了|谢谢啦|谢了|))){1,2}[ !?.…]*\\Z", 40, "不用了|先这样|多谢|谢了|谢谢|麻烦了|"),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:)?(?:(?=[先就暂还这])(?:就|还是|暂时|先|这次)){0,3}(?:(?=[不免略省跳])(?:免|免掉|不必|省|略过|跳过|省掉|不用|不需要))(?:(?=[了吧呀咯哈啊啦喽])(?:了|啦|吧|哈|啊|咯|喽|呀)){1,3}[ !?.…]*\\Z", 40, "不必|不用|不需要|免|略过|省|跳过"),
            },
            new LiteralGuard[] { // recorded
                new LiteralGuard("(?:(?=[上前当我那])(?:上(?:一|两|几|个)(?:(?=[周回天星月次趟])(?:次|回|趟|天|星期|月|周))|前(?:(?=[一两些几段])(?:几|一|两|段|些|些个))(?:(?=[个周回天年日时晚次阵])(?:天|年|次|回|阵|周|日|晚|个月|时间))|上周|上个月|那一天|那天我|当时我|我当初))[^,?.!;]{0,30}", 40, "上一周|上一回|上一天|上一星期|上一月|上一次|上一趟|上两周|上两回|上两天|上两星期|上两月|上两次|上两趟|上个周|上个回|上个天|上个星期|上个月|上个次|上个趟|上几周|上几回|上几天|上几星期|上几月|上几次|上几趟|上周|前一个月|前一周|前一回|前一天|前一年|前一日|前一时间|前一晚|前一次|前一阵|前两个月|前两周|前两回|前两天|前两年|前两日|前两时间|前两晚|前两次|前两阵|前些个个月|前些个周|前些个回|前些个天|前些个年|前些个日|前些个时间|前些个晚|前些个月|前些个次|前些个阵|前些周|前些回|前些天|前些年|前些日|前些时间|前些晚|前些次|前些阵|前几个月|前几周|前几回|前几天|前几年|前几日|前几时间|前几晚|前几次|前几阵|前段个月|前段周|前段回|前段天|前段年|前段日|前段时间|前段晚|前段次|前段阵|当时我|我当初|那一天|那天我"),
                new LiteralGuard("(?:(?=[书传帖报攻教新日留短聊视记论评说贴])(?:[帖贴]子|[视短]频|留言|记录|新闻|传闻|攻略|教程|说明|日记|书上|报纸|聊天里|记录里|视频里|评论区|评论里|论坛上))(?:上|里|中)?(?:(?=[也他又她就明有还])(?:有(?:人|个)?|他|她|就|还|又|也|明明))?(?:(?=[写告建提教演表讲说])(?:提到|说|写|提过|讲|表示|建议|告诉|教|演示|说过))[^?.!;]{0,36}", 40, "书上|传闻|帖子|报纸|攻略|教程|新闻|日记|留言|短频|聊天里|视频|记录|论坛上|评论区|评论里|说明|贴子"),
            },
            new LiteralGuard[] { // unresolved
                new LiteralGuard("\\b(?:i (?:(?=[cdh])(?:haven't|have not|can't|cannot|don't|do not|can't yet)) (?:(?=[cdkprt])(?:decided|decide|pick|tell|choose|know|remember))|(?:don't|not|still not) (?:really |quite )?sure|i(?:'d| would) need [^.!?]{1,35}to (?:know|decide|see|tell)|can i (?:pick|choose)) (?:on )?(?:which|what|who)\\b", 40, " what\u0003| which\u0003| who\u0003"),
                new LiteralGuard("\\b(?:could|would|can|will) you (?:please )?\ue000 (?:one|any) of (?:them|these|those)(?: for me)?[ !?.…]*\\Z", 40, "\u0002can you |\u0002could you |\u0002will you |\u0002would you "),
                new LiteralGuard("(?:(?=[不分忘想搞没看记还])(?:忘了|记不得|不记得|没记住|搞不清|分不清|想不起|不确定|想不起来|不知道|没决定|没想好|没选好|没挑好|没看清|还没选|看不出来))(?:(?=[了到它应挑是究要该选])(?:它|了|是|到底|该|要|究竟|应该|选|挑|)){0,4}(?:哪|谁|什么|啥)", 40, "不知道|不确定|不记得|分不清|忘了|想不起|搞不清|没决定|没想好|没挑好|没看清|没记住|没选好|看不出来|记不得|还没选"),
                new LiteralGuard("(?:名[字称]|叫啥|叫[什么谁]).{0,8}(?:(?=[不忘想没记])(?:忘了|没想起|想不起|不记得|记不[得起]))", 40, "不记得|忘了|想不起|没想起|记不得|记不起"),
                new LiteralGuard("(?:选|挑)(?:这|那)[张只把本块件个条台副].{0,22}(?:我指|我手指|我指着).{0,10}哪", 40, "我手指|我指"),
            },
            new LiteralGuard[] { // explicit_preference
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?=[amt])(?:the |that |this |my |a ))?(?: (?!is |was |not |never |nothing |or |no |if |nor |only )[a-z][a-z-]{0,15})?(?: (?:will|would|should) (?:work|do|be (?:(?=[fginp])(?:good|fine|great|ideal|perfect|nice)))(?: (?:(?=[fgjnptw])(?:fine|nicely|perfectly|well|great|for me|just fine|this time)))?|(?: is|'s) (?:(?:the (?:one|item) )?(?:that )?|what )i(?:(?=[ '])(?:'m interested in| am interested in| want| wanted|(?:'d| would) like| mean| meant| choose| pick| asked for))|[, ]+(?:(?=[dfinptw])(?:without (?:a|any) doubt|no (?:doubt|question)|if (?:that's|that is|it's|it is) (?:possible|an option|available|allowed)|for sure|definitely|please|thanks)))(?:[, ]+(?:please|thanks|then|))?[ !?.…]*\\Z", 40, " am interested in| asked for| choose| mean| pick| should | want| will | would |'d like|'m interested in|definitely|for sure|if it is |if it's |if that is |if that's |no doubt|no question|please|thanks|without a"),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?:(?=[一今咱就应当得想我现直肯要请还这那首麻])(?:那|这回|这次|现在|今天|肯定|当然|还是|那就|首先|直接|就|一定|得|我|咱们|想|要|应该|麻烦|请)){0,6}(?:(?=[决拿挑用给要请选])(?:用|选|挑|拿|选中|选择|要|决定选|请给|给我))(?:(?=[个这那])(?:个|那个|这个|这只|那只|那张|这张))?[《【]?[》】]?)(?:(?=[了吧呀呗哈啊啦嘛最这那])(?:那个|这个|这只|那只|那个吧|那张|这张|呀|吧|啦|哈|啊|嘛|呗|了|最好)){0,3}(?:[,! ]+(?:(?=[拜谢辛麻])(?:谢谢|麻烦|辛苦|谢啦|拜托))[了你啦哈啊]*|[,! ]+)?[ !?.…]*\\Z", 40, "拿|挑|用|给我|要|请给|选"),
            },
            new LiteralGuard[] { // plain_spatial
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?=[gipw])(?:(?:i'll|i will|we'll|we will) (?:have|take|go for|choose)|i (?:choose|want|pick)|give me|please|i'd like)) (?:the |whichever )?(?:(?:one|thing|item) )?(?:nearest|closest|furthest|farthest)(?: to| from)? (?:me|you)(?:[, ]+(?:please|thanks|))?[ !?.…]*\\Z", 40, "closest|farthest|furthest|nearest"),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:can|could|may) i (?:(?=[cghstuw])(?:see|try|have|get|use|take|choose|watch)) (?:the |that )?[a-z-]{1,16} (?:nearest|closest|furthest|farthest)(?: to| from)? (?:me|you) (?:[, ]+(?:please|thanks|))?[ !?.…]*\\Z", 40, " closest| farthest| furthest| nearest"),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?as far (?:over )?to the (?:right|left) as (?:it|you|we|i)(?:'ll| will| can)(?: let (?:me|us|you))?(?:[, ]+(?:please|thanks|))?[ !?.…]*\\Z", 40, "as far "),
            },
            new LiteralGuard[] { // restart
                new LiteralGuard("[,!?.;…— ]+(?:(?=[ahnostw])(?:oops|actually|no|wait|nope|scratch that|that was wrong|hang on))(?:[,!?.;…— ]+(?:(?=[inosw])(?:sorry|wait|no|oops|i (?:was |just )?(?:read|reading|looking at|saw) (?:the )?wrong [a-z]+))){0,2}[,!?.;…— ]+(?:(?:(?:(?=[cilpw])(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind)) )?(?:just |now |quickly )? (?:(?=[amt])(?:the |that |this |my |a ))?(?: (?:(?=[afnpr])(?:again|for me|for us|please|first|now|right away)))?|(?:it's |it is )?(?:(?=[amt])(?:the |that |this |my |a ))? (?:that )?i (?:want|meant|meant you|need) to )[ !?.…]*\\Z", 40, "actually|hang on|no|oops|scratch that|that was wrong|wait"),
                new LiteralGuard("[,!?.;…— ]+(?:[啊哎唉呃噢哦]?说(?:(?=[串反岔拧混漏错])(?:岔|错|反|拧|串|漏|混))了|(?:我|让[我咱])?(?:重新|重|再)(?:说|讲|来)(?:一次|一遍|下|过))[,!?.;…— ]+(?:(?=[你先就帮想我把替直给要请麻])(?:我|想|要|请|麻烦|你|先|给|帮我|把|替我|就|直接)){0,5}(?:(?:(?=[做先再来给])(?:做|给|来|先|再))?|)(?:(?=[一下了吧呀呗哈啊啦嘛好看给让试])(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛)){0,5}[ !?.…]*\\Z", 40, "再来一次|再来一遍|再来下|再来过|再讲一次|再讲一遍|再讲下|再讲过|再说一次|再说一遍|再说下|再说过|说串了|说反了|说岔了|说拧了|说混了|说漏了|说错了|重新来一次|重新来一遍|重新来下|重新来过|重新讲一次|重新讲一遍|重新讲下|重新讲过|重新说一次|重新说一遍|重新说下|重新说过|重来一次|重来一遍|重来下|重来过|重讲一次|重讲一遍|重讲下|重讲过|重说一次|重说一遍|重说下|重说过"),
            },
            new LiteralGuard[] { // reason_clause
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?:(?=[先将帮把替给请麻])(?:把|给|帮我把|请把|麻烦把|请给|帮我给|先把|替我把|替我给|麻烦你把|请你把|将))(?:(?=[也先再帮给顺])(?:也|先|再|给|顺便|帮忙|给我))?|(?:(?=[也做先再来给])(?:做个|也|再|来个|先|给我))?)(?:(?=[一下了吧呀呗哈啊啦嘛好看给让试])(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛)){0,5}[,!.…]+(?:(?=[不以会免好我方省看瞧要让这])(?:免得|省[得的]|这样[我你]|这样就|以免|看看?|瞧瞧?|好让|让我看|方便[我你]|我[好想要]|我没|要不然|不然|会不会))[^]{1,58}[ !?.…]*\\Z", 40, "不然|以免|会不会|免得|好让|我好|我想|我没|我要|方便你|方便我|省得|省的|看|瞧|这样你|这样就|这样我"),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:(?:(?=[cilpw])(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind)) )?(?:just |now |quickly )? (?:(?=[amt])(?:the |that |this |my |a ))?(?: (?:(?=[afnpr])(?:again|for me|for us|please|first|now|right away)))?(?:[.?! ,]+(?:i've|i have|we've|we have) (?:never|always|only) (?:(?=[hknstuw])(?:seen|heard|noticed|wanted|wondered|used|known|tried|tested))|(?: and |[.?! ,]+(?:so |then |and )?)(?:(?=[cfilsw])(?:see if|let's see|let me see|check if|find out if|see whether|we can see|we'll see|i can see))|[,!?. ]+(?:so (?:that )?(?:i|we) can|in order to|because (?:we|i))) [^]{1,58}[ !?.…]*\\Z", 40, "because |check if|find out if|i can see|i have |i've |in order to|let me see|let's see|see if|see whether|so i can|so that i can|so that we can|so we can|we can see|we have |we'll see|we've "),
            },
            new LiteralGuard[] { // direct_close
                new LiteralGuard("[^.!?]{0,40}[,?!…;.]+(?:咱们?|我|你)?(?:(?=[不也你先再可就帮来直给能请顺麻])(?:也|再|来|先|请|麻烦|不如|给我|顺便|帮我|你给|就|能不能|能否|可不可以|能|可以|直接|请你)){0,4}(?:(?=[一下看给让试])(?:一下|下|试试|看看|一遍|一回|一次|给我看看|让我看看|一下试试|一回看看))(?:(?:让我|给我)?(?:(?=[对比看试])(?:比较|比较一下|对比|对比一下|对比对比|比对|比比|看看|试试)))?[吧呀啊呗哈嘛]?[ !?.…]*\\Z", 40, "一下|一回|一次|一遍|下|看看|给我看看|让我看看|试试"),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:can|may|could) i (?:just )? (?:(?=[amt])(?:the |that |this |my |a ))?(?:[, ]+(?:(?=[anpt])(?:|please|now|again|next|this time)))?[ !?.…]*\\Z", 40, "can i |could i |may i "),
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:i(?:'m| am| was)|we(?:'re| are| were)) (?:(?=[aglt])(?:looking for|going for|trying for|aiming for|trying to (?:get|make|create|find))) [^.?!]{1,42}[.!?,]+ (?:make (?:(?=[amt])(?:the |that |this |my |a ))? |(?:(?:(?=[cilpw])(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind)) )?(?:just |now |quickly )? (?:(?=[amt])(?:the |that |this |my |a ))?(?: (?:(?=[afnpr])(?:again|for me|for us|please|first|now|right away)))?)[ !?.…]*\\Z", 40, "aiming for|going for|looking for|trying for|trying to "),
            },
            new LiteralGuard[] { // short_direct
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:给|帮|麻烦|请)?(?:我|咱们?|我们)(?:(?=[也先再只就正特现还都])(?:都|还|也|就|现在|先|再|正好|特别|只))?(?:(?=[希想要需])(?:想|想要|需要|要|希望))(?:(?=[也先再就帮得想替现给能要请那顺麻])(?:那|就|先|现在|得|要|想|也|顺便|再|帮忙|帮我|替我|给我|能不能|请你|麻烦|请)){0,5}[, .…]*(?:(?=[就是用看还这选那])(?:就|还是|用|选|是|看|那个|这个))?(?:那|这)?(?:(?=[个件只台吧呀呗哈啊啦回场块好对幅张批把本条次款段的盆盏盒种组节])(?:[只台本段张件条个把种对盆块盒批幅组款盏场节次回]|的|吧|呀|呗|好|啦|啊|哈)){0,4}[ !?.…]*\\Z|\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))[ ,]*)?(?:[, ]*)?(?:我|咱们?|我们)(?:(?=[也先再只就正特现还都])(?:都|还|也|就|现在|先|再|正好|特别|只))?(?:(?=[希想要需])(?:想|想要|需要|要|希望))(?:(?=[也先再就帮得想替现给能要请那顺麻])(?:那|就|先|现在|得|要|想|也|顺便|再|帮忙|帮我|替我|给我|能不能|请你|麻烦|请)){0,5}(?:(?=[一下了吧呀呗哈啊啦嘛好看给让试])(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛)){0,5}[ !?.…]*\\Z", 40, "咱|我"),
            },
            new LiteralGuard[] { // retract_request
                new LiteralGuard("(?:刚[刚才]|前面|上[一个条次]|这[次条个]).{0,14}(?:(?=[命指操要请那])(?:指令|请求|命令|操作|要求|那句话|那句|那个))(?:(?=[你先帮替给请麻])(?:你|给我|帮我|替我|麻烦|请|先)){0,3}(?:(?=[不作别取忽撤收])(?:撤回?|收回|作废|取消|忽略|不要执行|别执行))", 40, "命令|指令|操作|要求|请求|那个|那句"),
                new LiteralGuard("\\b(?:(?=[cdiruw])(?:withdraw|retract|discard|ignore|undo|cancel)) (?:that|this|the|my) (?:last |previous )?(?:[a-z]+ | )?(?:(?=[ciors])(?:request|command|instruction|selection|operation))\\b", 40, "command\u0003|instruction\u0003|operation\u0003|request\u0003|selection\u0003"),
            },
            new LiteralGuard[] { // repeat_refusal
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:no|nope|nah)[ ,]+){2,}(?:(?=[cdlns])(?:don't\\b|leave\\b|no\\b|stop\\b|cancel\\b))", 40, "cancel\u0003|don't\u0003|leave\u0003|no\u0003|stop\u0003"),
                new LiteralGuard("\\A(?:\ue002[, ]*)?(?:先|还是|算了[, ]*)?不\ue000了?[, ]*不\ue000了?[吧啊啦嘛哈]?(?:$|[,!.…;])", 40, "不"),
            },
            new LiteralGuard[] { // single_refusal
                new LiteralGuard("\\A(?:[, ]*)?(?:(?=[你先咱就我还])(?:还是|先|就|咱们?|我|你)){0,3}(?:不|别|不用|不必)(?:这个|那个|它)?了[啊吧哈]?(?:[,!.…;]|$)", 40, "不必了|不必它了|不必这个了|不必那个了|不用了|不用它了|不用这个了|不用那个了|不了|不它了|不这个了|不那个了|别了|别它了|别这个了|别那个了"),
                new LiteralGuard("[,!.…;](?:(?=[先就已现还这那])(?:这次|现在|先|那就|还是|就|已经)){0,3}(?:不用|不必|无需)(?:(?=[你再帮给麻])(?:再|你|麻烦|帮[我忙]?|给我)){0,3}(?:|[一-龥]{1,3})了[啊吧啦哈]?[.!…]*$", 40, "不必|不用|无需"),
            },
            new LiteralGuard[] { // new_object
                new LiteralGuard("\\A(?:[, ]*)?(?:please )? (?:[a-z][a-z'-]{0,19} ){0,3}[a-z][a-z'-]{0,19}[,;.!] *(?:(?=[imns])(?:no|i mean|sorry|i meant|make it))[,;.!] *(?:the |that |this )?(?: please)?[.!… ]*\\Z", 40, "i mean!|i mean,|i mean.|i mean;|i meant!|i meant,|i meant.|i meant;|make it!|make it,|make it.|make it;|no!|no,|no.|no;|sorry!|sorry,|sorry.|sorry;"),
            },
            new LiteralGuard[] { // choice_question
                new LiteralGuard("\\b(?:which (?:one )?(?:was|is) it|(?:was|is) it|do (?:we|i) want|should (?:we|i) (?:use|choose|pick))\\b.{0,36}\ue001.{0,16}\\bor\\b.{0,16}\ue001", 40, "\u0002do i want\u0003|\u0002do we want\u0003|\u0002is it\u0003|\u0002should |\u0002was it\u0003|\u0002which "),
                new LiteralGuard("(?:好呢?|[呀啊嘛吗])?还是(?:(?=[用要这选那])(?:要|选|用|那个|这个|)){0,2}(?:(?=[?合吗呀呢啊嘛好更来])(?:好呢?|来着|[呢吗呀啊嘛]|更[好合]|合适|\\?))", 40, "吗还是|呀还是|啊还是|嘛还是|好呢还是|好还是|还是"),
            },
            new LiteralGuard[] { // slot_question
                new LiteralGuard("\\b(?:who|which|whose|how (?:many|much|long))\\b.{0,18}\\b(?:(?=[acmostw])(?:said|says|mentioned|wanted|ordered|chose|told|asked))\\b.{0,62}(?:|)", 40, "\u0002how long\u0003|\u0002how many\u0003|\u0002how much\u0003|\u0002which\u0003|\u0002who\u0003|\u0002whose\u0003"),
                new LiteralGuard("(?:.{0,38}|.{0,38}).{0,14}(?:(?=[在得的要])(?:的是|的是不是|的是哪|的叫|的是谁|在哪|要等|得等))(?:(?=[什几叫哪多谁])(?:多少|几[号点时次个分钟]|哪|谁|什么|叫啥))", 40, "在哪|得等|的叫|的是|要等"),
                new LiteralGuard("(?:怎么算|算不算|是否算|能不能算).{0,22}(?:\ue001|\ue000)|(?:\ue000|\ue001).{0,22}(?:算不算|算什么)", 40, "怎么算|是否算|算不算|算什么|能不能算"),
            },
            new LiteralGuard[] { // echo
                new LiteralGuard("\\A不[一-龥]{1,3}不[一-龥]{1,3}(?:$|[,.!;])", 40, "\u0001不"),
            },
            new LiteralGuard[] { // choice_cue
                new LiteralGuard("\\b(?:(?=[bcenostuw])(?:either|both|between|or(?! rather)|which|undecided|torn|can't decide|cannot decide|not sure|still deciding|should(?:n't)? (?:we|i)|could (?:also )?be))\\b", 40, "\u0002between\u0003|\u0002both\u0003|\u0002can't decide\u0003|\u0002cannot decide\u0003|\u0002could |\u0002either\u0003|\u0002not sure\u0003|\u0002or\u0003|\u0002should|\u0002still deciding\u0003|\u0002torn\u0003|\u0002undecided\u0003|\u0002which\u0003"),
                new LiteralGuard("哪[个一只项种张件位台]", 40, "哪一|哪个|哪件|哪位|哪只|哪台|哪张|哪种|哪项"),
                new LiteralGuard("或[者是]|没想好|要不|可能|要不要|没决定|拿不准|还在想|两个都|犹豫|也许", 40, "两个都|也许|可能|或是|或者|拿不准|没决定|没想好|犹豫|要不|还在想"),
            },
            new LiteralGuard[] { // narration
                new LiteralGuard("\\b(?:(?=[abcehioqrstuw])(?:if|unless|when(?:ever)?|once|until|before|after|otherwise|every time|in case|said|says?|saying|read(?:s)?|told|asks?|asked|asking|heard|quote|repeat|remind|tells?|wrote|type|example|command|request|order))\\b", 40, "\u0002after\u0003|\u0002ask\u0003|\u0002asked\u0003|\u0002asking\u0003|\u0002asks\u0003|\u0002before\u0003|\u0002command\u0003|\u0002every time\u0003|\u0002example\u0003|\u0002heard\u0003|\u0002if\u0003|\u0002in case\u0003|\u0002once\u0003|\u0002order\u0003|\u0002otherwise\u0003|\u0002quote\u0003|\u0002read\u0003|\u0002reads\u0003|\u0002remind\u0003|\u0002repeat\u0003|\u0002request\u0003|\u0002said\u0003|\u0002say\u0003|\u0002saying\u0003|\u0002says\u0003|\u0002tell\u0003|\u0002tells\u0003|\u0002told\u0003|\u0002type\u0003|\u0002unless\u0003|\u0002until\u0003|\u0002when\u0003|\u0002whenever\u0003|\u0002wrote\u0003"),
                new LiteralGuard("等[我你他她到\ue001]", 40, "等他|等你|等到|等她|等我|等"),
                new LiteralGuard("说|写", 40, "写|说"),
                new LiteralGuard("问[你我]|有人|喊", 40, "喊|有人|问你|问我"),
                new LiteralGuard("要是", 40, "要是"),
                new LiteralGuard("假[使设如]|想知道|听清了|一旦|转述|告诉|提醒", 40, "一旦|假使|假如|假设|听清了|告诉|想知道|提醒|转述"),
                new LiteralGuard("如果|提示", 40, "如果|提示"),
            },
            new LiteralGuard[] { // refusal
                new LiteralGuard("\\A(?: *)?(?:(?:please )?(?:(?=[cdins])(?:don't|do not|never|stop|cancel|no|not|ignore))\\b|(?:请|先)?(?:(?=[不别忽])(?:别|不要|不许|不用|不必|忽略)))", 40, "cancel\u0003|don't\u0003|ignore\u0003|never\u0003|no\u0003|not\u0003|stop\u0003|不必|不用|不要|不许|别|忽略"),
            },
            new LiteralGuard[] { // speaker
                new LiteralGuard("\\A(?: *)?(?:(?=[ghistw不刚好怎感我时有没看])(?:\\b(?:(?=[ghistw])(?:i|we|it|this|that|something|how|what|where|why|getting|was))\\b|我|没|怎么|刚[刚才]|好像|有点|看不|看起来|感觉|时间|不太))", 40, "\u0002getting\u0003|\u0002how\u0003|\u0002i\u0003|\u0002it\u0003|\u0002something\u0003|\u0002that\u0003|\u0002this\u0003|\u0002was\u0003|\u0002we\u0003|\u0002what\u0003|\u0002where\u0003|\u0002why\u0003|不太|刚刚|刚才|好像|怎么|感觉|我|时间|有点|没|看不|看起来"),
            },
            new LiteralGuard[] { // focus
                new LiteralGuard("\\A(?: *)?(?:(?=[cgjlnptw你先再劳将就帮快把拜替给能请赶顺麻])(?:请|你|麻烦|劳烦|拜托|帮|替|给|把|将|先|顺便|快|赶紧|能|就|再||\\b(?:(?=[cgjlnptw])(?:now|please|can you|could you|would you|will you|let's|then|just|go ahead))\\b))", 40, "\u0002can you\u0003|\u0002could you\u0003|\u0002go ahead\u0003|\u0002just\u0003|\u0002let's\u0003|\u0002now\u0003|\u0002please\u0003|\u0002then\u0003|\u0002will you\u0003|\u0002would you\u0003|你|先|再|劳烦|将|就|帮|快|把|拜托|替|给|能|请|赶紧|顺便|麻烦|"),
            },
            new LiteralGuard[] { // resume_scope
                new LiteralGuard("\\A(?: *)?(?:(?=[你先再就帮快替给请赶那麻])(?:请|先|麻烦|你|帮|替|给|那就|再|就|快|赶紧|(?:(?=[一下吧])(?:一下|一遍|一次|下|吧))))", 40, "你|先|再|就|帮|快|替|给|请|赶紧|麻烦|一下|一次|一遍|下|吧"),
                new LiteralGuard("\ue000 (?:it|that|this)\\b", 40, " it\u0003| that\u0003| this\u0003"),
            },
            new LiteralGuard[] { // final_stop
                new LiteralGuard("\\A(?: *)?(?:(?:please |just |let's )?(?:(?=[acdfilnsw])(?:cancel|abort|stop|never ?mind|forget about|leave (?:it|both|everything) (?:alone|for)|(?:do not|don't) (?:(?=[cdgmpst])(?:do|go|start|touch|move|continue|proceed))|(?:we|i) can do (?:it|that) later))\\b|(?:(?=[两你先啊就还都])(?:两个|啊|先|你|都|还是|就)){0,3}(?:(?=[停别取我打撤算])(?:别[弄动碰做]|别管了|打住|停手|停止|算了|算啦|撤[销回]|取消|我收回|我自己来)))", 40, "abort\u0003|cancel\u0003|do not |don't |forget about\u0003|i can do |leave |never mind\u0003|nevermind\u0003|stop\u0003|we can do |停手|停止|别做|别动|别弄|别碰|别管了|取消|我收回|我自己来|打住|撤回|撤销|算了|算啦"),
            },
            new LiteralGuard[] { // speech_frame
                new LiteralGuard("\\A[^,:;.!?…—]{0,52}\\b(?:(?=[acdiprstwy])(?:say(?:s|ing)?|said|tell(?:s|ing)?|told|ask(?:s|ed|ing)?|report(?:s|ed)?|shout(?:ed)?|yell(?:ed)?|wrote|reads?|texted|typed|posted|advised|warned|announced|insisted|instructs?|prompts|displays|suggested|requested|reminded|dictated|repeated|called|wrote down|(?:i|we) (?:just |suddenly )?(?:remember(?:ed)?|recall(?:ed)?)))(?: (?:(?=[afhmtuy])(?:to|at|for|me|you|us|them|him|her|this|that|the following|aloud|again))){0,2}[,:;.!?…—]+ *", 40, "\u0002advised|\u0002announced|\u0002ask|\u0002called|\u0002dictated|\u0002displays|\u0002i just re|\u0002i re|\u0002i suddenly re|\u0002insisted|\u0002instruct|\u0002posted|\u0002prompts|\u0002read|\u0002reminded|\u0002repeated|\u0002report|\u0002requested|\u0002said|\u0002say|\u0002shout|\u0002suggested|\u0002tell|\u0002texted|\u0002told|\u0002typed|\u0002warned|\u0002we just re|\u0002we re|\u0002we suddenly re|\u0002wrote|\u0002yell"),
                new LiteralGuard("\\A[^,:;.!?…—]{0,52}(?:(?=[一上交例写印发句叮听告喊复字建想打提显有标消游系菜记讲说转通问])(?:[讲说写喊]|转[述告达]|叮嘱|交代|提醒|提过|告诉|建议|通知|听[到见]|记得|复述|想知道|想学|想问|问[我你]|打字|[印标]着|有人发|发消息|[字句]是|一句话|提示是|消息是|例子|字幕弹出|(?:系统|游戏|菜单|上面)提示|显示))(?:[道过着了我你他她的]|一遍){0,2}(?:如下|是这样|是)?[,:;.!?…—]+ *", 40, "一句话|上面提示|交代|例子|写|印着|发消息|句是|叮嘱|听到|听见|告诉|喊|复述|字幕弹出|字是|建议|想学|想知道|想问|打字|提示是|提过|提醒|显示|有人发|标着|消息是|游戏提示|系统提示|菜单提示|记得|讲|说|转告|转达|转述|通知|问你|问我"),
                new LiteralGuard("\\A(?:(?=[ahmt])(?:the|an?|my|his|her|their|this|that)) (?:[a-z]+ ){0,2}(?:(?=[beilmnpqrvw])(?:prompts?|messages?|memo|lines?|recording|voice|note|manual|warning|button|label|quote|poster|example|words?|instructions?|question|passage))(?: (?:(?=[agijpw])(?:is|was|are|were|will be|plays|goes(?: like this)?|just popped up))){0,2}[,:;.!?…—]+ *", 40, "button|example|instruction|label|line|manual|memo|message|note|passage|poster|prompt|question|quote|recording|voice|warning|word"),
            },
            new LiteralGuard[] { // future_frame
                new LiteralGuard("\\A(?:[, ]*)?(?:\\b(?:(?=[abeilotuw])(?:if(?! (?:possible|you|it|that))|unless|once|until|when(?:ever)?|after(?! all)|before|otherwise|later|tomorrow|as (?:soon|long) as|in (?:case|the event|a few)|(?:at|by|on) (?:(?=[dnst])(?:dawn|sunrise|sunset|nightfall|next|the next))|the moment|every time))\\b|(?:(?=[一万下假到只哪如有等要除])(?:要?等(?!等|会|一下|下|得|不及|了)|如果(?!方便|可以|你|没问题)|假[使如设]|一旦|万一|除非|只有|到时|到那|哪天|有朝一日|到?下[个一回次])))[^,:;.!?…—]{0,64}[,:;.!?…—]+ *", 40, "\u0002after\u0003|\u0002as long as\u0003|\u0002as soon as\u0003|\u0002before\u0003|\u0002every time\u0003|\u0002if\u0003|\u0002in a few\u0003|\u0002in case\u0003|\u0002in the event\u0003|\u0002later\u0003|\u0002once\u0003|\u0002otherwise\u0003|\u0002the moment\u0003|\u0002tomorrow\u0003|\u0002unless\u0003|\u0002until\u0003|\u0002when\u0003|\u0002whenever\u0003|dawn\u0003|next\u0003|nightfall\u0003|sunrise\u0003|sunset\u0003|一旦|万一|下一|下个|下回|下次|假使|假如|假设|到时|到那|只有|哪天|如果|有朝一日|等|除非"),
            },
            new LiteralGuard[] { // countermand
                new LiteralGuard("\\A(?:[, ]*)?(?:(?:please )?(?:(?=[dfin])(?:don't(?: do (?:it|that))?|do not|never|ignore (?:it|that|this)|forget (?:about )?(?:it|that)|not (?:now|right now)|i (?:don't|didn't|did not) (?:agree|consent)(?: to this)?))\\b|(?:先|请)?(?:(?=[不别忽没])(?:别|不许|不要|忽略|没准|不必))(?:(?=[做动执操碰])(?:碰|做|动|操作|执行))?)[,:;.!?…—]+ *", 40, "do not\u0003|don't\u0003|don't do it\u0003|don't do that\u0003|forget |i did not |i didn't |i don't |ignore |never\u0003|not now\u0003|not right now\u0003|不必|不要|不许|别|忽略|没准"),
            },
            new LiteralGuard[] { // tentative_target
                new LiteralGuard("[^]{0,52}(?:(?=[mnopstu不也可或没要说还])(?:\\b(?:(?=[mnopstu])(?:or(?! rather)|maybe|perhaps|possibly|not sure|undecided|torn between|should(?:n't)? we))\\b|或者|或是|要不(?!是)|要不要|还在想|没决定|不确定|说不定|也许|可能))[^,:;.!?…—]{0,26}[^]*\\Z", 40, "\u0002maybe\u0003|\u0002not sure\u0003|\u0002or\u0003|\u0002perhaps\u0003|\u0002possibly\u0003|\u0002should|\u0002torn between\u0003|\u0002undecided\u0003|不确定|也许|可能|或是|或者|没决定|要不|说不定|还在想"),
                new LiteralGuard("[^]{0,32}(?:(?=[cns不拿没犹还])(?:没[有想选]?好|没决定|还没想好|不确定|拿不准|犹豫|\\b(?:can't decide|still undecided|not sure)\\b))[^]*\\Z", 40, "\u0002can't decide\u0003|\u0002not sure\u0003|\u0002still undecided\u0003|不确定|拿不准|没决定|没好|没想好|没有好|没选好|犹豫"),
            },
            new LiteralGuard[] { // postscript
                new LiteralGuard("[,:;.!?…—]+ *(?:(?=[acdhimtwy为你怎我找那])(?:(?:(?=[acdhiw])(?:what|where|why|whose|how|is|was|has|have|does|did|are|could it be)) [^,:;.!?…—]{0,32}|(?:i|we|you) (?:(?=[acdw])(?:wasn't |was |were |am |are |don't |can't |cannot |didn't ))(?:(?=[aflst])(?:talking|asking|looking|thinking|like|see|find)) [^,:;.!?…—]{0,16}|(?:the |my |that |this )? (?:(?=[hilsw])(?:is|was|looks?|seems?|would be|has)) (?!(?:(?=[fgnptw])(?:what i|the one i|fine|great|good|perfect|nice))\\b)|(?:(?=[为你怎我找那])(?:怎么|为啥|为什么|你有没|我在说|我不喜欢|找不到|那是|你是不是))[^,:;.!?…—]{0,14}|(?:[的上里]*)(?:(?=[为修到听好怎昨是有看还都])(?:[看听]起|看着|好像|有点|到底|还在|怎么|为什么|是[干谁啥什]|修好|都|昨天))))[^]*\\Z", 40, "are |could it be |did |does |has |have |how |i am |i can't |i cannot |i didn't |i don't |i wasn't |i were |is |was |we am |we can't |we cannot |we didn't |we don't |we wasn't |we were |what |where |whose |why |you am |you can't |you cannot |you didn't |you don't |you wasn't |you were |为什么|为啥|你是不是|你有没|修好|到底|听起|好像|怎么|我不喜欢|我在说|找不到|昨天|是什|是啥|是干|是谁|有点|看着|看起|还在|那是|都| look | looks | seem | seems | would be "),
            },
            new LiteralGuard[] { // unbound_repair
                new LiteralGuard("[^]{0,64}(?:\\b(?:(?=[acimnorsuw])(?:i (?:actually |really )?(?:meant|mean)(?= [a-z])|make (?:that|it)|i'd rather|replace (?:that|it) with|rather than|scratch that[, ]+|(?:actually|no|sorry|my mistake)[, ]+(?:it'?s |the |i |that |let's |wrong |my |wait |on |[a-z]{2,}(?=[.?!]|\\Z))|change (?:that |it )?to|switch (?:to|it to)|instead (?:of|try)|on second thought|(?:o+ps|whoops|uh|no)[, ]+(?:wrong|my bad|wait|i need)))\\b|[,;.?!…—]+ *(?:(?=[呀呃哎哦啊嗯噢对我把抱欸等诶])(?:欸|诶|哎|哦|噢|呃|我|啊|呀|哎呀|抱歉|对不起|嗯|等等|等下|把名字)){0,4}(?:(?=[不写听喊嘴对弄念打报抱按换搞改点看认记说读选])(?:(?:(?=[写听喊弄念打报按搞点看认记说读选])(?:弄|看|说|选|听|记|认|写|喊|搞|报|念|打|按|点|读))(?:(?=[串反岔混错])(?:错|岔|反|混|串))|(?:不好意思|抱歉|对不起)[,!.… ]+(?:是|我想|应该|要)|改[成为]|换[成为]|嘴瓢|不[不对是]?[,!.… ]+[一-龥]))|不[是对][,!.… ]*(?:的?|应该)?是|(?:(?=[不换搞改说])(?:不对|不是|说反了|换成|改[为成]|搞错了))[,!.… ]*(?:我)?(?:(?=[再应换是要该还选])(?:要|是|换|选|该|应该|还|再)))[^]{1,68}\\Z", 40, "\u0002actually|\u0002change |\u0002i actually mean|\u0002i mean|\u0002i really mean|\u0002i'd rather\u0003|\u0002instead |\u0002make |\u0002my mistake|\u0002no|\u0002on second thought\u0003|\u0002rather than\u0003|\u0002replace |\u0002scratch that|\u0002sorry|\u0002switch |i need\u0003|my bad\u0003|wait\u0003|wrong\u0003|不|写串|写反|写岔|写混|写错|听串|听反|听岔|听混|听错|喊串|喊反|喊岔|喊混|喊错|嘴瓢|弄串|弄反|弄岔|弄混|弄错|念串|念反|念岔|念混|念错|打串|打反|打岔|打混|打错|报串|报反|报岔|报混|报错|抱歉|按串|按反|按岔|按混|按错|换为|换成|搞串|搞反|搞岔|搞混|搞错|改为|改成|点串|点反|点岔|点混|点错|看串|看反|看岔|看混|看错|认串|认反|认岔|认混|认错|记串|记反|记岔|记混|记错|说串|说反|说岔|说混|说错|读串|读反|读岔|读混|读错|选串|选反|选岔|选混|选错"),
                new LiteralGuard("\ue001[^\ue001]{0,42}(?:不[是对]|[, ]no[, ])[^\ue001]{0,14}是[^\ue001,.!?…;]{1,16}(?=[.!?,…;]|\\Z)[^\ue001]{0,42}\\Z", 40, " no | no,|,no |,no,|不对|不是"),
                new LiteralGuard("[^]{0,48}(?:(?=[不换改说错])(?:不对|说[错反]了|换成|改[为成]|错了))[^]{1,28}[,.;!… ]*(?:(?=[不先刚就留给还])(?:还|留|先|不|给|刚|就))", 40, "不对|换成|改为|改成|说反了|错了"),
            },
            new LiteralGuard[] { // unbound_clause
                new LiteralGuard("[^]{0,30}[,.;!?…—]+ *(?:(?=[你先再就帮替现请还那麻])(?:请|麻烦|你|再|先|帮忙|帮我|替我|现在|还是|那就|就)){0,4}(?!一下|一点|一次|下|一遍|一回|一个|看看|交给|让我|完|它|那[只个]|这[只个]|给我|我看|了|吧|哈|呗|呀|啊|吗|出来|就|好)[一-龥]{2,20}[^]*\\Z", 40, "!|,|.|;|?|—|…"),
                new LiteralGuard("[^]{0,48}[,.;!?…—]+ *(?:please |can you |could you |you )? (?:(?=[amt])(?:the|that|this|a|my)) (?![^.!?;,]{1,28} (?:of|on|for) (?:it|that)\\b|one(?: |$)|same(?: |$)|other(?: |$))[^,.!?; ]{2,32}[^]*\\Z", 40, " a | my | that | the | this "),
                new LiteralGuard("[^]{0,16}[,;.!?…—]+[^]{0,35}[^,.!?;]{1,16}[,;.!?…—]+(?:(?=[不先别我留让])(?:让它|留着|先留|我来|别|不用))", 40, "不用|先留|别|我来|留着|让它"),
                new LiteralGuard("(?:(?=[不先别归我留算给让])(?:我来|让它|给我|留着|留下|先留|不用|算了|归我|别管))[^]{0,40}[,;.!?…—]+[^]{0,8}[^,.!?;]{1,20}[^]*\\Z", 40, "不用|先留|别管|归我|我来|留下|留着|算了|给我|让它"),
            },
            new LiteralGuard[] { // unknown_anchor
                new LiteralGuard("\\b(?:(?=[amoty])(?:the|that|this|a|an|my|our|your)) (?!(?:(?=[bcdefhilmnoprstvw])(?:one|ones|thing|item|object|target|option|choice|side|end|other|same|hand|only|next|front|back|middle|very|left|right|far|near|closest|f[au]rthest|nearest|first|second|third|last|top|bottom|screen|way|lot|two|rest|farther|further|little|bit|view|position|place|direction|camera|reticle|crosshair|crosshairs|point|pair|row))\\b)[a-z][a-z'-]{1,25}\\b[^.,!?;]{0,58}(?:(?=[aotu])(?:\\bto (?:my|your|the) (?:left|right)\\b|\\b(?:on|at) (?:my|your) end\\b|\\bup close\\b|\\bover (?:there|here)\\b|\\bon (?:the|your|my) (?:left|right)\\b))", 40, "\u0002at my end\u0003|\u0002at your end\u0003|\u0002on my |\u0002on the |\u0002on your |\u0002over |\u0002to my |\u0002to the |\u0002to your |\u0002up close\u0003"),
            },
        };
        static readonly byte[] Defaults = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
        static readonly long[] Index =
        {
            33, 1, 36353, 34, 2, 272, 8708, 39, 3, 258, 8706, 17411, 44, 1, 36353, 46, 1, 36353, 59, 1, 36353, 63, 1, 36353,
            105, 1, 33793, 8212, 1, 36353, 8216, 1, 272, 8217, 1, 272, 8220, 2, 272, 8708, 8221, 2, 272, 8708, 8230, 1, 36353, 12300,
            2, 272, 8708, 12301, 2, 272, 8708, 12302, 2, 272, 8708, 12303, 2, 272, 8708, 19978, 3, 11268, 13316, 29185, 19979, 3, 30721, 34305,
            35073, 19981, 12, 2306, 2562, 2818, 3073, 7681, 14594, 23043, 24578, 28933, 31745, 32769, 36097, 20002, 1, 15873, 20004, 1, 3332, 20013, 1, 9476,
            20018, 1, 36097, 20030, 1, 13344, 20040, 2, 14082, 21762, 20063, 2, 20482, 25345, 20081, 1, 15873, 20102, 1, 8450, 20107, 1, 8224, 20123,
            3, 12864, 13060, 15106, 20154, 3, 13060, 13320, 15106, 20160, 2, 13064, 35841, 20174, 2, 4868, 5124, 20182, 4, 8200, 15106, 17420, 19970, 20219,
            1, 12864, 20250, 1, 19970, 20260, 2, 8961, 15873, 20276, 1, 8224, 20320, 6, 12808, 16130, 17666, 19202, 34049, 34305, 20351, 1, 8196, 20391,
            2, 4354, 4866, 20457, 2, 3336, 12864, 20551, 2, 33312, 35073, 20570, 5, 14596, 15361, 20738, 24578, 34561, 20572, 6, 1, 1544, 13570, 20738,
            24578, 28418, 20687, 1, 1282, 20808, 6, 11268, 16130, 19202, 25345, 34049, 34305, 20813, 1, 28940, 20851, 2, 17412, 22273, 20877, 11, 288, 7937,
            8196, 8472, 13570, 14850, 16130, 21252, 30210, 34049, 34305, 20889, 3, 14594, 33284, 34818, 20960, 2, 520, 21762, 21018, 4, 1026, 5889, 8452, 33793,
            21035, 16, 1794, 2562, 2818, 7681, 7938, 13574, 14608, 20738, 22785, 23042, 28418, 28929, 31745, 33537, 35329, 36356, 21040, 3, 4868, 5124, 7432, 21069,
            2, 8196, 29185, 21150, 1, 24578, 21160, 2, 24578, 34561, 21247, 1, 1800, 21360, 1, 34818, 21387, 1, 15873, 21435, 6, 7937, 11268, 16130,
            19202, 19970, 24578, 21451, 1, 8224, 21453, 2, 14594, 36101, 21477, 2, 13072, 34818, 21478, 1, 12864, 21487, 1, 20226, 21491, 9, 4098, 4866,
            5122, 12546, 17922, 18434, 24065, 26626, 27649, 21518, 1, 8196, 21521, 2, 4868, 5124, 21527, 2, 14082, 21762, 21542, 1, 576, 21543, 4, 774,
            11268, 16385, 34305, 21548, 5, 8712, 14594, 15106, 25345, 34818, 21557, 2, 8961, 15873, 21568, 1, 16385, 21578, 1, 34818, 21591, 1, 774, 21592,
            1, 13320, 21608, 1, 22273, 21643, 2, 14096, 21762, 21644, 1, 23300, 21733, 2, 13320, 21762, 21738, 10, 516, 1028, 6146, 6402, 11522, 12832,
            13064, 14084, 21762, 33026, 21834, 1, 16385, 21861, 4, 520, 1032, 21762, 35841, 21862, 1, 16385, 21898, 4, 260, 13314, 33288, 34818, 22238, 3,
            17412, 19713, 22273, 22312, 3, 4868, 5124, 25601, 22330, 2, 17412, 22273, 22351, 2, 8961, 15873, 22826, 4, 1282, 8961, 21762, 25858, 22836, 2,
            4354, 4866, 22905, 4, 8200, 15106, 17420, 19970, 22909, 8, 770, 1282, 14596, 15361, 16385, 21762, 25858, 30465, 22920, 2, 13320, 21762, 22969, 2,
            13320, 21762, 22992, 2, 13320, 21762, 23383, 2, 25096, 34818, 23398, 2, 17416, 19970, 23427, 2, 8200, 12816, 23436, 1, 15361, 23450, 1, 25345,
            23545, 3, 4868, 5124, 28674, 23558, 1, 34049, 23601, 12, 770, 2306, 4868, 5124, 9476, 11268, 12816, 16130, 19202, 25347, 34049, 34305, 23616, 2,
            17412, 22273, 23700, 2, 14594, 36097, 24038, 8, 3842, 4866, 5122, 12546, 17922, 24065, 26626, 27393, 24049, 1, 20738, 24086, 1, 29186, 24110, 5,
            770, 10754, 16130, 34049, 34305, 24149, 1, 14144, 24178, 2, 14596, 35841, 24324, 5, 14598, 15361, 15873, 24578, 34561, 24351, 2, 13320, 21762, 24403,
            1, 8196, 24456, 2, 1282, 21762, 24536, 1, 21506, 24537, 1, 24578, 24555, 2, 34049, 34305, 24819, 3, 25345, 30465, 30977, 25105, 2, 19202,
            33793, 25110, 1, 33028, 25152, 1, 13344, 25163, 5, 4356, 4866, 5122, 13320, 23298, 25226, 4, 11268, 16130, 22273, 34049, 25343, 5, 9476, 15361,
            24578, 25345, 29698, 25351, 1, 25345, 25361, 4, 9476, 11272, 25347, 29698, 25384, 3, 4416, 4868, 5124, 25402, 2, 1282, 21762, 25442, 3, 2306,
            25345, 36097, 25552, 1, 13344, 25684, 1, 15873, 25720, 1, 25858, 25764, 4, 13570, 14338, 31233, 34561, 25913, 4, 2306, 9729, 14594, 36101, 25918,
            1, 24578, 25945, 1, 19970, 25972, 1, 25345, 26029, 2, 8961, 15873, 26049, 3, 4384, 4866, 5122, 26126, 1, 19713, 26152, 1, 5892, 26159,
            2, 2306, 36098, 26242, 1, 13570, 26367, 3, 11268, 34049, 34305, 26377, 2, 11522, 21762, 26395, 1, 17412, 26469, 5, 11268, 16130, 17416, 20738,
            25345, 26631, 1, 34818, 27425, 3, 17412, 19713, 22273, 27599, 1, 3344, 27604, 2, 4868, 5124, 27809, 2, 33793, 35586, 28151, 2, 15873, 36097,
            28287, 1, 15873, 28431, 2, 8961, 15873, 28907, 1, 15873, 29031, 1, 23300, 29240, 2, 13320, 21762, 29468, 2, 13314, 22280, 29616, 1, 19970,
            29992, 4, 9476, 13826, 25345, 29698, 29997, 2, 13584, 28929, 30385, 1, 15873, 30465, 2, 28940, 30465, 30475, 2, 25858, 30465, 30495, 3, 1282,
            21762, 25858, 30528, 1, 8961, 30631, 1, 30465, 30701, 1, 29186, 30772, 1, 15873, 30862, 1, 15873, 30896, 3, 15873, 24578, 34561, 31163, 3,
            4868, 5124, 26626, 31449, 2, 4866, 5122, 31532, 1, 27137, 31561, 4, 1538, 23041, 33282, 35073, 31639, 6, 1540, 6657, 10498, 14850, 20738, 28932,
            31649, 1, 24578, 32469, 2, 4868, 5124, 32473, 4, 11268, 16130, 34049, 34305, 32763, 2, 8961, 15873, 32769, 1, 13320, 33021, 4, 770, 17416,
            19970, 34049, 33039, 1, 15873, 33050, 2, 4866, 5122, 33258, 1, 20738, 33509, 1, 8196, 34542, 1, 21762, 34892, 2, 774, 16385, 35010, 1,
            15873, 35201, 9, 770, 2306, 11268, 15361, 16130, 25347, 29698, 30465, 30977, 35265, 1, 7432, 35270, 1, 29186, 35753, 2, 11268, 17666, 35760, 1,
            14594, 35762, 3, 13344, 19970, 34818, 35805, 2, 13072, 25096, 35828, 9, 260, 2306, 13058, 13314, 25345, 28674, 30210, 33284, 34818, 35831, 8, 770,
            11268, 16130, 19970, 26113, 26369, 34049, 34305, 35841, 6, 576, 1088, 8256, 18946, 21762, 35841, 36148, 3, 4868, 5124, 29186, 36215, 1, 35841, 36255,
            1, 22273, 36317, 2, 4868, 5124, 36319, 3, 4868, 5124, 23300, 36523, 3, 4368, 4866, 5122, 36718, 1, 22273, 36793, 2, 4354, 4866, 36798,
            1, 34818, 36807, 4, 8450, 14088, 14596, 15361, 36817, 6, 4360, 4870, 5126, 6913, 7169, 12034, 36824, 1, 2306, 36825, 4, 4866, 11268, 12804,
            25345, 36828, 4, 4610, 4866, 5122, 11778, 36848, 1, 34818, 36873, 6, 770, 2306, 9476, 11268, 25347, 29698, 37027, 6, 5122, 11268, 12802, 16138,
            19202, 25345, 37051, 2, 4868, 5124, 37117, 4, 12290, 20482, 20738, 35841, 37324, 1, 9476, 37325, 1, 30210, 38169, 4, 14594, 15873, 16388, 36101,
            38190, 1, 14144, 38382, 6, 260, 13314, 15106, 28674, 33288, 34818, 38395, 1, 25858, 38500, 3, 2562, 2818, 3080, 38543, 1, 3336, 38656, 1,
            514, 38750, 1, 3076, 38752, 3, 4868, 5124, 26626, 57344, 2, 11265, 34049, 57345, 4, 9473, 22017, 25345, 26627, 57346, 1, 5121, 2556013, 1,
            8449, 6357101, 1, 21761, 6553711, 1, 25345, 6619250, 1, 9729, 6750319, 1, 25345, 6881382, 6, 257, 8193, 13057, 14081, 33281, 35073, 6881395, 7, 257,
            13313, 21761, 25089, 25857, 32257, 35841, 6881396, 4, 12801, 16129, 33793, 34306, 7209060, 1, 27137, 7209071, 13, 1793, 2305, 2561, 7681, 9729, 10241, 13569,
            23048, 30209, 31489, 32001, 33537, 36097, 7274598, 1, 9474, 7274603, 1, 17409, 7274606, 1, 9474, 7274610, 3, 3329, 33025, 35585, 7471204, 1, 27137, 7536751,
            1, 16132, 7536756, 1, 27137, 7602280, 1, 27137, 7667816, 1, 9729, 7798885, 1, 33793, 7798888, 1, 21761, 1308642827, 3, 774, 30721, 34305, 1308642858, 1,
            20482, 1308643098, 1, 288, 1308645086, 1, 30721, 1308648934, 2, 33312, 35073, 1308649527, 1, 1282, 1308650273, 2, 30721, 34305, 1308659063, 1, 3344, 1308659789, 2, 30721,
            34305, 1309101568, 4, 288, 8196, 25104, 35073, 1309299816, 2, 264, 29185, 1309300446, 2, 320, 5904, 1309305633, 5, 288, 5920, 8452, 18952, 22273, 1309316962, 1,
            24833, 1309365982, 1, 8196, 1309371169, 4, 320, 8196, 8456, 18960, 1309494797, 1, 23041, 1309494918, 2, 7681, 13826, 1309495386, 1, 28932, 1309495693, 1, 14608, 1309495750,
            3, 1800, 20226, 22530, 1309495966, 1, 1544, 1309495976, 1, 9986, 1309495987, 1, 13570, 1309497642, 1, 33793, 1309497730, 1, 2306, 1309498361, 5, 2306, 2564, 23041,
            26881, 36101, 1309498994, 1, 28932, 1309499140, 2, 1544, 28932, 1309499333, 14, 1544, 1800, 7681, 10242, 13590, 13826, 14608, 19458, 22530, 28418, 28941, 31747, 33537,
            35329, 1309499635, 2, 1800, 22530, 1309500446, 1, 1544, 1309500975, 9, 2562, 2818, 3077, 17924, 18178, 18689, 20226, 23041, 36097, 1309503798, 1, 30465, 1309504425, 1,
            1544, 1309504808, 20, 1796, 2566, 2818, 7681, 7938, 9986, 10242, 13590, 14612, 17924, 18178, 19458, 21249, 22530, 23042, 28418, 28941, 31747, 33537, 36364, 1309506455,
            3, 1540, 13576, 16388, 1309506465, 1, 14596, 1309507837, 2, 1800, 17666, 1309509708, 2, 2564, 7681, 1309510017, 17, 1824, 2566, 2818, 7681, 7938, 9986, 13590,
            14612, 17924, 18178, 18689, 22530, 23042, 28418, 28929, 33537, 35329, 1309510584, 5, 1800, 17666, 20226, 33537, 35329, 1309510998, 1, 1282, 1309511689, 6, 1544, 2562,
            3073, 9986, 17924, 18178, 1309532160, 2, 1808, 31490, 1311395514, 1, 17416, 1311599458, 1, 1544, 1312445797, 6, 516, 1028, 11522, 14096, 18960, 35841, 1312514319, 1,
            24578, 1312706443, 3, 288, 8736, 25104, 1313378557, 1, 20482, 1313559117, 6, 320, 5920, 8452, 13316, 22273, 24833, 1313559566, 3, 1040, 8464, 19713, 1314884536, 4,
            3586, 8961, 33028, 35585, 1315327498, 1, 29186, 1317426199, 2, 514, 8224, 1317426215, 1, 514, 1317426240, 1, 1040, 1317426274, 1, 1282, 1317426506, 1, 1040, 1317432481,
            3, 514, 8224, 8450, 1319390947, 1, 34818, 1320321514, 1, 19970, 1320836022, 1, 8224, 1321225800, 4, 576, 1056, 11522, 21762, 1322144333, 2, 13344, 22273, 1322144755,
            1, 23810, 1322147302, 1, 23554, 1322151073, 1, 19970, 1322667802, 1, 13344, 1322682753, 1, 28674, 1322683380, 2, 8736, 13072, 1323519735, 2, 514, 14096, 1323585210, 1,
            1282, 1323650618, 1, 28674, 1323651405, 1, 30465, 1323651661, 4, 1088, 5904, 8512, 22273, 1323652110, 4, 288, 8196, 8456, 19713, 1324848305, 1, 1282, 1325093537, 1,
            13328, 1325097231, 1, 3336, 1325109257, 1, 12292, 1326993736, 2, 16385, 25345, 1327532544, 1, 17412, 1327535611, 1, 29186, 1328581537, 2, 13314, 22280, 1329352270, 1, 25858,
            1330602571, 3, 1, 1544, 28418, 1330996726, 1, 13072, 1331453599, 8, 1600, 2050, 7937, 13578, 14338, 16388, 20738, 31233, 1331461986, 1, 1544, 1331712538, 1, 17412,
            1331717989, 1, 16136, 1331723993, 1, 16136, 1331726793, 1, 17440, 1331728547, 1, 4384, 1334532944, 1, 34818, 1340707069, 1, 12292, 1341020541, 1, 35841, 1343783653, 2, 288,
            8196, 1346853250, 5, 288, 8736, 13072, 25104, 28674, 1346866110, 3, 288, 8736, 25104, 1347376115, 1, 4100, 1347378662, 1, 3844, 1348226571, 3, 1, 7937, 10512,
            1348226694, 1, 13576, 1348231755, 5, 1, 7937, 20738, 28418, 34561, 1348234082, 2, 1, 34561, 1349934100, 1, 21506, 1363693069, 7, 1552, 2566, 13570, 14608, 15361,
            22530, 23042, 1363693660, 2, 1, 14850, 1363694123, 6, 1, 1794, 13586, 14608, 14850, 19458, 1363694157, 1, 13316, 1363698689, 1, 1544, 1363698852, 1, 1544, 1363699006,
            4, 1600, 2564, 13576, 14596, 1363699557, 1, 16385, 1363703129, 1, 36364, 1363705619, 1, 1544, 1363730432, 1, 21249, 1364020870, 6, 1824, 2564, 6657, 9986, 13578,
            20738, 1364025239, 1, 30465, 1364026249, 1, 28940, 1365807336, 1, 3336, 1366053962, 1, 13328, 1366707926, 2, 15876, 22785, 1366708057, 3, 12864, 15876, 22785, 1366711171, 1,
            22785, 1366711198, 1, 2306, 1369001606, 1, 288, 1369012032, 2, 272, 8708, 1371956767, 3, 5384, 16392, 16900, 1373660662, 1, 1040, 1376145963, 1, 3336, 1376151440, 1,
            17472, 1377456666, 3, 13316, 22273, 24833, 1377458557, 1, 17412, 1377460813, 7, 264, 2052, 8208, 8452, 19970, 22273, 24833, 1378569914, 1, 8224, 1378570330, 4, 1544,
            10242, 13576, 28932, 1378570637, 4, 1800, 10512, 13586, 28418, 1378570920, 7, 1, 1544, 2564, 7937, 9986, 14596, 18178, 1378571195, 1, 1544, 1378572548, 1, 15876,
            1378573938, 1, 1544, 1378574084, 3, 1544, 7937, 14596, 1378574297, 4, 1544, 10242, 13570, 28418, 1378574373, 1, 1544, 1378574579, 1, 20226, 1378575103, 3, 14596, 17924,
            18178, 1378579462, 1, 2050, 1378579752, 2, 3073, 18689, 1378580100, 1, 15876, 1378580656, 4, 1, 1600, 9986, 14596, 1378581409, 7, 1544, 9986, 14338, 14596, 17924,
            18178, 36360, 1378586633, 4, 3073, 14596, 17924, 18178, 1378897542, 1, 8464, 1378901653, 1, 35841, 1378903542, 1, 35073, 1378914265, 1, 13570, 1378914467, 1, 35073, 1380800809,
            1, 22273, 1380816738, 2, 2052, 24833, 1382632971, 1, 22785, 1386114261, 1, 14096, 1386766923, 1, 24578, 1387491558, 3, 26113, 26369, 34049, 1387502206, 3, 770, 10754,
            26113, 1396919815, 1, 17666, 1401639472, 1, 8961, 1402955621, 2, 8512, 13316, 1402955831, 1, 1552, 1402964957, 1, 13072, 1404789374, 1, 11272, 1405963910, 1, 14594, 1405968532,
            2, 1544, 24578, 1406561672, 14, 1, 1552, 2050, 7937, 10500, 13578, 14338, 14608, 14850, 16388, 19458, 20738, 31233, 34561, 1406698098, 1, 25858, 1407405796, 2,
            288, 2052, 1407421423, 2, 14594, 26881, 1407602176, 1, 15876, 1407605014, 1, 26369, 1407870729, 1, 35073, 1407879553, 2, 8196, 25346, 1407930208, 2, 17666, 28674, 1407934993,
            1, 260, 1408128561, 1, 34818, 1408192229, 3, 774, 20994, 25345, 1408193574, 1, 10754, 1408205053, 3, 8961, 33028, 35585, 1408273357, 3, 288, 8736, 13328, 1408276322,
            1, 16392, 1408464516, 1, 4098, 1410095974, 2, 13320, 21762, 1410097423, 1, 17666, 1410226473, 1, 288, 1410242402, 1, 19713, 1410423804, 1, 13320, 1412190768, 3, 288,
            13376, 21506, 1412194754, 1, 528, 1412200256, 1, 25858, 1412204993, 1, 272, 1412205556, 2, 320, 21506, 1412205943, 1, 25858, 1412206535, 1, 8480, 1412207897, 1, 9729,
            1414166842, 1, 17412, 1414171593, 4, 13314, 19970, 33312, 34818, 1417498340, 3, 288, 2052, 25096, 1418422327, 1, 25092, 1422806541, 1, 23041, 1424379405, 2, 23041, 26881,
            1424641536, 1, 528, 1424642367, 1, 1028, 1424644393, 1, 35073, 1424652749, 1, 1040, 1424658361, 1, 516, 1424658892, 2, 528, 1040, 1430933005, 1, 23041, 1432708598, 1,
            21762, 1435127648, 1, 17666, 1435128781, 1, 9729, 1436314402, 1, 1284, 1446278370, 2, 26881, 36097, 1457412404, 1, 19713, 1462260392, 1, 25858, 1462260941, 1, 25858, 1462260970,
            1, 32514, 1464815238, 1, 25858, 1492162547, 1, 514, 1493464070, 2, 11268, 24578, 1494061040, 4, 288, 8736, 13344, 34818, 1494652770, 2, 1282, 7428, 1494896197, 2,
            514, 1040, 1494899729, 3, 514, 1056, 21762, 1495223942, 2, 13570, 20738, 1495755138, 1, 22280, 1496600074, 1, 23298, 1501122330, 1, 13344, 1501137281, 1, 28674, 1501137908,
            2, 8736, 13072, 1501384326, 4, 2308, 8464, 16160, 16385, 1501384911, 6, 1040, 21762, 22280, 25858, 33793, 35841, 1501385751, 1, 772, 1501386086, 1, 25345, 1501387079,
            1, 13376, 1501392033, 1, 514, 1501394699, 1, 1282, 1501399977, 1, 30465, 1501712213, 2, 528, 14096, 1501718428, 8, 264, 8196, 13120, 14144, 25104, 28674, 33344,
            35073, 1532454753, 1, 13328, 1533431578, 2, 17440, 21506, 1533441856, 1, 21506, 1535921798, 1, 8450, 1535926800, 1, 8464, 1535929505, 1, 514, 1536854401, 1, 17412, 1543075648,
            1, 5380, 1543269944, 1, 13320, 1546735117, 1, 13576, 1546735944, 1, 25345, 1546736874, 1, 6148, 1546738045, 1, 24578, 1546738563, 2, 16385, 25346, 1546741295, 1, 25346,
            1546744167, 1, 23300, 1546745128, 1, 11272, 1546750028, 1, 24578, 1546751455, 1, 23300, 1546751953, 2, 4868, 5124, 1546752163, 1, 25346, 1548054838, 1, 25858, 1548456396, 1,
            1282, 1548705365, 1, 16392, 1575384708, 1, 3842, 1576101733, 1, 1600, 1576173263, 3, 1056, 14596, 15361, 1577871131, 2, 17666, 30977, 1580097497, 2, 11268, 26369, 1580098065,
            4, 16136, 19202, 25345, 26369, 1584621046, 1, 21506, 1593478062, 3, 260, 28674, 34818, 1593856371, 1, 14096, 1593858507, 1, 25601, 1594119117, 1, 9729, 1594121100, 1,
            8450, 1594130703, 1, 8961, 1599234577, 1, 36360, 1599301110, 2, 13316, 22273, 1600751307, 1, 13328, 1602572058, 2, 288, 19713, 1603751558, 1, 25345, 1603763017, 1, 32514,
            1606639859, 1, 17412, 1608011398, 1, 29452, 1608016777, 1, 14338, 1609261943, 1, 14096, 1610446181, 6, 2562, 2818, 14338, 31233, 33537, 35329, 1611550280, 9, 520, 1032,
            11522, 13088, 14082, 18948, 21762, 33793, 35841, 1611556919, 2, 528, 14096, 1614505519, 2, 1040, 21506, 1614510999, 1, 1040, 1626559467, 1, 17412, 1626561382, 1, 34818,
            1626573185, 2, 11272, 30977, 1626573737, 2, 17412, 17666, 1626573921, 1, 13376, 1626574199, 1, 22280, 1626576153, 1, 9729, 1626576366, 1, 34818, 1626595328, 1, 260, 1628397597,
            3, 528, 1088, 14144, 1629456841, 3, 1282, 22280, 33793, 1645237271, 1, 772, 1645301261, 1, 20226, 1645301454, 1, 17666, 1645301530, 1, 17416, 1645302298, 1, 17416,
            1645302715, 1, 1040, 1645303592, 1, 1088, 1645306099, 1, 11272, 1645306631, 2, 16642, 29456, 1645307749, 1, 36364, 1645309089, 1, 30465, 1645316481, 1, 11272, 1645317108, 1,
            2052, 1645318153, 1, 11272, 1645635119, 1, 35585, 1645641733, 2, 3336, 35585, 1645644728, 1, 8961, 1649119161, 1, 4356, 1649236985, 2, 2310, 9730, 1649626959, 10, 1,
            1568, 10504, 13570, 14594, 14850, 20738, 24578, 28418, 34561, 1649630039, 1, 34818, 1649631856, 1, 8961, 1649632685, 1, 1544, 1649634696, 1, 10242, 1649638295, 2, 8456,
            17420, 1649642828, 1, 13314, 1649644825, 2, 14594, 26881, 1650952268, 1, 2050, 1655013048, 1, 29186, 1655794505, 2, 26881, 36097, 1658610264, 6, 770, 10754, 15618, 26113,
            26369, 34049, 1661423332, 4, 264, 2052, 13328, 25096, 1661433664, 1, 5380, 1661434170, 1, 13328, 1661572270, 2, 13328, 14096, 1661572377, 1, 26881, 1662096665, 1, 14594,
            1663585834, 1, 3336, 1667386922, 1, 14594, 1667392016, 4, 2306, 25345, 26881, 36101, 1668184560, 1, 288, 1668189172, 2, 288, 13072, 1669956210, 1, 25858, 1670551140, 5,
            2562, 2818, 3077, 17924, 18178, 1671788352, 2, 16130, 21252, 1671794641, 2, 4868, 5124, 1671988048, 1, 11272, 1674596912, 3, 260, 8736, 13314, 1674606906, 5, 13328,
            17412, 25096, 33344, 34818, 1674611630, 1, 28674, 1674612679, 1, 34818, 1674613138, 2, 33312, 34818, 1677817664, 1, 28418, 1677819758, 2, 1544, 13570, 1679709133, 2, 14594,
            26881, 1679711130, 2, 16160, 24578, 1679715831, 3, 14594, 15873, 16388, 1679725849, 2, 9729, 26881, 1688489606, 3, 1544, 2050, 20738, 1688490837, 1, 1544, 1688491742, 5,
            1, 1568, 2050, 7937, 20738, 1688494985, 1, 1600, 1688507648, 4, 1, 1568, 10504, 20738, 1698059998, 4, 1544, 14338, 20738, 31233, 1698254394, 2, 2306, 18689,
            1698254470, 1, 9730, 1698255843, 2, 14594, 23041, 1698259472, 3, 2306, 19202, 26881, 1698264360, 1, 2306, 1698269569, 1, 2306, 1698271241, 2, 2306, 26881, 1698395493, 1,
            29186, 1698584286, 1, 15361, 1698586371, 5, 1544, 10512, 13570, 14608, 23042, 1698592576, 4, 9986, 14596, 15361, 28418, 1698598855, 2, 2562, 2818, 1700356625, 1, 17472,
            1700362763, 2, 13328, 29186, 1703369559, 2, 13328, 25096, 1706071547, 1, 29186, 1706643391, 4, 770, 20994, 26113, 30465, 1706648141, 1, 13316, 1707184057, 2, 7428, 23298,
            1709204808, 1, 2050, 1709205315, 1, 17666, 1709206741, 1, 25601, 1709217536, 3, 13584, 14608, 31746, 1709542320, 1, 29186, 1709789512, 1, 288, 1709792305, 1, 8452, 1710641177,
            1, 8464, 1710659060, 1, 33793, 1712216361, 3, 288, 8196, 8456, 1713920297, 7, 320, 8196, 8452, 13120, 13316, 22273, 35841, 1713923674, 1, 320, 1714376205, 1,
            14096, 1714377766, 1, 28674, 1714378085, 1, 25092, 1714381329, 1, 13376, 1714392052, 1, 9729, 1714392065, 1, 11522, 1715370298, 1, 34818, 1717203129, 2, 288, 8196, 1727954639,
            2, 288, 5952, 1727958004, 1, 28674, 1728012817, 1, 17666, 1728074739, 1, 4098, 1728076157, 1, 25345, 1728077286, 1, 3842, 1728092000, 2, 4416, 26626, 1728663174, 1,
            15361, 1728663195, 1, 25858, 1728663226, 2, 8256, 33288, 1728664032, 1, 25092, 1728665882, 1, 25092, 1728670881, 1, 25092, 1728671929, 5, 1282, 21762, 25858, 33793, 35841,
            1728674426, 2, 8456, 20994, 1728679879, 1, 15361, 1728795595, 2, 13320, 21762, 1730963301, 1, 19970, 1734696564, 2, 8196, 18960, 1734702912, 1, 544, 1736527494, 1, 25858,
            1745324976, 1, 13328, 1745325037, 2, 13328, 17412, 1749831178, 1, 23298, 1780567807, 1, 288, 1801673085, 1, 25345, 1801820836, 1, 514, 1809078658, 1, 288, 1809081785, 2,
            288, 25104, 1816285024, 1, 10754, 1822510731, 1, 24578, 1822511558, 1, 35329, 1822517001, 3, 514, 17440, 19970, 1822518485, 2, 1040, 25601, 1822520616, 1, 14596, 1822523645,
            1, 19970, 1822528793, 1, 25345, 1837654127, 1, 25096, 1844932038, 1, 15873, 1863281716, 1, 25858, 1891210521, 1, 14594, 1899385870, 1, 21252, 1924762731, 2, 33028, 35586,
            1940478902, 2, 4872, 13320, 1940486929, 1, 20738, 1965578024, 1, 11272, 1965592519, 1, 15361, 1965915041, 1, 10242, 1966827590, 1, 16392, 1966839650, 1, 16392, 1967953762, 1,
            16392, 1968786955, 1, 36360, 1968797504, 3, 9986, 15361, 36364, 1968802304, 1, 29186, 1969590215, 1, 28940, 1988383723, 1, 32514, 1988388399, 2, 14594, 32514, 1995405120, 1,
            5380, 1995727781, 1, 16130, 1996579721, 1, 28940, 1997229581, 1, 33793, 1997240075, 1, 30721, 1997240128, 2, 5380, 35841, 1997247769, 1, 9729, 1998543229, 1, 514, 1998546479,
            1, 21762, 1998546697, 1, 14096, 2000441933, 3, 4384, 4866, 5122, 2011533395, 3, 516, 1028, 11522, 2024821296, 1, 8961, 2038524770, 2, 17666, 20226, 2042320106, 1,
            6408, 2047693838, 2, 288, 8196, 2047703881, 1, 1544, 2061463862, 1, 25858, 2068401675, 1, 8456, 2068401946, 2, 1, 23041, 2068402736, 1, 288, 2068413257, 4, 1,
            2306, 14850, 20738, 2073513606, 10, 1, 2306, 2564, 7937, 10242, 13578, 14596, 15361, 34561, 36360, 2073515366, 4, 1, 7681, 13570, 34561, 2099733288, 1, 4384,
            2124447443, 1, 3586, 2126728800, 1, 21506, 2127063906, 1, 1544, 2127519288, 2, 1040, 21506, 2127783775, 1, 8464, 2128175633, 7, 770, 16136, 17666, 19202, 25347, 29698,
            36360, 2128576223, 1, 3336, 2129100525, 1, 24578, 2131984147, 2, 1544, 19458, 2147191761, 2, 528, 17472, 2147573256, 1, 13320, 2147575343, 2, 260, 21506, 2147575679, 1,
            13320, 2147714641, 1, 17416, 2148308830, 2, 2818, 18178, 2164085798, 2, 14096, 26113, 2164100084, 1, 288, 2166001593, 2, 4384, 23298, 2179620337, 1, 19970, 2183025648, 1,
            16392, 2209057153, 1, 1800, 2218612520, 2, 4868, 5124, 2286702214, 1, 25345, 2288548154, 2, 13314, 28674, 2294435462, 1, 25858, 2301264498, 1, 25858, 2306952717, 2, 33028,
            35585, 2306953056, 3, 770, 17666, 20226, 2306957841, 1, 260, 2306958895, 5, 320, 8196, 14112, 25104, 33296, 2306960450, 3, 260, 13328, 25096, 2306962728, 1, 8961,
            2306963076, 1, 16642, 2306964297, 1, 32514, 2306968564, 1, 9729, 2311492046, 1, 16392, 2311675799, 3, 13314, 17412, 22280, 2313392586, 3, 528, 1040, 17472, 2339133826, 1,
            288, 2342800954, 2, 17412, 22280, 2342802381, 1, 26881, 2342819097, 1, 14594, 2343064460, 1, 1284, 2343078842, 1, 13344, 2343128790, 2, 15873, 17666, 2343128928, 3, 17666,
            20226, 28674, 2343131513, 1, 17666, 2343132035, 2, 15873, 36364, 2343133713, 1, 260, 2343587341, 1, 29448, 2343591765, 1, 29186, 2343591831, 6, 320, 11522, 13378, 22280,
            26369, 34818, 2343733731, 1, 13344, 2344509683, 1, 25104, 2346014462, 1, 21506, 2346022720, 1, 16130, 2346027989, 4, 770, 11272, 25345, 30721, 2346028999, 1, 21506, 2346555544,
            1, 20738, 2347731430, 1, 14594, 2348043789, 1, 13072, 2348044843, 1, 13072, 2348045261, 1, 9729, 2348047508, 1, 26881, 2348049127, 1, 26881, 2348049934, 3, 13328, 17472,
            29186, 2348054148, 1, 23298, 2348059009, 3, 13120, 17412, 17666, 2348059636, 1, 17472, 2348060615, 5, 13072, 13314, 17412, 17666, 22280, 2348061977, 3, 2306, 9729, 26881,
            2348240736, 4, 10754, 16136, 17666, 19202, 2348248130, 1, 2052, 2348252889, 1, 29698, 2348257289, 1, 25346, 2348258798, 3, 528, 1040, 11522, 2348896026, 1, 17440, 2348906469,
            1, 13072, 2367655203, 1, 260, 2373352743, 2, 34049, 34305, 2379307916, 1, 8464, 2380223053, 4, 4360, 4866, 5122, 23298, 2381270714, 1, 13320, 2381549511, 4, 2562,
            13576, 14608, 28940, 2393591306, 1, 23298, 2406241354, 1, 19970, 2406256574, 1, 17472, 2406256624, 3, 288, 13344, 33312, 2411286026, 2, 4368, 23298, 2412203654, 2, 1056,
            8466, 2412203802, 1, 288, 2412205079, 1, 514, 2412211361, 2, 514, 8450, 2413317645, 1, 1800, 2413319308, 1, 23300, 2413319976, 2, 21762, 35841, 2413323823, 5, 3330,
            16130, 19202, 25345, 32258, 2413324041, 1, 21762, 2413332865, 2, 8961, 26369, 2413333983, 1, 23300, 2413383204, 1, 25346, 2413383210, 1, 12804, 2413383999, 1, 4866, 2413384677,
            1, 288, 2413385438, 1, 25345, 2413389359, 1, 21762, 2413389879, 1, 30465, 2413390625, 1, 25345, 2413399005, 1, 288, 2413399993, 2, 7428, 12804, 2413400524, 1, 4866,
            2413590971, 2, 4868, 5124, 2416528941, 1, 29698, 2416530381, 1, 26881, 2416534249, 1, 29698, 2416547097, 2, 14594, 26881, 2417653733, 1, 34818, 2426621476, 1, 25346, 2426621482,
            1, 12802, 2426622271, 1, 5122, 2426625073, 3, 16138, 25345, 34305, 2426626577, 1, 19202, 2426627574, 1, 19970, 2426627631, 2, 21762, 35841, 2426638265, 2, 7428, 23298,
            2426638796, 1, 5122, 2432519693, 2, 1568, 13570, 2432520747, 3, 1568, 10242, 13570, 2432531351, 1, 13570, 2432534604, 2, 3336, 12864, 2432557056, 1, 3332, 2446104418, 2,
            1282, 7428, 2446157232, 2, 2306, 30210, 2446157669, 2, 14594, 26881, 2501463686, 4, 2306, 2564, 23041, 36100, 2501480391, 1, 8961, 2505857332, 1, 16392, 2515423072, 1,
            13072, 2515427857, 2, 8720, 13060, 2515441134, 3, 528, 11522, 17472, 2518652287, 1, 13320, 2523156102, 1, 3073, 2523174750, 1, 35073, 2525974368, 1, 3336, 2525974463, 1,
            12864, 2525975523, 1, 21762, 2525980150, 1, 16160, 2526304449, 1, 1282, 2533394817, 2, 17666, 30977, 2539672563, 1, 4098, 2539675110, 1, 3842, 2539681600, 1, 4384, 2539803213,
            3, 4866, 5122, 23298, 2558152639, 2, 26369, 34049, 2558157387, 2, 4356, 26369, 2560393842, 1, 1282, 2663084262, 8, 770, 10754, 11268, 16138, 26113, 26369, 34049,
            34305, 3758096416, 2, 19201, 36354, 3758116486, 1, 9217, 3758133191, 1, 544, 3758161952, 1, 25346, 137445310562, 4, 7425, 17409, 19457, 34561, 137445310573, 3, 8449, 16641,
            29697, 137445310578, 1, 10241, 137445310579, 1, 29956, 137445376121, 1, 4353, 137445572713, 1, 7681, 137445769333, 1, 20993, 137445834784, 2, 29954, 30722, 137445834854, 1, 30466, 137445834867,
            3, 11266, 13569, 20993, 137446228084, 2, 12801, 26881, 137446555765, 2, 13313, 17665, 137446752370, 3, 9730, 14593, 30209, 137446883439, 1, 26113, 167511195749, 1, 10241, 167511261216,
            1, 21761, 188980658273, 1, 21250, 210460934260, 2, 23553, 23809, 416613924970, 1, 13313, 416613924978, 1, 13313, 416618250337, 2, 14600, 28930, 416618250341, 1, 34820, 416618381421, 2,
            1281, 25857, 416618381422, 1, 22274, 416618381423, 1, 25857, 416618381427, 2, 13313, 19969, 416618381430, 1, 34817, 416618512500, 3, 257, 33281, 35073, 416618578031, 2, 257, 7425,
            416618578034, 2, 25090, 35329, 416618643557, 2, 769, 34049, 416618709101, 4, 5378, 16898, 28673, 30724, 416618905707, 4, 4353, 4609, 21761, 35841, 416618905708, 1, 3329, 416618905711,
            2, 9985, 20737, 416618905714, 6, 513, 1025, 8449, 14593, 15362, 17409, 416618905716, 3, 1, 1537, 10497, 416618905719, 6, 1025, 8449, 13313, 19969, 22288, 30466,
            416618971168, 1, 17425, 416618971247, 1, 9474, 416619036704, 3, 513, 10753, 19969, 416619036711, 6, 1793, 3585, 17665, 20225, 33025, 35586, 416619036769, 1, 19969, 416619036772, 2,
            4353, 14593, 416619036775, 1, 24577, 416619036779, 8, 1, 1537, 7937, 11266, 14849, 20737, 28417, 29697, 416619036783, 1, 12801, 416619036787, 5, 257, 513, 7425, 13313,
            19969, 416619036789, 1, 34820, 416619036793, 2, 3329, 20481, 416619298914, 1, 4353, 416619298916, 5, 257, 8705, 13057, 21761, 33281, 416619298917, 4, 513, 21761, 25601, 35841,
            416619298921, 2, 5378, 16898, 416619298926, 1, 34821, 416619364384, 1, 1537, 416619364457, 1, 28417, 416619364459, 6, 257, 19969, 20225, 33281, 34817, 35841, 416619364462, 1, 22274,
            416619364473, 1, 17409, 416619429927, 3, 13569, 15617, 20993, 416619429989, 2, 19969, 25857, 416619429992, 9, 1793, 2309, 2561, 2817, 9731, 14657, 18689, 24833, 36097, 416619561057,
            1, 29697, 416619757673, 2, 14081, 33281, 416619757683, 5, 8705, 13057, 13313, 19969, 32513, 420913152099, 2, 13569, 24577, 420913152100, 2, 26881, 36097, 420913414176, 1, 25345,
            420913414243, 2, 16132, 30466, 420913414245, 1, 7425, 420913414246, 5, 257, 11009, 20993, 33281, 35073, 420913676388, 1, 17665, 420914069618, 6, 1, 1537, 10241, 10497, 13569,
            34561, 420914069620, 9, 3329, 10241, 12289, 14600, 19457, 20225, 20481, 24833, 33025, 420914069621, 2, 1281, 7426, 420914266223, 1, 21761, 420914462836, 3, 2305, 2817, 14593,
            420914724896, 1, 4353, 425208119404, 2, 1537, 13569, 425208119406, 3, 257, 13313, 25089, 425208119411, 3, 257, 33281, 35073, 425208381548, 16, 1, 1537, 2305, 7937, 10241,
            10497, 13569, 14849, 20481, 20737, 22529, 24577, 24833, 28930, 33537, 34561, 425208578159, 7, 769, 10753, 12801, 19201, 25345, 29697, 32513, 425208774761, 1, 25345, 425208774767,
            1, 257, 425208840303, 1, 4353, 425209036910, 2, 27137, 27905, 425209036915, 2, 21761, 25860, 425209036917, 8, 257, 513, 769, 10753, 13313, 25089, 33025, 34049, 425209233505,
            12, 1537, 2305, 7937, 10241, 13569, 20737, 22529, 24577, 24833, 28930, 30209, 36097, 425209233525, 1, 28930, 425209364512, 1, 1025, 425209430132, 1, 1537, 429498826850, 2,
            11266, 35841, 429498826852, 5, 1537, 7937, 13569, 20737, 24833, 429498826857, 1, 21761, 429498826860, 1, 10753, 429498826862, 7, 8193, 13313, 17665, 19969, 20225, 22274, 28673,
            429498826863, 16, 1, 1793, 2305, 2561, 2817, 7425, 7937, 8705, 9729, 14600, 18689, 19457, 23044, 24833, 28417, 30466, 429498826866, 2, 2305, 36097, 429498826867, 1,
            20737, 429498826869, 1, 24833, 429498826871, 2, 769, 10753, 429503086692, 1, 21761, 429503086711, 1, 35073, 429503348833, 1, 13569, 429503348835, 1, 12801, 429503348836, 5, 3585, 17409,
            23056, 33025, 35585, 429503348838, 1, 29697, 429503610979, 1, 34817, 429503610980, 13, 257, 513, 1025, 8449, 11521, 13057, 13313, 14081, 18945, 21761, 25089, 28673, 35841,
            429503610996, 3, 22529, 24833, 28930, 429504004128, 2, 513, 28417, 429504004197, 9, 513, 1025, 13313, 14081, 18945, 21761, 22274, 25089, 35841, 429504004205, 1, 3329, 429504004206,
            3, 13313, 13825, 14624, 429504004213, 1, 29697, 429504200815, 8, 1537, 7937, 13569, 14600, 22529, 24577, 24833, 28930, 433793794155, 1, 21761, 433793794159, 2, 16129, 23297,
            433793794169, 6, 513, 1025, 5128, 8449, 18945, 25090, 433794252900, 1, 16144, 433794252908, 2, 16132, 30466, 433798053987, 2, 3329, 19969, 433798053996, 1, 21761, 433798054003, 5,
            769, 11266, 26113, 29697, 34049, 433798054006, 17, 1537, 1793, 2561, 2817, 7937, 9985, 13569, 13825, 14600, 14849, 15362, 19457, 20737, 23044, 24577, 24833, 34561,
            433798185057, 2, 257, 34817, 433798250593, 1, 257, 433798316141, 5, 1281, 21761, 25345, 25860, 35841, 433798316148, 1, 4353, 433798381670, 1, 4353, 433798578292, 4, 3329, 12289,
            12801, 33025, 433798774885, 1, 27137, 433798774895, 2, 1281, 25860, 433798774896, 1, 19969, 433798840425, 5, 1281, 19969, 25860, 33281, 34817, 433798840431, 1, 34820, 433798905895, 5,
            1281, 3585, 17665, 20225, 22274, 433798905956, 2, 4353, 36609, 433799036960, 2, 10241, 13569, 433799037029, 5, 257, 8705, 13057, 33281, 34817, 433799037039, 2, 8194, 34817,
            433799037043, 2, 4353, 7425, 433799168100, 6, 257, 1025, 7425, 8193, 13057, 13313, 433799168109, 2, 1, 17665, 433799168115, 2, 257, 22786, 433799168119, 2, 33281, 35073,
            433799168121, 3, 3329, 33281, 35073, 433799233637, 2, 3329, 29442, 433799233641, 2, 4353, 4865, 433799233646, 1, 22274, 433799299111, 6, 10241, 10753, 16144, 25345, 26113, 34049,
            433799299173, 4, 257, 8193, 8705, 13313, 433799299177, 2, 5377, 16897, 433799299186, 3, 1537, 22529, 28930, 433799299191, 3, 9474, 33025, 35585, 433799430245, 1, 8449, 433799561315,
            4, 1793, 2561, 2817, 3074, 433799561328, 3, 513, 1025, 21761, 433799626784, 3, 8193, 8705, 15105, 433799692389, 2, 1, 1537, 438088761449, 3, 8193, 13313, 18945,
            438088761463, 1, 13313, 438088761465, 3, 10753, 11011, 19969, 438093021289, 1, 7425, 438093021292, 1, 1537, 438093021293, 1, 21761, 438093021298, 1, 4609, 438093021302, 3, 769, 1281,
            26370, 438093283429, 2, 1281, 25861, 438093283447, 1, 35073, 438093348965, 1, 25090, 438093545574, 1, 27137, 438093545582, 4, 9985, 13825, 14624, 35841, 438093545586, 4, 11266, 13313,
            23553, 23809, 438093938802, 1, 9474, 438093938805, 2, 1281, 27137, 438094135401, 2, 15105, 21761, 438094332014, 1, 17409, 438094332018, 6, 3841, 4609, 11777, 17153, 26625, 29953,
            442383728738, 4, 1793, 2561, 2817, 3074, 442383728751, 2, 28417, 30209, 442387988598, 1, 1281, 442388250656, 3, 2305, 26881, 36097, 442388250724, 11, 1537, 2305, 7937, 9729,
            10241, 10497, 13569, 14593, 14849, 20737, 24577, 442388250740, 1, 25345, 442388512886, 1, 25345, 442388840559, 9, 2561, 2817, 14600, 20737, 22529, 24577, 24833, 33537, 35329,
            442388906016, 1, 10753, 442388906089, 5, 8449, 17425, 23056, 25345, 30724, 442388906094, 1, 8449, 442388906095, 3, 13825, 14624, 17409, 442388906100, 2, 7426, 8449, 442389299301, 2,
            257, 11266, 446678696047, 1, 6145, 446682955876, 5, 257, 8449, 17409, 21761, 25860, 446682955888, 2, 257, 1025, 446682955890, 1, 17409, 446682955891, 5, 513, 21761, 25089,
            25861, 35841, 446682955892, 5, 12801, 16129, 23297, 33793, 34306, 446682955894, 5, 15362, 17425, 19969, 21761, 35841, 446683152498, 5, 1537, 22529, 24577, 24833, 28930, 446683218017,
            1, 8449, 446683218029, 2, 3329, 29442, 446683218030, 16, 257, 1025, 5633, 8193, 10753, 11011, 13057, 14081, 14593, 16132, 19714, 19969, 21250, 33281, 34049, 35073,
            446683218036, 4, 513, 8193, 13057, 30466, 446683218038, 2, 3329, 6145, 446683218041, 1, 13313, 446683480172, 2, 11009, 16132, 446683480174, 1, 2049, 446683480178, 1, 27137, 446683480179,
            6, 12801, 14081, 16129, 23297, 33793, 34306, 446683873391, 1, 26881, 446683873392, 2, 8449, 17425, 446683873395, 5, 513, 3329, 14081, 29442, 35841, 446683873397, 12, 1025,
            1793, 2050, 2305, 9729, 14593, 15874, 21761, 24577, 26881, 28673, 36097, 446683873399, 10, 513, 1025, 11521, 13057, 14081, 18945, 19969, 21761, 33793, 35841, 446684200992,
            1, 7425, 446684201062, 1, 35073, 446684201064, 1, 27137, 446684201075, 2, 5377, 16897, 446684528752, 2, 257, 8705, 450973663329, 1, 18945, 450973663331, 1, 16132, 450973663336, 5,
            1025, 8193, 8705, 13313, 15105, 450973663338, 1, 1025, 450973663342, 1, 36097, 450973663344, 1, 12801, 450973663346, 2, 8193, 13313, 450973663347, 1, 25345, 450973663348, 4, 2050,
            2305, 17409, 20737, 450973663349, 1, 8449, 450974122092, 3, 257, 10241, 16132, 450974122102, 1, 1025, 450978054248, 5, 513, 1025, 29441, 32257, 33025, 450978119780, 3, 257,
            20737, 28417, 450978119785, 1, 33025, 450978119790, 5, 17665, 19969, 20225, 22274, 28673, 450978185316, 3, 8449, 17409, 25090, 450978185334, 2, 25601, 28673, 450978250784, 2, 11266,
            15617, 450978316398, 1, 14081, 450978709605, 4, 11266, 14656, 17409, 21761, 450978775147, 3, 257, 7426, 28673, 450978840690, 1, 13313, 450979102752, 5, 513, 1025, 7425, 25345,
            25860, 450979102830, 2, 1281, 17665, 450979102832, 1, 34817, 450979102835, 1, 25857, 450979102836, 4, 9729, 14593, 26881, 36097, 450979168355, 3, 2305, 9729, 36097, 450979430516, 1,
            27137, 455273807970, 1, 17409, 455274201203, 5, 8449, 14593, 16144, 20993, 34049, 459563597929, 1, 30466, 459563597935, 4, 1537, 3329, 20737, 24833, 459563597940, 1, 22276, 459563597945,
            2, 1537, 20737, 459568119909, 1, 24833, 459568119918, 1, 14624, 459568119920, 1, 1281, 459568382064, 12, 1537, 2561, 2817, 13569, 14600, 15362, 19457, 22529, 23044, 24577,
            24833, 28930, 459568709743, 3, 1025, 7426, 8449, 463858565220, 3, 11266, 14849, 20737, 463858565223, 1, 12801, 463858565225, 3, 14081, 20737, 21761, 463858565229, 6, 513, 1025,
            1537, 2050, 11521, 21761, 463858565231, 2, 1537, 28930, 463858565237, 1, 35586, 463858565241, 2, 769, 34049, 463862825059, 1, 36097, 463862825070, 2, 8449, 17425, 463862825075, 6,
            257, 5890, 8449, 13313, 14337, 22276, 463862825076, 4, 257, 8193, 19714, 35073, 463863021678, 3, 1793, 17665, 22274, 463863087203, 1, 31234, 463863087204, 2, 257, 34817,
            463863087206, 9, 3841, 7426, 12545, 16386, 17921, 18177, 18433, 26625, 36609, 463863087220, 2, 10241, 13825, 463863349355, 8, 769, 1281, 19969, 21761, 25345, 25857, 29697,
            35841, 463863349358, 2, 257, 34820, 463863349363, 1, 1537, 463863545967, 3, 17665, 21250, 29697, 463863742574, 1, 35073, 463863742575, 5, 1281, 21761, 25345, 25861, 35841, 463863742582,
            4, 1281, 19969, 21761, 25857, 463863808115, 2, 10753, 11009, 463864004709, 2, 20993, 22786, 463864004719, 1, 1025, 468153532513, 1, 16641, 468153532518, 1, 1537, 468153532519, 1,
            1537, 468153532520, 1, 28417, 468153532521, 1, 29697, 468153532523, 2, 13313, 20737, 468153532525, 1, 4865, 468157792359, 4, 257, 8193, 8705, 13313, 468157792363, 7, 2305, 9729,
            19201, 25345, 26881, 32001, 36097, 468157792377, 3, 3585, 17665, 35585, 468158054497, 12, 2305, 9731, 13057, 14593, 21761, 23056, 25345, 26881, 28417, 29697, 32001, 36097,
            468158054509, 6, 257, 7426, 8449, 21761, 25857, 34817, 468158054511, 2, 8705, 15105, 468158054516, 3, 3329, 7426, 33793, 468158316647, 3, 257, 17409, 25089, 468158709869, 2,
            21761, 35073, 468158709874, 3, 13569, 20737, 28417, 468159103091, 1, 17665, 468159365152, 1, 4865, 468159365235, 1, 1537, 472448499809, 3, 257, 2305, 19714, 472448499812, 3, 11521,
            18945, 34561, 472448499813, 2, 13313, 19969, 472448499816, 1, 1537, 472448499817, 2, 17409, 21761, 472448499821, 1, 4865, 472448499827, 1, 30466, 472448499831, 5, 9985, 10753, 11521,
            14624, 16144, 472448499833, 2, 769, 34049, 472452759656, 3, 1537, 24577, 31489, 472452956268, 2, 13569, 28417, 472452956271, 8, 1, 1537, 2050, 14849, 20737, 22529, 24577,
            24833, 472452956275, 1, 1537, 472453021793, 6, 4353, 4865, 12033, 17153, 26625, 29953, 472453021796, 1, 23056, 472453021797, 6, 10753, 13825, 17425, 21761, 25860, 28673, 472453021801,
            4, 1537, 12289, 14849, 20481, 472453021811, 1, 22786, 472453021812, 1, 27137, 472453021814, 22, 1, 1537, 1793, 7941, 10241, 10497, 13569, 14849, 17665, 19457, 19969,
            20225, 20737, 22274, 22529, 24577, 28417, 28673, 30466, 33537, 34561, 35329, 472453021816, 2, 13313, 35073, 472453152800, 1, 25857, 472453283939, 1, 17409, 472453283943, 1, 13313,
            472453283955, 2, 513, 14624, 472453414944, 1, 25601, 472453415017, 2, 17409, 35841, 472453611625, 2, 8449, 17409, 472453611631, 5, 1793, 3585, 17665, 33025, 34817, 472453677088, 1,
            13825, 472453677100, 1, 14593, 472453677154, 2, 17665, 20225, 472453677166, 1, 20481, 472453677168, 6, 1, 1537, 2305, 24577, 30209, 31489, 472453677170, 2, 13313, 22288, 472453677172,
            17, 1537, 1793, 2561, 2817, 3074, 6914, 7170, 7681, 13569, 15362, 17665, 18689, 20481, 23044, 28417, 33537, 35329, 472453677175, 1, 34049, 472453939301, 1, 35329,
            472453939305, 1, 17409, 472453939316, 5, 2308, 9730, 11266, 14657, 36097, 472454004837, 8, 1537, 13313, 17425, 23056, 25090, 28673, 29697, 32513, 472454004840, 1, 27137, 472454004841,
            5, 8194, 28673, 32513, 33281, 35073, 472454004850, 2, 5377, 16897, 472454004851, 2, 8194, 13313, 472454004853, 1, 257, 472454135917, 2, 1, 1537, 472454332525, 1, 20737,
            472454332527, 1, 3329, 472454332532, 2, 3329, 20481, 476743467106, 2, 1281, 10753, 476743467110, 1, 10753, 476743467113, 2, 513, 13569, 476743467115, 1, 25090, 476743467117, 2, 4865,
            25345, 476743467118, 22, 1537, 1793, 2561, 2817, 7681, 7940, 10241, 13569, 14600, 15874, 17665, 19457, 20225, 20737, 22274, 24577, 24833, 28417, 28673, 33537, 34561,
            35329, 476743467119, 2, 17665, 20225, 476743467120, 1, 17665, 476743467122, 1, 17665, 476743467123, 2, 14593, 16641, 476743467127, 2, 769, 19201, 476743467129, 4, 513, 1025, 21761,
            25601, 476748054560, 1, 12289, 476748054644, 3, 1025, 19969, 22288, 476748251236, 4, 1793, 2561, 2817, 14600, 476748382305, 1, 17409, 476748382313, 8, 257, 5378, 16898, 20737,
            21761, 28417, 30724, 35841, 476748447844, 7, 1, 1537, 13569, 14849, 20737, 22529, 24577, 476748447845, 2, 1537, 14337, 476748513385, 3, 8449, 17409, 25090, 476748513389, 5,
            257, 2049, 14337, 31234, 33281, 476748513392, 1, 34821, 476748578855, 19, 1793, 2561, 2817, 7681, 7940, 13569, 14600, 14849, 15874, 17665, 19969, 20737, 22274, 23044,
            24577, 28417, 33537, 34561, 35329, 476748578915, 6, 257, 8193, 8449, 19969, 33281, 35073, 476748578921, 1, 257, 476748578924, 2, 25345, 30466, 476748578932, 4, 1793, 2561,
            2817, 28417, 476748644460, 1, 17409, 476748644464, 2, 26881, 30209, 476748710004, 1, 29697, 476748841067, 1, 25345, 476748841076, 1, 513, 476748841081, 2, 257, 8193, 476748906612, 1,
            1281, 476748972133, 1, 34820, 476748972136, 2, 3074, 3329, 476748972137, 1, 25857, 476749037607, 1, 10753, 476749037671, 1, 17425, 476749037684, 1, 9474, 476749103205, 1, 36609, 476749168750,
            1, 1281, 476749168755, 1, 13313, 481038434403, 1, 36609, 481038434409, 1, 20737, 481038434414, 1, 1, 481038434420, 1, 12801, 481042694259, 3, 8449, 13313, 28930, 481042694261, 4,
            1, 1537, 19457, 24577, 481042956402, 1, 31234, 481043153010, 2, 257, 13057, 481043218531, 4, 10753, 19201, 25345, 29697, 481043611753, 2, 5378, 16898, 481043611755, 1, 24321,
            481043611763, 1, 34821, 481043677298, 1, 26370, 481044004972, 1, 1537, 481044004980, 2, 7426, 28930, 485338972271, 5, 257, 8705, 13057, 33281, 34820, 489628368995, 1, 12801, 489628368997,
            1, 4609, 489628369000, 2, 4353, 4865, 489628369004, 1, 3841, 489628369005, 2, 769, 11266, 489628369010, 1, 4097, 489628369012, 1, 12289, 489632628848, 3, 22529, 28417, 28930,
            489632825445, 8, 2049, 8194, 13313, 14337, 28673, 30466, 32513, 33281, 489632825449, 1, 34820, 489632825459, 2, 2049, 8705, 489632890919, 2, 10753, 11009, 489632890977, 3, 257,
            33281, 34817, 489632890982, 3, 10753, 17409, 25345, 489632890983, 5, 1537, 10241, 22529, 24577, 24833, 489632890993, 6, 257, 2049, 14337, 31234, 33281, 34817, 489632890994, 3,
            4353, 12033, 17153, 489632890995, 1, 22786, 489632890998, 3, 13313, 14337, 22276, 489633022053, 19, 1, 1537, 2561, 2817, 7937, 10241, 10497, 13569, 14600, 14849, 15362,
            19457, 20737, 22529, 23044, 24577, 24833, 28930, 35329, 489633022063, 1, 21761, 489633087585, 2, 3585, 35585, 489633153127, 7, 4097, 12545, 16386, 17921, 18177, 26625, 36609,
            489633153131, 2, 22529, 24833, 489633284211, 2, 11266, 12801, 489633349737, 3, 257, 13313, 22276, 489633546338, 2, 257, 16144, 489633546347, 1, 1281, 489633546349, 1, 9474, 489633546356,
            5, 257, 8194, 13057, 33281, 34817, 489633742949, 4, 2305, 9729, 14593, 26881, 489633808495, 2, 5377, 16897, 489633874017, 1, 3585, 489633874021, 1, 13825, 489633874024, 4,
            11777, 17153, 26625, 29953, 489633874030, 1, 21761, 489633939555, 5, 257, 2049, 14337, 31234, 34821, 489634201705, 2, 17409, 30724, 489634201716, 1, 3329, 493923336289, 1, 1281,
            493923336292, 1, 14593, 493923336294, 1, 9474, 493923336295, 1, 25345, 493923336301, 2, 1281, 13313, 493923336302, 3, 2050, 7681, 20737, 493923336306, 1, 7425, 493923336307, 3, 1281,
            16132, 30466, 493923336308, 2, 1281, 14081, 493923336311, 1, 2308, 493927596134, 1, 17409, 493927596135, 1, 34820, 493927596137, 12, 257, 8195, 8705, 13057, 13313, 14081, 15105,
            24321, 28673, 32513, 33281, 34817, 493927596141, 2, 21250, 23297, 493927596151, 6, 257, 1281, 7426, 8194, 21761, 25857, 493927596153, 4, 257, 28673, 33281, 34817, 493927858276,
            9, 257, 5896, 7425, 8449, 13313, 17409, 21761, 22276, 25857, 493927858277, 2, 8449, 35841, 493927858290, 3, 4865, 12033, 17153, 493927858291, 4, 12033, 17153, 26625,
            29953, 493927858294, 1, 27137, 493928054881, 1, 1025, 493928054885, 3, 8705, 13313, 15105, 493928054895, 13, 257, 513, 1025, 13313, 14081, 17409, 19969, 25089, 29697, 32257,
            33025, 34817, 35585, 493928120418, 6, 3585, 10753, 11009, 17409, 29697, 35585, 493928120420, 2, 4353, 4865, 493928120421, 1, 4353, 493928120435, 3, 21761, 28673, 34817, 493928251493,
            13, 257, 8194, 8705, 13057, 13313, 14081, 15105, 20225, 24321, 28673, 29697, 32513, 33281, 493928251507, 1, 8194, 493928382565, 3, 1281, 21761, 25860, 493928513568, 2,
            16132, 30466, 493928513644, 1, 1281, 493928513645, 1, 3329, 493928513647, 2, 257, 35073, 493928513650, 6, 2305, 9731, 14593, 26881, 32001, 36097, 493928513653, 4, 1281, 21761,
            25345, 25861, 493928775784, 2, 5377, 16897, 493928775785, 2, 1281, 28417, 493928775792, 1, 9729, 493928841326, 1, 17665, 493928906864, 8, 257, 8193, 8449, 8705, 13057, 13313,
            17409, 17665, 493928906866, 5, 3585, 12289, 29697, 33025, 35587, 493929037925, 1, 25601, 498218303586, 3, 1537, 20737, 35841, 498218303588, 2, 7937, 14849, 498218303589, 1, 20225,
            498218303592, 1, 4353, 498218303595, 2, 3585, 20737, 498218303597, 2, 4865, 30466, 498218303598, 4, 1, 7937, 14849, 20737, 498218303605, 1, 16144, 498218303609, 3, 769, 10753,
            26113, 498222563435, 7, 769, 1537, 12801, 13569, 22529, 24833, 25345, 498222563438, 2, 4609, 11777, 498222563443, 1, 25860, 498222563445, 1, 17409, 498222563449, 3, 1537, 9985,
            13825, 498222825573, 1, 27137, 498222825580, 5, 8194, 13313, 19969, 33281, 34817, 498222825582, 2, 8449, 17425, 498222825590, 1, 3329, 498222825592, 2, 257, 34817, 498223087715, 1,
            25345, 498223480864, 1, 21505, 498223480940, 11, 257, 8195, 8705, 13057, 13313, 15105, 17665, 28673, 32513, 33281, 34817, 498223480941, 4, 257, 8193, 19714, 35073, 498223480943,
            1, 7425, 498223480944, 17, 1, 1537, 7937, 8962, 10241, 10497, 13569, 14600, 14849, 19457, 20737, 22529, 24577, 28161, 28417, 33537, 34561, 498223480946, 1, 33025,
            498223480949, 1, 20737, 498223677561, 1, 15874, 498223808617, 1, 33793, 498223808623, 2, 14081, 34820, 498223874145, 6, 2305, 8449, 9729, 14593, 30209, 36097, 498223874164, 2, 257,
            14081, 498224005221, 1, 27137, 498224136304, 2, 33281, 34817, 502513270883, 1, 20993, 502513270885, 1, 19969, 502513270887, 1, 6404, 502513270891, 3, 2050, 11521, 21761, 502513270892, 1,
            10753, 502513270893, 2, 769, 26113, 502513270896, 1, 769, 502513270898, 2, 13313, 25090, 502513270899, 1, 8193, 502513270900, 4, 769, 10753, 26113, 26370, 502513729650, 1, 20225,
            502517792883, 2, 29697, 34820, 502517923943, 5, 257, 8194, 8449, 28673, 34817, 502518055028, 1, 10497, 502518382691, 1, 9985, 502518382700, 4, 257, 8193, 33281, 35073, 502518382706,
            1, 35073, 502518382707, 2, 3585, 35073, 502518513775, 2, 257, 5952, 502518644768, 1, 5128, 502518644839, 1, 10497, 502518710373, 1, 10753, 502518710376, 1, 20993, 502518710389, 4,
            257, 13313, 19969, 22288, 502518775909, 2, 257, 8194, 506812760174, 2, 8449, 35073, 506813415529, 1, 34820, 511103205473, 3, 10753, 16144, 25345, 511103205475, 1, 18945, 511107465321,
            10, 1, 1537, 2305, 7937, 14593, 20737, 24577, 28417, 30209, 36097, 511107465326, 11, 257, 8449, 9729, 10753, 12801, 13825, 16132, 17425, 25345, 29697, 32257,
            511107465331, 11, 257, 513, 1281, 7425, 13313, 21761, 25089, 25861, 32257, 33793, 35841, 511107465332, 1, 8449, 511107465337, 2, 11266, 24066, 511107727392, 2, 257, 16132,
            511107727461, 1, 8193, 511107727470, 1, 7425, 511107727474, 9, 257, 513, 1281, 7425, 8449, 13313, 17409, 21761, 25601, 511107924065, 14, 513, 1025, 2049, 8193, 11521,
            13057, 14081, 14337, 16641, 18945, 19969, 29441, 33793, 35841, 511107924069, 8, 513, 1025, 4865, 6401, 11521, 19969, 33793, 35841, 511107924079, 7, 513, 1025, 11521,
            13057, 14081, 18945, 29441, 511107924089, 10, 513, 1025, 11521, 13057, 14081, 16144, 18945, 19969, 33793, 35841, 511107989612, 7, 257, 513, 13313, 16132, 17409, 25089,
            29697, 511107989619, 1, 19969, 511108317299, 1, 1281, 511108382830, 8, 257, 1025, 1793, 17665, 19969, 21761, 22274, 25090, 511108382834, 4, 257, 13057, 14081, 34820, 511108382837,
            8, 257, 513, 10753, 13313, 21761, 25089, 29697, 34049, 511108579433, 2, 257, 8705, 511108579439, 5, 2305, 9729, 14593, 26881, 36097, 515402432621, 6, 257, 8705,
            13057, 18945, 33281, 34820, 515403677728, 4, 257, 4353, 8193, 19714, 519693140067, 1, 26370, 519693140077, 1, 4865, 519693140079, 1, 12289, 519697662049, 1, 7425, 519697662060, 1,
            34817, 519697662066, 1, 4865, 519698317429, 1, 5121, 519698382953, 1, 22288, 85763216346069, 1, 30721, 85763273352969, 1, 21762, 85763314519005, 1, 34818, 85763364386571, 1, 30721, 85806165282346, 1,
            2052, 85806165289761, 1, 13316, 85806168041224, 1, 29185, 85819072996720, 1, 1544, 85819089636998, 4, 1544, 7937, 13826, 24833, 85819108317447, 1, 25601, 85819116906341, 1, 29444, 85819129032934, 2,
            10242, 24833, 85819134403308, 1, 2818, 85819149733605, 2, 1800, 17666, 85819149746429, 1, 25601, 85819242930447, 2, 26881, 36097, 85819284607666, 1, 14594, 85819326090886, 2, 1544, 13826, 85819335659142,
            1, 10512, 85819348307469, 1, 20226, 85819348307590, 2, 1, 14850, 85819348344832, 1, 13570, 85819368099462, 1, 10242, 85819368114561, 1, 20738, 85819368115113, 1, 17412, 85819368119995, 1, 20226,
            85819373084943, 1, 17412, 85819395703166, 1, 13826, 85819448184767, 1, 25601, 85819455917920, 1, 28674, 85819455928095, 1, 13344, 85819484622470, 1, 24833, 85819587389786, 1, 25092, 85819707117190, 6, 1,
            1600, 6657, 7937, 13576, 20738, 85819707117408, 1, 13584, 85819707117965, 1, 10242, 85819707121266, 1, 20738, 85819707128737, 3, 2562, 10242, 13826, 85819707133296, 1, 4384, 85819707137723, 2,
            10242, 13570, 85819707154432, 1, 13570, 85819753074771, 1, 29444, 85819762039706, 3, 3586, 29444, 35587, 85819870641901, 2, 1544, 24833, 85819905625613, 1, 20226, 85819905627210, 1, 528, 85819905628447,
            1, 25601, 85819905637271, 1, 32516, 85819905641463, 1, 26113, 85820048494093, 1, 20226, 85820048494214, 10, 1, 1544, 6657, 7937, 10242, 13576, 13826, 14850, 15361, 20738, 85820048494989,
            3, 1544, 13586, 28418, 85820048499303, 1, 31233, 85820048504104, 1, 3073, 85820048510985, 1, 3073, 85820048531456, 1, 13570, 85820052688518, 1, 25858, 85820085133207, 1, 29452, 85820274936193, 7,
            1544, 1800, 10242, 13826, 15361, 22530, 28940, 85820404625638, 2, 1544, 24833, 85917837201661, 1, 33028, 86012336295496, 8, 576, 1056, 11522, 13064, 14096, 18952, 21762, 35841,
            86029506334603, 1, 8736, 86085410328536, 1, 21506, 86085439738253, 2, 288, 13576, 86171555421030, 1, 19970, 86365618916864, 1, 3344, 86562309573620, 1, 288, 86587854048863, 1, 10242, 86587854054902, 2,
            17440, 18960, 86648404929697, 1, 21506, 86682354093044, 1, 8720, 86682831640360, 1, 17412, 86739153080000, 1, 25092, 86974397239066, 5, 528, 13344, 14144, 17440, 30465, 86974699300919, 1, 514,
            87120430389032, 1, 21506, 87275044955695, 1, 17440, 87275114024461, 1, 20226, 87275114036129, 1, 10242, 87275315552217, 1, 16136, 87275449830925, 2, 28674, 35841, 87275464118942, 1, 19970, 87275464125601, 1,
            35841, 87275732699212, 1, 15618, 87275746988115, 1, 13376, 87275755953050, 1, 17440, 87276083515335, 1, 13344, 87276261433615, 1, 12292, 87812267398047, 2, 10242, 20738, 87864578493965, 1, 20482, 88357375856139,
            2, 1, 7937, 89341958836064, 1, 17666, 89370988989965, 1, 20226, 89370988990554, 1, 10242, 89370988991144, 1, 24578, 89370988994308, 1, 10242, 89370988999976, 1, 14850, 89370989005185, 1, 10242,
            89371058066088, 1, 1, 89371329122127, 2, 1544, 10242, 89371357312832, 1, 10242, 89371378077184, 1, 24833, 89371378083134, 1, 1600, 89371378087744, 2, 1600, 10242, 89371747908425, 1, 14850, 89371811479315,
            1, 10242, 89372092885047, 1, 1544, 89509549592064, 1, 12292, 89568785097233, 1, 26881, 89568785098287, 2, 14594, 16642, 89568785107329, 1, 9729, 89667341743400, 1, 20226, 89667612336657, 1, 17666,
            89830777851913, 1, 29698, 89912339028349, 2, 16160, 25601, 89912667903257, 1, 25345, 90187032784389, 1, 29444, 90273000084524, 1, 8196, 90273000088141, 1, 8452, 90273271865873, 1, 17412, 90273271876596, 1,
            13058, 90345946576168, 1, 20226, 90345957919732, 1, 8736, 90345985166982, 1, 10512, 90346217169425, 1, 13584, 90346236376863, 2, 2050, 20738, 90346239315467, 1, 2050, 90346245148294, 1, 24833, 90346288023628,
            3, 14338, 20738, 31233, 90346308859712, 1, 13570, 90346327736810, 1, 17666, 90346365084177, 1, 20226, 90346711240326, 2, 24833, 34561, 90346765246993, 1, 13584, 90346766171885, 4, 1544, 10512,
            13570, 24833, 90367913643578, 4, 10242, 10512, 13570, 14850, 91548537015821, 1, 28674, 91548537016875, 2, 1800, 20226, 91742856647116, 1, 8480, 91944095867123, 1, 21506, 91944113364017, 1, 10242,
            92158950924399, 1, 34818, 92180425761673, 1, 1552, 92270427722683, 1, 21506, 92271194623840, 1, 17412, 92287271785455, 1, 10754, 92287285939846, 2, 16160, 16385, 92287285944064, 1, 16160, 92287285950084, 1,
            15618, 92549801135750, 1, 33312, 92550303354823, 1, 13344, 92679149543953, 3, 1040, 21506, 28674, 93121365564913, 1, 17416, 93245049497135, 1, 23041, 93777625441839, 1, 23041, 95512887514151, 2, 1544,
            13570, 95512979329421, 2, 288, 13576, 95513217422375, 2, 1544, 13570, 95830734950719, 1, 25092, 98394715281789, 1, 25092, 98394723210263, 1, 514, 98394761549608, 1, 21506, 98416618918895, 1, 15618,
            98416618923449, 1, 15618, 100430802935609, 1, 34818, 100645639182717, 1, 16160, 100658498784902, 1, 1040, 101126314495351, 1, 36097, 101126376945284, 2, 5384, 16900, 101221204906009, 1, 8464, 101366931345125, 1,
            24578, 101367018376838, 1, 16385, 101367936536106, 1, 16385, 101367936542775, 2, 7937, 10242, 101453321887987, 1, 21506, 103720474530201, 1, 17412, 103845130111361, 1, 528, 103992095231770, 1, 21506, 103992095237679,
            2, 2306, 26881, 104454916043689, 3, 13344, 21762, 28418, 104455111136295, 1, 16160, 104455111138150, 1, 21506, 104455545125649, 3, 288, 13344, 28418, 104472094010885, 1, 3586, 104811732233377, 7,
            1600, 2050, 7937, 14850, 16388, 20738, 24578, 104811797570065, 1, 29185, 104811909450740, 2, 1544, 2050, 105026162413887, 1, 8456, 105039582613166, 1, 514, 105507180286029, 1, 13344, 105614559176759,
            1, 25092, 105614559181719, 1, 32516, 105807955651362, 1, 21506, 106598102830455, 2, 25092, 29452, 106598804852819, 4, 11522, 25092, 33312, 34818, 106599100272480, 1, 17412, 106599136453137, 1, 260,
            106599141373572, 1, 9729, 107822237578884, 1, 15873, 107826463462812, 1, 35841, 107826463464972, 1, 28674, 107826463465715, 1, 10242, 107826463471589, 1, 3586, 107826463473917, 1, 17416, 107826463479552, 1, 20226,
            107826468834829, 1, 3586, 107826468850049, 1, 17416, 107826477616698, 1, 13376, 107826478076911, 1, 17416, 107826525919495, 1, 8512, 107826559934612, 1, 20738, 107826562158309, 1, 17416, 107826566171636, 2, 13344,
            28674, 107826566172615, 1, 8480, 107826616230131, 1, 288, 107826616241140, 1, 35841, 107826730139343, 2, 1056, 17412, 107826753262109, 1, 29185, 107826765516360, 1, 17440, 107826765522999, 1, 17440, 107826780539892,
            1, 26881, 107826803073799, 1, 29456, 107826803604375, 1, 8456, 107826815399556, 1, 26881, 107826815399744, 1, 29456, 107826852026078, 1, 34561, 107826868358132, 1, 14594, 107826881920719, 1, 13316, 107826888660007,
            1, 1544, 107826888662065, 1, 20738, 107826888695808, 1, 1040, 107826955638568, 1, 17412, 107826976478187, 1, 20226, 107826976492457, 1, 20226, 107827142353167, 4, 2306, 14594, 16642, 26881, 107827142366469,
            1, 14594, 107827151206155, 1, 30721, 107827151212487, 1, 8480, 107827318050317, 1, 17416, 107827333586417, 3, 8480, 13570, 17416, 107827460929156, 2, 2306, 26881, 107827465129927, 1, 8480, 107827465453247,
            1, 5384, 107827496571410, 1, 8480, 107827497557911, 1, 5892, 107827502020228, 3, 260, 2306, 16642, 107827502020416, 1, 13344, 107827502026695, 2, 288, 28674, 107827567283941, 1, 288, 107827570505348,
            1, 26881, 108084513437316, 1, 23298, 108110695336873, 3, 11268, 17412, 17666, 108294614897200, 1, 35841, 108848665678278, 2, 33028, 35586, 108849356895876, 1, 23298, 108857887060662, 1, 1544, 108883704309295,
            1, 9729, 108883716634244, 1, 23298, 108883749794380, 1, 17412, 109273869355997, 1, 14850, 109274686120465, 1, 25346, 109747038217775, 1, 34818, 109747446637073, 1, 19970, 110081321299461, 1, 29444, 110082513260166,
            2, 23041, 36097, 111296800055567, 3, 1568, 14594, 26881, 111296894225979, 1, 24578, 111318963082279, 1, 20738, 111632027444176, 1, 13328, 111882014389892, 1, 1282, 112052720592374, 1, 8480, 112323480621016,
            1, 21506, 112353358997039, 3, 8208, 17440, 25092, 112353461304215, 1, 32516, 112353694799656, 1, 17412, 112710242422285, 2, 1544, 14608, 112710242423339, 2, 14850, 19458, 113242653166549, 1, 21506,
            113252110522152, 1, 21506, 113289673200593, 1, 34818, 113289673201448, 1, 288, 113289673214964, 2, 288, 17412, 113289777008283, 1, 25092, 113290082340352, 1, 35073, 113290174883593, 3, 514, 1040, 25092,
            113290407212676, 1, 15618, 113440410919507, 1, 17412, 113441082598959, 1, 25346, 113684798000651, 1, 770, 114595753389217, 1, 17666, 118074355781634, 1, 16160, 118074489009984, 2, 5384, 16900, 119440063286918, 1,
            13826, 119440116243354, 3, 29444, 33028, 35587, 119440131648725, 1, 25601, 119440278966042, 1, 21506, 119440352315777, 3, 1544, 10242, 13826, 119440372095357, 3, 3586, 29444, 33028, 119440372108201, 1,
            13826, 119440372108663, 1, 29448, 119440373942721, 1, 16160, 119440407615869, 1, 29444, 119440425250309, 1, 3586, 119440474197690, 1, 20226, 119440474198971, 1, 19970, 119440742772229, 1, 29444, 119441088663392, 1,
            28418, 119441089122127, 1, 29444, 119441093593473, 1, 28418, 119441162066301, 1, 29444, 119441260976280, 2, 15618, 16160, 120171235986944, 1, 288, 120432500893231, 1, 34818, 124689196277749, 1, 288, 127201213698603,
            1, 19458, 128815968636550, 1, 14596, 128815968646976, 2, 10242, 13826, 128815976569114, 1, 25092, 128816239239129, 1, 24833, 130310638239598, 2, 4866, 5122, 130310936158237, 1, 9729, 130311022136845, 1,
            32514, 130311022138602, 1, 32514, 130311022152705, 1, 32514, 130770869974660, 2, 5384, 16900, 130891129058948, 2, 5384, 16900, 130891501758309, 1, 33793, 131410191349380, 2, 5384, 16900, 131410820101764, 2,
            5384, 16900, 135430217427745, 1, 21506, 135554771471883, 3, 1, 20738, 23041, 135554771483465, 1, 2050, 135889779784599, 1, 32516, 135889791503944, 1, 32516, 139446437498502, 1, 1040, 139720889761555, 1,
            1544, 141056811831756, 1, 29186, 141825424589053, 3, 770, 10754, 26113, 141825526879306, 1, 11522, 141825529252809, 1, 11522, 141826778165478, 1, 26113, 142843598432101, 1, 34561, 142843598462976, 1, 1040,
            149861308403738, 1, 514, 151188453290294, 1, 30465, 151188453296513, 3, 19970, 33028, 35585, 151188858168761, 1, 15618, 151188858169097, 1, 15618, 151188960071520, 1, 17666, 151189132174895, 1, 9729, 151485622996525,
            2, 5384, 16900, 151486056206796, 1, 29186, 153559611039987, 1, 1282, 153559611045643, 2, 30465, 30721, 153559611052493, 1, 26881, 153589340004247, 1, 29444, 153589340007941, 1, 25092, 153589340015991, 1,
            25092, 153589629948364, 1, 29186, 153632445779466, 1, 29186, 153650297985405, 1, 16160, 153676274094906, 1, 29186, 153676274110924, 1, 29186, 153748252937739, 1, 770, 153816973282277, 1, 17440, 153881397779354, 2,
            3586, 35585, 153881494244998, 2, 9730, 36097, 153882076666929, 1, 25346, 153882076669487, 1, 9729, 153882088993705, 3, 20738, 21762, 28418, 153882436337676, 1, 28418, 153882500486167, 1, 28674, 153882500499841,
            1, 21506, 153882589744774, 3, 9730, 23041, 28418, 153937294806880, 1, 17666, 153938355376683, 1, 20482, 155166651441152, 1, 288, 157703988077073, 1, 16160, 158086169925173, 1, 288, 158086266048282, 1,
            21506, 158159337967117, 1, 25092, 158159337971955, 2, 33028, 35585, 158159590085163, 2, 1544, 7937, 158159590089570, 1, 26881, 158159590095767, 2, 10242, 14850, 158159698219443, 1, 3586, 158159698219568, 1,
            264, 158159698223347, 1, 35586, 158159698235401, 1, 29444, 158160219299735, 1, 8480, 158163885051584, 1, 21762, 158163885066625, 1, 19970, 158163919133745, 1, 30465, 158163968019981, 1, 13826, 158163968026159, 1,
            25346, 158164616762391, 1, 1282, 158369638601210, 1, 3586, 158370830569094, 1, 23041, 158429790360674, 1, 28418, 158429790368681, 1, 28418, 159031062714665, 1, 29185, 159031249953297, 1, 29185, 159031250672701, 1,
            4612, 159031300804109, 1, 10242, 159031300810287, 1, 25346, 159031464710169, 1, 8480, 159031468450321, 1, 17412, 159417679696552, 1, 1, 159417709317861, 1, 12292, 160311360393225, 1, 26881, 163935924157335, 1,
            20738, 164374014611016, 1, 25092, 164850743397899, 1, 528, 164898680107945, 1, 28418, 165221214807817, 1, 7440, 165542262428906, 1, 12292, 166028562747232, 1, 770, 167797970859807, 1, 1282, 174527890214534, 2,
            15618, 25345, 246290606719087, 1, 1281, 246299197112435, 1, 5128,
        };
        static readonly Dictionary<long, int> Grams = BuildGrams();

        static Dictionary<long, int> BuildGrams()
        {
            var map = new Dictionary<long, int>();
            for (int p = 0; p < Index.Length;)
            {
                map.Add(Index[p], p + 1);
                p += (int)Index[p + 1] + 2;
            }
            return map;
        }

        static void Mark(long key, byte[] gate)
        {
            if (!Grams.TryGetValue(key, out int p)) return;
            int end = p + (int)Index[p];
            while (p < end) { int x = (int)Index[++p]; gate[x >> 8] |= (byte)(x & 255); }
        }

        // Projection of Policy + Axis + Ordinal on the reader's fixed syntax.
        // Never look up user input before matching the actual host vocabulary.
        static string KnownShape(string line)
        {
            switch (line)
            {
                case "\ue001": return "name";
                case "the leftmost one": return "left";
                case "the rightmost one": return "right";
                case "the one closest to you": return "actor_near";
                case "the one farthest from you": return "actor_far";
                case "the one closest to me": return "player_near";
                case "the one farthest from me": return "player_far";
                case "the one under the crosshair": return "gaze";
                default: return "";
            }
        }

        internal static byte[] Candidates(string text)
        {
            var gate = (byte[])Defaults.Clone();
            for (int i = 0; i < text.Length; ++i)
            {
                long bits = text[i];
                Mark(bits, gate);
                if (i > 0) Mark(bits |= (long)text[i - 1] << 16, gate);
                if (i > 1) Mark(bits | ((long)text[i - 2] << 32), gate);
            }
            return gate;
        }

        static bool Hit(int i, byte[] gate, string text)
        {
            int bits = gate[i];
            if (bits == 128) return true;
            for (int j = 0; bits != 0; ++j, bits >>= 1)
                if ((bits & 1) != 0 && Patterns[i][j].IsMatch(text))
                {
                    gate[i] = 128;
                    return true;
                }
            gate[i] = 0;
            return false;
        }


        static bool Topic(string text, byte[] gate) => Hit(37, gate, text);

        static bool OldTarget(string text, byte[] gate) => Hit(60, gate, text);

        static bool RepeatedVerb(string text, byte[] gate) => Hit(73, gate, text);

        static bool Echo(string text, byte[] gate) => Hit(128, gate, text);

        // Rank 0 means no explicit ordinal. A negative value means ask again.
        static int Ordinal(string text, byte[] gate)
        {
            if (!Hit(106, gate, text)) return 0;
            Match match = Patterns[106][0].Match(text);
            if (!match.Success || match.NextMatch().Success) return -1;
            string token = match.Value.Replace(" ", "");
            switch (token)
            {
                case "第两": return 2;
                case "第一": return 1;
                case "第二": return 2;
                case "第三": return 3;
                case "第四": return 4;
                case "第五": return 5;
                case "第六": return 6;
                case "第七": return 7;
                case "第八": return 8;
                case "第九": return 9;
                case "第十": return 10;
                case "second": return 2;
                case "third": return 3;
                case "fourth": return 4;
                case "fifth": return 5;
                case "sixth": return 6;
                case "seventh": return 7;
                case "eighth": return 8;
                case "ninth": return 9;
                case "tenth": return 10;
                case "eleventh": return 11;
                case "twelfth": return 12;
            }
            bool chinese = token[0] == '第';
            string digits = chinese ? token.Substring(1) : token.Substring(0, token.Length - 2);
            if (digits.Length == 0 || digits.Length > 3 || digits[0] == '0' ||
                !int.TryParse(digits, System.Globalization.NumberStyles.None,
                    System.Globalization.CultureInfo.InvariantCulture, out int k) || k < 1 || k > 128) return -1;
            string suffix = k % 100 >= 11 && k % 100 <= 13 ? "th" :
                k % 10 == 1 ? "st" : k % 10 == 2 ? "nd" : k % 10 == 3 ? "rd" : "th";
            return chinese || token.EndsWith(suffix, StringComparison.Ordinal) ? k : -1;
        }

        static readonly Regex Opening = new Regex("\\A(?:(?:(?:(?=[abcdefghijlmnopstwy])(?:the|an?|my|our|this|that|your|just|please|only|both|now|then|first|next|again|either|one of|for me|i (?:(?=[cmpw])(?:mean|meant|want|choose|pick|prefer))|i(?:'ll| would|'d) (?:choose|pick|take|go (?:for|with))|(?:i (?:can|could) (?:barely |hardly )?see|(?:i )?lost sight of|all that's left is|(?:it(?:'s| has) )?got(?:ta| to) be)|give (?:it to|me)|give|try|take|off|do|on|make (?:it|that|mine)|let's (?:do|go with)|how about|i'd like|go (?:with|for)|change (?:(?:that|this|my|the) )?(?:(?:(?=[ciops])(?:pick|choice|selection|one|it)) )?to|switch (?:it )?to|it is|it's|actually|no|yes|to|on|at|of|with|would you|can you|could you))(?: +|\\Z))|(?:(?=[一下不个也你先再别去只对将就帮想我把拜拿换是替来用的直给能要请跟轮还这选那麻])(?:一下子?|一遍|一次|下|拜托|麻烦你?|帮忙|帮我|替我|请你?|给我|来个?|想要?|就要?|我要|我选|想选|别给|不用给|直接给|还是给|能给|轮到|我是说|还是|用|拿|跟|把|将|给|先|再|只|选|换成?|是|去|也|去把|[一这那个][个件只张台棵辆把套种条对组位颗枚本]?|对着|用|要|的|我|你)) *){1,12}", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex Spatial = new Regex("\\A(?:(?:(?=[cfnv])(?:far |very |closest |farther |furthest |farthest |nearest ))?(?:right|left)(?:most|[- ]hand)?|(?:nearest|closest|furthest|farthest)(?: to (?:me|you))?)(?: +|\\Z)|\\A(?:(?=[你侧准右在头对屏左我手挨旁最正画的离紧贴距跟边近这远那里镜靠面])(?:画面|屏幕|你|我|离[我你]|距离[我你]|在|靠|挨着?|旁边|正对着?|紧靠|贴近|准星|对着|镜头|跟前|面前|手|这边|那边|最近|最远|最|左|右|边|头|侧|面|近|远|里|的|那个|这个|那只|这只|那件|这个)){1,12}", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex AxisTail = new Regex("\\A(?:(?=[bcino])(?:near(?:est)?|close(?:st)? to|beside|by|in front of|next to|on (?:the |your |my )?(?:left|right))) *(?:me|you)?\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex Closing = new Regex(" +(?:(?=[afinprtw])(?:please|for me|thanks?|right now|now|next|again|this time|first|if you can|if possible|would you|will you|then)) *\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex Locator = new Regex("\\A(?:(?:(?=[abfinouw])(?:in|at|by|under|above|behind|beneath|beside|near|over|on|with|from|inside|outside|next to|below|of|within|between)) +|(?:(?=[上下前后旁背边里附面])(?:旁边|旁的|边上|里面|面的|上方|下方|背后|附近|前面|后面)))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex Unfinished = new Regex("(?:\\b(?:and|or(?! rather)|versus|vs)\\b|或[者是]?|和|以及)[^,.!?;]{0,42}|[^,.!?;]{0,42}(?:\\b(?:or(?! rather)|versus|vs)\\b|或[者是]?)|[,.;! …—]+(?:(?=[aimns不换改说])(?:(?:(?=[aimns])(?:no|sorry|i mean|i meant|make it|scratch that|actually))\\b|不对|改成|换成|说错了|说反了))[^.!?;]{1,36}\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));

        static string Whole(string text, byte[] gate, bool p_has_verb, bool p_has_item, bool p_many_verbs, bool p_many_items, bool p_offer)
        {
            var p_multi = (p_many_items || p_many_verbs);
            if ((Hit(0, gate, text) || Hit(8, gate, text)))
            {
                return "cancel:withdrawn";
            }
            if (Hit(113, gate, text))
            {
                return "cancel:withdrawn";
            }
            if (((!Hit(114, gate, text)) && (!Hit(52, gate, text)) && (!Hit(112, gate, text))))
            {
                if ((p_has_item && p_has_verb && (!p_multi) && Hit(125, gate, text) && (!Hit(1, gate, text)) && (!Hit(34, gate, text)) && (!Hit(41, gate, text)) && (!Hit(69, gate, text))))
                {
                    return "last";
                }
                if ((Hit(122, gate, text) && (!Hit(34, gate, text)) && (!Hit(32, gate, text)) && (!Hit(2, gate, text)) && (!Hit(57, gate, text))))
                {
                    return "cancel:withdrawn";
                }
                if ((p_offer && (!p_has_item) && (!Hit(32, gate, text)) && (!Hit(75, gate, text)) && (!Hit(57, gate, text)) && (!Hit(79, gate, text))))
                {
                    if ((Hit(123, gate, text) || Hit(124, gate, text)))
                    {
                        return "cancel:withdrawn";
                    }
                }
                if ((p_many_items && (p_has_verb || p_offer) && Hit(126, gate, text) && (!Hit(34, gate, text))))
                {
                    return "clarify:undecided";
                }
                if ((p_has_item && p_has_verb && Hit(127, gate, text) && (!Hit(75, gate, text))))
                {
                    return "none:question";
                }
            }
            if ((Hit(114, gate, text) && (!Hit(75, gate, text))))
            {
                return "none:reported";
            }
            if ((Hit(111, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(23, gate, text)) && (!(Hit(110, gate, text) && Hit(35, gate, text) && (!Hit(119, gate, text))))))
            {
                return "cancel:withdrawn";
            }
            if ((Hit(112, gate, text) && (!Hit(63, gate, text)) && (!Hit(90, gate, text)) && (!Hit(59, gate, text)) && (!Hit(97, gate, text))))
            {
                return "none:reported";
            }
            if (((p_has_verb || (p_offer && (p_many_items || (!p_has_item)))) && Hit(115, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(31, gate, text)) && (!Hit(6, gate, text)) && (!Hit(69, gate, text))))
            {
                return "clarify:undecided";
            }
            if ((p_has_verb && p_many_items && Hit(118, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(31, gate, text)) && (!Hit(41, gate, text)) && (!Hit(69, gate, text)) && (!Hit(32, gate, text))))
            {
                return "last";
            }
            if (((Hit(87, gate, text) || Hit(84, gate, text)) && (!Hit(75, gate, text))))
            {
                return "none:reported";
            }
            if ((Hit(88, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if ((p_has_item && (!p_multi) && (p_offer || p_has_verb) && Hit(89, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(32, gate, text)) && (!Hit(69, gate, text)) && (!Hit(79, gate, text)) && (!Hit(4, gate, text))))
            {
                return "single";
            }
            if ((Hit(81, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(55, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if ((Hit(97, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(32, gate, text)) && (!Hit(55, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if ((Hit(95, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if ((Hit(96, gate, text) && (!Hit(35, gate, text)) && (!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(55, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if ((p_many_items && (p_has_verb || p_offer) && Hit(90, gate, text) && (!Hit(52, gate, text)) && (!Hit(34, gate, text)) && (!Hit(31, gate, text)) && (!Hit(55, gate, text)) && (!Hit(41, gate, text)) && (!Hit(32, gate, text))))
            {
                return "last";
            }
            if (((!p_multi) && (!Hit(31, gate, text)) && (!Hit(69, gate, text)) && (!Hit(41, gate, text))))
            {
                if (((!Hit(34, gate, text)) && (!Hit(52, gate, text))))
                {
                    if ((p_offer && p_has_item && (!p_has_verb) && Hit(116, gate, text) && (!Hit(79, gate, text))))
                    {
                        return "single";
                    }
                    if (((p_has_verb || p_offer) && (!p_has_item) && Hit(117, gate, text) && (!Hit(7, gate, text))))
                    {
                        return "single";
                    }
                }
                if ((p_has_item && p_has_verb && (!Hit(79, gate, text)) && (!Hit(6, gate, text))))
                {
                    if (Hit(121, gate, text))
                    {
                        return "single";
                    }
                    if ((Hit(119, gate, text) && (!Hit(111, gate, text)) && (!Hit(34, gate, text)) && (!Hit(53, gate, text)) && (!Hit(40, gate, text))))
                    {
                        return "single";
                    }
                    if ((Hit(120, gate, text) && (!Hit(52, gate, text)) && (!Hit(23, gate, text)) && (!Hit(32, gate, text)) && (!Hit(34, gate, text)) && (!Hit(53, gate, text)) && (!Hit(78, gate, text))))
                    {
                        return "single";
                    }
                }
            }
            if ((p_offer && p_has_item && (!p_has_verb) && (!p_multi) && Hit(85, gate, text) && (!Hit(41, gate, text))))
            {
                return "none:topic";
            }
            if ((p_offer && p_has_item && (!p_has_verb) && (!p_multi) && Hit(86, gate, text) && (!Hit(23, gate, text)) && (!Hit(7, gate, text)) && (!Hit(41, gate, text)) && (!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(32, gate, text)) && (!Hit(31, gate, text)) && (!Hit(69, gate, text)) && (!Hit(56, gate, text)) && (!Hit(6, gate, text)) && (!Hit(79, gate, text)) && (!Hit(33, gate, text))))
            {
                return "single";
            }
            if ((p_offer && (!p_has_verb) && (!p_has_item) && Hit(91, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(7, gate, text)) && (!Hit(2, gate, text)) && (!Hit(6, gate, text)) && (!Hit(15, gate, text)) && (!Hit(16, gate, text)) && (!Hit(17, gate, text)) && (!Hit(18, gate, text)) && (!Hit(21, gate, text))))
            {
                return "clarify:no_target";
            }
            if ((Hit(98, gate, text) || Hit(100, gate, text)))
            {
                return "none:question";
            }
            if ((p_has_item && (!p_has_verb) && Hit(101, gate, text) && (!Hit(31, gate, text))))
            {
                return "none:observation";
            }
            var p_direct = ((!Hit(34, gate, text)) && (!Hit(52, gate, text)) && (!Hit(23, gate, text)));
            if ((p_direct && (!Hit(31, gate, text)) && (!Hit(69, gate, text))))
            {
                if ((p_has_verb && p_has_item && (!p_multi)))
                {
                    if (Hit(103, gate, text))
                    {
                        return "single";
                    }
                    if ((Hit(102, gate, text) && (!Hit(32, gate, text)) && (!Hit(79, gate, text)) && (!Hit(4, gate, text))))
                    {
                        return "single";
                    }
                }
                if ((p_offer && (!p_multi) && (!p_has_verb) && Hit(104, gate, text)))
                {
                    return "single";
                }
                if ((p_many_items && (!p_many_verbs) && (p_offer || p_has_verb) && Hit(105, gate, text) && (!Hit(32, gate, text)) && (!Hit(11, gate, text)) && (!Hit(7, gate, text))))
                {
                    return "last";
                }
            }
            if ((Hit(56, gate, text) && (!p_many_items) && (!Hit(57, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if ((Hit(74, gate, text) && (!Hit(63, gate, text)) && (!Hit(25, gate, text))))
            {
                return "none:question";
            }
            if (Hit(78, gate, text))
            {
                return "none:reported";
            }
            if ((Hit(79, gate, text) && (!Hit(59, gate, text))))
            {
                if ((Hit(32, gate, text) || Hit(34, gate, text)))
                {
                    return "none:reported";
                }
                return "cancel:withdrawn";
            }
            if ((Hit(69, gate, text) && (!Hit(75, gate, text))))
            {
                if ((Hit(1, gate, text) || Hit(2, gate, text) || Hit(52, gate, text)))
                {
                    return "none:reported";
                }
                return "cancel:withdrawn";
            }
            if ((Hit(58, gate, text) && (!Hit(34, gate, text)) && (!Hit(32, gate, text)) && (!Hit(55, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if ((Hit(80, gate, text) && (!Hit(34, gate, text)) && (!Hit(32, gate, text)) && (!Hit(52, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if ((Hit(34, gate, text) || Hit(52, gate, text)))
            {
                if ((p_has_verb && Hit(59, gate, text) && (!Hit(31, gate, text)) && (!Hit(7, gate, text)) && (!Hit(6, gate, text))))
                {
                    return "last";
                }
                return "none:reported";
            }
            if ((Hit(68, gate, text) && (!Hit(75, gate, text)) && (!Hit(63, gate, text))))
            {
                if ((Hit(53, gate, text) || Hit(40, gate, text)))
                {
                    return "cancel:withdrawn";
                }
                return "none:reported";
            }
            if ((p_many_verbs && Hit(77, gate, text)))
            {
                return "clarify:multiple";
            }
            if ((Hit(73, gate, text) && (!Hit(31, gate, text)) && (!Hit(32, gate, text))))
            {
                return "last";
            }
            if ((p_has_verb && Hit(76, gate, text) && (!Hit(31, gate, text)) && (!Hit(32, gate, text)) && (!Hit(2, gate, text))))
            {
                return "last";
            }
            if ((Hit(83, gate, text) && (!Hit(9, gate, text)) && (!Hit(57, gate, text))))
            {
                return "clarify:multiple";
            }
            if ((p_has_verb && (!p_multi) && Hit(82, gate, text) && (!Hit(2, gate, text)) && (!Hit(23, gate, text)) && (!Hit(41, gate, text))))
            {
                return "single";
            }
            if ((Hit(65, gate, text) && (!Hit(7, gate, text)) && (!Hit(6, gate, text))))
            {
                if ((!p_multi))
                {
                    return "single";
                }
            }
            if (((!p_many_items) && Hit(15, gate, text) && Hit(16, gate, text) && (Hit(71, gate, text) || Hit(70, gate, text)) && (!Hit(31, gate, text)) && (!Hit(32, gate, text)) && (!Hit(69, gate, text))))
            {
                return "last";
            }
            if ((p_multi && Hit(57, gate, text) && (!Hit(31, gate, text)) && (!Hit(32, gate, text)) && (!Hit(11, gate, text))))
            {
                return "last";
            }
            if ((p_multi && Hit(57, gate, text) && (!Hit(31, gate, text)) && (!Hit(32, gate, text)) && Hit(53, gate, text) && (!Hit(10, gate, text))))
            {
                return "last";
            }
            if (((!p_multi) && (p_has_item || p_has_verb || p_offer) && (!Hit(41, gate, text)) && (!Hit(31, gate, text)) && (!Hit(55, gate, text)) && Hit(62, gate, text) && (!Hit(12, gate, text))))
            {
                return "single";
            }
            if (((!p_many_items) && (!Hit(12, gate, text)) && (!Hit(9, gate, text)) && (!Hit(55, gate, text)) && (Hit(53, gate, text) || (p_offer && (!p_has_item) && (!p_has_verb) && Hit(54, gate, text)))))
            {
                return "cancel:withdrawn";
            }
            if (Hit(32, gate, text))
            {
                return "none:reported";
            }
            if (((!p_multi) && (!Hit(41, gate, text)) && (!Hit(31, gate, text))))
            {
                if (((p_has_item || p_offer) && (Hit(61, gate, text) || Hit(64, gate, text))))
                {
                    return "single";
                }
                if (((p_has_item || p_offer) && Hit(63, gate, text) && (!Hit(7, gate, text)) && (!Hit(6, gate, text))))
                {
                    return "single";
                }
                if ((Hit(66, gate, text) && (p_has_verb || p_offer) && (!Hit(7, gate, text)) && (!Hit(2, gate, text)) && (!Hit(1, gate, text))))
                {
                    return "single";
                }
                if ((Hit(67, gate, text) && (!Hit(7, gate, text)) && (!Hit(2, gate, text)) && (!Hit(1, gate, text))))
                {
                    return "single";
                }
            }
            var p_change = (p_multi && Hit(38, gate, text));
            if ((Hit(33, gate, text) && (!p_change) && (!Hit(36, gate, text))))
            {
                if ((Hit(41, gate, text) && (!Hit(51, gate, text))))
                {
                    return "cancel:withdrawn";
                }
                return "none:past";
            }
            if ((Hit(40, gate, text) && (!p_change) && (!Hit(10, gate, text)) && (!Hit(51, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if ((Hit(45, gate, text) && (!Hit(25, gate, text))))
            {
                return "none:question";
            }
            if ((p_change && (!Hit(31, gate, text)) && (!Hit(11, gate, text)) && (!Hit(41, gate, text))))
            {
                return "last";
            }
            var p_polite = Hit(42, gate, text);
            var p_clause = Hit(44, gate, text);
            if ((Hit(1, gate, text) && (!Hit(22, gate, text)) && (!Hit(43, gate, text)) && (!(p_polite && (!Hit(51, gate, text))))))
            {
                if ((Hit(6, gate, text) && (!Hit(51, gate, text)) && (!Hit(23, gate, text)) && (!p_multi)))
                {
                    return "cancel:withdrawn";
                }
                return "none:reported";
            }
            if (((Hit(31, gate, text) && (!Hit(35, gate, text))) || Hit(30, gate, text)))
            {
                return "cancel:withdrawn";
            }
            if ((Hit(29, gate, text) && ((!p_has_verb) || (!Hit(3, gate, text))) && (!Hit(6, gate, text))))
            {
                return "none:background";
            }
            if (Hit(14, gate, text))
            {
                if ((p_has_verb || p_has_item || p_offer))
                {
                    return "clarify:undecided";
                }
                return "none:conversation";
            }
            if ((Hit(2, gate, text) && (Hit(4, gate, text) || (!Hit(3, gate, text))) && (!Hit(25, gate, text)) && (!p_polite)))
            {
                return "none:question";
            }
            if ((Hit(5, gate, text) && (!Hit(3, gate, text)) && (!p_polite) && (!p_clause)))
            {
                return "none:observation";
            }
            if (p_many_items)
            {
                if ((Hit(39, gate, text) && (!Hit(10, gate, text))))
                {
                    return "first";
                }
                if ((Hit(13, gate, text) && (!Hit(12, gate, text))))
                {
                    return "clarify:multiple";
                }
                var p_first = Hit(11, gate, text);
                var p_last = Hit(10, gate, text);
                if ((p_first && p_last))
                {
                    return "clarify:conflicting";
                }
                if (p_first)
                {
                    return "first";
                }
                if ((p_last || Hit(9, gate, text)))
                {
                    return "last";
                }
                if ((Hit(6, gate, text) || Hit(7, gate, text)))
                {
                    return "cancel:withdrawn";
                }
                return "clarify:multiple";
            }
            if ((p_has_item && Hit(12, gate, text) && (!p_many_verbs)))
            {
                return "exclude";
            }
            if ((p_many_verbs && Hit(9, gate, text)))
            {
                return "last";
            }
            if (((Hit(27, gate, text) || Hit(28, gate, text)) && (!Hit(6, gate, text)) && (!Hit(18, gate, text))))
            {
                return "single";
            }
            if (((Hit(6, gate, text) || (Hit(7, gate, text) && (p_has_item || p_has_verb))) && (!(p_has_verb && p_has_item && Hit(35, gate, text) && (!Hit(41, gate, text))))))
            {
                if ((Hit(26, gate, text) && p_has_item && p_offer))
                {
                    return "single";
                }
                return "cancel:withdrawn";
            }
            if (p_many_verbs)
            {
                return "clarify:multiple";
            }
            if (((!p_has_verb) && (!p_offer)))
            {
                return "none:no_action";
            }
            if (((!p_has_verb) && p_has_item && (!(Hit(86, gate, text) || p_clause || p_polite || Hit(99, gate, text) || Hit(17, gate, text) || Hit(18, gate, text) || Hit(15, gate, text) || Hit(16, gate, text) || Hit(21, gate, text)))))
            {
                return "none:unrelated";
            }
            if ((Hit(106, gate, text) && (!Hit(109, gate, text))))
            {
                return "single";
            }
            if (((!p_has_item) && (Hit(92, gate, text) || Hit(93, gate, text) || Hit(94, gate, text))))
            {
                return "single";
            }
            if (((!p_has_verb) && (!p_has_item) && (!(Hit(17, gate, text) || Hit(18, gate, text) || Hit(15, gate, text) || Hit(16, gate, text) || Hit(21, gate, text)))))
            {
                if ((Hit(50, gate, text) || Hit(13, gate, text)))
                {
                    return "clarify:no_target";
                }
                return "none:conversation";
            }
            if (((!p_has_item) && (!p_has_verb) && (Hit(15, gate, text) || Hit(16, gate, text)) && (!Hit(49, gate, text))))
            {
                return "none:background";
            }
            if ((Hit(13, gate, text) && (!Hit(24, gate, text)) && (((!p_clause) && (!p_polite)) || Hit(48, gate, text))))
            {
                return "clarify:multiple";
            }
            return "single";
        }

        static string Boundary(string text, byte[] gate, bool p_has_verb, bool p_has_item, bool p_many_items, bool p_cancel, bool p_preview)
        {
            if ((!p_has_item))
            {
                if ((Hit(135, gate, text) || Hit(0, gate, text) || Hit(111, gate, text) || Hit(81, gate, text) || Hit(97, gate, text)))
                {
                    return "veto";
                }
                if ((p_cancel && Hit(6, gate, text)))
                {
                    return "soft_stop";
                }
            }
            if ((Hit(129, gate, text) || Hit(14, gate, text) || (p_many_items && (!p_preview) && Hit(13, gate, text))))
            {
                if ((p_has_verb || p_has_item))
                {
                    return "choice";
                }
                return "doubt";
            }
            if (((!p_has_verb) && (!p_has_item) && Hit(131, gate, text)))
            {
                return "source";
            }
            if ((Hit(34, gate, text) || Hit(52, gate, text) || Hit(130, gate, text) || Hit(69, gate, text) || Hit(79, gate, text) || Hit(131, gate, text) || Hit(112, gate, text)))
            {
                return "blocked";
            }
            if (p_has_verb)
            {
                if ((p_preview && (!p_many_items) && (Hit(133, gate, text) || Hit(44, gate, text) || Hit(42, gate, text))))
                {
                    if (p_has_item)
                    {
                        return "command";
                    }
                    if (Hit(134, gate, text))
                    {
                        return "predicate";
                    }
                }
                return "blocked";
            }
            if (p_has_item)
            {
                if (((!p_preview) && (!p_cancel) && (!Hit(7, gate, text))))
                {
                    if ((Hit(2, gate, text) || Hit(101, gate, text)))
                    {
                        return "comment";
                    }
                    return "remark";
                }
                return "blocked";
            }
            if ((Hit(132, gate, text) && (!p_cancel) && (!Hit(6, gate, text))))
            {
                return "remark";
            }
            return "empty";
        }

        static string Scoped(string text, byte[] gate, bool p_has_verb, bool p_has_item, bool p_many_items, bool p_offer, bool p_veto, bool p_choice, bool p_doubt, bool p_command, bool p_predicate, bool p_blocked, bool p_remark, bool p_comment, bool p_deny, bool p_base_preview)
        {
            if ((Hit(34, gate, text) || Hit(52, gate, text) || Hit(112, gate, text) || Hit(114, gate, text)))
            {
                return "";
            }
            if ((p_veto && (!Hit(104, gate, text)) && (!Hit(89, gate, text)) && (!Hit(35, gate, text)) && (!Hit(32, gate, text)) && (!Hit(78, gate, text))))
            {
                return "cancel:withdrawn";
            }
            if (((p_has_verb || p_offer) && (!Hit(32, gate, text)) && (!Hit(78, gate, text)) && (!Hit(79, gate, text)) && (!Hit(69, gate, text)) && (!Hit(41, gate, text))))
            {
                if ((p_many_items && (p_choice || p_doubt)))
                {
                    return "clarify:undecided";
                }
                if ((p_has_verb && (!p_has_item) && p_doubt && (!p_base_preview)))
                {
                    return "clarify:undecided";
                }
            }
            if ((p_base_preview && (!Hit(59, gate, text)) && (!Hit(75, gate, text))))
            {
                if ((p_deny && p_command && (!Hit(22, gate, text))))
                {
                    return "none:reported";
                }
                if ((p_comment && p_many_items && (Hit(9, gate, text) || Hit(57, gate, text)) && (!Hit(11, gate, text)) && (!Hit(60, gate, text)) && (!Hit(12, gate, text))))
                {
                    return "none:observation";
                }
            }
            if (((!p_base_preview) && (!p_blocked) && p_has_verb && p_has_item && p_remark && (!Hit(32, gate, text)) && (!Hit(79, gate, text)) && (!Hit(69, gate, text)) && (!Hit(41, gate, text)) && (!Hit(40, gate, text)) && (!Hit(6, gate, text)) && (!Hit(111, gate, text)) && (!Hit(15, gate, text)) && (!Hit(16, gate, text)) && (!Hit(17, gate, text)) && (!Hit(18, gate, text)) && (!Hit(21, gate, text))))
            {
                if (p_command)
                {
                    return "last";
                }
                if ((p_predicate && (!p_many_items)))
                {
                    return "single";
                }
            }
            return "";
        }

        static string Veto(string text, byte[] gate, bool p_has_verb, bool p_has_item, bool p_many_items, bool p_offer)
        {
            if ((!p_many_items))
            {
                if ((p_has_verb && (!p_has_item) && Hit(143, gate, text) && (!Hit(57, gate, text))))
                {
                    return "clarify:unresolved_reference";
                }
                if (((Hit(141, gate, text) || Hit(142, gate, text)) && (!Hit(135, gate, text))))
                {
                    return "clarify:unresolved_reference";
                }
            }
            if ((Hit(59, gate, text) || Hit(75, gate, text)))
            {
                return "";
            }
            if ((p_has_verb && (!Hit(22, gate, text))))
            {
                if ((Hit(136, gate, text) || Hit(137, gate, text)))
                {
                    return "none:reported";
                }
                if ((Hit(138, gate, text) && (!Hit(34, gate, text)) && (!Hit(52, gate, text))))
                {
                    return "cancel:withdrawn";
                }
            }
            if ((p_many_items && (p_has_verb || p_offer)))
            {
                if (Hit(139, gate, text))
                {
                    return "clarify:undecided";
                }
                if (Hit(140, gate, text))
                {
                    return "none:observation";
                }
            }
            return "";
        }

        static string Axis(string text, byte[] gate)
        {
            if (Hit(106, gate, text))
            {
                if ((Hit(107, gate, text) && (!Hit(108, gate, text))))
                {
                    return "left";
                }
                if ((Hit(108, gate, text) && (!Hit(107, gate, text))))
                {
                    return "right";
                }
            }
            if ((Hit(92, gate, text) && (!Hit(93, gate, text))))
            {
                return "left";
            }
            if ((Hit(93, gate, text) && (!Hit(92, gate, text))))
            {
                return "right";
            }
            if ((Hit(27, gate, text) && (!Hit(18, gate, text))))
            {
                return "player_near";
            }
            if ((Hit(28, gate, text) && (!Hit(18, gate, text))))
            {
                return "actor_near";
            }
            var p_left = Hit(15, gate, text);
            var p_right = Hit(16, gate, text);
            var p_near = Hit(17, gate, text);
            var p_far = Hit(18, gate, text);
            var p_sight = Hit(21, gate, text);
            if ((p_near && p_far))
            {
                if ((Hit(46, gate, text) && (!Hit(47, gate, text))))
                {
                    p_near = (!p_far);
                }
                if ((Hit(47, gate, text) && (!Hit(46, gate, text))))
                {
                    p_far = (!p_near);
                }
            }
            if ((p_left && p_right && (!p_sight) && (!p_near) && (!p_far)))
            {
                if ((Hit(70, gate, text) && (!Hit(71, gate, text))))
                {
                    if (Hit(72, gate, text))
                    {
                        return "right";
                    }
                    return "left";
                }
                if ((Hit(71, gate, text) && (!Hit(70, gate, text))))
                {
                    if (Hit(72, gate, text))
                    {
                        return "left";
                    }
                    return "right";
                }
            }
            if (((p_left && p_right) || (p_near && p_far) || (p_sight && (p_left || p_right || p_near || p_far))))
            {
                return "conflict";
            }
            if (p_left)
            {
                return "left";
            }
            if (p_right)
            {
                return "right";
            }
            if (p_sight)
            {
                return "gaze";
            }
            if ((p_near || p_far))
            {
                var p_player = Hit(19, gate, text);
                var p_actor = Hit(20, gate, text);
                if ((p_player && p_actor))
                {
                    return "conflict";
                }
                if (p_player)
                {
                    if (p_far)
                    {
                        return "player_far";
                    }
                    return "player_near";
                }
                if (p_far)
                {
                    return "actor_far";
                }
                return "actor_near";
            }
            return "name";
        }

        static readonly Regex Parts = new Regex("[^,;.!?…—]+", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));

        static string Policy(string text, byte[] gate, bool hasVerb, bool hasItem, bool manyVerbs, bool manyItems, bool offer)
        {
            var pick = Joined(text, gate, hasVerb, hasItem, manyVerbs, manyItems, offer);
            if (pick.Contains(":")) return pick;
            var refusal = Veto(text, gate, hasVerb, hasItem, manyItems, offer);
            return refusal.Length == 0 ? pick : refusal;
        }

        static string Joined(string text, byte[] gate, bool hasVerb, bool hasItem, bool manyVerbs, bool manyItems, bool offer)
        {
            var pick = Whole(text, gate, hasVerb, hasItem, manyVerbs, manyItems, offer);
            if (pick.StartsWith("cancel:", StringComparison.Ordinal)) return pick;
            if (offer && !hasVerb && !hasItem && Echo(text, gate) && pick.Contains(":"))
            {
                for (int k = 2; k <= 4 && k * 2 <= text.Length; k++)
                    if ((k * 2 == text.Length || ",.!;".IndexOf(text[k * 2]) >= 0) &&
                        string.CompareOrdinal(text, 0, text, k, k) == 0)
                        return "cancel:withdrawn";
            }
            var parts = Parts.Matches(text);
            if (parts.Count < 2 || parts.Count > 7) return pick;
            bool veto = false, choice = false, doubt = false, command = false, predicate = false;
            bool blocked = false, remark = false, comment = false, deny = false, seen = false;
            foreach (Match span in parts)
            {
                var part = span.Value.Trim();
                if (part.Length == 0) continue;
                int v = 0, n = 0;
                foreach (var c in part)
                {
                    if (c == Verb) v++;
                    if (c == Noun) n++;
                }
                var local = Candidates(part);
                var plan = Whole(part, local, v > 0, n > 0, v > 1, n > 1, offer);
                var role = Boundary(part, local, v > 0, n > 0, n > 1, plan.StartsWith("cancel:", StringComparison.Ordinal), !plan.Contains(":"));
                if (v > 0 || n > 0)
                {
                    blocked |= command || predicate;
                    veto = comment = choice = doubt = false;
                }
                veto |= role == "veto" || (role == "soft_stop" && (hasVerb || !hasItem));
                deny |= !seen && role == "source";
                seen |= v > 0 || n > 0;
                comment |= role == "comment";
                choice |= role == "choice";
                doubt |= role == "doubt";
                command |= role == "command";
                predicate |= role == "predicate";
                blocked |= role == "source" || role == "blocked";
                remark |= !command && !predicate && (role == "remark" || role == "comment");
            }
            var answer = Scoped(text, gate, hasVerb, hasItem, manyItems, offer, veto, choice, doubt, command, predicate,
                blocked, remark, comment, deny, !pick.Contains(":"));
            return answer.Length == 0 ? pick : answer;
        }
        // END command_grammar.py

        public CommandLanguage(IDictionary<string, string[]> verbs, string[] addresses = null)
            : this(verbs, false, addresses) { }

        /// <summary>
        /// With strictReference, resolve the referent over all supplied observations first.
        /// If that item lacks the requested verb, ask again instead of choosing a substitute.
        /// </summary>
        public CommandLanguage(IDictionary<string, string[]> verbs, bool strictReference, string[] addresses = null)
        {
            this.strictReference = strictReference;
            if (verbs == null || verbs.Count < 1 || verbs.Count > 128 || addresses?.Length > 16)
                throw new ArgumentException("Expected 1 to 128 actions and up to 16 addresses.");
            foreach (var pair in verbs)
            {
                Rules.Identifier(pair.Key, 64, nameof(verbs));
                if (pair.Value == null || pair.Value.Length < 1 || pair.Value.Length > 64)
                    throw new ArgumentException("Expected 1 to 64 aliases per action.");
                actions.Add(pair.Key);
                foreach (string name in pair.Value) Register(name, Verb, pair.Key);
            }
            foreach (string name in addresses ?? Array.Empty<string>()) Register(name, Address, "");
        }

        void Register(string alias, char kind, string id)
        {
            if (!Rules.PlainLine(alias, 64) || Reserved(alias) || alias.Trim() != alias)
                throw new ArgumentException("Expected a short literal alias.");
            vocabulary.Add((Normalize(alias), kind, id));
        }

        static bool Reserved(string s) =>
            s.IndexOf(Verb) >= 0 || s.IndexOf(Noun) >= 0 || s.IndexOf(Address) >= 0 || s.IndexOf('\ue003') >= 0;

        const string SeparatorSpaces = "\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000";

        internal static string Normalize(string s)
        {
            // Preserve one word boundary. The caller validates the original UTF-16 line.
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if (c >= '\u00a0' && c <= '\u3000' && SeparatorSpaces.IndexOf(c) >= 0)
                    s = s.Replace(c, ' ');
            }
            var value = s.Trim().ToLowerInvariant().Replace('’', '\'').Replace('‘', '\'')
                .Replace('，', ',').Replace('、', ',').Replace('。', '.').Replace('！', '!')
                .Replace('？', '?').Replace('；', ';').Replace('：', ':');
            while (value.Contains("  ")) value = value.Replace("  ", " ");
            return value;
        }

        static bool Word(char c) => (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_';

        sealed class Span
        {
            internal int Width, Offset;
            internal string Term;
            internal char Kind;
            internal readonly HashSet<string> Keys = new HashSet<string>(StringComparer.Ordinal);
        }

        // A short noun can be shared with an object which has vanished. Bind any
        // local descriptors to a contiguous, currently public name. Do not use
        // a hidden catalog or send a failed binding for a second guess.
        static bool Bind(string line, Span noun, IReadOnlyList<ObservedItem> items, bool strict, bool spatial)
        {
            if (Unfinished.IsMatch(line)) return false;
            // Never narrow a real tie to a single target. The review path still sees all live options.
            if (noun.Keys.Count != 1) return true;
            int at = noun.Offset;
            if (at < 0) return true;
            const string stops = ",.;:?!…—\ue000\ue002";
            int a = at, b = at + 1;
            while (a > 0 && stops.IndexOf(line[a - 1]) < 0) a--;
            while (b < line.Length && stops.IndexOf(line[b]) < 0) b++;
            string left = Opening.Replace(line.Substring(a, at - a).Trim(), "").Trim();
            string right = line.Substring(at + 1, b - at - 1).Trim();
            if (spatial) left = Spatial.Replace(left, "").Trim();
            if (!Locator.IsMatch(right) || spatial && AxisTail.IsMatch(right)) right = "";
            else right = Closing.Replace(right, "").Trim();
            if (left.Length == 0 && right.Length == 0) return true;
            string key = noun.Term;
            if (left.Length != 0) key = left + (Word(left[left.Length - 1]) && Word(key[0]) ? " " : "") + key;
            if (right.Length != 0) key += (Word(right[0]) && Word(key[key.Length - 1]) ? " " : "") + right;
            key = key.Replace("的", "");
            foreach (var item in items)
            {
                if (!noun.Keys.Contains(item.Id)) continue;
                var label = Normalize(item.Label);
                if (!strict && (label == noun.Term || !ContainsWhole(label, noun.Term))) return true;
                return ContainsWhole(label.Replace("的", ""), key) ||
                    item.Names.Any(alias => ContainsWhole(Normalize(alias).Replace("的", ""), key));
            }
            return false;
        }

        static bool ContainsWhole(string label, string key)
        {
            if (key.Length == 0) return false;
            for (int p = 0; (p = label.IndexOf(key, p, StringComparison.Ordinal)) >= 0; p++)
            {
                int end = p + key.Length;
                if ((p == 0 || !Word(label[p - 1]) || !Word(key[0])) &&
                    (end == label.Length || !Word(label[end]) || !Word(key[key.Length - 1]))) return true;
            }
            return false;
        }

        // C# masks ulong shift counts to 6 bits. A collision triggers
        // the ordinary ordinal search. Never retain a line or its bits.
        internal static ulong InitialPairs(string text)
        {
            ulong bits = 0;
            for (int i = 1; i < text.Length; ++i)
                bits |= 1UL << (text[i-1]*43 + text[i]);
            return bits;
        }

        internal static bool CandidatePair(ulong bits, string word) =>
            word.Length < 2 || (bits & (1UL << (word[0]*43 + word[1]))) != 0;

        // At each start offset keep only the longest alias and all IDs sharing it.
        // A role collision is ambiguous, never resolved by declaration order.
        static void Mark(string text, Span[] hits, string alias, char kind, string key)
        {
            int start = 0;
            while ((start = text.IndexOf(alias, start, StringComparison.Ordinal)) >= 0)
            {
                int end = start + alias.Length;
                if ((start == 0 || !Word(text[start - 1]) || !Word(text[start])) &&
                    (end == text.Length || !Word(text[end - 1]) || !Word(text[end])))
                {
                    var hit = hits[start];
                    if (hit == null || hit.Width < alias.Length)
                        hits[start] = hit = new Span { Kind = kind, Width = alias.Length, Term = alias };
                    if (hit.Width == alias.Length)
                    {
                        if (hit.Kind != kind) hit.Kind = '\0';
                        hit.Keys.Add(key);
                    }
                }
                start++;
            }
        }

        static (string, string, string, string) End(string route, string reason) =>
            (route, "", "", reason);

        /// <summary>
        /// Optionally supply the action from the host's last question. Actor
        /// distance is the default for unqualified near and far. Ties abstain.
        /// </summary>
        public (string Route, string Verb, string TargetId, string Reason) Resolve(
            string input, TurnContext context, string offeredVerb = "") =>
            Resolve(input, context, offeredVerb, null);

        // The optional map never includes a noun excluded by the player or an unsupported verb.
        internal (string Route, string Verb, string TargetId, string Reason) Resolve(
            string input, TurnContext context, string offeredVerb, Dictionary<string, string> scope)
        {
            if (context == null || !Rules.PlainLine(input, 256) || Reserved(input) ||
                (offeredVerb != "" && !actions.Contains(offeredVerb)))
                return End("none", "invalid");
            string text = Normalize(input);
            try
            {
                if (IsLiteralStop(text)) return End("cancel", "withdrawn");
            }
            catch (RegexMatchTimeoutException) { return End("none", "timeout"); }
            var hits = new Span[text.Length];
            ulong pairs = InitialPairs(text);
            foreach (var entry in vocabulary)
                if (CandidatePair(pairs, entry.Alias)) Mark(text, hits, entry.Alias, entry.Kind, entry.Id);
            foreach (var item in context.Items)
            {
                foreach (string term in item.LiteralNames)
                    if (CandidatePair(pairs, term)) Mark(text, hits, term, Noun, item.Id);
            }
            var verbs = new List<Span>();
            var names = new List<Span>();
            var masked = new StringBuilder(text.Length);
            for (int pos = 0; pos < text.Length;)
            {
                Span match = hits[pos];
                if (match == null) { masked.Append(text[pos++]); continue; }
                if (match.Kind == '\0') return End("clarify", "alias_collision");
                if (match.Kind == Verb && (verbs.Count == 0 ||
                    !verbs[verbs.Count - 1].Keys.SetEquals(match.Keys))) verbs.Add(match);
                if (match.Kind == Noun && (names.Count == 0 || !names[names.Count - 1].Keys.SetEquals(match.Keys)))
                    names.Add(match);
                else if (match.Kind == Noun) names[names.Count - 1] = match;
                match.Offset = masked.Length;
                masked.Append(match.Kind);
                pos += match.Width;
            }
            string line = masked.ToString();
            string plan = offeredVerb != "" && verbs.Count == 0 && names.Count <= 1 ? KnownShape(line) : "";
            string pick, axis;
            int ordinal;
            try
            {
                if (plan != "" && (plan == "name") == (names.Count == 1))
                {
                    pick = "single";
                    axis = plan;
                    ordinal = 0;
                }
                else
                {
                    byte[] gate = Candidates(line);
                    // A corrected request can refer back to the abandoned noun
                    // ("A, make that B, I already have A"). A repeated verb can
                    // instead restate the final choice. Collapse only equal IDs.
                    if (names.Count == 3 && names[0].Keys.SetEquals(names[2].Keys) && OldTarget(line, gate))
                        names.RemoveAt(2);
                    if (verbs.Count == 3 && verbs[0].Keys.SetEquals(verbs[2].Keys) && RepeatedVerb(line, gate))
                        verbs.RemoveRange(0, 2);
                    // "Of the boxes, the small one, not the large one."
                    // The opening group is a restriction, not a third choice.
                    if (names.Count >= 2 && names.Count <= 3 && names[0].Keys.Count > 1 && Topic(line, gate) &&
                        names.Skip(1).All(n => names[0].Keys.IsProperSupersetOf(n.Keys)))
                        names.RemoveAt(0);
                    pick = Policy(line, gate, verbs.Count > 0, names.Count > 0, verbs.Count > 1, names.Count > 1, offeredVerb != "");
                    int cut = pick.IndexOf(':');
                    if (cut >= 0) return End(pick.Substring(0, cut), pick.Substring(cut + 1));
                    axis = Axis(line, gate);
                    if (axis == "conflict" || verbs.Count > 2 || names.Count > 2)
                        return End("clarify", "conflicting");
                    ordinal = Ordinal(line, gate);
                }
                if (ordinal == 0 && (names.Count == 1 || names.Count == 2 && pick == "last") && pick != "exclude" &&
                    !Bind(line, names[names.Count - 1], context.Items, strictReference, axis != "name")) return End("clarify", "unresolved_modifier");
            }
            catch (RegexMatchTimeoutException) { return End("none", "timeout"); }
            if (ordinal < 0 || ordinal != 0 && (axis == "name" || axis == "gaze"))
                return End("clarify", "unresolved_order");
            bool last = pick == "last", exclude = pick == "exclude";
            string verb = offeredVerb;
            if (verbs.Count > 0)
            {
                var op = verbs[last ? verbs.Count - 1 : 0];
                if (op.Keys.Count != 1) return End("clarify", "verb_collision");
                verb = op.Keys.First();
            }
            if (verb == "") return End("none", "no_action");
            Span name = names.Count == 0 ? null : names[last ? names.Count - 1 : 0];
            if (name == null && axis == "name")
            {
                if (scope != null)
                    foreach (var item in context.Items)
                        if (item.Verbs.Contains(verb)) scope[item.Id] = verb;
                return End("clarify", "no_target");
            }

            // Compute the first two scores in one pass. Missing reference data
            // must not silently change the origin or remove a competitor.
            string target = "";
            bool capabilities = !strictReference && (name == null || exclude ||
                line.Contains("you can " + Verb) || line.Contains("能" + Verb + "的") ||
                line.Contains("可以" + Verb + "的"));
            bool available = false;
            double best = double.PositiveInfinity, next = best;
            // The common unnumbered request keeps the allocation-free two-minimum path.
            List<(double cost, string id, bool allowed)> ordered = ordinal == 0 ? null :
                new List<(double, string, bool)>(context.Items.Count);
            foreach (var item in context.Items)
            {
                if (name != null && name.Keys.Contains(item.Id) == exclude) continue;
                bool supports = item.Verbs.Contains(verb);
                if (scope != null && supports && ordinal == 0) scope[item.Id] = verb;
                if (capabilities && !supports) continue;
                double cost = 0;
                switch (axis)
                {
                    case "left": case "right":
                        if (!context.Horizontal.TryGetValue(item.Id, out float x)) return End("clarify", "missing_axis");
                        cost = axis == "right" ? -x : x;
                        break;
                    case "player_near": case "player_far":
                        if (!context.PlayerDistances.TryGetValue(item.Id, out float d)) return End("clarify", "missing_axis");
                        cost = axis == "player_far" ? -d : d;
                        break;
                    case "actor_near": case "actor_far":
                        cost = axis == "actor_far" ? -item.Distance : item.Distance;
                        break;
                    case "gaze": cost = -item.Alignment; break;
                }
                if (ordered != null) { ordered.Add((cost, item.Id, supports)); continue; }
                if (cost < best) { next = best; best = cost; target = item.Id; available = supports; }
                else if (cost < next) next = cost;
            }
            if (ordered != null)
            {
                if (ordered.Count < ordinal) return End("clarify", "unresolved_order");
                ordered.Sort((a, b) => a.cost.CompareTo(b.cost));
                var choice = ordered[ordinal - 1];
                // Neither neighbor may be tied. Never choose by enumeration order.
                if ((ordinal > 1 && choice.cost - ordered[ordinal - 2].cost <= 0.001) ||
                    (ordinal < ordered.Count && ordered[ordinal].cost - choice.cost <= 0.001))
                    return End("clarify", "ambiguous_order");
                if (!choice.allowed) return End("clarify", "unavailable");
                if (scope != null) scope[choice.id] = verb;
                return ("preview", verb, choice.id, "ordinal");
            }
            if (!available) return End("clarify", "unavailable");
            if (axis == "gaze" ? (best > -0.9f || next - best <= 0.00100012) : next - best <= 0.001)
                return End("clarify", "ambiguous");
            return ("preview", verb, target, exclude ? "exclude" : axis);
        }
    }
}
