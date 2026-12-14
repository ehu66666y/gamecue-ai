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

if __package__:
    from .scene_prefilter import build, cs_index, gd_index
else:
    from scene_prefilter import build, cs_index, gd_index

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
        r"或者|还是.{0,6}[呢?]|二选一|都行|随[便意]|随你|任意|两[个只件台边]|(?<![我咱你他她它们])俩|全部|统统|一起|分别|都#V#|每一?[个只件台]|挨个|"
        r"(?<![a-z])(?:or|both|either|any|each|whichever|whatever|all|every|everything|anything|something|some|random|other one|one of (?:them|these|those)|pick one|anyone)\b"
    ),
    "uncertain": (
        r"不确定|没想好|还没决定|我也不知道|我不知[道得]选|也许|说不定|弄不清|纠结|没搞清|选不出|"
        r"(?<![a-z])(?:not sure|can't decide|haven't decided|i don't know|dunno|maybe|perhaps|possibly|not certain|not decided|unsure)\b"
    ),
    "left": r"左[边側侧面手方端首起]|靠左|偏左|最左|左的|左[头前后]|(?<![a-z])(?:left(?:most| hand| side)?|furthest left|far left)\b",
    "right": (
        r"右[边側侧面手方端首起]|靠右|偏右|最右|右的|右[头前后]|"
        r"(?<![a-z])(?<!all )(?<!you're )(?<!that's )(?<!quite )(?<!, )(?:right(?:most| hand| side)?(?! (?:now|away|here|there|out|back|next|by|beside|in|over|under|at))|far right)\b"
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


# Interpret scope on the masked skeleton. Only the host can turn a #V#
# and a #N# into an authorized pair. An offer fills a missing verb, never
# the subject of a quote, a story or a future request.
SEP = r"(?:^|[,;.!?…—] *)"
ADDR = r"(?:#A#[, ]*)?"
PATTERNS.update({
    "framed": (
        r"(?:(?:发|听|看|收到|念|写|读)(?:过|见|到|着|出)?|那条|这一|这条|[一上]个|[上这]一?[关轮次场])[的那这条份个]*"
        r"(?:提示|教程|指示|任务|说明|按钮|文字|文字提示|彩蛋|标记|台词|字条|指令|标语|公告|要求)(?:上|里|中)?(?:[是为让要叫说]|写着|显示)|"
        r"(?:上[个一]?[关轮次场周局部回节步把章]|昨天|当时|方才|刚刚|原来|先前|之前|我曾经|上一次).{0,9}#V#(?:过|完|的|[好着了]的)|"
        r"[所讲提]的[是那这].{0,24}(?:#N#|#V#)|"
        r"(?:说|告诉|问|表示|提到|觉得|猜|估计|打赌|说过|喊|记得)(?:他|她|我|咱|你|它|#A#)(?:们)?(?:会|能|可以|该|应该|要|想|得|会不会|有|将|不能|不要|别)|"
        r"(?:哥|姐|妈|爸|人|手|员|同学|老板|朋友|弟|妹|老师|玩家|队长|导游|路人|向导|老[王张李])(?:曾经|刚才|之前|刚|老是|一直|昨[天晚])?(?:说|叫|问|告诉|让|喊|提议|建议|要求)|"
        r"(?:#V#|#N#).{0,5}是我(?:自己)?(?:弄|做|处理|办|选|看|买|带|找|送|放|装)|"
        r"(?:开玩笑|我说着玩|不是真[让要的]|举[个例]|他会|她会|讨论|会不会|讲解|从前|转述|念一遍|复述|开个玩笑|你说过|我听说|听说过)|"
        r"(?:记得|听到|想象|好奇|你知道|我以为)(?:你|她|他|我|#A#)|"
        r"(?<![a-z])(?:imagine|suppose|pretend|if i|if we|if they|i heard|i remember|you remember|you told|he said|she said|"
        r"(?:my|your|the|a) [a-z]+ (?:said|asked|ordered|told|says|wants|wanted|used to)|the (?:text|message|instructions?|label|sign|guide|button|screen|quest|caption|tutorial) (?:says|means|reads|shows|wants)|"
        r"(?:in|at|on|during|from) (?:a |the |my |our )?(?:last|previous|prior|past|earlier|first|next) [a-z]+|"
        r"(?:asked|told|said|wants|wanted|tells|ordered) (?:me|you|them|us|him|her|#A#) (?:to|could|would|can|will|should)|"
        r"(?:he|she|they|the player|i|we) (?:used to|always|usually|normally|did|done|was|were) #V#|"
        r"(?:he|she|they|someone|somebody|the other|nobody) (?:can|could|would|should|wants|said|asked|does|will|is|was|did)|"
        r"my turn to|it was me|earlier today|yesterday|last night|last time|an example|a joke|is a joke|i'm kidding|not a request|i'd never ask)\b"
    ),
    # Absolute, present-tense withdrawals bind to the active offer even
    # when the rest of the message supplies an explanation or a compliment.
    "drop": (
        rf"{SEP}{ADDR}(?:现在|你|你先|先|请|麻烦|算了|那|那个|这次|这回|咱们|我们|暂时|还是|都|两个|全都)?"
        r"(?:撤[了单回销掉下]|别再|不要再|别接着|先别|先不|取消|打住|不用[了啦吧]|不必[了啦]|免了|算了|停[手下住止]|暂[停止]|够了|放弃|作废|别继续|别忙|回去吧|回来吧|不劳[烦驾]|不用麻烦|算啦|搁置|"
        r"不[想要用必]再|不要[了啦]|都别|都不|都算|我自己[来弄搞]|别(?:#V#|[^让#]{1,5}了)|不必#V#|到此为止|到这[儿里]就|不用#V#|不要#V#)|"
        r"(?:#V#|这个|这一?步|这事|这一?项|这个事|刚才那[个句]|上个|刚刚的|刚才的|那[个件]|那一步).{0,7}(?:跳过|免了|取消|不算|不用了|算了|先放|就不|停了|别做|不要了|作废|回头再|之后再)|"
        r"(?<![不没])(?:不必|不用|别再|不要|不要再|无需|别帮我|别给我|不用你|甭|先别).{0,6}(?:#V#|做|弄|干|动|碰|管|继续).{0,3}(?:[啦了吧啊]|$|[,!.])|"
        r"(?:^|[,.!?])[^,.!?#]{1,5}(?:就|先|还是|也)?(?:不用|不必|不要|别)(?:再|管它|管了|弄|做|了|#V#|[一-龥]{1,4}了)|"
        rf"{SEP}{ADDR}(?:(?:hey|now|please|yeah|no|on second thought|actually|just|nah|ok|well|fine|wait)[ ,]+){{0,3}}"
        r"(?:cancel|abort|stop (?:it|that|there|the|#V#|this|now|please|everything)|stand down|forget (?:it|that|about|the|this|my|doing|#V#|what)|"
        r"drop (?:it|that|the|this|#V#|my)|scratch (?:that|it|the)|skip (?:#V#|the|that|this|it)|leave (?:it|things|everything|those|them)|"
        r"don't (?:do|go|bother|touch|#V#|worry|change|start|finish|mess|continue|need|move|make)|do not (?:touch|#V#|do|keep|go|move|mess|change|bother)|"
        r"(?:no|never|don't|do not|nothing to) #V#|back (?:off|up|out)|never ?mind|hold (?:up|on|it|off)|no need|no more|call (?:it|that|this|the|off)|"
        r"leave (?:as|well|those|all|everything)|keep (?:it|them|that|things|everything|these|those) (?:as|where|unchanged|there|the way)|"
        r"(?:that's|that is) (?:all|it|enough)|i(?:'ll| will) (?:do it|handle|take over|deal with)|i(?:'ve| have)? changed my mind)(?![a-z])"
    ),
    "decline_offer": (
        r"^(?:(?:#A#|算了|我看|我想|那个|嗯|啊|不了|好)[, .]*)?(?:[不别没]用|不必|没必要|不要了|用不着|不用管|不需要|不了|不做了|没想让|这次不|不干了|不折腾|没事了)|"
        r"^(?:#A#[, ]*)?(?:no [a-z-]+(?: [a-z-]+){0,4}(?: (?:for|this|today|now|anymore|please|thanks|after all|yet|right now|just yet)\b|[ ,.!]+(?:#A#|please|thanks|thank you)|[!.]*$)|"
        r"(?:i'm |we're )?(?:all )?(?:good|fine|done|sorted) (?:now|as is|without|for now|here)|leave (?:that|those|it|everything) |stay (?:where|as)|"
        r"let(?:'s| us) (?:pass|not|skip|forget|drop|stop|leave)|(?:i|we) (?:don't|won't|do not|no longer) (?:need|want) (?:to|it|that|this|any|one|anything|you))"
    ),
    "stop_question": (
        r"怎么|咋[停取]|如何|为什么|为啥|能否[在把]|会不会|[吗么]\?$|哪(?:个(?!都[别不])|里)|[讲说问写]过|办法|按钮|意思|代价|开关|[键幕]|快捷|要是|如果|怎样|真有|是不[是行]|"
        r"(?<![a-z])(?:who|whose|when|why|what (?!i just|i asked|i said)|how|is there|should i|did|will it|button|sign|word|said|asked|saying|tutorial|does|if|is this)\b"
    ),
})

PATTERNS.update({
    # A clear replacement must carry its own requested action or named object.
    # A general stop at the end of that clause still outranks the replacement.
    "undo_request": (
        r"^(?:#A#[, ]*)?(?:刚才|刚刚|哎呀|对了|等下|我说错了|说错了|那|抱歉|对不起|点错了|我点错了|误触了|手滑了)?[, .]*(?:请你?|麻烦你?)?"
        r"(?:撤[回销掉下]|收回|取消|别执行|忘掉|忽略|别管|作废)(?:[我那刚最前上]一?|才|了|[这刚才个一上下]|前面|之前|刚刚){1,10}(?:条|句|次|步|个|请求|话|说|命令|指令)|"
        r"^(?:#A#[ ,]+)?(?:(?:please|can you|could you|just|sorry|no|ok|actually)[, ]+){0,2}"
        r"(?:forget|undo|cancel|discard|drop|ignore|disregard|withdraw|take back|skip|scratch) (?:what i|the (?:last|previous|whole)|my (?:last|previous)|that (?:last|previous)|(?:that|my|the) (?:command|request|order|instruction))"
    ),
    "new_choice": (
        r"(?:#N#|#V#).{0,30}(?:记[反岔错]|搞反|搞混|写[反错]|听[反岔错]|看[反错岔]|说[反错]|选错|挑错|点错|打错|口误|认错|弄[混错反]|想[岔错]|改[为用拿挑成选]|打住.{0,4}换|我的意思[是就]|我[改要]的是|重来|我是说|我的锅|不[对是][啊呀了,!.]|改口|其实是|反了|换个|误触|改主意|不对劲[, ]).{0,23}(?:#N#|#V#)|"
        r"(?:#N#|#V#).{0,15}(?:[别不先暂]?(?:用不了|不用|不要|没用|算了|放着|别管了?|别选|先放|别动|不管|别拿|别碰|别弄)|[好干做弄过]了|已经.{0,6}了)"
        r"[,!. ]{1,3}(?:那|我|还是|再|来|就|你|过去|去|先|只|重新|要|换|把|给|接着|轮到|直接|请|帮|改|现在).{0,10}(?:#V#|#N#)|"
        r"(?:别|不用|不要|暂时不|不再|先别|先不|无需|跳过|取消|放弃|不必).{0,8}#V#.{0,6}[,!. ]{1,3}(?:就|你|我|只|给|拿|去|再|要|换|直接|把|先|改|麻烦|请|帮|试试).{0,9}#V#|"
        r"(?:#N#|#V#).{0,60}(?:on second thought|i meant|i mean|my mistake|actually|i changed my mind|wait|i (?:meant to|was wrong)|"
        r"wrong one|sorry|i mean to say|no,|rather|instead[, ]|correction|but (?:i'll|go with|i want|let's)|let's do|already.{0,16}done|"
        r"(?:hold off|skip|forget|leave|drop|not|don't|ignore).{0,20} (?:and |just |then |instead )).{0,32}(?:#N#|#V#)|"
        r"(?:don't|do not|skip|hold off|stop|forget|don't bother|leave|avoid|drop|ignore|abandon|no need).{0,16}(?:#V#|#N#).{0,12}"
        r"(?:and |[,.;!] *)(?:just|only|let's|go|please|now|instead|rather|#V#).{0,24}(?:#N#|#V#)|"
        r"#N#.{0,16}(?:done|finished|taken care of|can wait|is fine|is good)[,.! ]{1,4}(?:only|just|now|go|then|please|try|do).{0,14}#N#|"
        r"#N#.{0,60}#N#(?: this time| instead| rather| please instead)\b"
    ),
    "new_denial": (
        r"[,!.;](?:还是|那|那个|我看|你|我)?(?:取消|先别|算[啦了]|等等|[别不]再|先停|换个话题|先等等|暂时别|到此为止|还是算了|当我没说|不必了|先不用了|不要了|打住)(?:[^##V##N#]{0,84})$|"
        r"(?:[,!.;] | and | but )(?:i(?:'ve| have)? changed my mind|hold (?:it|up|off|on)|forget it|stop|don't|never mind|no thanks|not now|cancel|neither|forget that|leave it|don't do it|undo|i'll do it)(?![a-z])[^##V##N#]{0,72}$"
    ),
    "reported_request": (
        r"(?:听[说到]|[人他她]说|[他她]让|有[人些]|[他她]问).{0,30}(?:#V#|#N#).{0,8}[,.;!?](?:不过|但是|但|可是|其实|现在|那|那就)?"
        r"(?:我(?:需要|想让|要|希望|想请|请)你|请你|你帮我|麻烦你|我要的是).{0,14}#V#|"
        r"(?:i heard|someone said|he said|she said|they said|told me|my friend asked|asked for).{0,40}(?:#N#|#V#).{0,23}[.!,] (?:and |but |now )?"
        r"(?:i (?:want|need|would like) you to |please |just |would you |can you |could you |let's )#V#"
    ),
    "old_target": (
        r"#N#.{0,20}#N#.{0,8}#N#(?:[的我那这个件]*)(?:有了|有过|用过|[做弄完好过拿]了|已经|[别不]要|放回|放着|先不|算了|不要了|不需要|留着)|"
        r"#N#.{0,40}#N#.{0,14}(?:not|we already have|i (?:have|have got|already have)|leave|skip|forget) (?:the )?#N#"
    ),
    "polite_tail": (
        r"(?:#V#|#N#).{0,8}(?:要是方便|要是有空|如果可以|如果方便|麻烦了|拜托[了你]|你看行吗|有空的话|没问题的话|可以的话)|"
        r"(?:#V#|#N#).{0,26}(?:if (?:you don't mind|you can|you like|possible|it's (?:ok|fine|alright)|you've got time|there's time|you could|you would)|if that's (?:ok|okay|possible|fine|alright))\b"
    ),
    "restrictive": (
        r"(?:#N#|#V#).{0,27}[,!.](?:你|也|不过|尽量|可|千万|请|注意|记得|小心)?(?:不要|别|不用|别让|别把|不要把|可别|别给)"
        r"(?![^,.!#V##N#]{0,12}[##V##N#])[^,.!]{0,9}(?:[错坏碎乱脏断裂摔弄压碰皱混漏湿伤破翻丢吵烫]|搞混|混淆|成别的|让它|让他)|"
        r"(?:#V#|#N#).{0,16}(?:我[看去管在]|我来|你管|我会).{0,5}(?:别处|别的|另一|其他|其余)|"
        r"(?:#N#|#V#).{0,35}(?:don't|do not|try not to|without) (?:let|break|crack|tear|bend|miss|forget|hurt|scratch|bump|damage|spill|touch anything else|ruin|disturb|mix up|mess up|drop)\b"
    ),
})

PATTERNS.update({
    "independent": (
        r"(?:#N#.{0,8}[?.,;!]|[问看]看?.{0,12}#N#.{0,12}[?.,;!]|[想知]知道.{0,9}#N#.{0,10}[?.,;!])(?:那|那就|就|请|给|你|帮|去|来|试着|把|先|麻烦|要|接着|再|还是|直接).{0,8}#V#(?:吧|呗|[下啊嘛呀]|一下|试试|看看|好[吗不]|给我|行吗|了?[吧呢]|[!.]|$)|"
        r"(?:准备好|安排好|设置好|正合适|没问题|好了|搞定|可以了|可以开始|随时|没意见|轮到我|开始吧).{0,14}[,!.](?:现在|你|那|那就|快|把|就|来|先|请|帮|给)?[^#N#,.!]{0,5}(?:#V#.{0,5}#N#|#N#.{0,6}#V#)|"
        r"^(?:怎么|什么|想知道|问一下|还不清楚|测测|我不知道|我想知道|这)?.{0,6}#N#.{0,12}[?;,.!](?:那|那就|麻烦|你来|你帮忙|你给|请你|帮我|给我).{0,6}#V#|"
        r"#N#.{0,38}[!?.,;] (?:#A#[, ]*)?(?:(?:then |so |anyway |well |still |just |ok |now |please )*(?:(?:can|will|would|could) you (?:please |just )?|i (?:need|want) you to )?#V# (?:it|that|this|the one)(?: for me| please| now| again| first| #A#|[?,!.]|$))|"
        r"^(?:#A#[, ]*)?(?:let's |please |just |go ahead and |go |will you |can you |could you |then )?#V# (?:a |that |this |the |our |my )?#N#.{0,31}(?: (?:so|so that|because|while) (?:we|i|you) |[,!.] (?:i'll|i will|we'll|we will|let's see|then i'll|then i can|i can|i want to|we can))|"
        r"^(?:#A#[ ,]*)?(?:probably best to|we'd better|why not|let's|let us|can we|how about we|just) (?:do|choose|pick|take|try|go with|#V#) (?:the |a |that |this )?#N#(?:\b| |[,.!?]|$)"
    ),
    "qualify_choice": (
        r"^(?:#A#[, ]*)?(?:要|试试|选|用|就要|就|我选|给我|来|还是|那就)?#N#(?:吧|呀|啊|啦|就[行好]|就它|就够了|好了|可以了|优先|先来|就这个)"
        r"(?:[,!.]|$)(?:[我你它他她]|那|不[知晓]|就|好|行|先|挺|正|想|等会|$)|"
        r"^#N#[,. ]*(?:上[一回轮次]|之前|刚才|先前).{0,8}(?:不算|[弄错点选]错|作废|取消|当我没说|搞混)|"
        r"^(?:#A#[ ,]*)?(?:我|你|这个|那个|就|请|挑|选|找|靠|最|要|在|给我)?(?:画面|屏幕|准星|镜头|界面|视野|舞台|台面|画框)(?:中|上|里|的)?(?:最|靠|偏|正)?[左右](?:边|面|侧|端|手)?.{0,6}(?:那[个只件]|那个|就行|一点|吧|就好|就它|那一|[!.]|$)|"
        r"(?:#V#|#N#).{0,14}(?:all the way|right over|over there|all the way over|way over) (?:on |to |at )?(?:your |my |the )?(?:left|right)\b"
    ),
    "current": (
        r"^(?:#A#[, ]*)?(?:我说的[才就]?是|我的意思是|我指的?是|我说错了[, ]*其实是|要的[就才]?是)(?:#V#|#N#)|"
        r"^(?:#A#[, ]*)?(?:i am asking (?:for|you to)|what i want is|i'm asking you to|i meant to say) (?:the )?(?:#V#|#N#)"
    ),
    "gaze_item": (
        r"(?:你|我|就|在|那个|正|[瞄指]着|对着).{0,4}(?:准星[里中内上]|正对着|对准的|瞄准的|瞄着的|视线中|盯着的|看着的)|"
        r"(?<![a-z])(?:under|in|on|at) (?:the |your |my )?(?:crosshair|sights|reticle|cursor|centre of the screen)|"
        r"(?:i am|i'm|you're|you are|we're|i'm currently|you're currently) (?:looking|aiming|pointing|staring) at\b"
    ),
    "relative_order": (
        r"(?<![a-z])(?:whichever|the one|whatever|which one|of (?:the )?(?:two|both)).{0,25}(?:closer|further|farther|nearer|nearest|furthest|closest|farthest)\b"
    ),
})

PATTERNS["looking"] += "|" + PATTERNS["gaze_item"]
PATTERNS.update({
    "self_or_report": (
        r"(?:我[要能想去就]?[来能]|我会|我自己|咱自己|我刚才?|我不能|我能不能|我[想在]学|我可以|我们可以|我[一自]个人|我[在要]考虑|他[要想]|她[要想]|我也要|我[本来原]*打算)(?:上去|先|去|让我|过来|给|把|要|会|想|允许|自己|亲自|负责|一个人|正|在|将|就|正在|可以|要不要|一下|来|学会){0,4}[^#V#,!.]{0,12}#V#|"
        r"(?:我[在想]学|怎么学|本人|告诉我|能否|可以|顺便|帮我|请你|我想请你).{0,6}(?:翻译|解释|教我|说说|问问|转达|说明|分析)|"
        r"(?:你确定|你觉[得着]|你[有能]没有|你不是已经|谁会|会不会|该不该|是不是|什么时[候间]|我怎么|我怎样|我[要想]学会).{0,18}#V#|"
        r"(?:[他她你我它](?:本来|原来|上一[次个回]|昨天|刚刚|刚才|自己|之前|刚)?(?:[希期]望|想让(?!#N#)|想叫|心想|打算|打算让|认为|觉得|[想决]定要|说过|想要你|叫过你|不愿意|不想让)|"
        r"告示|提示|指示牌|标语|传言|屏幕上写|有人说|[老路别人家]说要|[上前那]一[次关场局回].{0,6}(?:让你|叫你|要求你|你[在想]|[做说]过)|"
        r"我正在|那是我|是我在|我已经|你刚刚?[才在]?|他正在|他[在曾]|她[在曾]|刚好[你我]|本来打算|刚才我)(?![，。,.!])[^,.!]{0,16}(?:#V#|#N#)|"
        r"(?<![a-z])(?:he|she|they|we|i)'(?:ll|d) (?!like|choose|pick|go (?:with|for)|take|rather|prefer)(?:.{0,12} )?#V#|"
        r"(?<![a-z])(?:i|we|they|he|she) (?:need to|hope to|have to|ought to|am going to|are going to|want to|plan to|wanted to|intend to) (?:#V#|.{1,13} #V#)|"
        r"(?<![a-z])(?:(?:he|she|they|we|i)'(?:ll|d) (?!go (?:with|for)|take|choose|have|like|pick|rather|prefer)[a-z]*.{0,8}#V#|"
        r"(?:it's|it is|that's|that is|it would be) (?:nice|cool|good|fun|easy|interesting|possible|hard|time for me) to|"
        r"(?:you've|you|i|i've|we|they) (?:already|were going to|used to|promised|might|need to|intend to|have to|ought to|plan to|had to|will|am going to|should i|can i) (?!you |pick |take |choose |go (?:with|for) )|"
        r"i(?:'m| am) (?:planning|going|thinking|supposed|trying|considering)|i (?:prefer to|want to|decided to|tried to|hope to|was planning to)|"
        r"(?:going to|supposed to|my job to|i thought|i was about to|taught me to|we wanted to)|(?:is|would) it (?:be )?(?:possible|safe|ok|okay|hard|easy) (?:for me )?to)\b"
    ),
    "no_authority": (
        r"(?:[没不]有?(?:叫你|允许你|让你|喊你|要你|说过|说要|请你|同意|要求你|打算让|想让|让他|让她)|别(?:给我|再帮我|替我)|"
        r"你(?:没[有做]?|[不未]能|不[可准许该要必]|没有权限)|我[不没](?:需要|希望|想让)你|别擅自|禁止|不许|(?<!能)不能|千万[别不]|[别不]让(?:#A#|他|她)|(?<!可)不可以|根本没|我从[不没]|谁准你|无权).{0,24}(?:#V#|#N#)|"
        r"(?<![a-z])(?:(?:i|we) (?:didn't|don't|have not|did not|do not|never|haven't|wouldn't|won't) (?:even |actually |really )?(?:say|mean|want|let|intend|need|ask|tell|have(?! (?:much |enough |any )?(?:time|long)\b)|give|order|authorize|allow)|"
        r"(?:nobody|no one) (?:said|asked|told|wants|would|should)|"
        r"(?:you|we|they) (?:can't|cannot|may not|shouldn't|must not|mustn't|aren't allowed|are not allowed|aren't supposed to|are not supposed to|should not|have no right)|"
        r"(?:without permission|not your turn|not supposed to|not allowed to|isn't up to you|never told|forbidden|i forbid|who told you|you have no permission))\b"
    ),
    "final_side": (
        r"[左右].{0,18}(?:选错|记错|不对|口误|拿错|换成|说反|弄反|改成|改为|改选|改要|算了|不要|不用|别动|我要你|请你|我选|还是拿|而是).{0,14}[左右]|"
        r"(?:不选|别选|不要|不是|不用|排除|别拿|别管).{0,8}[左右].{0,16}[左右]|"
        r"(?<![a-z])(?:(?:not|forget|skip|ignore|leave|don't|instead of|rather than).{0,22}(?:left|right).{0,24}(?:right|left)|"
        r"(?:left|right).{0,21}(?:no[,! ]|wait|sorry|rather|i meant|actually|instead[, ]|i mean|i need you|i want you|please|just|my bad|but do).{0,22}(?:left|right))\b"
    ),
    "first_side": (
        r"[左右].{0,14}(?:别选|不要|不是|不用(?![^,.]{0,10},)|别拿|别管|而非|别动|不选|排除)[^,.]{0,7}[左右]|"
        r"(?<![a-z])(?:left|right).{0,20}(?:not|instead of|rather than|skip|don't|forget|leave).{0,16}(?:left|right)\b"
    ),
    "last_is_right": r"左(?![^右]*左)[^左右]{0,48}右[^左右]*$|(?<![a-z])left\b.{0,60}\bright\b(?!.*\bleft\b)",
    "repeated_verb": r"#V#.{0,13}(?:不是|不要|别用|改为|not|rather than|instead of).{0,9}#V#.{0,16}#V#",
    "contradict": r"上次|下次|来年|为啥|为什么|谁[让教]|什么时候|怎么|(?<![a-z])(?:what if|how (?:can|would|should|do|does)|why|if i|did you|are you|who|example|does the|when did|can i ask|how come)\b",
})

PATTERNS.update({
    "independent_switch": (
        r"(?:#V#|#N#).{0,40}(?:[.!?] |, (?:but |then |actually |so )|, )(?:i'll |please |but |then |could you |can you |let's |i want you to |i mean |i would like |i'll just |go ahead and )?(?:go with |make it |choose |pick |#V# ).{0,13}#N#|"
        r"(?:#V#|#N#).{0,14}[,.!](?:我|你|那我|那|还是|改成|请你|就|先|帮我|给我|去)[^,.!?]{0,7}(?:#V#|#N#)"
    ),
    "handoff": (
        r"^(?:#A#[, ]*)?(?:先别|暂时别|现在别|不用|不必|取消|缓缓).{0,8}[,.!](?:那就|先|改|还|换|直接|去|来|给|帮|要|替|把|就|试试).{0,12}#V#|"
        r"^(?:#A#,? )?(?:hold off|don't bother|skip|forget about|forget|stop|pause|never mind|no need|leave) [^,.!]{1,32}(?: and |[.!] |, )(?:just |now |then |please |instead |go |could you |will you )?#V#"
    ),
    "multi_time": (
        r"#V#.{0,10}[,.!].{0,4}(?:明[天晚]|以后|待会|后面|下[次回]|之后|回头).{0,14}#V#|"
        r"#V#.{0,26}(?:[,.!] | and )(?:then |later |next |tomorrow |in a while ).{0,20}#V#"
    ),
})

# Boundary conditions that apply to the entire utterance. A final "instead
# of" must not turn a question, recollection or prohibition into a request.
PATTERNS.update({
    "non_directive": (
        r"^(?:#A#[, ]*)?(?:[嗯那我你他她]?[可还]?[以能]?(?:帮我|请你|能不能|麻烦|可以|能|请|给我|要不)?(?:教[会下]?我|告诉[他她]|转告|跟[他她]说|讲[讲解]|提醒我)|"
        r"我(?:需要|先|想|可以|能|会|要|决定|得|只好|只能|在|计划|准备|先去|先来)?(?:自己|去|学|也想学|亲自)|"
        r"(?:已经|刚刚|我已经)?请(?:别人|人|他|她)|[他她]告诉|本来.{0,6}[让喊叫]|那时|要不要我|你有办法|这是要|"
        r"我(?:也|还)?(?:会|能)(?!请|让|麻烦|找你|拜托)|你(?:从没|没能|没有|没有去|刚才|现[在正]在))[^,.!?]{0,32}(?:#N#|#V#)|"
        r"^(?:#A#[ ,]*)?(?:you (?:can (?!just |go ahead )|didn't |did not |never |often |usually |always )|"
        r"(?:would|could|did) you ever |(?:i|we) (?:would never|wish|hate it when|like it when|love it when|wonder if|always|once|have to|managed to) |"
        r"(?:ask|tell|show|teach|remind|help) (?:him|her|them|your|my|someone|#A#) |what (?:does|is|did) |(?:that|this) (?:says|means|reads) |"
        r"(?:how|why|when|where) (?:did|do|would|could|should) (?:you|he|they|she) (?!go about )|"
        r"i (?:don't|didn't) (?:remember|recall|see|think|hear|know) |as an example|if you (?:ever |were |did |have to |need to |want to ))"
    ),
    "forbidden": (
        r"(?:不是[要让叫]|没有人[让准叫]|不想麻烦|我没让|没[有]?让你|[别不]要你|我没叫你|我不(?:希望|想)你|我不需要你|不准|禁止|不许|能不能不要|可[以]?别|千万别|别想|"
        r"别不用|不要不用|[不别]再不用|先不不用|不必不用|你别不用|别替我).{0,26}(?:#N#|#V#)|"
        r"^(?:#A#[ ,]*)?(?:please |just )?(?:never(?! ?mind)|don't ever|do not ever|i never asked|nobody|we would never|we didn't ask|"
        r"no one told|you're forbidden|you aren't allowed|you can't|i didn't mean to|not asking|don't bother to actually|no need to actually)(?![a-z])"
    ),
    "cancel_all": (
        r"(?:(?:[两那这]个|两个|全部|俩|一个|[哪每一][个件只台]|什么)[一也]?(?:都|也)[先]?[别不](?:[用要去拿做选动碰]|#V#)|俩都不|谁都别|[哪什]么都[不别]|一个[也都]别)|"
        r"(?<![a-z])(?:neither|nothing at all|don't (?:do|#V#) (?:anything|any)|both (?:off|out)|cancel (?:both|everything|all)|forget both|none of (?:them|those|these))\b"
    ),
})

PATTERNS.update({
    # A new speech act can close a previous one without repeating the
    # requested action. Do not treat a quoted button or tutorial as a stop.
    "terminal_withdrawal": (
        r"(?:[,.!;?…— ]|然后|现在|但|先|就|再|啊|算了|还?是|忽然|突然|我又|^)(?:不好意思|你|我|请|那个|那|这次|真|就|先|嗯|还是|暂时|今天|但是|不过|哎呀|刚刚|我看|那个)?"
        r"(?:停[一]?下|打住|停手|别[碰动拿管弄做继续去了]|取消|撤销|撤回|收回|撤了|算[啦了吧]|当我没说|别[再要]做|等一下|等等|不用了|不用干了|免了|说着玩|开[个的]?玩笑|"
        r"都[不别][干用碰动要管]|不想要了|不要了|够了|放着吧|换[个一]话题|作废|保持原样|别当真|我来就好|我[来自己]{1,3}[弄做搞来]|别执行|我反悔了|说错了算了)"
        r"(?:刚才的|那句话|刚刚的|着|一下|就好|它|你|啊|了|吧|嘛|的|啦|哈|先|[,.!~… ]|而已){0,8}$|"
        r"(?:^|[,.!?;—] *)(?:(?:no|wait|actually|sorry|um|uh|but|except|oh|oops|on second thought|nah|okay|please|just|well|now|hey|yeah)[ ,.!]+){0,4}"
        r"(?:don't|do not|i take (?:it|that) back|i changed my mind|i've changed my mind|just kidding|kidding|i'm kidding|i was joking|cancel|cancel that|cancel it|"
        r"stop|stop it|don't touch (?:anything|it|that)|forget it|scratch that|stand down|leave it|hold still|never ?mind|ignore that|i'll do it myself|i will do it myself|"
        r"let it be|leave it alone|let's not|undo it|undo that|no thanks|no thank you|skip it|no more|wait|keep it as is|hold it|back off|not anymore|not now)"
        r"(?: please| for now| after all| now|, please| thanks|[,.! ]){0,9}$"
    ),
    "manner": (
        r"(?:#V#|#N#)[^,.!?]{0,12}[,!.;](?:如果|要是|假如)(?:可以|方便|有空)(?:的话|就好|就行|就这么办)?[,!.?]*$|"
        r"^(?:#A#[ ,]*)?(?!.*(?:never|not |don't|can't|if i|want to|should i|who )).{0,32}#V#.{0,40}"
        r"(?:, (?:please, )?(?:no rush|that's all|that is all|if you can|nothing else|just that|no hurry)| before (?:i|we) (?:leave|go|get back|start))[, .!?]*$"
    ),
    "stacked": (
        r"(?:[别不]|不用再|不必|不要|先别).{0,3}(?:不用|先#V#).{0,12}(?:#N#|#V#).{0,10}(?:然后|接着|再|#V#).{0,12}(?:#N#|#V#)|"
        r"(?:#V#|#N#).{0,6}(?:然后|接着|[，,]再).{0,8}(?:#V#|#N#)|"
        r"(?:#V#|#N#|left|right).{0,20}(?: then |, and | followed by | at the same time as ).{0,18}(?:#V#|#N#|other one|the other)"
    ),
})


# Discourse boundaries belong to the speaker or the current offer, never to
# an object. These guards use only the masked sentence and its slot counts.
# Keep closers anchored. A polite fragment inside a report does not renew consent.
END = r"[ !?.…]*\Z"
FILLER = r"(?:(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then|哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那)[ ,]*)?"
START = r"\A" + ADDR + FILLER + ADDR
SOFT = r"(?:if (?:it(?:'s| is)|that(?:'s| is)) (?:okay|ok|fine|all right|alright)|if (?:you (?:could|can)|possible|you don't mind|that's doable))"
PATTERNS.update({
    # A trailing veto can follow a repaired target, often without punctuation
    # in speech transcripts. Bind the veto to the END of the utterance so
    # a subsequent explicit replacement is still evaluated as a new choice.
    # Parse the speech act before a rationale or an interjection. An answer to a
    # pending question may be a noun phrase rather than another imperative.
    "reported_predicate": (
        r"(?<![a-z])(?!(?:no|you|now|just|please|really|me|that|what|the|your|we'd) )(?:[a-z]{1,24}|#A#) (?:never |didn't |did not |hadn't |had not |doesn't |has not |don't |regularly |often |used to |"
        r"couldn't |could not |could |apparently |also |already |actually |nearly |usually |always |still |frequently |finally |eventually ){0,3}"
        r"(?:forgot|planned|tried|attempted|managed|wanted|failed|promised|intended|wished|hopes?|expected|agreed|refused|claimed|"
        r"(?:am|is|are|was|were) (?:about|ready|planning|learning|going|trying|willing|likely)|needs?|likes?|prefers?|loves?|hates?|"
        r"remembered|learned|learnt|offered|had|was told|pretended|meant|didn't mean|didn't want) to (?:[a-z]{1,16} ){0,4}#V#|"
        r"(?:没学会|学会|学着|练习|试过|曾尝试|开始学|听说|听到|第一次试着|经常|偶尔|平时|老是|总是|总喜欢|过去会|原本想|"
        r"应该会|从来没|最近在|似乎在|好像在|昨天还|居然想|说过要|忘[记了]|之前还|试图|告诉我要|叫我去)"
        r"[^,!.?;…]{0,10}#V#"
    ),
    "noun_topic": (
        r"^(?:#A#[ ,]*)?(?:(?:hey|well|just|oh|actually|um|uh|wow|yeah|huh)[, .]+)?(?:the |that |this |my |a |an )?#N#(?: one)?[,!;. …]+"
        r"(?:(?:oh|well|hey|um|uh|so|okay|wow)[, .]+){0,2}"
        r"(?:wh(?:at|y|ere|o|en|ose|ich)|how|is|am|are|was|were|could it|can it|has|have|does|do you|did|will it|won't|"
        r"would (?:it|that|this|you say)|you know (?:why|where|what)|explain|tell me|let me know|talking about|"
        r"(?:that|this|it|they) (?:is|was|looks?|smells?|has|had|really|seems?|used to|sounds?|costs?|needs?|are|were|has|used)|"
        r"(?:it|this|that)'s (?!the one|my (?:pick|choice))|(?:first|last) time (?:seeing|i|we)|my (?:brother|friend|sister|family|partner|mom|dad)|"
        r"i (?:heard|thought|saw|remember|wonder|forgot|like|love|was (?:joking|wondering)|just meant|used to)|"
        r"we (?:saw|had|were))\b|"
        r"^(?:#A#[ ,]*)?(?:(?:嗯|哎呀|哦|喔|那个|这个|那只|这只|那个|哇|嘿|诶|欸|啊)[ ,.…]*){0,3}#N#[呢呀啊]*[,!.;… ]+"
        r"(?:[嗯哦哇嘿呀哎呃哈 ]*[,. ]*)?(?:怎么|咋|还有|还在|一共有|谁|啥|什么|为什么|哪|有.{0,4}(?:么|吗|几|用)|这是什么|"
        r"几|啥时|你.{0,8}[吗么]|(?:现在|昨天|以前|之前|刚才)?(?:还|能|可以|要).{0,9}(?:[吗么]|几|多少)|那是|这是|"
        r"我(?:爸|妈|哥|姐|朋友|同学|弟|妹)|(?:我)?(?:就是|就|只是)?(?:随口|说着玩|开个玩笑)|"
        r"(?:还|看着|看起来|听着|听起来)?(?:蛮|很|挺|太|真|真是|好像|有点|好[漂可美看大贵新重]))"
    ),
    "answer_head": (
        r"^(?:#A#[, ]*)?(?:(?:嗯|呃|哦|行|唔|啊|诶|哎|那|好|好吧|对|好的|没错|就是|还是|先|要|给|就|只|来|我选|我要|我这|选|挑|第一个选|那就|这回|这次|"
        r"这个|这件|这块|这只|这本|这台|那把|那件|那台|那只|那本|那根|那条|那一[件台条把只])[ ,.…]*){0,4}"
        r"[《【(]?#N#[》】)]?(?:这|那|一|对|个|[台份把卷张只件本条盆根组支罐段棵袋块枚辆种套架盏瓶盘双]|好了|才对|没错|就[好行它对]|先来|来一[个套件把]|[啦吧哈呢了啊呀呗嘛哦哟]){0,5}"
        r"(?:[,!…;.](?![好真太像有很]).*|$)|"
        r"^(?:#A#[ ,]*)?(?:(?:no|um|uh|yeah|yes|okay|ok|well|actually|definitely|i think|just|try|use|choose|please|"
        r"i'll (?:take|have|pick)|i choose|i want|give me|go (?:with|for)|let's go (?:with|for)|(?:it(?:'s| has) )?got(?:ta| to) be|"
        r"i'm (?:going|sticking) with|make (?:that|it)|let's (?:give|get|use|try|do|take|choose|pick))[, .…]+){0,3}"
        r"(?:(?:the|that|this) )?#N#(?: one)?(?:$|[,!.…;]| (?:"
        r"(?:for|on) (?:the |this |that |a )?(?:one|round|pass|time|go|turn|run|first|now|me|that)|"
        r"(?:over )?(?:here|there|by the)|gets (?:the |this |my )|(?:would|will|should) be |please|quick|(?:this|that) (?:one|round|time|turn)|"
        r"(?:one )?(?:more|going|first)|this time|(?:if|when) you )(?:.*)|'s (?:the one|my (?:choice|pick)))"
    ),
    "head_disclaimer": (
        r"(?<![a-z])(?:previously|last (?:round|time|year|game|shift|season|month|week)|earlier (?:on|today)|back then|used to) .{0,30}(?:#V#|#N#)|"
        r"(?<![a-z])(?:she|he|they|#A#|somebody|someone|nobody|(?:that|the|a|my|our|your) [a-z]{1,20}) "
        r"(?:never |did not |didn't |wouldn't |shouldn't |would not |hadn't |hasn't |haven't |won't |don't |doesn't |does not |do not )"
        r"(?:(?:ever|usually|normally|often|always|really|actually|even|exactly|typically) )?(?:(?:ask|tell|want|mean|say|order|send|allow|need|expect|promise|recommend|think|intend|suggest|advise|agree|plan|propose|like|remember|recall)[a-z]* )|"
        r"(?<![a-z])(?:i|we|he|she|they|you|#A#) (?:never|don't|do not|doesn't|didn't) (?:really )?(?:normally|often|typically|usually|always) .{0,19}#V#|"
        r"^(?:(?:上一?|上上|那一?|前一?)(?:轮|次|回|局|场|把|周|关|趟)|刚刚|以前|从前|之前|昨天|上次|前天|当时|刚才)(?:的|我|我们|你|你们|他|她|他们|它|#A#)*"
        r"[^,;!.#V#]{0,12}(?:#N#|#V#).{0,32}(?:[过得着了完]|以前|的时候|之后|已经|之前|一下)[^,;!.]{0,16}[!.?]*$|"
        r"^(?:我|他|他们|她|咱们|我们|#A#)?(?:觉得|认为|记得|感觉|猜|估计|想起|好像|大概|说过)(?:好像|可能|已经|大概|都|从来|似乎)?"
        r"(?:没(?:有)?|不(?:用|要|能|必|是|会|可能|需要)|无须).{0,16}#V#"
    ),
    "independent_withdrawal": (
        r"(?:^|[ ,;…!.])(?:#A#[ ,]*)?(?:(?:oh|no|nah|actually|okay|all right|well|right|just|please|wait|hang on|hold it)[ ,;.!]+){0,3}"
        r"(?:(?:scrap|cancel|drop|strike|scratch|forget|take back|disregard|withdraw|undo|retract|ignore|skip|ditch) "
        r"(?:what i (?:just |already )?(?:said|asked(?: for)?|requested|told you)|(?:that|this|the|my)(?: (?:last|previous|earlier))?(?: (?:one|request|[a-z]+))?|"
        r"(?:that )?i (?:ever )?(?:asked|said (?:anything|something|it)))|never ?mind|stop (?:right )?now|hold it|let's (?:skip|forget|drop) it)"
        r"(?:[, ]+(?:#A#|please|thanks|for now|after all|right now|actually|all of it)){0,3}"
        r"(?:[.,;!.…]+ *(?:(?:i|we|it|that's|he|she|you|they|there|the|my|let's|let me|something|probably|wrong|no|not|too|sorry|thanks|it's|gotta|got|all|need|that)"
        r"(?:[a-z ',-]{0,74})?))?[.,!… ]*$|"
        r"(?:^|[,;!.…])(?:我看|那个|还是|先|现在|你|这回|暂时|可以|就|都){0,3}(?:不必|不需要|不用|不要|先不|不想|不准)"
        r"[^#V##N# ?!.;,…]{0,9}[了啦咯吧哈啊](?:[,;!.…](?:这样|我|等|都|有|现在|算|留|那就|就|谢|先|咱|已经|没|没事|保持|够|你|太|暂时|挺|怕|马上)"
        r"[^#V##N#?]{0,28})?[。.!, …]*$"
    ),
    "other_objects": (
        r"(?:#N#|#V#).{0,11}[,.;!… ]+(?:其余|剩下|其它|其他|别)(?:的|那些|几个|那几件|那些东西)?(?:都|先|就|暂且|暂时|不用|先别){0,3}"
        r"(?:不(?:要|用|动|管|做|弄|必|理|碰)|别(?:管|动|弄|碰)|放(?:着|一放|放)|先不管|算了|免了|留着)[了啦吧哈啊]*[. ,!…]*$|"
        r"(?<![a-z])(?:leave|ignore|forget|don't touch|don't bother with|skip) (?:all )?(?:the )?(?:other ones|rest|others|everything else)(?: alone| as is| for now| please)*[. ,!…]*$"
    ),
    "revoke_choice": (
        r"(?:#N#[的吧啊那一只把个件 ,!…;.]*)(?:[诶哎啊嗯呃哦唔不]*不是[, ]+|(?:哦不|不(?=[ ,!…;.])|不不|哎不|啊不|等等?|不对|等会儿?|等一下|错了|啊不是|说错了|选错了|搞错了|改口|哎不是)[ ,!…;.]*"
        r"(?:换|改|来|要|就|选|挑|换成|改成|是|我的意思|我(?:要|想|说|指)|还是|我选|应该|改选))[^#N#]{0,18}#N#|"
        r"(?:不(?:是|要|想)|别|不要|不用|先不|放弃)(?:要|选|挑|用|弄|做|那个|那台|那样|这次|刚才说的)?#N#.{0,14}(?:我(?:说|要|指|选|想)(?:说|要|的|找|看|挑|选)*是|换成|改选|改成|应该是|应该用|换一个|来|换|用|选|要|反过来|我指)#N#|"
        r"#N#[.!?,;… ]+(?:no[.,! ]+){1,3}(?:(?:leave|skip|forget|scratch|ignore|not|drop|disregard|cancel|omit) (?:that|it|that one|this one)"
        r"(?: alone| out| now)?[.!?,;… ]+)(?:.{0,15} )?#V# (?:the |that |this )?#N#|"
        r"(?:#V#.{0,28}#N#.{0,48}|#N#.{0,18}(?:wait|sorry|meant|actually|oops|rather|instead|er,|uh,).{0,24})#N#[,.!;… ]+(?:not|instead of|don't|skip|forget|leave) (?:the |that |this )?#N#(?: one)?[ ,!.…]*$|"
        r"(?:i (?:was going|meant|intended|planned|wanted) to (?:say|ask for|have|take|choose|pick) ).{0,16}#N#.{0,14}"
        r"(?:give me|let's do|i'll take|make (?:it|that)|go with|pick|choose|try|#V#) (?:the )?#N#(?: instead| this time| after all| please)*[.! ]*$"
    ),
    "deictic_answer": (
        r"(?:^|[ ,.])(?:please )?(?:use |pick |do |give me |try |i'll take |choose |let's (?:try|do) |i mean |go with )?"
        r"(?:(?:the )?same (?:one|thing) as (?:last time|before)|the one (?:i (?:mentioned|pointed|meant|had|used|said|chose|picked)|over there|from (?:before|earlier)|back there|in (?:there|here))|"
        r"(?:that|this) (?:one|there|[a-z]{2,20}(?: one)?[, .!]*(?:you know|please|from (?:earlier|before))))(?:[ ,!…;.?#A#]|$)|"
        r"^(?:#A#[ ,]*)?(?:跟|和|还跟|还和|就照|就跟|照)(?:之前|刚才|上回|上次|原来|昨天)(?:的|一样)|"
        r"(?:我|你|他|她|#A#)(?:手[上里头中]|边上|旁边|刚才指的|说的|拿着的|指着的|那边|脚边|跟前|面前|桌上|身上|头上)"
        r"(?:的)?(?:这|那)(?:一|几)?[个台份把卷张只件本条盆根组支罐段棵袋块枚辆种套架盏瓶盘双匹]"
    ),
    "count_left": (
        r"从左(?:边|侧|面|手|头)?(?:向|到|往)?右?[数起算边]*第?[一1](?![0-9])|"
        r"(?:first|1st) (?:one )?(?:counting )?(?:from|on) (?:the |your |my )?left\b"
    ),
    "count_right": (
        r"从右(?:边|侧|面|手|头)?(?:向|到|往)?左?[数起算边]*第?[一1](?![0-9])|"
        r"(?:first|1st) (?:one )?(?:counting )?(?:from|on) (?:the |your |my )?right\b"
    ),
    "edge_answer": (
        r"(?:最|靠|偏|正|贴着)[左右](?:边|侧|手|头|面|端|方|起|那|第|的|一)|"
        r"(?<![a-z])all the way (?:on|over|to|over on) (?:the |your |my )?(?:left|right)\b"
    ),
    "withdraw_speech": (
        r"(?:\A|[ ,!?.;…—])(?:forget|ignore|disregard) (?:that )?i (?:ever )?"
        r"(?:spoke|said (?:it|anything|something)|asked)(?:[, ]+(?:thanks|please))?" + END
    ),
    "trailing_veto": (
        r"(?:\A|[#V##N##A# ,!?.;…—]|了|吧|只|个|把|(?<!其余)(?<!剩下)(?<!其他)(?<!其它)(?<!别)的)"
        r"(?:(?:哎呀|哎|那个|算了|算啦|停|等等|等下|等会儿?|不对|不用|别了|不急|不|先|还是|就|都|其实|请)[, ]*){0,4}"
        r"(?:(?:先|暂时|现在|这次|今天|这回|还是)?(?:停{1,4}(?:下|一下|一停|住|手)?|打住|先不动|没事(?:了|啦)|"
        r"先?放(?:在)?(?:这|那|这边|那边|原处|一边|那里|这里|回去|着)(?:儿|里)?|不(?:要|用|必|需要|麻烦)(?:了|啦|做了|动了|帮了|你了)|"
        r"(?:这件事|剩下的|这次)?(?:交)?给?我(?:来|自己|自己来)(?:就行|就好|就可以|动手|处理|搞定|弄|办|做)|"
        r"我(?:又|已经)?(?:反悔|改(?:了)?主意|改变主意)|(?:刚刚|刚才|前面|上面)(?:的|说的|那句|我说的)?(?:就|都)?当我没说)"
        r"[了啊哈啦吧哦呀嘛呢呗]{0,3}|别(?:继续|去|动|拿|忙|做|弄|碰|管)(?:了|啦)?)" + END +
        r"|(?:\A|[ ,!?.;…—])(?:(?:please|just|hey|actually|sorry|oh|nah|nope|no|on second thought|wait|okay|well|um|uh|but|hang on)[ ,.!]+){0,3}"
        r"(?:(?:wait|hold|hang)(?: on| up)(?: (?:a |one )?(?:moment|sec|second|minute|bit))?|"
        r"(?:skip|cancel|forget|ignore|scratch|disregard|drop|undo|withdraw|stop|pause)(?: it| this| that| everything| those| both|"
        r" (?:the |my )?(?:last|previous|whole) (?:one|bit|part|request|thing|order|command))|"
        r"(?:on second thought|nah|nope)[, ]+(?:no(?: thanks)?|(?:i'm |we're )?(?:all )?(?:good|fine|ok|okay))|"
        r"i(?:'ve| have)? (?:take|took|am taking) (?:it|that|everything) back|i(?:'ve| have)? changed my mind|"
        r"leave (?:it|that|them|both|things|everything) (?:alone|be|as is|where (?:it is|they are))|"
        r"ignore me|cancel|wait|stop|never ?mind|(?:don't|do not)(?: (?:do (?:that|it|anything)|bother|touch (?:that|it|anything)))?)"
        r"(?:[, ]+(?:now|for now|for the moment|please|thanks|after all|(?:it(?:'s| is)|that's) (?:fine|okay|ok)|"
        r"(?:i'll|i will) (?:do|handle) (?:it|this|that)(?: myself)?)){0,3}" + END
    ),
    "withdraw_now": (
        SEP + FILLER + ADDR +
        r"(?:(?:please |just |you (?:can|may) )?(?:scratch|strike|forget|cancel|drop|ignore|withdraw|take back|disregard|undo) "
        r"(?:it all|that one|that order|my (?:previous|last|earlier) (?:instruction|request|message|order|command)|what i (?:just )?(?:said|asked))"
        r"|(?:no[, ]+)?(?:keep|leave) (?:both|everything|things|them|it) (?:as (?:it is|they are)|where (?:it is|they are)|alone)"
        r"|(?:i would|i'd) rather not (?:do|have|try) (?:this|that|it)|(?:you can )?(?:stand down|hold off|hold up|back off)"
        r"|(?:let's|we (?:can|should)|please) (?:skip|drop|forget|ditch) (?:this|that|it|the whole thing)"
        r"|(?:no need to|don't bother)(?: #V#| with| to)? (?:anything|either|either of them)"
        r"|(?:暂时|现在|目前|这回|这次)?(?:先|还是|就先)?(?:不麻烦你|不劳烦你|不查了|不做了|不用帮忙|别忙了|别管了|先放一放|别继续|不继续)"
        r"|(?:刚才|刚刚|前面|之前|上面)(?:说的|的)?(?:话|那[句个条项次]|那个要求|那件事|那道命令|那条要求)(?:就|先|全都)?(?:算了|作废|不算|撤回|收回|取消))"
        r"(?:[ ,]+(?:for now|after all|right now|please|entirely|#A#|let me think(?: about it)?|i(?:'ll| will) do it))*"
        r"(?:[了啦吧哈啊哦呀]*)(?:[, ]+(?:#A#|等我回来|我再想想|我再想一想|我来就好|辛苦了))?" + END
    ),
    "conditional_effect": (
        r"(?<![a-z])(?<!you )(?:would|could|might|can|will|does|did|should|is|was|has) "
        r"(?:(?:the |a |an |your |my )(?:#V#|#N#)|[a-z]{2,24}ing (?:the )?#N#|#V# (?:the )?#N#)"
        r"(?:[, ]|$)|(?<![a-z])(?:i(?:'d| would) like to know|i (?:wonder|was wondering) (?:why|when|whether)|"
        r"i wonder if|are you (?:sure|aware)|do you remember|(?:he|she|they|#A#) (?:promised|offered|agreed|wanted|tried) to)\b|"
        r"(?:这|那|哪)(?:[句段行条]|个词)(?:话|字|消息|指令|命令|文字|提示|要求).{0,16}#V#.{0,20}(?:[么吗嘛?]|对不对)|"
        r"(?:要是|如果|假设|假如|万一|设想|举例|比方)(?:我|你|有|让|叫|要|给|可以|#N#|#A#).{0,48}#V#|"
        r"(?:(?:有几|有多|有没|是不是|有没有|有哪些|怎么样|是啥|咋样|在哪儿|好不好|还在不在|用了多久|代表什么|长什么样).{0,9}[?么吗呢]?|"
        r"(?:不清楚|想知道|记不清|记不起来|想不起来).{0,10})[!?.]*\Z"
    ),
    # An open slot is scoped to the question it answers. Require a
    # recognizable selection, not just a noun somewhere in free speech.
    "offer_choice": (
        START + r"(?:(?:就是|这次是|就它|那就是|我说的就是|本轮是|就那|只要|请选|选|挑|要|就|给我|换给我|这两|那两)[^#N#,.!?]{0,9}"
        r"#N#(?:吧|啊|呀|呢|都要|了|优先|才对|一个|那只|就行){0,3}|"
        r"(?:(?:pick|choose|take|select|get|give me|i choose|i mean|i want|i'll take|let's do|go with|let's go with) )?"
        r"(?:the |this |that |a )?#N# (?:in|at|behind|below|on|by|next to|under|over|beside|between|with|inside|outside) "
        r"(?:the |a )?[a-z -]{1,22})" + END +
        r"|(?:(?:^|[ ,.!?…])(?:#A#[ ,]*)?(?:that |this |the |just |maybe |the one )?(?:#N#|left|right)(?: one)? "
        r"(?:(?:would|will|should|could) (?:do|be (?:nice|great|fine|good|perfect))|(?:sounds?|works?|looks?|seems?) "
        r"(?:for me|like (?:a plan|a good (?:option|choice))|right|fine|good|great|perfect|best)|is (?:the one|fine|my (?:pick|choice)))|"
        r"(?<![a-z])(?:(?:go|going|stick|sticking|let's go) (?:with|for)|i(?:'d| would| will|'ll)? (?:like|prefer|take|pick|choose|want|mean)|"
        r"get(?: me)?|give(?: me)?|choose|pick|i say|how about|make (?:it|that)|only|do|do me|let's (?:try|do|take|pick)) "
        r"(?:the |just |this |that |a )?(?:#N#|one\b|nearest|closer|further|farther|farthest|closest)|"
        r"(?:选|挑|要|指|说|换|想|给我|帮我|来|还是|那就|就先|这回|这次)(?:的|是|来|一下|就|选|用|要|指)(?:那|这|个|只|把|一)?#N#(?:了|呀|吧|啊)?|"
        r"(?:选|挑|要|用|拿|给我|整|就|来|先|还是|那就|定|试试|换成)(?:这个|那个|这把|那把|这只|那只)?#N#(?:[ ,.!]|了|吧|优先|就|好|$)|"
        r"#N#(?:一个|那[个件只把]|这[个件只把])?(?:就[够好可行对它是]|也[行成好可]|最好|麻烦了|优先|先[来试拿]|听[着起]来?[挺还不很]|好啦|得了|行了|正好|准没错|可以|没错)|"
        r"(?:\A|[ ,.!?…])(?:#A#[ ,]*)?(?:the |that |this |just |only |one )?(?:#N#(?: one)?|那一?[个件只把]|这一?[个件只把])"
        r"(?:[, .!]+(?:then|it is|this time|please|first|for me|for now|thanks|thank you|#A#|就它了|麻烦了|拜托了|谢谢)){0,3})" + END
    ),
    "progress_report": (
        r"(?:^|[ ,.!?])(?:(?:你|您)(?:们|现在|刚才|这会儿|还|是不是|已经){0,3}(?:正?在|开始|准备好).{0,12}#V#"
        r".{0,16}(?:么|没|吗|[嘛呢]|\?)|(?:似乎|好像|看来|看起来|估计)?(?:没法|没办法|不能够|不方便|无法|不可能|不具备).{0,9}#V#|"
        r"(?:do you (?:like|prefer|love|think|recall|remember|hate)|i (?:swear|believe)|(?:you )?think (?:the )?#N# (?:is|may|could|might|will)|"
        r"(?:are|were) you (?:currently |still |just )?#V#) )"
    ),
    "property_statement": (
        r"(?<![a-z])(?:(?:that|this|the|a|an) [a-z ]{1,30}(?:of|on|in|under|near|by|next to|below) (?:the )?#N# (?:looks?|is|was|sounds?|feels?|has|used to)|"
        r"(?:i|we) (?:really |(?:quite|kind of|kinda|sort of|absolutely|just) )?(?:like|love|hate|adore|noticed?|remember|saw|miss|admire) (?:the [a-z ]{1,24} (?:on|of) )?(?:the )?#N#|"
        r"[a-z]{2,24}ing (?:the )?#N# (?:would|could|might|will|can|should|is|was) )|"
        r"#N#(?: one)? (?:is |was |has |had |looks? |feels? |sounds? (?!(?:good|fine|right|great)\b)|smells? |seems? |reminds? |belongs? |tastes? |needs? |costs? )|"
        r"#N#(?:[的上里这那边面]*)(?:.{0,8}(?:看[起着上]|听起|听着|摸[起着]|闻[起着]|真[香漂美可好难特亮重旧棒绝大有酷]|好[看酷帅香萌美绝可爱]|"
        r"太[香美贵便重沉旧大响长矮慢轻亮好]|好像|似乎|好[看美重]极了|有点|居然|竟然|有些|漏水|坏了|褪色|裂了|掉色|变色|在响|在动|不见了))"
    ),
    "renewed_request": (
        r"(?:\A(?:wait (?:a (?:sec|second|minute)|one (?:sec|second|minute))[, ]+)?|[.!?;…] *)(?:(?:#A#|hey|okay|now|actually|well)[ ,]*){0,2}"
        r"(?:(?:please|(?:can|will|would|could) you(?: please)?|let's|could i (?:ask|trouble) you to|can i get you to|would you mind) "
        r"(?:just |now |quickly |also )?#V# (?:the |that |this |a )?#N#"
        r"(?: (?:again|for me|for us|please|first|now|today|real quick|right away|as well|when you can))*"
        r"|(?:请|麻烦|拜托|劳驾|劳烦|能否|能不能|能不能请|方便|能麻烦)(?:你|您)?(?:来|先|顺便|再|也|替我|给我|帮忙|帮我|帮我们|帮咱们|给我们|替我们|把|将|能|请|一下){0,6}"
        r"(?:#V#(?:一下|下|个|一遍|一眼|那只|那个|那把|那份)?#N#|#N#(?:也|先|再|给我|给|顺便)?#V#)"
        r"(?:一下|下|一回|好|了|吧|哈|呗|啊|呀|嘛|啦|好吗|成吗|可以吗|行吗|行不){0,4})" + END
    ),
    "polite_framing": (
        START + r"(?:any chance (?:of |you (?:could|can|would) )|could i (?:ask|trouble|bother) you to |"
        r"(?:i'd|i would) (?:really )?appreciate it if you (?:could|would) |(?:could|can) you (?:do me |do us )?a (?:quick )?favou?r and )"
        r"(?:just |please |possibly )?#V# (?:the |that |this )?#N#"
        r"(?:[, ]+(?:please|if possible|thanks|thank you|for (?:me|us)|#A#|this time|now|once more|again))*" + END +
        r"|" + START + r"(?:顺便|顺手|另外|还要|麻烦|请|帮忙|帮我|劳烦|拜托|记得)(?:[你您我了呀先也帮忙就下把用再请 ,]{0,10})"
        r"(?:#N#[给还也都再先去顺便帮忙]{0,4}#V#|#V#[一下那这只个把台张]{0,5}#N#)(?:了|一下|好){0,2}[吧哈啊呀呗啦嘛]" + END
    ),
    "narrow_reply": (
        START + r"(?:(?:这回|那就|就|要|我要|那|先|还是|那个|那只|那把|这把|这个|这只|我选|我指的是|我挑|我想要|我说的是|选|请|给我|麻烦|拜托|劳驾)[, ]*){0,4}"
        r"(?:#N#|(?:最|在|靠|左手|右手|正|偏){0,2}(?:左|右)[手边侧面方的头]*(?:那个|那只|那件|那台|那把|那边|那种|这一只|这个|这个的)?|"
        r"(?:离|靠|最靠)[你我](?:最近|最远|那只|最近的|近一点|远一点|近一些|远一些)(?:的|那个)*)"
        r"(?:[的啊吧呀哈啦呗哦]|那个|好了|就好|这一只|那一只|那一个){0,5}"
        r"(?:[,! ]+(?:#A#|谢谢[你您啦啊]*|辛苦[你您啦啊了]*|麻烦了|(?:别的|其他的?|其它的?|其余的?|剩下的?)(?:都|就|先|暂时)*(?:不要|不管|不用管|不用|放着|别动|算了)[了吧啊]*))*" + END +
        r"|" + START + r"(?:just |only |the |i'll take |i want |let's (?:do|try|go with) |please ){0,3}"
        r"(?:#N#(?: one)?|(?:one )?(?:to (?:your|my|the) (?:left|right)|(?:nearest|closest|furthest|farthest)(?: to| from)? (?:you|me)))"
        r"(?:[, .!]+(?:" + SOFT + r"|nothing else|no others|and no other|for (?:me|now)|please|thanks|thank you|appreciate it|#A#|"
        r"(?:i'm )?curious (?:what|how) [a-z ]{1,27}))*" + END
    ),
    "final_repair": (
        r"#N#[^#N#]{0,25}(?:口误|说岔|说拧|嘴瓢|选错|按错|说错|搞反|认反|打错|搞错|让我重选|重来|重新选|选反|"
        r"抱歉|不好意思|不对|哦不|我的意思是|其实我想|我想说|我指的是|我选的是|我要的[是就]|应该是|还是换|改主意|换成|改成|改选|"
        r"\b(?:sorry|i (?:meant|mean)|my (?:mistake|bad)|wrong (?:way|one|order|item)|oops|whoops|correction|"
        r"change (?:my (?:choice|pick)|that|it) to|on second thought|make (?:that|it)|the other way (?:round|around))\b)"
        r"[^#N#]{0,28}#N#(?:[ ,]*(?:那个|那把|那一只|吧|呀|啊|才对|才是|就好|instead|please|thanks|rather|one|#A#))*" + END
    ),
})

# An explicitly counted reference is never simplified to an extreme. Keep
# the ordinal spelling table in the generator, shared by both runtimes.
RANK_MARK = (
    r"第[ ]*(?:[一二两三四五六七八九十百零〇]+|[0-9]+)(?![一二两三四五六七八九十百零〇0-9]|次|天|(?:场|轮|回|组|关|局|段)[了啦啊呵吧哈][,.!…])|"
    r"(?<![a-z0-9])(?:[0-9]+(?:st|nd|rd|th)|(?<!a )(?<!one )second|third|fourth|fifth|sixth|seventh|eighth|ninth|"
    r"tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth|"
    r"twentieth)(?![a-z0-9]| (?:time|ago|later|thought|thoughts|guess)\b)"
)
RANK_NAMES = {
    "第两": 2,
    **{"第" + c: i for i, c in enumerate("一二三四五六七八九十", 1)},
    **{k: i for i, k in enumerate(("second", "third", "fourth", "fifth", "sixth", "seventh",
                                    "eighth", "ninth", "tenth", "eleventh", "twelfth"), 2)},
}
PATTERNS.update({
    "counted": RANK_MARK,
    "order_left": r"(?<!往)(?<!向)(?<!到)从?左(?:起|(?:边|侧|手|面|头)?(?:往|向|到)右(?:数|看|算)?|(?:边|侧|手|面|头)?(?:数|算)(?:起|过来)?)",
    "order_right": r"(?<!往)(?<!向)(?<!到)从?右(?:起|(?:边|侧|手|面|头)?(?:往|向|到)左(?:数|看|算)?|(?:边|侧|手|面|头)?(?:数|算)(?:起|过来)?)",
    "literal_second": r"(?:a|one|just a|wait a|spare a|give me a|hold on a) second(?:[,.! ]|$)",
})


# Scope a small set of common speech acts to complete clauses. A bare
# mention, report, denial or hypothetical must not inherit a pending verb.
# In particular, "never" in a justification and "never" in the request
# have different subjects. Unclear scope never upgrades an action here.
ZH_TAIL = r"(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛){0,5}"
ZH_DO = r"(?:把|给|帮我把|请把|麻烦把|请给|帮我给|先把|替我把|替我给|麻烦你把|请你把|将)#N#(?:也|先|再|给|顺便|帮忙|给我)?#V#"
ZH_PICK = r"(?:那|就|先|现在|得|要|想|也|顺便|再|帮忙|帮我|替我|给我|能不能|请你|麻烦|请){0,5}#V#"
EN_REQUEST = r"(?:(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind) )?"
EN_TARGET = r"(?:the |that |this |my |a )?#N#"
_EN_FORCE = r"(?:just |now |quickly )?#V# " + EN_TARGET + r"(?: (?:again|for me|for us|please|first|now|right away))?"
_EN_DEIXIS = r"(?:nearest|closest|furthest|farthest)(?: to| from)? (?:me|you)"
PATTERNS.update({
    "transit": r" (?:this|the next|next|the last|our next|our last) stop" + END,
    "spoken_veto": (
        r"(?:^|[,;.!?…— ]+)(?:(?:wait|nope|oh|actually|never mind|nah|no|okay|um|please|really|just)[, ]+){0,3}"
        r"(?:i (?:didn't|did not|don't|do not) mean (?:it|that|that request)|i(?:'ll| will) (?:do (?:that|it)|handle (?:that|it)|take (?:that|it) from here)(?: myself)?"
        r"|let(?:'s| us) not(?: do (?:that|it))?|(?:just |only |i(?:'m| am| was) (?:just |only )?)?(?:kidding|joking|messing (?:about|around)|teasing)"
        r"|(?:don't|dont|do not)(?: (?:touch|do|move|try|take|change|start|continue|make)(?: (?:that|it|this|a thing|anything))?)?"
        r"|(?:wait|hang on|hold on)(?: (?:a |one )?(?:sec|second|moment|minute))?|stop|no more|no thanks|never ?mind|scrap (?:it|that))"
        r"(?:[ ,]+(?:again|please|now|yet|for now|anymore|thanks|thank you|#A#|though|really|actually|after all|okay|fine|right now)){0,3}" + END +
        r"|(?:^|[#V##N##A# ,!?;.…—])(?:(?:等等|不|不用|算了|算啦|先|那|暂时|还是|别|就|请|哎|哎呀|都|现在|你|这次)[, ]*){0,4}"
        r"(?:(?:我|我只|我就是|我是|我只是)?(?:说错了|开玩笑|开个玩笑|说着玩|说说而已|闹着玩|逗你玩|逗你呢|没说要你[做弄拿动管碰]|没让你[做弄拿动管碰])"
        r"|住手|打住|停手|停|别|别忙|不要|不用|不必(?:麻烦)?|不要[动管碰弄做]|搁着|放着|不要再[动管碰弄做]|别再[动管碰弄做])"
        r"(?:着|玩|就好|就行|而已|的|呢|啦|哈|啊|吧|呀|嘛|了){0,4}(?:[, ]*(?:谢谢|麻烦了|#A#))?" + END
    ),
    "speech_source": (
        START + r"(?:(?:[一-龥]{1,5}|#A#)(?:刚|刚才|刚刚|上次|刚刚还|之前|当时)?(?:问了?我|对[我你他她]说|说过吗|说[你我他她]?要|建议|表示|曾说|以为|提议|告诉我|(?<!没)说(?!的)[, :]*|让你|叫你)"
        r"|(?:我说过吗|假如|如果|是否|我不希望你|是不是你说|你是不是说|千万不要|他要|她要|我听说))[^#A#]{0,48}(?:#N#|#V#)"
        r"|" + START + r"(?:did (?:you|she|he|they|we|i) (?:ever |really |just )?(?:say|tell|give|ask)|"
        r"(?:she|he|they|we|you|(?:my|the) [a-z]{1,18}) (?:suggests?|suggested|insists?|insisted|ordered|asked|believes?|wanted|mentioned|claims?|claimed|says?|said|thought|thinks?)"
        r"|i (?:never|didn't|did not) (?:say|said|ask|asked|tell|told)|i (?:asked|wanted|told|need) (?:her|him|them|somebody|someone) to|do not(?: |,)(?=#N#|#V#))(?= |#N#|#V#)"
    ),
    "withdraw_turn": (
        START + r"(?:let's |let us |(?:can|could|shall|should) we (?:just )?|please |i(?:'d like| want) to )?"
        r"(?:scrap|scrub|cancel|call off|forget|drop|abandon|scratch|ditch|skip|retract|withdraw|put off|pass on) "
        r"(?:it|that|this|everything|the whole thing|(?:that |the |my )?(?:last |previous |whole |entire )?(?:idea|thing|plan|request|order|command|choice|one|job|task|lot)"
        r"|about (?:that |this |it |it all |doing |#V# |[a-z]+ing )?(?:any(?:thing)?|every(?:thing)?|it|that|this|the whole thing))"
        r"(?:[, ]+(?:altogether|after all|for now|for today|please|thanks|okay|ok|#A#)){0,3}" + END +
        r"|" + START + r"(?:(?:等一下|等一等|等会儿?|等下|等等|停一下|等我一下|慢着|先等等|停|停停)[ ,.!…]*)?"
        r"(?:先|暂时|现在|这回|今天|这次|暂且)?(?:别|甭|不要|不用|不必|不)(?:急着|再|去|忙着|急于|给我|替我|帮我|把#N#)?#V#(?:#N#)?[了啦哈啊吧]*"
        r"(?:[,! .…]+(?:我|让我|等我|先让我)(?:还|先|再|自己|想|要|得|来){0,3}(?:想|看|问|弄|听|查|比较|弄清楚|决定|考虑|试)[^#V##N#]{0,42})?" + END +
        r"|" + START + r"(?:(?:这个|那个|这次|这回|#N#)?(?:#V#|这一步|这件事|这个|那件事|那一步)(?:就|还是|暂时|先|这次){0,3}"
        r"(?:免|免掉|不必|省|算|别做|略过|跳过|不用|省掉|不需要|不做|不弄|不干)(?:了|啦|吧|哈|啊|咯|喽|呀){0,3}"
        r"|(?:这次|今天|现在|这回|先|暂时)?不(?:要|用|必)?(?:#V#|[一-龥]{1,4})[了啦])"
        r"(?:[,! .…]+(?:先这样|谢谢|谢谢你|多谢|麻烦了|不用了|谢谢啦|谢了|#A#)){1,2}" + END +
        r"|" + START + r"(?:#N#)?#V#(?:就|还是|暂时|先|这次){0,3}(?:免|免掉|不必|省|略过|跳过|省掉|不用|不需要)(?:了|啦|吧|哈|啊|咯|喽|呀){1,3}" + END
    ),
    "recorded": (
        r"(?:上(?:一|两|几|个)(?:次|回|趟|天|星期|月|周)|前(?:几|一|两|段|些|些个)(?:天|年|次|回|阵|周|日|晚|个月|时间)|上周|上个月|那一天|那天我|当时我|我当初)"
        r"[^,?.!;]{0,30}#V#|(?:[帖贴]子|[视短]频|留言|记录|新闻|传闻|攻略|教程|说明|日记|书上|报纸|聊天里|记录里|视频里|评论区|评论里|论坛上)(?:上|里|中)?"
        r"(?:有(?:人|个)?|他|她|就|还|又|也|明明)?(?:提到|说|写|提过|讲|表示|建议|告诉|教|演示|说过)[^?.!;]{0,36}#V#"
    ),
    "unresolved": (
        r"(?:忘了|记不得|不记得|没记住|搞不清|分不清|想不起|不确定|想不起来|不知道|没决定|没想好|没选好|没挑好|没看清|还没选|看不出来)"
        r"(?:它|了|是|到底|该|要|究竟|应该|选|挑|#V#){0,4}(?:哪|谁|什么|啥)|(?:名[字称]|叫啥|叫[什么谁]).{0,8}(?:忘了|没想起|想不起|不记得|记不[得起])"
        r"|(?:选|挑)(?:这|那)[张只把本块件个条台副].{0,22}(?:我指|我手指|我指着).{0,10}哪"
        r"|\b(?:i (?:haven't|have not|can't|cannot|don't|do not|can't yet) (?:decided|decide|pick|tell|choose|know|remember)"
        r"|(?:don't|not|still not) (?:really |quite )?sure|i(?:'d| would) need [^.!?]{1,35}to (?:know|decide|see|tell)|can i (?:pick|choose)) (?:on )?(?:which|what|who)\b"
        r"|\b(?:could|would|can|will) you (?:please )?#V# (?:one|any) of (?:them|these|those)(?: for me)?" + END
    ),
    "explicit_preference": (
        START + r"(?:(?:那|这回|这次|现在|今天|肯定|当然|还是|那就|首先|直接|就|一定|得|我|咱们|想|要|应该|麻烦|请){0,6}"
        r"(?:用|选|挑|拿|选中|选择|要|决定选|请给|给我)(?:个|那个|这个|这只|那只|那张|这张)?[《【]?#N#[》】]?)"
        r"(?:那个|这个|这只|那只|那个吧|那张|这张|呀|吧|啦|哈|啊|嘛|呗|了|最好){0,3}(?:[,! ]+(?:谢谢|麻烦|辛苦|谢啦|拜托)[了你啦哈啊]*|[,! ]+#A#)?" + END +
        r"|" + START + EN_TARGET + r"(?: (?!is |was |not |never |nothing |or |no |if |nor |only )[a-z][a-z-]{0,15})?"
        r"(?: (?:will|would|should) (?:work|do|be (?:good|fine|great|ideal|perfect|nice))(?: (?:fine|nicely|perfectly|well|great|for me|just fine|this time))?"
        r"|(?: is|'s) (?:(?:the (?:one|item) )?(?:that )?|what )i(?:'m interested in| am interested in| want| wanted|(?:'d| would) like| mean| meant| choose| pick| asked for)"
        r"|[, ]+(?:without (?:a|any) doubt|no (?:doubt|question)|if (?:that's|that is|it's|it is) (?:possible|an option|available|allowed)|for sure|definitely|please|thanks))"
        r"(?:[, ]+(?:please|thanks|then|#A#))?" + END
    ),
    "plain_spatial": (
        START + r"(?:(?:i'll|i will|we'll|we will) (?:have|take|go for|choose)|i (?:choose|want|pick)|give me|please|i'd like) "
        r"(?:the |whichever )?(?:(?:one|thing|item) )?" + _EN_DEIXIS + r"(?:[, ]+(?:please|thanks|#A#))?" + END +
        r"|" + START + r"as far (?:over )?to the (?:right|left) as (?:it|you|we|i)(?:'ll| will| can)(?: let (?:me|us|you))?(?:[, ]+(?:please|thanks|#A#))?" + END +
        r"|" + START + r"(?:can|could|may) i (?:see|try|have|get|use|take|choose|watch) (?:the |that )?[a-z-]{1,16} " + _EN_DEIXIS + r" #V#(?:[, ]+(?:please|thanks|#A#))?" + END
    ),
    "restart": (
        r"[,!?.;…— ]+(?:[啊哎唉呃噢哦]?说(?:岔|错|反|拧|串|漏|混)了|(?:我|让[我咱])?(?:重新|重|再)(?:说|讲|来)(?:一次|一遍|下|过))"
        r"[,!?.;…— ]+(?:我|想|要|请|麻烦|你|先|给|帮我|把|替我|就|直接){0,5}(?:#N#(?:做|给|来|先|再)?#V#|#V##N#)" + ZH_TAIL + END +
        r"|[,!?.;…— ]+(?:oops|actually|no|wait|nope|scratch that|that was wrong|hang on)"
        r"(?:[,!?.;…— ]+(?:sorry|wait|no|oops|i (?:was |just )?(?:read|reading|looking at|saw) (?:the )?wrong [a-z]+)){0,2}"
        r"[,!?.;…— ]+(?:" + EN_REQUEST + _EN_FORCE + r"|(?:it's |it is )?" + EN_TARGET + r" (?:that )?i (?:want|meant|meant you|need) to #V#)" + END
    ),
    "reason_clause": (
        START + r"(?:" + ZH_DO + r"|#N#(?:做个|也|再|来个|先|给我)?#V#)" + ZH_TAIL +
        r"[,!.…]+(?:免得|省[得的]|这样[我你]|这样就|以免|看看?|瞧瞧?|好让|让我看|方便[我你]|我[好想要]|我没|要不然|不然|会不会)[^#N##V#]{1,58}" + END +
        r"|" + START + EN_REQUEST + _EN_FORCE +
        r"(?:[.?! ,]+(?:i've|i have|we've|we have) (?:never|always|only) (?:seen|heard|noticed|wanted|wondered|used|known|tried|tested)"
        r"|(?: and |[.?! ,]+(?:so |then |and )?)(?:see if|let's see|let me see|check if|find out if|see whether|we can see|we'll see|i can see)"
        r"|[,!?. ]+(?:so (?:that )?(?:i|we) can|in order to|because (?:we|i))) [^#N##V#]{1,58}" + END
    ),
    "direct_close": (
        r"#N#[^#N##V#.!?]{0,40}[,?!…;.]+(?:咱们?|我|你)?(?:也|再|来|先|请|麻烦|不如|给我|顺便|帮我|你给|就|能不能|能否|可不可以|能|可以|直接|请你){0,4}#V#"
        r"(?:一下|下|试试|看看|一遍|一回|一次|给我看看|让我看看|一下试试|一回看看)(?:(?:让我|给我)?(?:比较|比较一下|对比|对比一下|对比对比|比对|比比|看看|试试))?[吧呀啊呗哈嘛]?" + END +
        r"|" + START + r"(?:can|may|could) i (?:just )?#V# " + EN_TARGET + r"(?:[, ]+(?:#A#|please|now|again|next|this time))?" + END +
        r"|" + START + r"(?:i(?:'m| am| was)|we(?:'re| are| were)) (?:looking for|going for|trying for|aiming for|trying to (?:get|make|create|find)) "
        r"[^#N##V#.?!]{1,42}[.!?,]+ (?:make " + EN_TARGET + r" #V#|" + EN_REQUEST + _EN_FORCE + r")" + END
    ),
    "short_direct": (
        START + r"(?:给|帮|麻烦|请)?(?:我|咱们?|我们)(?:都|还|也|就|现在|先|再|正好|特别|只)?(?:想|想要|需要|要|希望)" +
        ZH_PICK + r"[, .…]*(?:就|还是|用|选|是|看|那个|这个)?#N#(?:那|这)?(?:[只台本段张件条个把种对盆块盒批幅组款盏场节次回]|的|吧|呀|呗|好|啦|啊|哈){0,4}" + END +
        r"|" + START + r"#N#(?:我|咱们?|我们)(?:都|还|也|就|现在|先|再|正好|特别|只)?(?:想|想要|需要|要|希望)" + ZH_PICK + ZH_TAIL + END
    ),
})


# Keep refusals separate from descriptive uses of a negative ("not blue").
# Match operation-shaped slots only, or a repeated short refusal under a live
# offer. No verb list or scene ID enters these constructions.
PATTERNS.update({
    "retract_request": (
        r"(?:刚[刚才]|前面|上[一个条次]|这[次条个]).{0,14}(?:指令|请求|命令|操作|要求|那句话|那句|那个)"
        r"(?:你|给我|帮我|替我|麻烦|请|先){0,3}(?:撤回?|收回|作废|取消|忽略|不要执行|别执行)"
        r"|\b(?:withdraw|retract|discard|ignore|undo|cancel) (?:that|this|the|my) (?:last |previous )?"
        r"(?:[a-z]+ |#V# )?(?:request|command|instruction|selection|operation)\b"
    ),
    "repeat_refusal": (
        r"\A(?:#A#[, ]*)?(?:先|还是|算了[, ]*)?不#V#了?[, ]*不#V#了?[吧啊啦嘛哈]?(?:$|[,!.…;])"
        r"|\A(?:#A#[, ]*)?(?:(?:no|nope|nah)[ ,]+){2,}(?:don't\b|leave\b|no\b|stop\b|cancel\b)"
    ),
    "single_refusal": (
        r"\A(?:#A#[, ]*)?(?:还是|先|就|咱们?|我|你){0,3}(?:不|别|不用|不必)#V#(?:这个|那个|它)?了[啊吧哈]?(?:[,!.…;]|$)"
        r"|[,!.…;](?:这次|现在|先|那就|还是|就|已经){0,3}(?:不用|不必|无需)(?:再|你|麻烦|帮[我忙]?|给我){0,3}"
        r"(?:#V#|[一-龥]{1,3})了[啊吧啦哈]?[.!…]*$"
    ),
    "new_object": (
        r"\A(?:#A#[, ]*)?(?:please )?#V# (?:[a-z][a-z'-]{0,19} ){0,3}[a-z][a-z'-]{0,19}"
        r"[,;.!] *(?:no|i mean|sorry|i meant|make it)[,;.!] *(?:the |that |this )?#N#(?: please)?[.!… ]*\Z"
    ),
    "choice_question": (
        r"#N#(?:好呢?|[呀啊嘛吗])?还是(?:要|选|用|那个|这个|#V#){0,2}#N#(?:好呢?|来着|[呢吗呀啊嘛]|更[好合]|合适|\?)"
        r"|\b(?:which (?:one )?(?:was|is) it|(?:was|is) it|do (?:we|i) want|should (?:we|i) (?:use|choose|pick))\b.{0,36}#N#.{0,16}\bor\b.{0,16}#N#"
    ),
    "slot_question": (
        r"(?:#V#.{0,38}#N#|#N#.{0,38}#V#).{0,14}(?:的是|的是不是|的是哪|的叫|的是谁|在哪|要等|得等)"
        r"(?:多少|几[号点时次个分钟]|哪|谁|什么|叫啥)"
        r"|(?:怎么算|算不算|是否算|能不能算).{0,22}(?:#N#|#V#)|(?:#V#|#N#).{0,22}(?:算不算|算什么)"
        r"|\b(?:who|which|whose|how (?:many|much|long))\b.{0,18}\b(?:said|says|mentioned|wanted|ordered|chose|told|asked)\b.{0,62}(?:#N#|#V#)"
    ),
})

# A short emphatic refusal may repeat a verb fragment which is not a
# registered alias. Check equality separately. PCRE and System.Text.RegularExpressions
# have different backreference semantics and the literal prefilter forbids captures.
PATTERNS["echo"] = r"\A不[一-龥]{1,3}不[一-龥]{1,3}(?:$|[,.!;])"

# Scope only after slot matching. Clear direct orders, open choices and
# withdrawals can each form their own clause. Unrecognized context abstains.
PATTERNS.update({
    "choice_cue": (r"\b(?:either|both|between|or(?! rather)|which|undecided|torn|can't decide|cannot decide|not sure|still deciding|"
                   r"should(?:n't)? (?:we|i)|could (?:also )?be)\b|或[者是]|要不要|要不|哪[个一只项种张件位台]|"
                   r"没想好|没决定|拿不准|还在想|犹豫|两个都|可能|也许"),
    "narration": (r"\b(?:if|unless|when(?:ever)?|once|until|before|after|otherwise|every time|in case|said|says?|saying|"
                  r"read(?:s)?|told|asks?|asked|asking|heard|quote|repeat|remind|tells?|wrote|type|example|command|request|order)\b|"
                  r"假[使设如]|要是|如果|一旦|等[我你他她到#N#]|说|写|喊|转述|提示|告诉|提醒|问[你我]|有人|想知道|听清了"),
    "refusal": r"\A(?:#A# *)?(?:(?:please )?(?:don't|do not|never|stop|cancel|no|not|ignore)\b|(?:请|先)?(?:别|不要|不许|不用|不必|忽略))",
    "speaker": r"\A(?:#A# *)?(?:\b(?:i|we|it|this|that|something|how|what|where|why|getting|was)\b|我|没|怎么|刚[刚才]|好像|有点|看不|看起来|感觉|时间|不太)",
    "focus": r"\A(?:#A# *)?(?:请|你|麻烦|劳烦|拜托|帮|替|给|把|将|先|顺便|快|赶紧|能|就|再|#V#|\b(?:now|please|can you|could you|would you|will you|let's|then|just|go ahead)\b)",
    "resume_scope": r"\A(?:#A# *)?(?:请|先|麻烦|你|帮|替|给|那就|再|就|快|赶紧|#V#(?:一下|一遍|一次|下|吧))|#V# (?:it|that|this)\b",
    "final_stop": (r"\A(?:#A# *)?(?:(?:please |just |let's )?(?:cancel|abort|stop|never ?mind|forget about|leave (?:it|both|everything) (?:alone|for)|"
                   r"(?:do not|don't) (?:do|go|start|touch|move|continue|proceed)|(?:we|i) can do (?:it|that) later)\b|"
                   r"(?:两个|啊|先|你|都|还是|就){0,3}(?:别[弄动碰做]|别管了|打住|停手|停止|算了|算啦|撤[销回]|取消|我收回|我自己来))"),
})


def boundary(has_verb, has_item, many_items, cancel, preview, hit):
    if not has_item:
        if hit("final_stop") or hit("halt") or hit("spoken_veto") or hit("terminal_withdrawal") or hit("withdraw_now"):
            return "veto"
        if cancel and hit("stop"):
            return "soft_stop"
    if (hit("choice_cue") or hit("uncertain") or (many_items and not preview and hit("many"))):
        if has_verb or has_item:
            return "choice"
        return "doubt"
    if not has_verb and not has_item and hit("refusal"):
        return "source"
    if (hit("quoted_event") or hit("framed") or hit("narration") or hit("no_authority") or
            hit("forbidden") or hit("refusal") or hit("speech_source")):
        return "blocked"
    if has_verb:
        if preview and not many_items and (hit("focus") or hit("direct_form") or hit("polite_clause")):
            if has_item:
                return "command"
            if hit("resume_scope"):
                return "predicate"
        return "blocked"
    if has_item:
        if not preview and not cancel and not hit("negative"):
            if hit("inquiry") or hit("property_statement"):
                return "comment"
            return "remark"
        return "blocked"
    if hit("speaker") and not cancel and not hit("stop"):
        return "remark"
    return "empty"


def scoped(has_verb, has_item, many_items, offer, veto, choice, doubt, command, predicate,
           blocked, remark, comment, deny, base_preview, hit):
    if hit("quoted_event") or hit("framed") or hit("speech_source") or hit("recorded"):
        return ""
    if veto and not hit("narrow_reply") and not hit("other_objects") and not hit("qualifier") and not hit("remote_clause") and not hit("non_directive"):
        return "cancel:withdrawn"
    if ((has_verb or offer) and not hit("remote_clause") and not hit("non_directive")
            and not hit("forbidden") and not hit("no_authority") and not hit("real_stop")):
        if many_items and (choice or doubt):
            return "clarify:undecided"
        if has_verb and not has_item and doubt and not base_preview:
            return "clarify:undecided"
    if (base_preview and not hit("reported_request") and not hit("independent_switch")):
        if deny and command and not hit("polite_when"):
            return "none:reported"
        if (comment and many_items and (hit("repair") or hit("new_choice"))
                and not hit("prefer_first") and not hit("old_target") and not hit("exclude")):
            return "none:observation"
    if (not base_preview and not blocked and has_verb and has_item and remark and not hit("remote_clause")
            and not hit("forbidden") and not hit("no_authority") and not hit("real_stop")
            and not hit("strong_no") and not hit("stop") and not hit("spoken_veto")
            and not hit("left") and not hit("right") and not hit("close") and not hit("far") and not hit("looking")):
        if command:
            return "last"
        if predicate and not many_items:
            return "single"
    return ""



# A final audit may withhold a proposed slot. It cannot turn a cancellation,
# clarification or chat reply into a preview, nor choose another object.
# Restrict governors to the first clause. They must introduce another
# clause containing the action. Never infer a report merely from free text.
_BOUNDARY = r"[,:;.!?…—]+ *"
_GOVERNOR = r"\A[^#N##V#,:;.!?…—]{0,52}"
_LAST = r"[^#N##V#]*\Z"
PATTERNS.update({
    # A speech predicate opens a complement only at its right edge.
    # "I remember what happened." already has its complement.
    "speech_frame": (
        _GOVERNOR + r"\b(?:say(?:s|ing)?|said|tell(?:s|ing)?|told|ask(?:s|ed|ing)?|report(?:s|ed)?|"
        r"shout(?:ed)?|yell(?:ed)?|wrote|reads?|texted|typed|posted|advised|warned|announced|insisted|"
        r"instructs?|prompts|displays|suggested|requested|reminded|dictated|repeated|called|wrote down|"
        r"(?:i|we) (?:just |suddenly )?(?:remember(?:ed)?|recall(?:ed)?))"
        r"(?: (?:to|at|for|me|you|us|them|him|her|this|that|the following|aloud|again)){0,2}" + _BOUNDARY +
        r"|\A(?:the|an?|my|his|her|their|this|that) (?:[a-z]+ ){0,2}(?:prompts?|messages?|memo|lines?|recording|voice|"
        r"note|manual|warning|button|label|quote|poster|example|words?|instructions?|question|passage)"
        r"(?: (?:is|was|are|were|will be|plays|goes(?: like this)?|just popped up)){0,2}" + _BOUNDARY +
        r"|" + _GOVERNOR + r"(?:[讲说写喊]|转[述告达]|叮嘱|交代|提醒|提过|告诉|建议|通知|听[到见]|记得|复述|"
        r"想知道|想学|想问|问[我你]|打字|[印标]着|有人发|发消息|[字句]是|一句话|提示是|消息是|例子|字幕弹出|"
        r"(?:系统|游戏|菜单|上面)提示|显示)(?:[道过着了我你他她的]|一遍){0,2}(?:如下|是这样|是)?" + _BOUNDARY),
    "future_frame": (r"\A(?:#A#[, ]*)?(?:\b(?:if(?! (?:possible|you|it|that))|unless|once|until|when(?:ever)?|after(?! all)|"
        r"before|otherwise|later|tomorrow|as (?:soon|long) as|in (?:case|the event|a few)|(?:at|by|on) (?:dawn|sunrise|sunset|"
        r"nightfall|next|the next)|the moment|every time)\b|(?:要?等(?!等|会|一下|下|得|不及|了)|如果(?!方便|可以|你|没问题)|"
        r"假[使如设]|一旦|万一|除非|只有|到时|到那|哪天|有朝一日|到?下[个一回次]))[^#V#,:;.!?…—]{0,64}" + _BOUNDARY),
    "countermand": (r"\A(?:#A#[, ]*)?(?:(?:please )?(?:don't(?: do (?:it|that))?|do not|never|ignore (?:it|that|this)|"
                    r"forget (?:about )?(?:it|that)|not (?:now|right now)|i (?:don't|didn't|did not) (?:agree|consent)(?: to this)?)\b|"
                    r"(?:先|请)?(?:别|不许|不要|忽略|没准|不必)(?:碰|做|动|操作|执行)?)" + _BOUNDARY),
    "tentative_target": (
        r"#N#[^#N#]{0,52}(?:\b(?:or(?! rather)|maybe|perhaps|possibly|not sure|undecided|torn between|should(?:n't)? we)\b|"
        r"或者|或是|要不(?!是)|要不要|还在想|没决定|不确定|说不定|也许|可能)[^#N#,:;.!?…—]{0,26}#N#" + _LAST +
        r"|#N#[^#N##V#]{0,32}(?:没[有想选]?好|没决定|还没想好|不确定|拿不准|犹豫|\b(?:can't decide|still undecided|not sure)\b)" + _LAST),
    # These are positive signs of a competing proposition, not an exclusion
    # merely inferred from an unfamiliar form of a legitimate replacement.
    "postscript": (
        _BOUNDARY + r"(?:(?:what|where|why|whose|how|is|was|has|have|does|did|are|could it be) [^#N#,:;.!?…—]{0,32}#N#|"
        r"(?:i|we|you) (?:wasn't |was |were |am |are |don't |can't |cannot |didn't )"
        r"(?:talking|asking|looking|thinking|like|see|find) [^#N#,:;.!?…—]{0,16}#N#|"
        r"(?:the |my |that |this )?#N# (?:is|was|looks?|seems?|would be|has) (?!(?:what i|the one i|fine|great|good|perfect|nice)\b)|"
        r"(?:怎么|为啥|为什么|你有没|我在说|我不喜欢|找不到|那是|你是不是)[^#N#,:;.!?…—]{0,14}#N#|"
        r"#N#(?:[的上里]*)(?:[看听]起|看着|好像|有点|到底|还在|怎么|为什么|是[干谁啥什]|修好|都|昨天))" + _LAST),
})


# A spoken repair can mention a known rejected item but name an unavailable
# replacement. Do not recycle the rejected slot, or turn a directional phrase
# attached to an unknown noun into an unrestricted spatial search.
PATTERNS.update({
    "unbound_repair": (
        r"#N#[^#N#]{0,64}(?:\b(?:i (?:actually |really )?(?:meant|mean)(?= [a-z])|make (?:that|it)|i'd rather|"
        r"replace (?:that|it) with|rather than|scratch that[, ]+|(?:actually|no|sorry|my mistake)[, ]+"
        r"(?:it'?s |the |i |that |let's |wrong |my |wait |on |[a-z]{2,}(?=[.?!]|\Z))|"
        r"change (?:that |it )?to|switch (?:to|it to)|instead (?:of|try)|on second thought|"
        r"(?:o+ps|whoops|uh|no)[, ]+(?:wrong|my bad|wait|i need))\b|"
        r"[,;.?!…—]+ *(?:欸|诶|哎|哦|噢|呃|我|啊|呀|哎呀|抱歉|对不起|嗯|等等|等下|把名字){0,4}"
        r"(?:(?:弄|看|说|选|听|记|认|写|喊|搞|报|念|打|按|点|读)(?:错|岔|反|混|串)|"
        r"(?:不好意思|抱歉|对不起)[,!.… ]+(?:是|我想|应该|要)|改[成为]|换[成为]|嘴瓢|不[不对是]?[,!.… ]+[一-龥#V#])|"
        r"不[是对][,!.… ]*(?:#V#的?|应该)?是|(?:不对|不是|说反了|换成|改[为成]|搞错了)[,!.… ]*(?:我)?(?:要|是|换|选|该|应该|还|再))"
        r"[^#N#]{1,68}\Z"
        r"|#N#[^#N#]{0,42}(?:不[是对]|[, ]no[, ])[^#N#]{0,14}是[^#N#,.!?…;]{1,16}(?=[.!?,…;]|\Z)[^#N#]{0,42}\Z"
        r"|#N#[^#N#]{0,48}(?:不对|说[错反]了|换成|改[为成]|错了)[^#N#]{1,28}[,.;!… ]*#N#(?:还|留|先|不|给|刚|就)"
    ),
    "unbound_clause": (
        r"#N#[^#N#]{0,48}[,.;!?…—]+ *(?:please |can you |could you |you )?#V# "
        r"(?:the|that|this|a|my) (?![^#N#.!?;,]{1,28} (?:of|on|for) (?:it|that)\b|one(?: |$)|same(?: |$)|other(?: |$))[^#N#,.!?; ]{2,32}[^#N#]*\Z"
        r"|#N#[^#N#]{0,30}[,.;!?…—]+ *(?:请|麻烦|你|再|先|帮忙|帮我|替我|现在|还是|那就|就){0,4}#V#"
        r"(?!一下|一点|一次|下|一遍|一回|一个|看看|交给|让我|完|它|那[只个]|这[只个]|给我|我看|了|吧|哈|呗|呀|啊|吗|出来|就|好)[一-龥]{2,20}[^#N#]*\Z"
        r"|#N#(?:我来|让它|给我|留着|留下|先留|不用|算了|归我|别管)[^#N#]{0,40}[,;.!?…—]+[^#N#]{0,8}#V#[^#N#,.!?;]{1,20}[^#N#]*\Z"
        r"|#N#[^#N#]{0,16}[,;.!?…—]+[^#N#]{0,35}#V#[^#N#,.!?;]{1,16}[,;.!?…—]+#N#(?:让它|留着|先留|我来|别|不用)"
    ),
    "unknown_anchor": (
        r"\b(?:the|that|this|a|an|my|our|your) "
        r"(?!(?:one|ones|thing|item|object|target|option|choice|side|end|other|same|hand|only|next|front|back|middle|very|"
        r"left|right|far|near|closest|f[au]rthest|nearest|first|second|third|last|top|bottom|screen|way|lot|two|rest|"
        r"farther|further|little|bit|view|position|place|direction|camera|reticle|crosshair|crosshairs|point|pair|row)\b)"
        r"[a-z][a-z'-]{1,25}\b[^#N##V#.,!?;]{0,58}(?:\bto (?:my|your|the) (?:left|right)\b|"
        r"\b(?:on|at) (?:my|your) end\b|\bup close\b|\bover (?:there|here)\b|\bon (?:the|your|my) (?:left|right)\b)"
    ),
})


def veto(has_verb, has_item, many_items, offer, hit):
    if not many_items:
        if has_verb and not has_item and hit("unknown_anchor") and not hit("new_choice"):
            return "clarify:unresolved_reference"
        if (hit("unbound_repair") or hit("unbound_clause")) and not hit("final_stop"):
            return "clarify:unresolved_reference"
    if hit("reported_request") or hit("independent_switch"):
        return ""
    if has_verb and not hit("polite_when"):
        if hit("speech_frame") or hit("future_frame"):
            return "none:reported"
        if hit("countermand") and not hit("quoted_event") and not hit("framed"):
            return "cancel:withdrawn"
    if many_items and (has_verb or offer):
        if hit("tentative_target"):
            return "clarify:undecided"
        if hit("postscript"):
            return "none:observation"
    return ""


def emit_turn(cs):
    """Classify bounded clauses with the unchanged whole-utterance grammar.
    A slot remembers no object ID. Only a speaker-authorized complete action
    can replace the old object. A local veto expires on a later slot.
    """
    if cs:
        yield """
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
        }"""
    else:
        yield """

static var _parts := RegEx.create_from_string("[^,;.!?…—]+")


static func _policy(text: String, gate: PackedByteArray, has_verb: bool, has_item: bool, many_verbs: bool, many_items: bool, offer: bool) -> String:
\tvar pick := _joined(text, gate, has_verb, has_item, many_verbs, many_items, offer)
\tif ":" in pick:
\t\treturn pick
\tvar refusal := _veto(text, gate, has_verb, has_item, many_items, offer)
\treturn pick if refusal.is_empty() else refusal


static func _joined(text: String, gate: PackedByteArray, has_verb: bool, has_item: bool, many_verbs: bool, many_items: bool, offer: bool) -> String:
\tvar pick := _whole(text, gate, has_verb, has_item, many_verbs, many_items, offer)
\tif pick.begins_with("cancel:"):
\t\treturn pick
\tif offer and not has_verb and not has_item and _echo(text, gate) and ":" in pick:
\t\tfor k in range(2, 5):
\t\t\tif k * 2 <= text.length() and (k * 2 == text.length() or text[k * 2] in ",.!;"):
\t\t\t\tif text.left(k) == text.substr(k, k):
\t\t\t\t\treturn "cancel:withdrawn"
\tvar parts := _parts.search_all(text)
\tif parts.size() < 2 or parts.size() > 7:
\t\treturn pick
\tvar veto := false
\tvar choice := false
\tvar doubt := false
\tvar command := false
\tvar predicate := false
\tvar blocked := false
\tvar remark := false
\tvar comment := false
\tvar deny := false
\tvar seen := false
\tfor span: RegExMatch in parts:
\t\tvar part := span.get_string().strip_edges()
\t\tif part.is_empty():
\t\t\tcontinue
\t\tvar v := part.count(VERB)
\t\tvar n := part.count(NOUN)
\t\tvar local := candidates(part)
\t\tvar plan := _whole(part, local, v > 0, n > 0, v > 1, n > 1, offer)
\t\tvar role := _boundary(part, local, v > 0, n > 0, n > 1, plan.begins_with("cancel:"), ":" not in plan)
\t\tif v > 0 or n > 0:
\t\t\tblocked = blocked or command or predicate
\t\t\tveto = false
\t\t\tcomment = false
\t\t\tchoice = false
\t\t\tdoubt = false
\t\tveto = veto or role == "veto" or (role == "soft_stop" and (has_verb or not has_item))
\t\tdeny = deny or (not seen and role == "source")
\t\tseen = seen or v > 0 or n > 0
\t\tcomment = comment or role == "comment"
\t\tchoice = choice or role == "choice"
\t\tdoubt = doubt or role == "doubt"
\t\tcommand = command or role == "command"
\t\tpredicate = predicate or role == "predicate"
\t\tblocked = blocked or role in ["source", "blocked"]
\t\tremark = remark or (not command and not predicate and role in ["remark", "comment"])
\tvar answer := _scoped(text, gate, has_verb, has_item, many_items, offer, veto, choice, doubt, command, predicate,
\t\t\tblocked, remark, comment, deny, ":" not in pick)
\treturn pick if answer.is_empty() else answer"""


def rank_reader(cs):
    tag = list(PATTERNS).index("counted")
    if cs:
        yield """
        // Rank 0 means no explicit ordinal. A negative value means ask again.
        static int Ordinal(string text, byte[] gate)
        {"""
        yield f"            if (!Hit({tag}, gate, text)) return 0;"
        yield f"            Match match = Patterns[{tag}].Match(text);"
        yield """            if (!match.Success || match.NextMatch().Success) return -1;
            string token = match.Value.Replace(" ", "");
            switch (token)
            {"""
        for name, n in RANK_NAMES.items():
            yield f'                case "{name}": return {n};'
        yield """            }
            bool chinese = token[0] == '第';
            string digits = chinese ? token.Substring(1) : token.Substring(0, token.Length - 2);
            if (digits.Length == 0 || digits.Length > 3 || digits[0] == '0' ||
                !int.TryParse(digits, System.Globalization.NumberStyles.None,
                    System.Globalization.CultureInfo.InvariantCulture, out int k) || k < 1 || k > 128) return -1;
            string suffix = k % 100 >= 11 && k % 100 <= 13 ? "th" :
                k % 10 == 1 ? "st" : k % 10 == 2 ? "nd" : k % 10 == 3 ? "rd" : "th";
            return chinese || token.EndsWith(suffix, StringComparison.Ordinal) ? k : -1;
        }"""
    else:
        yield """

# Rank 0 means no explicit ordinal. A negative value means ask again.
static func _ordinal(text: String, gate: PackedByteArray) -> int:"""
        yield f"\tif not _hit({tag}, gate, text):"
        yield "\t\treturn 0"
        yield f"\tvar marks: Array[RegExMatch] = _patterns[{tag}].search_all(text)"
        yield """\tif marks.size() != 1:
\t\treturn -1
\tvar token := marks[0].get_string().replace(" ", "")
\tmatch token:"""
        for name, n in RANK_NAMES.items():
            yield f'\t\t"{name}": return {n}'
        yield """\tvar chinese := token.begins_with("第")
\tvar digits := token.substr(1) if chinese else token.left(-2)
\tif digits.is_empty() or digits.length() > 3 or digits.begins_with("0") or not digits.is_valid_int():
\t\treturn -1
\tvar k := digits.to_int()
\tif k < 1 or k > 128:
\t\treturn -1
\tvar suffix := "th"
\tif k % 100 < 11 or k % 100 > 13:
\t\tsuffix = {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")
\treturn k if chinese or token.ends_with(suffix) else -1"""


def policy(has_verb, has_item, many_verbs, many_items, offer, hit):
    """Return a slot selection or a terminal decision. No effects or IDs."""
    multi = many_items or many_verbs
    if hit("halt") or hit("revoke"):
        return "cancel:withdrawn"
    if hit("withdraw_turn"):
        return "cancel:withdrawn"
    if not hit("recorded") and not hit("framed") and not hit("speech_source"):
        if (has_item and has_verb and not multi and hit("new_object") and not hit("report") and
                not hit("quoted_event") and not hit("real_stop") and not hit("no_authority")):
            return "last"
        if (hit("retract_request") and not hit("quoted_event") and not hit("remote_clause")
                and not hit("inquiry") and not hit("new_choice")):
            return "cancel:withdrawn"
        if (offer and not has_item and not hit("remote_clause") and not hit("independent_switch")
                and not hit("new_choice") and not hit("forbidden")):
            if hit("repeat_refusal") or hit("single_refusal"):
                return "cancel:withdrawn"
        if many_items and (has_verb or offer) and hit("choice_question") and not hit("quoted_event"):
            return "clarify:undecided"
        if has_item and has_verb and hit("slot_question") and not hit("independent_switch"):
            return "none:question"
    if hit("recorded") and not hit("independent_switch"):
        return "none:reported"
    if (hit("spoken_veto") and not hit("quoted_event") and not hit("framed") and not hit("history")
            and not (hit("transit") and hit("qualifier") and not hit("reason_clause"))):
        return "cancel:withdrawn"
    if (hit("speech_source") and not hit("independent") and not hit("revoke_choice") and
            not hit("reported_request") and not hit("withdraw_now")):
        return "none:reported"
    if ((has_verb or (offer and (many_items or not has_item))) and hit("unresolved") and not hit("quoted_event") and
            not hit("framed") and not hit("terminal") and not hit("stop") and not hit("no_authority")):
        return "clarify:undecided"
    if (has_verb and many_items and hit("restart") and not hit("quoted_event")
            and not hit("framed") and not hit("terminal") and not hit("real_stop")
            and not hit("no_authority") and not hit("remote_clause")):
        return "last"
    if (hit("head_disclaimer") or hit("reported_predicate")) and not hit("independent_switch"):
        return "none:reported"
    if hit("independent_withdrawal") and not hit("quoted_event") and not hit("framed"):
        return "cancel:withdrawn"
    if (has_item and not multi and (offer or has_verb) and hit("other_objects") and
            not hit("quoted_event") and not hit("framed") and not hit("remote_clause") and
            not hit("no_authority") and not hit("forbidden") and not hit("no_request")):
        return "single"
    if hit("terminal_withdrawal") and not hit("quoted_event") and not hit("framed") and not hit("stop_question"):
        return "cancel:withdrawn"
    # A final cancellation is stronger than an earlier self-correction.
    if (hit("withdraw_now") and not hit("quoted_event") and not hit("framed")
            and not hit("remote_clause") and not hit("stop_question")):
        return "cancel:withdrawn"
    if hit("withdraw_speech") and not hit("quoted_event") and not hit("framed"):
        return "cancel:withdrawn"
    if hit("trailing_veto") and not hit("qualifier") and not hit("quoted_event") and not hit("framed") and not hit("stop_question"):
        return "cancel:withdrawn"
    if (many_items and (has_verb or offer) and hit("revoke_choice") and not hit("framed") and
            not hit("quoted_event") and not hit("terminal") and not hit("stop_question") and
            not hit("real_stop") and not hit("remote_clause")):
        return "last"
    if not multi and not hit("terminal") and not hit("no_authority") and not hit("real_stop"):
        if not hit("quoted_event") and not hit("framed"):
            if offer and has_item and not has_verb and hit("explicit_preference") and not hit("forbidden"):
                return "single"
            if (has_verb or offer) and not has_item and hit("plain_spatial") and not hit("negative"):
                return "single"
        if has_item and has_verb and not hit("forbidden") and not hit("stop"):
            if hit("short_direct"):
                return "single"
            if hit("reason_clause") and not hit("spoken_veto") and not hit("quoted_event") and not hit("drop") and not hit("strong_no"):
                return "single"
            if (hit("direct_close") and not hit("framed") and not hit("history") and not hit("remote_clause")
                    and not hit("quoted_event") and not hit("drop") and not hit("non_directive")):
                return "single"
    if offer and has_item and not has_verb and not multi and hit("noun_topic") and not hit("real_stop"):
        return "none:topic"
    if (offer and has_item and not has_verb and not multi and hit("answer_head") and
            not hit("history") and not hit("negative") and not hit("real_stop") and
            not hit("quoted_event") and not hit("framed") and not hit("remote_clause") and
            not hit("terminal") and not hit("no_authority") and not hit("undo_request") and
            not hit("stop") and not hit("forbidden") and not hit("past_event")):
        return "single"
    if (offer and not has_verb and not has_item and hit("deictic_answer") and not hit("quoted_event")
            and not hit("framed") and not hit("negative") and not hit("inquiry") and not hit("stop")
            and not hit("left") and not hit("right") and not hit("close") and not hit("far") and not hit("looking")):
        return "clarify:no_target"
    if hit("conditional_effect") or hit("progress_report"):
        return "none:question"
    # A named thing can be the subject of a sentence, even during a pending choice.
    if has_item and not has_verb and hit("property_statement") and not hit("terminal"):
        return "none:observation"
    direct = not hit("quoted_event") and not hit("framed") and not hit("history")
    if direct and not hit("terminal") and not hit("no_authority"):
        if has_verb and has_item and not multi:
            if hit("polite_framing"):
                return "single"
            if hit("renewed_request") and not hit("remote_clause") and not hit("forbidden") and not hit("no_request"):
                return "single"
        if offer and not multi and not has_verb and hit("narrow_reply"):
            return "single"
        if (many_items and not many_verbs and (offer or has_verb) and hit("final_repair")
                and not hit("remote_clause") and not hit("prefer_first") and not hit("negative")):
            return "last"
    if hit("undo_request") and not many_items and not hit("new_choice"):
        return "cancel:withdrawn"
    if hit("contradict") and not hit("independent") and not hit("relative_query"):
        return "none:question"
    if hit("non_directive"):
        return "none:reported"
    if hit("forbidden") and not hit("reported_request"):
        if hit("remote_clause") or hit("quoted_event"):
            return "none:reported"
        return "cancel:withdrawn"
    if hit("no_authority") and not hit("independent_switch"):
        if hit("report") or hit("inquiry") or hit("framed"):
            return "none:reported"
        return "cancel:withdrawn"
    if hit("new_denial") and not hit("quoted_event") and not hit("remote_clause") and not hit("stop_question"):
        return "cancel:withdrawn"
    if hit("cancel_all") and not hit("quoted_event") and not hit("remote_clause") and not hit("framed"):
        return "cancel:withdrawn"
    if hit("quoted_event") or hit("framed"):
        if has_verb and hit("reported_request") and not hit("terminal") and not hit("negative") and not hit("stop"):
            return "last"
        return "none:reported"
    if hit("self_or_report") and not hit("independent_switch") and not hit("independent"):
        if hit("drop") or hit("strong_no"):
            return "cancel:withdrawn"
        return "none:reported"
    if many_verbs and hit("multi_time"):
        return "clarify:multiple"
    if hit("repeated_verb") and not hit("terminal") and not hit("remote_clause"):
        return "last"
    if has_verb and hit("handoff") and not hit("terminal") and not hit("remote_clause") and not hit("inquiry"):
        return "last"
    if hit("stacked") and not hit("repair") and not hit("new_choice"):
        return "clarify:multiple"
    if has_verb and not multi and hit("manner") and not hit("inquiry") and not hit("history") and not hit("real_stop"):
        return "single"
    if hit("current") and not hit("negative") and not hit("stop"):
        if not multi:
            return "single"
    if (not many_items and hit("left") and hit("right") and (hit("first_side") or hit("final_side"))
            and not hit("terminal") and not hit("remote_clause") and not hit("no_authority")):
        return "last"
    if multi and hit("new_choice") and not hit("terminal") and not hit("remote_clause") and not hit("prefer_first"):
        return "last"
    if multi and hit("new_choice") and not hit("terminal") and not hit("remote_clause") and hit("drop") and not hit("prefer_last"):
        return "last"
    if (not multi and (has_item or has_verb or offer) and not hit("real_stop") and
            not hit("terminal") and not hit("stop_question") and hit("restrictive") and not hit("exclude")):
        return "single"
    if (not many_items and not hit("exclude") and not hit("repair") and not hit("stop_question")
            and (hit("drop") or (offer and not has_item and not has_verb and hit("decline_offer")))):
        return "cancel:withdrawn"
    if hit("remote_clause"):
        return "none:reported"
    if not multi and not hit("real_stop") and not hit("terminal"):
        if (has_item or offer) and (hit("polite_tail") or hit("qualify_choice")):
            return "single"
        if (has_item or offer) and hit("independent") and not hit("negative") and not hit("stop"):
            return "single"
        if hit("gaze_item") and (has_verb or offer) and not hit("negative") and not hit("inquiry") and not hit("report"):
            return "single"
        if hit("relative_order") and not hit("negative") and not hit("inquiry") and not hit("report"):
            return "single"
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
    if not has_verb and has_item and not (hit("answer_head") or clause or polite or hit("offer_choice") or
            hit("close") or hit("far") or hit("left") or hit("right") or hit("looking")):
        return "none:unrelated"
    if hit("counted") and not hit("literal_second"):
        return "single"
    if not has_item and (hit("count_left") or hit("count_right") or hit("edge_answer")):
        return "single"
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
    if hit("counted"):
        if hit("order_left") and not hit("order_right"):
            return "left"
        if hit("order_right") and not hit("order_left"):
            return "right"
    if hit("count_left") and not hit("count_right"):
        return "left"
    if hit("count_right") and not hit("count_left"):
        return "right"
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
    if left and right and not sight and not near and not far:
        if hit("final_side") and not hit("first_side"):
            if hit("last_is_right"):
                return "right"
            return "left"
        if hit("first_side") and not hit("final_side"):
            if hit("last_is_right"):
                return "left"
            return "right"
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
            index = list(PATTERNS).index(key)
            return f"Hit({index}, gate, text)" if cs else f"_hit({index}, gate, text)"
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

    args = ["string text" if cs else "text: String", "byte[] gate" if cs else "gate: PackedByteArray"]
    args += [("bool p_" + a.arg if cs else "p_" + a.arg + ": bool") for a in tree.args.args[:-1]]
    if cs:
        yield "        static string " + method.__name__.title() + "(" + ", ".join(args) + ")"
        yield "        {"
        yield from block(tree.body, 3)
        yield "        }"
    else:
        yield "static func _" + method.__name__ + "(" + ", ".join(args) + ") -> String:"
        yield from block(tree.body, 1)


def command_index(checks):
    # Give anonymous slots high frequency so more selective literals are
    # preferred. These skeletons contain no map names or evaluation inputs.
    return build(checks, map(expand, ("#V# #N#", "#V# the #N#", "#A#, #V# #N#",
                                      "把#N##V#", "给我#V##N#", "#N#", "#V#")), command=True)


# One visible short alias is not proof that all its modifiers match.
# These bounded expressions remove request scaffolding, never object words.
# They run only after the text policy and never promote a non-command.
_SCOPE_WORDS = {
    "Opening": (
        r"\A(?:(?:(?:the|an?|my|our|this|that|your|just|please|only|both|now|then|first|next|again|either|"
        r"one of|for me|i (?:mean|meant|want|choose|pick|prefer)|i(?:'ll| would|'d) (?:choose|pick|take|go (?:for|with))|"
        r"(?:i (?:can|could) (?:barely |hardly )?see|(?:i )?lost sight of|all that's left is|(?:it(?:'s| has) )?got(?:ta| to) be)|"
        r"give (?:it to|me)|give|try|take|off|do|on|make (?:it|that|mine)|let's (?:do|go with)|how about|i'd like|go (?:with|for)|"
        r"change (?:(?:that|this|my|the) )?(?:(?:pick|choice|selection|one|it) )?to|switch (?:it )?to|"
        r"it is|it's|actually|no|yes|to|on|at|of|with|would you|can you|could you)(?: +|\Z))|"
        r"(?:一下子?|一遍|一次|下|拜托|麻烦你?|帮忙|帮我|替我|请你?|给我|来个?|想要?|就要?|我要|我选|想选|"
        r"别给|不用给|直接给|还是给|能给|轮到|我是说|还是|用|拿|跟|把|将|给|先|再|只|选|换成?|是|去|也|去把|[一这那个][个件只张台棵辆把套种条对组位颗枚本]?|对着|用|要|的|我|你) *){1,12}"
    ),
    "Spatial": (
        r"\A(?:(?:far |very |closest |farther |furthest |farthest |nearest )?(?:right|left)(?:most|[- ]hand)?|"
        r"(?:nearest|closest|furthest|farthest)(?: to (?:me|you))?)(?: +|\Z)"
        r"|\A(?:画面|屏幕|你|我|离[我你]|距离[我你]|在|靠|挨着?|旁边|正对着?|紧靠|贴近|准星|对着|镜头|跟前|面前|手|"
        r"这边|那边|最近|最远|最|左|右|边|头|侧|面|近|远|里|的|那个|这个|那只|这只|那件|这个){1,12}"
    ),
    "AxisTail": r"\A(?:near(?:est)?|close(?:st)? to|beside|by|in front of|next to|on (?:the |your |my )?(?:left|right)) *(?:me|you)?\Z",
    "Closing": r" +(?:please|for me|thanks?|right now|now|next|again|this time|first|if you can|if possible|would you|will you|then) *\Z",
    "Locator": r"\A(?:(?:in|at|by|under|above|behind|beneath|beside|near|over|on|with|from|inside|outside|next to|below|of|within|between) +|(?:旁边|旁的|边上|里面|面的|上方|下方|背后|附近|前面|后面))",
    "Unfinished": (
        r"(?:\b(?:and|or(?! rather)|versus|vs)\b|或[者是]?|和|以及)[^#V##N#,.!?;]{0,42}#N#"
        r"|#N#[^#V##N#,.!?;]{0,42}(?:\b(?:or(?! rather)|versus|vs)\b|或[者是]?)"
        r"|#N#[,.;! …—]+(?:(?:no|sorry|i mean|i meant|make it|scratch that|actually)\b|不对|改成|换成|说错了|说反了)"
        r"[^#N#.!?;]{1,36}\Z"
    ),
}


def emit_scope_words(cs):
    for name, raw in _SCOPE_WORDS.items():
        literal = json.dumps(expand(raw), ensure_ascii=False)
        for i in range(3):
            literal = literal.replace(chr(0xe000 + i), "\\ue00" + str(i))
        if cs:
            yield "        static readonly Regex " + name + " = new Regex(" + literal + ", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));"
        else:
            yield "static var _" + name.lower() + " := RegEx.create_from_string(" + literal + ")"


def code(cs):
    indent = "            " if cs else "\t"
    if cs:
        yield "        static readonly Regex[] Patterns ="
        yield "        {"
    else:
        yield "static var _patterns := ["
    checks = {}
    for key, value in PATTERNS.items():
        pattern = expand(value)
        if r"\u" in pattern:
            raise ValueError("Raw Unicode escapes are not portable between engines")
        if re.compile(pattern).groups:
            raise ValueError("Unexpected capture in " + key)
        checks[key] = pattern
        # ASCII sentinels in the sources make the substitutions auditable.
        literal = json.dumps(pattern, ensure_ascii=False)
        for i in range(3):
            literal = literal.replace(chr(0xe000 + i), "\\ue00" + str(i))
        if cs:
            yield indent + "new Regex(" + literal + ", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)), // " + key
        else:
            yield indent + "RegEx.create_from_string(" + literal + "), # " + key
    yield "        };" if cs else "]"
    index = command_index(checks)
    if cs:
        yield from cs_index(index)
        yield """
        static bool Hit(int i, byte[] gate, string text)
        {
            if (gate[i] == 1) gate[i] = Patterns[i].IsMatch(text) ? (byte)2 : (byte)0;
            return gate[i] == 2;
        }"""
    else:
        yield from gd_index(index)
        yield """

static func _hit(i: int, gate: PackedByteArray, text: String) -> bool:
\tif gate[i] == 1:
\t\tgate[i] = 2 if _patterns[i].search(text) != null else 0
\treturn gate[i] == 2"""
    for name in ("topic", "old_target", "repeated_verb", "echo"):
        index = list(PATTERNS).index(name)
        yield ""
        if cs:
            method = name.title().replace("_", "")
            yield f"        static bool {method}(string text, byte[] gate) => Hit({index}, gate, text);"
        else:
            yield ""
            yield f"static func _{name}(text: String, gate: PackedByteArray) -> bool:"
            yield f"\treturn _hit({index}, gate, text)"
    yield from rank_reader(cs)
    yield ""
    yield from emit_scope_words(cs)
    for method in (policy, boundary, scoped, veto, axis):
        yield ""
        if not cs:
            yield ""
        for line in emit(method, cs):
            if method is policy:
                line = line.replace("string Policy(", "string Whole(").replace("func _policy(", "func _whole(")
            yield line
    yield from emit_turn(cs)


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
