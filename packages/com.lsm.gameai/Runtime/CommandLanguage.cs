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
            new Regex("或者|还是.{0,6}[呢?]|二选一|都行|随[便意]|随你|任意|两[个只件台边]|俩|全部|统统|一起|分别|都\ue000|每一?[个只件台]|挨个|(?<![a-z])(?:or|both|either|any|each|whichever|whatever|all|every|everything|anything|something|some|random|other one|one of (?:them|these|those)|pick one|anyone)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // many
            new Regex("不确定|没想好|还没决定|我也不知道|我不知[道得]选|也许|说不定|弄不清|纠结|没搞清|选不出|(?<![a-z])(?:not sure|can't decide|haven't decided|i don't know|dunno|maybe|perhaps|possibly|not certain|not decided|unsure)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // uncertain
            new Regex("左[边側侧面手方端首起]|靠左|偏左|最左|左的|左[头前后]|(?<![a-z])(?:left(?:most| hand| side)?|furthest left|far left)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // left
            new Regex("右[边側侧面手方端首起]|靠右|偏右|最右|右的|右[头前后]|(?<![a-z])(?:right(?:most| hand| side)?(?! (?:now|away|here|there|out|back|next|by|beside|in|over|under|at))|far right)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // right
            new Regex("近|最靠|靠着|挨[着我你]|紧挨|旁[边側侧]|边上|身[边旁前]|手[边旁头]|这[边头侧]|你那[边头侧]|跟前|眼前|脚边|手边|不用走|顺手|(?<![a-z])(?:nearest|nearer|near|close(?:r|st)?|nearby|next to|beside|right by|by (?:me|you|\ue002)|(?:your|my) (?:end|side|feet|hand)|at hand|easiest|least (?:walking|steps|effort)|this side|over here|by (?:my|your))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // close
            new Regex("远|那头尽头|(?<![a-z])(?:far(?:ther|thest)?|furthest|further|most distant|more distant|other end|longest walk)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // far
            new Regex("(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在)我|我(?:的)?(?:身|旁|面前|手|跟前|脚|这里|这儿|头|这|左|右|近|远|眼前|的位置|站)|(?:离|距).?玩家|这[边头侧]|(?<![a-z])(?:to me|from me|by me|near me|nearest me|closer me|beside me|on me|my (?:side|end|feet|spot|position|hand|left|right)|where i|this side|over here|(?:to|from|near|by|next to|beside) (?:the )?player)\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // player
            new Regex("(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在)(?:你|您|\ue002)|(?:你|您|\ue002)(?:的)?(?:身|旁|面前|手|跟前|脚|那里|那儿|那|左|右|近|远|眼前|的位置|站)|(?<![a-z])(?:to|from|by|near|nearest|beside|closest|for|on|me and) (?:you\\b|\ue002)|(?<![a-z])(?:your (?:side|end|feet|spot|position|hand|left|right)|where you|\ue002's (?:side|end|feet|position))\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // actor
            new Regex("我(?:正|在|正[在盯])?(?:看着|盯着|对着|指着)|我视线|(?<![a-z])i(?:'m| am) (?:looking|staring|pointing) at\\b", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // looking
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
        };

        static bool Topic(string text) => Patterns[37].IsMatch(text);

        static string Policy(string text, bool p_has_verb, bool p_has_item, bool p_many_verbs, bool p_many_items, bool p_offer)
        {
            var p_multi = (p_many_items || p_many_verbs);
            if ((Patterns[0].IsMatch(text) || Patterns[8].IsMatch(text)))
            {
                return "cancel:withdrawn";
            }
            if ((Patterns[34].IsMatch(text) || Patterns[32].IsMatch(text)))
            {
                return "none:reported";
            }
            var p_change = (p_multi && Patterns[38].IsMatch(text));
            if ((Patterns[33].IsMatch(text) && (!p_change) && (!Patterns[36].IsMatch(text))))
            {
                if ((Patterns[41].IsMatch(text) && (!Patterns[51].IsMatch(text))))
                {
                    return "cancel:withdrawn";
                }
                return "none:past";
            }
            if ((Patterns[40].IsMatch(text) && (!p_change) && (!Patterns[10].IsMatch(text)) && (!Patterns[51].IsMatch(text))))
            {
                return "cancel:withdrawn";
            }
            if ((Patterns[45].IsMatch(text) && (!Patterns[25].IsMatch(text))))
            {
                return "none:question";
            }
            if ((p_change && (!Patterns[31].IsMatch(text)) && (!Patterns[11].IsMatch(text)) && (!Patterns[41].IsMatch(text))))
            {
                return "last";
            }
            var p_polite = Patterns[42].IsMatch(text);
            var p_clause = Patterns[44].IsMatch(text);
            if ((Patterns[1].IsMatch(text) && (!Patterns[22].IsMatch(text)) && (!Patterns[43].IsMatch(text)) && (!(p_polite && (!Patterns[51].IsMatch(text))))))
            {
                if ((Patterns[6].IsMatch(text) && (!Patterns[51].IsMatch(text)) && (!Patterns[23].IsMatch(text)) && (!p_multi)))
                {
                    return "cancel:withdrawn";
                }
                return "none:reported";
            }
            if (((Patterns[31].IsMatch(text) && (!Patterns[35].IsMatch(text))) || Patterns[30].IsMatch(text)))
            {
                return "cancel:withdrawn";
            }
            if ((Patterns[29].IsMatch(text) && ((!p_has_verb) || (!Patterns[3].IsMatch(text))) && (!Patterns[6].IsMatch(text))))
            {
                return "none:background";
            }
            if (Patterns[14].IsMatch(text))
            {
                if ((p_has_verb || p_has_item || p_offer))
                {
                    return "clarify:undecided";
                }
                return "none:conversation";
            }
            if ((Patterns[2].IsMatch(text) && (Patterns[4].IsMatch(text) || (!Patterns[3].IsMatch(text))) && (!Patterns[25].IsMatch(text)) && (!p_polite)))
            {
                return "none:question";
            }
            if ((Patterns[5].IsMatch(text) && (!Patterns[3].IsMatch(text)) && (!p_polite) && (!p_clause)))
            {
                return "none:observation";
            }
            if (p_many_items)
            {
                if ((Patterns[39].IsMatch(text) && (!Patterns[10].IsMatch(text))))
                {
                    return "first";
                }
                if ((Patterns[13].IsMatch(text) && (!Patterns[12].IsMatch(text))))
                {
                    return "clarify:multiple";
                }
                var p_first = Patterns[11].IsMatch(text);
                var p_last = Patterns[10].IsMatch(text);
                if ((p_first && p_last))
                {
                    return "clarify:conflicting";
                }
                if (p_first)
                {
                    return "first";
                }
                if ((p_last || Patterns[9].IsMatch(text)))
                {
                    return "last";
                }
                if ((Patterns[6].IsMatch(text) || Patterns[7].IsMatch(text)))
                {
                    return "cancel:withdrawn";
                }
                return "clarify:multiple";
            }
            if ((p_has_item && Patterns[12].IsMatch(text) && (!p_many_verbs)))
            {
                return "exclude";
            }
            if ((p_many_verbs && Patterns[9].IsMatch(text)))
            {
                return "last";
            }
            if (((Patterns[27].IsMatch(text) || Patterns[28].IsMatch(text)) && (!Patterns[6].IsMatch(text)) && (!Patterns[18].IsMatch(text))))
            {
                return "single";
            }
            if (((Patterns[6].IsMatch(text) || (Patterns[7].IsMatch(text) && (p_has_item || p_has_verb))) && (!(p_has_verb && p_has_item && Patterns[35].IsMatch(text) && (!Patterns[41].IsMatch(text))))))
            {
                if ((Patterns[26].IsMatch(text) && p_has_item && p_offer))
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
            if (((!p_has_verb) && (!p_has_item) && (!(Patterns[17].IsMatch(text) || Patterns[18].IsMatch(text) || Patterns[15].IsMatch(text) || Patterns[16].IsMatch(text) || Patterns[21].IsMatch(text)))))
            {
                if ((Patterns[50].IsMatch(text) || Patterns[13].IsMatch(text)))
                {
                    return "clarify:no_target";
                }
                return "none:conversation";
            }
            if (((!p_has_item) && (!p_has_verb) && (Patterns[15].IsMatch(text) || Patterns[16].IsMatch(text)) && (!Patterns[49].IsMatch(text))))
            {
                return "none:background";
            }
            if ((Patterns[13].IsMatch(text) && (!Patterns[24].IsMatch(text)) && (((!p_clause) && (!p_polite)) || Patterns[48].IsMatch(text))))
            {
                return "clarify:multiple";
            }
            return "single";
        }

        static string Axis(string text)
        {
            if ((Patterns[27].IsMatch(text) && (!Patterns[18].IsMatch(text))))
            {
                return "player_near";
            }
            if ((Patterns[28].IsMatch(text) && (!Patterns[18].IsMatch(text))))
            {
                return "actor_near";
            }
            var p_left = Patterns[15].IsMatch(text);
            var p_right = Patterns[16].IsMatch(text);
            var p_near = Patterns[17].IsMatch(text);
            var p_far = Patterns[18].IsMatch(text);
            var p_sight = Patterns[21].IsMatch(text);
            if ((p_near && p_far))
            {
                if ((Patterns[46].IsMatch(text) && (!Patterns[47].IsMatch(text))))
                {
                    p_near = (!p_far);
                }
                if ((Patterns[47].IsMatch(text) && (!Patterns[46].IsMatch(text))))
                {
                    p_far = (!p_near);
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
                var p_player = Patterns[19].IsMatch(text);
                var p_actor = Patterns[20].IsMatch(text);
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
        // END command_grammar.py

        public CommandLanguage(IDictionary<string, string[]> verbs, string[] addresses = null)
        {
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
            internal int Width;
            internal char Kind;
            internal readonly HashSet<string> Keys = new HashSet<string>(StringComparer.Ordinal);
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
                        hits[start] = hit = new Span { Kind = kind, Width = alias.Length };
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
            string input, TurnContext context, string offeredVerb = "")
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
                masked.Append(match.Kind);
                pos += match.Width;
            }
            string line = masked.ToString();
            string pick, axis;
            try
            {
                // "Of the boxes, the small one, not the large one."
                // The opening group is a restriction, not a third choice.
                if (names.Count >= 2 && names.Count <= 3 && names[0].Keys.Count > 1 && Topic(line) &&
                    names.Skip(1).All(n => names[0].Keys.IsProperSupersetOf(n.Keys)))
                    names.RemoveAt(0);
                pick = Policy(line, verbs.Count > 0, names.Count > 0, verbs.Count > 1, names.Count > 1, offeredVerb != "");
                int cut = pick.IndexOf(':');
                if (cut >= 0) return End(pick.Substring(0, cut), pick.Substring(cut + 1));
                axis = Axis(line);
            }
            catch (RegexMatchTimeoutException) { return End("none", "timeout"); }
            if (axis == "conflict" || verbs.Count > 2 || names.Count > 2)
                return End("clarify", "conflicting");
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
            if (name == null && axis == "name") return End("clarify", "no_target");

            // Compute the first two scores in one pass. Missing reference data
            // must not silently change the origin or remove a competitor.
            string target = "";
            double best = double.PositiveInfinity, next = best;
            foreach (var item in context.Items)
            {
                if (name != null && name.Keys.Contains(item.Id) == exclude) continue;
                if (!item.Verbs.Contains(verb)) continue;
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
                if (cost < best) { next = best; best = cost; target = item.Id; }
                else if (cost < next) next = cost;
            }
            if (target == "") return End("clarify", "unavailable");
            if (next - best <= 0.001 || (axis == "gaze" && best > -0.9))
                return End("clarify", "ambiguous");
            return ("preview", verb, target, exclude ? "exclude" : axis);
        }
    }
}
