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
        static readonly Regex[] Patterns =
        {
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:please|hey)[, ]+)?(?:stop|stop it|cancel|abort|hold on|never mind|nevermind|pause|halt|freeze|wait|stop now|undo|cancel that|forget it|no thanks|hold it|nope|not now|nvm|停|停止|停一下|停下|停手|取消|撤回|撤销|等会|等等|等一下|算了|不要了|不必了|不用了|先别|算啦|住手|打住|别动|别碰|先别动|都别动|先停)[ ,.!]*(?:please|吧|啦|了|啊)?[ ,.!]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // halt
            new Regex("[\"“”‘’「」『』]|(?:^| )'[^']{1,120}'(?:$|[ ,.!?])|假设|假如|万一|如果|要是|倘若|比方|譬如|比如|据说|据称|听说|听到|听见|有人说|人家说|上次|上回|之前|昨天|昨晚|上周|早先|曾经|刚才.{0,9}(?:说|问|喊|让|叫)|(?:他|她|它|有人|别人|他们|旁人|\ue002|队长|队友|同伴|同桌).{0,6}(?:说|问|要我|让我|想让我|想\ue000|叫我|喊|提到|老是|建议|要求|负责)|写着|写了|记得|台词|复述|口令|指令|命令|举例|模仿|开玩笑|测试一下|照着念|转述|这句|这话|能说|我说过|我说的|我在想|我还以为|有人在|负责\ue000|等到|明天|后天|下次|回头再|以后|稍后|待会|过会|之后再|一会[儿再]|晚点|过一阵|还没到|等.{1,10}再|(?<![a-z])(?:if|unless|suppose|supposing|imagine|hypothetical(?:ly)?|in case|would happen|pretend|remember|recall|probably|used to|once upon|last (?:time|night|week)|yesterday|earlier|before|ago|tomorrow|tonight|later|eventually|someday|next (?:time|week)|after(?! all)|when(?! you (?:get a|have a|can))|once we|as soon as|in a (?:minute|while)|said|says?|asked|asking|told|shouted|yelled|wrote|written|heard|saw|reckons?|requested|suggests?|suggested|quote|repeat|read(?:s)?|example|tutorial|command|instructions?|orders|word(?:s|ing)?|phrase|line|means(?! to)|text|joking|kidding|story|(?:he|she|they|\ue002) (?:will|wants?|can|could|should|might|would|had|did|is|was)|i (?:did|was|might|could|should|usually|think(?! i(?:'ll| will) (?:go|take|pick|choose))|wonder|guess|will(?! take| choose| go with))|i'll(?! (?:take|choose|go (?:with|for)))|you (?:were|had|did|used to)|we (?:can|could|should|might|will|would|had|did|used))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // report
            new Regex("请问.{0,16}有人|为什么|为啥|干吗要|哪[个里儿些家种]|哪一|\ue000过.{0,12}没|哪边|什么|啥|谁|几[点时个]|怎么|怎样|如何|哪里|能不能告诉|问一下|问问|听懂|解释|意思|翻译|知道|是[谁否]|[吗么]来着|有没有|会不会.{0,10}(?:出|有|不|坏|响|变)|(?:\ue000|\ue001).{0,6}(?:了吗|过吗|过没|了没|完没|了吧|好了吗|好没|没有|行不通|会怎样|需[要不]|多久|多少|代价|步骤|声音|真好|很漂亮)|(?<![a-z])(?:who|whose|what|which|where|why|how|whether|did|does|do i|do we|is (?:it|that|the|this|there|\ue001|\ue000)|are (?:we|they|there)|has|have you|was|were|can (?:i|we)|could (?:i|we)|should (?:i|we)|will (?:it|there|the|\ue001)|would (?:it|that)|tell me|explain|translate|do you (?:know|think|remember)|worth|already|finished)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // inquiry
            new Regex("(?:能不能|可以|能|方便|麻烦|帮|请|拜托|劳驾|行[吗不]|好[吗不]|给我|来一下|一下|试试|试一下|吧|呗|需要你|要你|就[选要用它]|我[要选]).{0,56}(?:\ue000|\ue001)|(?:\ue000|\ue001).{0,42}(?:可以[吗么不]|行[吗么不]|好吗|成吗|一下|吧|呗)|(?<![a-z])(?:could i get you to|can i get you to|would you mind|would you please|could you|can you|will you|please|could we have you|i need you to|i want you to|do me a favor|go ahead|for me|i(?:'d| would) like|i(?:'ll| will) (?:go with|take|choose))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // polite
            new Regex("请问.{0,16}有人|怎么|谁|哪里|哪儿|为啥|为什么|什么|啥|多久|哪种|多少|几时|哪[个一]|有没有|解释|告诉我|知道|意思|已经|好像|以前|之后|经常|总是|刚[刚才]|完成了|结束了|过了|了啊|了呀|我在|我去|我来\ue000|我自己\ue000|我已经|没法|总算|(?<![a-z])(?:why|who|how|what|where|which|when|did|does|have you|shall i|should i|tell me|explain|thought|wonder|knows?|do you (?:know|think|remember)|already|yesterday|actually happened|the fact that|is (?:it|there)|i also|i just|i (?:always|often)|i have|i've)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // no_request
            new Regex("喜欢.{0,10}\ue001|讨厌.{0,10}\ue001|(?:\ue001|\ue000).{0,10}(?:在(?:隔壁|旁边的|屋里|外面|这里吗|里面)|颜色|颜色真|很[好漂亮像大难]|[像挺真太真好][好漂亮贵远近有大]|令人|感觉|价钱|有点|好看|不赖|让我想|跟.{0,6}一样|了呢)|(?<![a-z])(?:the (?:first |last |second )?\ue000 of|(?:own|kept|owns|bought|sold|found|saw|lost|broke|gave|admire|missing)|looks?|seems?|smells?|sounds?(?! (?:good|great|fine|okay|perfect))|feels?|reminds?|belongs?|used to be|was|were|is my|is so|is a|is the|isn't|aren't|my favou?rite|too bad|love|like the (?:way|look|sound))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // descriptive
            new Regex("算[了啦咯吧]|先放[一下]|先搁|撤了|撤单|搁置|先缓|先打住|不办|先放放|不继续|不做了|作罢|作废|取消|取消掉|撤回|撤销|撤掉|先撤|收回|反悔|改主意|停[一下下来手住止着了吧]|(?:^|[ ,.!])停(?:$|[ ,.!])|等[等下会一]|稍等|打住|打断|中止|终止|放弃|别动|别碰|别管|别弄|别做|别干|别去|别忙|别急|别继续|住手|缓缓|缓一缓|先放着|不用了|不必|没必要|不要了|不干了|先不|暂时不|不需要|不弄|不搞|不麻烦|不玩|不要再|回去吧|回来吧|不作数|不算数?|当我没|当没说|我[自一]己来|我来吧|原样|都不|都别|不选|还是别|先这样|保持现状|(?<![a-z])(?:stop|cancel|abort|freeze|pause|halt|undo|withdraw|retract|disregard|stand down|pull back|back off|back out|forget (?:it|that|this|about it|the whole)|call (?:that|it|this) off|call off|scratch (?:it|that|this)|never ?mind|nvm|nope|no thanks|no thank you|nah|neither|nothing|changed my mind|on hold|hold (?:on|up|off|it|that|everything)|wait(?: a (?:sec|second|moment))?|drop (?:it|that|this|the whole thing)|let it be|hands off|leave it be|forget the whole thing|cancel my|skip(?: it| that| this)?|leave (?:it|that|them|those|everything)|as (?:it is|is|you were)|take (?:it|that|this) back|no need|myself|not (?:now|yet|anymore|today)|off the list|i'm good|i'm fine|not interested|cut it out|false alarm|stay put)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // stop
            new Regex("别|不要|不准|不用|不必|不许|不想|不需要|(?<!能)不能|别再|莫要|勿|不\ue000|不可以|千万别|免了|还不|先别|别再|(?<![a-z])(?:no|not|never|don't|dont|do not|won't|can't|cannot|wouldn't|shouldn't|anything but|except|leave|without|avoid|rather than|instead of)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // negative
            new Regex("^(?:别当真|别往下|等一等.{0,8}(?:别|先不)|刚才.{0,8}(?:无效|作废|别理|取消|撤回|撤了|当我没|当没说)|(?:不|别)要?执行|(?:you know what[, .]*|on second thought[, .]*)(?:forget|leave|stop|hold on|drop|never ?mind|cancel)|undo what i|i take (?:it|that) back|let's not|cancel my last)|^(?:撤[回销]|取消|撤掉|作废|打住|停手|停下|别再|别执行|忘了|收回|别理|忽略|算了|先别).{0,18}(?:刚才|前面|上一个|命令|口令|指令|请求|我说)|^(?:please )?(?:cancel|forget|never mind|ignore|abort|stop|disregard|retract|scratch|drop|undo|withdraw) (?:my |that |the |this )?(?:last |previous |earlier |old )?(?:request|command|instruction|words|order|thing|what i (?:just )?said)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // revoke
            new Regex("(?:\ue001|\ue000).{0,26}(?:不对|错了|说错|改成|换成|改为|改要|改选|改用|重新|换[个一下]|其实|还[是得]|等等|算了[ ,]|应该是|我[是想]说|我要的是|我说的是|我的意思|不[, .]|[, ]不[, .]|[，,]要|[, ]是|[, ]就|才对|不如|[ ,]选|[ ,]换|[ ,]改).{0,28}(?:\ue001|\ue000)|(?:\ue001|\ue000).{0,32}(?<![a-z])(?:no[, ]|nope|wait|i (?:meant|mean)|sorry|make (?:it|that)|actually|hold on|on second thought|change (?:that|it|of)|switch (?:that|it|to)|rather go|correction|cancel that|scratch (?:it|that)|wrong one|i take that back|but (?:do|please|go)|i[' ]d rather|or rather|then again|i changed my mind)\\b.{0,32}(?:\ue001|\ue000)|\ue001.{0,36}\ue001.{0,12}(?:才对|好了|instead\\b|rather\\b|is what i meant)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // repair
            new Regex("(?:不是|别[用选拿要]?|不选|不要|排除|不用|不[要是]|除了?|先不|不用管|放过|跳过|忽略).{0,12}\ue001.{0,25}\ue001|(?<![a-z])(?:not|don't|dont|do not|skip|anything but|except|instead of|rather than|forget|avoid|leave|ignore|no)\\b.{0,26}\ue001.{0,28}\ue001|\ue001.{0,10}(?:算了|不要|别动|不对|不用|错了|免了|先放|先不|不行).{0,18}\ue001", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // prefer_last
            new Regex("\ue001.{0,18}(?:不是|而非|别[用选拿要]?|不要|不用|不[是选]|排除|除了?|放过|忽略|不包括).{0,14}\ue001|\ue001.{0,28}(?<![a-z])(?:not|don't|dont|do not|skip|except|instead of|rather than|forget|avoid|leave|ignore|but not|anything but)\\b.{0,30}\ue001", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // prefer_first
            new Regex("(?:不是|排除|除了|不要选|别选|不选|不要用|别用|不[是要]).{0,10}\ue001.{0,22}(?:另|那|其[余他]|换|其他|随便)|除了?\ue001(?:以外|之外|外)|(?:换|另|选|来|要|用).{0,14}(?:不是|非|排除)\ue001|(?<![a-z])(?:anything but|except|other than|excluding|not (?:the )?\ue001.{0,12}(?:the )?other|(?:the )?other.{0,18}not (?:the )?\ue001)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // exclude
            new Regex("或者|还是.{0,6}[呢?]|二选一|都行|随[便意]|随你|任意|两[个只件台边]|(?<![我咱你他她它们])俩|全部|统统|一起|分别|都\ue000|每一?[个只件台]|挨个|(?<![a-z])(?:or|both|either|any|each|whichever|whatever|all|every|everything|anything|something|some|random|other one|one of (?:them|these|those)|pick one|anyone)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // many
            new Regex("不确定|没想好|还没决定|我也不知道|我不知[道得]选|也许|说不定|弄不清|纠结|没搞清|选不出|(?<![a-z])(?:not sure|can't decide|haven't decided|i don't know|dunno|maybe|perhaps|possibly|not certain|not decided|unsure)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // uncertain
            new Regex("左[边側侧面手方端首起]|靠左|偏左|最左|左的|左[头前后]|(?<![a-z])(?:left(?:most| hand| side)?|furthest left|far left)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // left
            new Regex("右[边側侧面手方端首起]|靠右|偏右|最右|右的|右[头前后]|(?<![a-z])(?<!all )(?<!you're )(?<!that's )(?<!quite )(?<!, )(?:right(?:most| hand| side)?(?! (?:now|away|here|there|out|back|next|by|beside|in|over|under|at))|far right)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // right
            new Regex("近|最靠|靠着|挨[着我你]|紧挨|旁[边側侧]|边上|身[边旁前]|手[边旁头]|这[边头侧]|你那[边头侧]|跟前|眼前|脚边|手边|不用走|顺手|(?<![a-z])(?:nearest|nearer|near|close(?:r|st)?|nearby|next to|beside|right by|by (?:me|you|\ue002)|(?:your|my) (?:end|side|feet|hand)|at hand|easiest|least (?:walking|steps|effort)|this side|over here|by (?:my|your))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // close
            new Regex("远|那头尽头|(?<![a-z])(?:far(?:ther|thest)?|furthest|further|most distant|more distant|other end|longest walk)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // far
            new Regex("(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在)我|我(?:的)?(?:身|旁|面前|手|跟前|脚|这里|这儿|头|这|左|右|近|远|眼前|的位置|站)|(?:离|距).?玩家|这[边头侧]|(?<![a-z])(?:to me|from me|by me|near me|nearest me|closer me|beside me|on me|my (?:side|end|feet|spot|position|hand|left|right)|where i|this side|over here|(?:to|from|near|by|next to|beside) (?:the )?player)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // player
            new Regex("(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在)(?:你|您|\ue002)|(?:你|您|\ue002)(?:的)?(?:身|旁|面前|手|跟前|脚|那里|那儿|那|左|右|近|远|眼前|的位置|站)|(?<![a-z])(?:to|from|by|near|nearest|beside|closest|for|on|me and) (?:you\\b|\ue002)|(?<![a-z])(?:your (?:side|end|feet|spot|position|hand|left|right)|where you|\ue002's (?:side|end|feet|position))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // actor
            new Regex("我(?:正|在|正[在盯])?(?:看着|盯着|对着|指着)|我视线|(?<![a-z])i(?:'m| am) (?:looking|staring|pointing) at\\b|(?:你|我|就|在|那个|正|[瞄指]着|对着).{0,4}(?:准星[里中内上]|正对着|对准的|瞄准的|瞄着的|视线中|盯着的|看着的)|(?<![a-z])(?:under|in|on|at) (?:the |your |my )?(?:crosshair|sights|reticle|cursor|centre of the screen)|(?:i am|i'm|you're|you are|we're|i'm currently|you're currently) (?:looking|aiming|pointing|staring) at\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // looking
            new Regex("^when you (?:get a chance|have a moment|can)[, ]+(?:\ue002[, ]*)?(?:please )?\ue000", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // polite_when
            new Regex("之前|曾经|刚[刚才]|昨[天晚]|我记得|以前|上回|上次|once upon|used to|last time", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // history
            new Regex("(?:whichever|which one).{0,30}(?:nearest|closest|furthest|farthest|leftmost|rightmost)|哪.{0,8}最[近远]|最[近远].{0,10}就哪", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // whichever_near
            new Regex("(?:[你我]|\ue002)离哪.{0,9}最[近远].{0,8}就哪|哪.{0,10}最[近远].{0,8}就.{0,5}哪|(?:to|from|near|by) where (?:you|i)(?:'re|'m| are| am| stand)|when you get a chance", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // relative_query
            new Regex("(?:算[了啦]|免了|不要了|不用了)[, .]*(?:就|还是|改|选|挑|要|来|换|先|拿).{0,6}\ue001", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // resume
            new Regex("(?:to|by|near|beside) me[, ]+not (?:to |by )?you|不.{0,7}你.{0,7}近.{0,10}我.{0,4}近|not .{0,15}(?:by|near|to) you.{0,24}(?:by|near|to) me", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // near_me_not_you
            new Regex("(?:to|by|near|beside) you[, ]+not (?:to |by )?me|不.{0,7}我.{0,7}近.{0,10}你.{0,4}近|not .{0,15}(?:by|near|to) me.{0,24}(?:by|near|to) you", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // near_you_not_me
            new Regex("看[见到].{0,10}(?:\ue000|\ue001)|附近有|还?在(?:这个|那个)?(?:旁边|那边|这边|外面|里面)[啊呀呢吧吗]?|^(?:i|we|they|he|she) (?:met|put|bought|remember|left|saw|got|think(?! i(?:'ll| will))|know)|(?<![a-z])(?:that's right|that is right|right about|right answer|right thing|is (?:heavy|broken|empty|full|here|there|mine|yours)|used|took|yesterday|was|were|months? ago|last year|went|failed|has been|keeps|old one is)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // background
            new Regex("^(?:no|don't|do not|not that|don't (?:touch|do) (?:that|it)(?: after all)?|let's not|not either|不|不了|不行|不要|别|不用|算啦|不必)[ ,.!]*$", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // bare_no
            new Regex("(?:\ue001|\ue000).{0,64}(?:算了|停下|停手|停一下|撤回|取消|别动|别弄|不做了|作废|别[再去]|不用了|还是别|就这样|不要了|当我没说|(?<![a-z])(?:stop|wait|cancel|forget it|no thanks|never ?mind|hold on|scratch that|drop it|don't do it|not now|stand down|changed my mind|leave it))(?:[ ,.!]*(?:please|thanks|for now|谢谢|了|吧|啊))?[ ,.!]*$|(?:别|不用|不要).{0,14}\ue001.{0,10}(?:别|不用|不要).{0,14}\ue001|(?:don't|do not|never).{0,24}\ue001.{0,20}(?:don't|do not|never).{0,24}\ue001", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // terminal
            new Regex("^.{0,12}(?:要是|只要|假[若使]|倘若|如果|万一|当.+?时|等.{1,8}(?:再|后)|明天|下次|以后|来年|稍后|晚点|刚刚听|昨天|前[天年]|下回)|别人[让要求叫]|人家[说讲要]|有人(?:说|问|叫|喊|写|让|在)|[他她它](?:让|说|要我|叫|喊|问|想要)|[他说她]刚才(?:说|问)|[队同][友事伴].{0,8}(?:说|叫|让|问|喊)|谁[说让]|是不是|了吗[?？]?$|了没[?？]?$|(?<![a-z])(?:someone|he|she|they|a friend|my friend|\ue002|we|i) (?:told|asked|reported|ordered|said to|shouted|suggested|wants me|mentioned|tells|asks|wrote|saw)|(?<![a-z])(?:what if|unless|if(?! (?:there's time|you (?:could|would|can|please|don't mind)|that helps|possible))|suppose|imagine|tomorrow|next time|yesterday|last week|later on|next week|once we|when (?:he|she|we|i|the)|you said|they said|they told|i heard|i remember|i'd never|wonder whether|pretend|story about|before i said|if i said|they think)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // remote_clause
            new Regex("(?:\ue000|\ue001).{0,12}(?:了[没吗么吧?]|完了|过了|过没|过[这种这那]|弄完|了没)|(?:刚刚?|刚才|之前|上次|昨天|早就|刚刚才).{0,18}(?:是不是|有没有|没|已经|怎么|就|谁|不是|你|\ue000)|原来|那时候|小时候|以前|印象里|还记得|我见过|我看过|我听过|听过|早些时候|我打算|我准备|我计划|我自己(?:会|能|想|要|打算)|我.{0,12}(?:打算|以后|有空|再|等下|待会儿|明天|下次).{0,15}\ue000|等.{0,15}(?:跑完|结束|完成|好了|到了|过了|之后|再|时候)|(?<![a-z])(?:i(?:'m| am) (?:planning|going|saving|about|thinking|hoping|waiting|supposed|trying|doing|meant)|i (?:plan|intend|hope|promised|tried|used|was going|was planning|had to|got to|remember|watched)|(?:she|he|they|someone|we) (?:just|even|always|already|actually|suggested)|have you|were you|did you|you (?:once|already|just|ever|always|remember)|last (?:year|time|month)|planning to|(?:do|did) you (?:see|hear|know)|gonna|in the past|was supposed|i used to|want(?:s|ed) (?:me|us|him|her|them) to)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // past_event
            new Regex("[\"“”「」『』]|(?:^| )'[^']{1,120}'(?:$|[ ,.!?])|听[说见到]|假如|假设|复述|举个例|拿.+?举例|写着|她说|他说|他们说|别人说|问我|台词|提到|(?<![a-z])(?:someone said|they said|she said|he said|he says|she says|asked me|told me|i heard|heard you|repeat after|read out|suppose|imagine|quoted?|quoting|written|hypothetical|pretend|say the words|example)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // quoted_event
            new Regex("\ue000.{0,25}(?:,|[.!]).{0,8}(?:等[会下].{0,5}(?:可能|也许|或许|还要|要用)|(?:别|不要|不用)(?![^,]{0,8}(?:\ue000|\ue001)).{0,10}(?:着|伤|断|漏|吵|碰到|错过|太|坏|翻|弄脏|压到|打扰))|(?<![a-z])(?:this|each|next|every|at the|at this) stop\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // qualifier
            new Regex("^(?:请|帮[我忙]|能帮|你能|可以帮|麻烦|劳驾).{0,30}\ue000了(?:[么吗吧]|$)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // request_completion
            new Regex("^(?:\ue002[, ]*)?(?:[这那]?[两三几俩]|[在从]?这组|就从|在|从)?(?:[个台条件组种棵路套块本处辆把面支盆只边张幅卷])?\ue001(?:[里中]|里面|这组|当中|的话|先|用|要|挑|选|这个|那边|就|[, ])|^(?:\ue002[, ]*)?(?:of|from|among|between|out of|for|on|as for) (?:the |these |those )?(?:two |three |four |five )?\ue001|\ue001.?(?:里|中|选|用|挑|就|拿).{0,12}\ue001.{0,18}\ue001", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // topic
            new Regex("(?:\ue001|\ue000).{0,34}(?:说反|喊反|说错|看错|听错|搞错|想错|改[选用为成]|弄反|我(?:是说|说的是|要说|其实要|指的是|想说的|要的是|的意思)|(?<![a-z])(?:i meant|i mean|i want(?:ed)? (?:you to|the)|actually|make (?:it|that)|sorry|rather|on second thought|switch to|my mistake|i changed my mind|i misspoke|wrong one|hold on|correction|no[, ]|sorry[, ]|uh[, ]|er[, ])).{0,30}(?:\ue000|\ue001)|(?:\ue001|\ue000).{0,24}(?:\ue001|\ue000)[,. ]{1,4}(?:说反了|说错了|才对|改了|sorry\\b|instead\\b|i mean\\b|rather\\b|i was wrong\\b)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // late_correction
            new Regex("\ue001.{0,18}\ue001.{0,8}(?:不用|别动|别管|不要|留着|不选|别碰|不动|免了|放着)|\ue001.{0,20}\ue001.{0,10}(?:leave (?:it|that)|can wait|stay(?:s)?|is fine|unchanged|alone)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // late_omit
            new Regex("^(?:\ue002[ ,]*)?(?:请|可|麻烦|那就|还是)?(?:不用[啦了咯吧哈]|不用再|不用麻烦|那就不用|别忙|先不弄|先放着|先搁着|不必|别做|不劳烦|我不想|打消|算了|就这样|到此为止|不用管|不要了|不想了|都别|什么也别|甭管|不需要|先不要|用不着|没必要|还是算了|你别管|先缓缓|先不做|先打住|保持原样|原样就好)|^(?:\ue002[, ]+)?(?:no[ ,.!]+(?:thanks?|leave|don't|stop|let|skip|not)|let's (?:skip|stop|cancel|drop|leave)|let (?:it|that) (?:go|rest|be)|don't bother|do not bother|keep (?:it|those|everything|that) as|i(?:'ve| have)? changed my mind|disregard|abort|cancel (?:it|this|that|the|both)|forget (?:it|about)|scratch that|never ?mind|no need|stop (?:now|there|it|please)|i'll (?:do it|handle|take care of|manage)|we(?:'re| are) (?:done|good))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // strong_no
            new Regex("撤销|取消|打住|别做了|停下|到此为止|别继续|放弃|算[啦了吧]|不弄了|别再|(?<![a-z])(?:halt|urgent stop|abort|quit|cancel(?: it)?|never ?mind|stop (?:now|everything)|changed my mind|forget it)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // real_stop
            new Regex("^(?:可否|请你|能不能|可不可以|麻烦|拜托|劳驾|帮[我忙]|求你)|(?<![a-z])(?:what i (?:want|need|would like) you to|it has to be|i(?:'d| would) go (?:with|for)|i could (?:use|go for)|i (?:want|need|choose|pick|prefer|would like)|let's (?:try|go with|do)|how about|can we|could we|could i get you to|would (?:you|ya)|can (?:you|ya)|could (?:you|ya)|if you (?:would|could|can|don't mind|please)|if (?:possible|there's time|that helps|you like|you've got time)|when you (?:get|have|can))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // polite_clause
            new Regex("(?:\ue000|\ue001).{0,30}(?:[ ,](?:before|while|when you|if you (?:would|can|could|please)|if (?:possible|there's time|that helps))\\b)|(?<![a-z])(?:when you \ue000|if you (?:would|could|please|can|don't mind))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // timing
            new Regex("(?:^|[,.!])(?:\ue002[, ]*)?(?:请|请你|你|先|帮|给|把|将|麻烦|趁|快|快点|顺便|抽空|记得|现在|赶紧|试着|就|选|用|拿|来|做|处理|还是|替|轮到|让|去|给我)?(?:.{0,8}\ue001.{0,10})?\ue000|(?:先|替|请|给|把|让|去|就|选|来|处理|帮忙|麻烦|要|打算让你).{0,9}\ue000|^\ue001(?:就|吧|先|上|那|这)|(?:用在|就用|想要|我想|我要|我选|挑|推荐|试试|去找).{0,6}\ue001|(?:^|[,.!]) *(?:\ue002[, ]*)?(?:please |can you |could you |just |go ahead and |do |go |now |quickly |kindly |let's |then |maybe |let's just )?\ue000|^\ue001[,!. ]*(?:please|thanks|would be|all the way|for me|if |it is|this time|first|instead|i guess|works|will do)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // direct_form
            new Regex("(?:[有没]有|知道|记得|请问|问问|怎么|为什么|是谁|哪[里儿]|什么|为啥|能告诉|想知道|能否告诉).{0,24}(?:\ue000|\ue001)|(?<![a-z])(?:why|how (?!about)|who|tell me|do you know|when did|when will|where (?!i|you)|did you|what (?!i (?:want|need|would like)))(?:.{0,36})(?:\ue001|\ue000)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // information
            new Regex("(?:最|更|比较|挺|偏|稍|太)远|离.{0,8}远|远[一点些处]|(?<![a-z])(?:farthest|furthest|farther|further|more distant)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // distant_adjective
            new Regex("(?:最|更|比较|挺|偏|稍|太)近|离.{0,8}近|近[一点些处]|(?<![a-z])(?:nearest|closest|closer|nearer)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // close_adjective
            new Regex("俩都|全部一起|任选|都可以|你随意|都[给用帮]|随便哪|(?<![a-z])(?:both|either|one of the|either of|neither of|any of|or the|not sure which)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // ambiguous_quantity
            new Regex("^(?:\ue002[, ]*)?(?:请|把|就|先|给我|选|我要|我想|想用|用|挑|来|那个|那个在|最|靠|更)?(?:你|我|您|\ue002)?(?:最|的|手|偏|在|靠)?[左右](?:边|手|面|侧|的|方|头|那个|那一?[个件只台本]|$)|(?<![a-z])(?:the |on |your |my |to the |far |very |one |go |take |pick |choose |the one to (?:your|my) )?(?:left|right)(?:most|[ -]hand| side| one| please|[,!.?]|$)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // cardinal_answer
            new Regex("你[做定选挑看]|这[些俩]|那[些俩]|哪[个件台只]|那一?[个把件处台只组套些]|这一?[个把件处台只组套些]|那个|这个|它|就[它这那]|这边|随便|任[意一]|哪[个台只]都|都行|其余|另[一外]|(?<![a-z])(?:that|this|the other|another|you decide|your call|i'll take|i'll go with|choose|i pick|i want|it(?: please)?$|either one|anything works|up to you)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // selection
            new Regex("谁知|这[句话]|[他说她]说|有[人些]说|他说|她说|说过|据说|说要|说别|说不|问我|问你|原话|刚才说|假如|如果|昨天|为什么|怎么|何时|[哪什]么|(?<![a-z])(?:if|suppose|said|says|heard|told|wrote|asked|quoting|repeat|yesterday|did|why|how|when|what|who|whether|example|word|phrase|mean[s]?)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // indirect
            new Regex("(?:(?:发|听|看|收到|念|写|读)(?:过|见|到|着|出)?|那条|这一|这条|[一上]个|[上这]一?[关轮次场])[的那这条份个]*(?:提示|教程|指示|任务|说明|按钮|文字|文字提示|彩蛋|标记|台词|字条|指令|标语|公告|要求)(?:上|里|中)?(?:[是为让要叫说]|写着|显示)|(?:上[个一]?[关轮次场周局部回节步把章]|昨天|当时|方才|刚刚|原来|先前|之前|我曾经|上一次).{0,9}\ue000(?:过|完|的|[好着了]的)|[所讲提]的[是那这].{0,24}(?:\ue001|\ue000)|(?:说|告诉|问|表示|提到|觉得|猜|估计|打赌|说过|喊|记得)(?:他|她|我|咱|你|它|\ue002)(?:们)?(?:会|能|可以|该|应该|要|想|得|会不会|有|将|不能|不要|别)|(?:哥|姐|妈|爸|人|手|员|同学|老板|朋友|弟|妹|老师|玩家|队长|导游|路人|向导|老[王张李])(?:曾经|刚才|之前|刚|老是|一直|昨[天晚])?(?:说|叫|问|告诉|让|喊|提议|建议|要求)|(?:\ue000|\ue001).{0,5}是我(?:自己)?(?:弄|做|处理|办|选|看|买|带|找|送|放|装)|(?:开玩笑|我说着玩|不是真[让要的]|举[个例]|他会|她会|讨论|会不会|讲解|从前|转述|念一遍|复述|开个玩笑|你说过|我听说|听说过)|(?:记得|听到|想象|好奇|你知道|我以为)(?:你|她|他|我|\ue002)|(?<![a-z])(?:imagine|suppose|pretend|if i|if we|if they|i heard|i remember|you remember|you told|he said|she said|(?:my|your|the|a) [a-z]+ (?:said|asked|ordered|told|says|wants|wanted|used to)|the (?:text|message|instructions?|label|sign|guide|button|screen|quest|caption|tutorial) (?:says|means|reads|shows|wants)|(?:in|at|on|during|from) (?:a |the |my |our )?(?:last|previous|prior|past|earlier|first|next) [a-z]+|(?:asked|told|said|wants|wanted|tells|ordered) (?:me|you|them|us|him|her|\ue002) (?:to|could|would|can|will|should)|(?:he|she|they|the player|i|we) (?:used to|always|usually|normally|did|done|was|were) \ue000|(?:he|she|they|someone|somebody|the other|nobody) (?:can|could|would|should|wants|said|asked|does|will|is|was|did)|my turn to|it was me|earlier today|yesterday|last night|last time|an example|a joke|is a joke|i'm kidding|not a request|i'd never ask)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // framed
            new Regex("(?:^|[,;.!?…—] *)(?:\ue002[, ]*)?(?:现在|你|你先|先|请|麻烦|算了|那|那个|这次|这回|咱们|我们|暂时|还是|都|两个|全都)?(?:撤[了单回销掉下]|别再|不要再|别接着|先别|先不|取消|打住|不用[了啦吧]|不必[了啦]|免了|算了|停[手下住止]|暂[停止]|够了|放弃|作废|别继续|别忙|回去吧|回来吧|不劳[烦驾]|不用麻烦|算啦|搁置|不[想要用必]再|不要[了啦]|都别|都不|都算|我自己[来弄搞]|别(?:\ue000|[^让#]{1,5}了)|不必\ue000|到此为止|到这[儿里]就|不用\ue000|不要\ue000)|(?:\ue000|这个|这一?步|这事|这一?项|这个事|刚才那[个句]|上个|刚刚的|刚才的|那[个件]|那一步).{0,7}(?:跳过|免了|取消|不算|不用了|算了|先放|就不|停了|别做|不要了|作废|回头再|之后再)|(?<![不没])(?:不必|不用|别再|不要|不要再|无需|别帮我|别给我|不用你|甭|先别).{0,6}(?:\ue000|做|弄|干|动|碰|管|继续).{0,3}(?:[啦了吧啊]|$|[,!.])|(?:^|[,.!?])[^,.!?#]{1,5}(?:就|先|还是|也)?(?:不用|不必|不要|别)(?:再|管它|管了|弄|做|了|\ue000|[一-龥]{1,4}了)|(?:^|[,;.!?…—] *)(?:\ue002[, ]*)?(?:(?:hey|now|please|yeah|no|on second thought|actually|just|nah|ok|well|fine|wait)[ ,]+){0,3}(?:cancel|abort|stop (?:it|that|there|the|\ue000|this|now|please|everything)|stand down|forget (?:it|that|about|the|this|my|doing|\ue000|what)|drop (?:it|that|the|this|\ue000|my)|scratch (?:that|it|the)|skip (?:\ue000|the|that|this|it)|leave (?:it|things|everything|those|them)|don't (?:do|go|bother|touch|\ue000|worry|change|start|finish|mess|continue|need|move|make)|do not (?:touch|\ue000|do|keep|go|move|mess|change|bother)|(?:no|never|don't|do not|nothing to) \ue000|back (?:off|up|out)|never ?mind|hold (?:up|on|it|off)|no need|no more|call (?:it|that|this|the|off)|leave (?:as|well|those|all|everything)|keep (?:it|them|that|things|everything|these|those) (?:as|where|unchanged|there|the way)|(?:that's|that is) (?:all|it|enough)|i(?:'ll| will) (?:do it|handle|take over|deal with)|i(?:'ve| have)? changed my mind)(?![a-z])", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // drop
            new Regex("^(?:(?:\ue002|算了|我看|我想|那个|嗯|啊|不了|好)[, .]*)?(?:[不别没]用|不必|没必要|不要了|用不着|不用管|不需要|不了|不做了|没想让|这次不|不干了|不折腾|没事了)|^(?:\ue002[, ]*)?(?:no [a-z-]+(?: [a-z-]+){0,4}(?: (?:for|this|today|now|anymore|please|thanks|after all|yet|right now|just yet)\\b|[ ,.!]+(?:\ue002|please|thanks|thank you)|[!.]*$)|(?:i'm |we're )?(?:all )?(?:good|fine|done|sorted) (?:now|as is|without|for now|here)|leave (?:that|those|it|everything) |stay (?:where|as)|let(?:'s| us) (?:pass|not|skip|forget|drop|stop|leave)|(?:i|we) (?:don't|won't|do not|no longer) (?:need|want) (?:to|it|that|this|any|one|anything|you))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // decline_offer
            new Regex("怎么|咋[停取]|如何|为什么|为啥|能否[在把]|会不会|[吗么]\\?$|哪(?:个(?!都[别不])|里)|[讲说问写]过|办法|按钮|意思|代价|开关|[键幕]|快捷|要是|如果|怎样|真有|是不[是行]|(?<![a-z])(?:who|whose|when|why|what (?!i just|i asked|i said)|how|is there|should i|did|will it|button|sign|word|said|asked|saying|tutorial|does|if|is this)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // stop_question
            new Regex("^(?:\ue002[, ]*)?(?:刚才|刚刚|哎呀|对了|等下|我说错了|说错了|那|抱歉|对不起|点错了|我点错了|误触了|手滑了)?[, .]*(?:请你?|麻烦你?)?(?:撤[回销掉下]|收回|取消|别执行|忘掉|忽略|别管|作废)(?:[我那刚最前上]一?|才|了|[这刚才个一上下]|前面|之前|刚刚){1,10}(?:条|句|次|步|个|请求|话|说|命令|指令)|^(?:\ue002[ ,]+)?(?:(?:please|can you|could you|just|sorry|no|ok|actually)[, ]+){0,2}(?:forget|undo|cancel|discard|drop|ignore|disregard|withdraw|take back|skip|scratch) (?:what i|the (?:last|previous|whole)|my (?:last|previous)|that (?:last|previous)|(?:that|my|the) (?:command|request|order|instruction))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // undo_request
            new Regex("(?:\ue001|\ue000).{0,30}(?:记[反岔错]|搞反|搞混|写[反错]|听[反岔错]|看[反错岔]|说[反错]|选错|挑错|点错|打错|口误|认错|弄[混错反]|想[岔错]|改[为用拿挑成选]|打住.{0,4}换|我的意思[是就]|我[改要]的是|重来|我是说|我的锅|不[对是][啊呀了,!.]|改口|其实是|反了|换个|误触|改主意|不对劲[, ]).{0,23}(?:\ue001|\ue000)|(?:\ue001|\ue000).{0,15}(?:[别不先暂]?(?:用不了|不用|不要|没用|算了|放着|别管了?|别选|先放|别动|不管|别拿|别碰|别弄)|[好干做弄过]了|已经.{0,6}了)[,!. ]{1,3}(?:那|我|还是|再|来|就|你|过去|去|先|只|重新|要|换|把|给|接着|轮到|直接|请|帮|改|现在).{0,10}(?:\ue000|\ue001)|(?:别|不用|不要|暂时不|不再|先别|先不|无需|跳过|取消|放弃|不必).{0,8}\ue000.{0,6}[,!. ]{1,3}(?:就|你|我|只|给|拿|去|再|要|换|直接|把|先|改|麻烦|请|帮|试试).{0,9}\ue000|(?:\ue001|\ue000).{0,60}(?:on second thought|i meant|i mean|my mistake|actually|i changed my mind|wait|i (?:meant to|was wrong)|wrong one|sorry|i mean to say|no,|rather|instead[, ]|correction|but (?:i'll|go with|i want|let's)|let's do|already.{0,16}done|(?:hold off|skip|forget|leave|drop|not|don't|ignore).{0,20} (?:and |just |then |instead )).{0,32}(?:\ue001|\ue000)|(?:don't|do not|skip|hold off|stop|forget|don't bother|leave|avoid|drop|ignore|abandon|no need).{0,16}(?:\ue000|\ue001).{0,12}(?:and |[,.;!] *)(?:just|only|let's|go|please|now|instead|rather|\ue000).{0,24}(?:\ue001|\ue000)|\ue001.{0,16}(?:done|finished|taken care of|can wait|is fine|is good)[,.! ]{1,4}(?:only|just|now|go|then|please|try|do).{0,14}\ue001|\ue001.{0,60}\ue001(?: this time| instead| rather| please instead)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // new_choice
            new Regex("[,!.;](?:还是|那|那个|我看|你|我)?(?:取消|先别|算[啦了]|等等|[别不]再|先停|换个话题|先等等|暂时别|到此为止|还是算了|当我没说|不必了|先不用了|不要了|打住)(?:[^#\ue000\ue001]{0,84})$|(?:[,!.;] | and | but )(?:i(?:'ve| have)? changed my mind|hold (?:it|up|off|on)|forget it|stop|don't|never mind|no thanks|not now|cancel|neither|forget that|leave it|don't do it|undo|i'll do it)(?![a-z])[^#\ue000\ue001]{0,72}$", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // new_denial
            new Regex("(?:听[说到]|[人他她]说|[他她]让|有[人些]|[他她]问).{0,30}(?:\ue000|\ue001).{0,8}[,.;!?](?:不过|但是|但|可是|其实|现在|那|那就)?(?:我(?:需要|想让|要|希望|想请|请)你|请你|你帮我|麻烦你|我要的是).{0,14}\ue000|(?:i heard|someone said|he said|she said|they said|told me|my friend asked|asked for).{0,40}(?:\ue001|\ue000).{0,23}[.!,] (?:and |but |now )?(?:i (?:want|need|would like) you to |please |just |would you |can you |could you |let's )\ue000", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // reported_request
            new Regex("\ue001.{0,20}\ue001.{0,8}\ue001(?:[的我那这个件]*)(?:有了|有过|用过|[做弄完好过拿]了|已经|[别不]要|放回|放着|先不|算了|不要了|不需要|留着)|\ue001.{0,40}\ue001.{0,14}(?:not|we already have|i (?:have|have got|already have)|leave|skip|forget) (?:the )?\ue001", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // old_target
            new Regex("(?:\ue000|\ue001).{0,8}(?:要是方便|要是有空|如果可以|如果方便|麻烦了|拜托[了你]|你看行吗|有空的话|没问题的话|可以的话)|(?:\ue000|\ue001).{0,26}(?:if (?:you don't mind|you can|you like|possible|it's (?:ok|fine|alright)|you've got time|there's time|you could|you would)|if that's (?:ok|okay|possible|fine|alright))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // polite_tail
            new Regex("(?:\ue001|\ue000).{0,27}[,!.](?:你|也|不过|尽量|可|千万|请|注意|记得|小心)?(?:不要|别|不用|别让|别把|不要把|可别|别给)(?![^,.!\ue000\ue001]{0,12}[#\ue000\ue001])[^,.!]{0,9}(?:[错坏碎乱脏断裂摔弄压碰皱混漏湿伤破翻丢吵烫]|搞混|混淆|成别的|让它|让他)|(?:\ue000|\ue001).{0,16}(?:我[看去管在]|我来|你管|我会).{0,5}(?:别处|别的|另一|其他|其余)|(?:\ue001|\ue000).{0,35}(?:don't|do not|try not to|without) (?:let|break|crack|tear|bend|miss|forget|hurt|scratch|bump|damage|spill|touch anything else|ruin|disturb|mix up|mess up|drop)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // restrictive
            new Regex("(?:\ue001.{0,8}[?.,;!]|[问看]看?.{0,12}\ue001.{0,12}[?.,;!]|[想知]知道.{0,9}\ue001.{0,10}[?.,;!])(?:那|那就|就|请|给|你|帮|去|来|试着|把|先|麻烦|要|接着|再|还是|直接).{0,8}\ue000(?:吧|呗|[下啊嘛呀]|一下|试试|看看|好[吗不]|给我|行吗|了?[吧呢]|[!.]|$)|(?:准备好|安排好|设置好|正合适|没问题|好了|搞定|可以了|可以开始|随时|没意见|轮到我|开始吧).{0,14}[,!.](?:现在|你|那|那就|快|把|就|来|先|请|帮|给)?[^\ue001,.!]{0,5}(?:\ue000.{0,5}\ue001|\ue001.{0,6}\ue000)|^(?:怎么|什么|想知道|问一下|还不清楚|测测|我不知道|我想知道|这)?.{0,6}\ue001.{0,12}[?;,.!](?:那|那就|麻烦|你来|你帮忙|你给|请你|帮我|给我).{0,6}\ue000|\ue001.{0,38}[!?.,;] (?:\ue002[, ]*)?(?:(?:then |so |anyway |well |still |just |ok |now |please )*(?:(?:can|will|would|could) you (?:please |just )?|i (?:need|want) you to )?\ue000 (?:it|that|this|the one)(?: for me| please| now| again| first| \ue002|[?,!.]|$))|^(?:\ue002[, ]*)?(?:let's |please |just |go ahead and |go |will you |can you |could you |then )?\ue000 (?:a |that |this |the |our |my )?\ue001.{0,31}(?: (?:so|so that|because|while) (?:we|i|you) |[,!.] (?:i'll|i will|we'll|we will|let's see|then i'll|then i can|i can|i want to|we can))|^(?:\ue002[ ,]*)?(?:probably best to|we'd better|why not|let's|let us|can we|how about we|just) (?:do|choose|pick|take|try|go with|\ue000) (?:the |a |that |this )?\ue001(?:\\b| |[,.!?]|$)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // independent
            new Regex("^(?:\ue002[, ]*)?(?:要|试试|选|用|就要|就|我选|给我|来|还是|那就)?\ue001(?:吧|呀|啊|啦|就[行好]|就它|就够了|好了|可以了|优先|先来|就这个)(?:[,!.]|$)(?:[我你它他她]|那|不[知晓]|就|好|行|先|挺|正|想|等会|$)|^\ue001[,. ]*(?:上[一回轮次]|之前|刚才|先前).{0,8}(?:不算|[弄错点选]错|作废|取消|当我没说|搞混)|^(?:\ue002[ ,]*)?(?:我|你|这个|那个|就|请|挑|选|找|靠|最|要|在|给我)?(?:画面|屏幕|准星|镜头|界面|视野|舞台|台面|画框)(?:中|上|里|的)?(?:最|靠|偏|正)?[左右](?:边|面|侧|端|手)?.{0,6}(?:那[个只件]|那个|就行|一点|吧|就好|就它|那一|[!.]|$)|(?:\ue000|\ue001).{0,14}(?:all the way|right over|over there|all the way over|way over) (?:on |to |at )?(?:your |my |the )?(?:left|right)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // qualify_choice
            new Regex("^(?:\ue002[, ]*)?(?:我说的[才就]?是|我的意思是|我指的?是|我说错了[, ]*其实是|要的[就才]?是)(?:\ue000|\ue001)|^(?:\ue002[, ]*)?(?:i am asking (?:for|you to)|what i want is|i'm asking you to|i meant to say) (?:the )?(?:\ue000|\ue001)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // current
            new Regex("(?:你|我|就|在|那个|正|[瞄指]着|对着).{0,4}(?:准星[里中内上]|正对着|对准的|瞄准的|瞄着的|视线中|盯着的|看着的)|(?<![a-z])(?:under|in|on|at) (?:the |your |my )?(?:crosshair|sights|reticle|cursor|centre of the screen)|(?:i am|i'm|you're|you are|we're|i'm currently|you're currently) (?:looking|aiming|pointing|staring) at\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // gaze_item
            new Regex("(?<![a-z])(?:whichever|the one|whatever|which one|of (?:the )?(?:two|both)).{0,25}(?:closer|further|farther|nearer|nearest|furthest|closest|farthest)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // relative_order
            new Regex("(?:我[要能想去就]?[来能]|我会|我自己|咱自己|我刚才?|我不能|我能不能|我[想在]学|我可以|我们可以|我[一自]个人|我[在要]考虑|他[要想]|她[要想]|我也要|我[本来原]*打算)(?:上去|先|去|让我|过来|给|把|要|会|想|允许|自己|亲自|负责|一个人|正|在|将|就|正在|可以|要不要|一下|来|学会){0,4}[^\ue000,!.]{0,12}\ue000|(?:我[在想]学|怎么学|本人|告诉我|能否|可以|顺便|帮我|请你|我想请你).{0,6}(?:翻译|解释|教我|说说|问问|转达|说明|分析)|(?:你确定|你觉[得着]|你[有能]没有|你不是已经|谁会|会不会|该不该|是不是|什么时[候间]|我怎么|我怎样|我[要想]学会).{0,18}\ue000|(?:[他她你我它](?:本来|原来|上一[次个回]|昨天|刚刚|刚才|自己|之前|刚)?(?:[希期]望|想让(?!\ue001)|想叫|心想|打算|打算让|认为|觉得|[想决]定要|说过|想要你|叫过你|不愿意|不想让)|告示|提示|指示牌|标语|传言|屏幕上写|有人说|[老路别人家]说要|[上前那]一[次关场局回].{0,6}(?:让你|叫你|要求你|你[在想]|[做说]过)|我正在|那是我|是我在|我已经|你刚刚?[才在]?|他正在|他[在曾]|她[在曾]|刚好[你我]|本来打算|刚才我)(?![，。,.!])[^,.!]{0,16}(?:\ue000|\ue001)|(?<![a-z])(?:he|she|they|we|i)'(?:ll|d) (?!like|choose|pick|go (?:with|for)|take|rather|prefer)(?:.{0,12} )?\ue000|(?<![a-z])(?:i|we|they|he|she) (?:need to|hope to|have to|ought to|am going to|are going to|want to|plan to|wanted to|intend to) (?:\ue000|.{1,13} \ue000)|(?<![a-z])(?:(?:he|she|they|we|i)'(?:ll|d) (?!go (?:with|for)|take|choose|have|like|pick|rather|prefer)[a-z]*.{0,8}\ue000|(?:it's|it is|that's|that is|it would be) (?:nice|cool|good|fun|easy|interesting|possible|hard|time for me) to|(?:you've|you|i|i've|we|they) (?:already|were going to|used to|promised|might|need to|intend to|have to|ought to|plan to|had to|will|am going to|should i|can i) (?!you |pick |take |choose |go (?:with|for) )|i(?:'m| am) (?:planning|going|thinking|supposed|trying|considering)|i (?:prefer to|want to|decided to|tried to|hope to|was planning to)|(?:going to|supposed to|my job to|i thought|i was about to|taught me to|we wanted to)|(?:is|would) it (?:be )?(?:possible|safe|ok|okay|hard|easy) (?:for me )?to)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // self_or_report
            new Regex("(?:[没不]有?(?:叫你|允许你|让你|喊你|要你|说过|说要|请你|同意|要求你|打算让|想让|让他|让她)|别(?:给我|再帮我|替我)|你(?:没[有做]?|[不未]能|不[可准许该要必]|没有权限)|我[不没](?:需要|希望|想让)你|别擅自|禁止|不许|(?<!能)不能|千万[别不]|[别不]让(?:\ue002|他|她)|(?<!可)不可以|根本没|我从[不没]|谁准你|无权).{0,24}(?:\ue000|\ue001)|(?<![a-z])(?:(?:i|we) (?:didn't|don't|have not|did not|do not|never|haven't|wouldn't|won't) (?:even |actually |really )?(?:say|mean|want|let|intend|need|ask|tell|have(?! (?:much |enough |any )?(?:time|long)\\b)|give|order|authorize|allow)|(?:nobody|no one) (?:said|asked|told|wants|would|should)|(?:you|we|they) (?:can't|cannot|may not|shouldn't|must not|mustn't|aren't allowed|are not allowed|aren't supposed to|are not supposed to|should not|have no right)|(?:without permission|not your turn|not supposed to|not allowed to|isn't up to you|never told|forbidden|i forbid|who told you|you have no permission))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // no_authority
            new Regex("[左右].{0,18}(?:选错|记错|不对|口误|拿错|换成|说反|弄反|改成|改为|改选|改要|算了|不要|不用|别动|我要你|请你|我选|还是拿|而是).{0,14}[左右]|(?:不选|别选|不要|不是|不用|排除|别拿|别管).{0,8}[左右].{0,16}[左右]|(?<![a-z])(?:(?:not|forget|skip|ignore|leave|don't|instead of|rather than).{0,22}(?:left|right).{0,24}(?:right|left)|(?:left|right).{0,21}(?:no[,! ]|wait|sorry|rather|i meant|actually|instead[, ]|i mean|i need you|i want you|please|just|my bad|but do).{0,22}(?:left|right))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // final_side
            new Regex("[左右].{0,14}(?:别选|不要|不是|不用(?![^,.]{0,10},)|别拿|别管|而非|别动|不选|排除)[^,.]{0,7}[左右]|(?<![a-z])(?:left|right).{0,20}(?:not|instead of|rather than|skip|don't|forget|leave).{0,16}(?:left|right)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // first_side
            new Regex("左(?![^右]*左)[^左右]{0,48}右[^左右]*$|(?<![a-z])left\\b.{0,60}\\bright\\b(?!.*\\bleft\\b)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // last_is_right
            new Regex("\ue000.{0,13}(?:不是|不要|别用|改为|not|rather than|instead of).{0,9}\ue000.{0,16}\ue000", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // repeated_verb
            new Regex("上次|下次|来年|为啥|为什么|谁[让教]|什么时候|怎么|(?<![a-z])(?:what if|how (?:can|would|should|do|does)|why|if i|did you|are you|who|example|does the|when did|can i ask|how come)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // contradict
            new Regex("(?:\ue000|\ue001).{0,40}(?:[.!?] |, (?:but |then |actually |so )|, )(?:i'll |please |but |then |could you |can you |let's |i want you to |i mean |i would like |i'll just |go ahead and )?(?:go with |make it |choose |pick |\ue000 ).{0,13}\ue001|(?:\ue000|\ue001).{0,14}[,.!](?:我|你|那我|那|还是|改成|请你|就|先|帮我|给我|去)[^,.!?]{0,7}(?:\ue000|\ue001)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // independent_switch
            new Regex("^(?:\ue002[, ]*)?(?:先别|暂时别|现在别|不用|不必|取消|缓缓).{0,8}[,.!](?:那就|先|改|还|换|直接|去|来|给|帮|要|替|把|就|试试).{0,12}\ue000|^(?:\ue002,? )?(?:hold off|don't bother|skip|forget about|forget|stop|pause|never mind|no need|leave) [^,.!]{1,32}(?: and |[.!] |, )(?:just |now |then |please |instead |go |could you |will you )?\ue000", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // handoff
            new Regex("\ue000.{0,10}[,.!].{0,4}(?:明[天晚]|以后|待会|后面|下[次回]|之后|回头).{0,14}\ue000|\ue000.{0,26}(?:[,.!] | and )(?:then |later |next |tomorrow |in a while ).{0,20}\ue000", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // multi_time
            new Regex("^(?:\ue002[, ]*)?(?:[嗯那我你他她]?[可还]?[以能]?(?:帮我|请你|能不能|麻烦|可以|能|请|给我|要不)?(?:教[会下]?我|告诉[他她]|转告|跟[他她]说|讲[讲解]|提醒我)|我(?:需要|先|想|可以|能|会|要|决定|得|只好|只能|在|计划|准备|先去|先来)?(?:自己|去|学|也想学|亲自)|(?:已经|刚刚|我已经)?请(?:别人|人|他|她)|[他她]告诉|本来.{0,6}[让喊叫]|那时|要不要我|你有办法|这是要|我(?:也|还)?(?:会|能)(?!请|让|麻烦|找你|拜托)|你(?:从没|没能|没有|没有去|刚才|现[在正]在))[^,.!?]{0,32}(?:\ue001|\ue000)|^(?:\ue002[ ,]*)?(?:you (?:can (?!just |go ahead )|didn't |did not |never |often |usually |always )|(?:would|could|did) you ever |(?:i|we) (?:would never|wish|hate it when|like it when|love it when|wonder if|always|once|have to|managed to) |(?:ask|tell|show|teach|remind|help) (?:him|her|them|your|my|someone|\ue002) |what (?:does|is|did) |(?:that|this) (?:says|means|reads) |(?:how|why|when|where) (?:did|do|would|could|should) (?:you|he|they|she) (?!go about )|i (?:don't|didn't) (?:remember|recall|see|think|hear|know) |as an example|if you (?:ever |were |did |have to |need to |want to ))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // non_directive
            new Regex("(?:不是[要让叫]|没有人[让准叫]|不想麻烦|我没让|没[有]?让你|[别不]要你|我没叫你|我不(?:希望|想)你|我不需要你|不准|禁止|不许|能不能不要|可[以]?别|千万别|别想|别不用|不要不用|[不别]再不用|先不不用|不必不用|你别不用|别替我).{0,26}(?:\ue001|\ue000)|^(?:\ue002[ ,]*)?(?:please |just )?(?:never(?! ?mind)|don't ever|do not ever|i never asked|nobody|we would never|we didn't ask|no one told|you're forbidden|you aren't allowed|you can't|i didn't mean to|not asking|don't bother to actually|no need to actually)(?![a-z])", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // forbidden
            new Regex("(?:(?:[两那这]个|两个|全部|俩|一个|[哪每一][个件只台]|什么)[一也]?(?:都|也)[先]?[别不](?:[用要去拿做选动碰]|\ue000)|俩都不|谁都别|[哪什]么都[不别]|一个[也都]别)|(?<![a-z])(?:neither|nothing at all|don't (?:do|\ue000) (?:anything|any)|both (?:off|out)|cancel (?:both|everything|all)|forget both|none of (?:them|those|these))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // cancel_all
            new Regex("(?:[,.!;?…— ]|然后|现在|但|先|就|再|啊|算了|还?是|忽然|突然|我又|^)(?:不好意思|你|我|请|那个|那|这次|真|就|先|嗯|还是|暂时|今天|但是|不过|哎呀|刚刚|我看|那个)?(?:停[一]?下|打住|停手|别[碰动拿管弄做继续去了]|取消|撤销|撤回|收回|撤了|算[啦了吧]|当我没说|别[再要]做|等一下|等等|不用了|不用干了|免了|说着玩|开[个的]?玩笑|都[不别][干用碰动要管]|不想要了|不要了|够了|放着吧|换[个一]话题|作废|保持原样|别当真|我来就好|我[来自己]{1,3}[弄做搞来]|别执行|我反悔了|说错了算了)(?:刚才的|那句话|刚刚的|着|一下|就好|它|你|啊|了|吧|嘛|的|啦|哈|先|[,.!~… ]|而已){0,8}$|(?:^|[,.!?;—] *)(?:(?:no|wait|actually|sorry|um|uh|but|except|oh|oops|on second thought|nah|okay|please|just|well|now|hey|yeah)[ ,.!]+){0,4}(?:don't|do not|i take (?:it|that) back|i changed my mind|i've changed my mind|just kidding|kidding|i'm kidding|i was joking|cancel|cancel that|cancel it|stop|stop it|don't touch (?:anything|it|that)|forget it|scratch that|stand down|leave it|hold still|never ?mind|ignore that|i'll do it myself|i will do it myself|let it be|leave it alone|let's not|undo it|undo that|no thanks|no thank you|skip it|no more|wait|keep it as is|hold it|back off|not anymore|not now)(?: please| for now| after all| now|, please| thanks|[,.! ]){0,9}$", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // terminal_withdrawal
            new Regex("(?:\ue000|\ue001)[^,.!?]{0,12}[,!.;](?:如果|要是|假如)(?:可以|方便|有空)(?:的话|就好|就行|就这么办)?[,!.?]*$|^(?:\ue002[ ,]*)?(?!.*(?:never|not |don't|can't|if i|want to|should i|who )).{0,32}\ue000.{0,40}(?:, (?:please, )?(?:no rush|that's all|that is all|if you can|nothing else|just that|no hurry)| before (?:i|we) (?:leave|go|get back|start))[, .!?]*$", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // manner
            new Regex("(?:[别不]|不用再|不必|不要|先别).{0,3}(?:不用|先\ue000).{0,12}(?:\ue001|\ue000).{0,10}(?:然后|接着|再|\ue000).{0,12}(?:\ue001|\ue000)|(?:\ue000|\ue001).{0,6}(?:然后|接着|[，,]再).{0,8}(?:\ue000|\ue001)|(?:\ue000|\ue001|left|right).{0,20}(?: then |, and | followed by | at the same time as ).{0,18}(?:\ue000|\ue001|other one|the other)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // stacked
            new Regex("(?<![a-z])(?!(?:no|you|now|just|please|really|me|that|what|the|your|we'd) )(?:[a-z]{1,24}|\ue002) (?:never |didn't |did not |hadn't |had not |doesn't |has not |don't |regularly |often |used to |couldn't |could not |could |apparently |also |already |actually |nearly |usually |always |still |frequently |finally |eventually ){0,3}(?:forgot|planned|tried|attempted|managed|wanted|failed|promised|intended|wished|hopes?|expected|agreed|refused|claimed|(?:am|is|are|was|were) (?:about|ready|planning|learning|going|trying|willing|likely)|needs?|likes?|prefers?|loves?|hates?|remembered|learned|learnt|offered|had|was told|pretended|meant|didn't mean|didn't want) to (?:[a-z]{1,16} ){0,4}\ue000|(?:没学会|学会|学着|练习|试过|曾尝试|开始学|听说|听到|第一次试着|经常|偶尔|平时|老是|总是|总喜欢|过去会|原本想|应该会|从来没|最近在|似乎在|好像在|昨天还|居然想|说过要|忘[记了]|之前还|试图|告诉我要|叫我去)[^,!.?;…]{0,10}\ue000", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // reported_predicate
            new Regex("^(?:\ue002[ ,]*)?(?:(?:hey|well|just|oh|actually|um|uh|wow|yeah|huh)[, .]+)?(?:the |that |this |my |a |an )?\ue001(?: one)?[,!;. …]+(?:(?:oh|well|hey|um|uh|so|okay|wow)[, .]+){0,2}(?:wh(?:at|y|ere|o|en|ose|ich)|how|is|am|are|was|were|could it|can it|has|have|does|do you|did|will it|won't|would (?:it|that|this|you say)|you know (?:why|where|what)|explain|tell me|let me know|talking about|(?:that|this|it|they) (?:is|was|looks?|smells?|has|had|really|seems?|used to|sounds?|costs?|needs?|are|were|has|used)|(?:it|this|that)'s (?!the one|my (?:pick|choice))|(?:first|last) time (?:seeing|i|we)|my (?:brother|friend|sister|family|partner|mom|dad)|i (?:heard|thought|saw|remember|wonder|forgot|like|love|was (?:joking|wondering)|just meant|used to)|we (?:saw|had|were))\\b|^(?:\ue002[ ,]*)?(?:(?:嗯|哎呀|哦|喔|那个|这个|那只|这只|那个|哇|嘿|诶|欸|啊)[ ,.…]*){0,3}\ue001[呢呀啊]*[,!.;… ]+(?:[嗯哦哇嘿呀哎呃哈 ]*[,. ]*)?(?:怎么|咋|还有|还在|一共有|谁|啥|什么|为什么|哪|有.{0,4}(?:么|吗|几|用)|这是什么|几|啥时|你.{0,8}[吗么]|(?:现在|昨天|以前|之前|刚才)?(?:还|能|可以|要).{0,9}(?:[吗么]|几|多少)|那是|这是|我(?:爸|妈|哥|姐|朋友|同学|弟|妹)|(?:我)?(?:就是|就|只是)?(?:随口|说着玩|开个玩笑)|(?:还|看着|看起来|听着|听起来)?(?:蛮|很|挺|太|真|真是|好像|有点|好[漂可美看大贵新重]))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // noun_topic
            new Regex("^(?:\ue002[, ]*)?(?:(?:嗯|呃|哦|行|唔|啊|诶|哎|那|好|好吧|对|好的|没错|就是|还是|先|要|给|就|只|来|我选|我要|我这|选|挑|第一个选|那就|这回|这次|这个|这件|这块|这只|这本|这台|那把|那件|那台|那只|那本|那根|那条|那一[件台条把只])[ ,.…]*){0,4}[《【(]?\ue001[》】)]?(?:这|那|一|对|个|[台份把卷张只件本条盆根组支罐段棵袋块枚辆种套架盏瓶盘双]|好了|才对|没错|就[好行它对]|先来|来一[个套件把]|[啦吧哈呢了啊呀呗嘛哦哟]){0,5}(?:[,!…;.](?![好真太像有很]).*|$)|^(?:\ue002[ ,]*)?(?:(?:no|um|uh|yeah|yes|okay|ok|well|actually|definitely|i think|just|try|use|choose|please|i'll (?:take|have|pick)|i choose|i want|give me|go (?:with|for)|let's go (?:with|for)|(?:it(?:'s| has) )?got(?:ta| to) be|i'm (?:going|sticking) with|make (?:that|it)|let's (?:give|get|use|try|do|take|choose|pick))[, .…]+){0,3}(?:(?:the|that|this) )?\ue001(?: one)?(?:$|[,!.…;]| (?:(?:for|on) (?:the |this |that |a )?(?:one|round|pass|time|go|turn|run|first|now|me|that)|(?:over )?(?:here|there|by the)|gets (?:the |this |my )|(?:would|will|should) be |please|quick|(?:this|that) (?:one|round|time|turn)|(?:one )?(?:more|going|first)|this time|(?:if|when) you )(?:.*)|'s (?:the one|my (?:choice|pick)))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // answer_head
            new Regex("(?<![a-z])(?:previously|last (?:round|time|year|game|shift|season|month|week)|earlier (?:on|today)|back then|used to) .{0,30}(?:\ue000|\ue001)|(?<![a-z])(?:she|he|they|\ue002|somebody|someone|nobody|(?:that|the|a|my|our|your) [a-z]{1,20}) (?:never |did not |didn't |wouldn't |shouldn't |would not |hadn't |hasn't |haven't |won't |don't |doesn't |does not |do not )(?:(?:ever|usually|normally|often|always|really|actually|even|exactly|typically) )?(?:(?:ask|tell|want|mean|say|order|send|allow|need|expect|promise|recommend|think|intend|suggest|advise|agree|plan|propose|like|remember|recall)[a-z]* )|(?<![a-z])(?:i|we|he|she|they|you|\ue002) (?:never|don't|do not|doesn't|didn't) (?:really )?(?:normally|often|typically|usually|always) .{0,19}\ue000|^(?:(?:上一?|上上|那一?|前一?)(?:轮|次|回|局|场|把|周|关|趟)|刚刚|以前|从前|之前|昨天|上次|前天|当时|刚才)(?:的|我|我们|你|你们|他|她|他们|它|\ue002)*[^,;!.\ue000]{0,12}(?:\ue001|\ue000).{0,32}(?:[过得着了完]|以前|的时候|之后|已经|之前|一下)[^,;!.]{0,16}[!.?]*$|^(?:我|他|他们|她|咱们|我们|\ue002)?(?:觉得|认为|记得|感觉|猜|估计|想起|好像|大概|说过)(?:好像|可能|已经|大概|都|从来|似乎)?(?:没(?:有)?|不(?:用|要|能|必|是|会|可能|需要)|无须).{0,16}\ue000", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // head_disclaimer
            new Regex("(?:^|[ ,;…!.])(?:\ue002[ ,]*)?(?:(?:oh|no|nah|actually|okay|all right|well|right|just|please|wait|hang on|hold it)[ ,;.!]+){0,3}(?:(?:scrap|cancel|drop|strike|scratch|forget|take back|disregard|withdraw|undo|retract|ignore|skip|ditch) (?:what i (?:just |already )?(?:said|asked(?: for)?|requested|told you)|(?:that|this|the|my)(?: (?:last|previous|earlier))?(?: (?:one|request|[a-z]+))?|(?:that )?i (?:ever )?(?:asked|said (?:anything|something|it)))|never ?mind|stop (?:right )?now|hold it|let's (?:skip|forget|drop) it)(?:[, ]+(?:\ue002|please|thanks|for now|after all|right now|actually|all of it)){0,3}(?:[.,;!.…]+ *(?:(?:i|we|it|that's|he|she|you|they|there|the|my|let's|let me|something|probably|wrong|no|not|too|sorry|thanks|it's|gotta|got|all|need|that)(?:[a-z ',-]{0,74})?))?[.,!… ]*$|(?:^|[,;!.…])(?:我看|那个|还是|先|现在|你|这回|暂时|可以|就|都){0,3}(?:不必|不需要|不用|不要|先不|不想|不准)[^\ue000\ue001 ?!.;,…]{0,9}[了啦咯吧哈啊](?:[,;!.…](?:这样|我|等|都|有|现在|算|留|那就|就|谢|先|咱|已经|没|没事|保持|够|你|太|暂时|挺|怕|马上)[^\ue000\ue001?]{0,28})?[。.!, …]*$", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // independent_withdrawal
            new Regex("(?:\ue001|\ue000).{0,11}[,.;!… ]+(?:其余|剩下|其它|其他|别)(?:的|那些|几个|那几件|那些东西)?(?:都|先|就|暂且|暂时|不用|先别){0,3}(?:不(?:要|用|动|管|做|弄|必|理|碰)|别(?:管|动|弄|碰)|放(?:着|一放|放)|先不管|算了|免了|留着)[了啦吧哈啊]*[. ,!…]*$|(?<![a-z])(?:leave|ignore|forget|don't touch|don't bother with|skip) (?:all )?(?:the )?(?:other ones|rest|others|everything else)(?: alone| as is| for now| please)*[. ,!…]*$", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // other_objects
            new Regex("(?:\ue001[的吧啊那一只把个件 ,!…;.]*)(?:[诶哎啊嗯呃哦唔不]*不是[, ]+|(?:哦不|不(?=[ ,!…;.])|不不|哎不|啊不|等等?|不对|等会儿?|等一下|错了|啊不是|说错了|选错了|搞错了|改口|哎不是)[ ,!…;.]*(?:换|改|来|要|就|选|挑|换成|改成|是|我的意思|我(?:要|想|说|指)|还是|我选|应该|改选))[^\ue001]{0,18}\ue001|(?:不(?:是|要|想)|别|不要|不用|先不|放弃)(?:要|选|挑|用|弄|做|那个|那台|那样|这次|刚才说的)?\ue001.{0,14}(?:我(?:说|要|指|选|想)(?:说|要|的|找|看|挑|选)*是|换成|改选|改成|应该是|应该用|换一个|来|换|用|选|要|反过来|我指)\ue001|\ue001[.!?,;… ]+(?:no[.,! ]+){1,3}(?:(?:leave|skip|forget|scratch|ignore|not|drop|disregard|cancel|omit) (?:that|it|that one|this one)(?: alone| out| now)?[.!?,;… ]+)(?:.{0,15} )?\ue000 (?:the |that |this )?\ue001|(?:\ue000.{0,28}\ue001.{0,48}|\ue001.{0,18}(?:wait|sorry|meant|actually|oops|rather|instead|er,|uh,).{0,24})\ue001[,.!;… ]+(?:not|instead of|don't|skip|forget|leave) (?:the |that |this )?\ue001(?: one)?[ ,!.…]*$|(?:i (?:was going|meant|intended|planned|wanted) to (?:say|ask for|have|take|choose|pick) ).{0,16}\ue001.{0,14}(?:give me|let's do|i'll take|make (?:it|that)|go with|pick|choose|try|\ue000) (?:the )?\ue001(?: instead| this time| after all| please)*[.! ]*$", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // revoke_choice
            new Regex("(?:^|[ ,.])(?:please )?(?:use |pick |do |give me |try |i'll take |choose |let's (?:try|do) |i mean |go with )?(?:(?:the )?same (?:one|thing) as (?:last time|before)|the one (?:i (?:mentioned|pointed|meant|had|used|said|chose|picked)|over there|from (?:before|earlier)|back there|in (?:there|here))|(?:that|this) (?:one|there|[a-z]{2,20}(?: one)?[, .!]*(?:you know|please|from (?:earlier|before))))(?:[ ,!…;.?\ue002]|$)|^(?:\ue002[ ,]*)?(?:跟|和|还跟|还和|就照|就跟|照)(?:之前|刚才|上回|上次|原来|昨天)(?:的|一样)|(?:我|你|他|她|\ue002)(?:手[上里头中]|边上|旁边|刚才指的|说的|拿着的|指着的|那边|脚边|跟前|面前|桌上|身上|头上)(?:的)?(?:这|那)(?:一|几)?[个台份把卷张只件本条盆根组支罐段棵袋块枚辆种套架盏瓶盘双匹]", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // deictic_answer
            new Regex("从左(?:边|侧|面|手|头)?(?:向|到|往)?右?[数起算边]*第?[一1](?![0-9])|(?:first|1st) (?:one )?(?:counting )?(?:from|on) (?:the |your |my )?left\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // count_left
            new Regex("从右(?:边|侧|面|手|头)?(?:向|到|往)?左?[数起算边]*第?[一1](?![0-9])|(?:first|1st) (?:one )?(?:counting )?(?:from|on) (?:the |your |my )?right\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // count_right
            new Regex("(?:最|靠|偏|正|贴着)[左右](?:边|侧|手|头|面|端|方|起|那|第|的|一)|(?<![a-z])all the way (?:on|over|to|over on) (?:the |your |my )?(?:left|right)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // edge_answer
            new Regex("(?:\\A|[ ,!?.;…—])(?:forget|ignore|disregard) (?:that )?i (?:ever )?(?:spoke|said (?:it|anything|something)|asked)(?:[, ]+(?:thanks|please))?[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // withdraw_speech
            new Regex("(?:\\A|[\ue000\ue001\ue002 ,!?.;…—]|了|吧|只|个|把|(?<!其余)(?<!剩下)(?<!其他)(?<!其它)(?<!别)的)(?:(?:哎呀|哎|那个|算了|算啦|停|等等|等下|等会儿?|不对|不用|别了|不急|不|先|还是|就|都|其实|请)[, ]*){0,4}(?:(?:先|暂时|现在|这次|今天|这回|还是)?(?:停{1,4}(?:下|一下|一停|住|手)?|打住|先不动|没事(?:了|啦)|先?放(?:在)?(?:这|那|这边|那边|原处|一边|那里|这里|回去|着)(?:儿|里)?|不(?:要|用|必|需要|麻烦)(?:了|啦|做了|动了|帮了|你了)|(?:这件事|剩下的|这次)?(?:交)?给?我(?:来|自己|自己来)(?:就行|就好|就可以|动手|处理|搞定|弄|办|做)|我(?:又|已经)?(?:反悔|改(?:了)?主意|改变主意)|(?:刚刚|刚才|前面|上面)(?:的|说的|那句|我说的)?(?:就|都)?当我没说)[了啊哈啦吧哦呀嘛呢呗]{0,3}|别(?:继续|去|动|拿|忙|做|弄|碰|管)(?:了|啦)?)[ !?.…]*\\Z|(?:\\A|[ ,!?.;…—])(?:(?:please|just|hey|actually|sorry|oh|nah|nope|no|on second thought|wait|okay|well|um|uh|but|hang on)[ ,.!]+){0,3}(?:(?:wait|hold|hang)(?: on| up)(?: (?:a |one )?(?:moment|sec|second|minute|bit))?|(?:skip|cancel|forget|ignore|scratch|disregard|drop|undo|withdraw|stop|pause)(?: it| this| that| everything| those| both| (?:the |my )?(?:last|previous|whole) (?:one|bit|part|request|thing|order|command))|(?:on second thought|nah|nope)[, ]+(?:no(?: thanks)?|(?:i'm |we're )?(?:all )?(?:good|fine|ok|okay))|i(?:'ve| have)? (?:take|took|am taking) (?:it|that|everything) back|i(?:'ve| have)? changed my mind|leave (?:it|that|them|both|things|everything) (?:alone|be|as is|where (?:it is|they are))|ignore me|cancel|wait|stop|never ?mind|(?:don't|do not)(?: (?:do (?:that|it|anything)|bother|touch (?:that|it|anything)))?)(?:[, ]+(?:now|for now|for the moment|please|thanks|after all|(?:it(?:'s| is)|that's) (?:fine|okay|ok)|(?:i'll|i will) (?:do|handle) (?:it|this|that)(?: myself)?)){0,3}[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // trailing_veto
            new Regex("(?:^|[,;.!?…—] *)(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:please |just |you (?:can|may) )?(?:scratch|strike|forget|cancel|drop|ignore|withdraw|take back|disregard|undo) (?:it all|that one|that order|my (?:previous|last|earlier) (?:instruction|request|message|order|command)|what i (?:just )?(?:said|asked))|(?:no[, ]+)?(?:keep|leave) (?:both|everything|things|them|it) (?:as (?:it is|they are)|where (?:it is|they are)|alone)|(?:i would|i'd) rather not (?:do|have|try) (?:this|that|it)|(?:you can )?(?:stand down|hold off|hold up|back off)|(?:let's|we (?:can|should)|please) (?:skip|drop|forget|ditch) (?:this|that|it|the whole thing)|(?:no need to|don't bother)(?: \ue000| with| to)? (?:anything|either|either of them)|(?:暂时|现在|目前|这回|这次)?(?:先|还是|就先)?(?:不麻烦你|不劳烦你|不查了|不做了|不用帮忙|别忙了|别管了|先放一放|别继续|不继续)|(?:刚才|刚刚|前面|之前|上面)(?:说的|的)?(?:话|那[句个条项次]|那个要求|那件事|那道命令|那条要求)(?:就|先|全都)?(?:算了|作废|不算|撤回|收回|取消))(?:[ ,]+(?:for now|after all|right now|please|entirely|\ue002|let me think(?: about it)?|i(?:'ll| will) do it))*(?:[了啦吧哈啊哦呀]*)(?:[, ]+(?:\ue002|等我回来|我再想想|我再想一想|我来就好|辛苦了))?[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // withdraw_now
            new Regex("(?<![a-z])(?<!you )(?:would|could|might|can|will|does|did|should|is|was|has) (?:(?:the |a |an |your |my )(?:\ue000|\ue001)|[a-z]{2,24}ing (?:the )?\ue001|\ue000 (?:the )?\ue001)(?:[, ]|$)|(?<![a-z])(?:i(?:'d| would) like to know|i (?:wonder|was wondering) (?:why|when|whether)|i wonder if|are you (?:sure|aware)|do you remember|(?:he|she|they|\ue002) (?:promised|offered|agreed|wanted|tried) to)\\b|(?:这|那|哪)(?:[句段行条]|个词)(?:话|字|消息|指令|命令|文字|提示|要求).{0,16}\ue000.{0,20}(?:[么吗嘛?]|对不对)|(?:要是|如果|假设|假如|万一|设想|举例|比方)(?:我|你|有|让|叫|要|给|可以|\ue001|\ue002).{0,48}\ue000|(?:(?:有几|有多|有没|是不是|有没有|有哪些|怎么样|是啥|咋样|在哪儿|好不好|还在不在|用了多久|代表什么|长什么样).{0,9}[?么吗呢]?|(?:不清楚|想知道|记不清|记不起来|想不起来).{0,10})[!?.]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // conditional_effect
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:就是|这次是|就它|那就是|我说的就是|本轮是|就那|只要|请选|选|挑|要|就|给我|换给我|这两|那两)[^\ue001,.!?]{0,9}\ue001(?:吧|啊|呀|呢|都要|了|优先|才对|一个|那只|就行){0,3}|(?:(?:pick|choose|take|select|get|give me|i choose|i mean|i want|i'll take|let's do|go with|let's go with) )?(?:the |this |that |a )?\ue001 (?:in|at|behind|below|on|by|next to|under|over|beside|between|with|inside|outside) (?:the |a )?[a-z -]{1,22})[ !?.…]*\\Z|(?:(?:^|[ ,.!?…])(?:\ue002[ ,]*)?(?:that |this |the |just |maybe |the one )?(?:\ue001|left|right)(?: one)? (?:(?:would|will|should|could) (?:do|be (?:nice|great|fine|good|perfect))|(?:sounds?|works?|looks?|seems?) (?:for me|like (?:a plan|a good (?:option|choice))|right|fine|good|great|perfect|best)|is (?:the one|fine|my (?:pick|choice)))|(?<![a-z])(?:(?:go|going|stick|sticking|let's go) (?:with|for)|i(?:'d| would| will|'ll)? (?:like|prefer|take|pick|choose|want|mean)|get(?: me)?|give(?: me)?|choose|pick|i say|how about|make (?:it|that)|only|do|do me|let's (?:try|do|take|pick)) (?:the |just |this |that |a )?(?:\ue001|one\\b|nearest|closer|further|farther|farthest|closest)|(?:选|挑|要|指|说|换|想|给我|帮我|来|还是|那就|就先|这回|这次)(?:的|是|来|一下|就|选|用|要|指)(?:那|这|个|只|把|一)?\ue001(?:了|呀|吧|啊)?|(?:选|挑|要|用|拿|给我|整|就|来|先|还是|那就|定|试试|换成)(?:这个|那个|这把|那把|这只|那只)?\ue001(?:[ ,.!]|了|吧|优先|就|好|$)|\ue001(?:一个|那[个件只把]|这[个件只把])?(?:就[够好可行对它是]|也[行成好可]|最好|麻烦了|优先|先[来试拿]|听[着起]来?[挺还不很]|好啦|得了|行了|正好|准没错|可以|没错)|(?:\\A|[ ,.!?…])(?:\ue002[ ,]*)?(?:the |that |this |just |only |one )?(?:\ue001(?: one)?|那一?[个件只把]|这一?[个件只把])(?:[, .!]+(?:then|it is|this time|please|first|for me|for now|thanks|thank you|\ue002|就它了|麻烦了|拜托了|谢谢)){0,3})[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // offer_choice
            new Regex("(?:^|[ ,.!?])(?:(?:你|您)(?:们|现在|刚才|这会儿|还|是不是|已经){0,3}(?:正?在|开始|准备好).{0,12}\ue000.{0,16}(?:么|没|吗|[嘛呢]|\\?)|(?:似乎|好像|看来|看起来|估计)?(?:没法|没办法|不能够|不方便|无法|不可能|不具备).{0,9}\ue000|(?:do you (?:like|prefer|love|think|recall|remember|hate)|i (?:swear|believe)|(?:you )?think (?:the )?\ue001 (?:is|may|could|might|will)|(?:are|were) you (?:currently |still |just )?\ue000) )", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // progress_report
            new Regex("(?<![a-z])(?:(?:that|this|the|a|an) [a-z ]{1,30}(?:of|on|in|under|near|by|next to|below) (?:the )?\ue001 (?:looks?|is|was|sounds?|feels?|has|used to)|(?:i|we) (?:really |(?:quite|kind of|kinda|sort of|absolutely|just) )?(?:like|love|hate|adore|noticed?|remember|saw|miss|admire) (?:the [a-z ]{1,24} (?:on|of) )?(?:the )?\ue001|[a-z]{2,24}ing (?:the )?\ue001 (?:would|could|might|will|can|should|is|was) )|\ue001(?: one)? (?:is |was |has |had |looks? |feels? |sounds? (?!(?:good|fine|right|great)\\b)|smells? |seems? |reminds? |belongs? |tastes? |needs? |costs? )|\ue001(?:[的上里这那边面]*)(?:.{0,8}(?:看[起着上]|听起|听着|摸[起着]|闻[起着]|真[香漂美可好难特亮重旧棒绝大有酷]|好[看酷帅香萌美绝可爱]|太[香美贵便重沉旧大响长矮慢轻亮好]|好像|似乎|好[看美重]极了|有点|居然|竟然|有些|漏水|坏了|褪色|裂了|掉色|变色|在响|在动|不见了))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // property_statement
            new Regex("(?:\\A(?:wait (?:a (?:sec|second|minute)|one (?:sec|second|minute))[, ]+)?|[.!?;…] *)(?:(?:\ue002|hey|okay|now|actually|well)[ ,]*){0,2}(?:(?:please|(?:can|will|would|could) you(?: please)?|let's|could i (?:ask|trouble) you to|can i get you to|would you mind) (?:just |now |quickly |also )?\ue000 (?:the |that |this |a )?\ue001(?: (?:again|for me|for us|please|first|now|today|real quick|right away|as well|when you can))*|(?:请|麻烦|拜托|劳驾|劳烦|能否|能不能|能不能请|方便|能麻烦)(?:你|您)?(?:来|先|顺便|再|也|替我|给我|帮忙|帮我|帮我们|帮咱们|给我们|替我们|把|将|能|请|一下){0,6}(?:\ue000(?:一下|下|个|一遍|一眼|那只|那个|那把|那份)?\ue001|\ue001(?:也|先|再|给我|给|顺便)?\ue000)(?:一下|下|一回|好|了|吧|哈|呗|啊|呀|嘛|啦|好吗|成吗|可以吗|行吗|行不){0,4})[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // renewed_request
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:any chance (?:of |you (?:could|can|would) )|could i (?:ask|trouble|bother) you to |(?:i'd|i would) (?:really )?appreciate it if you (?:could|would) |(?:could|can) you (?:do me |do us )?a (?:quick )?favou?r and )(?:just |please |possibly )?\ue000 (?:the |that |this )?\ue001(?:[, ]+(?:please|if possible|thanks|thank you|for (?:me|us)|\ue002|this time|now|once more|again))*[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:顺便|顺手|另外|还要|麻烦|请|帮忙|帮我|劳烦|拜托|记得)(?:[你您我了呀先也帮忙就下把用再请 ,]{0,10})(?:\ue001[给还也都再先去顺便帮忙]{0,4}\ue000|\ue000[一下那这只个把台张]{0,5}\ue001)(?:了|一下|好){0,2}[吧哈啊呀呗啦嘛][ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // polite_framing
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:这回|那就|就|要|我要|那|先|还是|那个|那只|那把|这把|这个|这只|我选|我指的是|我挑|我想要|我说的是|选|请|给我|麻烦|拜托|劳驾)[, ]*){0,4}(?:\ue001|(?:最|在|靠|左手|右手|正|偏){0,2}(?:左|右)[手边侧面方的头]*(?:那个|那只|那件|那台|那把|那边|那种|这一只|这个|这个的)?|(?:离|靠|最靠)[你我](?:最近|最远|那只|最近的|近一点|远一点|近一些|远一些)(?:的|那个)*)(?:[的啊吧呀哈啦呗哦]|那个|好了|就好|这一只|那一只|那一个){0,5}(?:[,! ]+(?:\ue002|谢谢[你您啦啊]*|辛苦[你您啦啊了]*|麻烦了|(?:别的|其他的?|其它的?|其余的?|剩下的?)(?:都|就|先|暂时)*(?:不要|不管|不用管|不用|放着|别动|算了)[了吧啊]*))*[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:just |only |the |i'll take |i want |let's (?:do|try|go with) |please ){0,3}(?:\ue001(?: one)?|(?:one )?(?:to (?:your|my|the) (?:left|right)|(?:nearest|closest|furthest|farthest)(?: to| from)? (?:you|me)))(?:[, .!]+(?:(?:if (?:it(?:'s| is)|that(?:'s| is)) (?:okay|ok|fine|all right|alright)|if (?:you (?:could|can)|possible|you don't mind|that's doable))|nothing else|no others|and no other|for (?:me|now)|please|thanks|thank you|appreciate it|\ue002|(?:i'm )?curious (?:what|how) [a-z ]{1,27}))*[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // narrow_reply
            new Regex("\ue001[^\ue001]{0,25}(?:口误|说岔|说拧|嘴瓢|选错|按错|说错|搞反|认反|打错|搞错|让我重选|重来|重新选|选反|抱歉|不好意思|不对|哦不|我的意思是|其实我想|我想说|我指的是|我选的是|我要的[是就]|应该是|还是换|改主意|换成|改成|改选|\\b(?:sorry|i (?:meant|mean)|my (?:mistake|bad)|wrong (?:way|one|order|item)|oops|whoops|correction|change (?:my (?:choice|pick)|that|it) to|on second thought|make (?:that|it)|the other way (?:round|around))\\b)[^\ue001]{0,28}\ue001(?:[ ,]*(?:那个|那把|那一只|吧|呀|啊|才对|才是|就好|instead|please|thanks|rather|one|\ue002))*[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // final_repair
            new Regex("第[ ]*(?:[一二两三四五六七八九十百零〇]+|[0-9]+)(?![一二两三四五六七八九十百零〇0-9]|次|天|(?:场|轮|回|组|关|局|段)[了啦啊呵吧哈][,.!…])|(?<![a-z0-9])(?:[0-9]+(?:st|nd|rd|th)|(?<!a )(?<!one )second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth|twentieth)(?![a-z0-9]| (?:time|ago|later|thought|thoughts|guess)\\b)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // counted
            new Regex("(?<!往)(?<!向)(?<!到)从?左(?:起|(?:边|侧|手|面|头)?(?:往|向|到)右(?:数|看|算)?|(?:边|侧|手|面|头)?(?:数|算)(?:起|过来)?)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // order_left
            new Regex("(?<!往)(?<!向)(?<!到)从?右(?:起|(?:边|侧|手|面|头)?(?:往|向|到)左(?:数|看|算)?|(?:边|侧|手|面|头)?(?:数|算)(?:起|过来)?)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // order_right
            new Regex("(?:a|one|just a|wait a|spare a|give me a|hold on a) second(?:[,.! ]|$)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // literal_second
            new Regex(" (?:this|the next|next|the last|our next|our last) stop[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // transit
            new Regex("(?:^|[,;.!?…— ]+)(?:(?:wait|nope|oh|actually|never mind|nah|no|okay|um|please|really|just)[, ]+){0,3}(?:i (?:didn't|did not|don't|do not) mean (?:it|that|that request)|i(?:'ll| will) (?:do (?:that|it)|handle (?:that|it)|take (?:that|it) from here)(?: myself)?|let(?:'s| us) not(?: do (?:that|it))?|(?:just |only |i(?:'m| am| was) (?:just |only )?)?(?:kidding|joking|messing (?:about|around)|teasing)|(?:don't|dont|do not)(?: (?:touch|do|move|try|take|change|start|continue|make)(?: (?:that|it|this|a thing|anything))?)?|(?:wait|hang on|hold on)(?: (?:a |one )?(?:sec|second|moment|minute))?|stop|no more|no thanks|never ?mind|scrap (?:it|that))(?:[ ,]+(?:again|please|now|yet|for now|anymore|thanks|thank you|\ue002|though|really|actually|after all|okay|fine|right now)){0,3}[ !?.…]*\\Z|(?:^|[\ue000\ue001\ue002 ,!?;.…—])(?:(?:等等|不|不用|算了|算啦|先|那|暂时|还是|别|就|请|哎|哎呀|都|现在|你|这次)[, ]*){0,4}(?:(?:我|我只|我就是|我是|我只是)?(?:说错了|开玩笑|开个玩笑|说着玩|说说而已|闹着玩|逗你玩|逗你呢|没说要你[做弄拿动管碰]|没让你[做弄拿动管碰])|住手|打住|停手|停|别|别忙|不要|不用|不必(?:麻烦)?|不要[动管碰弄做]|搁着|放着|不要再[动管碰弄做]|别再[动管碰弄做])(?:着|玩|就好|就行|而已|的|呢|啦|哈|啊|吧|呀|嘛|了){0,4}(?:[, ]*(?:谢谢|麻烦了|\ue002))?[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // spoken_veto
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:[一-龥]{1,5}|\ue002)(?:刚|刚才|刚刚|上次|刚刚还|之前|当时)?(?:问了?我|对[我你他她]说|说过吗|说[你我他她]?要|建议|表示|曾说|以为|提议|告诉我|(?<!没)说(?!的)[, :]*|让你|叫你)|(?:我说过吗|假如|如果|是否|我不希望你|是不是你说|你是不是说|千万不要|他要|她要|我听说))[^\ue002]{0,48}(?:\ue001|\ue000)|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:did (?:you|she|he|they|we|i) (?:ever |really |just )?(?:say|tell|give|ask)|(?:she|he|they|we|you|(?:my|the) [a-z]{1,18}) (?:suggests?|suggested|insists?|insisted|ordered|asked|believes?|wanted|mentioned|claims?|claimed|says?|said|thought|thinks?)|i (?:never|didn't|did not) (?:say|said|ask|asked|tell|told)|i (?:asked|wanted|told|need) (?:her|him|them|somebody|someone) to|do not(?: |,)(?=\ue001|\ue000))(?= |\ue001|\ue000)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // speech_source
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:let's |let us |(?:can|could|shall|should) we (?:just )?|please |i(?:'d like| want) to )?(?:scrap|scrub|cancel|call off|forget|drop|abandon|scratch|ditch|skip|retract|withdraw|put off|pass on) (?:it|that|this|everything|the whole thing|(?:that |the |my )?(?:last |previous |whole |entire )?(?:idea|thing|plan|request|order|command|choice|one|job|task|lot)|about (?:that |this |it |it all |doing |\ue000 |[a-z]+ing )?(?:any(?:thing)?|every(?:thing)?|it|that|this|the whole thing))(?:[, ]+(?:altogether|after all|for now|for today|please|thanks|okay|ok|\ue002)){0,3}[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:等一下|等一等|等会儿?|等下|等等|停一下|等我一下|慢着|先等等|停|停停)[ ,.!…]*)?(?:先|暂时|现在|这回|今天|这次|暂且)?(?:别|甭|不要|不用|不必|不)(?:急着|再|去|忙着|急于|给我|替我|帮我|把\ue001)?\ue000(?:\ue001)?[了啦哈啊吧]*(?:[,! .…]+(?:我|让我|等我|先让我)(?:还|先|再|自己|想|要|得|来){0,3}(?:想|看|问|弄|听|查|比较|弄清楚|决定|考虑|试)[^\ue000\ue001]{0,42})?[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:这个|那个|这次|这回|\ue001)?(?:\ue000|这一步|这件事|这个|那件事|那一步)(?:就|还是|暂时|先|这次){0,3}(?:免|免掉|不必|省|算|别做|略过|跳过|不用|省掉|不需要|不做|不弄|不干)(?:了|啦|吧|哈|啊|咯|喽|呀){0,3}|(?:这次|今天|现在|这回|先|暂时)?不(?:要|用|必)?(?:\ue000|[一-龥]{1,4})[了啦])(?:[,! .…]+(?:先这样|谢谢|谢谢你|多谢|麻烦了|不用了|谢谢啦|谢了|\ue002)){1,2}[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:\ue001)?\ue000(?:就|还是|暂时|先|这次){0,3}(?:免|免掉|不必|省|略过|跳过|省掉|不用|不需要)(?:了|啦|吧|哈|啊|咯|喽|呀){1,3}[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // withdraw_turn
            new Regex("(?:上(?:一|两|几|个)(?:次|回|趟|天|星期|月|周)|前(?:几|一|两|段|些|些个)(?:天|年|次|回|阵|周|日|晚|个月|时间)|上周|上个月|那一天|那天我|当时我|我当初)[^,?.!;]{0,30}\ue000|(?:[帖贴]子|[视短]频|留言|记录|新闻|传闻|攻略|教程|说明|日记|书上|报纸|聊天里|记录里|视频里|评论区|评论里|论坛上)(?:上|里|中)?(?:有(?:人|个)?|他|她|就|还|又|也|明明)?(?:提到|说|写|提过|讲|表示|建议|告诉|教|演示|说过)[^?.!;]{0,36}\ue000", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // recorded
            new Regex("(?:忘了|记不得|不记得|没记住|搞不清|分不清|想不起|不确定|想不起来|不知道|没决定|没想好|没选好|没挑好|没看清|还没选|看不出来)(?:它|了|是|到底|该|要|究竟|应该|选|挑|\ue000){0,4}(?:哪|谁|什么|啥)|(?:名[字称]|叫啥|叫[什么谁]).{0,8}(?:忘了|没想起|想不起|不记得|记不[得起])|(?:选|挑)(?:这|那)[张只把本块件个条台副].{0,22}(?:我指|我手指|我指着).{0,10}哪|\\b(?:i (?:haven't|have not|can't|cannot|don't|do not|can't yet) (?:decided|decide|pick|tell|choose|know|remember)|(?:don't|not|still not) (?:really |quite )?sure|i(?:'d| would) need [^.!?]{1,35}to (?:know|decide|see|tell)|can i (?:pick|choose)) (?:on )?(?:which|what|who)\\b|\\b(?:could|would|can|will) you (?:please )?\ue000 (?:one|any) of (?:them|these|those)(?: for me)?[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // unresolved
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:那|这回|这次|现在|今天|肯定|当然|还是|那就|首先|直接|就|一定|得|我|咱们|想|要|应该|麻烦|请){0,6}(?:用|选|挑|拿|选中|选择|要|决定选|请给|给我)(?:个|那个|这个|这只|那只|那张|这张)?[《【]?\ue001[》】]?)(?:那个|这个|这只|那只|那个吧|那张|这张|呀|吧|啦|哈|啊|嘛|呗|了|最好){0,3}(?:[,! ]+(?:谢谢|麻烦|辛苦|谢啦|拜托)[了你啦哈啊]*|[,! ]+\ue002)?[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:the |that |this |my |a )?\ue001(?: (?!is |was |not |never |nothing |or |no |if |nor |only )[a-z][a-z-]{0,15})?(?: (?:will|would|should) (?:work|do|be (?:good|fine|great|ideal|perfect|nice))(?: (?:fine|nicely|perfectly|well|great|for me|just fine|this time))?|(?: is|'s) (?:(?:the (?:one|item) )?(?:that )?|what )i(?:'m interested in| am interested in| want| wanted|(?:'d| would) like| mean| meant| choose| pick| asked for)|[, ]+(?:without (?:a|any) doubt|no (?:doubt|question)|if (?:that's|that is|it's|it is) (?:possible|an option|available|allowed)|for sure|definitely|please|thanks))(?:[, ]+(?:please|thanks|then|\ue002))?[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // explicit_preference
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:i'll|i will|we'll|we will) (?:have|take|go for|choose)|i (?:choose|want|pick)|give me|please|i'd like) (?:the |whichever )?(?:(?:one|thing|item) )?(?:nearest|closest|furthest|farthest)(?: to| from)? (?:me|you)(?:[, ]+(?:please|thanks|\ue002))?[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?as far (?:over )?to the (?:right|left) as (?:it|you|we|i)(?:'ll| will| can)(?: let (?:me|us|you))?(?:[, ]+(?:please|thanks|\ue002))?[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:can|could|may) i (?:see|try|have|get|use|take|choose|watch) (?:the |that )?[a-z-]{1,16} (?:nearest|closest|furthest|farthest)(?: to| from)? (?:me|you) \ue000(?:[, ]+(?:please|thanks|\ue002))?[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // plain_spatial
            new Regex("[,!?.;…— ]+(?:[啊哎唉呃噢哦]?说(?:岔|错|反|拧|串|漏|混)了|(?:我|让[我咱])?(?:重新|重|再)(?:说|讲|来)(?:一次|一遍|下|过))[,!?.;…— ]+(?:我|想|要|请|麻烦|你|先|给|帮我|把|替我|就|直接){0,5}(?:\ue001(?:做|给|来|先|再)?\ue000|\ue000\ue001)(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛){0,5}[ !?.…]*\\Z|[,!?.;…— ]+(?:oops|actually|no|wait|nope|scratch that|that was wrong|hang on)(?:[,!?.;…— ]+(?:sorry|wait|no|oops|i (?:was |just )?(?:read|reading|looking at|saw) (?:the )?wrong [a-z]+)){0,2}[,!?.;…— ]+(?:(?:(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind) )?(?:just |now |quickly )?\ue000 (?:the |that |this |my |a )?\ue001(?: (?:again|for me|for us|please|first|now|right away))?|(?:it's |it is )?(?:the |that |this |my |a )?\ue001 (?:that )?i (?:want|meant|meant you|need) to \ue000)[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // restart
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:把|给|帮我把|请把|麻烦把|请给|帮我给|先把|替我把|替我给|麻烦你把|请你把|将)\ue001(?:也|先|再|给|顺便|帮忙|给我)?\ue000|\ue001(?:做个|也|再|来个|先|给我)?\ue000)(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛){0,5}[,!.…]+(?:免得|省[得的]|这样[我你]|这样就|以免|看看?|瞧瞧?|好让|让我看|方便[我你]|我[好想要]|我没|要不然|不然|会不会)[^\ue001\ue000]{1,58}[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind) )?(?:just |now |quickly )?\ue000 (?:the |that |this |my |a )?\ue001(?: (?:again|for me|for us|please|first|now|right away))?(?:[.?! ,]+(?:i've|i have|we've|we have) (?:never|always|only) (?:seen|heard|noticed|wanted|wondered|used|known|tried|tested)|(?: and |[.?! ,]+(?:so |then |and )?)(?:see if|let's see|let me see|check if|find out if|see whether|we can see|we'll see|i can see)|[,!?. ]+(?:so (?:that )?(?:i|we) can|in order to|because (?:we|i))) [^\ue001\ue000]{1,58}[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // reason_clause
            new Regex("\ue001[^\ue001\ue000.!?]{0,40}[,?!…;.]+(?:咱们?|我|你)?(?:也|再|来|先|请|麻烦|不如|给我|顺便|帮我|你给|就|能不能|能否|可不可以|能|可以|直接|请你){0,4}\ue000(?:一下|下|试试|看看|一遍|一回|一次|给我看看|让我看看|一下试试|一回看看)(?:(?:让我|给我)?(?:比较|比较一下|对比|对比一下|对比对比|比对|比比|看看|试试))?[吧呀啊呗哈嘛]?[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:can|may|could) i (?:just )?\ue000 (?:the |that |this |my |a )?\ue001(?:[, ]+(?:\ue002|please|now|again|next|this time))?[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:i(?:'m| am| was)|we(?:'re| are| were)) (?:looking for|going for|trying for|aiming for|trying to (?:get|make|create|find)) [^\ue001\ue000.?!]{1,42}[.!?,]+ (?:make (?:the |that |this |my |a )?\ue001 \ue000|(?:(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind) )?(?:just |now |quickly )?\ue000 (?:the |that |this |my |a )?\ue001(?: (?:again|for me|for us|please|first|now|right away))?)[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // direct_close
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?(?:给|帮|麻烦|请)?(?:我|咱们?|我们)(?:都|还|也|就|现在|先|再|正好|特别|只)?(?:想|想要|需要|要|希望)(?:那|就|先|现在|得|要|想|也|顺便|再|帮忙|帮我|替我|给我|能不能|请你|麻烦|请){0,5}\ue000[, .…]*(?:就|还是|用|选|是|看|那个|这个)?\ue001(?:那|这)?(?:[只台本段张件条个把种对盆块盒批幅组款盏场节次回]|的|吧|呀|呗|好|啦|啊|哈){0,4}[ !?.…]*\\Z|\\A(?:\ue002[, ]*)?(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?(?:\ue002[, ]*)?\ue001(?:我|咱们?|我们)(?:都|还|也|就|现在|先|再|正好|特别|只)?(?:想|想要|需要|要|希望)(?:那|就|先|现在|得|要|想|也|顺便|再|帮忙|帮我|替我|给我|能不能|请你|麻烦|请){0,5}\ue000(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛){0,5}[ !?.…]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // short_direct
            new Regex("(?:刚[刚才]|前面|上[一个条次]|这[次条个]).{0,14}(?:指令|请求|命令|操作|要求|那句话|那句|那个)(?:你|给我|帮我|替我|麻烦|请|先){0,3}(?:撤回?|收回|作废|取消|忽略|不要执行|别执行)|\\b(?:withdraw|retract|discard|ignore|undo|cancel) (?:that|this|the|my) (?:last |previous )?(?:[a-z]+ |\ue000 )?(?:request|command|instruction|selection|operation)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // retract_request
            new Regex("\\A(?:\ue002[, ]*)?(?:先|还是|算了[, ]*)?不\ue000了?[, ]*不\ue000了?[吧啊啦嘛哈]?(?:$|[,!.…;])|\\A(?:\ue002[, ]*)?(?:(?:no|nope|nah)[ ,]+){2,}(?:don't\\b|leave\\b|no\\b|stop\\b|cancel\\b)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // repeat_refusal
            new Regex("\\A(?:\ue002[, ]*)?(?:还是|先|就|咱们?|我|你){0,3}(?:不|别|不用|不必)\ue000(?:这个|那个|它)?了[啊吧哈]?(?:[,!.…;]|$)|[,!.…;](?:这次|现在|先|那就|还是|就|已经){0,3}(?:不用|不必|无需)(?:再|你|麻烦|帮[我忙]?|给我){0,3}(?:\ue000|[一-龥]{1,3})了[啊吧啦哈]?[.!…]*$", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // single_refusal
            new Regex("\\A(?:\ue002[, ]*)?(?:please )?\ue000 (?:[a-z][a-z'-]{0,19} ){0,3}[a-z][a-z'-]{0,19}[,;.!] *(?:no|i mean|sorry|i meant|make it)[,;.!] *(?:the |that |this )?\ue001(?: please)?[.!… ]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // new_object
            new Regex("\ue001(?:好呢?|[呀啊嘛吗])?还是(?:要|选|用|那个|这个|\ue000){0,2}\ue001(?:好呢?|来着|[呢吗呀啊嘛]|更[好合]|合适|\\?)|\\b(?:which (?:one )?(?:was|is) it|(?:was|is) it|do (?:we|i) want|should (?:we|i) (?:use|choose|pick))\\b.{0,36}\ue001.{0,16}\\bor\\b.{0,16}\ue001", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // choice_question
            new Regex("(?:\ue000.{0,38}\ue001|\ue001.{0,38}\ue000).{0,14}(?:的是|的是不是|的是哪|的叫|的是谁|在哪|要等|得等)(?:多少|几[号点时次个分钟]|哪|谁|什么|叫啥)|(?:怎么算|算不算|是否算|能不能算).{0,22}(?:\ue001|\ue000)|(?:\ue000|\ue001).{0,22}(?:算不算|算什么)|\\b(?:who|which|whose|how (?:many|much|long))\\b.{0,18}\\b(?:said|says|mentioned|wanted|ordered|chose|told|asked)\\b.{0,62}(?:\ue001|\ue000)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // slot_question
            new Regex("\\A不[一-龥]{1,3}不[一-龥]{1,3}(?:$|[,.!;])", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // echo
            new Regex("\\b(?:either|both|between|or(?! rather)|which|undecided|torn|can't decide|cannot decide|not sure|still deciding|should(?:n't)? (?:we|i)|could (?:also )?be)\\b|或[者是]|要不要|要不|哪[个一只项种张件位台]|没想好|没决定|拿不准|还在想|犹豫|两个都|可能|也许", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // choice_cue
            new Regex("\\b(?:if|unless|when(?:ever)?|once|until|before|after|otherwise|every time|in case|said|says?|saying|read(?:s)?|told|asks?|asked|asking|heard|quote|repeat|remind|tells?|wrote|type|example|command|request|order)\\b|假[使设如]|要是|如果|一旦|等[我你他她到\ue001]|说|写|喊|转述|提示|告诉|提醒|问[你我]|有人|想知道|听清了", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // narration
            new Regex("\\A(?:\ue002 *)?(?:(?:please )?(?:don't|do not|never|stop|cancel|no|not|ignore)\\b|(?:请|先)?(?:别|不要|不许|不用|不必|忽略))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // refusal
            new Regex("\\A(?:\ue002 *)?(?:\\b(?:i|we|it|this|that|something|how|what|where|why|getting|was)\\b|我|没|怎么|刚[刚才]|好像|有点|看不|看起来|感觉|时间|不太)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // speaker
            new Regex("\\A(?:\ue002 *)?(?:请|你|麻烦|劳烦|拜托|帮|替|给|把|将|先|顺便|快|赶紧|能|就|再|\ue000|\\b(?:now|please|can you|could you|would you|will you|let's|then|just|go ahead)\\b)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // focus
            new Regex("\\A(?:\ue002 *)?(?:请|先|麻烦|你|帮|替|给|那就|再|就|快|赶紧|\ue000(?:一下|一遍|一次|下|吧))|\ue000 (?:it|that|this)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // resume_scope
            new Regex("\\A(?:\ue002 *)?(?:(?:please |just |let's )?(?:cancel|abort|stop|never ?mind|forget about|leave (?:it|both|everything) (?:alone|for)|(?:do not|don't) (?:do|go|start|touch|move|continue|proceed)|(?:we|i) can do (?:it|that) later)\\b|(?:两个|啊|先|你|都|还是|就){0,3}(?:别[弄动碰做]|别管了|打住|停手|停止|算了|算啦|撤[销回]|取消|我收回|我自己来))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // final_stop
            new Regex("\\A[^\ue001\ue000,:;.!?…—]{0,52}\\b(?:say(?:s|ing)?|said|tell(?:s|ing)?|told|ask(?:s|ed|ing)?|report(?:s|ed)?|shout(?:ed)?|yell(?:ed)?|wrote|reads?|texted|typed|posted|advised|warned|announced|insisted|instructs?|prompts|displays|suggested|requested|reminded|dictated|repeated|called|wrote down|(?:i|we) (?:just |suddenly )?(?:remember(?:ed)?|recall(?:ed)?))(?: (?:to|at|for|me|you|us|them|him|her|this|that|the following|aloud|again)){0,2}[,:;.!?…—]+ *|\\A(?:the|an?|my|his|her|their|this|that) (?:[a-z]+ ){0,2}(?:prompts?|messages?|memo|lines?|recording|voice|note|manual|warning|button|label|quote|poster|example|words?|instructions?|question|passage)(?: (?:is|was|are|were|will be|plays|goes(?: like this)?|just popped up)){0,2}[,:;.!?…—]+ *|\\A[^\ue001\ue000,:;.!?…—]{0,52}(?:[讲说写喊]|转[述告达]|叮嘱|交代|提醒|提过|告诉|建议|通知|听[到见]|记得|复述|想知道|想学|想问|问[我你]|打字|[印标]着|有人发|发消息|[字句]是|一句话|提示是|消息是|例子|字幕弹出|(?:系统|游戏|菜单|上面)提示|显示)(?:[道过着了我你他她的]|一遍){0,2}(?:如下|是这样|是)?[,:;.!?…—]+ *", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // speech_frame
            new Regex("\\A(?:\ue002[, ]*)?(?:\\b(?:if(?! (?:possible|you|it|that))|unless|once|until|when(?:ever)?|after(?! all)|before|otherwise|later|tomorrow|as (?:soon|long) as|in (?:case|the event|a few)|(?:at|by|on) (?:dawn|sunrise|sunset|nightfall|next|the next)|the moment|every time)\\b|(?:要?等(?!等|会|一下|下|得|不及|了)|如果(?!方便|可以|你|没问题)|假[使如设]|一旦|万一|除非|只有|到时|到那|哪天|有朝一日|到?下[个一回次]))[^\ue000,:;.!?…—]{0,64}[,:;.!?…—]+ *", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // future_frame
            new Regex("\\A(?:\ue002[, ]*)?(?:(?:please )?(?:don't(?: do (?:it|that))?|do not|never|ignore (?:it|that|this)|forget (?:about )?(?:it|that)|not (?:now|right now)|i (?:don't|didn't|did not) (?:agree|consent)(?: to this)?)\\b|(?:先|请)?(?:别|不许|不要|忽略|没准|不必)(?:碰|做|动|操作|执行)?)[,:;.!?…—]+ *", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // countermand
            new Regex("\ue001[^\ue001]{0,52}(?:\\b(?:or(?! rather)|maybe|perhaps|possibly|not sure|undecided|torn between|should(?:n't)? we)\\b|或者|或是|要不(?!是)|要不要|还在想|没决定|不确定|说不定|也许|可能)[^\ue001,:;.!?…—]{0,26}\ue001[^\ue001\ue000]*\\Z|\ue001[^\ue001\ue000]{0,32}(?:没[有想选]?好|没决定|还没想好|不确定|拿不准|犹豫|\\b(?:can't decide|still undecided|not sure)\\b)[^\ue001\ue000]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // tentative_target
            new Regex("[,:;.!?…—]+ *(?:(?:what|where|why|whose|how|is|was|has|have|does|did|are|could it be) [^\ue001,:;.!?…—]{0,32}\ue001|(?:i|we|you) (?:wasn't |was |were |am |are |don't |can't |cannot |didn't )(?:talking|asking|looking|thinking|like|see|find) [^\ue001,:;.!?…—]{0,16}\ue001|(?:the |my |that |this )?\ue001 (?:is|was|looks?|seems?|would be|has) (?!(?:what i|the one i|fine|great|good|perfect|nice)\\b)|(?:怎么|为啥|为什么|你有没|我在说|我不喜欢|找不到|那是|你是不是)[^\ue001,:;.!?…—]{0,14}\ue001|\ue001(?:[的上里]*)(?:[看听]起|看着|好像|有点|到底|还在|怎么|为什么|是[干谁啥什]|修好|都|昨天))[^\ue001\ue000]*\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // postscript
            new Regex("\ue001[^\ue001]{0,64}(?:\\b(?:i (?:actually |really )?(?:meant|mean)(?= [a-z])|make (?:that|it)|i'd rather|replace (?:that|it) with|rather than|scratch that[, ]+|(?:actually|no|sorry|my mistake)[, ]+(?:it'?s |the |i |that |let's |wrong |my |wait |on |[a-z]{2,}(?=[.?!]|\\Z))|change (?:that |it )?to|switch (?:to|it to)|instead (?:of|try)|on second thought|(?:o+ps|whoops|uh|no)[, ]+(?:wrong|my bad|wait|i need))\\b|[,;.?!…—]+ *(?:欸|诶|哎|哦|噢|呃|我|啊|呀|哎呀|抱歉|对不起|嗯|等等|等下|把名字){0,4}(?:(?:弄|看|说|选|听|记|认|写|喊|搞|报|念|打|按|点|读)(?:错|岔|反|混|串)|(?:不好意思|抱歉|对不起)[,!.… ]+(?:是|我想|应该|要)|改[成为]|换[成为]|嘴瓢|不[不对是]?[,!.… ]+[一-龥\ue000])|不[是对][,!.… ]*(?:\ue000的?|应该)?是|(?:不对|不是|说反了|换成|改[为成]|搞错了)[,!.… ]*(?:我)?(?:要|是|换|选|该|应该|还|再))[^\ue001]{1,68}\\Z|\ue001[^\ue001]{0,42}(?:不[是对]|[, ]no[, ])[^\ue001]{0,14}是[^\ue001,.!?…;]{1,16}(?=[.!?,…;]|\\Z)[^\ue001]{0,42}\\Z|\ue001[^\ue001]{0,48}(?:不对|说[错反]了|换成|改[为成]|错了)[^\ue001]{1,28}[,.;!… ]*\ue001(?:还|留|先|不|给|刚|就)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // unbound_repair
            new Regex("\ue001[^\ue001]{0,48}[,.;!?…—]+ *(?:please |can you |could you |you )?\ue000 (?:the|that|this|a|my) (?![^\ue001.!?;,]{1,28} (?:of|on|for) (?:it|that)\\b|one(?: |$)|same(?: |$)|other(?: |$))[^\ue001,.!?; ]{2,32}[^\ue001]*\\Z|\ue001[^\ue001]{0,30}[,.;!?…—]+ *(?:请|麻烦|你|再|先|帮忙|帮我|替我|现在|还是|那就|就){0,4}\ue000(?!一下|一点|一次|下|一遍|一回|一个|看看|交给|让我|完|它|那[只个]|这[只个]|给我|我看|了|吧|哈|呗|呀|啊|吗|出来|就|好)[一-龥]{2,20}[^\ue001]*\\Z|\ue001(?:我来|让它|给我|留着|留下|先留|不用|算了|归我|别管)[^\ue001]{0,40}[,;.!?…—]+[^\ue001]{0,8}\ue000[^\ue001,.!?;]{1,20}[^\ue001]*\\Z|\ue001[^\ue001]{0,16}[,;.!?…—]+[^\ue001]{0,35}\ue000[^\ue001,.!?;]{1,16}[,;.!?…—]+\ue001(?:让它|留着|先留|我来|别|不用)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // unbound_clause
            new Regex("\\b(?:the|that|this|a|an|my|our|your) (?!(?:one|ones|thing|item|object|target|option|choice|side|end|other|same|hand|only|next|front|back|middle|very|left|right|far|near|closest|f[au]rthest|nearest|first|second|third|last|top|bottom|screen|way|lot|two|rest|farther|further|little|bit|view|position|place|direction|camera|reticle|crosshair|crosshairs|point|pair|row)\\b)[a-z][a-z'-]{1,25}\\b[^\ue001\ue000.,!?;]{0,58}(?:\\bto (?:my|your|the) (?:left|right)\\b|\\b(?:on|at) (?:my|your) end\\b|\\bup close\\b|\\bover (?:there|here)\\b|\\bon (?:the|your|my) (?:left|right)\\b)", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // unknown_anchor
        };
        static readonly byte[] Defaults = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
        static readonly long[] Index =
        {
            32, 36, 1, 8, 21, 29, 32, 33, 37, 38, 52, 54, 56, 57, 58, 59, 60, 62, 63, 65, 66, 68, 76, 77,
            78, 87, 88, 90, 97, 98, 99, 100, 101, 112, 113, 122, 136, 143, 33, 14, 35, 57, 58, 62, 63, 75, 76, 77,
            113, 119, 136, 137, 138, 140, 34, 2, 1, 34, 39, 3, 1, 34, 68, 44, 15, 35, 38, 57, 58, 62, 63, 75,
            76, 77, 113, 119, 136, 137, 138, 140, 46, 15, 35, 38, 57, 58, 62, 63, 75, 76, 77, 113, 119, 136, 137, 138,
            140, 58, 4, 136, 137, 138, 140, 59, 7, 57, 58, 63, 136, 137, 138, 140, 63, 7, 55, 63, 75, 136, 137, 138,
            140, 105, 10, 3, 33, 53, 68, 69, 78, 101, 111, 120, 132, 8212, 4, 136, 137, 138, 140, 8216, 1, 1, 8217, 1,
            1, 8220, 2, 1, 34, 8221, 2, 1, 34, 8230, 6, 113, 119, 136, 137, 138, 140, 12300, 2, 1, 34, 12301, 2, 1,
            34, 12302, 2, 1, 34, 12303, 2, 1, 34, 19978, 3, 44, 64, 122, 19979, 1, 134, 19981, 9, 27, 28, 30, 53, 87,
            90, 96, 113, 128, 20004, 1, 13, 20026, 1, 52, 20030, 1, 52, 20040, 1, 51, 20063, 1, 80, 20102, 3, 33, 88, 124,
            20182, 3, 1, 32, 52, 20219, 1, 50, 20320, 8, 20, 50, 52, 59, 100, 104, 133, 134, 20457, 1, 13, 20551, 2, 32,
            130, 20572, 6, 0, 6, 53, 81, 96, 111, 20808, 3, 44, 133, 134, 20854, 1, 12, 20877, 4, 83, 118, 133, 134, 20889,
            1, 130, 20960, 2, 2, 127, 21018, 5, 4, 23, 33, 122, 132, 21035, 13, 7, 30, 31, 53, 81, 89, 90, 96, 111,
            113, 131, 135, 142, 21069, 1, 32, 21247, 1, 7, 21478, 2, 12, 50, 21483, 2, 52, 115, 21491, 8, 16, 49, 64, 70,
            71, 94, 104, 108, 21516, 1, 32, 21517, 1, 115, 21543, 5, 3, 44, 88, 103, 134, 21548, 1, 34, 21568, 1, 103, 21591,
            2, 3, 103, 21643, 1, 55, 21679, 1, 88, 21681, 2, 52, 121, 21704, 2, 88, 103, 21738, 10, 2, 4, 24, 25, 50,
            55, 98, 115, 127, 129, 21834, 2, 88, 103, 21861, 3, 2, 4, 115, 21862, 2, 88, 103, 21898, 2, 52, 130, 22043, 1,
            103, 22312, 1, 29, 22905, 3, 1, 32, 52, 23427, 4, 1, 32, 50, 52, 23436, 1, 52, 23558, 1, 133, 23601, 4, 44,
            50, 133, 134, 24038, 9, 15, 49, 64, 70, 71, 72, 94, 104, 107, 24110, 3, 42, 133, 134, 24149, 1, 55, 24403, 1,
            32, 24555, 2, 133, 134, 24744, 2, 20, 100, 25105, 10, 19, 21, 33, 52, 62, 81, 96, 104, 121, 132, 25110, 1, 129,
            25163, 1, 17, 25226, 1, 133, 25384, 1, 17, 25442, 1, 12, 25764, 3, 53, 56, 135, 25913, 1, 141, 25918, 1, 96, 26049,
            1, 17, 26152, 1, 23, 26159, 3, 2, 52, 141, 26242, 1, 53, 26367, 2, 133, 134, 26377, 1, 51, 27599, 1, 13, 27809,
            2, 87, 132, 29992, 1, 54, 29997, 2, 53, 113, 30340, 2, 52, 91, 30475, 1, 29, 31163, 2, 46, 47, 31532, 1, 106,
            31561, 5, 1, 6, 32, 33, 130, 31639, 4, 6, 26, 41, 81, 32473, 2, 133, 134, 33021, 1, 133, 34892, 1, 3, 35201,
            1, 52, 35753, 1, 52, 35828, 5, 51, 52, 118, 130, 141, 35831, 2, 133, 134, 35841, 6, 2, 4, 32, 74, 115, 127,
            36523, 1, 17, 36807, 3, 33, 52, 55, 36817, 2, 17, 47, 36825, 9, 17, 19, 44, 50, 51, 91, 98, 99, 122, 36828,
            2, 18, 46, 37027, 6, 12, 44, 50, 91, 98, 99, 37117, 3, 48, 80, 81, 37325, 1, 118, 38190, 1, 55, 38382, 2,
            52, 130, 38431, 1, 32, 38500, 1, 12, 38543, 1, 13, 38750, 1, 12, 57344, 25, 2, 3, 5, 9, 31, 38, 44, 45,
            57, 61, 63, 68, 69, 73, 78, 79, 84, 87, 98, 100, 102, 112, 113, 114, 133, 57345, 35, 2, 3, 5, 9, 10,
            11, 31, 37, 38, 39, 44, 45, 57, 60, 61, 64, 68, 69, 78, 79, 85, 86, 87, 90, 99, 101, 102, 104, 105,
            112, 116, 120, 139, 141, 142, 57346, 3, 1, 20, 52, 2154496, 2, 52, 53, 2883616, 2, 75, 82, 6881312, 9, 1, 4, 33,
            42, 68, 78, 95, 98, 112, 6881382, 5, 1, 32, 51, 55, 130, 6881396, 3, 50, 132, 134, 7143525, 2, 104, 117, 7143545, 1,
            17, 7209060, 1, 106, 7209071, 6, 7, 30, 40, 90, 123, 131, 7274610, 3, 13, 126, 129, 7471204, 1, 106, 7536756, 1, 106, 7602280,
            1, 106, 7798885, 6, 40, 69, 78, 101, 120, 132, 1308642827, 2, 3, 134, 1308642858, 1, 80, 1308643098, 1, 1, 1308648934, 1, 130, 1308649527,
            1, 91, 1308650273, 1, 134, 1308659063, 1, 13, 1308659789, 1, 134, 1309101568, 2, 1, 32, 1309299816, 1, 1, 1309300446, 2, 1, 23, 1309305633, 4,
            1, 23, 33, 74, 1309316962, 1, 97, 1309365982, 1, 32, 1309371169, 3, 1, 32, 74, 1309494918, 2, 30, 54, 1309495750, 1, 7, 1309495966, 1,
            6, 1309495987, 1, 53, 1309497642, 1, 132, 1309498361, 1, 141, 1309499140, 1, 6, 1309499333, 9, 6, 7, 30, 40, 53, 54, 111, 113, 131,
            1309499635, 1, 7, 1309500446, 1, 6, 1309500975, 1, 12, 1309504425, 1, 6, 1309504808, 11, 7, 30, 31, 40, 53, 83, 90, 111, 113, 131,
            142, 1309506455, 2, 6, 53, 1309507837, 1, 7, 1309509708, 1, 30, 1309510017, 8, 7, 30, 31, 53, 90, 111, 113, 131, 1309510584, 2, 7,
            131, 1309511689, 1, 6, 1309532160, 2, 7, 123, 1311599458, 1, 6, 1312445797, 4, 2, 4, 55, 74, 1312706443, 2, 1, 34, 1313378557, 1, 80,
            1313559117, 5, 1, 23, 33, 64, 97, 1313559566, 1, 4, 1314884536, 2, 14, 129, 1317426199, 1, 32, 1317426240, 1, 4, 1317426506, 1, 4, 1317432481,
            2, 32, 33, 1320836022, 1, 32, 1321225800, 4, 2, 4, 115, 127, 1322144333, 1, 52, 1322144755, 1, 93, 1322147302, 1, 92, 1322667756, 1, 1,
            1322667802, 1, 52, 1322683380, 2, 34, 51, 1323519735, 1, 55, 1323651661, 3, 4, 23, 33, 1323652110, 2, 1, 32, 1325097231, 1, 13, 1325109257, 1,
            48, 1330602571, 3, 0, 6, 111, 1330996726, 1, 51, 1331453599, 4, 6, 53, 56, 81, 1331461986, 1, 6, 1331723169, 1, 62, 1331728547, 1, 17,
            1340707069, 1, 48, 1343783653, 2, 1, 32, 1346853250, 4, 1, 34, 51, 82, 1346866110, 2, 1, 34, 1347376115, 1, 16, 1347378662, 1, 15, 1348226571,
            2, 0, 41, 1348226694, 1, 53, 1348231755, 4, 0, 81, 111, 135, 1348234082, 2, 0, 135, 1363693069, 3, 6, 53, 90, 1363693660, 1, 0,
            1363694123, 3, 0, 7, 53, 1363694157, 1, 64, 1363698689, 1, 6, 1363698852, 1, 6, 1363699006, 2, 6, 53, 1363703129, 1, 142, 1363705619, 1, 6,
            1363730432, 1, 83, 1364020870, 4, 7, 26, 53, 81, 1365807336, 1, 13, 1366707926, 2, 12, 89, 1366708057, 2, 50, 89, 1366711171, 1, 89, 1369001606,
            1, 1, 1369012032, 3, 1, 34, 52, 1371956767, 2, 21, 66, 1373660662, 1, 4, 1376145963, 1, 13, 1376151440, 1, 68, 1377456666, 1, 97, 1377460813,
            6, 1, 8, 32, 33, 64, 97, 1378569914, 2, 1, 32, 1378570330, 3, 6, 40, 53, 1378570637, 4, 7, 41, 53, 111, 1378570920, 2,
            0, 6, 1378571195, 1, 6, 1378573938, 1, 6, 1378574084, 1, 6, 1378574297, 4, 6, 40, 53, 111, 1378574373, 1, 6, 1378580656, 2, 0, 6,
            1378581409, 2, 6, 56, 1378914265, 1, 53, 1380816738, 3, 8, 97, 122, 1382632971, 1, 89, 1386114261, 1, 55, 1387491558, 1, 133, 1387502206, 1, 42,
            1402955621, 1, 33, 1402955831, 1, 6, 1402964957, 1, 51, 1405968532, 1, 6, 1406561672, 7, 0, 6, 41, 53, 56, 81, 135, 1407405796, 2, 1,
            8, 1407879553, 1, 32, 1407931749, 2, 115, 127, 1408192229, 1, 3, 1408193574, 1, 42, 1408205053, 1, 129, 1408273357, 2, 1, 34, 1408464516, 1, 16,
            1410092852, 1, 1, 1410099276, 1, 1, 1410226473, 1, 1, 1412190768, 2, 1, 52, 1412194754, 1, 2, 1412204993, 1, 1, 1412205556, 1, 1, 1412206535, 1,
            33, 1414171593, 2, 52, 130, 1417498340, 2, 1, 8, 1418422327, 1, 98, 1424641536, 1, 2, 1424642367, 1, 4, 1424652749, 1, 4, 1424658361, 1, 2,
            1424658892, 2, 2, 4, 1436314402, 1, 5, 1494061040, 3, 1, 34, 52, 1494896197, 1, 4, 1494899729, 2, 4, 127, 1495223942, 2, 53, 81, 1501122330,
            1, 52, 1501137908, 2, 34, 51, 1501384326, 1, 9, 1501384911, 2, 4, 132, 1501385751, 1, 3, 1501387079, 1, 52, 1501712213, 2, 2, 55, 1501718428,
            6, 1, 32, 51, 55, 82, 130, 1535921798, 1, 33, 1546735117, 1, 53, 1546736874, 1, 24, 1575384708, 1, 15, 1576101733, 1, 6, 1576173263, 1,
            4, 1593478062, 1, 52, 1593856371, 1, 55, 1594121100, 1, 33, 1602572058, 1, 1, 1608016777, 1, 56, 1609261943, 1, 55, 1610446181, 2, 56, 131, 1611550280,
            6, 2, 4, 51, 55, 74, 132, 1611556919, 2, 2, 55, 1614505519, 1, 4, 1614510999, 1, 4, 1626573921, 1, 52, 1628397597, 3, 2, 4,
            55, 1629456841, 1, 132, 1645237271, 1, 3, 1645301484, 1, 121, 1645301530, 1, 62, 1645302715, 1, 4, 1645303592, 1, 4, 1645306631, 1, 65, 1645307749, 2,
            62, 142, 1645317108, 1, 8, 1645641733, 1, 13, 1649119161, 1, 17, 1649236985, 1, 9, 1649626959, 8, 0, 6, 41, 53, 81, 96, 111, 135,
            1649632685, 1, 6, 1649634696, 1, 40, 1650952268, 1, 8, 1658610264, 2, 42, 133, 1661423332, 2, 1, 8, 1661572270, 1, 55, 1663585834, 1, 13, 1667392016,
            1, 141, 1668184560, 1, 1, 1668189172, 2, 1, 51, 1670551140, 1, 12, 1671788352, 1, 83, 1674596912, 1, 34, 1674606906, 1, 130, 1674611630, 1, 52,
            1674613138, 1, 130, 1677817664, 1, 111, 1677819758, 2, 6, 53, 1688489606, 2, 6, 81, 1688490837, 1, 6, 1688491742, 3, 0, 6, 81, 1688494985, 1,
            6, 1688507648, 4, 0, 6, 41, 81, 1698059998, 3, 6, 56, 81, 1698586371, 4, 6, 41, 53, 90, 1698592576, 1, 111, 1700356625, 1, 68,
            1707167418, 1, 1, 1709217536, 1, 53, 1709217915, 1, 87, 1709789512, 1, 1, 1709792305, 1, 33, 1710659060, 1, 132, 1712216361, 2, 1, 32, 1713920297, 4,
            1, 32, 33, 51, 1713923674, 1, 1, 1714376205, 1, 55, 1714378085, 1, 98, 1714381329, 1, 52, 1715370298, 1, 52, 1717203129, 2, 1, 32, 1727954639,
            2, 1, 23, 1728074739, 1, 16, 1728077286, 1, 15, 1728092000, 1, 17, 1728663226, 3, 1, 32, 130, 1728664032, 1, 98, 1728665882, 1, 98, 1728670881,
            1, 98, 1728671929, 1, 132, 1734696564, 2, 32, 74, 1734702912, 1, 2, 1780567807, 1, 1, 1809078658, 1, 1, 1809081785, 1, 1, 1816285024, 1, 42,
            1822510731, 1, 96, 1822518485, 1, 4, 1899385870, 1, 83, 1924762731, 1, 129, 1940478902, 1, 19, 1940486929, 1, 81, 1965915041, 1, 40, 1968797504, 1, 142,
            1997229581, 1, 132, 1998546697, 1, 55, 2000441933, 1, 17, 2011533395, 2, 2, 4, 2042320106, 1, 25, 2047693838, 2, 1, 32, 2047703881, 1, 6, 2068401946,
            1, 0, 2068402736, 1, 1, 2068413257, 2, 0, 81, 2073513606, 4, 0, 40, 53, 135, 2073515366, 4, 0, 30, 53, 135, 2099733288, 1, 17,
            2124447443, 1, 14, 2127063906, 1, 6, 2127519288, 1, 4, 2128576223, 1, 13, 2131984147, 1, 6, 2147191761, 2, 2, 68, 2164085798, 1, 55, 2164100084, 1,
            1, 2166001593, 1, 17, 2209057153, 1, 7, 2306952717, 1, 129, 2306958895, 5, 1, 32, 55, 82, 130, 2306960450, 1, 52, 2306963076, 1, 65, 2313392586,
            3, 2, 4, 68, 2339133826, 1, 1, 2343064460, 1, 5, 2343078842, 1, 52, 2343132035, 1, 142, 2343591831, 2, 1, 52, 2343733731, 1, 52, 2346555544,
            1, 81, 2348043789, 1, 51, 2348044843, 1, 51, 2348049934, 1, 68, 2348059009, 1, 51, 2348059636, 1, 68, 2348060615, 1, 51, 2348240736, 2, 42, 59,
            2348248130, 1, 8, 2348258798, 2, 2, 4, 2348906469, 1, 51, 2373352743, 2, 133, 134, 2380223053, 1, 17, 2381549511, 1, 53, 2406256574, 1, 68, 2406256624,
            3, 1, 52, 130, 2411286026, 1, 17, 2412203654, 2, 4, 33, 2412203802, 1, 1, 2412211361, 1, 33, 2413317645, 1, 7, 2413323823, 2, 13, 126,
            2413383210, 1, 50, 2413384677, 1, 1, 2413399005, 1, 1, 2413399993, 1, 50, 2426621482, 1, 50, 2426625073, 1, 134, 2432519693, 2, 6, 53, 2432520747, 3,
            6, 40, 53, 2432531351, 1, 53, 2432534604, 2, 13, 50, 2432557056, 1, 13, 2446157232, 1, 118, 2501463686, 1, 141, 2515423072, 1, 51, 2515427857, 2,
            34, 51, 2515441134, 2, 2, 68, 2518635467, 1, 1, 2518652287, 1, 1, 2525974368, 1, 13, 2525974463, 2, 12, 50, 2539672563, 1, 16, 2539675110, 1,
            15, 2539681600, 1, 17, 2558152639, 1, 133, 2558157387, 1, 17, 2663084262, 3, 42, 133, 134, 3758096416, 7, 63, 102, 103, 118, 119, 125, 142,
            3758116486, 1, 36, 3758133191, 1, 2, 3758161952, 2, 99, 101, 137445310574, 2, 58, 77, 137445310580, 3, 21, 66, 83, 137445376097, 1, 96, 137445376101, 1,
            82, 137445376111, 1, 96, 137445376117, 1, 58, 137445441633, 1, 135, 137445441640, 3, 40, 53, 96, 137445572726, 1, 96, 137445638255, 1, 83, 137445703791, 1, 42,
            137445834784, 2, 117, 120, 137445834862, 1, 57, 137445834868, 2, 68, 96, 137446031465, 2, 3, 98, 137446096997, 2, 27, 111, 137446228078, 1, 96, 137446293612, 1,
            57, 137446424673, 2, 57, 97, 137446490213, 1, 109, 137446490228, 2, 35, 110, 137446555759, 6, 68, 84, 90, 98, 112, 118, 137446621296, 1, 96, 137446752360,
            1, 25, 137446883439, 4, 28, 33, 78, 115, 188980658273, 1, 83, 416613924970, 1, 52, 416618250351, 6, 0, 6, 40, 41, 53, 135, 416618315892, 1,
            4, 416618381421, 1, 5, 416618512500, 2, 1, 130, 416618578031, 1, 1, 416618905708, 2, 13, 94, 416618905711, 1, 39, 416618905714, 2, 2, 4, 416619036704, 1,
            52, 416619036772, 1, 57, 416619036783, 1, 50, 416619036793, 5, 7, 12, 13, 48, 50, 416619298917, 4, 2, 5, 74, 98, 416619364384, 4, 1, 6,
            78, 117, 416619364459, 5, 1, 34, 51, 55, 130, 416619429920, 1, 17, 416619561071, 1, 7, 420913152099, 4, 6, 53, 81, 97, 420913414246, 4, 1,
            32, 43, 130, 420913414252, 1, 5, 420913414259, 2, 17, 19, 420913414260, 1, 129, 420914069620, 4, 13, 48, 80, 129, 420914069621, 1, 5, 420914266223, 1,
            5, 420914462836, 1, 55, 420914724896, 2, 17, 19, 425208119404, 2, 6, 53, 425208119406, 21, 0, 2, 3, 6, 7, 8, 14, 39, 40, 41,
            42, 53, 57, 74, 80, 81, 96, 129, 131, 133, 135, 425208578145, 2, 6, 41, 425208578159, 1, 50, 425208840303, 3, 17, 19, 47, 425209036909,
            2, 1, 130, 425209036917, 5, 2, 3, 42, 129, 133, 425209430132, 1, 6, 429503610980, 8, 2, 4, 33, 45, 51, 55, 74, 112, 429503610995,
            2, 6, 40, 429504004128, 17, 2, 3, 4, 7, 30, 31, 40, 45, 53, 79, 81, 96, 98, 111, 112, 131, 135, 429504004197, 4,
            2, 4, 55, 74, 429504004206, 14, 7, 30, 31, 40, 53, 57, 79, 80, 81, 96, 97, 111, 131, 135, 429504200815, 2, 6, 53,
            429504397422, 1, 14, 433793794150, 1, 4, 433793794159, 3, 50, 67, 91, 433793794163, 2, 34, 52, 433798053987, 1, 13, 433798054002, 2, 1, 52, 433798054003, 1,
            17, 433798578279, 1, 106, 433798578292, 4, 13, 48, 50, 129, 433798774885, 1, 106, 433799430245, 4, 1, 13, 89, 130, 433799561313, 5, 1, 34, 51,
            74, 130, 433799561315, 2, 7, 12, 433799561328, 2, 2, 4, 438093021289, 1, 29, 438093021292, 1, 6, 438093021298, 4, 15, 16, 18, 46, 438093283429, 1,
            5, 438093545574, 1, 106, 438093545582, 2, 2, 57, 438093938802, 10, 0, 3, 6, 40, 41, 53, 69, 80, 81, 135, 438093938805, 2, 5, 106,
            438094135397, 2, 0, 6, 438094135407, 1, 19, 438094332018, 3, 15, 18, 46, 442387988598, 1, 5, 442388250740, 1, 132, 442388906016, 2, 3, 133, 442388906089, 1,
            68, 442388906094, 1, 33, 446682955884, 3, 0, 6, 41, 446682955886, 2, 6, 111, 446682955891, 2, 2, 29, 446682955894, 4, 2, 4, 14, 33, 446683218017,
            4, 1, 34, 51, 130, 446683218030, 2, 83, 133, 446683218041, 3, 32, 34, 69, 446683873388, 7, 0, 6, 53, 81, 88, 97, 111, 446683873399,
            10, 2, 4, 42, 45, 51, 55, 74, 78, 127, 132, 446684528752, 2, 1, 34, 450973663329, 1, 4, 450973663331, 2, 42, 81, 450973663332, 2,
            14, 79, 450973663334, 1, 69, 450973663336, 4, 4, 32, 34, 52, 450973663338, 1, 4, 450973663342, 2, 3, 79, 450973663344, 1, 50, 450973663346, 2, 32,
            52, 450973663348, 3, 8, 68, 81, 450973663349, 1, 33, 450973663351, 5, 3, 50, 68, 81, 98, 450974122084, 2, 32, 52, 450974122092, 4, 1, 40,
            50, 81, 450974122093, 3, 6, 52, 81, 450974122102, 2, 4, 81, 450978250784, 7, 32, 42, 43, 52, 61, 74, 78, 450978316398, 3, 81, 96,
            131, 450978709601, 4, 1, 32, 34, 52, 450978775072, 3, 1, 33, 130, 450978775143, 1, 101, 450978775155, 3, 1, 7, 9, 450979102752, 9, 2, 4,
            5, 9, 29, 39, 52, 55, 57, 450979102830, 2, 5, 69, 450979168288, 2, 42, 52, 455273807979, 2, 1, 111, 455274201203, 2, 81, 133, 459568119909,
            5, 29, 40, 53, 81, 97, 459568119920, 1, 5, 459568382052, 3, 1, 81, 111, 459568709743, 1, 4, 463862825075, 7, 1, 23, 29, 32, 33,
            52, 96, 463862825076, 2, 1, 32, 463863087201, 10, 6, 7, 17, 39, 53, 54, 81, 96, 97, 135, 463863087206, 7, 15, 49, 64, 70,
            71, 72, 92, 463863087220, 11, 6, 8, 30, 40, 42, 54, 81, 88, 97, 111, 133, 463863349355, 1, 5, 463863349358, 1, 1, 463863742574, 1,
            18, 463863742575, 1, 5, 463863742579, 1, 5, 463863742582, 1, 5, 468157792377, 1, 14, 468158054497, 2, 1, 51, 468158054515, 1, 111, 468158316659, 1, 5, 468158709870,
            1, 29, 468158709874, 2, 18, 46, 468158709875, 1, 18, 468159365152, 4, 5, 19, 52, 68, 468159365235, 1, 6, 472452759656, 3, 6, 96, 123, 472453021793,
            3, 17, 19, 47, 472453021797, 1, 54, 472453021801, 3, 6, 48, 80, 472453021814, 15, 0, 6, 7, 31, 40, 41, 53, 69, 79, 81,
            88, 96, 111, 131, 135, 472453021816, 3, 1, 17, 32, 472453283950, 1, 106, 472453677088, 10, 0, 6, 40, 53, 54, 69, 79, 81, 97,
            111, 472453677154, 2, 69, 79, 472453677166, 1, 80, 472453677168, 4, 0, 6, 96, 123, 472453677172, 16, 0, 6, 7, 12, 14, 27, 28, 30,
            48, 52, 69, 79, 80, 81, 129, 131, 472453677175, 1, 133, 472454135917, 2, 0, 6, 476748054560, 1, 67, 476748054630, 1, 6, 476748447844, 1, 29,
            476748578848, 4, 6, 8, 19, 96, 476748578915, 4, 1, 23, 32, 130, 476748578917, 2, 13, 48, 476748840992, 1, 48, 476748841060, 2, 1, 130, 476748972136,
            5, 12, 13, 18, 89, 130, 476749103205, 2, 17, 19, 476749168750, 1, 5, 481042694261, 2, 0, 6, 481042956402, 1, 14, 481043153010, 2, 1, 51,
            481043218531, 1, 13, 481043415137, 2, 19, 33, 481043415141, 3, 3, 97, 133, 481043611763, 1, 14, 481043808357, 5, 1, 32, 34, 52, 96, 481043808367, 1,
            1, 481044004972, 1, 6, 485338972265, 1, 41, 485338972271, 4, 1, 34, 51, 130, 489632628846, 1, 13, 489632628852, 2, 7, 9, 489632890977, 3, 1, 34,
            130, 489632890979, 1, 1, 489632890989, 3, 1, 5, 130, 489632890992, 4, 1, 34, 51, 130, 489632890993, 2, 1, 130, 489632890995, 1, 89, 489632890996, 1,
            6, 489633153127, 8, 16, 17, 29, 49, 64, 70, 71, 93, 493927596137, 4, 1, 51, 55, 130, 493927596141, 1, 91, 493927596151, 2, 1, 5,
            493927596153, 5, 1, 34, 51, 55, 130, 493927727218, 5, 6, 40, 53, 81, 111, 493927858275, 1, 106, 493927858277, 1, 5, 493927858294, 1, 106, 493928054881,
            1, 4, 493928054885, 2, 34, 52, 493928054895, 6, 1, 2, 4, 7, 55, 129, 493928120423, 1, 55, 493928120440, 1, 106, 493928251497, 3, 6, 53,
            81, 493928382565, 1, 5, 493928513644, 1, 5, 493928513645, 4, 1, 13, 34, 132, 493928513653, 1, 5, 493928841313, 6, 6, 39, 53, 54, 81, 97,
            493928841321, 1, 129, 493928841327, 13, 0, 1, 6, 32, 40, 41, 53, 81, 88, 96, 111, 131, 135, 493928906855, 1, 1, 493928906864, 6, 1,
            32, 34, 51, 52, 68, 498222563435, 2, 6, 57, 498222563445, 1, 68, 498222825569, 1, 111, 498222825580, 4, 2, 4, 45, 130, 498222825582, 1, 106,
            498222825592, 1, 1, 498223022177, 8, 29, 50, 53, 78, 91, 96, 132, 134, 498223022181, 1, 52, 498223022185, 10, 17, 19, 50, 57, 78, 91,
            96, 106, 132, 134, 498223022191, 2, 4, 96, 498223480864, 2, 19, 104, 498223480940, 4, 1, 34, 51, 130, 498223480941, 2, 1, 32, 498223480942, 1,
            1, 498223480943, 2, 5, 29, 498223480946, 1, 129, 498223677537, 1, 2, 498223874164, 2, 1, 55, 498224005221, 1, 106, 498224136304, 1, 130, 502518382691, 1, 39,
            502518382692, 5, 0, 6, 8, 81, 129, 502518382700, 3, 1, 32, 130, 502518382707, 1, 14, 502518382708, 1, 130, 502518513696, 1, 50, 502518644839, 1, 41,
            502518710373, 4, 1, 5, 23, 29, 511107465321, 5, 0, 6, 81, 96, 111, 511107465326, 2, 33, 54, 511107465331, 5, 2, 5, 29, 33, 132,
            511107727392, 4, 1, 68, 79, 97, 511107727470, 1, 29, 511107727474, 4, 2, 5, 29, 33, 511107924065, 13, 2, 4, 13, 32, 42, 45, 51,
            55, 67, 74, 78, 115, 132, 511107924069, 17, 1, 2, 4, 19, 20, 22, 25, 32, 42, 43, 45, 51, 55, 74, 78, 130,
            132, 511107924073, 9, 2, 4, 13, 24, 43, 67, 115, 127, 129, 511107924079, 10, 2, 4, 45, 51, 55, 69, 74, 96, 115, 127,
            511107924089, 8, 2, 4, 45, 51, 55, 74, 78, 132, 511107989612, 4, 2, 3, 55, 133, 511107989620, 3, 6, 7, 69, 511108382830, 3, 4,
            7, 32, 511108382834, 4, 1, 2, 51, 55, 511108382837, 6, 1, 2, 3, 7, 42, 133, 511108579433, 2, 1, 34, 511108579439, 3, 1, 51,
            130, 519697662060, 1, 1, 519697662067, 6, 1, 4, 29, 32, 51, 52, 519698317429, 13, 1, 8, 17, 20, 32, 33, 50, 52, 69, 78,
            79, 104, 117, 85806165282346, 1, 8, 85819072996720, 1, 6, 85819089636998, 3, 6, 54, 97, 85819129032934, 2, 40, 97, 85819149733605, 1, 7, 85819326090886, 2, 6,
            54, 85819335659142, 1, 41, 85819348307590, 1, 0, 85819348344832, 1, 53, 85819368099462, 1, 40, 85819368114561, 1, 81, 85819395703166, 1, 54, 85819455928095, 1, 52, 85819484622470, 1,
            97, 85819587389786, 1, 98, 85819707117190, 5, 0, 6, 26, 53, 81, 85819707117408, 1, 53, 85819707117965, 1, 40, 85819707121198, 1, 97, 85819707121266, 1, 81, 85819707128737,
            2, 40, 54, 85819707133296, 1, 17, 85819707137723, 2, 40, 53, 85819707154432, 1, 53, 85819762039706, 1, 14, 85819870641901, 2, 6, 97, 85820048494214, 7, 0, 6,
            26, 40, 53, 54, 81, 85820048494989, 3, 6, 53, 111, 85820048531456, 1, 53, 85820274936193, 4, 6, 7, 40, 54, 85820404625638, 2, 6, 97, 85917837201661,
            1, 129, 86012336295496, 5, 2, 4, 51, 55, 74, 86029506334603, 1, 34, 86085439738253, 2, 1, 53, 86365618916864, 1, 13, 86562309573620, 1, 1, 86587854048863, 1,
            40, 86587854054902, 1, 74, 86682354093044, 1, 34, 86739153080000, 1, 98, 86974397239066, 3, 2, 52, 55, 87275114036129, 1, 40, 87275315552785, 1, 59, 87275746988115, 1, 52,
            87276083515335, 1, 52, 87276261433615, 1, 48, 87812267398047, 2, 40, 81, 87812267406256, 1, 6, 87864578493965, 1, 80, 88357375856139, 1, 0, 89370988990554, 1, 40, 89370988991144, 1,
            96, 89370988994308, 1, 40, 89370989005185, 1, 40, 89371058066088, 1, 0, 89371329122127, 2, 6, 40, 89371357312832, 1, 40, 89371378077184, 1, 97, 89371378083134, 1, 6, 89371378087744,
            2, 6, 40, 89371811479315, 1, 40, 89372092885047, 1, 6, 89509549592064, 1, 48, 90273000084524, 1, 32, 90273000088141, 1, 33, 90273271876596, 1, 51, 90345957919732, 1, 34,
            90345985166982, 1, 41, 90346217169425, 1, 53, 90346236376863, 2, 8, 81, 90346239315467, 1, 8, 90346245148294, 1, 97, 90346288023628, 2, 56, 81, 90346308859712, 1, 53, 90346711240326,
            2, 97, 135, 90346765246993, 1, 53, 90346766171885, 4, 6, 41, 53, 97, 90367913643578, 3, 40, 41, 53, 91548537016875, 1, 7, 91742856647116, 1, 33, 91944113364017,
            1, 40, 92180425761673, 1, 6, 92287271785455, 1, 42, 92549801135750, 1, 130, 92550303354823, 1, 52, 92679149543953, 1, 4, 95512887514151, 2, 6, 53, 95512979329421, 2, 1,
            53, 95513217422375, 2, 6, 53, 95830734950719, 1, 98, 98394715281789, 1, 98, 100658498784902, 1, 4, 101126376945284, 2, 21, 66, 101221204906009, 1, 33, 101367936542775, 1, 40,
            103845130111361, 1, 2, 104454916043689, 2, 52, 111, 104455545125649, 3, 1, 52, 111, 104472094010885, 1, 14, 104811732233377, 3, 6, 81, 96, 104811909450740, 1, 6, 105507180286029,
            1, 52, 105614559176759, 1, 98, 105614559181719, 1, 127, 106598102830455, 1, 98, 106598804852819, 2, 98, 130, 107826463465715, 1, 40, 107826463471589, 1, 14, 107826468834829, 1, 14,
            107826477616698, 1, 52, 107826525919495, 1, 33, 107826559934612, 1, 81, 107826566171636, 1, 52, 107826566172615, 1, 33, 107826616230131, 1, 1, 107826730139343, 1, 4, 107826803604375, 1, 33,
            107826852026078, 1, 135, 107826888660007, 1, 6, 107826888662065, 1, 81, 107826888695808, 1, 4, 107827142353167, 1, 65, 107827151212487, 1, 33, 107827333586417, 4, 4, 33, 53, 135,
            107827460929156, 1, 59, 107827465129927, 1, 33, 107827465453247, 1, 21, 107827496571410, 1, 33, 107827497557911, 1, 23, 107827502020228, 2, 1, 65, 107827502020416, 1, 52, 107827502026695, 1,
            1, 107827502028057, 1, 65, 107827567283941, 1, 1, 108848665678278, 1, 129, 111296800055567, 1, 6, 111318963082279, 1, 81, 112052720592374, 1, 33, 112353358997039, 2, 32, 98, 112353461304215,
            1, 127, 112710242422285, 1, 6, 113289673201448, 1, 1, 113289673214964, 1, 1, 113289777008283, 1, 98, 113290174883593, 3, 2, 4, 98, 118074489009984, 2, 21, 66, 119440063286918,
            1, 54, 119440116243354, 1, 129, 119440352315777, 3, 6, 40, 54, 119440372095357, 2, 14, 129, 119440372108201, 1, 54, 119440425250309, 1, 14, 119441088663392, 1, 111, 119441093593473,
            1, 111, 120171235986944, 1, 1, 124689196277749, 1, 1, 128815968646976, 2, 40, 54, 128815976569114, 1, 98, 130770869974660, 2, 21, 66, 130891129058948, 2, 21, 66, 130891501758309,
            1, 132, 131410191349380, 2, 21, 66, 131410820101764, 2, 21, 66, 135554771471883, 2, 0, 81, 135554771483465, 1, 8, 135889779784599, 1, 127, 135889791503944, 1, 127, 139446437498502,
            1, 4, 139720889761555, 1, 6, 141825424589053, 3, 2, 42, 127, 151188453296513, 1, 129, 151485622996525, 2, 21, 66, 153589340007941, 1, 98, 153589340015991, 1, 98, 153881397779354,
            1, 14, 153882088993705, 2, 81, 111, 153882436337676, 1, 111, 153882589744774, 2, 81, 111, 153938355376683, 1, 80, 155166651441152, 1, 1, 158086169925173, 1, 1, 158159337967117, 1,
            98, 158159337971955, 1, 129, 158159590085163, 1, 6, 158159590095767, 1, 40, 158159698219443, 1, 14, 158159698219568, 1, 1, 158160219299735, 1, 33, 158163968019981, 1, 54, 158369638601210, 1,
            14, 158429790360674, 1, 111, 158429790368681, 1, 111, 159031250672701, 1, 18, 159031300804109, 1, 40, 159031464710169, 1, 33, 159417679696552, 1, 0, 159417709317861, 1, 48, 164374014611016, 1,
            98, 164850743397899, 1, 2, 164898680107945, 1, 111, 165221214807817, 1, 29, 165542262428906, 1, 48, 174527890214752, 1, 59, 246290606719087, 1, 5, 246299197112435, 1, 20,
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
            while (p < end) gate[(int)Index[++p]] = 1;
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
            if (gate[i] == 1) gate[i] = Patterns[i].IsMatch(text) ? (byte)2 : (byte)0;
            return gate[i] == 2;
        }

        static bool Topic(string text, byte[] gate) => Hit(37, gate, text);

        static bool OldTarget(string text, byte[] gate) => Hit(60, gate, text);

        static bool RepeatedVerb(string text, byte[] gate) => Hit(73, gate, text);

        static bool Echo(string text, byte[] gate) => Hit(128, gate, text);

        // Rank 0 means no explicit ordinal. A negative value means ask again.
        static int Ordinal(string text, byte[] gate)
        {
            if (!Hit(106, gate, text)) return 0;
            Match match = Patterns[106].Match(text);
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

        static readonly Regex Opening = new Regex("\\A(?:(?:(?:the|an?|my|our|this|that|your|just|please|only|both|now|then|first|next|again|either|one of|for me|i (?:mean|meant|want|choose|pick|prefer)|i(?:'ll| would|'d) (?:choose|pick|take|go (?:for|with))|(?:i (?:can|could) (?:barely |hardly )?see|(?:i )?lost sight of|all that's left is|(?:it(?:'s| has) )?got(?:ta| to) be)|give (?:it to|me)|give|try|take|off|do|on|make (?:it|that|mine)|let's (?:do|go with)|how about|i'd like|go (?:with|for)|change (?:(?:that|this|my|the) )?(?:(?:pick|choice|selection|one|it) )?to|switch (?:it )?to|it is|it's|actually|no|yes|to|on|at|of|with|would you|can you|could you)(?: +|\\Z))|(?:一下子?|一遍|一次|下|拜托|麻烦你?|帮忙|帮我|替我|请你?|给我|来个?|想要?|就要?|我要|我选|想选|别给|不用给|直接给|还是给|能给|轮到|我是说|还是|用|拿|跟|把|将|给|先|再|只|选|换成?|是|去|也|去把|[一这那个][个件只张台棵辆把套种条对组位颗枚本]?|对着|用|要|的|我|你) *){1,12}", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex Spatial = new Regex("\\A(?:(?:far |very |closest |farther |furthest |farthest |nearest )?(?:right|left)(?:most|[- ]hand)?|(?:nearest|closest|furthest|farthest)(?: to (?:me|you))?)(?: +|\\Z)|\\A(?:画面|屏幕|你|我|离[我你]|距离[我你]|在|靠|挨着?|旁边|正对着?|紧靠|贴近|准星|对着|镜头|跟前|面前|手|这边|那边|最近|最远|最|左|右|边|头|侧|面|近|远|里|的|那个|这个|那只|这只|那件|这个){1,12}", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex AxisTail = new Regex("\\A(?:near(?:est)?|close(?:st)? to|beside|by|in front of|next to|on (?:the |your |my )?(?:left|right)) *(?:me|you)?\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex Closing = new Regex(" +(?:please|for me|thanks?|right now|now|next|again|this time|first|if you can|if possible|would you|will you|then) *\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex Locator = new Regex("\\A(?:(?:in|at|by|under|above|behind|beneath|beside|near|over|on|with|from|inside|outside|next to|below|of|within|between) +|(?:旁边|旁的|边上|里面|面的|上方|下方|背后|附近|前面|后面))", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex Unfinished = new Regex("(?:\\b(?:and|or(?! rather)|versus|vs)\\b|或[者是]?|和|以及)[^\ue000\ue001,.!?;]{0,42}\ue001|\ue001[^\ue000\ue001,.!?;]{0,42}(?:\\b(?:or(?! rather)|versus|vs)\\b|或[者是]?)|\ue001[,.;! …—]+(?:(?:no|sorry|i mean|i meant|make it|scratch that|actually)\\b|不对|改成|换成|说错了|说反了)[^\ue001.!?;]{1,36}\\Z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));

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
                if (pair.Value == null || pair.Value.Length < 1 || pair.Value.Length > 32)
                    throw new ArgumentException("Expected 1 to 32 aliases per action.");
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
            s.IndexOf(Verb) >= 0 || s.IndexOf(Noun) >= 0 || s.IndexOf(Address) >= 0;

        static string Normalize(string s)
        {
            var value = s.Trim().ToLowerInvariant().Replace('’', '\'').Replace('‘', '\'')
                .Replace('，', ',').Replace('、', ',').Replace('。', '.').Replace('！', '!')
                .Replace('？', '?').Replace('　', ' ').Replace('；', ';').Replace('：', ':');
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
                if (text.Length <= 64 && Patterns[0].IsMatch(text)) return End("cancel", "withdrawn");
            }
            catch (RegexMatchTimeoutException) { return End("none", "timeout"); }
            var hits = new Span[text.Length];
            foreach (var entry in vocabulary) Mark(text, hits, entry.Alias, entry.Kind, entry.Id);
            foreach (var item in context.Items)
            {
                Mark(text, hits, Normalize(item.Label), Noun, item.Id);
                foreach (string alias in item.Names) Mark(text, hits, Normalize(alias), Noun, item.Id);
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
            byte[] gate = Candidates(line);
            string pick, axis;
            int ordinal;
            try
            {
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
                ordinal = Ordinal(line, gate);
                if (ordinal == 0 && (names.Count == 1 || names.Count == 2 && pick == "last") && pick != "exclude" &&
                    !Bind(line, names[names.Count - 1], context.Items, strictReference, axis != "name")) return End("clarify", "unresolved_modifier");
            }
            catch (RegexMatchTimeoutException) { return End("none", "timeout"); }
            if (axis == "conflict" || verbs.Count > 2 || names.Count > 2)
                return End("clarify", "conflicting");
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
                if (!strictReference && !supports) continue;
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
            if (next - best <= 0.001 || (axis == "gaze" && best > -0.9))
                return End("clarify", "ambiguous");
            return ("preview", verb, target, exclude ? "exclude" : axis);
        }
    }
}
