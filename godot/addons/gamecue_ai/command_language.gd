extends RefCounted
## Literal commands over a host's permitted observations. This reader returns
## suggestions only. Use LiveCommands for revocable preview and confirmation.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
static var _fold := RegEx.create_from_string("[’‘，、。！？　；：]|  ")
const VERB := "\ue000"
const NOUN := "\ue001"
const ADDRESS := "\ue002"
var _vocabulary: Array = []
var _actions: Dictionary = {}


# BEGIN command_grammar.py
static var _patterns := [
	RegEx.create_from_string("\\A(?:\ue002[, ]*)?(?:(?:please|hey)[, ]+)?(?:stop|stop it|cancel|abort|hold on|never mind|nevermind|pause|halt|freeze|wait|stop now|undo|cancel that|forget it|no thanks|hold it|nope|not now|nvm|停|停止|停一下|停下|停手|取消|撤回|撤销|等会|等等|等一下|算了|不要了|不必了|不用了|先别|算啦|住手|打住|别动|别碰|先别动|都别动|先停)[ ,.!]*(?:please|吧|啦|了|啊)?[ ,.!]*\\Z"), # halt
	RegEx.create_from_string("[\"“”‘’「」『』]|(?:^| )'[^']{1,120}'(?:$|[ ,.!?])|假设|假如|万一|如果|要是|倘若|比方|譬如|比如|据说|据称|听说|听到|听见|有人说|人家说|上次|上回|之前|昨天|昨晚|上周|早先|曾经|刚才.{0,9}(?:说|问|喊|让|叫)|(?:他|她|它|有人|别人|他们|旁人|\ue002|队长|队友|同伴|同桌).{0,6}(?:说|问|要我|让我|想让我|想\ue000|叫我|喊|提到|老是|建议|要求|负责)|写着|写了|记得|台词|复述|口令|指令|命令|举例|模仿|开玩笑|测试一下|照着念|转述|这句|这话|能说|我说过|我说的|我在想|我还以为|有人在|负责\ue000|等到|明天|后天|下次|回头再|以后|稍后|待会|过会|之后再|一会[儿再]|晚点|过一阵|还没到|等.{1,10}再|(?<![a-z])(?:if|unless|suppose|supposing|imagine|hypothetical(?:ly)?|in case|would happen|pretend|remember|recall|probably|used to|once upon|last (?:time|night|week)|yesterday|earlier|before|ago|tomorrow|tonight|later|eventually|someday|next (?:time|week)|after(?! all)|when(?! you (?:get a|have a|can))|once we|as soon as|in a (?:minute|while)|said|says?|asked|asking|told|shouted|yelled|wrote|written|heard|saw|reckons?|requested|suggests?|suggested|quote|repeat|read(?:s)?|example|tutorial|command|instructions?|orders|word(?:s|ing)?|phrase|line|means(?! to)|text|joking|kidding|story|(?:he|she|they|\ue002) (?:will|wants?|can|could|should|might|would|had|did|is|was)|i (?:did|was|might|could|should|usually|think(?! i(?:'ll| will) (?:go|take|pick|choose))|wonder|guess|will(?! take| choose| go with))|i'll(?! (?:take|choose|go (?:with|for)))|you (?:were|had|did|used to)|we (?:can|could|should|might|will|would|had|did|used))\\b"), # report
	RegEx.create_from_string("请问.{0,16}有人|为什么|为啥|干吗要|哪[个里儿些家种]|哪一|\ue000过.{0,12}没|哪边|什么|啥|谁|几[点时个]|怎么|怎样|如何|哪里|能不能告诉|问一下|问问|听懂|解释|意思|翻译|知道|是[谁否]|[吗么]来着|有没有|会不会.{0,10}(?:出|有|不|坏|响|变)|(?:\ue000|\ue001).{0,6}(?:了吗|过吗|过没|了没|完没|了吧|好了吗|好没|没有|行不通|会怎样|需[要不]|多久|多少|代价|步骤|声音|真好|很漂亮)|(?<![a-z])(?:who|whose|what|which|where|why|how|whether|did|does|do i|do we|is (?:it|that|the|this|there|\ue001|\ue000)|are (?:we|they|there)|has|have you|was|were|can (?:i|we)|could (?:i|we)|should (?:i|we)|will (?:it|there|the|\ue001)|would (?:it|that)|tell me|explain|translate|do you (?:know|think|remember)|worth|already|finished)\\b"), # inquiry
	RegEx.create_from_string("(?:能不能|可以|能|方便|麻烦|帮|请|拜托|劳驾|行[吗不]|好[吗不]|给我|来一下|一下|试试|试一下|吧|呗|需要你|要你|就[选要用它]|我[要选]).{0,56}(?:\ue000|\ue001)|(?:\ue000|\ue001).{0,42}(?:可以[吗么不]|行[吗么不]|好吗|成吗|一下|吧|呗)|(?<![a-z])(?:could i get you to|can i get you to|would you mind|would you please|could you|can you|will you|please|could we have you|i need you to|i want you to|do me a favor|go ahead|for me|i(?:'d| would) like|i(?:'ll| will) (?:go with|take|choose))\\b"), # polite
	RegEx.create_from_string("请问.{0,16}有人|怎么|谁|哪里|哪儿|为啥|为什么|什么|啥|多久|哪种|多少|几时|哪[个一]|有没有|解释|告诉我|知道|意思|已经|好像|以前|之后|经常|总是|刚[刚才]|完成了|结束了|过了|了啊|了呀|我在|我去|我来\ue000|我自己\ue000|我已经|没法|总算|(?<![a-z])(?:why|who|how|what|where|which|when|did|does|have you|shall i|should i|tell me|explain|thought|wonder|knows?|do you (?:know|think|remember)|already|yesterday|actually happened|the fact that|is (?:it|there)|i also|i just|i (?:always|often)|i have|i've)\\b"), # no_request
	RegEx.create_from_string("喜欢.{0,10}\ue001|讨厌.{0,10}\ue001|(?:\ue001|\ue000).{0,10}(?:在(?:隔壁|旁边的|屋里|外面|这里吗|里面)|颜色|颜色真|很[好漂亮像大难]|[像挺真太真好][好漂亮贵远近有大]|令人|感觉|价钱|有点|好看|不赖|让我想|跟.{0,6}一样|了呢)|(?<![a-z])(?:the (?:first |last |second )?\ue000 of|(?:own|kept|owns|bought|sold|found|saw|lost|broke|gave|admire|missing)|looks?|seems?|smells?|sounds?(?! (?:good|great|fine|okay|perfect))|feels?|reminds?|belongs?|used to be|was|were|is my|is so|is a|is the|isn't|aren't|my favou?rite|too bad|love|like the (?:way|look|sound))\\b"), # descriptive
	RegEx.create_from_string("算[了啦咯吧]|先放[一下]|先搁|撤了|撤单|搁置|先缓|先打住|不办|先放放|不继续|不做了|作罢|作废|取消|取消掉|撤回|撤销|撤掉|先撤|收回|反悔|改主意|停[一下下来手住止着了吧]|(?:^|[ ,.!])停(?:$|[ ,.!])|等[等下会一]|稍等|打住|打断|中止|终止|放弃|别动|别碰|别管|别弄|别做|别干|别去|别忙|别急|别继续|住手|缓缓|缓一缓|先放着|不用了|不必|没必要|不要了|不干了|先不|暂时不|不需要|不弄|不搞|不麻烦|不玩|不要再|回去吧|回来吧|不作数|不算数?|当我没|当没说|我[自一]己来|我来吧|原样|都不|都别|不选|还是别|先这样|保持现状|(?<![a-z])(?:stop|cancel|abort|freeze|pause|halt|undo|withdraw|retract|disregard|stand down|pull back|back off|back out|forget (?:it|that|this|about it|the whole)|call (?:that|it|this) off|call off|scratch (?:it|that|this)|never ?mind|nvm|nope|no thanks|no thank you|nah|neither|nothing|changed my mind|on hold|hold (?:on|up|off|it|that|everything)|wait(?: a (?:sec|second|moment))?|drop (?:it|that|this|the whole thing)|let it be|hands off|leave it be|forget the whole thing|cancel my|skip(?: it| that| this)?|leave (?:it|that|them|those|everything)|as (?:it is|is|you were)|take (?:it|that|this) back|no need|myself|not (?:now|yet|anymore|today)|off the list|i'm good|i'm fine|not interested|cut it out|false alarm|stay put)\\b"), # stop
	RegEx.create_from_string("别|不要|不准|不用|不必|不许|不想|不需要|(?<!能)不能|别再|莫要|勿|不\ue000|不可以|千万别|免了|还不|先别|别再|(?<![a-z])(?:no|not|never|don't|dont|do not|won't|can't|cannot|wouldn't|shouldn't|anything but|except|leave|without|avoid|rather than|instead of)\\b"), # negative
	RegEx.create_from_string("^(?:别当真|别往下|等一等.{0,8}(?:别|先不)|刚才.{0,8}(?:无效|作废|别理|取消|撤回|撤了|当我没|当没说)|(?:不|别)要?执行|(?:you know what[, .]*|on second thought[, .]*)(?:forget|leave|stop|hold on|drop|never ?mind|cancel)|undo what i|i take (?:it|that) back|let's not|cancel my last)|^(?:撤[回销]|取消|撤掉|作废|打住|停手|停下|别再|别执行|忘了|收回|别理|忽略|算了|先别).{0,18}(?:刚才|前面|上一个|命令|口令|指令|请求|我说)|^(?:please )?(?:cancel|forget|never mind|ignore|abort|stop|disregard|retract|scratch|drop|undo|withdraw) (?:my |that |the |this )?(?:last |previous |earlier |old )?(?:request|command|instruction|words|order|thing|what i (?:just )?said)"), # revoke
	RegEx.create_from_string("(?:\ue001|\ue000).{0,26}(?:不对|错了|说错|改成|换成|改为|改要|改选|改用|重新|换[个一下]|其实|还[是得]|等等|算了[ ,]|应该是|我[是想]说|我要的是|我说的是|我的意思|不[, .]|[, ]不[, .]|[，,]要|[, ]是|[, ]就|才对|不如|[ ,]选|[ ,]换|[ ,]改).{0,28}(?:\ue001|\ue000)|(?:\ue001|\ue000).{0,32}(?<![a-z])(?:no[, ]|nope|wait|i (?:meant|mean)|sorry|make (?:it|that)|actually|hold on|on second thought|change (?:that|it|of)|switch (?:that|it|to)|rather go|correction|cancel that|scratch (?:it|that)|wrong one|i take that back|but (?:do|please|go)|i[' ]d rather|or rather|then again|i changed my mind)\\b.{0,32}(?:\ue001|\ue000)|\ue001.{0,36}\ue001.{0,12}(?:才对|好了|instead\\b|rather\\b|is what i meant)"), # repair
	RegEx.create_from_string("(?:不是|别[用选拿要]?|不选|不要|排除|不用|不[要是]|除了?|先不|不用管|放过|跳过|忽略).{0,12}\ue001.{0,25}\ue001|(?<![a-z])(?:not|don't|dont|do not|skip|anything but|except|instead of|rather than|forget|avoid|leave|ignore|no)\\b.{0,26}\ue001.{0,28}\ue001|\ue001.{0,10}(?:算了|不要|别动|不对|不用|错了|免了|先放|先不|不行).{0,18}\ue001"), # prefer_last
	RegEx.create_from_string("\ue001.{0,18}(?:不是|而非|别[用选拿要]?|不要|不用|不[是选]|排除|除了?|放过|忽略|不包括).{0,14}\ue001|\ue001.{0,28}(?<![a-z])(?:not|don't|dont|do not|skip|except|instead of|rather than|forget|avoid|leave|ignore|but not|anything but)\\b.{0,30}\ue001"), # prefer_first
	RegEx.create_from_string("(?:不是|排除|除了|不要选|别选|不选|不要用|别用|不[是要]).{0,10}\ue001.{0,22}(?:另|那|其[余他]|换|其他|随便)|除了?\ue001(?:以外|之外|外)|(?:换|另|选|来|要|用).{0,14}(?:不是|非|排除)\ue001|(?<![a-z])(?:anything but|except|other than|excluding|not (?:the )?\ue001.{0,12}(?:the )?other|(?:the )?other.{0,18}not (?:the )?\ue001)"), # exclude
	RegEx.create_from_string("或者|还是.{0,6}[呢?]|二选一|都行|随[便意]|随你|任意|两[个只件台边]|俩|全部|统统|一起|分别|都\ue000|每一?[个只件台]|挨个|(?<![a-z])(?:or|both|either|any|each|whichever|whatever|all|every|everything|anything|something|some|random|other one|one of (?:them|these|those)|pick one|anyone)\\b"), # many
	RegEx.create_from_string("不确定|没想好|还没决定|我也不知道|我不知[道得]选|也许|说不定|弄不清|纠结|没搞清|选不出|(?<![a-z])(?:not sure|can't decide|haven't decided|i don't know|dunno|maybe|perhaps|possibly|not certain|not decided|unsure)\\b"), # uncertain
	RegEx.create_from_string("左[边側侧面手方端首起]|靠左|偏左|最左|左的|左[头前后]|(?<![a-z])(?:left(?:most| hand| side)?|furthest left|far left)\\b"), # left
	RegEx.create_from_string("右[边側侧面手方端首起]|靠右|偏右|最右|右的|右[头前后]|(?<![a-z])(?:right(?:most| hand| side)?(?! (?:now|away|here|there|out|back|next|by|beside|in|over|under|at))|far right)\\b"), # right
	RegEx.create_from_string("近|最靠|靠着|挨[着我你]|紧挨|旁[边側侧]|边上|身[边旁前]|手[边旁头]|这[边头侧]|你那[边头侧]|跟前|眼前|脚边|手边|不用走|顺手|(?<![a-z])(?:nearest|nearer|near|close(?:r|st)?|nearby|next to|beside|right by|by (?:me|you|\ue002)|(?:your|my) (?:end|side|feet|hand)|at hand|easiest|least (?:walking|steps|effort)|this side|over here|by (?:my|your))\\b"), # close
	RegEx.create_from_string("远|那头尽头|(?<![a-z])(?:far(?:ther|thest)?|furthest|further|most distant|more distant|other end|longest walk)\\b"), # far
	RegEx.create_from_string("(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在)我|我(?:的)?(?:身|旁|面前|手|跟前|脚|这里|这儿|头|这|左|右|近|远|眼前|的位置|站)|(?:离|距).?玩家|这[边头侧]|(?<![a-z])(?:to me|from me|by me|near me|nearest me|closer me|beside me|on me|my (?:side|end|feet|spot|position|hand|left|right)|where i|this side|over here|(?:to|from|near|by|next to|beside) (?:the )?player)\\b"), # player
	RegEx.create_from_string("(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在)(?:你|您|\ue002)|(?:你|您|\ue002)(?:的)?(?:身|旁|面前|手|跟前|脚|那里|那儿|那|左|右|近|远|眼前|的位置|站)|(?<![a-z])(?:to|from|by|near|nearest|beside|closest|for|on|me and) (?:you\\b|\ue002)|(?<![a-z])(?:your (?:side|end|feet|spot|position|hand|left|right)|where you|\ue002's (?:side|end|feet|position))\\b"), # actor
	RegEx.create_from_string("我(?:正|在|正[在盯])?(?:看着|盯着|对着|指着)|我视线|(?<![a-z])i(?:'m| am) (?:looking|staring|pointing) at\\b"), # looking
	RegEx.create_from_string("^when you (?:get a chance|have a moment|can)[, ]+(?:\ue002[, ]*)?(?:please )?\ue000"), # polite_when
	RegEx.create_from_string("之前|曾经|刚[刚才]|昨[天晚]|我记得|以前|上回|上次|once upon|used to|last time"), # history
	RegEx.create_from_string("(?:whichever|which one).{0,30}(?:nearest|closest|furthest|farthest|leftmost|rightmost)|哪.{0,8}最[近远]|最[近远].{0,10}就哪"), # whichever_near
	RegEx.create_from_string("(?:[你我]|\ue002)离哪.{0,9}最[近远].{0,8}就哪|哪.{0,10}最[近远].{0,8}就.{0,5}哪|(?:to|from|near|by) where (?:you|i)(?:'re|'m| are| am| stand)|when you get a chance"), # relative_query
	RegEx.create_from_string("(?:算[了啦]|免了|不要了|不用了)[, .]*(?:就|还是|改|选|挑|要|来|换|先|拿).{0,6}\ue001"), # resume
	RegEx.create_from_string("(?:to|by|near|beside) me[, ]+not (?:to |by )?you|不.{0,7}你.{0,7}近.{0,10}我.{0,4}近|not .{0,15}(?:by|near|to) you.{0,24}(?:by|near|to) me"), # near_me_not_you
	RegEx.create_from_string("(?:to|by|near|beside) you[, ]+not (?:to |by )?me|不.{0,7}我.{0,7}近.{0,10}你.{0,4}近|not .{0,15}(?:by|near|to) me.{0,24}(?:by|near|to) you"), # near_you_not_me
	RegEx.create_from_string("看[见到].{0,10}(?:\ue000|\ue001)|附近有|还?在(?:这个|那个)?(?:旁边|那边|这边|外面|里面)[啊呀呢吧吗]?|^(?:i|we|they|he|she) (?:met|put|bought|remember|left|saw|got|think(?! i(?:'ll| will))|know)|(?<![a-z])(?:that's right|that is right|right about|right answer|right thing|is (?:heavy|broken|empty|full|here|there|mine|yours)|used|took|yesterday|was|were|months? ago|last year|went|failed|has been|keeps|old one is)\\b"), # background
	RegEx.create_from_string("^(?:no|don't|do not|not that|don't (?:touch|do) (?:that|it)(?: after all)?|let's not|not either|不|不了|不行|不要|别|不用|算啦|不必)[ ,.!]*$"), # bare_no
	RegEx.create_from_string("(?:\ue001|\ue000).{0,64}(?:算了|停下|停手|停一下|撤回|取消|别动|别弄|不做了|作废|别[再去]|不用了|还是别|就这样|不要了|当我没说|(?<![a-z])(?:stop|wait|cancel|forget it|no thanks|never ?mind|hold on|scratch that|drop it|don't do it|not now|stand down|changed my mind|leave it))(?:[ ,.!]*(?:please|thanks|for now|谢谢|了|吧|啊))?[ ,.!]*$|(?:别|不用|不要).{0,14}\ue001.{0,10}(?:别|不用|不要).{0,14}\ue001|(?:don't|do not|never).{0,24}\ue001.{0,20}(?:don't|do not|never).{0,24}\ue001"), # terminal
	RegEx.create_from_string("^.{0,12}(?:要是|只要|假[若使]|倘若|如果|万一|当.+?时|等.{1,8}(?:再|后)|明天|下次|以后|来年|稍后|晚点|刚刚听|昨天|前[天年]|下回)|别人[让要求叫]|人家[说讲要]|有人(?:说|问|叫|喊|写|让|在)|[他她它](?:让|说|要我|叫|喊|问|想要)|[他说她]刚才(?:说|问)|[队同][友事伴].{0,8}(?:说|叫|让|问|喊)|谁[说让]|是不是|了吗[?？]?$|了没[?？]?$|(?<![a-z])(?:someone|he|she|they|a friend|my friend|\ue002|we|i) (?:told|asked|reported|ordered|said to|shouted|suggested|wants me|mentioned|tells|asks|wrote|saw)|(?<![a-z])(?:what if|unless|if(?! (?:there's time|you (?:could|would|can|please|don't mind)|that helps|possible))|suppose|imagine|tomorrow|next time|yesterday|last week|later on|next week|once we|when (?:he|she|we|i|the)|you said|they said|they told|i heard|i remember|i'd never|wonder whether|pretend|story about|before i said|if i said|they think)\\b"), # remote_clause
	RegEx.create_from_string("(?:\ue000|\ue001).{0,12}(?:了[没吗么吧?]|完了|过了|过没|过[这种这那]|弄完|了没)|(?:刚刚?|刚才|之前|上次|昨天|早就|刚刚才).{0,18}(?:是不是|有没有|没|已经|怎么|就|谁|不是|你|\ue000)|原来|那时候|小时候|以前|印象里|还记得|我见过|我看过|我听过|听过|早些时候|我打算|我准备|我计划|我自己(?:会|能|想|要|打算)|我.{0,12}(?:打算|以后|有空|再|等下|待会儿|明天|下次).{0,15}\ue000|等.{0,15}(?:跑完|结束|完成|好了|到了|过了|之后|再|时候)|(?<![a-z])(?:i(?:'m| am) (?:planning|going|saving|about|thinking|hoping|waiting|supposed|trying|doing|meant)|i (?:plan|intend|hope|promised|tried|used|was going|was planning|had to|got to|remember|watched)|(?:she|he|they|someone|we) (?:just|even|always|already|actually|suggested)|have you|were you|did you|you (?:once|already|just|ever|always|remember)|last (?:year|time|month)|planning to|(?:do|did) you (?:see|hear|know)|gonna|in the past|was supposed|i used to|want(?:s|ed) (?:me|us|him|her|them) to)\\b"), # past_event
	RegEx.create_from_string("[\"“”「」『』]|(?:^| )'[^']{1,120}'(?:$|[ ,.!?])|听[说见到]|假如|假设|复述|举个例|拿.+?举例|写着|她说|他说|他们说|别人说|问我|台词|提到|(?<![a-z])(?:someone said|they said|she said|he said|he says|she says|asked me|told me|i heard|heard you|repeat after|read out|suppose|imagine|quoted?|quoting|written|hypothetical|pretend|say the words|example)\\b"), # quoted_event
	RegEx.create_from_string("\ue000.{0,25}(?:,|[.!]).{0,8}(?:等[会下].{0,5}(?:可能|也许|或许|还要|要用)|(?:别|不要|不用)(?![^,]{0,8}(?:\ue000|\ue001)).{0,10}(?:着|伤|断|漏|吵|碰到|错过|太|坏|翻|弄脏|压到|打扰))|(?<![a-z])(?:this|each|next|every|at the|at this) stop\\b"), # qualifier
	RegEx.create_from_string("^(?:请|帮[我忙]|能帮|你能|可以帮|麻烦|劳驾).{0,30}\ue000了(?:[么吗吧]|$)"), # request_completion
	RegEx.create_from_string("^(?:\ue002[, ]*)?(?:[这那]?[两三几俩]|[在从]?这组|就从|在|从)?(?:[个台条件组种棵路套块本处辆把面支盆只边张幅卷])?\ue001(?:[里中]|里面|这组|当中|的话|先|用|要|挑|选|这个|那边|就|[, ])|^(?:\ue002[, ]*)?(?:of|from|among|between|out of|for|on|as for) (?:the |these |those )?(?:two |three |four |five )?\ue001|\ue001.?(?:里|中|选|用|挑|就|拿).{0,12}\ue001.{0,18}\ue001"), # topic
	RegEx.create_from_string("(?:\ue001|\ue000).{0,34}(?:说反|喊反|说错|看错|听错|搞错|想错|改[选用为成]|弄反|我(?:是说|说的是|要说|其实要|指的是|想说的|要的是|的意思)|(?<![a-z])(?:i meant|i mean|i want(?:ed)? (?:you to|the)|actually|make (?:it|that)|sorry|rather|on second thought|switch to|my mistake|i changed my mind|i misspoke|wrong one|hold on|correction|no[, ]|sorry[, ]|uh[, ]|er[, ])).{0,30}(?:\ue000|\ue001)|(?:\ue001|\ue000).{0,24}(?:\ue001|\ue000)[,. ]{1,4}(?:说反了|说错了|才对|改了|sorry\\b|instead\\b|i mean\\b|rather\\b|i was wrong\\b)"), # late_correction
	RegEx.create_from_string("\ue001.{0,18}\ue001.{0,8}(?:不用|别动|别管|不要|留着|不选|别碰|不动|免了|放着)|\ue001.{0,20}\ue001.{0,10}(?:leave (?:it|that)|can wait|stay(?:s)?|is fine|unchanged|alone)\\b"), # late_omit
	RegEx.create_from_string("^(?:\ue002[ ,]*)?(?:请|可|麻烦|那就|还是)?(?:不用[啦了咯吧哈]|不用再|不用麻烦|那就不用|别忙|先不弄|先放着|先搁着|不必|别做|不劳烦|我不想|打消|算了|就这样|到此为止|不用管|不要了|不想了|都别|什么也别|甭管|不需要|先不要|用不着|没必要|还是算了|你别管|先缓缓|先不做|先打住|保持原样|原样就好)|^(?:\ue002[, ]+)?(?:no[ ,.!]+(?:thanks?|leave|don't|stop|let|skip|not)|let's (?:skip|stop|cancel|drop|leave)|let (?:it|that) (?:go|rest|be)|don't bother|do not bother|keep (?:it|those|everything|that) as|i(?:'ve| have)? changed my mind|disregard|abort|cancel (?:it|this|that|the|both)|forget (?:it|about)|scratch that|never ?mind|no need|stop (?:now|there|it|please)|i'll (?:do it|handle|take care of|manage)|we(?:'re| are) (?:done|good))\\b"), # strong_no
	RegEx.create_from_string("撤销|取消|打住|别做了|停下|到此为止|别继续|放弃|算[啦了吧]|不弄了|别再|(?<![a-z])(?:halt|urgent stop|abort|quit|cancel(?: it)?|never ?mind|stop (?:now|everything)|changed my mind|forget it)\\b"), # real_stop
	RegEx.create_from_string("^(?:可否|请你|能不能|可不可以|麻烦|拜托|劳驾|帮[我忙]|求你)|(?<![a-z])(?:what i (?:want|need|would like) you to|it has to be|i(?:'d| would) go (?:with|for)|i could (?:use|go for)|i (?:want|need|choose|pick|prefer|would like)|let's (?:try|go with|do)|how about|can we|could we|could i get you to|would (?:you|ya)|can (?:you|ya)|could (?:you|ya)|if you (?:would|could|can|don't mind|please)|if (?:possible|there's time|that helps|you like|you've got time)|when you (?:get|have|can))\\b"), # polite_clause
	RegEx.create_from_string("(?:\ue000|\ue001).{0,30}(?:[ ,](?:before|while|when you|if you (?:would|can|could|please)|if (?:possible|there's time|that helps))\\b)|(?<![a-z])(?:when you \ue000|if you (?:would|could|please|can|don't mind))"), # timing
	RegEx.create_from_string("(?:^|[,.!])(?:\ue002[, ]*)?(?:请|请你|你|先|帮|给|把|将|麻烦|趁|快|快点|顺便|抽空|记得|现在|赶紧|试着|就|选|用|拿|来|做|处理|还是|替|轮到|让|去|给我)?(?:.{0,8}\ue001.{0,10})?\ue000|(?:先|替|请|给|把|让|去|就|选|来|处理|帮忙|麻烦|要|打算让你).{0,9}\ue000|^\ue001(?:就|吧|先|上|那|这)|(?:用在|就用|想要|我想|我要|我选|挑|推荐|试试|去找).{0,6}\ue001|(?:^|[,.!]) *(?:\ue002[, ]*)?(?:please |can you |could you |just |go ahead and |do |go |now |quickly |kindly |let's |then |maybe |let's just )?\ue000|^\ue001[,!. ]*(?:please|thanks|would be|all the way|for me|if |it is|this time|first|instead|i guess|works|will do)"), # direct_form
	RegEx.create_from_string("(?:[有没]有|知道|记得|请问|问问|怎么|为什么|是谁|哪[里儿]|什么|为啥|能告诉|想知道|能否告诉).{0,24}(?:\ue000|\ue001)|(?<![a-z])(?:why|how (?!about)|who|tell me|do you know|when did|when will|where (?!i|you)|did you|what (?!i (?:want|need|would like)))(?:.{0,36})(?:\ue001|\ue000)"), # information
	RegEx.create_from_string("(?:最|更|比较|挺|偏|稍|太)远|离.{0,8}远|远[一点些处]|(?<![a-z])(?:farthest|furthest|farther|further|more distant)\\b"), # distant_adjective
	RegEx.create_from_string("(?:最|更|比较|挺|偏|稍|太)近|离.{0,8}近|近[一点些处]|(?<![a-z])(?:nearest|closest|closer|nearer)\\b"), # close_adjective
	RegEx.create_from_string("俩都|全部一起|任选|都可以|你随意|都[给用帮]|随便哪|(?<![a-z])(?:both|either|one of the|either of|neither of|any of|or the|not sure which)\\b"), # ambiguous_quantity
	RegEx.create_from_string("^(?:\ue002[, ]*)?(?:请|把|就|先|给我|选|我要|我想|想用|用|挑|来|那个|那个在|最|靠|更)?(?:你|我|您|\ue002)?(?:最|的|手|偏|在|靠)?[左右](?:边|手|面|侧|的|方|头|那个|那一?[个件只台本]|$)|(?<![a-z])(?:the |on |your |my |to the |far |very |one |go |take |pick |choose |the one to (?:your|my) )?(?:left|right)(?:most|[ -]hand| side| one| please|[,!.?]|$)"), # cardinal_answer
	RegEx.create_from_string("你[做定选挑看]|这[些俩]|那[些俩]|哪[个件台只]|那一?[个把件处台只组套些]|这一?[个把件处台只组套些]|那个|这个|它|就[它这那]|这边|随便|任[意一]|哪[个台只]都|都行|其余|另[一外]|(?<![a-z])(?:that|this|the other|another|you decide|your call|i'll take|i'll go with|choose|i pick|i want|it(?: please)?$|either one|anything works|up to you)\\b"), # selection
	RegEx.create_from_string("谁知|这[句话]|[他说她]说|有[人些]说|他说|她说|说过|据说|说要|说别|说不|问我|问你|原话|刚才说|假如|如果|昨天|为什么|怎么|何时|[哪什]么|(?<![a-z])(?:if|suppose|said|says|heard|told|wrote|asked|quoting|repeat|yesterday|did|why|how|when|what|who|whether|example|word|phrase|mean[s]?)\\b"), # indirect
]


