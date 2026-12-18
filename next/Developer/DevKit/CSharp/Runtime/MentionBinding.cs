using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        static class Binding
        {
            internal static readonly bool Enabled = true;
            internal static readonly HashSet<string> Recoverable =
                new HashSet<string>(new string[] { "withdrawn", "declined_edit", "multiple", "reported", "reported_context", "information", "observation", "reported_speech", "suspended", "mention", "pending_choice", "conversation", "unrelated", "negated_request", "conflicting", "no_target", "unresolved_reference", "pending_decision", "observed", "clause_conflict", "pronoun_edit", "report", "not_sure", "statement", "scope_not_verified", "ambiguous_edit", "polarity", "no_action", "background", "factual" }, StringComparer.Ordinal);
            static Regex Rule(string pattern) => new Regex(pattern, RegexOptions.CultureInvariant,
                                                            TimeSpan.FromMilliseconds(20));
            internal static readonly LiteralGuard Postponed = new LiteralGuard("(?:^|[,.!?;…—-]) *(?:(?:wait|oops|oh|no|actually|but|hang on|hold on|just|uh|sorry)[ ,.!]+)*(?:(?:that's|it's|that was|it was|this is|that is|we're|we are|i mean|i meant|i was thinking) (?:only |just |still |more )?(?:(?:the |our |my )?(?:idea|job|order|plan|task|schedule|list|note|one|thing) )?(?:for |from )?|save (?:it|that|this) for |do (?:it|that|this) |leave (?:that|this|it) (?:for |until )?)?(?:some other time|another day|not (?:right )?now|next (?:week|time|round|day|turn|month|year|season)|tomorrow|later(?: on)?|afterwards|yesterday|tonight|in (?:a bit|a while|an hour|the morning))(?: (?:though|please|okay|instead|only|maybe|then|actually|now|not now|really))?[.!?,; ]*$|(?:[,.!?;])(?:等下|等会|等等|等一下|抱歉|哦|哎|啊|不对|那|这|个|只是|是|才是|到|留着|留到|咱们|就){0,6}(?:下周|明天|明早|晚上|明晚|待会儿|下次|下一轮|过会儿|一会再|一会儿再|以后|晚点|下个月)(?:再|的|才|需要|再去|想|来|计划|打算|安排|事情|做|弄|处理|说|管|吧|哈|啦|啊|呢){0,6}[.!?]*$", 20, "afterwards|another day|in a bit|in a while|in an hour|in the morning|later|next |not now|not right now|some other time|tomorrow|tonight|yesterday|一会儿再|一会再|下一轮|下个月|下周|下次|以后|待会儿|明天|明早|明晚|晚上|晚点|过会儿", 274);
            internal static readonly LiteralGuard Revoke = new LiteralGuard("(?:^|[.!?,;] *)(?:(?:please|no|actually|just)[ ,]+)?(?:(?:kill|cancel|retract|scrap|abort|drop|ditch|rescind|withdraw|forget|scratch|void|undo) (?:the |my |that |this |our )?(?:(?:last|previous|whole|current|earlier) )?(?:order|command|request|instruction|plan|task|job|move|action|selection|choice)\\b|(?:take|call) (?:it|that|this) (?:back|off)\\b|back out\\b)|(?:^|[.!?,;])(?:刚才|上个|前面|刚刚|我说的)?(?:那|这|整个|上一个)?(?:个|条|句|次)?(?:命令|请求|操作|指令|安排|单子|任务)(?:给我|先|就)?(?:取消|撤回|收回|取消掉|作废|别执行|撤了)", 20, "action\u0003|back\u0003|back out\u0003|choice\u0003|command\u0003|instruction\u0003|job\u0003|move\u0003|off\u0003|order\u0003|plan\u0003|request\u0003|selection\u0003|task\u0003|作废|别执行|取消|撤了|撤回|收回", 270);
            internal static readonly LiteralGuard Narrated = new LiteralGuard("(?:^|[,;.!?]) *(?:|他|她|我|你|他们|她们|那人|人家|队友)(?:不是)?(?:刚刚|刚才|昨天|上次|早就|以前|当时|刚才还|之前|已经|曾经|刚刚才)[^,.!?;]{0,14}|^(?:(?:my|our|his|her|their|your) [a-z']+||the [a-z']+|she|he|they) (?:used to|can|could|would|knows how to|did|was told to|usually|already|often|always|will) (?!(?:you|i|we|he|she|they)\\b)[^,.!?;]{0,16}", 20, " already | always | can | could | did | knows how to | often | used to | usually | was told to | will | would |上次|之前|以前|刚刚|刚才|已经|当时|早就|昨天|曾经", 271);
            internal static readonly LiteralGuard Command = new LiteralGuard("(?:^|[,;.!?…—]) *(?:[, ]+)?(?:(?:please|just|then|instead|actually|anyway|no|now|well|sorry)[ ,]+)*(?:(?:(?:can|could|would|will) you |i (?:want|need) you to |i'd like you to )?(?:please )?(?:$| |[.,!?;])|(?:先|请|麻烦|你|帮我|给我|你来|就|还是|改成|要不|直接|再|赶快|现在|那就|快|可以|能不能|能|只|把){0,4}(?:(?:一下|好|一遍|下|个|了|的是)?(?:那|这|个|把|一下)?|.{0,6}|(?:它|这个|那个)))", 20, "|", 301, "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");
            internal static readonly LiteralGuard Question = new LiteralGuard("^(?:what|who|how|where|why|which|when|did|was|does|are|is|do you know|tell me|i wonder)\\b|(?:什么|怎么|为啥|是不是|会不会|如何|是否|谁|哪种|几次|多少钱)", 20, "\u0001are\u0003|\u0001did\u0003|\u0001do you know\u0003|\u0001does\u0003|\u0001how\u0003|\u0001i wonder\u0003|\u0001is\u0003|\u0001tell me\u0003|\u0001was\u0003|\u0001what\u0003|\u0001when\u0003|\u0001where\u0003|\u0001which\u0003|\u0001who\u0003|\u0001why\u0003|为啥|什么|会不会|几次|哪种|多少钱|如何|怎么|是不是|是否|谁", 305);
            internal static readonly LiteralGuard Boundaries = new LiteralGuard("\\b(?:unless|until|later|tomorrow|after|if|when|once|whenever|maybe|might|perhaps|either|or|both|and then|not yet|could have|would have|too late|hold off|not now|after all|i'll do|i can do|i will do|by myself)\\b|(?:以后|等我|等到|再说|回头|稍后|之前先别|先不急|或者|还是要不要|要是|除非|如果|的话|万一|要不要|等你|的时候|等下再|等会再|等会儿再|晚点|等一会|明天|再决定|到时候|我自己|我来吧)|[\\\"“”「」『』\\x60]|(?<![a-z])'(?![a-z]{1,2}\\b)", 20, "\u0002'|\u0002after\u0003|\u0002after all\u0003|\u0002and then\u0003|\u0002both\u0003|\u0002by myself\u0003|\u0002could have\u0003|\u0002either\u0003|\u0002hold off\u0003|\u0002i can do\u0003|\u0002i will do\u0003|\u0002i'll do\u0003|\u0002if\u0003|\u0002later\u0003|\u0002maybe\u0003|\u0002might\u0003|\u0002not now\u0003|\u0002not yet\u0003|\u0002once\u0003|\u0002or\u0003|\u0002perhaps\u0003|\u0002tomorrow\u0003|\u0002too late\u0003|\u0002unless\u0003|\u0002until\u0003|\u0002when\u0003|\u0002whenever\u0003|\u0002would have\u0003|\"|`|“|”|「|」|『|』|万一|之前先别|以后|先不急|再决定|再说|到时候|回头|如果|我来吧|我自己|或者|明天|晚点|的时候|的话|稍后|等一会|等下再|等会儿再|等会再|等你|等到|等我|要不要|要是|除非", 286);
            internal static readonly LiteralGuard Ending = new LiteralGuard("(?:[.,!;?…—]|^)\\s*(?:(?:and|but|actually|no|wait|just|please|on second thought)[ ,]+)*(?:(?:cancel|scratch|forget|abort|stop|nevermind|never mind|skip|drop|hold|wait|leave|pause|don't|dont|no need)\\b|(?:算了|算啦|还是算|别了|别动|别弄|别碰|别改|别做|别执行|先别|先不|等一下|等会|等等|停|取消|撤|不对|不要|不用|我来|放着))[^.!?;]*[.!?;]*$", 20, "abort\u0003|cancel\u0003|don't\u0003|dont\u0003|drop\u0003|forget\u0003|hold\u0003|leave\u0003|never mind\u0003|nevermind\u0003|no need\u0003|pause\u0003|scratch\u0003|skip\u0003|stop\u0003|wait\u0003|不对|不用|不要|停|先不|先别|别了|别做|别动|别弄|别执行|别改|别碰|取消|我来|撤|放着|等一下|等会|等等|算了|算啦|还是算", 293);
            internal static readonly LiteralGuard Correction = new LiteralGuard("\\b(?:instead|actually|correction|scratch|wrong|wait|meant|mean|switch|change|sorry|whoops|make (?:that|it)|rather|no|not|backwards|other way|mixed up|on second thought|i said|i was thinking)\\b|(?:不对|错|改|换|看岔|说反|口误|等等|还是|说的|不是|应该|才对|的是|就行|只要|看串|点歪|别把)", 20, "\u0002actually\u0003|\u0002backwards\u0003|\u0002change\u0003|\u0002correction\u0003|\u0002i said\u0003|\u0002i was thinking\u0003|\u0002instead\u0003|\u0002make |\u0002mean\u0003|\u0002meant\u0003|\u0002mixed up\u0003|\u0002no\u0003|\u0002not\u0003|\u0002on second thought\u0003|\u0002other way\u0003|\u0002rather\u0003|\u0002scratch\u0003|\u0002sorry\u0003|\u0002switch\u0003|\u0002wait\u0003|\u0002whoops\u0003|\u0002wrong\u0003|不对|不是|别把|口误|只要|就行|应该|才对|换|改|点歪|的是|看串|看岔|等等|说反|说的|还是|错", 295);
            internal static readonly LiteralGuard RightCorrection = new LiteralGuard("(?:\\b(?:actually +)?(?:make (?:it|that)|switch to|change to|i meant|i want|rather use|no i mean) (?:the )?(?:[.!?,; ]|$)|(?:要选的|改成|换成|说的是|我要的|应该是|得用|应该用|的)是?)", 20, "change to |i meant |i want |make it |make that |no i mean |rather use |switch to |应该是是|应该是|应该用是|应该用|得用是|得用|我要的是|我要的|换成是|换成|改成是|改成|要选的是|要选的|说的是是|说的是|的是|的", 306);
            internal static readonly LiteralGuard Negation = new LiteralGuard("\\b(?:don't|dont|do not|never|won't|not|can't|cannot|no|stop|skip|hold|wait|cancel|scratch|leave|avoid|forget|retract|unless|none|neither|without|never mind)\\b|[不别莫甭勿没停撤缓等]|取消|算了|等等", 20, "\u0002avoid\u0003|\u0002can't\u0003|\u0002cancel\u0003|\u0002cannot\u0003|\u0002do not\u0003|\u0002don't\u0003|\u0002dont\u0003|\u0002forget\u0003|\u0002hold\u0003|\u0002leave\u0003|\u0002neither\u0003|\u0002never\u0003|\u0002never mind\u0003|\u0002no\u0003|\u0002none\u0003|\u0002not\u0003|\u0002retract\u0003|\u0002scratch\u0003|\u0002skip\u0003|\u0002stop\u0003|\u0002unless\u0003|\u0002wait\u0003|\u0002without\u0003|\u0002won't\u0003|不|停|别|勿|取消|撤|没|甭|等|算了|缓|莫", 283);
            internal static readonly LiteralGuard Aside = new LiteralGuard("[,;.!?] *(?:because |so |since )?(?:i|we|they|he|she|it|that|i'm|the other|that way i|then i|my [a-z]+) (?:don't|can't|won't|didn't|have|had|was|know|need|already|found|saw|can|could|would|got|lost|just|really|still|want|like|missed|used to|am|think|thought|told|left|wasn't|isn't|doesn't)\\b|[,;.!?] *(?:[^.!?;,]{0,12}(?:我没|我刚|我知道|我这|我想|我记得|看不清|看不见|我不会|没带|装好|刚装|有人|不够|我怕|来不及|我不|我还|太远|已经|朋友|没时间|不喜欢|我担心|昨天))", 20, " already\u0003| am\u0003| can\u0003| can't\u0003| could\u0003| didn't\u0003| doesn't\u0003| don't\u0003| found\u0003| got\u0003| had\u0003| have\u0003| isn't\u0003| just\u0003| know\u0003| left\u0003| like\u0003| lost\u0003| missed\u0003| need\u0003| really\u0003| saw\u0003| still\u0003| think\u0003| thought\u0003| told\u0003| used to\u0003| want\u0003| was\u0003| wasn't\u0003| won't\u0003| would\u0003|不喜欢|不够|刚装|太远|已经|我不|我刚|我怕|我想|我担心|我没|我知道|我记得|我还|我这|昨天|有人|朋友|来不及|没带|没时间|看不清|看不见|装好", 302);
            internal static readonly LiteralGuard RoleReport = new LiteralGuard("(?:^|[,.!;?]) *(?:it says|the [a-z]+ says|they said|he says|she told|you said|i heard|i saw|i remember|i was told|i was wondering|i think|i might|let me|did you|you can|he can|she can)\\b|^(?:听说|我看见|我听|他们说|你说|记得你|好像是|我会|我自己|我想知道|他说|她说|说明上|上面写|我知道)", 20, "\u0001上面写|\u0001他们说|\u0001他说|\u0001你说|\u0001听说|\u0001她说|\u0001好像是|\u0001我会|\u0001我听|\u0001我想知道|\u0001我看见|\u0001我知道|\u0001我自己|\u0001记得你|\u0001说明上| says\u0003|did you\u0003|he can\u0003|i heard\u0003|i might\u0003|i remember\u0003|i saw\u0003|i think\u0003|i was told\u0003|i was wondering\u0003|let me\u0003|she told\u0003|they said\u0003|you can\u0003|you said\u0003", 297);
            internal static readonly LiteralGuard Personal = new LiteralGuard("(?:\\b(?:it|that|this|them|those|him|her|same one|that one|instead)\\b|它|那个|这个|原来那|给他|给她|重新|一样|换成|改成|刚才那)", 20, "\u0002her\u0003|\u0002him\u0003|\u0002instead\u0003|\u0002it\u0003|\u0002same one\u0003|\u0002that\u0003|\u0002that one\u0003|\u0002them\u0003|\u0002this\u0003|\u0002those\u0003|一样|刚才那|原来那|它|换成|改成|给他|给她|这个|那个|重新", 303);
            internal static readonly LiteralGuard Nominative = new LiteralGuard("(?:^|[,;.!?…]) *(?:the )?(?:$|[ .,!?;…]|吧|啦|就|那个|那|这|它|给)|(?:就|要|用|选|是|给我|改成|换成|那个|还是|说的)|\\b(?:pick|try|choose|use|take|make it|meant|actually|instead|thought) (?:the )?", 20, "\u0002actually |\u0002choose |\u0002instead |\u0002make it |\u0002meant |\u0002pick |\u0002take |\u0002thought |\u0002try |\u0002use |", 304);
            internal static readonly LiteralGuard SwitchBack = new LiteralGuard("(?:(?:[.!?;] *)(?:no|nah|forget it|never mind|wait|hold on)[ .!,;]*$|(?:停下|别动|先别|取消|撤销|不要了|先停|不用了|我自己来|等我说|算啦|先不弄了)[ .!,;?]*$)", 20, "forget it|hold on|nah|never mind|no|wait|不用了|不要了|停下|先不弄了|先停|先别|别动|取消|我自己来|撤销|等我说|算啦", 280);
            internal static readonly LiteralGuard PastComment = new LiteralGuard("(?:^|[,.!?;]) *(?:apparently|i remember|[a-z]+ used to|i used to|they say|the [a-z]+ says|they tell me|i once|i've heard|funny|my [a-z]+ used to)\\b|^(?:我隔壁|刚才有人|前几天|以前|我刚看到|好久没有|突然好想|要是能|上回|他说过|她说过)", 20, "\u0001上回|\u0001他说过|\u0001以前|\u0001刚才有人|\u0001前几天|\u0001她说过|\u0001好久没有|\u0001我刚看到|\u0001我隔壁|\u0001突然好想|\u0001要是能| says\u0003| used to\u0003|apparently\u0003|funny\u0003|i once\u0003|i remember\u0003|i've heard\u0003|they say\u0003|they tell me\u0003", 272);
            internal static readonly LiteralGuard Abandoned = new LiteralGuard("(?:^|[.!?,;…—–-]) *(?:(?:oh|wait|no|nah|oops|actually|you know what|sorry|uh|just)[ ,.!]+)*(?:scratch that|cancel that|undo that|forget that|strike that|drop that|stop right there|never mind|not anymore|not yet|no don't|hold fire|stop please|i take it back|i changed my mind|bad idea|let me think)(?=[.,!?; …—–-]|$)(?! *(?:one|part|and|but)\\b)[^]*$|(?:^|[,;.!?…—])(?:这|那|上|刚才那)(?:条|句|个|一步|一项)(?:先)?(?:撤了|撤掉|收回|取消|作废|不要了)[^]*$|^(?:这|那|上|刚才那)(?:条|句|个|一步|一项)(?:先)?(?:撤了|撤掉|收回|取消|作废|不要了)[,;.!?](?:我|他们|他|她|他俩|我们)[^]{0,10}(?:已经|刚刚|正在|刚才|原来)[^,;.!?]*[.!?]*$|(?:反悔了|我反悔|先作废|临时变卦|算我没说|当我没说|我改主意了|撤回前言|我收回|收回成命|我不想了|我不要了|别当真|当我没讲|今天算了|先别管了|先别弄了|我说错页了|作罢|取消刚才)[^]*$|(?:等我说完|说着玩|等我决定|等我通知|没决定好|等我发话|我还没说完|我还在想|开个玩笑|先别急)[^]{0,30}$|(?:\\.{2,}|[—…])[^]{0,9}(?:错页|看错了|旧[表单版]|过期|昨天的|念错|读错|看错|拿错|不对|等会)[^]{0,36}$", 20, "\u0001上一步|\u0001上一项|\u0001上个|\u0001上句|\u0001上条|\u0001刚才那一步|\u0001刚才那一项|\u0001刚才那个|\u0001刚才那句|\u0001刚才那条|\u0001这一步|\u0001这一项|\u0001这个|\u0001这句|\u0001这条|\u0001那一步|\u0001那一项|\u0001那个|\u0001那句|\u0001那条|bad idea|cancel that|drop that|forget that|hold fire|i changed my mind|i take it back|let me think|never mind|no don't|not anymore|not yet|scratch that|stop please|stop right there|strike that|undo that|一步不要了|一步作废|一步先不要了|一步先取消|一步先撤了|一步先撤掉|一步先收回|一步取消|一步撤了|一步撤掉|一步收回|一项不要了|一项作废|一项先不要了|一项先取消|一项先撤了|一项先撤掉|一项先收回|一项取消|一项撤了|一项撤掉|一项收回|不对|个不要了|个作废|个先不要了|个先取消|个先撤了|个先撤掉|个先收回|个取消|个撤了|个撤掉|个收回|临时变卦|今天算了|作罢|先作废|先别弄了|先别急|先别管了|别当真|反悔了|取消刚才|句不要了|句作废|句先不要了|句先取消|句先撤了|句先撤掉|句先收回|句取消|句撤了|句撤掉|句收回|开个玩笑|当我没讲|当我没说|念错|我不想了|我不要了|我反悔|我收回|我改主意了|我还在想|我还没说完|拿错|撤回前言|收回成命|旧单|旧版|旧表|昨天的|条不要了|条作废|条先不要了|条先取消|条先撤了|条先撤掉|条先收回|条取消|条撤了|条撤掉|条收回|没决定好|看错|等会|等我决定|等我发话|等我说完|等我通知|算我没说|说着玩|读错|过期|错页", 268);
            internal static readonly LiteralGuard NonRequest = new LiteralGuard("\\b(?:said (?:i should|to|that)|told (?:me|you|us|her|him|them)|asked (?:me|you|us|her|him|them)|said i|says|suppose|imagine|myself|yourself|by myself|he told|she told|what i just said|(?:i|we) (?:didn't|did not|never) mean|i heard|we heard|(?:only|just) (?:talking|playing|messing|kidding|joking)|provided|subject to|on condition|what if|conditional on|depends on|pending|don't switch|different one|was about to|if i said|could have|should have|remind me|remember to|used to)\\b|(?:让我说|跟我说|对我说|叫我|要我|有人说|他说|她说|他们说|别人说|听说|听见|听到|转述|我听|批准|许可|同意了才|允许了才|要等到|得等|前提|仅当|只在|的话|不能改|不要改|不要换|不许|(?<!说)不准|禁止|小心别|别改|别换|我自己|不是我说|我没说|不是我要|没让你|没叫你|是不是已经|完了吗|了没有|了没|过没有|过没|(?:好|过|完|了)?没[?!.]*$)|(?:\\b(?:i (?:meant|mean)|make it|how about|instead of|to say|called|just the|could you|can you|the one|the)(?:,? (?:a|an|the|that|this|one|um|uh|erm|hmm))?|(?:要|换成|改成|换个|我说的是|我指的是|还是|应该是|要的是))[,.!? …—–-]{1,10}$|(?:[.]{3,}|[—–…]) *$|(?:^|[,.!?;]) *(?:stop|halt|cancel|forget it|hold it|cut it out|stop now|never mind)[.!, ?;][^]{0,46}$", 20, "\u0002asked |\u0002by myself\u0003|\u0002called|\u0002can you|\u0002conditional on\u0003|\u0002could have\u0003|\u0002could you|\u0002depends on\u0003|\u0002different one\u0003|\u0002don't switch\u0003|\u0002he told\u0003|\u0002how about|\u0002i did not mean\u0003|\u0002i didn't mean\u0003|\u0002i heard\u0003|\u0002i mean|\u0002i never mean\u0003|\u0002if i said\u0003|\u0002imagine\u0003|\u0002instead of|\u0002just |\u0002make it|\u0002myself\u0003|\u0002on condition\u0003|\u0002only |\u0002pending\u0003|\u0002provided\u0003|\u0002remember to\u0003|\u0002remind me\u0003|\u0002said |\u0002says\u0003|\u0002she told\u0003|\u0002should have\u0003|\u0002subject to\u0003|\u0002suppose\u0003|\u0002the|\u0002to say|\u0002told |\u0002used to\u0003|\u0002was about to\u0003|\u0002we did not mean\u0003|\u0002we didn't mean\u0003|\u0002we heard\u0003|\u0002we never mean\u0003|\u0002what i just said\u0003|\u0002what if\u0003|\u0002yourself\u0003|..|cancel|cut it out|forget it|halt|hold it|never mind|stop|–|—|…|不准|不是我说|不能改|不许|了没|仅当|他们说|他说|允许了才|别人说|别换|别改|前提|只在|叫我|同意了才|听到|听见|听说|她说|完了吗|对我说|小心别|应该是|得等|我听|我指的是|我没说|我自己|我说的是|批准|换个|换成|改成|是不是已经|有人说|没叫你|没让你|的话|禁止|要|让我说|许可|跟我说|转述|过没|还是|好没|完没|没", 277, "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");
            internal static readonly LiteralGuard Hesitating = new LiteralGuard("(?:等我想|我想想|容我想|让我想|我再想|还没想好|犹豫一下|再考虑|还没决定|我得先想|让我再想|我没想好|我再看看)[^]{0,22}$|\\b(?:haven't decided|still thinking|i need to think|let me decide first|i can't decide)\\b[^]*$", 20, "\u0002haven't decided\u0003|\u0002i can't decide\u0003|\u0002i need to think\u0003|\u0002let me decide first\u0003|\u0002still thinking\u0003|再考虑|容我想|我再想|我再看看|我得先想|我想想|我没想好|犹豫一下|等我想|让我想|还没决定|还没想好", 269);
            internal static readonly LiteralGuard Afterthought = new LiteralGuard("^(?:(?:please |just |[, ]+)? (?:the |that |my )?[,.!;… ]+(?:uh|um|er|sorry|i mean|no wait|make that|actually|correction)[,.!;… ]+(?:(?:i meant|make that) )?(?:the |that |my )?(?:[, ]+(?:please|sorry|instead))?[.!;,]+ +(?:the |that |my )?(?:'s| is| was) (?:already |still |doing |just |perfectly )?(?:fine|good|ok|okay|alright|all right|done|ready|sorted|taken care of)|(?:[, ]*)?(?:帮我|请|给我)?(?:|)[,.!;…]*(?:不对|说错了|改成|我指的是|我是说|换成)[,.!;…]*(?:是|换成|改成)?(?:才对|吧|啊|啦|抱歉)?[,.!;]+(?:已经|还|本来就|现在)?(?:没事|挺好|好好的|没问题|处理好了|好了|没啥问题)(?:的|了|呢|啦|啊)?)[.! ]*$", 20, " is | was |'s |处理好了|好了|好好的|已经处理好了|已经好了|已经好好的|已经挺好|已经没事|已经没啥问题|已经没问题|挺好|本来就处理好了|本来就好了|本来就好好的|本来就挺好|本来就没事|本来就没啥问题|本来就没问题|没事|没啥问题|没问题|现在处理好了|现在好了|现在好好的|现在挺好|现在没事|现在没啥问题|现在没问题|还处理好了|还好了|还好好的|还挺好|还没事|还没啥问题|还没问题", 279);
            internal static readonly LiteralGuard Adjacent = new LiteralGuard("(?:^|[,;.!?] *)(?:(?:but|please|just|then|now|so|instead|actually) )* (?:the |this |my |that )?[.,!;] (?:the )?(?:'s (?:had|already|done|been)| (?:had|has|is|was|already|got)\\b)[^;!?]*[.!]*$|(?:^|[,.!?;])(?:你|请|麻烦|直接|先|就|那|还是|快|把|帮我|给我|给){0,4}(?:|)(?:吧|啊|了|呀|一下|下)?[,.!;](?:已经|刚刚|刚才|先前|早就|早都|都已经)[^]*$", 20, " already\u0003| got\u0003| had\u0003| has\u0003| is\u0003| was\u0003|'s already|'s been|'s done|'s had|先前|刚刚|刚才|已经|早就|早都", 298);
            internal static readonly LiteralGuard StillPending = new LiteralGuard("(?:^|[,.!?;])(?:[, ]*)?(?:等|等到|等着|直到|等下看|等会儿看|等看|等我|等它|等他|等你)[^.!?;]{1,33}(?:再|才|之后|好了|的时候|说好)[^.!?;]{0,24}|(?:等到|除非|万一|要是|如果|假如|只要).{0,32}(?:了再|才|再去|再给|就去|你再|才可以|再帮)|\\b(?:only if|only when|not until|once i|until i|unless|wait for (?:my|the) (?:word|go|signal|all clear))\\b|(?:先[^,;.!?]{0,8}还是.{0,8}|还是|到底该不该|你觉得要不要|要不要先|哪个比较好|你怎么)", 20, "\u0002not until\u0003|\u0002once i\u0003|\u0002only if\u0003|\u0002only when\u0003|\u0002unless\u0003|\u0002until i\u0003|\u0002wait for |万一|你怎么|你觉得要不要|假如|到底该不该|只要|哪个比较好|如果|直到|等|要不要先|要是|还是|除非", 273);
            internal static readonly LiteralGuard AsideSpeech = new LiteralGuard("(?:^|[,;.!?])(?:喂[, ]*)?(?:(?:我|他|她|他们|我们|)(?:这边|那边|现在|刚刚)?(?:正在|在给|正给|正要给|还在|正忙着)|[^!?;,.]{0,7}(?:去问问|帮我问|问一下|想问|请问|谁知道|谁记得|知不知道|谁听到))[^.!?;]{0,32}[^]{0,36}$|(?:去问问|问下|帮我问|想知道|问你个事|我问你|听没听见).{0,40}(?:哪儿|哪里|谁|哪去|啥时候|什么时候|为什么|怎么|为啥)|^(?:the [a-z ]{1,26}|[a-z]+) (?:says|said|told me|reckons|used to|was going to)\\b[^.!?;]*[.!?]*$|(?:^|[,;.!?] *)(?:i'm|i am|i was|we were|we're|he's|she's) (?:just )?(?:telling|talking|explaining|asking|saying|reporting)\\b[^.!?;]*[.!?]*$", 20, " reckons\u0003| said\u0003| says\u0003| told me\u0003| used to\u0003| was going to\u0003|asking\u0003|explaining\u0003|reporting\u0003|saying\u0003|talking\u0003|telling\u0003|去问问|听没听见|在给|帮我问|想知道|想问|我问你|正在|正忙着|正给|正要给|知不知道|请问|谁听到|谁知道|谁记得|还在|问一下|问下|问你个事", 275);
            internal static readonly LiteralGuard Discarded = new LiteralGuard("^(?:(?:uh|hey|no|oops|ahh?|argh|sorry|wait|)[.,! ]+)*(?:not (?:the )?|(?:skip|forget|scratch) (?:the )?)[,;.!…] *(?:no[, ]*)?(?:use |pick |make it |i meant |give me |actually )?(?:the )?(?: instead| please)?[,.!? ]*(?:(?:my |i )[a-z' ]{1,35}[.!]*)?$|^(?:(?:不对|哎呀|哎|说错了|你听错了|等下|那个|)[,!. ]*)*(?:不是|别选|不要|别拿|不选|别用)[,!…]+(?:要|换成|选|改成|用|是|我说的是|我指的是)?(?:那个|那件|那只|那个吧|吧|啊|啦|呀|才对)?[.!]*$", 20, "forget the !|forget the ,|forget the .|forget the ;|forget the …|forget !|forget ,|forget .|forget ;|forget …|not the !|not the ,|not the .|not the ;|not the …|not !|not ,|not .|not ;|not …|scratch the !|scratch the ,|scratch the .|scratch the ;|scratch the …|scratch !|scratch ,|scratch .|scratch ;|scratch …|skip the !|skip the ,|skip the .|skip the ;|skip the …|skip !|skip ,|skip .|skip ;|skip …|不是|不要|不选|别拿|别用|别选", 288);
            internal static readonly LiteralGuard Independent = new LiteralGuard("(?:^|[,;.!?…—]) *(?:but |so |hey |now |please |really |actually |instead |anyway |then ){0,3}(?:(?:could|can|would|will) you |(?:i'd like|i need|i want) you to |let's )?(?:please )?(?: (?:the |my |this |that )?| (?:it|that|him|her|them)|give (?:it|her|him|them) a )(?:,? (?:please|instead|now|thanks|for me|this time|then|real quick))?[!?.]*$|(?:^|[,;.!?…—])(?:干脆|只要|那就|麻烦|先|还是|请|你|来|快|要不|那|直接|就|帮我|给我|替我|再|然后){0,5}(?:(?:给|帮|替|把|带)?(?:它|他|她|)(?:出去|去|先|再)?|(?:一下|好|一遍|下|个)?)(?:一下|好|就行|吧|呀|啊|了|哦|好吗|好不好|行不行|行吗|呗|嘛|下|谢谢)?[,!.?]*$", 20, "give |", 290);
            internal static readonly LiteralGuard Latent = new LiteralGuard("(?:^|[.!?,;]) *(?:(?:hey|actually|no|now|please) )?(?:change|switch|pick|choose|use|make it|make that) (?:to )?(?:the |that )?(?: instead| please)?(?:[,.!;] (?:same|keep the) [a-z ]{2,18})?[.! ]*$|(?:^|[,;.!?…—])(?:改|换|还是换|还是改|改用|换成|改成|要|选|用|换回|换到|选用|带|挑)(?:吧|去|来|好了|那个|那只|那件|就行)?(?:[,;][^!?;]{0,5}(?:照旧|不变|还是那个|别的不改)[^!?;]{0,3})?[.!]*$", 20, "change |choose |make it |make that |pick |switch |use |带|挑|换到|换回|换成|换|改成|改|用|要|选", 291);
            internal static readonly LiteralGuard RepeatObject = new LiteralGuard("^[^.!?;]{1,25}[.!?,;](?:你|请|来|麻烦|干脆|还是|要不|那|再|先|只|直接){0,5}(?:给|帮|把|替)(?:这个|那个)?(?:一下|吧|呗|呀|就好|行吗|好吗)?[.!?]*$", 20, "帮这个|帮那个|帮|把这个|把那个|把|替这个|替那个|替|给这个|给那个|给", 300);
            internal static readonly LiteralGuard ChangeVerb = new LiteralGuard("^(?:[^,.!?;]{0,24}[,.!]){0,2}[^,.!?;]{0,10}(?:先别|先不|不用|别|不要|不必|先放着|算了|改了主意)[^.!?;]{0,20}[,.!?;](?:[^.!?;]{1,24}[,.!])?(?:干脆|直接|还是|麻烦|那|那就|请|先|你|改成|再|就){0,4}(?:给|帮|替|带|把)?(?:它|他|她)(?:吧|呀|呗|了|一下)?[.!]*$|^[^,!?;]{0,16}(?:已经|刚刚|刚才|早就|之前|刚才就)(?:过|好了|完了|完|过了|了|过啦)[,!.;](?:那|你|就|先|现在|请|麻烦|直接|再|还是|那就){0,4}(?:给|带|帮|把)?(?:它|他|她)(?:吧|一下|呀|了)?[.!]*$|^(?:i (?:got|had|really had) [^.!?]{1,24} (?:wrong|backwards|mixed up)|(?:skip|forget|scratch|drop|cancel) (?:the |that )?[a-z ]{1,20})[,.!;] (?:please |just |could you |can you )? (?:it|her|him|that|them)(?: instead| please)?[.!]*$", 20, "\u0001cancel |\u0001drop |\u0001forget |\u0001scratch |\u0001skip | backwards| mixed up| wrong|不必|不用|不要|之前了|之前好了|之前完|之前过|先不|先放着|刚刚了|刚刚好了|刚刚完|刚刚过|刚才就了|刚才就好了|刚才就完|刚才就过|刚才了|刚才好了|刚才完|刚才过|别|已经了|已经好了|已经完|已经过|改了主意|早就了|早就好了|早就完|早就过|算了", 285);
            internal static readonly LiteralGuard NarrowName = new LiteralGuard("^(?:里|里的|里面|当中|中的|里头)(?:的|选|要|用)?(?:那|这)?[个只件把根条架卷盏本份块枚面瓶支]?(?:吧|呀|好了|就行|那件|那只)?(?:[,.!](?:刚才|昨天|上次|以前|我记得|就是|之前|看起来)[^.!?]{1,22})?[.!]*$|^(?:of (?:the )?|out of (?:the )?)[, ]+(?:the |pick |i mean |choose |use )?(?:the )?(?: please)?[.!]*$", 20, "\u0001of the |\u0001of |\u0001out of the |\u0001out of |\u0001中的|\u0001当中|\u0001里", 281);
            internal static readonly LiteralGuard OppositeMember = new LiteralGuard("^(?:(?:please|just|let's|could you|can you) )?(?: (?:the )?|take (?:the )? for a )[.,!] not (?:the )?[,!.] the other [.!]*$|^(?:请|你|给我|麻烦)?(?:|)[,.!](?:不是|别选|不要)[,.!](?:是|选|要)?另(?:外)?一[个只件把根条架卷盏本份块枚面瓶支]?[.!]*$", 20, "!另一|!另外一|!是另一|!是另外一|!要另一|!要另外一|!选另一|!选另外一|,另一|,另外一|,是另一|,是另外一|,要另一|,要另外一|,选另一|,选另外一|.另一|.另外一|.是另一|.是另外一|.要另一|.要另外一|.选另一|.选另外一|! the other |, the other |. the other ", 284);
            internal static readonly LiteralGuard Framed = new LiteralGuard("\\b(?:said|saying|says|asked|told|quote|read|suppose|imagine|example|example of|wondering|heard|repeating|remember|echo|repeat|script|if|unless|when|later|after|instead of|before|tell|wrote|written|impression|whether|whenever|whichever|mean by|tutorial|hint|kidding|joking|try saying|dare)\\b|(?:[说讲喊读念问写]|听过|听到|听见|传言|好像|如果|等我|等他|等到|要是|万一|假如|明天|下次|之前|以后|待会|台词|玩笑|据说|例句|提示|口令|推荐|指令|假装|一会儿|除非|也许|可能|猜猜|还是说|的话|犹豫)", 20, "\u0002after\u0003|\u0002asked\u0003|\u0002before\u0003|\u0002dare\u0003|\u0002echo\u0003|\u0002example\u0003|\u0002example of\u0003|\u0002heard\u0003|\u0002hint\u0003|\u0002if\u0003|\u0002imagine\u0003|\u0002impression\u0003|\u0002instead of\u0003|\u0002joking\u0003|\u0002kidding\u0003|\u0002later\u0003|\u0002mean by\u0003|\u0002quote\u0003|\u0002read\u0003|\u0002remember\u0003|\u0002repeat\u0003|\u0002repeating\u0003|\u0002said\u0003|\u0002saying\u0003|\u0002says\u0003|\u0002script\u0003|\u0002suppose\u0003|\u0002tell\u0003|\u0002told\u0003|\u0002try saying\u0003|\u0002tutorial\u0003|\u0002unless\u0003|\u0002when\u0003|\u0002whenever\u0003|\u0002whether\u0003|\u0002whichever\u0003|\u0002wondering\u0003|\u0002written\u0003|\u0002wrote\u0003|一会儿|万一|下次|之前|也许|以后|传言|例句|假如|假装|写|口令|可能|台词|听到|听见|听过|喊|好像|如果|待会|念|指令|推荐|提示|明天|犹豫|猜猜|玩笑|的话|等他|等到|等我|要是|讲|说|读|问|除非", 282);
            internal static readonly LiteralGuard ExplicitContrast = new LiteralGuard("^(?:[,! ]+)?(?:(?:please|just|actually|only) )? (?:the |my )?(?: for (?:the |my )?[a-z]+)?[,;. ]+not (?:the |my )?(?:[,.!;] (?:i|we|my|her|his|their|the) [a-z' ]{2,42})?[.,!]*$|^(?:给我|帮我|请|你|就|先|只)?(?:(?:一下)?|(?:先)?)(?:吧|啊|就好)?[,!](?:不是|不要|别把|别选|别用)[.!]*$", 20, "!不是|!不要|!别把|!别用|!别选|,不是|,不要|,别把|,别用|,别选|not my |not the |not ", 299);
            internal static readonly LiteralGuard PriorOnly = new LiteralGuard("^(?:(?:oh|wait|sorry|no|uh)[, ]+)*(?:i )?(?:meant|mean|wanted|said|picked) (?:the )? (?:when i said|not|rather than|instead of|as opposed to|when i meant) (?:the )?\\b|^(?:是|我说的|我指的|叫你用|要|就|选|用|刚才说的)(?:是)?(?:啦|呀|才对|那个)?[,!…]+(?:不是|别把|别用|别选|不要|没说|没叫你用|而不是|没让你选)", 20, "mean the  |mean  |meant the  |meant  |picked the  |picked  |said the  |said  |wanted the  |wanted  |不是|不要|别把|别用|别选|没叫你用|没让你选|没说", 292);
            internal static readonly LiteralGuard ChangedMind = new LiteralGuard("(?:[.,;!?…—]|^) *(?:no[, ]+|sorry[, ]+|actually[, ]+|wait[, ]+)*(?:just |please |now |then |instead |can you |could you )? (?:the |my |that |this )?(?: (?:please|instead|now|for me|first))?[.!? ]{0,3}$|[,.;!?…—](?:直接|你再|还是|就|得了|给我|请|那你|干脆|先|只|要不|你来|改成|帮我|那|把|给|要|你|就给它|帮|替我){0,4}(?:||它|它|)(?:一下|就好|就行|就够了|就可以|好了|了|呗|吧|啊|呀|啦)?[.!?]*$", 20, "!|,|.|;|?|—|…| my | that | the | this | ", 294);
            internal static readonly LiteralGuard WithReason = new LiteralGuard("(?:^|[.!?,]) *(?:[, ]*)?(?:(?:can|could|would) you |please |let's |just )? (?:the |that |my |this )?(?: (?:for me|please|real quick|now|first|up|down|a little))?[,;?.!] *(?:(?:so |since |because )?(?:i|we|they|he|she) (?:don't|can't|won't|couldn't|just|was|am|have|haven't|need|like|hate|only|can|know)|i'm (?:curious|trying|working|looking)|(?:it's|that's|there's) (?:my|the|our|a)) [^.!?]{1,45}[.!?]*$|^(?:[,!]*)?(?:(?:请|麻烦|能|可以|能不能|要不|你|先|帮我|给我|来|给|快|把|直接|就|想请){1,5})(?:|(?:一下|个|一遍|《)?》?)(?:一下|吗|一遍|下|好|那卷|呗|吧|呀|行吗|好么|谢谢)?[,!?;.][^]{0,12}(?:昨天|刚|已经|我|太|别|可|才|还没|不够|不想|好像)[^]{1,24}$", 20, "am|can|couldn't|don't|hate|have|i'm curious|i'm looking|i'm trying|i'm working|it's |just|know|like|need|only|that's |there's |was|won't|不够|不想|刚|别|可|太|好像|已经|我|才|昨天|还没", 296);
            internal static readonly LiteralGuard IncompleteInfo = new LiteralGuard("\\b(?:apparently|rumor has it|the story goes|the guide says|they say|i'm told|legend has it)\\b|^(?:well[, ]+|wait[, ]+|hey[, ]+)?(?:are we|did we|where's|why are we|what's the|what time|would a|would an|is it) |^(?:突然好想|刚才那个人|我隔壁|我朋友说|据说|听人说)", 20, "\u0001刚才那个人|\u0001听人说|\u0001我朋友说|\u0001我隔壁|\u0001据说|\u0001突然好想|\u0002apparently\u0003|\u0002i'm told\u0003|\u0002legend has it\u0003|\u0002rumor has it\u0003|\u0002the guide says\u0003|\u0002the story goes\u0003|\u0002they say\u0003|are we |did we |is it |what time |what's the |where's |would a |would an ", 276);
            internal static readonly LiteralGuard Spatial = new LiteralGuard("^(?:[,! ]*)?(?:the )? (?:farther|further|furthest|farthest)(?: away)? from (?:you|your side)(?:,? )?(?:[.!?, ]+(?:the [a-z]+ one|please|thanks))?[.!?]*$|^(?:离你|挨着你|靠着你|靠近你|你身边|你旁边)(?:最近|更近|那边)?(?:的|那|这){0,3}[个把张卷盏面件根份]?(?:[,!]*不是(?:离|靠近?|挨着)我(?:的|那边|这边)?)?[.!]*$|^(?:我这儿|我这里|我这边|我旁边|离我|挨我)(?:离得|距离|离我|离这里)?(?:最近|更近|最靠近)的?(?:那|这)?[个把张卷盏面件根份]?[,!]*(?:请|帮我|替我|你|先|给我|直接){0,3}?(?:一下|吧|下|呀)?[.!]*$", 20, "\u0001你旁边|\u0001你身边|\u0001我旁边|\u0001我这儿|\u0001我这边|\u0001我这里|\u0001挨我|\u0001挨着你|\u0001离你|\u0001离我|\u0001靠着你|\u0001靠近你|arther|arthest|urther|urthest", 289);
            internal static readonly LiteralGuard SharedQuestion = new LiteralGuard("^(?:(?:can|could|would) (?:we|you) (?:do|use|try|pick|take) )?(?:the|a|an) (?: instead)?[.,!?] (?:(?:because |so )?(?:i |we |they |the |it |that |there |don't have |not sure ))[^]{2,42}$", 20, "a  instead! |a  instead, |a  instead. |a  instead? |a ! |a , |a . |a ? |an  instead! |an  instead, |an  instead. |an  instead? |an ! |an , |an . |an ? |the  instead! |the  instead, |the  instead. |the  instead? |the ! |the , |the . |the ? ", 287);
        }

        // A repeated mention of the same object is evidence for one candidate.
        // The runner-up must refer to a different object, not a second spelling.
        struct Mention
        {
            internal string Id;
            internal double Route, Active, Separation;
            internal int Position;
            internal bool Contested;
        }

        static Mention FixedMention(string id) =>
            new Mention { Id=id, Route=15, Active=15, Separation=100, Position=-1 };

        static Mention RankMentions(string line, List<Span> mentions, string fallback, int phase, char mark)
        {
            var best = FixedMention(fallback);
            int count = mentions.Count;
            if (count == 0) return best;
            double first = double.NegativeInfinity, second = double.NegativeInfinity;
            string rival = "";
            var marked = line.ToCharArray();
            foreach (var hit in mentions)
            {
                var id = hit.Ids.First();
                int i = hit.Position;
                marked[i] = mark;
                var sc = MentionHead.Shared.Scores(new string(marked),phase,false);
                marked[i] = line[i];
                double score = sc[4] + .65 * sc[5];
                if (score > first)
                {
                    if (id != best.Id) { second = first; rival = best.Id; }
                    first = score;
                    best.Id = id;
                    best.Position = i;
                    best.Active = sc[4];
                    best.Route = RequestGap(sc);
                }
                else if (id != best.Id && score > second) { second = score; rival = id; }
            }
            best.Contested = !double.IsNegativeInfinity(second) && rival != best.Id;
            if (best.Contested) best.Separation = first - second;
            return best;
        }

        Result AttributeMentions(Result answer, Utterance u, string text, TurnContext frame, long tick,
                                 string offered, string subject)
        {
            if (answer.Route == "stale" || glossary == null || answer.Reason == "timeout" ||
                text.Length > 160 || u.Line.Length > 96 || u.Line.IndexOf('\0') >= 0) return answer;
            string line = u.Line;
            int verbs = u.Actions.Count, names = u.Names.Count;
            bool proposed = answer.Route == "preview";
            if (Binding.Abandoned.IsMatch(line,u.Scan)) return Hold("withdrawn_clause","cancel");
            if (verbs + names != 0 && Binding.Hesitating.IsMatch(line,u.Scan))
                return answer.Route == "clarify" || answer.Route == "cancel" ? answer : Hold("still_deciding");
            if (verbs == 0 && Binding.Revoke.IsMatch(line,u.Scan) && !Focus.Quoted.IsMatch(line,u.Scan))
                return Hold("retracted_order","cancel");
            if (verbs == 1 && names == 1 && Binding.Narrated.IsMatch(line,u.Scan))
                return Hold("past_tense","none");
            if (!proposed && answer.Route == "clarify" && verbs == 0 &&
                answer.Reason == "pending_choice" && Binding.PastComment.IsMatch(line,u.Scan))
                return Hold("past_comment","none");
            if (verbs != 0 && (Binding.StillPending.IsMatch(line,u.Scan) || Binding.Postponed.IsMatch(line,u.Scan))) return Hold("pending_condition");
            if (Binding.AsideSpeech.IsMatch(line,u.Scan) && (answer.Route != "cancel" || answer.Reason == "retracted_instruction" ||
                answer.Reason == "withdrawn_by_speaker" && verbs == 0 && names == 0))
                return Hold("narrated_action","none");
            if (!proposed && names + verbs <= 2 &&
                (answer.Reason == "pending_choice" || answer.Reason == "withdrawn_by_speaker" ||
                 answer.Reason == "outside_scope" || answer.Reason == "withdrawn" && names + verbs == 0) &&
                Binding.IncompleteInfo.IsMatch(line,u.Scan)) return Hold("conversation","none");
            if (!proposed && (!Binding.Enabled || Binding.NonRequest.IsMatch(line,u.Scan) ||
                Focus.Unfinished.IsMatch(line,u.Scan) || Focus.Inexact.IsMatch(line,u.Scan) ||
                Focus.Uncertain.IsMatch(line,u.Scan) || Focus.Pending.IsMatch(line,u.Scan) ||
                Focus.Performance.IsMatch(line,u.Scan))) return answer;
            // Never let removing a namesake turn a comment into a new command.
            if (Binding.Enabled && verbs == 1 && names == 3 && (proposed || answer.Reason == "conflicting" || answer.Reason == "observation") &&
                Binding.Afterthought.IsMatch(line,u.Scan))
            {
                var first = u.Names[0].Ids;
                var focus = u.Names[1].Ids;
                var topic = u.Names[2].Ids;
                if (first.Count != 1 || focus.Count != 1 || u.Verbs.Count != 1 ||
                    !topic.Overlaps(first) || topic.Overlaps(focus)) return Hold("check_alternatives");
                return BindEditPair(u.Verbs.First(),focus.First(),"corrected_before_aside",text,frame,tick);
            }
            if (Binding.Enabled && !proposed && !Focus.Quoted.IsMatch(line,u.Scan) &&
                (Binding.Recoverable.Contains(answer.Reason) || answer.Reason == "withdrawn_context" ||
                 answer.Reason == "incomplete_request") && !Binding.SwitchBack.IsMatch(line,u.Scan))
            {
                if (verbs == 0 && names == 2 && offered != "" && u.Names[0].Ids.Count > 1 &&
                    u.Names[1].Ids.Count == 1 && u.Names[0].Ids.Contains(u.Names[1].Ids.First()) &&
                    Binding.NarrowName.IsMatch(line,u.Scan) && !Binding.Framed.IsMatch(line,u.Scan) &&
                    !Binding.Negation.IsMatch(line,u.Scan))
                    return BindEditPair(offered,u.Names[1].Ids.First(),"narrowed_reference",text,frame,tick);
                if (verbs == 1 && names == 3 && u.Verbs.Count == 1 && u.Names[0].Ids.Count == 1 &&
                    u.Names[1].Ids.Count == 1 && u.Names[2].Ids.Count == 2 && u.Targets.Count == 2 &&
                    u.Names[2].Ids.SetEquals(u.Targets) && Binding.OppositeMember.IsMatch(line,u.Scan) &&
                    (offered == "" || offered == u.Verbs.First() || subject != ""))
                    return BindEditPair(u.Verbs.First(),u.Names[0].Ids.First(),"pair_contrast",text,frame,tick);
                if (!u.Collision && names == 0 && subject != "" && offered != "" &&
                    (verbs == 1 || verbs == 2 && u.Actions[0].Ids.Contains(offered)) &&
                    !u.Actions[verbs-1].Ids.Contains(offered) && Binding.ChangeVerb.IsMatch(line,u.Scan) &&
                    !Binding.Framed.IsMatch(line,u.Scan) && !Binding.Boundaries.IsMatch(line,u.Scan))
                    return BindEditPair(u.Actions[verbs-1].Ids.First(),subject,"renewed_request",text,frame,tick);
            }
            if (Binding.Enabled && !proposed && u.Collision && !Focus.Quoted.IsMatch(line,u.Scan) &&
                (answer.Reason == "pending_choice" || answer.Reason == "unknown_origin" ||
                 answer.Reason == "shared_name" || answer.Reason == "declined_edit" ||
                 answer.Reason == "withdrawn" || answer.Reason == "interruption" || answer.Reason == "ambiguous_identity"))
            {
                if (verbs == 0 && offered != "" && names == 1 && Binding.SharedQuestion.IsMatch(line,u.Scan))
                    return Hold("shared_name");
                if (verbs == 0 && offered != "" && names == 2 && u.Names[1].Ids.Count == 1 &&
                    Binding.Discarded.IsMatch(line,u.Scan) && !u.Names[0].Ids.Contains(u.Names[1].Ids.First()))
                    return BindEditPair(offered,u.Names[1].Ids.First(),"replacement_name",text,frame,tick);
                if (names == 1 && verbs <= 1 && verbs == u.Verbs.Count && Binding.Spatial.IsMatch(line,u.Scan))
                {
                    int axis = line.StartsWith("the ",StringComparison.Ordinal) || line.Contains(" from ") ? 3 :
                               line.StartsWith("我",StringComparison.Ordinal) ? 4 : 2;
                    var op = verbs == 0 ? offered : u.Verbs.First();
                    if (op != "" && (offered == "" || op == offered || subject != "") &&
                        !glossary.Missing(text,frame))
                    {
                        var query = Queries[axis].Replace("one",u.Names[0].Alias);
                        var selected = live.Ask(query,frame,tick,op);
                        if (selected.Route == "preview" && selected.Verb == op && selected.Reason == Reasons[axis] &&
                            u.Names[0].Ids.Contains(selected.TargetId))
                            return Review(new Result(selected,Reasons[axis]),u,subject);
                        live.Invalidate();
                    }
                }
            }
            if (!Binding.Enabled || u.Collision || verbs + names > 5 || verbs + names == 0 ||
                verbs == 0 && offered == "" || names == 0 && subject == "") return answer;
            // A separate affirmative clause can supersede an earlier edit.
            // Only slots in the turn or a valid previous frame can be retained.
            bool single = !proposed && verbs <= 1 && u.Targets.Count <= 1;
            bool independent = single && verbs == 1 &&
                (answer.Reason == "withdrawn_context" || answer.Reason == "modifier" ||
                 Binding.Recoverable.Contains(answer.Reason)) &&
                Binding.Independent.IsMatch(line,u.Scan) && !Binding.Framed.IsMatch(line,u.Scan);
            bool implicitEdit = single && verbs == 0 && names == 1 && offered != "" && subject != "" &&
                (answer.Reason == "open_correction" || Binding.Recoverable.Contains(answer.Reason)) &&
                Binding.Latent.IsMatch(line,u.Scan) && !Binding.Framed.IsMatch(line,u.Scan);
            if (proposed ? (u.Targets.Count < 2 && u.Verbs.Count < 2) :
                !independent && !implicitEdit && !Binding.Recoverable.Contains(answer.Reason)) return answer;
            bool priorOnly = !proposed && verbs == 0 && names == 2 && offered != "" &&
                             Binding.PriorOnly.IsMatch(line,u.Scan) && !Binding.Ending.IsMatch(line,u.Scan);
            bool restarted = !proposed && verbs >= 1 && Binding.ChangedMind.IsMatch(line,u.Scan) &&
                (verbs > 1 || Binding.Correction.IsMatch(line,u.Scan) || subject != "");
            bool explained = !proposed && verbs == 1 && names == 1 && Binding.WithReason.IsMatch(line,u.Scan);
            if (u.Actions.Any(v => v.Ids.Count != 1) || u.Names.Any(v => v.Ids.Count != 1) ||
                Binding.Boundaries.IsMatch(line,u.Scan) && !priorOnly && !explained || Binding.SwitchBack.IsMatch(line,u.Scan) ||
                Focus.Quoted.IsMatch(line,u.Scan) || Binding.RoleReport.IsMatch(line,u.Scan)) return answer;

            if (proposed && verbs == 1 && names >= 2 && Binding.Adjacent.IsMatch(line,u.Scan) &&
                !Binding.Negation.IsMatch(line,u.Scan) && answer.Verb == u.Actions[0].Ids.First())
            {
                var adjacent = u.Names[names-2].Ids.First();
                return answer.TargetId == adjacent ? answer :
                    BindEditPair(answer.Verb,adjacent,"adjacent_request",text,frame,tick);
            }
            bool explicitPair = !proposed && names == 2 && verbs == 1 &&
                u.Targets.Count == 2 && Binding.ExplicitContrast.IsMatch(line,u.Scan) &&
                !Binding.Framed.IsMatch(line,u.Scan);
            bool correction = implicitEdit || Binding.Correction.IsMatch(line,u.Scan);
            bool restated = single && names == 2 && verbs == 1 &&
                Binding.RepeatObject.IsMatch(line,u.Scan) && !Binding.RoleReport.IsMatch(line,u.Scan);
            bool direct = restated || independent || implicitEdit || explicitPair || explained || restarted || Binding.Command.IsMatch(line,u.Scan);
            bool extra = explained || Binding.Aside.IsMatch(line,u.Scan);
            if (!proposed && !priorOnly)
            {
                if (Binding.Ending.IsMatch(line,u.Scan) || names == 0 && !Binding.Personal.IsMatch(line,u.Scan) ||
                    verbs == 0 && !correction && !Binding.Nominative.IsMatch(line,u.Scan) ||
                    Binding.Question.IsMatch(line,u.Scan) && !(direct && (extra || independent)) ||
                    !correction && !direct && !extra && verbs != 0 && names != 0 ||
                    Binding.Negation.IsMatch(line,u.Scan) && !correction && !extra && !direct) return answer;
            }
            int phase = subject != "" ? 2 : offered != "" ? 1 : 0;
            // For a preview, a slot with no distinct rival is fixed.
            var action = proposed && u.Verbs.Count < 2
                ? FixedMention(answer.Verb)
                : RankMentions(line,u.Actions,offered,phase,'\ue005');
            var item = proposed && u.Targets.Count < 2
                ? FixedMention(answer.TargetId)
                : RankMentions(line,u.Names,subject,phase,'\ue006');
            double delta = Math.Min(action.Separation,item.Separation);
            double margin = Math.Min(action.Route,item.Route);
            bool revised = names >= 2 && item.Position == u.Names[names-1].Position &&
                           Binding.RightCorrection.IsMatch(line,u.Scan);
            if (proposed)
            {
                if (answer.Verb == action.Id && answer.TargetId == item.Id) return answer;
                // A rival can only replace an explicitly contested slot. Ambiguous,
                // omitted or spatially resolved slots stay under the original gate.
                if (answer.Verb != action.Id && !action.Contested ||
                    answer.TargetId != item.Id && !item.Contested ||
                    margin < 1.25 || delta < (revised ? 1.25 : 2.75)) return answer;
                if (!correction && !extra) return Hold("check_alternatives");
            }
            else
            {
                bool narrow = restated || priorOnly && item.Position == u.Names[0].Position && delta > 2.75 ||
                              restarted && (verbs == 1 || action.Position == u.Actions[verbs-1].Position) ||
                              explained || independent || implicitEdit ||
                              explicitPair && item.Position == u.Names[0].Position;
                if (explicitPair && item.Position != u.Names[0].Position) return answer;
                if (margin < (narrow ? -.9 : .25) || Math.Max(verbs == 0 ? -10 : action.Route,
                                             names == 0 ? -10 : item.Route) < (narrow ? .1 : 1) ||
                    Math.Min(action.Active,item.Active) < (narrow ? -1.3 : -.45) || delta < 2.6) return answer;
                if (offered != "" && subject == "" && action.Id != offered && !correction && !(restarted && verbs > 1)) return answer;
            }
            return BindEditPair(action.Id,item.Id,"requested_mention",text,frame,tick);
        }
    }
}
