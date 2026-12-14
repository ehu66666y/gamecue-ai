"""Build just the bilingual guards in the two native command readers.

The application supplies every verb, speaker address, object label and alias.
Literal slot matching runs before these fixed expressions. No game data is
compiled into a regular expression. No reference set is read by this tool.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CS = ROOT / "packages/com.lsm.gameai/Runtime/CommandLanguage.cs"
GD = ROOT / "godot/addons/gamecue_ai/command_language.gd"

# V, N and A stand for literal matches in the host schema. Private markers
# cannot be supplied as text. Keep operators portable between .NET and PCRE2.
PATTERNS = {
    "halt": (
        r"\A(?:#A#[, ]*)?(?:(?:please|hey)[, ]+)?(?:stop|stop it|cancel|abort|hold on|never mind|nevermind|pause|halt|freeze|wait|stop now|undo|cancel that|forget it|no thanks|hold it|nope|not now|nvm|"
        r"停|停止|停一下|停下|停手|取消|撤回|撤销|等会|等等|等一下|算了|不要了|不必了|不用了|先别|算啦|住手|打住|别动|别碰|先别动|都别动|先停)[ ,.!]*(?:please|吧|啦|了|啊)?[ ,.!]*\Z"
    ),
    "report": (
        r'''["“”‘’「」『』]|(?:^| )'[^']{1,120}'(?:$|[ ,.!?])|'''
        r"假设|假如|万一|如果|要是|倘若|比方|譬如|比如|据说|据称|听说|听到|听见|有人说|人家说|上次|上回|之前|昨天|昨晚|上周|早先|曾经|刚才.{0,9}(?:说|问|喊|让|叫)|"
        r"(?:他|她|它|有人|别人|他们|旁人|#A#|队长|队友|同伴|同桌).{0,6}(?:说|问|要我|让我|想让我|想#V#|叫我|喊|提到|老是|建议|要求|负责)|"
        r"写着|写了|记得|台词|复述|口令|指令|命令|举例|模仿|开玩笑|测试一下|照着念|转述|这句|这话|能说|我说过|我说的|我在想|我还以为|有人在|负责#V#|等到|明天|后天|下次|回头再|以后|稍后|待会|过会|之后再|一会[儿再]|晚点|过一阵|还没到|等.{1,10}再|"
        r"(?<![a-z])(?:if|unless|suppose|supposing|imagine|hypothetical(?:ly)?|in case|would happen|pretend|remember|recall|probably|used to|once upon|last (?:time|night|week)|yesterday|earlier|before|ago|tomorrow|tonight|later|eventually|someday|next (?:time|week)|after(?! all)|when(?! you (?:get a|have a|can))|once we|as soon as|in a (?:minute|while)|"
        r"said|says?|asked|asking|told|shouted|yelled|wrote|written|heard|saw|reckons?|requested|suggests?|suggested|quote|repeat|read(?:s)?|example|tutorial|command|instructions?|orders|word(?:s|ing)?|phrase|line|means(?! to)|text|joking|kidding|story|"
        r"(?:he|she|they|#A#) (?:will|wants?|can|could|should|might|would|had|did|is|was)|i (?:did|was|might|could|should|usually|think(?! i(?:'ll| will) (?:go|take|pick|choose))|wonder|guess|will(?! take| choose| go with))|i'll(?! (?:take|choose|go (?:with|for)))|you (?:were|had|did|used to)|we (?:can|could|should|might|will|would|had|did|used))\b"
    ),
    "inquiry": (
        r"请问.{0,16}有人|为什么|为啥|干吗要|哪[个里儿些家种]|哪一|#V#过.{0,12}没|哪边|什么|啥|谁|几[点时个]|怎么|怎样|如何|哪里|能不能告诉|问一下|问问|听懂|解释|意思|翻译|知道|是[谁否]|[吗么]来着|有没有|会不会.{0,10}(?:出|有|不|坏|响|变)|"
        r"(?:#V#|#N#).{0,6}(?:了吗|过吗|过没|了没|完没|了吧|好了吗|好没|没有|行不通|会怎样|需[要不]|多久|多少|代价|步骤|声音|真好|很漂亮)|"
        r"(?<![a-z])(?:who|whose|what|which|where|why|how|whether|did|does|do i|do we|is (?:it|that|the|this|there|#N#|#V#)|are (?:we|they|there)|has|have you|was|were|can (?:i|we)|could (?:i|we)|should (?:i|we)|will (?:it|there|the|#N#)|would (?:it|that)|tell me|explain|translate|do you (?:know|think|remember)|worth|already|finished)\b"
    ),
    "polite": (
        r"(?:能不能|可以|能|方便|麻烦|帮|请|拜托|劳驾|行[吗不]|好[吗不]|给我|来一下|一下|试试|试一下|吧|呗|需要你|要你|就[选要用它]|我[要选]).{0,56}(?:#V#|#N#)|(?:#V#|#N#).{0,42}(?:可以[吗么不]|行[吗么不]|好吗|成吗|一下|吧|呗)|"
        r"(?<![a-z])(?:could i get you to|can i get you to|would you mind|would you please|could you|can you|will you|please|could we have you|i need you to|i want you to|do me a favor|go ahead|for me|i(?:'d| would) like|i(?:'ll| will) (?:go with|take|choose))\b"
    ),
    "no_request": (
        r"请问.{0,16}有人|怎么|谁|哪里|哪儿|为啥|为什么|什么|啥|多久|哪种|多少|几时|哪[个一]|有没有|解释|告诉我|知道|意思|已经|好像|以前|之后|经常|总是|刚[刚才]|完成了|结束了|过了|了啊|了呀|我在|我去|我来#V#|我自己#V#|我已经|没法|总算|"
        r"(?<![a-z])(?:why|who|how|what|where|which|when|did|does|have you|shall i|should i|tell me|explain|thought|wonder|knows?|do you (?:know|think|remember)|already|yesterday|actually happened|the fact that|is (?:it|there)|i also|i just|i (?:always|often)|i have|i've)\b"
    ),
    "descriptive": (
        r"喜欢.{0,10}#N#|讨厌.{0,10}#N#|(?:#N#|#V#).{0,10}(?:在(?:隔壁|旁边的|屋里|外面|这里吗|里面)|颜色|颜色真|很[好漂亮像大难]|[像挺真太真好][好漂亮贵远近有大]|令人|感觉|价钱|有点|好看|不赖|让我想|跟.{0,6}一样|了呢)|"
        r"(?<![a-z])(?:the (?:first |last |second )?#V# of|(?:own|kept|owns|bought|sold|found|saw|lost|broke|gave|admire|missing)|looks?|seems?|smells?|sounds?(?! (?:good|great|fine|okay|perfect))|feels?|reminds?|belongs?|used to be|was|were|is my|is so|is a|is the|isn't|aren't|my favou?rite|too bad|love|like the (?:way|look|sound))\b"
    ),
    "stop": (
        r"算[了啦咯吧]|先放[一下]|先搁|撤了|撤单|搁置|先缓|先打住|不办|先放放|不继续|不做了|作罢|作废|取消|取消掉|撤回|撤销|撤掉|先撤|收回|反悔|改主意|停[一下下来手住止着了吧]|(?:^|[ ,.!])停(?:$|[ ,.!])|等[等下会一]|稍等|打住|打断|中止|终止|放弃|别动|别碰|别管|别弄|别做|别干|别去|别忙|别急|别继续|住手|缓缓|缓一缓|先放着|不用了|不必|没必要|不要了|不干了|先不|暂时不|不需要|不弄|不搞|不麻烦|不玩|不要再|回去吧|回来吧|不作数|不算数?|当我没|当没说|我[自一]己来|我来吧|原样|都不|都别|不选|还是别|先这样|保持现状|"
        r"(?<![a-z])(?:stop|cancel|abort|freeze|pause|halt|undo|withdraw|retract|disregard|stand down|pull back|back off|back out|forget (?:it|that|this|about it|the whole)|call (?:that|it|this) off|call off|scratch (?:it|that|this)|never ?mind|nvm|nope|no thanks|no thank you|nah|neither|nothing|changed my mind|on hold|hold (?:on|up|off|it|that|everything)|wait(?: a (?:sec|second|moment))?|drop (?:it|that|this|the whole thing)|let it be|hands off|leave it be|forget the whole thing|cancel my|skip(?: it| that| this)?|leave (?:it|that|them|those|everything)|as (?:it is|is|you were)|take (?:it|that|this) back|no need|myself|not (?:now|yet|anymore|today)|off the list|i'm good|i'm fine|not interested|cut it out|false alarm|stay put)\b"
    ),
    "negative": (
        r"别|不要|不准|不用|不必|不许|不想|不需要|(?<!能)不能|别再|莫要|勿|不#V#|不可以|千万别|免了|还不|先别|别再|"
        r"(?<![a-z])(?:no|not|never|don't|dont|do not|won't|can't|cannot|wouldn't|shouldn't|anything but|except|leave|without|avoid|rather than|instead of)\b"
    ),
    "revoke": (
        r"^(?:别当真|别往下|等一等.{0,8}(?:别|先不)|刚才.{0,8}(?:无效|作废|别理|取消|撤回|撤了|当我没|当没说)|(?:不|别)要?执行|(?:you know what[, .]*|on second thought[, .]*)(?:forget|leave|stop|hold on|drop|never ?mind|cancel)|undo what i|i take (?:it|that) back|let's not|cancel my last)|"
        r"^(?:撤[回销]|取消|撤掉|作废|打住|停手|停下|别再|别执行|忘了|收回|别理|忽略|算了|先别).{0,18}(?:刚才|前面|上一个|命令|口令|指令|请求|我说)|"
        r"^(?:please )?(?:cancel|forget|never mind|ignore|abort|stop|disregard|retract|scratch|drop|undo|withdraw) (?:my |that |the |this )?(?:last |previous |earlier |old )?(?:request|command|instruction|words|order|thing|what i (?:just )?said)"
    ),
    "repair": (
        r"(?:#N#|#V#).{0,26}(?:不对|错了|说错|改成|换成|改为|改要|改选|改用|重新|换[个一下]|其实|还[是得]|等等|算了[ ,]|应该是|我[是想]说|我要的是|我说的是|我的意思|不[, .]|[, ]不[, .]|[，,]要|[, ]是|[, ]就|才对|不如|[ ,]选|[ ,]换|[ ,]改).{0,28}(?:#N#|#V#)|"
        r"(?:#N#|#V#).{0,32}(?<![a-z])(?:no[, ]|nope|wait|i (?:meant|mean)|sorry|make (?:it|that)|actually|hold on|on second thought|change (?:that|it|of)|switch (?:that|it|to)|rather go|correction|cancel that|scratch (?:it|that)|wrong one|i take that back|but (?:do|please|go)|i[' ]d rather|or rather|then again|i changed my mind)\b.{0,32}(?:#N#|#V#)|"
        r"#N#.{0,36}#N#.{0,12}(?:才对|好了|instead\b|rather\b|is what i meant)"
    ),
    "prefer_last": (
        r"(?:不是|别[用选拿要]?|不选|不要|排除|不用|不[要是]|除了?|先不|不用管|放过|跳过|忽略).{0,12}#N#.{0,25}#N#|"
        r"(?<![a-z])(?:not|don't|dont|do not|skip|anything but|except|instead of|rather than|forget|avoid|leave|ignore|no)\b.{0,26}#N#.{0,28}#N#|"
        r"#N#.{0,10}(?:算了|不要|别动|不对|不用|错了|免了|先放|先不|不行).{0,18}#N#"
    ),
    "prefer_first": (
        r"#N#.{0,18}(?:不是|而非|别[用选拿要]?|不要|不用|不[是选]|排除|除了?|放过|忽略|不包括).{0,14}#N#|"
        r"#N#.{0,28}(?<![a-z])(?:not|don't|dont|do not|skip|except|instead of|rather than|forget|avoid|leave|ignore|but not|anything but)\b.{0,30}#N#"
    ),
    "exclude": (
        r"(?:不是|排除|除了|不要选|别选|不选|不要用|别用|不[是要]).{0,10}#N#.{0,22}(?:另|那|其[余他]|换|其他|随便)|"
        r"除了?#N#(?:以外|之外|外)|(?:换|另|选|来|要|用).{0,14}(?:不是|非|排除)#N#|"
        r"(?<![a-z])(?:anything but|except|other than|excluding|not (?:the )?#N#.{0,12}(?:the )?other|(?:the )?other.{0,18}not (?:the )?#N#)"
    ),
    "many": (
        r"或者|还是.{0,6}[呢?]|二选一|都行|随[便意]|随你|任意|两[个只件台边]|俩|全部|统统|一起|分别|都#V#|每一?[个只件台]|挨个|"
        r"(?<![a-z])(?:or|both|either|any|each|whichever|whatever|all|every|everything|anything|something|some|random|other one|one of (?:them|these|those)|pick one|anyone)\b"
    ),
    "uncertain": (
        r"不确定|没想好|还没决定|我也不知道|我不知[道得]选|也许|说不定|弄不清|纠结|没搞清|选不出|"
        r"(?<![a-z])(?:not sure|can't decide|haven't decided|i don't know|dunno|maybe|perhaps|possibly|not certain|not decided|unsure)\b"
    ),
    "left": r"左[边側侧面手方端首起]|靠左|偏左|最左|左的|左[头前后]|(?<![a-z])(?:left(?:most| hand| side)?|furthest left|far left)\b",
    "right": (
        r"右[边側侧面手方端首起]|靠右|偏右|最右|右的|右[头前后]|"
        r"(?<![a-z])(?:right(?:most| hand| side)?(?! (?:now|away|here|there|out|back|next|by|beside|in|over|under|at))|far right)\b"
    ),
    "close": (
        r"近|最靠|靠着|挨[着我你]|紧挨|旁[边側侧]|边上|身[边旁前]|手[边旁头]|这[边头侧]|你那[边头侧]|跟前|眼前|脚边|手边|不用走|顺手|"
        r"(?<![a-z])(?:nearest|nearer|near|close(?:r|st)?|nearby|next to|beside|right by|by (?:me|you|#A#)|(?:your|my) (?:end|side|feet|hand)|at hand|easiest|least (?:walking|steps|effort)|this side|over here|by (?:my|your))\b"
    ),
    "far": r"远|那头尽头|(?<![a-z])(?:far(?:ther|thest)?|furthest|further|most distant|more distant|other end|longest walk)\b",
    "player": (
        r"(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在)我|我(?:的)?(?:身|旁|面前|手|跟前|脚|这里|这儿|头|这|左|右|近|远|眼前|的位置|站)|(?:离|距).?玩家|这[边头侧]|"
        r"(?<![a-z])(?:to me|from me|by me|near me|nearest me|closer me|beside me|on me|my (?:side|end|feet|spot|position|hand|left|right)|where i|this side|over here|(?:to|from|near|by|next to|beside) (?:the )?player)\b"
    ),
    "actor": (
        r"(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在)(?:你|您|#A#)|(?:你|您|#A#)(?:的)?(?:身|旁|面前|手|跟前|脚|那里|那儿|那|左|右|近|远|眼前|的位置|站)|"
        r"(?<![a-z])(?:to|from|by|near|nearest|beside|closest|for|on|me and) (?:you\b|#A#)|(?<![a-z])(?:your (?:side|end|feet|spot|position|hand|left|right)|where you|#A#'s (?:side|end|feet|position))\b"
    ),
    "looking": r"我(?:正|在|正[在盯])?(?:看着|盯着|对着|指着)|我视线|(?<![a-z])i(?:'m| am) (?:looking|staring|pointing) at\b",
}

PATTERNS.update({
    "polite_when": r"^when you (?:get a chance|have a moment|can)[, ]+(?:#A#[, ]*)?(?:please )?#V#",
    "history": r"之前|曾经|刚[刚才]|昨[天晚]|我记得|以前|上回|上次|once upon|used to|last time",
    "whichever_near": r"(?:whichever|which one).{0,30}(?:nearest|closest|furthest|farthest|leftmost|rightmost)|哪.{0,8}最[近远]|最[近远].{0,10}就哪",
    "relative_query": r"(?:[你我]|#A#)离哪.{0,9}最[近远].{0,8}就哪|哪.{0,10}最[近远].{0,8}就.{0,5}哪|(?:to|from|near|by) where (?:you|i)(?:'re|'m| are| am| stand)|when you get a chance",
    "resume": r"(?:算[了啦]|免了|不要了|不用了)[, .]*(?:就|还是|改|选|挑|要|来|换|先|拿).{0,6}#N#",
    "near_me_not_you": r"(?:to|by|near|beside) me[, ]+not (?:to |by )?you|不.{0,7}你.{0,7}近.{0,10}我.{0,4}近|not .{0,15}(?:by|near|to) you.{0,24}(?:by|near|to) me",
    "near_you_not_me": r"(?:to|by|near|beside) you[, ]+not (?:to |by )?me|不.{0,7}我.{0,7}近.{0,10}你.{0,4}近|not .{0,15}(?:by|near|to) me.{0,24}(?:by|near|to) you",
    # Right/left/near are also discourse words and past tense. A bare
    # relative answer needs an actual spatial phrase, not just a substring.
    "background": (
        r"看[见到].{0,10}(?:#V#|#N#)|附近有|还?在(?:这个|那个)?(?:旁边|那边|这边|外面|里面)[啊呀呢吧吗]?|"
        r"^(?:i|we|they|he|she) (?:met|put|bought|remember|left|saw|got|think(?! i(?:'ll| will))|know)|"
        r"(?<![a-z])(?:that's right|that is right|right about|right answer|right thing|is (?:heavy|broken|empty|full|here|there|mine|yours)|"
        r"used|took|yesterday|was|were|months? ago|last year|went|failed|has been|keeps|old one is)\b"
    ),
    "bare_no": r"^(?:no|don't|do not|not that|don't (?:touch|do) (?:that|it)(?: after all)?|let's not|not either|不|不了|不行|不要|别|不用|算啦|不必)[ ,.!]*$",
    "terminal": (
        r"(?:#N#|#V#).{0,64}(?:算了|停下|停手|停一下|撤回|取消|别动|别弄|不做了|作废|别[再去]|不用了|还是别|就这样|不要了|当我没说|"
        r"(?<![a-z])(?:stop|wait|cancel|forget it|no thanks|never ?mind|hold on|scratch that|drop it|don't do it|not now|stand down|changed my mind|leave it))"
        r"(?:[ ,.!]*(?:please|thanks|for now|谢谢|了|吧|啊))?[ ,.!]*$|"
        r"(?:别|不用|不要).{0,14}#N#.{0,10}(?:别|不用|不要).{0,14}#N#|"
        r"(?:don't|do not|never).{0,24}#N#.{0,20}(?:don't|do not|never).{0,24}#N#"
    ),
    # A proposition about a past result or the speaker's own plan is
    # evidence against an imperative, even if the old verb is in focus.
    "remote_clause": (
        r"^.{0,12}(?:要是|只要|假[若使]|倘若|如果|万一|当.+?时|等.{1,8}(?:再|后)|明天|下次|以后|来年|稍后|晚点|刚刚听|昨天|前[天年]|下回)|"
        r"别人[让要求叫]|人家[说讲要]|有人(?:说|问|叫|喊|写|让|在)|[他她它](?:让|说|要我|叫|喊|问|想要)|[他说她]刚才(?:说|问)|"
        r"[队同][友事伴].{0,8}(?:说|叫|让|问|喊)|谁[说让]|是不是|了吗[?？]?$|了没[?？]?$|"
        r"(?<![a-z])(?:someone|he|she|they|a friend|my friend|#A#|we|i) (?:told|asked|reported|ordered|said to|shouted|suggested|wants me|mentioned|tells|asks|wrote|saw)|"
        r"(?<![a-z])(?:what if|unless|if(?! (?:there's time|you (?:could|would|can|please|don't mind)|that helps|possible))|"
        r"suppose|imagine|tomorrow|next time|yesterday|last week|later on|next week|once we|when (?:he|she|we|i|the)|"
        r"you said|they said|they told|i heard|i remember|i'd never|wonder whether|pretend|story about|before i said|if i said|they think)\b"
    ),
    "past_event": (
        r"(?:#V#|#N#).{0,12}(?:了[没吗么吧?]|完了|过了|过没|过[这种这那]|弄完|了没)|"
        r"(?:刚刚?|刚才|之前|上次|昨天|早就|刚刚才).{0,18}(?:是不是|有没有|没|已经|怎么|就|谁|不是|你|#V#)|"
        r"原来|那时候|小时候|以前|印象里|还记得|我见过|我看过|我听过|听过|早些时候|我打算|我准备|我计划|我自己(?:会|能|想|要|打算)|"
        r"我.{0,12}(?:打算|以后|有空|再|等下|待会儿|明天|下次).{0,15}#V#|等.{0,15}(?:跑完|结束|完成|好了|到了|过了|之后|再|时候)|"
        r"(?<![a-z])(?:i(?:'m| am) (?:planning|going|saving|about|thinking|hoping|waiting|supposed|trying|doing|meant)|"
        r"i (?:plan|intend|hope|promised|tried|used|was going|was planning|had to|got to|remember|watched)|"
        r"(?:she|he|they|someone|we) (?:just|even|always|already|actually|suggested)|"
        r"have you|were you|did you|you (?:once|already|just|ever|always|remember)|last (?:year|time|month)|"
        r"planning to|(?:do|did) you (?:see|hear|know)|gonna|in the past|was supposed|i used to|want(?:s|ed) (?:me|us|him|her|them) to)\b"
    ),
    "quoted_event": (
        r'''["“”「」『』]|(?:^| )'[^']{1,120}'(?:$|[ ,.!?])|'''
        r"听[说见到]|假如|假设|复述|举个例|拿.+?举例|写着|她说|他说|他们说|别人说|问我|台词|提到|"
        r"(?<![a-z])(?:someone said|they said|she said|he said|he says|she says|asked me|told me|i heard|heard you|"
        r"repeat after|read out|suppose|imagine|quoted?|quoting|written|hypothetical|pretend|say the words|example)\b"
    ),
    "qualifier": (
        r"#V#.{0,25}(?:,|[.!]).{0,8}(?:等[会下].{0,5}(?:可能|也许|或许|还要|要用)|"
        r"(?:别|不要|不用)(?![^,]{0,8}(?:#V#|#N#)).{0,10}(?:着|伤|断|漏|吵|碰到|错过|太|坏|翻|弄脏|压到|打扰))|"
        r"(?<![a-z])(?:this|each|next|every|at the|at this) stop\b"
    ),
    "request_completion": r"^(?:请|帮[我忙]|能帮|你能|可以帮|麻烦|劳驾).{0,30}#V#了(?:[么吗吧]|$)",
    "topic": (
        r"^(?:#A#[, ]*)?(?:[这那]?[两三几俩]|[在从]?这组|就从|在|从)?(?:[个台条件组种棵路套块本处辆把面支盆只边张幅卷])?#N#(?:[里中]|里面|这组|当中|的话|先|用|要|挑|选|这个|那边|就|[, ])|"
        r"^(?:#A#[, ]*)?(?:of|from|among|between|out of|for|on|as for) (?:the |these |those )?(?:two |three |four |five )?#N#|"
        r"#N#.?(?:里|中|选|用|挑|就|拿).{0,12}#N#.{0,18}#N#"
    ),
    "late_correction": (
        r"(?:#N#|#V#).{0,34}(?:说反|喊反|说错|看错|听错|搞错|想错|改[选用为成]|弄反|我(?:是说|说的是|要说|其实要|指的是|想说的|要的是|的意思)|"
        r"(?<![a-z])(?:i meant|i mean|i want(?:ed)? (?:you to|the)|actually|make (?:it|that)|sorry|rather|on second thought|switch to|my mistake|i changed my mind|i misspoke|wrong one|hold on|correction|no[, ]|sorry[, ]|uh[, ]|er[, ]))"
        r".{0,30}(?:#V#|#N#)|(?:#N#|#V#).{0,24}(?:#N#|#V#)[,. ]{1,4}(?:说反了|说错了|才对|改了|sorry\b|instead\b|i mean\b|rather\b|i was wrong\b)"
    ),
    "late_omit": (
        r"#N#.{0,18}#N#.{0,8}(?:不用|别动|别管|不要|留着|不选|别碰|不动|免了|放着)|"
        r"#N#.{0,20}#N#.{0,10}(?:leave (?:it|that)|can wait|stay(?:s)?|is fine|unchanged|alone)\b"
    ),
    "strong_no": (
        r"^(?:#A#[ ,]*)?(?:请|可|麻烦|那就|还是)?(?:不用[啦了咯吧哈]|不用再|不用麻烦|那就不用|别忙|先不弄|先放着|先搁着|"
        r"不必|别做|不劳烦|我不想|打消|算了|就这样|到此为止|不用管|不要了|不想了|都别|什么也别|甭管|不需要|先不要|用不着|没必要|还是算了|你别管|先缓缓|先不做|先打住|保持原样|原样就好)|"
        r"^(?:#A#[, ]+)?(?:no[ ,.!]+(?:thanks?|leave|don't|stop|let|skip|not)|let's (?:skip|stop|cancel|drop|leave)|let (?:it|that) (?:go|rest|be)|"
        r"don't bother|do not bother|keep (?:it|those|everything|that) as|i(?:'ve| have)? changed my mind|disregard|abort|"
        r"cancel (?:it|this|that|the|both)|forget (?:it|about)|scratch that|never ?mind|no need|stop (?:now|there|it|please)|"
        r"i'll (?:do it|handle|take care of|manage)|we(?:'re| are) (?:done|good))\b"
    ),
    "real_stop": (
        r"撤销|取消|打住|别做了|停下|到此为止|别继续|放弃|算[啦了吧]|不弄了|别再|"
        r"(?<![a-z])(?:halt|urgent stop|abort|quit|cancel(?: it)?|never ?mind|stop (?:now|everything)|changed my mind|forget it)\b"
    ),
    "polite_clause": (
        r"^(?:可否|请你|能不能|可不可以|麻烦|拜托|劳驾|帮[我忙]|求你)|"
        r"(?<![a-z])(?:what i (?:want|need|would like) you to|it has to be|i(?:'d| would) go (?:with|for)|i could (?:use|go for)|"
        r"i (?:want|need|choose|pick|prefer|would like)|let's (?:try|go with|do)|how about|can we|could we|could i get you to|"
        r"would (?:you|ya)|can (?:you|ya)|could (?:you|ya)|if you (?:would|could|can|don't mind|please)|"
        r"if (?:possible|there's time|that helps|you like|you've got time)|when you (?:get|have|can))\b"
    ),
    "timing": (
        r"(?:#V#|#N#).{0,30}(?:[ ,](?:before|while|when you|if you (?:would|can|could|please)|if (?:possible|there's time|that helps))\b)|"
        r"(?<![a-z])(?:when you #V#|if you (?:would|could|please|can|don't mind))"
    ),
    "direct_form": (
        r"(?:^|[,.!])(?:#A#[, ]*)?(?:请|请你|你|先|帮|给|把|将|麻烦|趁|快|快点|顺便|抽空|记得|现在|赶紧|试着|就|选|用|拿|来|做|处理|还是|替|轮到|让|去|给我)?"
        r"(?:.{0,8}#N#.{0,10})?#V#|(?:先|替|请|给|把|让|去|就|选|来|处理|帮忙|麻烦|要|打算让你).{0,9}#V#|"
        r"^#N#(?:就|吧|先|上|那|这)|(?:用在|就用|想要|我想|我要|我选|挑|推荐|试试|去找).{0,6}#N#|"
        r"(?:^|[,.!]) *(?:#A#[, ]*)?(?:please |can you |could you |just |go ahead and |do |go |now |quickly |kindly |let's |then |maybe |let's just )?#V#|"
        r"^#N#[,!. ]*(?:please|thanks|would be|all the way|for me|if |it is|this time|first|instead|i guess|works|will do)"
    ),
    "information": (
        r"(?:[有没]有|知道|记得|请问|问问|怎么|为什么|是谁|哪[里儿]|什么|为啥|能告诉|想知道|能否告诉).{0,24}(?:#V#|#N#)|"
        r"(?<![a-z])(?:why|how (?!about)|who|tell me|do you know|when did|when will|where (?!i|you)|did you|what (?!i (?:want|need|would like)))(?:.{0,36})(?:#N#|#V#)"
    ),
    "distant_adjective": (
        r"(?:最|更|比较|挺|偏|稍|太)远|离.{0,8}远|远[一点些处]|"
        r"(?<![a-z])(?:farthest|furthest|farther|further|more distant)\b"
    ),
    "close_adjective": (
        r"(?:最|更|比较|挺|偏|稍|太)近|离.{0,8}近|近[一点些处]|"
        r"(?<![a-z])(?:nearest|closest|closer|nearer)\b"
    ),
    "ambiguous_quantity": (
        r"俩都|全部一起|任选|都可以|你随意|都[给用帮]|随便哪|"
        r"(?<![a-z])(?:both|either|one of the|either of|neither of|any of|or the|not sure which)\b"
    ),
    "cardinal_answer": (
        r"^(?:#A#[, ]*)?(?:请|把|就|先|给我|选|我要|我想|想用|用|挑|来|那个|那个在|最|靠|更)?(?:你|我|您|#A#)?(?:最|的|手|偏|在|靠)?[左右](?:边|手|面|侧|的|方|头|那个|那一?[个件只台本]|$)|"
        r"(?<![a-z])(?:the |on |your |my |to the |far |very |one |go |take |pick |choose |the one to (?:your|my) )?(?:left|right)(?:most|[ -]hand| side| one| please|[,!.?]|$)"
    ),
    "selection": (
        r"你[做定选挑看]|这[些俩]|那[些俩]|哪[个件台只]|那一?[个把件处台只组套些]|这一?[个把件处台只组套些]|那个|这个|它|就[它这那]|这边|随便|任[意一]|哪[个台只]都|都行|其余|另[一外]|"
        r"(?<![a-z])(?:that|this|the other|another|you decide|your call|i'll take|i'll go with|choose|i pick|i want|it(?: please)?$|either one|anything works|up to you)\b"
    ),
    "indirect": (
        r"谁知|这[句话]|[他说她]说|有[人些]说|他说|她说|说过|据说|说要|说别|说不|问我|问你|原话|刚才说|假如|如果|昨天|为什么|怎么|何时|[哪什]么|"
        r"(?<![a-z])(?:if|suppose|said|says|heard|told|wrote|asked|quoting|repeat|yesterday|did|why|how|when|what|who|whether|example|word|phrase|mean[s]?)\b"
    ),
})


def policy(has_verb, has_item, many_verbs, many_items, offer, hit):
    """Return a slot selection or a terminal decision. No effects or IDs."""
    multi = many_items or many_verbs
    if hit("halt") or hit("revoke"):
        return "cancel:withdrawn"
    if hit("quoted_event") or hit("remote_clause"):
        return "none:reported"
    change = multi and hit("late_correction")
    if hit("past_event") and not change and not hit("request_completion"):
        if hit("real_stop") and not hit("indirect"):
            return "cancel:withdrawn"
        return "none:past"
    if hit("strong_no") and not change and not hit("prefer_last") and not hit("indirect"):
        return "cancel:withdrawn"
    if hit("information") and not hit("relative_query"):
        return "none:question"
    if change and not hit("terminal") and not hit("prefer_first") and not hit("real_stop"):
        return "last"
    polite = hit("polite_clause")
    clause = hit("direct_form")
    if hit("report") and not hit("polite_when") and not hit("timing") and not (polite and not hit("indirect")):
        if hit("stop") and not hit("indirect") and not hit("history") and not multi:
            return "cancel:withdrawn"
        return "none:reported"
    if (hit("terminal") and not hit("qualifier")) or hit("bare_no"):
        return "cancel:withdrawn"
    if hit("background") and (not has_verb or not hit("polite")) and not hit("stop"):
        return "none:background"
    if hit("uncertain"):
        if has_verb or has_item or offer:
            return "clarify:undecided"
        return "none:conversation"
    if hit("inquiry") and (hit("no_request") or not hit("polite")) and not hit("relative_query") and not polite:
        return "none:question"
    if hit("descriptive") and not hit("polite") and not polite and not clause:
        return "none:observation"
    if many_items:
        if hit("late_omit") and not hit("prefer_last"):
            return "first"
        if hit("many") and not hit("exclude"):
            return "clarify:multiple"
        first = hit("prefer_first")
        last = hit("prefer_last")
        if first and last:
            return "clarify:conflicting"
        if first:
            return "first"
        if last or hit("repair"):
            return "last"
        if hit("stop") or hit("negative"):
            return "cancel:withdrawn"
        return "clarify:multiple"
    if has_item and hit("exclude") and not many_verbs:
        return "exclude"
    if many_verbs and hit("repair"):
        return "last"
    if (hit("near_me_not_you") or hit("near_you_not_me")) and not hit("stop") and not hit("far"):
        return "single"
    if (hit("stop") or (hit("negative") and (has_item or has_verb))) and not (has_verb and has_item and hit("qualifier") and not hit("real_stop")):
        if hit("resume") and has_item and offer:
            return "single"
        return "cancel:withdrawn"
    if many_verbs:
        return "clarify:multiple"
    if not has_verb and not offer:
        return "none:no_action"
    if not has_verb and not has_item and not (hit("close") or hit("far") or hit("left") or hit("right") or hit("looking")):
        if hit("selection") or hit("many"):
            return "clarify:no_target"
        return "none:conversation"
    if not has_item and not has_verb and (hit("left") or hit("right")) and not hit("cardinal_answer"):
        return "none:background"
    if hit("many") and not hit("whichever_near") and (not clause and not polite or hit("ambiguous_quantity")):
        return "clarify:multiple"
    return "single"


def axis(hit):
    if hit("near_me_not_you") and not hit("far"):
        return "player_near"
    if hit("near_you_not_me") and not hit("far"):
        return "actor_near"
    left = hit("left")
    right = hit("right")
    near = hit("close")
    far = hit("far")
    sight = hit("looking")
    if near and far:
        if hit("distant_adjective") and not hit("close_adjective"):
            near = not far
        if hit("close_adjective") and not hit("distant_adjective"):
            far = not near
    if (left and right) or (near and far) or (sight and (left or right or near or far)):
        return "conflict"
    if left:
        return "left"
    if right:
        return "right"
    if sight:
        return "gaze"
    if near or far:
        player = hit("player")
        actor = hit("actor")
        if player and actor:
            return "conflict"
        if player:
            if far:
                return "player_far"
            return "player_near"
        if far:
            return "actor_far"
        return "actor_near"
    return "name"


def expand(pattern):
    for i, slot in enumerate("VNA"):
        pattern = pattern.replace("#" + slot + "#", chr(0xE000 + i))
    return pattern


def emit(method, cs):
    """A deliberately small, checked expression subset, translated without eval."""
    import ast
    import inspect
    tree = ast.parse(inspect.getsource(method)).body[0]
    declared = {a.arg for a in tree.args.args}
    tabs = "    " if cs else "\t"

    def expression(node):
        if isinstance(node, ast.Name) and node.id in declared:
            return "p_" + node.id
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return json.dumps(node.value)
        if isinstance(node, ast.Call) and node.func.id == "hit":
            key = node.args[0].value
            assert key in PATTERNS
            return f'Patterns[{list(PATTERNS).index(key)}].IsMatch(text)' if cs else \
                f'(_patterns[{list(PATTERNS).index(key)}].search(text) != null)'
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return ("(!" if cs else "(not ") + expression(node.operand) + ")"
        if isinstance(node, ast.BoolOp):
            op = (" && " if cs else " and ") if isinstance(node.op, ast.And) else (" || " if cs else " or ")
            return "(" + op.join(map(expression, node.values)) + ")"
        raise ValueError(ast.dump(node))

    def block(statements, depth):
        prefix = tabs * depth
        for node in statements:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue
            if isinstance(node, ast.If):
                cond = expression(node.test)
                yield prefix + (f"if ({cond})" if cs else f"if {cond}:")
                if cs:
                    yield prefix + "{"
                yield from block(node.body, depth + 1)
                if cs:
                    yield prefix + "}"
                assert not node.orelse
            elif isinstance(node, ast.Return):
                yield prefix + "return " + expression(node.value) + (";" if cs else "")
            elif isinstance(node, ast.Assign):
                name = node.targets[0].id
                declare = "" if name in declared else "var "
                declared.add(name)
                yield prefix + declare + "p_" + name + " = " + expression(node.value) + (";" if cs else "")
            else:
                raise ValueError(ast.dump(node))

    args = ["string text" if cs else "text: String"]
    args += [("bool p_" + a.arg if cs else "p_" + a.arg + ": bool") for a in tree.args.args[:-1]]
    if cs:
        yield "        static string " + method.__name__.title() + "(" + ", ".join(args) + ")"
        yield "        {"
        yield from block(tree.body, 3)
        yield "        }"
    else:
        yield "static func _" + method.__name__ + "(" + ", ".join(args) + ") -> String:"
        yield from block(tree.body, 1)


def code(cs):
    indent = "            " if cs else "\t"
    if cs:
        yield "        static readonly Regex[] Patterns ="
        yield "        {"
    else:
        yield "static var _patterns := ["
    for key, value in PATTERNS.items():
        pattern = expand(value)
        re.compile(pattern)
        # ASCII sentinels in the sources make the substitutions auditable.
        literal = json.dumps(pattern, ensure_ascii=False)
        for i in range(3):
            literal = literal.replace(chr(0xe000 + i), "\\ue00" + str(i))
        if cs:
            yield indent + "new Regex(" + literal + ", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // " + key
        else:
            yield indent + "RegEx.create_from_string(" + literal + "), # " + key
    yield "        };" if cs else "]"
    key = list(PATTERNS).index("topic")
    yield ""
    if cs:
        yield f"        static bool Topic(string text) => Patterns[{key}].IsMatch(text);"
    else:
        yield ""
        yield "static func _topic(text: String) -> bool:"
        yield f"\treturn _patterns[{key}].search(text) != null"
    for method in (policy, axis):
        yield ""
        if not cs:
            yield ""
        yield from emit(method, cs)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="Regenerate both native readers in place")
    args = cli.parse_args()
    for path in (CS, GD):
        cs = path == CS
        prefix = "        // " if cs else "# "
        old = path.read_text("utf8")
        before, unused = old.split(prefix + "BEGIN command_grammar.py\n")
        _, after = unused.split(prefix + "END command_grammar.py\n")
        fresh = (before + prefix + "BEGIN command_grammar.py\n" + "\n".join(code(cs))
                 + "\n" + prefix + "END command_grammar.py\n" + after)
        if args.write:
            path.write_text(fresh, encoding="utf8", newline="\n")
        elif fresh != old:
            raise SystemExit("Stale command grammar: " + path.name)
    print("Both readers agree with the shared command grammar.")


if __name__ == "__main__":
    main()