static func _topic(text: String) -> bool:
	return _patterns[37].search(text) != null


static func _policy(text: String, p_has_verb: bool, p_has_item: bool, p_many_verbs: bool, p_many_items: bool, p_offer: bool) -> String:
	var p_multi = (p_many_items or p_many_verbs)
	if ((_patterns[0].search(text) != null) or (_patterns[8].search(text) != null)):
		return "cancel:withdrawn"
	if ((_patterns[34].search(text) != null) or (_patterns[32].search(text) != null)):
		return "none:reported"
	var p_change = (p_multi and (_patterns[38].search(text) != null))
	if ((_patterns[33].search(text) != null) and (not p_change) and (not (_patterns[36].search(text) != null))):
		if ((_patterns[41].search(text) != null) and (not (_patterns[51].search(text) != null))):
			return "cancel:withdrawn"
		return "none:past"
	if ((_patterns[40].search(text) != null) and (not p_change) and (not (_patterns[10].search(text) != null)) and (not (_patterns[51].search(text) != null))):
		return "cancel:withdrawn"
	if ((_patterns[45].search(text) != null) and (not (_patterns[25].search(text) != null))):
		return "none:question"
	if (p_change and (not (_patterns[31].search(text) != null)) and (not (_patterns[11].search(text) != null)) and (not (_patterns[41].search(text) != null))):
		return "last"
	var p_polite = (_patterns[42].search(text) != null)
	var p_clause = (_patterns[44].search(text) != null)
	if ((_patterns[1].search(text) != null) and (not (_patterns[22].search(text) != null)) and (not (_patterns[43].search(text) != null)) and (not (p_polite and (not (_patterns[51].search(text) != null))))):
		if ((_patterns[6].search(text) != null) and (not (_patterns[51].search(text) != null)) and (not (_patterns[23].search(text) != null)) and (not p_multi)):
			return "cancel:withdrawn"
		return "none:reported"
	if (((_patterns[31].search(text) != null) and (not (_patterns[35].search(text) != null))) or (_patterns[30].search(text) != null)):
		return "cancel:withdrawn"
	if ((_patterns[29].search(text) != null) and ((not p_has_verb) or (not (_patterns[3].search(text) != null))) and (not (_patterns[6].search(text) != null))):
		return "none:background"
	if (_patterns[14].search(text) != null):
		if (p_has_verb or p_has_item or p_offer):
			return "clarify:undecided"
		return "none:conversation"
	if ((_patterns[2].search(text) != null) and ((_patterns[4].search(text) != null) or (not (_patterns[3].search(text) != null))) and (not (_patterns[25].search(text) != null)) and (not p_polite)):
		return "none:question"
	if ((_patterns[5].search(text) != null) and (not (_patterns[3].search(text) != null)) and (not p_polite) and (not p_clause)):
		return "none:observation"
	if p_many_items:
		if ((_patterns[39].search(text) != null) and (not (_patterns[10].search(text) != null))):
			return "first"
		if ((_patterns[13].search(text) != null) and (not (_patterns[12].search(text) != null))):
			return "clarify:multiple"
		var p_first = (_patterns[11].search(text) != null)
		var p_last = (_patterns[10].search(text) != null)
		if (p_first and p_last):
			return "clarify:conflicting"
		if p_first:
			return "first"
		if (p_last or (_patterns[9].search(text) != null)):
			return "last"
		if ((_patterns[6].search(text) != null) or (_patterns[7].search(text) != null)):
			return "cancel:withdrawn"
		return "clarify:multiple"
	if (p_has_item and (_patterns[12].search(text) != null) and (not p_many_verbs)):
		return "exclude"
	if (p_many_verbs and (_patterns[9].search(text) != null)):
		return "last"
	if (((_patterns[27].search(text) != null) or (_patterns[28].search(text) != null)) and (not (_patterns[6].search(text) != null)) and (not (_patterns[18].search(text) != null))):
		return "single"
	if (((_patterns[6].search(text) != null) or ((_patterns[7].search(text) != null) and (p_has_item or p_has_verb))) and (not (p_has_verb and p_has_item and (_patterns[35].search(text) != null) and (not (_patterns[41].search(text) != null))))):
		if ((_patterns[26].search(text) != null) and p_has_item and p_offer):
			return "single"
		return "cancel:withdrawn"
	if p_many_verbs:
		return "clarify:multiple"
	if ((not p_has_verb) and (not p_offer)):
		return "none:no_action"
	if ((not p_has_verb) and (not p_has_item) and (not ((_patterns[17].search(text) != null) or (_patterns[18].search(text) != null) or (_patterns[15].search(text) != null) or (_patterns[16].search(text) != null) or (_patterns[21].search(text) != null)))):
		if ((_patterns[50].search(text) != null) or (_patterns[13].search(text) != null)):
			return "clarify:no_target"
		return "none:conversation"
	if ((not p_has_item) and (not p_has_verb) and ((_patterns[15].search(text) != null) or (_patterns[16].search(text) != null)) and (not (_patterns[49].search(text) != null))):
		return "none:background"
	if ((_patterns[13].search(text) != null) and (not (_patterns[24].search(text) != null)) and (((not p_clause) and (not p_polite)) or (_patterns[48].search(text) != null))):
		return "clarify:multiple"
	return "single"


static func _axis(text: String) -> String:
	if ((_patterns[27].search(text) != null) and (not (_patterns[18].search(text) != null))):
		return "player_near"
	if ((_patterns[28].search(text) != null) and (not (_patterns[18].search(text) != null))):
		return "actor_near"
	var p_left = (_patterns[15].search(text) != null)
	var p_right = (_patterns[16].search(text) != null)
	var p_near = (_patterns[17].search(text) != null)
	var p_far = (_patterns[18].search(text) != null)
	var p_sight = (_patterns[21].search(text) != null)
	if (p_near and p_far):
		if ((_patterns[46].search(text) != null) and (not (_patterns[47].search(text) != null))):
			p_near = (not p_far)
		if ((_patterns[47].search(text) != null) and (not (_patterns[46].search(text) != null))):
			p_far = (not p_near)
	if ((p_left and p_right) or (p_near and p_far) or (p_sight and (p_left or p_right or p_near or p_far))):
		return "conflict"
	if p_left:
		return "left"
	if p_right:
		return "right"
	if p_sight:
		return "gaze"
	if (p_near or p_far):
		var p_player = (_patterns[19].search(text) != null)
		var p_actor = (_patterns[20].search(text) != null)
		if (p_player and p_actor):
			return "conflict"
		if p_player:
			if p_far:
				return "player_far"
			return "player_near"
		if p_far:
			return "actor_far"
		return "actor_near"
	return "name"
# END command_grammar.py


# An unambiguous stand-alone stop needs no alias lookup or object scan.
static func _withdrawn(input: String) -> bool:
	return input.length() <= 64 and Rules.plain(input, 64) and not _reserved(input) and \
			_patterns[0].search(_normalize(input)) != null


static func _reserved(value: String) -> bool:
	return VERB in value or NOUN in value or ADDRESS in value


static func _normalize(value: String) -> String:
	var line := value.strip_edges().to_lower()
	if line.is_empty():
		return line
	if not line.is_valid_ascii_identifier() and _fold.search(line) != null:
		line = line.replace("’", "'").replace("‘", "'").replace("，", ",").replace("、", ",")
		line = line.replace("。", ".").replace("！", "!").replace("？", "?").replace("　", " ")
		line = line.replace("；", ";").replace("：", ":")
		while "  " in line:
			line = line.replace("  ", " ")
	return line


static func _alias_valid(value: Variant) -> bool:
	return Rules.plain(value, 64) and not _reserved(value) and value.strip_edges() == value


## Configure once per vocabulary. No alias is interpreted as a pattern.
func configure(verbs: Dictionary, addresses: Array = []) -> bool:
	_vocabulary = []
	_actions = {}
	if verbs.is_empty() or verbs.size() > 128 or addresses.size() > 16:
		return false
	var terms := []
	for action in verbs:
		if not Rules.valid_id(action, 64) or not verbs[action] is Array:
			return false
		if verbs[action].is_empty() or verbs[action].size() > 32:
			return false
		for alias in verbs[action]:
			if not _alias_valid(alias):
				return false
			terms.append([_normalize(alias), VERB, action])
	for alias in addresses:
		if not _alias_valid(alias):
			return false
		terms.append([_normalize(alias), ADDRESS, ""])
	_vocabulary = terms
	for action in verbs:
		_actions[action] = true
	return true


static func _word(c: int) -> bool:
	return (c >= 97 and c <= 122) or (c >= 48 and c <= 57) or c == 95


static func _mark(text: String, hits: Dictionary, alias: String, kind: String, key: String) -> void:
	var pos := text.find(alias)
	while pos >= 0:
		var end := pos + alias.length()
		if (pos == 0 or not _word(text.unicode_at(pos - 1)) or not _word(text.unicode_at(pos))) and \
				(end == text.length() or not _word(text.unicode_at(end - 1)) or not _word(text.unicode_at(end))):
			if not hits.has(pos) or hits[pos].width < alias.length():
				hits[pos] = {"kind": kind, "width": alias.length(), "ids": {}}
			var slot: Dictionary = hits[pos]
			if slot.width == alias.length():
				if slot.kind != kind:
					slot.kind = ""
				slot.ids[key] = true
		pos = text.find(alias, pos + 1)


# Most aliases in a large scene never occur in a single utterance.
# Search them in native code before allocating any normalized text.
static func _noun(text: String, hits: Dictionary, value: String, id: String) -> void:
	if text.findn(value) >= 0 or value.begins_with(" ") or value.ends_with(" ") or _fold.search(value) != null:
		_mark(text, hits, _normalize(value), NOUN, id)


static func _end(route: String, reason: String) -> Dictionary:
	return {"route": route, "verb": "", "target": "", "reason": reason}


## A missing spatial measurement abstains. It never changes the reference frame.
func resolve(input: String, frame: Dictionary, offered_verb: String = "") -> Dictionary:
	if not Rules.valid_id(frame.get("actor"), 64) or not frame.get("revision") is int or frame.revision < 0:
		return _end("none", "invalid")
	if not frame.get("items") is Array or frame.items.size() > 128:
		return _end("none", "invalid")
	var seen := {}
	for item in frame.items:
		if not Ledger._valid(item) or seen.has(item.id):
			return _end("none", "invalid")
		seen[item.id] = true
		for key in ["player_distance", "horizontal"]:
			if item.has(key):
				var v: Variant = item[key]
				if not (v is float or v is int) or not is_finite(v) or (key == "player_distance" and v < 0):
					return _end("none", "invalid")
	return _read(input, frame.items, offered_verb)


# LiveCommands has already validated the same items before entering here.
func _read(input: String, items: Array, offered_verb: String) -> Dictionary:
	if _actions.is_empty() or not Rules.plain(input, 256) or _reserved(input) or \
			(offered_verb != "" and not _actions.has(offered_verb)):
		return _end("none", "invalid")
	if _withdrawn(input):
		return _end("cancel", "withdrawn")
	var text := _normalize(input)
	var hits := {}
	for term: Array in _vocabulary:
		_mark(text, hits, term[0], term[1], term[2])
	for item: Dictionary in items:
		_noun(text, hits, item.label, item.id)
		for alias: String in item.names:
			_noun(text, hits, alias, item.id)
	var verbs := []
	var names := []
	var parts := PackedStringArray()
	var head := 0
	var offsets := hits.keys()
	offsets.sort()
	for pos: int in offsets:
		if pos < head:
			continue
		var slot: Dictionary = hits[pos]
		if slot.kind == "":
			return _end("clarify", "alias_collision")
		if slot.kind == VERB:
			if verbs.is_empty() or verbs[-1].ids != slot.ids:
				verbs.append(slot)
		if slot.kind == NOUN and (names.is_empty() or names[-1].ids != slot.ids):
			names.append(slot)
		parts.append(text.substr(head, pos - head))
		parts.append(slot.kind)
		head = pos + slot.width
	parts.append(text.substr(head))
	var line := "".join(parts)
	if names.size() >= 2 and names.size() <= 3 and names[0].ids.size() > 1 and _topic(line):
		var group: Dictionary = names[0].ids
		var related := true
		for i in range(1, names.size()):
			if names[i].ids.size() >= group.size() or not group.has_all(names[i].ids.keys()):
				related = false
		if related:
			names.pop_front()
	var pick := _policy(line, verbs.size() > 0, names.size() > 0, verbs.size() > 1, names.size() > 1, offered_verb != "")
	if ":" in pick:
		return _end(pick.get_slice(":", 0), pick.get_slice(":", 1))
	var axis := _axis(line)
	if axis == "conflict" or verbs.size() > 2 or names.size() > 2:
		return _end("clarify", "conflicting")
	var last := pick == "last"
	var exclude := pick == "exclude"
	var verb := offered_verb
	if not verbs.is_empty():
		var op: Dictionary = verbs[-1 if last else 0]
		if op.ids.size() != 1:
			return _end("clarify", "verb_collision")
		verb = op.ids.keys()[0]
	if verb == "":
		return _end("none", "no_action")
	var noun: Dictionary = {} if names.is_empty() else names[-1 if last else 0]
	if noun.is_empty() and axis == "name":
		return _end("clarify", "no_target")
	var target := ""
	var best := INF
	var second := INF
	for item: Dictionary in items:
		if not noun.is_empty() and noun.ids.has(item.id) == exclude:
			continue
		if verb not in item.verbs:
			continue
		var cost := 0.0
		match axis:
			"left", "right":
				if not item.has("horizontal"):
					return _end("clarify", "missing_axis")
				cost = -item.horizontal if axis == "right" else item.horizontal
			"player_near", "player_far":
				if not item.has("player_distance"):
					return _end("clarify", "missing_axis")
				cost = -item.player_distance if axis == "player_far" else item.player_distance
			"actor_near", "actor_far":
				cost = -item.distance if axis == "actor_far" else item.distance
			"gaze":
				cost = -item.alignment
		if cost < best:
			second = best
			best = cost
			target = item.id
		elif cost < second:
			second = cost
	if target.is_empty():
		return _end("clarify", "unavailable")
	if second - best <= 0.001 or (axis == "gaze" and best > -0.9):
		return _end("clarify", "ambiguous")
	return {"route": "preview", "verb": verb, "target": target, "reason": "exclude" if exclude else axis}
