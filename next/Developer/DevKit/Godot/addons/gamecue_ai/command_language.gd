extends RefCounted
## Literal commands over a host's permitted observations. This reader returns
## suggestions only. Use LiveCommands for revocable preview and confirmation.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
static var _spaces := RegEx.create_from_string("[" + Rules.SEPARATOR_SPACES + "]")
static var _fold := RegEx.create_from_string("[’‘，、。！？；：" + Rules.SEPARATOR_SPACES + "]|  ")
const VERB := "\ue000"
const NOUN := "\ue001"
const ADDRESS := "\ue002"
var _vocabulary: Array = []
var _actions: Dictionary = {}
var _strict_reference := false


# BEGIN command_grammar.py
static var _patterns := [
	[ # halt
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:please|hey)[, ]+)?(?:(?=[acfhnpsuw不住停先别取打撤等算都])(?:(?:(?=[a-z])(?:stop|stop it|cancel|abort|hold on|never mind|nevermind|pause|halt|freeze|wait|stop now|undo|cancel that|forget it|no thanks|hold it|nope|not now|nvm))|(?:(?=[一-鿿])(?:停|停止|停一下|停下|停手|取消|撤回|撤销|等会|等等|等一下|算了|不要了|不必了|不用了|先别|算啦|住手|打住|别动|别碰|先别动|都别动|先停))))[ ,.!]*(?:(?=[p了吧啊啦])(?:please|吧|啦|了|啊))?[ ,.!]*\\Z"),
	],
	[ # report
		RegEx.create_from_string("(?<![a-z])(?:(?=[abcehijklmnopqrstuwy])(?:(?:(?=[a-z])(?:if|unless|suppose|supposing|imagine|hypothetical(?:ly)?|in case|would happen|pretend|remember|recall|probably|used to|once upon|last (?:time|night|week)|yesterday|earlier|before|ago|tomorrow|tonight|later|eventually|someday|next (?:time|week)|after(?! all)|when(?! you (?:get a|have a|can))|once we|as soon as|in a (?:minute|while)|said|says?|asked|asking|told|shouted|yelled|wrote|written|heard|saw|reckons?|requested|suggests?|suggested|quote|repeat|read(?:s)?|example|tutorial|command|instructions?|orders|word(?:s|ing)?|phrase|line|means(?! to)|text|joking|kidding|story))|(?:he|she|they|) (?:(?=[cdhimsw])(?:will|wants?|can|could|should|might|would|had|did|is|was))|(?:(?=[a-z])(?:i (?:(?=[cdgmstuw])(?:did|was|might|could|should|usually|think(?! i(?:'ll| will) (?:go|take|pick|choose))|wonder|guess|will(?! take| choose| go with)))|i'll(?! (?:take|choose|go (?:with|for)))|you (?:were|had|did|used to)|we (?:(?=[cdhmsuw])(?:can|could|should|might|will|would|had|did|used))))))\\b"),
		RegEx.create_from_string("(?:^| )'[^']{1,120}'(?:$|[ ,.!?])"),
		RegEx.create_from_string("(?:(?=[他别同她它旁有队])(?:他|她|它|有人|别人|他们|旁人||队长|队友|同伴|同桌)).{0,6}(?:(?=[叫喊建想提老要让说负问])(?:说|问|要我|让我|想让我|想|叫我|喊|提到|老是|建议|要求|负责))|我说的"),
		RegEx.create_from_string("刚才.{0,9}(?:(?=[叫喊让说问])(?:说|问|喊|让|叫))|如果|还没到|上周|指令"),
		RegEx.create_from_string("[\"“”‘’「」『』]|写着|听见"),
		RegEx.create_from_string("(?:(?=[一-鿿])(?:等.{1,10}再|一会[儿再]|明天|以后|上次|待会|假如|有人在|测试一下|我还以为|有人说|人家说|开玩笑|照着念|我说过|我在想|负责|回头再|之后再|过一阵|假设|万一|倘若|比方|譬如|比如|据说|据称|听到|早先|曾经|写了|台词|复述|口令|命令|举例|模仿|转述|这句|这话|能说|等到|后天|稍后|过会|晚点))"),
		RegEx.create_from_string("要是|上回|昨天|之前|昨晚|记得|听说|下次"),
	],
	[ # inquiry
		RegEx.create_from_string("(?<![a-z])(?:(?=[acdefhistw])(?:who|whose|what|which|where|why|how|whether|did|does|do i|do we|is (?:(?=[it])(?:it|that|the|this|there||))|are (?:we|they|there)|has|have you|was|were|can (?:i|we)|could (?:i|we)|should (?:i|we)|will (?:it|there|the|)|would (?:it|that)|tell me|explain|translate|do you (?:know|think|remember)|worth|already|finished))\\b"),
		RegEx.create_from_string("(?:|).{0,6}(?:(?=[了代会声多好完很步没真行过需])(?:了吗|过吗|过没|了没|完没|了吧|好了吗|好没|没有|行不通|会怎样|需[要不]|多久|多少|代价|步骤|声音|真好|很漂亮))|有没有"),
		RegEx.create_from_string("哪[个里儿些家种]|知道|为啥|哪边"),
		RegEx.create_from_string("几[点时个]|怎么|啥"),
		RegEx.create_from_string("会不会.{0,10}(?:(?=[不出变响坏有])(?:出|有|不|坏|响|变))|请问.{0,16}有人|意思|能不能告诉|干吗要|问一下|哪一|怎样|如何|哪里|问问|听懂|解释|翻译"),
		RegEx.create_from_string("[吗么]来着|\ue000过.{0,12}没"),
		RegEx.create_from_string("是[谁否]|谁|什么|为什么"),
	],
	[ # polite
		RegEx.create_from_string("(?<![a-z])(?:(?=[cdfgipw])(?:could i get you to|can i get you to|would you mind|would you please|could you|can you|will you|please|could we have you|i need you to|i want you to|do me a favor|go ahead|for me|i(?:'d| would) like|i(?:'ll| will) (?:go with|take|choose)))\\b"),
		RegEx.create_from_string("(?:(?=[一劳可吧呗好就帮我拜方来给能行要试请需麻])(?:能不能|可以|能|方便|麻烦|帮|请|拜托|劳驾|行[吗不]|好[吗不]|给我|来一下|一下|试试|试一下|吧|呗|需要你|要你|就[选要用它]|我[要选])).{0,56}(?:|)"),
		RegEx.create_from_string("(?:|).{0,42}(?:(?=[一可吧呗好成行])(?:可以[吗么不]|行[吗么不]|好吗|成吗|一下|吧|呗))"),
	],
	[ # no_request
		RegEx.create_from_string("(?<![a-z])(?:(?=[adehikstwy])(?:why|who|how|what|where|which|when|did|does|have you|shall i|should i|tell me|explain|thought|wonder|knows?|do you (?:know|think|remember)|already|yesterday|actually happened|the fact that|is (?:it|there)|i also|i just|i (?:always|often)|i have|i've))\\b"),
		RegEx.create_from_string("刚[刚才]"),
		RegEx.create_from_string("哪[个一]|哪儿|知道|为啥"),
		RegEx.create_from_string("怎么|啥"),
		RegEx.create_from_string("好像|有没有|请问.{0,16}有人|了啊|我去|我自己\ue000|告诉我|完成了|结束了|我来\ue000|哪里|多久|哪种|几时|解释|之后|经常|总是|了呀|没法|总算"),
		RegEx.create_from_string("已经|什么|为什么|我已经|多少|过了"),
		RegEx.create_from_string("谁|意思|以前|我在"),
	],
	[ # descriptive
		RegEx.create_from_string("(?<![a-z])(?:(?=[abfgiklmorstuw])(?:the (?:first |last |second )? of|(?:(?=[abfgklmos])(?:own|kept|owns|bought|sold|found|saw|lost|broke|gave|admire|missing))|looks?|seems?|smells?|sounds?(?! (?:(?=[fgop])(?:good|great|fine|okay|perfect)))|feels?|reminds?|belongs?|used to be|was|were|is my|is so|is a|is the|isn't|aren't|my favou?rite|too bad|love|like the (?:way|look|sound)))\\b"),
		RegEx.create_from_string("(?:|).{0,10}(?:(?=[不了令价像在太好很感挺有真让跟颜])(?:在(?:(?=[外屋旁这里隔])(?:隔壁|旁边的|屋里|外面|这里吗|里面))|颜色|颜色真|很[好漂亮像大难]|[像挺真太真好][好漂亮贵远近有大]|令人|感觉|价钱|有点|好看|不赖|让我想|跟.{0,6}一样|了呢))"),
		RegEx.create_from_string("喜欢.{0,10}\ue001|讨厌.{0,10}\ue001"),
	],
	[ # stop
		RegEx.create_from_string("(?<![a-z])(?:(?=[abcdfhilmnoprstuw])(?:stop|cancel|abort|freeze|pause|halt|undo|withdraw|retract|disregard|stand down|pull back|back off|back out|forget (?:(?=[ait])(?:it|that|this|about it|the whole))|call (?:that|it|this) off|call off|scratch (?:it|that|this)|never ?mind|nvm|nope|no thanks|no thank you|nah|neither|nothing|changed my mind|on hold|hold (?:(?=[eiotu])(?:on|up|off|it|that|everything))|wait(?: a (?:sec|second|moment))?|drop (?:it|that|this|the whole thing)|let it be|hands off|leave it be|forget the whole thing|cancel my|skip(?: it| that| this)?|leave (?:(?=[eit])(?:it|that|them|those|everything))|as (?:it is|is|you were)|take (?:it|that|this) back|no need|myself|not (?:now|yet|anymore|today)|off the list|i'm good|i'm fine|not interested|cut it out|false alarm|stay put))\\b"),
		RegEx.create_from_string("等[等下会一]"),
		RegEx.create_from_string("算[了啦咯吧]|不算数?"),
		RegEx.create_from_string("(?:^|[ ,.!])停(?:$|[ ,.!])|(?:(?=[一-鿿])(?:停[一下下来手住止着了吧]|暂时不|还是别|别动|别干|保持现状|先打住|不继续|不做了|别继续|缓一缓|没必要|不要了|不干了|不需要|不麻烦|不要再|回去吧|回来吧|不作数|当没说|我来吧|先这样|先搁|撤了|撤单|搁置|先缓|不办|作罢|先撤|收回|反悔|稍等|打断|中止|终止|放弃|别管|别弄|别做|别去|别忙|别急|住手|缓缓|不必|不弄|不搞|不玩|不选))"),
		RegEx.create_from_string("取消|先不|取消掉|原样"),
		RegEx.create_from_string("改主意|打住|撤回|撤销|都别|都不"),
		RegEx.create_from_string("先放[一下]|我[自一]己来|当我没|不用了|撤掉|先放放|先放着|作废|别碰"),
	],
	[ # negative
		RegEx.create_from_string("(?<![a-z])(?:(?=[acdeilnrsw])(?:no|not|never|don't|dont|do not|won't|can't|cannot|wouldn't|shouldn't|anything but|except|leave|without|avoid|rather than|instead of))\\b"),
		RegEx.create_from_string("别|先别"),
		RegEx.create_from_string("不用"),
		RegEx.create_from_string("(?<!能)不能|不需要|不可以|千万别|不准|不必|不许|不想|别再|莫要|还不|别再|勿"),
		RegEx.create_from_string("不\ue000"),
		RegEx.create_from_string("免了|不要"),
	],
	[ # revoke
		RegEx.create_from_string("^(?:please )?(?:(?=[acdfinrsuw])(?:cancel|forget|never mind|ignore|abort|stop|disregard|retract|scratch|drop|undo|withdraw)) (?:my |that |the |this )?(?:last |previous |earlier |old )?(?:(?=[ciortw])(?:request|command|instruction|words|order|thing|what i (?:just )?said))"),
		RegEx.create_from_string("^(?:(?=[cilouy不刚别等])(?:(?:(?=[一-鿿])(?:别当真|别往下|等一等.{0,8}(?:别|先不)|刚才.{0,8}(?:(?=[作别取当撤无])(?:无效|作废|别理|取消|撤回|撤了|当我没|当没说))|(?:不|别)要?执行))|(?:(?=[a-z])(?:(?:you know what[, .]*|on second thought[, .]*)(?:(?=[cdfhlns])(?:forget|leave|stop|hold on|drop|never ?mind|cancel))|undo what i|i take (?:it|that) back|let's not|cancel my last))))"),
		RegEx.create_from_string("^(?:(?=[作停先别取忘忽打撤收算])(?:撤[回销]|取消|撤掉|作废|打住|停手|停下|别再|别执行|忘了|收回|别理|忽略|算了|先别)).{0,18}(?:(?=[上刚前口命我指请])(?:刚才|前面|上一个|命令|口令|指令|请求|我说))"),
	],
	[ # repair
		RegEx.create_from_string("(?:|).{0,32}(?<![a-z])(?:(?=[abchimnorstw])(?:no[, ]|nope|wait|i (?:meant|mean)|sorry|make (?:it|that)|actually|hold on|on second thought|change (?:that|it|of)|switch (?:that|it|to)|rather go|correction|cancel that|scratch (?:it|that)|wrong one|i take that back|but (?:do|please|go)|i[' ]d rather|or rather|then again|i changed my mind))\\b.{0,32}(?:|)"),
		RegEx.create_from_string("(?:|).{0,26}(?:(?=[ ,不其应我才换改等算说还重错，])(?:(?:(?=[一-鿿])(?:不对|错了|说错|改成|换成|改为|改要|改选|改用|重新|换[个一下]|其实|还[是得]|等等|算了[ ,]|应该是|我[是想]说|我要的是|我说的是|我的意思|不[, .]))|[, ]不[, .]|[，,]要|[, ]是|[, ]就|才对|不如|[ ,]选|[ ,]换|[ ,]改)).{0,28}(?:|)"),
		RegEx.create_from_string(".{0,36}.{0,12}(?:(?=[ir好才])(?:才对|好了|instead\\b|rather\\b|is what i meant))"),
	],
	[ # prefer_last
		RegEx.create_from_string("(?<![a-z])(?:(?=[adefilnrs])(?:not|don't|dont|do not|skip|anything but|except|instead of|rather than|forget|avoid|leave|ignore|no))\\b.{0,26}.{0,28}"),
		RegEx.create_from_string("(?:(?=[不先别忽排放跳除])(?:不是|别[用选拿要]?|不选|不要|排除|不用|不[要是]|除了?|先不|不用管|放过|跳过|忽略)).{0,12}.{0,25}"),
		RegEx.create_from_string(".{0,10}(?:(?=[不先免别算错])(?:算了|不要|别动|不对|不用|错了|免了|先放|先不|不行)).{0,18}"),
	],
	[ # prefer_first
		RegEx.create_from_string(".{0,28}(?<![a-z])(?:(?=[abdefilnrs])(?:not|don't|dont|do not|skip|except|instead of|rather than|forget|avoid|leave|ignore|but not|anything but))\\b.{0,30}"),
		RegEx.create_from_string(".{0,18}(?:(?=[不别忽排放而除])(?:不是|而非|别[用选拿要]?|不要|不用|不[是选]|排除|除了?|放过|忽略|不包括)).{0,14}"),
	],
	[ # exclude
		RegEx.create_from_string("(?:(?=[不别排除])(?:不是|排除|除了|不要选|别选|不选|不要用|别用|不[是要])).{0,10}.{0,22}(?:(?=[其另换那随])(?:另|那|其[余他]|换|其他|随便))"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[aenot])(?:anything but|except|other than|excluding|not (?:the )?.{0,12}(?:the )?other|(?:the )?other.{0,18}not (?:the )?))"),
		RegEx.create_from_string("(?:(?=[另换来用要选])(?:换|另|选|来|要|用)).{0,14}(?:不是|非|排除)"),
		RegEx.create_from_string("除了?\ue001(?:以外|之外|外)"),
	],
	[ # many
		RegEx.create_from_string("(?<![a-z])(?:(?=[abeoprsw])(?:or|both|either|any|each|whichever|whatever|all|every|everything|anything|something|some|random|other one|one of (?:them|these|those)|pick one|anyone))\\b"),
		RegEx.create_from_string("还是.{0,6}[呢?]"),
		RegEx.create_from_string("两[个只件台边]|都\ue000"),
		RegEx.create_from_string("(?<![我咱你他她它们])俩|随[便意]|或者|都行|随你|任意|全部|统统|分别|挨个"),
		RegEx.create_from_string("每一?[个只件台]|二选一|一起"),
	],
	[ # uncertain
		RegEx.create_from_string("(?<![a-z])(?:(?=[cdhimnpu])(?:not sure|can't decide|haven't decided|i don't know|dunno|maybe|perhaps|possibly|not certain|not decided|unsure))\\b"),
		RegEx.create_from_string("没想好|我不知[道得]选|纠结|我也不知道|还没决定|不确定|说不定|弄不清|没搞清|选不出|也许"),
	],
	[ # left
		RegEx.create_from_string("(?<![a-z])(?:left(?:most| hand| side)?|furthest left|far left)\\b"),
		RegEx.create_from_string("左[边側侧面手方端首起]|左[头前后]|最左|靠左|左的"),
		RegEx.create_from_string("偏左"),
	],
	[ # right
		RegEx.create_from_string("(?<![a-z])(?<!all )(?<!you're )(?<!that's )(?<!quite )(?<!, )(?:right(?:most| hand| side)?(?! (?:(?=[abhinotu])(?:now|away|here|there|out|back|next|by|beside|in|over|under|at)))|far right)\\b"),
		RegEx.create_from_string("右[边側侧面手方端首起]|右[头前后]|最右|靠右|右的"),
		RegEx.create_from_string("偏右"),
	],
	[ # close
		RegEx.create_from_string("(?<![a-z])(?:(?=[abcelmnorty])(?:nearest|nearer|near|close(?:r|st)?|nearby|next to|beside|right by|by (?:me|you|)|(?:your|my) (?:end|side|feet|hand)|at hand|easiest|least (?:walking|steps|effort)|this side|over here|by (?:my|your)))\\b"),
		RegEx.create_from_string("这[边头侧]"),
		RegEx.create_from_string("手[边旁头]|手边|顺手"),
		RegEx.create_from_string("近|跟前"),
		RegEx.create_from_string("身[边旁前]|边上"),
		RegEx.create_from_string("你那[边头侧]|旁[边側侧]|眼前|不用走|靠着|紧挨|脚边"),
		RegEx.create_from_string("挨[着我你]|最靠"),
	],
	[ # far
		RegEx.create_from_string("(?<![a-z])(?:(?=[flmo])(?:far(?:ther|thest)?|furthest|further|most distant|more distant|other end|longest walk))\\b"),
		RegEx.create_from_string("远"),
		RegEx.create_from_string("那头尽头"),
	],
	[ # player
		RegEx.create_from_string("(?<![a-z])(?:(?=[bcfmnotw])(?:to me|from me|by me|near me|nearest me|closer me|beside me|on me|my (?:(?=[efhlprs])(?:side|end|feet|spot|position|hand|left|right))|where i|this side|over here|(?:(?=[bfnt])(?:to|from|near|by|next to|beside)) (?:the )?player))\\b"),
		RegEx.create_from_string("我(?:的)?(?:(?=[右头左手旁的眼站脚跟身近这远面])(?:身|旁|面前|手|跟前|脚|这里|这儿|头|这|左|右|近|远|眼前|的位置|站))|这[边头侧]"),
		RegEx.create_from_string("(?:(?=[从到向在对就挨接比离绕落贴距跟近远邻靠])(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在))我"),
		RegEx.create_from_string("(?:离|距).?玩家"),
	],
	[ # actor
		RegEx.create_from_string("(?<![a-z])(?:(?=[bcfmnot])(?:to|from|by|near|nearest|beside|closest|for|on|me and)) (?:you\\b|)"),
		RegEx.create_from_string("(?:你|您|)(?:的)?(?:(?=[右左手旁的眼站脚跟身近远那面])(?:身|旁|面前|手|跟前|脚|那里|那儿|那|左|右|近|远|眼前|的位置|站))"),
		RegEx.create_from_string("(?:(?=[从到向在对就挨接比离绕落贴距跟近远邻靠])(?:离|靠|挨|贴|距|从|在|对|比|跟|就|接近|就近|邻|近|到|向|绕|远离|落在))(?:你|您|)"),
		RegEx.create_from_string("(?<![a-z])(?:your (?:(?=[efhlprs])(?:side|end|feet|spot|position|hand|left|right))|where you|'s (?:side|end|feet|position))\\b"),
	],
	[ # looking
		RegEx.create_from_string("(?<![a-z])(?:under|in|on|at) (?:the |your |my )?(?:(?=[crs])(?:crosshair|sights|reticle|cursor|centre of the screen))"),
		RegEx.create_from_string("(?:(?=[a-z])(?:(?:(?=[iwy])(?:i am|i'm|you're|you are|we're|i'm currently|you're currently)) (?:looking|aiming|pointing|staring) at\\b|(?<![a-z])i(?:'m| am) (?:looking|staring|pointing) at\\b))"),
		RegEx.create_from_string("我(?:正|在|正[在盯])?(?:看着|盯着|对着|指着)"),
		RegEx.create_from_string("(?:(?=[一-鿿])(?:(?:(?=[你在对就我指正瞄那])(?:你|我|就|在|那个|正|[瞄指]着|对着)).{0,4}(?:(?=[准对正盯看瞄视])(?:准星[里中内上]|正对着|对准的|瞄准的|瞄着的|视线中|盯着的|看着的))|我视线))"),
	],
	[ # polite_when
		RegEx.create_from_string("^when you (?:get a chance|have a moment|can)[, ]+(?:\ue002[, ]*)?(?:please )?\ue000"),
	],
	[ # history
		RegEx.create_from_string("刚[刚才]"),
		RegEx.create_from_string("last time"),
		RegEx.create_from_string("昨[天晚]|我记得"),
		RegEx.create_from_string("used to"),
		RegEx.create_from_string("上回|以前"),
		RegEx.create_from_string("之前|上次"),
		RegEx.create_from_string("once upon|曾经"),
	],
	[ # whichever_near
		RegEx.create_from_string("(?:whichever|which one).{0,30}(?:(?=[cflnr])(?:nearest|closest|furthest|farthest|leftmost|rightmost))"),
		RegEx.create_from_string("哪.{0,8}最[近远]"),
		RegEx.create_from_string("最[近远].{0,10}就哪"),
	],
	[ # relative_query
		RegEx.create_from_string("(?:to|from|near|by) where (?:you|i)(?:(?=[ '])(?:'re|'m| are| am| stand))"),
		RegEx.create_from_string("哪.{0,10}最[近远].{0,8}就.{0,5}哪"),
		RegEx.create_from_string("when you get a chance"),
		RegEx.create_from_string("(?:[你我]|\ue002)离哪.{0,9}最[近远].{0,8}就哪"),
	],
	[ # resume
		RegEx.create_from_string("(?:算[了啦]|免了|不要了|不用了)[, .]*(?:(?=[先就拿挑换改来要还选])(?:就|还是|改|选|挑|要|来|换|先|拿)).{0,6}"),
	],
	[ # near_me_not_you
		RegEx.create_from_string("不.{0,7}你.{0,7}近.{0,10}我.{0,4}近"),
		RegEx.create_from_string("(?:(?=[a-z])(?:not .{0,15}(?:by|near|to) you.{0,24}(?:by|near|to) me|(?:to|by|near|beside) me[, ]+not (?:to |by )?you))"),
	],
	[ # near_you_not_me
		RegEx.create_from_string("不.{0,7}我.{0,7}近.{0,10}你.{0,4}近"),
		RegEx.create_from_string("(?:(?=[a-z])(?:not .{0,15}(?:by|near|to) me.{0,24}(?:by|near|to) you|(?:to|by|near|beside) you[, ]+not (?:to |by )?me))"),
	],
	[ # background
		RegEx.create_from_string("(?<![a-z])(?:(?=[fhiklmortuwy])(?:that's right|that is right|right about|right answer|right thing|is (?:(?=[befhmty])(?:heavy|broken|empty|full|here|there|mine|yours))|used|took|yesterday|was|were|months? ago|last year|went|failed|has been|keeps|old one is))\\b"),
		RegEx.create_from_string("^(?:(?=[histw])(?:i|we|they|he|she)) (?:(?=[bgklmprst])(?:met|put|bought|remember|left|saw|got|think(?! i(?:'ll| will))|know))"),
		RegEx.create_from_string("还?在(?:这个|那个)?(?:(?=[外旁这那里])(?:旁边|那边|这边|外面|里面))[啊呀呢吧吗]?"),
		RegEx.create_from_string("看[见到].{0,10}(?:\ue000|\ue001)"),
		RegEx.create_from_string("附近有"),
	],
	[ # bare_no
		RegEx.create_from_string("^(?:(?=[dln不别算])(?:(?:(?=[a-z])(?:no|don't|do not|not that|don't (?:touch|do) (?:that|it)(?: after all)?|let's not|not either))|(?:(?=[一-鿿])(?:不|不了|不行|不要|别|不用|算啦|不必))))[ ,.!]*$"),
	],
	[ # terminal
		RegEx.create_from_string("(?:|).{0,64}(?:(?=[cdfhlnsw不作停别取就当撤算还])(?:(?:(?=[一-鿿])(?:算了|停下|停手|停一下|撤回|取消|别动|别弄|不做了|作废|别[再去]|不用了|还是别|就这样|不要了|当我没说))|(?<![a-z])(?:(?=[cdfhlnsw])(?:stop|wait|cancel|forget it|no thanks|never ?mind|hold on|scratch that|drop it|don't do it|not now|stand down|changed my mind|leave it))))(?:[ ,.!]*(?:(?=[fpt了吧啊谢])(?:please|thanks|for now|谢谢|了|吧|啊)))?[ ,.!]*$"),
		RegEx.create_from_string("(?:别|不用|不要).{0,14}\ue001.{0,10}(?:别|不用|不要).{0,14}\ue001"),
		RegEx.create_from_string("(?:don't|do not|never).{0,24}\ue001.{0,20}(?:don't|do not|never).{0,24}\ue001"),
	],
	[ # remote_clause
		RegEx.create_from_string("(?<![a-z])(?:(?=[bilnopstuwy])(?:what if|unless|if(?! (?:(?:(?=[a-z])(?:there's time|you (?:(?=[cdpw])(?:could|would|can|please|don't mind))|that helps|possible))))|suppose|imagine|tomorrow|next time|yesterday|last week|later on|next week|once we|when (?:(?=[histw])(?:he|she|we|i|the))|you said|they said|they told|i heard|i remember|i'd never|wonder whether|pretend|story about|before i said|if i said|they think))\\b"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[ahimstw])(?:someone|he|she|they|a friend|my friend||we|i)) (?:(?=[amorstw])(?:told|asked|reported|ordered|said to|shouted|suggested|wants me|mentioned|tells|asks|wrote|saw))"),
		RegEx.create_from_string("^.{0,12}(?:(?=[万下以倘假刚前只如当明昨晚来稍等要])(?:要是|只要|假[若使]|倘若|如果|万一|当.+?时|等.{1,8}(?:再|后)|明天|下次|以后|来年|稍后|晚点|刚刚听|昨天|前[天年]|下回))"),
		RegEx.create_from_string("[他她它](?:(?=[叫喊想要让说问])(?:让|说|要我|叫|喊|问|想要))"),
		RegEx.create_from_string("[他说她]刚才(?:说|问)|是不是"),
		RegEx.create_from_string("[队同][友事伴].{0,8}(?:(?=[叫喊让说问])(?:说|叫|让|问|喊))|了吗[?？]?$|了没[?？]?$|人家[说讲要]|别人[让要求叫]"),
		RegEx.create_from_string("有人(?:(?=[写叫喊在让说问])(?:说|问|叫|喊|写|让|在))|谁[说让]"),
	],
	[ # past_event
		RegEx.create_from_string("(?<![a-z])(?:(?=[dghilpstwy])(?:i(?:'m| am) (?:(?=[adghmpstw])(?:planning|going|saving|about|thinking|hoping|waiting|supposed|trying|doing|meant))|i (?:(?=[ghiprtuw])(?:plan|intend|hope|promised|tried|used|was going|was planning|had to|got to|remember|watched))|(?:(?=[hstw])(?:she|he|they|someone|we)) (?:(?=[aejs])(?:just|even|always|already|actually|suggested))|have you|were you|did you|you (?:(?=[aejor])(?:once|already|just|ever|always|remember))|last (?:year|time|month)|planning to|(?:do|did) you (?:see|hear|know)|gonna|in the past|was supposed|i used to|want(?:s|ed) (?:(?=[hmtu])(?:me|us|him|her|them)) to))\\b"),
		RegEx.create_from_string("(?:|).{0,12}(?:(?=[了完弄过])(?:了[没吗么吧?]|完了|过了|过没|过[这种这那]|弄完|了没))"),
		RegEx.create_from_string("(?:(?=[上之刚早昨])(?:刚刚?|刚才|之前|上次|昨天|早就|刚刚才)).{0,18}(?:(?=[不你就已怎是有没谁])(?:是不是|有没有|没|已经|怎么|就|谁|不是|你|))"),
		RegEx.create_from_string("我.{0,12}(?:(?=[下以再待打明有等])(?:打算|以后|有空|再|等下|待会儿|明天|下次)).{0,15}|我打算"),
		RegEx.create_from_string("等.{0,15}(?:(?=[之再到好完时结跑过])(?:跑完|结束|完成|好了|到了|过了|之后|再|时候))|小时候"),
		RegEx.create_from_string("我自己(?:(?=[会想打能要])(?:会|能|想|要|打算))|还记得|早些时候|那时候|印象里|我见过|我看过|我听过|我计划|听过"),
		RegEx.create_from_string("我准备|原来|以前"),
	],
	[ # quoted_event
		RegEx.create_from_string("(?<![a-z])(?:(?=[aehipqrstw])(?:someone said|they said|she said|he said|he says|she says|asked me|told me|i heard|heard you|repeat after|read out|suppose|imagine|quoted?|quoting|written|hypothetical|pretend|say the words|example))\\b"),
		RegEx.create_from_string("(?:^| )'[^']{1,120}'(?:$|[ ,.!?])"),
		RegEx.create_from_string("[\"“”「」『』]|写着"),
		RegEx.create_from_string("听[说见到]"),
		RegEx.create_from_string("问我|他们说"),
		RegEx.create_from_string("假如|拿.+?举例|举个例|别人说|假设|复述|她说|他说|台词|提到"),
	],
	[ # qualifier
		RegEx.create_from_string(".{0,25}(?:,|[.!]).{0,8}(?:等[会下].{0,5}(?:(?=[也可或要还])(?:可能|也许|或许|还要|要用))|(?:别|不要|不用)(?![^,]{0,8}(?:|)).{0,10}(?:(?=[伤压吵坏太弄打断漏着碰翻错])(?:着|伤|断|漏|吵|碰到|错过|太|坏|翻|弄脏|压到|打扰)))"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[aent])(?:this|each|next|every|at the|at this)) stop\\b"),
	],
	[ # request_completion
		RegEx.create_from_string("^(?:(?=[你劳可帮能请麻])(?:请|帮[我忙]|能帮|你能|可以帮|麻烦|劳驾)).{0,30}了(?:[么吗吧]|$)"),
	],
	[ # topic
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[三两从俩几在就这那])(?:[这那]?[两三几俩]|[在从]?这组|就从|在|从))?(?:[个台条件组种棵路套块本处辆把面支盆只边张幅卷])?(?:(?=[ ,中先就当挑用的要这选那里])(?:(?:(?=[一-鿿])(?:[里中]|里面|这组|当中|的话|先|用|要|挑|选|这个|那边|就))|[, ]))"),
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[abfo])(?:of|from|among|between|out of|for|on|as for)) (?:the |these |those )?(?:two |three |four |five )?"),
		RegEx.create_from_string(".?(?:(?=[中就拿挑用选里])(?:里|中|选|用|挑|就|拿)).{0,12}.{0,18}"),
	],
	[ # late_correction
		RegEx.create_from_string("(?:|).{0,34}(?:(?=[acehimnorsuw听喊弄想我搞改看说])(?:(?:(?=[一-鿿])(?:说反|喊反|说错|看错|听错|搞错|想错|改[选用为成]|弄反|我(?:(?=[其想指是的要说])(?:是说|说的是|要说|其实要|指的是|想说的|要的是|的意思))))|(?<![a-z])(?:(?=[acehimnorsuw])(?:i meant|i mean|i want(?:ed)? (?:you to|the)|actually|make (?:it|that)|sorry|rather|on second thought|switch to|my mistake|i changed my mind|i misspoke|wrong one|hold on|correction|no[, ]|sorry[, ]|uh[, ]|er[, ])))).{0,30}(?:|)"),
		RegEx.create_from_string("(?:|).{0,24}(?:|)[,. ]{1,4}(?:(?=[irs才改说])(?:说反了|说错了|才对|改了|sorry\\b|instead\\b|i mean\\b|rather\\b|i was wrong\\b))"),
	],
	[ # late_omit
		RegEx.create_from_string(".{0,20}.{0,10}(?:(?=[acilsu])(?:leave (?:it|that)|can wait|stay(?:s)?|is fine|unchanged|alone))\\b"),
		RegEx.create_from_string(".{0,18}.{0,8}(?:(?=[不免别放留])(?:不用|别动|别管|不要|留着|不选|别碰|不动|免了|放着))"),
	],
	[ # strong_no
		RegEx.create_from_string("^(?:[, ]+)?(?:(?=[acdfiklnsw])(?:no[ ,.!]+(?:(?=[dlnst])(?:thanks?|leave|don't|stop|let|skip|not))|let's (?:(?=[cdls])(?:skip|stop|cancel|drop|leave))|let (?:it|that) (?:go|rest|be)|don't bother|do not bother|keep (?:it|those|everything|that) as|i(?:'ve| have)? changed my mind|disregard|abort|cancel (?:(?=[bit])(?:it|this|that|the|both))|forget (?:it|about)|scratch that|never ?mind|no need|stop (?:now|there|it|please)|i'll (?:do it|handle|take care of|manage)|we(?:'re| are) (?:done|good)))\\b"),
		RegEx.create_from_string("^(?:[ ,]*)?(?:(?=[可请还那麻])(?:请|可|麻烦|那就|还是))?(?:(?=[不什你保先别到原就我打没用甭算还那都])(?:不用[啦了咯吧哈]|不用再|不用麻烦|那就不用|别忙|先不弄|先放着|先搁着|不必|别做|不劳烦|我不想|打消|算了|就这样|到此为止|不用管|不要了|不想了|都别|什么也别|甭管|不需要|先不要|用不着|没必要|还是算了|你别管|先缓缓|先不做|先打住|保持原样|原样就好))"),
	],
	[ # real_stop
		RegEx.create_from_string("(?<![a-z])(?:(?=[acfhnqsu])(?:halt|urgent stop|abort|quit|cancel(?: it)?|never ?mind|stop (?:now|everything)|changed my mind|forget it))\\b"),
		RegEx.create_from_string("算[啦了吧]"),
		RegEx.create_from_string("取消"),
		RegEx.create_from_string("打住|撤销"),
		RegEx.create_from_string("到此为止|别做了|别继续|不弄了|停下|放弃|别再"),
	],
	[ # polite_clause
		RegEx.create_from_string("(?<![a-z])(?:(?=[chilw])(?:what i (?:want|need|would like) you to|it has to be|i(?:'d| would) go (?:with|for)|i could (?:use|go for)|i (?:(?=[cnpw])(?:want|need|choose|pick|prefer|would like))|let's (?:try|go with|do)|how about|can we|could we|could i get you to|would (?:you|ya)|can (?:you|ya)|could (?:you|ya)|if you (?:(?=[cdpw])(?:would|could|can|don't mind|please))|if (?:(?=[pty])(?:possible|there's time|that helps|you like|you've got time))|when you (?:get|have|can)))\\b"),
		RegEx.create_from_string("^(?:(?=[劳可帮拜求能请麻])(?:可否|请你|能不能|可不可以|麻烦|拜托|劳驾|帮[我忙]|求你))"),
	],
	[ # timing
		RegEx.create_from_string("(?:|).{0,30}(?:[ ,](?:(?=[biw])(?:before|while|when you|if you (?:would|can|could|please)|if (?:possible|there's time|that helps)))\\b)"),
		RegEx.create_from_string("(?<![a-z])(?:when you |if you (?:(?=[cdpw])(?:would|could|please|can|don't mind)))"),
	],
	[ # direct_form
		RegEx.create_from_string("(?:^|[,.!]) *(?:[, ]*)?(?:(?=[cdgjklmnpqt])(?:please |can you |could you |just |go ahead and |do |go |now |quickly |kindly |let's |then |maybe |let's just ))?|(?:^|[,.!])(?:[, ]*)?(?:(?=[你做先去处将就帮快把抽拿替来现用给让记试请赶趁轮还选顺麻])(?:请|请你|你|先|帮|给|把|将|麻烦|趁|快|快点|顺便|抽空|记得|现在|赶紧|试着|就|选|用|拿|来|做|处理|还是|替|轮到|让|去|给我))?(?:.{0,8}.{0,10})?"),
		RegEx.create_from_string("^[,!. ]*(?:(?=[afiptw])(?:please|thanks|would be|all the way|for me|if |it is|this time|first|instead|i guess|works|will do))"),
		RegEx.create_from_string("(?:(?=[先去处就帮打把替来给要让请选麻])(?:先|替|请|给|把|让|去|就|选|来|处理|帮忙|麻烦|要|打算让你)).{0,9}|^(?:(?=[上先吧就这那])(?:就|吧|先|上|那|这))"),
		RegEx.create_from_string("(?:(?=[去就想我挑推用试])(?:用在|就用|想要|我想|我要|我选|挑|推荐|试试|去找)).{0,6}"),
	],
	[ # information
		RegEx.create_from_string("(?<![a-z])(?:(?=[dhtw])(?:why|how (?!about)|who|tell me|do you know|when did|when will|where (?!i|you)|did you|what (?!i (?:want|need|would like))))(?:.{0,36})(?:|)"),
		RegEx.create_from_string("(?:(?=[为什哪怎想是有没知能记请问])(?:[有没]有|知道|记得|请问|问问|怎么|为什么|是谁|哪[里儿]|什么|为啥|能告诉|想知道|能否告诉)).{0,24}(?:|)"),
	],
	[ # distant_adjective
		RegEx.create_from_string("(?<![a-z])(?:(?=[fm])(?:farthest|furthest|farther|further|more distant))\\b"),
		RegEx.create_from_string("(?:(?=[偏太挺更最比稍])(?:最|更|比较|挺|偏|稍|太))远|离.{0,8}远|远[一点些处]"),
	],
	[ # close_adjective
		RegEx.create_from_string("(?<![a-z])(?:nearest|closest|closer|nearer)\\b"),
		RegEx.create_from_string("(?:(?=[偏太挺更最比稍])(?:最|更|比较|挺|偏|稍|太))近|离.{0,8}近|近[一点些处]"),
	],
	[ # ambiguous_quantity
		RegEx.create_from_string("(?<![a-z])(?:(?=[abeno])(?:both|either|one of the|either of|neither of|any of|or the|not sure which))\\b"),
		RegEx.create_from_string("都[给用帮]"),
		RegEx.create_from_string("全部一起|都可以|你随意|随便哪|俩都|任选"),
	],
	[ # cardinal_answer
		RegEx.create_from_string("(?<![a-z])(?:(?=[cfgmoptvy])(?:the |on |your |my |to the |far |very |one |go |take |pick |choose |the one to (?:your|my) ))?(?:left|right)(?:most|[ -]hand| side| one| please|[,!.?]|$)"),
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[先就想我把挑更最来用给请选那靠])(?:请|把|就|先|给我|选|我要|我想|想用|用|挑|来|那个|那个在|最|靠|更))?(?:你|我|您|)?(?:(?=[偏在手最的靠])(?:最|的|手|偏|在|靠))?[左右](?:(?:(?=[一-鿿])(?:边|手|面|侧|的|方|头|那个|那一?[个件只台本]))|$)"),
	],
	[ # selection
		RegEx.create_from_string("(?<![a-z])(?:(?=[aceituy])(?:that|this|the other|another|you decide|your call|i'll take|i'll go with|choose|i pick|i want|it(?: please)?$|either one|anything works|up to you))\\b"),
		RegEx.create_from_string("那一?[个把件处台只组套些]|那个"),
		RegEx.create_from_string("这一?[个把件处台只组套些]|这个|这边"),
		RegEx.create_from_string("你[做定选挑看]"),
		RegEx.create_from_string("就[它这那]|它"),
		RegEx.create_from_string("哪[个件台只]|哪[个台只]都"),
		RegEx.create_from_string("这[些俩]|那[些俩]|任[意一]|另[一外]|随便|都行|其余"),
	],
	[ # indirect
		RegEx.create_from_string("(?<![a-z])(?:(?=[adehimpqrstwy])(?:if|suppose|said|says|heard|told|wrote|asked|quoting|repeat|yesterday|did|why|how|when|what|who|whether|example|word|phrase|mean[s]?))\\b"),
		RegEx.create_from_string("[他说她]说|刚才说"),
		RegEx.create_from_string("有[人些]说|问我"),
		RegEx.create_from_string("[哪什]么|为什么"),
		RegEx.create_from_string("这[句话]|假如|说过|谁知|他说|她说|据说|说别|说不|问你|原话|何时"),
		RegEx.create_from_string("怎么"),
		RegEx.create_from_string("昨天|说要|如果"),
	],
	[ # framed
		RegEx.create_from_string("(?<![a-z])(?:(?=[adefhilmnopstwy])(?:imagine|suppose|pretend|if i|if we|if they|i heard|i remember|you remember|you told|he said|she said|(?:my|your|the|a) [a-z]+ (?:(?=[aostuw])(?:said|asked|ordered|told|says|wants|wanted|used to))|the (?:(?=[bcgilmqst])(?:text|message|instructions?|label|sign|guide|button|screen|quest|caption|tutorial)) (?:(?=[mrsw])(?:says|means|reads|shows|wants))|(?:(?=[adfio])(?:in|at|on|during|from)) (?:a |the |my |our )?(?:(?=[eflnp])(?:last|previous|prior|past|earlier|first|next)) [a-z]+|(?:(?=[aostw])(?:asked|told|said|wants|wanted|tells|ordered)) (?:(?=[hmtuy])(?:me|you|them|us|him|her|)) (?:(?=[cstw])(?:to|could|would|can|will|should))|(?:(?=[histw])(?:he|she|they|the player|i|we)) (?:(?=[adnuw])(?:used to|always|usually|normally|did|done|was|were)) |(?:(?=[hnst])(?:he|she|they|someone|somebody|the other|nobody)) (?:(?=[acdisw])(?:can|could|would|should|wants|said|asked|does|will|is|was|did))|my turn to|it was me|earlier today|yesterday|last night|last time|an example|a joke|is a joke|i'm kidding|not a request|i'd never ask))\\b"),
		RegEx.create_from_string("(?:(?=[估告喊打提猜表觉记说问])(?:说|告诉|问|表示|提到|觉得|猜|估计|打赌|说过|喊|记得))(?:(?=[他你咱她它我])(?:他|她|我|咱|你|它|))(?:们)?(?:(?=[不会别可将应得想有能要该])(?:会|能|可以|该|应该|要|想|得|会不会|有|将|不能|不要|别))"),
		RegEx.create_from_string("(?:(?=[上之先刚原当我方昨])(?:上[个一]?[关轮次场周局部回节步把章]|昨天|当时|方才|刚刚|原来|先前|之前|我曾经|上一次)).{0,9}(?:过|完|的|[好着了]的)"),
		RegEx.create_from_string("(?:(?=[人同向员哥妈妹姐导弟手朋爸玩老路队])(?:哥|姐|妈|爸|人|手|员|同学|老板|朋友|弟|妹|老师|玩家|队长|导游|路人|向导|老[王张李]))(?:(?=[一之刚昨曾老])(?:曾经|刚才|之前|刚|老是|一直|昨[天晚]))?(?:(?=[叫告喊建提要让说问])(?:说|叫|问|告诉|让|喊|提议|建议|要求))"),
		RegEx.create_from_string("(?:(?=[一上写发听念收看读这那])(?:(?:(?=[写发听念收看读])(?:发|听|看|收到|念|写|读))(?:(?=[出到着见过])(?:过|见|到|着|出))?|那条|这一|这条|[一上]个|[上这]一?[关轮次场]))[的那这条份个]*(?:(?=[任公台字彩指按提教文标要说])(?:提示|教程|指示|任务|说明|按钮|文字|文字提示|彩蛋|标记|台词|字条|指令|标语|公告|要求))(?:上|里|中)?(?:[是为让要叫说]|写着|显示)"),
		RegEx.create_from_string("(?:(?=[一-鿿])(?:(?:(?=[不举从他会你听复她开念我讨讲转])(?:开玩笑|我说着玩|不是真[让要的]|举[个例]|他会|她会|讨论|会不会|讲解|从前|转述|念一遍|复述|开个玩笑|你说过|我听说|听说过))|[所讲提]的[是那这].{0,24}(?:|)))"),
		RegEx.create_from_string("(?:|).{0,5}是我(?:自己)?(?:(?=[买做办处带弄找放看装送选])(?:弄|做|处理|办|选|看|买|带|找|送|放|装))|(?:(?=[你听好想我记])(?:记得|听到|想象|好奇|你知道|我以为))(?:(?=[他你她我])(?:你|她|他|我|))"),
	],
	[ # drop
		RegEx.create_from_string("(?:^|[,;.!?…—] *)(?:[, ]*)?(?:(?:(?=[afhjnopwy])(?:hey|now|please|yeah|no|on second thought|actually|just|nah|ok|well|fine|wait))[ ,]+){0,3}(?:(?=[abcdfhiklnst])(?:cancel|abort|stop (?:(?=[einpt])(?:it|that|there|the||this|now|please|everything))|stand down|forget (?:(?=[adimtw])(?:it|that|about|the|this|my|doing||what))|drop (?:(?=[imt])(?:it|that|the|this||my))|scratch (?:that|it|the)|skip (?:(?=[it])(?:|the|that|this|it))|leave (?:(?=[eit])(?:it|things|everything|those|them))|don't (?:(?=[bcdfgmnstw])(?:do|go|bother|touch||(?:(?=[a-z])(?:worry|change|start|finish|mess|continue|need|move|make))))|do not (?:(?=[bcdgkmt])(?:touch||do|keep|go|move|mess|change|bother))|(?:(?=[dn])(?:no|never|don't|do not|nothing to)) |back (?:off|up|out)|never ?mind|hold (?:up|on|it|off)|no need|no more|call (?:(?=[iot])(?:it|that|this|the|off))|leave (?:(?=[aetw])(?:as|well|those|all|everything))|keep (?:(?=[eit])(?:it|them|that|things|everything|these|those)) (?:(?=[atuw])(?:as|where|unchanged|there|the way))|(?:that's|that is) (?:all|it|enough)|i(?:'ll| will) (?:do it|handle|take over|deal with)|i(?:'ve| have)? changed my mind))(?![a-z])"),
		RegEx.create_from_string("(?:^|[,;.!?…—] *)(?:[, ]*)?(?:(?=[两你先全咱我暂现算请还这那都麻])(?:现在|你|你先|先|请|麻烦|算了|那|那个|这次|这回|咱们|我们|暂时|还是|都|两个|全都))?(?:(?=[不作停先免别到取回够我打搁撤放暂算都])(?:撤[了单回销掉下]|别再|不要再|别接着|先别|先不|取消|打住|不用[了啦吧]|不必[了啦]|免了|算了|停[手下住止]|暂[停止]|够了|放弃|作废|别继续|别忙|回去吧|回来吧|不劳[烦驾]|不用麻烦|算啦|搁置|不[想要用必]再|不要[了啦]|都别|都不|都算|我自己[来弄搞]|别(?:|[^让#]{1,5}了)|不必|到此为止|到这[儿里]就|不用|不要))"),
		RegEx.create_from_string("(?:^|[,.!?])[^,.!?#]{1,5}(?:就|先|还是|也)?(?:不用|不必|不要|别)(?:再|管它|管了|弄|做|了|\ue000|[一-龥]{1,4}了)"),
		RegEx.create_from_string("(?:(?=[上刚这那])(?:|(?:(?=[一-鿿])(?:这个|这一?步|这事|这一?项|这个事|刚才那[个句]|上个|刚刚的|刚才的|那[个件]|那一步)))).{0,7}(?:(?=[不之作停先免别取回就算跳])(?:跳过|免了|取消|不算|不用了|算了|先放|就不|停了|别做|不要了|作废|回头再|之后再))"),
		RegEx.create_from_string("(?<![不没])(?:(?=[不先别无甭])(?:不必|不用|别再|不要|不要再|无需|别帮我|别给我|不用你|甭|先别)).{0,6}(?:(?=[做动干弄碰管继])(?:|做|弄|干|动|碰|管|继续)).{0,3}(?:[啦了吧啊]|$|[,!.])"),
	],
	[ # decline_offer
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[adfgilnsw])(?:no [a-z-]+(?: [a-z-]+){0,4}(?: (?:(?=[afjnprty])(?:for|this|today|now|anymore|please|thanks|after all|yet|right now|just yet))\\b|[ ,.!]+(?:|please|thanks|thank you)|[!.]*$)|(?:i'm |we're )?(?:all )?(?:good|fine|done|sorted) (?:(?=[afhnw])(?:now|as is|without|for now|here))|leave (?:that|those|it|everything) |stay (?:where|as)|let(?:'s| us) (?:(?=[dflnps])(?:pass|not|skip|forget|drop|stop|leave))|(?:i|we) (?:don't|won't|do not|no longer) (?:need|want) (?:(?=[aioty])(?:to|it|that|this|any|one|anything|you))))"),
		RegEx.create_from_string("^(?:(?:(?=[不啊嗯好我算那])(?:|(?:(?=[一-鿿])(?:算了|我看|我想|那个|嗯|啊|不了|好))))[, .]*)?(?:(?=[不别没用这])(?:[不别没]用|不必|没必要|不要了|用不着|不用管|不需要|不了|不做了|没想让|这次不|不干了|不折腾|没事了))"),
	],
	[ # stop_question
		RegEx.create_from_string("(?<![a-z])(?:(?=[abdhistw])(?:who|whose|when|why|what (?!i just|i asked|i said)|how|is there|should i|did|will it|button|sign|word|said|asked|saying|tutorial|does|if|is this))\\b"),
		RegEx.create_from_string("[吗么]\\?$|怎么"),
		RegEx.create_from_string("哪(?:个(?!都[别不])|里)"),
		RegEx.create_from_string("[讲说问写]过"),
		RegEx.create_from_string("是不[是行]|为什么|为啥|能否[在把]|咋[停取]|如何|办法|按钮|代价|开关|快捷|怎样|真有"),
		RegEx.create_from_string("要是"),
		RegEx.create_from_string("[键幕]|会不会|意思|如果"),
	],
	[ # undo_request
		RegEx.create_from_string("^(?:[ ,]+)?(?:(?:(?=[acjnops])(?:please|can you|could you|just|sorry|no|ok|actually))[, ]+){0,2}(?:(?=[cdfistuw])(?:forget|undo|cancel|discard|drop|ignore|disregard|withdraw|take back|skip|scratch)) (?:(?=[mtw])(?:what i|the (?:last|previous|whole)|my (?:last|previous)|that (?:last|previous)|(?:that|my|the) (?:command|request|order|instruction)))"),
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[刚哎对我手抱点等误说那])(?:刚才|刚刚|哎呀|对了|等下|我说错了|说错了|那|抱歉|对不起|点错了|我点错了|误触了|手滑了))?[, .]*(?:请你?|麻烦你?)?(?:(?=[作别取忘忽撤收])(?:撤[回销掉下]|收回|取消|别执行|忘掉|忽略|别管|作废))(?:(?=[一上下个之了刚前我才最这那])(?:[我那刚最前上]一?|才|了|[这刚才个一上下]|前面|之前|刚刚)){1,10}(?:(?=[个句命指条次步话说请])(?:条|句|次|步|个|请求|话|说|命令|指令))"),
	],
	[ # new_choice
		RegEx.create_from_string("(?:|).{0,60}(?:(?=[abcdfhilmnorsw])(?:on second thought|i meant|i mean|my mistake|actually|i changed my mind|wait|i (?:meant to|was wrong)|wrong one|sorry|i mean to say|no,|rather|instead[, ]|correction|but (?:i'll|go with|i want|let's)|let's do|already.{0,16}done|(?:(?=[dfhilns])(?:hold off|skip|forget|leave|drop|not|don't|ignore)).{0,20} (?:and |just |then |instead ))).{0,32}(?:|)"),
		RegEx.create_from_string("(?:|).{0,30}(?:(?=[不其写反口听弄想我打挑换搞改点看认记误说选重])(?:记[反岔错]|搞反|搞混|写[反错]|听[反岔错]|看[反错岔]|说[反错]|选错|挑错|点错|打错|口误|认错|弄[混错反]|想[岔错]|改[为用拿挑成选]|打住.{0,4}换|我的意思[是就]|我[改要]的是|重来|我是说|我的锅|不[对是][啊呀了,!.]|改口|其实是|反了|换个|误触|改主意|不对劲[, ])).{0,23}(?:|)"),
		RegEx.create_from_string("(?:|).{0,15}(?:(?:(?=[一-鿿])(?:[别不先暂]?(?:(?=[不先别放没用算])(?:用不了|不用|不要|没用|算了|放着|别管了?|别选|先放|别动|不管|别拿|别碰|别弄))|[好干做弄过]了|已经.{0,6}了)))[,!. ]{1,3}(?:(?=[你先再去只就帮我把换接改来现直给要请轮过还那重])(?:那|我|还是|再|来|就|你|过去|去|先|只|重新|要|换|把|给|接着|轮到|直接|请|帮|改|现在)).{0,10}(?:|)"),
		RegEx.create_from_string("(?:(?=[adfhilns])(?:don't|do not|skip|hold off|stop|forget|don't bother|leave|avoid|drop|ignore|abandon|no need)).{0,16}(?:|).{0,12}(?:and |[,.;!] *)(?:(?=[gijlnopr])(?:(?:(?=[a-z])(?:just|only|let's|go|please|now|instead|rather))|)).{0,24}(?:|)"),
		RegEx.create_from_string("(?:(?=[不先别取放无暂跳])(?:别|不用|不要|暂时不|不再|先别|先不|无需|跳过|取消|放弃|不必)).{0,8}.{0,6}[,!. ]{1,3}(?:(?=[你先再去只就帮我把拿换改直给要试请麻])(?:就|你|我|只|给|拿|去|再|要|换|直接|把|先|改|麻烦|请|帮|试试)).{0,9}"),
		RegEx.create_from_string(".{0,16}(?:(?=[cdfit])(?:done|finished|taken care of|can wait|is fine|is good))[,.! ]{1,4}(?:(?=[dgjnopt])(?:only|just|now|go|then|please|try|do)).{0,14}"),
		RegEx.create_from_string("\ue001.{0,60}\ue001(?: this time| instead| rather| please instead)\\b"),
	],
	[ # new_denial
		RegEx.create_from_string("(?:[,!.;] | and | but )(?:(?=[cdfhilnsu])(?:i(?:'ve| have)? changed my mind|hold (?:it|up|off|on)|forget it|stop|don't|never mind|no thanks|not now|cancel|neither|forget that|leave it|don't do it|undo|i'll do it))(?![a-z])[^#]{0,72}$"),
		RegEx.create_from_string("[,!.;](?:(?=[你我还那])(?:还是|那|那个|我看|你|我))?(?:(?=[不先别到取当打换暂等算还])(?:取消|先别|算[啦了]|等等|[别不]再|先停|换个话题|先等等|暂时别|到此为止|还是算了|当我没说|不必了|先不用了|不要了|打住))(?:[^#]{0,84})$"),
	],
	[ # reported_request
		RegEx.create_from_string("(?:(?=[ahimst])(?:i heard|someone said|he said|she said|they said|told me|my friend asked|asked for)).{0,40}(?:|).{0,23}[.!,] (?:and |but |now )?(?:(?=[cijlpw])(?:i (?:want|need|would like) you to |please |just |would you |can you |could you |let's ))"),
		RegEx.create_from_string("(?:(?=[人他听她有])(?:听[说到]|[人他她]说|[他她]让|有[人些]|[他她]问)).{0,30}(?:|).{0,8}[,.;!?](?:(?=[不但其可现那])(?:不过|但是|但|可是|其实|现在|那|那就))?(?:(?=[你我请麻])(?:我(?:(?=[希想要请需])(?:需要|想让|要|希望|想请|请))你|请你|你帮我|麻烦你|我要的是)).{0,14}"),
	],
	[ # old_target
		RegEx.create_from_string(".{0,20}.{0,8}(?:[的我那这个件]*)(?:(?=[不做先别好完已弄拿放有用留算过])(?:有了|有过|用过|[做弄完好过拿]了|已经|[别不]要|放回|放着|先不|算了|不要了|不需要|留着))"),
		RegEx.create_from_string(".{0,40}.{0,14}(?:(?=[filnsw])(?:not|we already have|i (?:have|have got|already have)|leave|skip|forget)) (?:the )?"),
	],
	[ # polite_tail
		RegEx.create_from_string("(?:|).{0,26}(?:if (?:(?=[ipty])(?:you don't mind|you can|you like|possible|it's (?:ok|fine|alright)|you've got time|there's time|you could|you would))|if that's (?:(?=[afop])(?:ok|okay|possible|fine|alright)))\\b"),
		RegEx.create_from_string("(?:|).{0,8}(?:(?=[你可如拜有没要麻])(?:要是方便|要是有空|如果可以|如果方便|麻烦了|拜托[了你]|你看行吗|有空的话|没问题的话|可以的话))"),
	],
	[ # restrictive
		RegEx.create_from_string("(?:|).{0,27}[,!.](?:(?=[不也你千可小尽注记请])(?:你|也|不过|尽量|可|千万|请|注意|记得|小心))?(?:(?=[不别可])(?:不要|别|不用|别让|别把|不要把|可别|别给))(?![^,.!]{0,12}[#])[^,.!]{0,9}(?:(?=[丢乱伤压吵坏弄成搞摔断混湿漏烫皱破碎碰翻脏裂让错])(?:[错坏碎乱脏断裂摔弄压碰皱混漏湿伤破翻丢吵烫]|搞混|混淆|成别的|让它|让他))"),
		RegEx.create_from_string("(?:|).{0,35}(?:don't|do not|try not to|without) (?:(?=[bcdfhlmrst])(?:let|break|crack|tear|bend|miss|forget|hurt|scratch|bump|damage|spill|touch anything else|ruin|disturb|mix up|mess up|drop))\\b"),
		RegEx.create_from_string("(?:|).{0,16}(?:我[看去管在]|我来|你管|我会).{0,5}(?:(?=[其别另])(?:别处|别的|另一|其他|其余))"),
	],
	[ # independent
		RegEx.create_from_string(".{0,38}[!?.,;] (?:[, ]*)?(?:(?:(?=[ajnopstw])(?:then |so |anyway |well |still |just |ok |now |please ))*(?:(?:can|will|would|could) you (?:please |just )?|i (?:need|want) you to )? (?:it|that|this|the one)(?: for me| please| now| again| first| |[?,!.]|$))"),
		RegEx.create_from_string("(?:.{0,8}[?.,;!]|[问看]看?.{0,12}.{0,12}[?.,;!]|[想知]知道.{0,9}.{0,10}[?.,;!])(?:(?=[你先再去就帮把接来直给要试请还那麻])(?:那|那就|就|请|给|你|帮|去|来|试着|把|先|麻烦|要|接着|再|还是|直接)).{0,8}(?:(?:(?=[一-鿿])(?:吧|呗|[下啊嘛呀]|一下|试试|看看|好[吗不]|给我|行吗|了?[吧呢]))|[!.]|$)"),
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[cgjlptw])(?:let's |please |just |go ahead and |go |will you |can you |could you |then ))? (?:(?=[amot])(?:a |that |this |the |our |my ))?.{0,31}(?: (?:so|so that|because|while) (?:we|i|you) |[,!.] (?:(?=[iltw])(?:i'll|i will|we'll|we will|let's see|then i'll|then i can|i can|i want to|we can)))"),
		RegEx.create_from_string("^(?:(?=[什怎想我测还这问])(?:怎么|什么|想知道|问一下|还不清楚|测测|我不知道|我想知道|这))?.{0,6}.{0,12}[?;,.!](?:(?=[你帮给请那麻])(?:那|那就|麻烦|你来|你帮忙|你给|请你|帮我|给我)).{0,6}"),
		RegEx.create_from_string("^(?:[ ,]*)?(?:(?=[chjlpw])(?:probably best to|we'd better|why not|let's|let us|can we|how about we|just)) (?:(?=[cdgpt])(?:do|choose|pick|take|try|go with|)) (?:the |a |that |this )?(?:\\b| |[,.!?]|$)"),
		RegEx.create_from_string("(?:(?=[准可好安开搞正没设轮随])(?:准备好|安排好|设置好|正合适|没问题|好了|搞定|可以了|可以开始|随时|没意见|轮到我|开始吧)).{0,14}[,!.](?:(?=[你先就帮快把来现给请那])(?:现在|你|那|那就|快|把|就|来|先|请|帮|给))?[^,.!]{0,5}(?:.{0,5}|.{0,6})"),
	],
	[ # qualify_choice
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[就我来用给要试还选那])(?:要|试试|选|用|就要|就|我选|给我|来|还是|那就))?(?:(?=[优先可吧呀啊啦好就])(?:吧|呀|啊|啦|就[行好]|就它|就够了|好了|可以了|优先|先来|就这个))(?:[,!.]|$)(?:(?:(?=[一-鿿])(?:[我你它他她]|那|不[知晓]|就|好|行|先|挺|正|想|等会))|$)"),
		RegEx.create_from_string("(?:|).{0,14}(?:(?=[aorw])(?:all the way|right over|over there|all the way over|way over)) (?:on |to |at )?(?:your |my |the )?(?:left|right)\\b"),
		RegEx.create_from_string("^[,. ]*(?:上[一回轮次]|之前|刚才|先前).{0,8}(?:(?=[不作取弄当搞点选错])(?:不算|[弄错点选]错|作废|取消|当我没说|搞混))"),
		RegEx.create_from_string("^(?:[ ,]*)?(?:(?=[你在就我找挑最给要请这选那靠])(?:我|你|这个|那个|就|请|挑|选|找|靠|最|要|在|给我))?(?:(?=[准台屏画界舞视镜])(?:画面|屏幕|准星|镜头|界面|视野|舞台|台面|画框))(?:中|上|里|的)?(?:最|靠|偏|正)?[左右](?:(?=[侧手端边面])(?:边|面|侧|端|手))?.{0,6}(?:(?:(?=[一-鿿])(?:那[个只件]|那个|就行|一点|吧|就好|就它|那一))|[!.]|$)"),
	],
	[ # current
		RegEx.create_from_string("^(?:\ue002[, ]*)?(?:i am asking (?:for|you to)|what i want is|i'm asking you to|i meant to say) (?:the )?(?:\ue000|\ue001)"),
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[我要])(?:我说的[才就]?是|我的意思是|我指的?是|我说错了[, ]*其实是|要的[就才]?是))(?:|)"),
	],
	[ # gaze_item
		RegEx.create_from_string("(?<![a-z])(?:under|in|on|at) (?:the |your |my )?(?:(?=[crs])(?:crosshair|sights|reticle|cursor|centre of the screen))"),
		RegEx.create_from_string("(?:(?=[iwy])(?:i am|i'm|you're|you are|we're|i'm currently|you're currently)) (?:looking|aiming|pointing|staring) at\\b"),
		RegEx.create_from_string("(?:(?=[你在对就我指正瞄那])(?:你|我|就|在|那个|正|[瞄指]着|对着)).{0,4}(?:(?=[准对正盯看瞄视])(?:准星[里中内上]|正对着|对准的|瞄准的|瞄着的|视线中|盯着的|看着的))"),
	],
	[ # relative_order
		RegEx.create_from_string("(?<![a-z])(?:(?=[otw])(?:whichever|the one|whatever|which one|of (?:the )?(?:two|both))).{0,25}(?:(?=[cfn])(?:closer|further|farther|nearer|nearest|furthest|closest|farthest))\\b"),
	],
	[ # self_or_report
		RegEx.create_from_string("(?<![a-z])(?:(?=[ghimstwy])(?:(?:(?=[histw])(?:he|she|they|we|i))'(?:ll|d) (?!go (?:with|for)|take|choose|have|like|pick|rather|prefer)[a-z]*.{0,8}|(?:(?=[it])(?:it's|it is|that's|that is|it would be)) (?:(?=[cefghinpt])(?:nice|cool|good|fun|easy|interesting|possible|hard|time for me)) to|(?:(?=[itwy])(?:you've|you|i|i've|we|they)) (?:(?=[achimnopsuw])(?:already|were going to|used to|promised|might|need to|intend to|have to|ought to|plan to|had to|will|am going to|should i|can i)) (?!you |pick |take |choose |go (?:with|for) )|i(?:'m| am) (?:(?=[cgpst])(?:planning|going|thinking|supposed|trying|considering))|i (?:(?=[dhptw])(?:prefer to|want to|decided to|tried to|hope to|was planning to))|(?:(?=[gimstw])(?:going to|supposed to|my job to|i thought|i was about to|taught me to|we wanted to))|(?:is|would) it (?:be )?(?:(?=[ehops])(?:possible|safe|ok|okay|hard|easy)) (?:for me )?to))\\b"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[histw])(?:he|she|they|we|i))'(?:ll|d) (?!like|choose|pick|go (?:with|for)|take|rather|prefer)(?:.{0,12} )?"),
		RegEx.create_from_string("(?:(?=[上人他传你刚别前告她它家屏我指提是有本标老路那])(?:[他她你我它](?:(?=[上之刚原昨本自])(?:本来|原来|上一[次个回]|昨天|刚刚|刚才|自己|之前|刚))?(?:(?=[不决叫希心想打期觉认说])(?:[希期]望|想让(?!)|想叫|心想|打算|打算让|认为|觉得|[想决]定要|说过|想要你|叫过你|不愿意|不想让))|告示|提示|指示牌|标语|传言|屏幕上写|有人说|[老路别人家]说要|[上前那]一[次关场局回].{0,6}(?:(?=[你做叫要让说])(?:让你|叫你|要求你|你[在想]|[做说]过))|我正在|那是我|是我在|我已经|你刚刚?[才在]?|他正在|他[在曾]|她[在曾]|刚好[你我]|本来打算|刚才我))(?![，。,.!])[^,.!]{0,16}(?:|)"),
		RegEx.create_from_string("(?:(?=[他咱她我])(?:我[要能想去就]?[来能]|我会|我自己|咱自己|我刚才?|我不能|我能不能|我[想在]学|我可以|我们可以|我[一自]个人|我[在要]考虑|他[要想]|她[要想]|我也要|我[本来原]*打算))(?:(?=[一上亲会允先去可在学将就想把来正给自要让负过])(?:上去|先|去|让我|过来|给|把|要|会|想|允许|自己|亲自|负责|一个人|正|在|将|就|正在|可以|要不要|一下|来|学会)){0,4}[^,!.]{0,12}"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[histw])(?:i|we|they|he|she)) (?:(?=[ahinopw])(?:need to|hope to|have to|ought to|am going to|are going to|want to|plan to|wanted to|intend to)) (?:|.{1,13} )"),
		RegEx.create_from_string("(?:(?=[什会你我是该谁])(?:你确定|你觉[得着]|你[有能]没有|你不是已经|谁会|会不会|该不该|是不是|什么时[候间]|我怎么|我怎样|我[要想]学会)).{0,18}"),
		RegEx.create_from_string("(?:(?=[可告帮怎我本能请顺])(?:我[在想]学|怎么学|本人|告诉我|能否|可以|顺便|帮我|请你|我想请你)).{0,6}(?:(?=[分教翻解说转问])(?:翻译|解释|教我|说说|问问|转达|说明|分析))"),
	],
	[ # no_authority
		RegEx.create_from_string("(?<![a-z])(?:(?:i|we) (?:(?=[dhnw])(?:didn't|don't|have not|did not|do not|never|haven't|wouldn't|won't)) (?:even |actually |really )?(?:(?=[aghilmnostw])(?:say|mean|want|let|intend|need|ask|tell|have(?! (?:much |enough |any )?(?:time|long)\\b)|give|order|authorize|allow))|(?:nobody|no one) (?:(?=[astw])(?:said|asked|told|wants|would|should))|(?:you|we|they) (?:(?=[achms])(?:can't|cannot|may not|shouldn't|must not|mustn't|aren't allowed|are not allowed|aren't supposed to|are not supposed to|should not|have no right))|(?:(?=[finwy])(?:without permission|not your turn|not supposed to|not allowed to|isn't up to you|never told|forbidden|i forbid|who told you|you have no permission)))\\b"),
		RegEx.create_from_string("(?:(?=[不你别千我无根没禁谁])(?:[没不]有?(?:(?=[允叫同喊想打要让说请])(?:叫你|允许你|让你|喊你|要你|说过|说要|请你|同意|要求你|打算让|想让|让他|让她))|别(?:给我|再帮我|替我)|你(?:没[有做]?|[不未]能|不[可准许该要必]|没有权限)|我[不没](?:需要|希望|想让)你|别擅自|禁止|不许|(?<!能)不能|千万[别不]|[别不]让(?:|他|她)|(?<!可)不可以|根本没|我从[不没]|谁准你|无权)).{0,24}(?:|)"),
	],
	[ # final_side
		RegEx.create_from_string("(?<![a-z])(?:(?:(?=[dfilnrs])(?:not|forget|skip|ignore|leave|don't|instead of|rather than)).{0,22}(?:left|right).{0,24}(?:right|left)|(?:left|right).{0,21}(?:(?=[abijmnprsw])(?:no[,! ]|wait|sorry|rather|i meant|actually|instead[, ]|i mean|i need you|i want you|please|just|my bad|but do)).{0,22}(?:left|right))\\b"),
		RegEx.create_from_string("[左右].{0,18}(?:(?=[不别口弄我拿换改算而记说请还选])(?:选错|记错|不对|口误|拿错|换成|说反|弄反|改成|改为|改选|改要|算了|不要|不用|别动|我要你|请你|我选|还是拿|而是)).{0,14}[左右]"),
		RegEx.create_from_string("(?:(?=[不别排])(?:不选|别选|不要|不是|不用|排除|别拿|别管)).{0,8}[左右].{0,16}[左右]"),
	],
	[ # first_side
		RegEx.create_from_string("(?<![a-z])(?:left|right).{0,20}(?:(?=[dfilnrs])(?:not|instead of|rather than|skip|don't|forget|leave)).{0,16}(?:left|right)\\b"),
		RegEx.create_from_string("[左右].{0,14}(?:(?=[不别排而])(?:别选|不要|不是|不用(?![^,.]{0,10},)|别拿|别管|而非|别动|不选|排除))[^,.]{0,7}[左右]"),
	],
	[ # last_is_right
		RegEx.create_from_string("(?<![a-z])left\\b.{0,60}\\bright\\b(?!.*\\bleft\\b)"),
		RegEx.create_from_string("左(?![^右]*左)[^左右]{0,48}右[^左右]*$"),
	],
	[ # repeated_verb
		RegEx.create_from_string(".{0,13}(?:(?=[inr不别改])(?:不是|不要|别用|改为|not|rather than|instead of)).{0,9}.{0,16}"),
	],
	[ # contradict
		RegEx.create_from_string("(?<![a-z])(?:(?=[acdehiw])(?:what if|how (?:(?=[cdsw])(?:can|would|should|do|does))|why|if i|did you|are you|who|example|does the|when did|can i ask|how come))\\b"),
		RegEx.create_from_string("谁[让教]"),
		RegEx.create_from_string("怎么"),
		RegEx.create_from_string("为什么|上次"),
		RegEx.create_from_string("什么时候|下次|为啥|来年"),
	],
	[ # independent_switch
		RegEx.create_from_string("(?:|).{0,40}(?:[.!?] |, (?:but |then |actually |so )|, )(?:(?=[bcgilpt])(?:i'll |please |but |then |could you |can you |let's |i want you to |i mean |i would like |i'll just |go ahead and ))?(?:(?=[cgmp])(?:go with |make it |choose |pick | )).{0,13}"),
		RegEx.create_from_string("(?:|).{0,14}[,.!](?:(?=[你先去就帮我改给请还那])(?:我|你|那我|那|还是|改成|请你|就|先|帮我|给我|去))[^,.!?]{0,7}(?:|)"),
	],
	[ # handoff
		RegEx.create_from_string("^(?:,? )?(?:(?=[dfhlnps])(?:hold off|don't bother|skip|forget about|forget|stop|pause|never mind|no need|leave)) [^,.!]{1,32}(?: and |[.!] |, )(?:(?=[cgijnptw])(?:just |now |then |please |instead |go |could you |will you ))?"),
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[不先取暂现缓])(?:先别|暂时别|现在别|不用|不必|取消|缓缓)).{0,8}[,.!](?:(?=[先去就帮把换改替来直给要试还那])(?:那就|先|改|还|换|直接|去|来|给|帮|要|替|把|就|试试)).{0,12}"),
	],
	[ # multi_time
		RegEx.create_from_string(".{0,10}[,.!].{0,4}(?:(?=[下之以后回待明])(?:明[天晚]|以后|待会|后面|下[次回]|之后|回头)).{0,14}"),
		RegEx.create_from_string(".{0,26}(?:[,.!] | and )(?:(?=[ilnt])(?:then |later |next |tomorrow |in a while )).{0,20}"),
	],
	[ # non_directive
		RegEx.create_from_string("^(?:[ ,]*)?(?:(?=[acdhirstwy])(?:you (?:(?=[acdnou])(?:can (?!just |go ahead )|didn't |did not |never |often |usually |always ))|(?:would|could|did) you ever |(?:i|we) (?:(?=[ahlmow])(?:would never|wish|hate it when|like it when|love it when|wonder if|always|once|have to|managed to)) |(?:(?=[ahrst])(?:ask|tell|show|teach|remind|help)) (?:(?=[hmsty])(?:him|her|them|your|my|someone|)) |what (?:does|is|did) |(?:that|this) (?:says|means|reads) |(?:how|why|when|where) (?:(?=[cdsw])(?:did|do|would|could|should)) (?:you|he|they|she) (?!go about )|i (?:don't|didn't) (?:(?=[hkrst])(?:remember|recall|see|think|hear|know)) |as an example|if you (?:(?=[dehnw])(?:ever |were |did |have to |need to |want to ))))"),
		RegEx.create_from_string("^(?:[, ]*)?(?:(?=[他以你刚可告嗯她已帮我提教本给能要讲请跟转还这那麻])(?:[嗯那我你他她]?[可还]?[以能]?(?:(?=[可帮给能要请麻])(?:帮我|请你|能不能|麻烦|可以|能|请|给我|要不))?(?:(?=[告提教讲跟转])(?:教[会下]?我|告诉[他她]|转告|跟[他她]说|讲[讲解]|提醒我))|我(?:(?=[会先决准只可在得想能要计需])(?:需要|先|想|可以|能|会|要|决定|得|只好|只能|在|计划|准备|先去|先来))?(?:(?=[也亲去学自])(?:自己|去|学|也想学|亲自))|(?:已经|刚刚|我已经)?请(?:别人|人|他|她)|[他她]告诉|本来.{0,6}[让喊叫]|那时|要不要我|你有办法|这是要|我(?:也|还)?(?:会|能)(?!请|让|麻烦|找你|拜托)|你(?:(?=[从刚没现])(?:从没|没能|没有|没有去|刚才|现[在正]在))))[^,.!?]{0,32}(?:|)"),
	],
	[ # forbidden
		RegEx.create_from_string("^(?:[ ,]*)?(?:please |just )?(?:(?=[dinwy])(?:never(?! ?mind)|don't ever|do not ever|i never asked|nobody|we would never|we didn't ask|no one told|you're forbidden|you aren't allowed|you can't|i didn't mean to|not asking|don't bother to actually|no need to actually))(?![a-z])"),
		RegEx.create_from_string("(?:(?=[不你先别千可我没禁能])(?:不是[要让叫]|没有人[让准叫]|不想麻烦|我没让|没[有]?让你|[别不]要你|我没叫你|我不(?:希望|想)你|我不需要你|不准|禁止|不许|能不能不要|可[以]?别|千万别|别想|别不用|不要不用|[不别]再不用|先不不用|不必不用|你别不用|别替我)).{0,26}(?:|)"),
	],
	[ # cancel_all
		RegEx.create_from_string("(?<![a-z])(?:(?=[bcdfn])(?:neither|nothing at all|don't (?:do|) (?:anything|any)|both (?:off|out)|cancel (?:both|everything|all)|forget both|none of (?:them|those|these)))\\b"),
		RegEx.create_from_string("(?:(?=[一两什俩全哪每谁这那])(?:(?:(?=[一两什俩全哪每这那])(?:[两那这]个|两个|全部|俩|一个|[哪每一][个件只台]|什么))[一也]?(?:都|也)[先]?[别不](?:[用要去拿做选动碰]|)|俩都不|谁都别|[哪什]么都[不别]|一个[也都]别))"),
	],
	[ # terminal_withdrawal
		RegEx.create_from_string("(?:^|[,.!?;—] *)(?:(?:(?=[abehjnopsuwy])(?:no|wait|actually|sorry|um|uh|but|except|oh|oops|on second thought|nah|okay|please|just|well|now|hey|yeah))[ ,.!]+){0,4}(?:(?=[bcdfhijklnsuw])(?:don't|do not|i take (?:it|that) back|i changed my mind|i've changed my mind|just kidding|kidding|i'm kidding|i was joking|cancel|cancel that|cancel it|stop|stop it|don't touch (?:anything|it|that)|forget it|scratch that|stand down|leave it|hold still|never ?mind|ignore that|i'll do it myself|i will do it myself|let it be|leave it alone|let's not|undo it|undo that|no thanks|no thank you|skip it|no more|wait|keep it as is|hold it|back off|not anymore|not now))(?:(?=[ !,.])(?: please| for now| after all| now|, please| thanks|[,.! ])){0,9}$"),
		RegEx.create_from_string("(?:[,.!;?…— ]|(?:(?=[一-鿿])(?:然后|现在|但|先|就|再|啊|算了|还?是|忽然|突然|我又))|^)(?:(?=[不今但你先刚哎嗯就我暂真请还这那])(?:不好意思|你|我|请|那个|那|这次|真|就|先|嗯|还是|暂时|今天|但是|不过|哎呀|刚刚|我看|那个))?(?:(?=[不作保停免别取够开当我打换撤收放等算说都])(?:停[一]?下|打住|停手|别[碰动拿管弄做继续去了]|取消|撤销|撤回|收回|撤了|算[啦了吧]|当我没说|别[再要]做|等一下|等等|不用了|不用干了|免了|说着玩|开[个的]?玩笑|都[不别][干用碰动要管]|不想要了|不要了|够了|放着吧|换[个一]话题|作废|保持原样|别当真|我来就好|我[来自己]{1,3}[弄做搞来]|别执行|我反悔了|说错了算了))(?:(?=[ !,.~…一了你先刚吧哈啊啦嘛它就的着而那])(?:(?:(?=[一-鿿])(?:刚才的|那句话|刚刚的|着|一下|就好|它|你|啊|了|吧|嘛|的|啦|哈|先))|[,.!~… ]|而已)){0,8}$"),
	],
	[ # manner
		RegEx.create_from_string("^(?:[ ,]*)?(?!.*(?:(?=[cdinsw])(?:never|not |don't|can't|if i|want to|should i|who ))).{0,32}.{0,40}(?:, (?:please, )?(?:(?=[ijnt])(?:no rush|that's all|that is all|if you can|nothing else|just that|no hurry))| before (?:i|we) (?:leave|go|get back|start))[, .!?]*$"),
		RegEx.create_from_string("(?:\ue000|\ue001)[^,.!?]{0,12}[,!.;](?:如果|要是|假如)(?:可以|方便|有空)(?:的话|就好|就行|就这么办)?[,!.?]*$"),
	],
	[ # stacked
		RegEx.create_from_string("(?:(?=[不先别])(?:[别不]|不用再|不必|不要|先别)).{0,3}(?:不用|先).{0,12}(?:|).{0,10}(?:然后|接着|再|).{0,12}(?:|)"),
		RegEx.create_from_string("(?:\ue000|\ue001|left|right).{0,20}(?: then |, and | followed by | at the same time as ).{0,18}(?:\ue000|\ue001|other one|the other)"),
		RegEx.create_from_string("(?:\ue000|\ue001).{0,6}(?:然后|接着|[，,]再).{0,8}(?:\ue000|\ue001)"),
	],
	[ # reported_predicate
		RegEx.create_from_string("(?<![a-z])(?!(?:(?=[jmnprtwy])(?:no|you|now|just|please|really|me|that|what|the|your|we'd)) )(?:[a-z]{1,24}|) (?:(?=[acdefhnorsu])(?:never |didn't |did not |hadn't |had not |doesn't |has not |don't |regularly |often |used to |couldn't |could not |could |apparently |also |already |actually |nearly |usually |always |still |frequently |finally |eventually )){0,3}(?:(?=[acdefhilmnoprtw])(?:forgot|planned|tried|attempted|managed|wanted|failed|promised|intended|wished|hopes?|expected|agreed|refused|claimed|(?:(?=[aiw])(?:am|is|are|was|were)) (?:(?=[aglprtw])(?:about|ready|planning|learning|going|trying|willing|likely))|needs?|likes?|prefers?|loves?|hates?|remembered|learned|learnt|offered|had|was told|pretended|meant|didn't mean|didn't want)) to (?:[a-z]{1,16} ){0,4}"),
		RegEx.create_from_string("(?:(?=[之从似偶原叫听告好学居平应开忘总昨曾最没第练经老试说过])(?:没学会|学会|学着|练习|试过|曾尝试|开始学|听说|听到|第一次试着|经常|偶尔|平时|老是|总是|总喜欢|过去会|原本想|应该会|从来没|最近在|似乎在|好像在|昨天还|居然想|说过要|忘[记了]|之前还|试图|告诉我要|叫我去))[^,!.?;…]{0,10}"),
	],
	[ # noun_topic
		RegEx.create_from_string("^(?:[ ,]*)?(?:(?:(?=[ahjouwy])(?:hey|well|just|oh|actually|um|uh|wow|yeah|huh))[, .]+)?(?:(?=[amt])(?:the |that |this |my |a |an ))?(?: one)?[,!;. …]+(?:(?:(?=[hosuw])(?:oh|well|hey|um|uh|so|okay|wow))[, .]+){0,2}(?:(?=[acdefhilmtwy])(?:wh(?:(?=[aeioy])(?:at|y|ere|o|en|ose|ich))|how|is|am|are|was|were|could it|can it|has|have|does|do you|did|will it|won't|would (?:it|that|this|you say)|you know (?:why|where|what)|explain|tell me|let me know|talking about|(?:that|this|it|they) (?:(?=[achilnrsuw])(?:is|was|looks?|smells?|has|had|really|seems?|used to|sounds?|costs?|needs?|are|were|has|used))|(?:it|this|that)'s (?!the one|my (?:pick|choice))|(?:first|last) time (?:seeing|i|we)|my (?:(?=[bdfmps])(?:brother|friend|sister|family|partner|mom|dad))|i (?:(?=[fhjlrstuw])(?:heard|thought|saw|remember|wonder|forgot|like|love|was (?:joking|wondering)|just meant|used to))|we (?:saw|had|were)))\\b"),
		RegEx.create_from_string("^(?:[ ,]*)?(?:(?:(?=[哇哎哦啊喔嗯嘿欸诶这那])(?:嗯|哎呀|哦|喔|那个|这个|那只|这只|那个|哇|嘿|诶|欸|啊))[ ,.…]*){0,3}[呢呀啊]*[,!.;… ]+(?:[嗯哦哇嘿呀哎呃哈 ]*[,. ]*)?(?:(?=[一为之什以你几刚只可听咋哪啥太好就开很怎我挺昨有现看真能蛮要说谁还这那随])(?:怎么|咋|还有|还在|一共有|谁|啥|什么|为什么|哪|有.{0,4}(?:么|吗|几|用)|这是什么|几|啥时|你.{0,8}[吗么]|(?:(?=[之以刚昨现])(?:现在|昨天|以前|之前|刚才))?(?:还|能|可以|要).{0,9}(?:[吗么]|几|多少)|那是|这是|我(?:(?=[同哥妈妹姐弟朋爸])(?:爸|妈|哥|姐|朋友|同学|弟|妹))|(?:我)?(?:就是|就|只是)?(?:随口|说着玩|开个玩笑)|(?:(?=[听看还])(?:还|看着|看起来|听着|听起来))?(?:(?=[太好很挺有真蛮])(?:蛮|很|挺|太|真|真是|好像|有点|好[漂可美看大贵新重]))))"),
	],
	[ # answer_head
		RegEx.create_from_string("^(?:[ ,]*)?(?:(?:(?=[acdgijlmnoptuwy])(?:no|um|uh|yeah|yes|okay|ok|well|actually|definitely|i think|just|try|use|choose|please|i'll (?:take|have|pick)|i choose|i want|give me|go (?:with|for)|let's go (?:with|for)|(?:it(?:'s| has) )?got(?:ta| to) be|i'm (?:going|sticking) with|make (?:that|it)|let's (?:(?=[cdgptu])(?:give|get|use|try|do|take|choose|pick))))[, .…]+){0,3}(?:(?:the|that|this) )?(?: one)?(?:$|[,!.…;]| (?:(?=[bfghimopqstw])(?:(?:for|on) (?:the |this |that |a )?(?:(?=[fgmnoprt])(?:one|round|pass|time|go|turn|run|first|now|me|that))|(?:over )?(?:here|there|by the)|gets (?:the |this |my )|(?:would|will|should) be |please|quick|(?:this|that) (?:one|round|time|turn)|(?:one )?(?:more|going|first)|this time|(?:if|when) you ))(?:.*)|'s (?:the one|my (?:choice|pick)))|^(?:[, ]*)?(?:(?:(?=[先只呃哎哦唔啊嗯好对就我挑来没第给行要诶还这选那])(?:嗯|呃|哦|行|唔|啊|诶|哎|那|好|好吧|对|好的|没错|就是|还是|先|要|给|就|只|来|我选|我要|我这|选|挑|第一个选|那就|这回|这次|这个|这件|这块|这只|这本|这台|那把|那件|那台|那只|那本|那根|那条|那一[件台条把只]))[ ,.…]*){0,4}[《【(]?[》】)]?(?:(?=[一个了件份先卷双只台吧呀呗呢哈哟哦啊啦嘛块套好对就张才把支本条来枚架根棵段没瓶盆盏盘种组罐袋辆这那])(?:这|那|一|对|个|[台份把卷张只件本条盆根组支罐段棵袋块枚辆种套架盏瓶盘双]|好了|才对|没错|就[好行它对]|先来|来一[个套件把]|[啦吧哈呢了啊呀呗嘛哦哟])){0,5}(?:[,!…;.](?![好真太像有很]).*|$)"),
	],
	[ # head_disclaimer
		RegEx.create_from_string("^(?:(?=[上之从以刚前当昨那])(?:(?:上一?|上上|那一?|前一?)(?:(?=[关周回场局把次趟轮])(?:轮|次|回|局|场|把|周|关|趟))|刚刚|以前|从前|之前|昨天|上次|前天|当时|刚才))(?:(?=[他你她它我的])(?:(?:(?=[一-鿿])(?:的|我|我们|你|你们|他|她|他们|它))|))*[^,;!.]{0,12}(?:|).{0,32}(?:(?=[一之了以完已得的着过])(?:[过得着了完]|以前|的时候|之后|已经|之前|一下))[^,;!.]{0,16}[!.?]*$"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[ahmnosty])(?:she|he|they||somebody|someone|nobody|(?:(?=[amoty])(?:that|the|a|my|our|your)) [a-z]{1,20})) (?:(?=[dhnsw])(?:never |did not |didn't |wouldn't |shouldn't |would not |hadn't |hasn't |haven't |won't |don't |doesn't |does not |do not ))(?:(?:(?=[aenortu])(?:ever|usually|normally|often|always|really|actually|even|exactly|typically)) )?(?:(?:(?=[aeilmnoprstw])(?:ask|tell|want|mean|say|order|send|allow|need|expect|promise|recommend|think|intend|suggest|advise|agree|plan|propose|like|remember|recall))[a-z]* )"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[belpu])(?:previously|last (?:(?=[gmrstwy])(?:round|time|year|game|shift|season|month|week))|earlier (?:on|today)|back then|used to)) .{0,30}(?:|)"),
		RegEx.create_from_string("^(?:(?=[他咱她我])(?:我|他|他们|她|咱们|我们|))?(?:(?=[估大好想感猜觉认记说])(?:觉得|认为|记得|感觉|猜|估计|想起|好像|大概|说过))(?:(?=[从似可大好已都])(?:好像|可能|已经|大概|都|从来|似乎))?(?:没(?:有)?|不(?:(?=[会可必是用能要需])(?:用|要|能|必|是|会|可能|需要))|无须).{0,16}"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[histwy])(?:i|we|he|she|they|you|)) (?:(?=[dn])(?:never|don't|do not|doesn't|didn't)) (?:really )?(?:(?=[anotu])(?:normally|often|typically|usually|always)) .{0,19}"),
	],
	[ # independent_withdrawal
		RegEx.create_from_string("(?:^|[ ,;…!.])(?:[ ,]*)?(?:(?:(?=[ahjnoprw])(?:oh|no|nah|actually|okay|all right|well|right|just|please|wait|hang on|hold it))[ ,;.!]+){0,3}(?:(?=[cdfhilnrstuw])(?:(?:(?=[cdfirstuw])(?:scrap|cancel|drop|strike|scratch|forget|take back|disregard|withdraw|undo|retract|ignore|skip|ditch)) (?:(?:(?=[a-z])(?:what i (?:just |already )?(?:said|asked(?: for)?|requested|told you)|(?:that|this|the|my)(?: (?:last|previous|earlier))?(?: (?:one|request|[a-z]+))?|(?:that )?i (?:ever )?(?:asked|said (?:anything|something|it)))))|never ?mind|stop (?:right )?now|hold it|let's (?:skip|forget|drop) it))(?:[, ]+(?:(?=[afprt])(?:|please|thanks|for now|after all|right now|actually|all of it))){0,3}(?:[.,;!.…]+ *(?:(?:(?=[aghilmnpstwy])(?:i|we|it|that's|he|she|you|they|there|the|my|let's|let me|something|probably|wrong|no|not|too|sorry|thanks|it's|gotta|got|all|need|that))(?:[a-z ',-]{0,74})?))?[.,!… ]*$"),
		RegEx.create_from_string("(?:^|[,;!.…])(?:(?=[你先可就我暂现还这那都])(?:我看|那个|还是|先|现在|你|这回|暂时|可以|就|都)){0,3}(?:(?=[不先])(?:不必|不需要|不用|不要|先不|不想|不准))[^ ?!.;,…]{0,9}[了啦咯吧哈啊](?:[,;!.…](?:(?=[你保先咱够太就已怕我挺暂有没现留等算谢这那都马])(?:这样|我|等|都|有|现在|算|留|那就|就|谢|先|咱|已经|没|没事|保持|够|你|太|暂时|挺|怕|马上))[^?]{0,28})?[。.!, …]*$"),
	],
	[ # other_objects
		RegEx.create_from_string("(?:|).{0,11}[,.;!… ]+(?:(?=[其别剩])(?:其余|剩下|其它|其他|别))(?:(?=[几的那])(?:的|那些|几个|那几件|那些东西))?(?:(?=[不先就暂都])(?:都|先|就|暂且|暂时|不用|先别)){0,3}(?:(?=[不先免别放留算])(?:不(?:(?=[做动弄必理用碰管要])(?:要|用|动|管|做|弄|必|理|碰))|别(?:管|动|弄|碰)|放(?:着|一放|放)|先不管|算了|免了|留着))[了啦吧哈啊]*[. ,!…]*$"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[dfils])(?:leave|ignore|forget|don't touch|don't bother with|skip)) (?:all )?(?:the )?(?:other ones|rest|others|everything else)(?: alone| as is| for now| please)*[. ,!…]*$"),
	],
	[ # revoke_choice
		RegEx.create_from_string("(?:[的吧啊那一只把个件 ,!…;.]*)(?:[诶哎啊嗯呃哦唔不]*不是[, ]+|(?:(?=[不哎哦啊搞改等说选错])(?:哦不|不(?=[ ,!…;.])|不不|哎不|啊不|等等?|不对|等会儿?|等一下|错了|啊不是|说错了|选错了|搞错了|改口|哎不是))[ ,!…;.]*(?:(?=[就应我挑换改是来要还选])(?:换|改|来|要|就|选|挑|换成|改成|是|我的意思|我(?:要|想|说|指)|还是|我选|应该|改选)))[^]{0,18}"),
		RegEx.create_from_string("(?:(?=[不先别放])(?:不(?:是|要|想)|别|不要|不用|先不|放弃))(?:(?=[做刚弄挑用要这选那])(?:要|选|挑|用|弄|做|那个|那台|那样|这次|刚才说的))?.{0,14}(?:(?=[反应我换改来用要选])(?:我(?:(?=[想指要说选])(?:说|要|指|选|想))(?:(?=[找挑的看要说选])(?:说|要|的|找|看|挑|选))*是|换成|改选|改成|应该是|应该用|换一个|来|换|用|选|要|反过来|我指))"),
		RegEx.create_from_string("(?:.{0,28}.{0,48}|.{0,18}(?:(?=[aeimorsuw])(?:wait|sorry|meant|actually|oops|rather|instead|er,|uh,)).{0,24})[,.!;… ]+(?:(?=[dfilns])(?:not|instead of|don't|skip|forget|leave)) (?:the |that |this )?(?: one)?[ ,!.…]*$"),
		RegEx.create_from_string("[.!?,;… ]+(?:no[.,! ]+){1,3}(?:(?:(?=[cdfilnos])(?:leave|skip|forget|scratch|ignore|not|drop|disregard|cancel|omit)) (?:that|it|that one|this one)(?: alone| out| now)?[.!?,;… ]+)(?:.{0,15} )? (?:the |that |this )?"),
		RegEx.create_from_string("(?:i (?:(?=[impw])(?:was going|meant|intended|planned|wanted)) to (?:(?=[achpst])(?:say|ask for|have|take|choose|pick)) ).{0,16}.{0,14}(?:(?=[cgilmpt])(?:(?:(?=[a-z])(?:give me|let's do|i'll take|make (?:it|that)|go with|pick|choose|try))|)) (?:the )?(?: instead| this time| after all| please)*[.! ]*$"),
	],
	[ # deictic_answer
		RegEx.create_from_string("(?:^|[ ,.])(?:please )?(?:(?=[cdgilptu])(?:use |pick |do |give me |try |i'll take |choose |let's (?:try|do) |i mean |go with ))?(?:(?:(?=[a-z])(?:(?:the )?same (?:one|thing) as (?:last time|before)|the one (?:(?=[bfio])(?:i (?:(?=[chmpsu])(?:mentioned|pointed|meant|had|used|said|chose|picked))|over there|from (?:before|earlier)|back there|in (?:there|here)))|(?:that|this) (?:one|there|[a-z]{2,20}(?: one)?[, .!]*(?:you know|please|from (?:earlier|before))))))(?:[ ,!…;.?]|$)"),
		RegEx.create_from_string("(?:(?=[他你她我])(?:我|你|他|她|))(?:(?=[刚头手拿指旁桌脚说跟身边那面])(?:手[上里头中]|边上|旁边|刚才指的|说的|拿着的|指着的|那边|脚边|跟前|面前|桌上|身上|头上))(?:的)?(?:这|那)(?:一|几)?[个台份把卷张只件本条盆根组支罐段棵袋块枚辆种套架盏瓶盘双匹]"),
		RegEx.create_from_string("^(?:[ ,]*)?(?:(?=[和就照跟还])(?:跟|和|还跟|还和|就照|就跟|照))(?:(?=[上之刚原昨])(?:之前|刚才|上回|上次|原来|昨天))(?:的|一样)"),
	],
	[ # count_left
		RegEx.create_from_string("(?:first|1st) (?:one )?(?:counting )?(?:from|on) (?:the |your |my )?left\\b"),
		RegEx.create_from_string("从左(?:(?=[侧头手边面])(?:边|侧|面|手|头))?(?:向|到|往)?右?[数起算边]*第?[一1](?![0-9])"),
	],
	[ # count_right
		RegEx.create_from_string("(?:first|1st) (?:one )?(?:counting )?(?:from|on) (?:the |your |my )?right\\b"),
		RegEx.create_from_string("从右(?:(?=[侧头手边面])(?:边|侧|面|手|头))?(?:向|到|往)?左?[数起算边]*第?[一1](?![0-9])"),
	],
	[ # edge_answer
		RegEx.create_from_string("(?:(?=[偏最正贴靠])(?:最|靠|偏|正|贴着))[左右](?:(?=[一侧头手方的端第起边那面])(?:边|侧|手|头|面|端|方|起|那|第|的|一))"),
		RegEx.create_from_string("(?<![a-z])all the way (?:on|over|to|over on) (?:the |your |my )?(?:left|right)\\b"),
	],
	[ # withdraw_speech
		RegEx.create_from_string("(?:\\A|[ ,!?.;…—])(?:forget|ignore|disregard) (?:that )?i (?:ever )?(?:spoke|said (?:it|anything|something)|asked)(?:[, ]+(?:thanks|please))?[ !?.…]*\\Z"),
	],
	[ # trailing_veto
		RegEx.create_from_string("(?:\\A|[ ,!?.;…—])(?:(?:(?=[abhjnopsuw])(?:please|just|hey|actually|sorry|oh|nah|nope|no|on second thought|wait|okay|well|um|uh|but|hang on))[ ,.!]+){0,3}(?:(?=[cdfhilnopsuw])(?:(?:wait|hold|hang)(?: on| up)(?: (?:a |one )?(?:(?=[bms])(?:moment|sec|second|minute|bit)))?|(?:(?=[cdfipsuw])(?:skip|cancel|forget|ignore|scratch|disregard|drop|undo|withdraw|stop|pause))(?:(?=[ ])(?: it| this| that| everything| those| both| (?:the |my )?(?:last|previous|whole) (?:(?=[bcoprt])(?:one|bit|part|request|thing|order|command))))|(?:on second thought|nah|nope)[, ]+(?:no(?: thanks)?|(?:i'm |we're )?(?:all )?(?:good|fine|ok|okay))|i(?:'ve| have)? (?:take|took|am taking) (?:it|that|everything) back|i(?:'ve| have)? changed my mind|leave (?:(?=[beit])(?:it|that|them|both|things|everything)) (?:alone|be|as is|where (?:it is|they are))|ignore me|cancel|wait|stop|never ?mind|(?:don't|do not)(?: (?:do (?:that|it|anything)|bother|touch (?:that|it|anything)))?))(?:[, ]+(?:(?=[afinpt])(?:now|for now|for the moment|please|thanks|after all|(?:it(?:'s| is)|that's) (?:fine|okay|ok)|(?:i'll|i will) (?:do|handle) (?:it|this|that)(?: myself)?))){0,3}[ !?.…]*\\Z"),
		RegEx.create_from_string("(?:\\A|[ ,!?.;…—]|了|吧|只|个|把|(?<!其余)(?<!剩下)(?<!其他)(?<!其它)(?<!别)的)(?:(?:(?=[不停先其别哎就等算请还那都])(?:哎呀|哎|那个|算了|算啦|停|等等|等下|等会儿?|不对|不用|别了|不急|不|先|还是|就|都|其实|请))[, ]*){0,4}(?:(?:(?=[今先暂现还这])(?:先|暂时|现在|这次|今天|这回|还是))?(?:(?=[上不交停先刚前剩我打放没给这])(?:停{1,4}(?:(?=[一下住手])(?:下|一下|一停|住|手))?|打住|先不动|没事(?:了|啦)|先?放(?:在)?(?:(?=[一原回着这那])(?:这|那|这边|那边|原处|一边|那里|这里|回去|着))(?:儿|里)?|不(?:(?=[必用要需麻])(?:要|用|必|需要|麻烦))(?:(?=[了你做动啦帮])(?:了|啦|做了|动了|帮了|你了))|(?:这件事|剩下的|这次)?(?:交)?给?我(?:来|自己|自己来)(?:(?=[做办动处就弄搞])(?:就行|就好|就可以|动手|处理|搞定|弄|办|做))|我(?:又|已经)?(?:反悔|改(?:了)?主意|改变主意)|(?:刚刚|刚才|前面|上面)(?:的|说的|那句|我说的)?(?:就|都)?当我没说))[了啊哈啦吧哦呀嘛呢呗]{0,3}|别(?:(?=[做动去弄忙拿碰管继])(?:继续|去|动|拿|忙|做|弄|碰|管))(?:了|啦)?)[ !?.…]*\\Z"),
	],
	[ # withdraw_now
		RegEx.create_from_string("(?:^|[,;.!?…—] *)(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?=[bcdfhijklnpstuwy上不之先刚别前就暂现目还这])(?:(?:(?=[a-z])(?:(?:please |just |you (?:can|may) )?(?:(?=[cdfistuw])(?:scratch|strike|forget|cancel|drop|ignore|withdraw|take back|disregard|undo)) (?:(?=[imtw])(?:it all|that one|that order|my (?:previous|last|earlier) (?:(?=[cimor])(?:instruction|request|message|order|command))|what i (?:just )?(?:said|asked)))|(?:no[, ]+)?(?:keep|leave) (?:(?=[beit])(?:both|everything|things|them|it)) (?:as (?:it is|they are)|where (?:it is|they are)|alone)|(?:i would|i'd) rather not (?:do|have|try) (?:this|that|it)|(?:you can )?(?:stand down|hold off|hold up|back off)|(?:let's|we (?:can|should)|please) (?:skip|drop|forget|ditch) (?:this|that|it|the whole thing)|(?:no need to|don't bother)(?: | with| to)? (?:anything|either|either of them)))|(?:(?=[一-鿿])(?:(?:(?=[暂现目这])(?:暂时|现在|目前|这回|这次))?(?:先|还是|就先)?(?:(?=[不先别])(?:不麻烦你|不劳烦你|不查了|不做了|不用帮忙|别忙了|别管了|先放一放|别继续|不继续))|(?:(?=[上之刚前])(?:刚才|刚刚|前面|之前|上面))(?:说的|的)?(?:(?=[话那])(?:话|那[句个条项次]|那个要求|那件事|那道命令|那条要求))(?:就|先|全都)?(?:(?=[不作取撤收算])(?:算了|作废|不算|撤回|收回|取消))))))(?:[ ,]+(?:(?=[aefilpr])(?:for now|after all|right now|please|entirely||let me think(?: about it)?|i(?:'ll| will) do it)))*(?:[了啦吧哈啊哦呀]*)(?:[, ]+(?:(?=[我等辛])(?:|等我回来|我再想想|我再想一想|我来就好|辛苦了)))?[ !?.…]*\\Z"),
	],
	[ # conditional_effect
		RegEx.create_from_string("(?<![a-z])(?<!you )(?:(?=[cdhimsw])(?:would|could|might|can|will|does|did|should|is|was|has)) (?:(?:(?=[amty])(?:the |a |an |your |my ))(?:|)|[a-z]{2,24}ing (?:the )?| (?:the )?)(?:[, ]|$)"),
		RegEx.create_from_string("(?<![a-z])(?:(?=[adhist])(?:(?:(?=[a-z])(?:i(?:'d| would) like to know|i (?:wonder|was wondering) (?:why|when|whether)|i wonder if|are you (?:sure|aware)|do you remember))|(?:he|she|they|) (?:(?=[aoptw])(?:promised|offered|agreed|wanted|tried)) to))\\b"),
		RegEx.create_from_string("(?:(?:(?=[代咋在好怎是有用还长])(?:有几|有多|有没|是不是|有没有|有哪些|怎么样|是啥|咋样|在哪儿|好不好|还在不在|用了多久|代表什么|长什么样)).{0,9}[?么吗呢]?|(?:(?=[不想记])(?:不清楚|想知道|记不清|记不起来|想不起来)).{0,10})[!?.]*\\Z"),
		RegEx.create_from_string("(?:这|那|哪)(?:[句段行条]|个词)(?:(?=[命字指提文消要话])(?:话|字|消息|指令|命令|文字|提示|要求)).{0,16}.{0,20}(?:[么吗嘛?]|对不对)"),
		RegEx.create_from_string("(?:(?=[万举假如比要设])(?:要是|如果|假设|假如|万一|设想|举例|比方))(?:(?=[你叫可我有给要让])(?:我|你|有|让|叫|要|给|可以||)).{0,48}"),
	],
	[ # offer_choice
		RegEx.create_from_string("(?:(?=[ !,.?cdghijlmoprst…先定就帮想拿指挑换整来用给要试说还这选那])(?:(?:^|[ ,.!?…])(?:[ ,]*)?(?:(?=[jmt])(?:that |this |the |just |maybe |the one ))?(?:|left|right)(?: one)? (?:(?:(?=[a-z])(?:(?:would|will|should|could) (?:do|be (?:(?=[fgnp])(?:nice|great|fine|good|perfect)))|(?:sounds?|works?|looks?|seems?) (?:(?=[bfglpr])(?:for me|like (?:a plan|a good (?:option|choice))|right|fine|good|great|perfect|best))|is (?:the one|fine|my (?:pick|choice)))))|(?<![a-z])(?:(?=[cdghilmops])(?:(?:(?=[gls])(?:go|going|stick|sticking|let's go)) (?:with|for)|i(?:'d| would| will|'ll)? (?:(?=[clmptw])(?:like|prefer|take|pick|choose|want|mean))|get(?: me)?|give(?: me)?|choose|pick|i say|how about|make (?:it|that)|only|do|do me|let's (?:try|do|take|pick))) (?:(?=[ajt])(?:the |just |this |that |a ))?(?:(?=[cfno])(?:|one\\b|nearest|closer|further|farther|farthest|closest))|(?:(?=[一-鿿])(?:(?:(?=[就帮想指挑换来给要说还这选那])(?:选|挑|要|指|说|换|想|给我|帮我|来|还是|那就|就先|这回|这次))(?:(?=[一就指是来用的要选])(?:的|是|来|一下|就|选|用|要|指))(?:(?=[一个只把这那])(?:那|这|个|只|把|一))?(?:了|呀|吧|啊)?|(?:(?=[先定就拿挑换整来用给要试还选那])(?:选|挑|要|用|拿|给我|整|就|来|先|还是|那就|定|试试|换成))(?:(?=[这那])(?:这个|那个|这把|那把|这只|那只))?(?:[ ,.!]|了|吧|优先|就|好|$)))|(?:一个|那[个件只把]|这[个件只把])?(?:(?=[也优先准可听好就得最正没行麻])(?:就[够好可行对它是]|也[行成好可]|最好|麻烦了|优先|先[来试拿]|听[着起]来?[挺还不很]|好啦|得了|行了|正好|准没错|可以|没错))|(?:\\A|[ ,.!?…])(?:[ ,]*)?(?:(?=[jot])(?:the |that |this |just |only |one ))?(?:(?: one)?|那一?[个件只把]|这一?[个件只把])(?:[, .!]+(?:(?=[fipt就拜谢麻])(?:(?:(?=[a-z])(?:then|it is|this time|please|first|for me|for now|thanks|thank you))||就它了|麻烦了|拜托了|谢谢))){0,3}))[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?:(?=[只就我挑换本给要请这选那])(?:就是|这次是|就它|那就是|我说的就是|本轮是|就那|只要|请选|选|挑|要|就|给我|换给我|这两|那两))[^,.!?]{0,9}(?:(?=[一了优吧呀呢啊就才那都])(?:吧|啊|呀|呢|都要|了|优先|才对|一个|那只|就行)){0,3}|(?:(?:(?=[cgilpst])(?:pick|choose|take|select|get|give me|i choose|i mean|i want|i'll take|let's do|go with|let's go with)) )?(?:the |this |that |a )? (?:(?=[abinouw])(?:in|at|behind|below|on|by|next to|under|over|beside|between|with|inside|outside)) (?:the |a )?[a-z -]{1,22})[ !?.…]*\\Z"),
	],
	[ # progress_report
		RegEx.create_from_string("(?:^|[ ,.!?])(?:(?:(?=[一-鿿])(?:(?:你|您)(?:(?=[们刚已是现还这])(?:们|现在|刚才|这会儿|还|是不是|已经)){0,3}(?:正?在|开始|准备好).{0,12}.{0,16}(?:(?=[?么吗呢嘛没])(?:么|没|吗|[嘛呢]|\\?))|(?:(?=[估似好看])(?:似乎|好像|看来|看起来|估计))?(?:(?=[不无没])(?:没法|没办法|不能够|不方便|无法|不可能|不具备)).{0,9}))|(?:(?:(?=[a-z])(?:do you (?:(?=[hlprt])(?:like|prefer|love|think|recall|remember|hate))|i (?:swear|believe)|(?:you )?think (?:the )? (?:(?=[cimw])(?:is|may|could|might|will))|(?:are|were) you (?:currently |still |just )?))) )"),
	],
	[ # property_statement
		RegEx.create_from_string("(?<![a-z])(?:(?:(?=[a-z])(?:(?:(?=[at])(?:that|this|the|a|an)) [a-z ]{1,30}(?:(?=[binou])(?:of|on|in|under|near|by|next to|below)) (?:the )? (?:(?=[fhilsuw])(?:looks?|is|was|sounds?|feels?|has|used to))|(?:i|we) (?:really |(?:(?=[ajkqs])(?:quite|kind of|kinda|sort of|absolutely|just)) )?(?:(?=[ahlmnrs])(?:like|love|hate|adore|noticed?|remember|saw|miss|admire)) (?:the [a-z ]{1,24} (?:on|of) )?(?:the )?))|[a-z]{2,24}ing (?:the )? (?:(?=[cimsw])(?:would|could|might|will|can|should|is|was)) )"),
		RegEx.create_from_string("(?:[的上里这那边面]*)(?:.{0,8}(?:(?=[不似变听在坏太好居掉摸有漏看真竟裂褪闻])(?:看[起着上]|听起|听着|摸[起着]|闻[起着]|真[香漂美可好难特亮重旧棒绝大有酷]|好[看酷帅香萌美绝可爱]|太[香美贵便重沉旧大响长矮慢轻亮好]|好像|似乎|好[看美重]极了|有点|居然|竟然|有些|漏水|坏了|褪色|裂了|掉色|变色|在响|在动|不见了)))"),
		RegEx.create_from_string("(?: one)? (?:(?=[bcfhilnrstw])(?:is |was |has |had |looks? |feels? |sounds? (?!(?:good|fine|right|great)\\b)|smells? |seems? |reminds? |belongs? |tastes? |needs? |costs? ))"),
	],
	[ # renewed_request
		RegEx.create_from_string("(?:\\A(?:wait (?:a (?:sec|second|minute)|one (?:sec|second|minute))[, ]+)?|[.!?;…] *)(?:(?:(?=[ahnow])(?:|hey|okay|now|actually|well))[ ,]*){0,2}(?:(?:(?=[clpw])(?:please|(?:can|will|would|could) you(?: please)?|let's|could i (?:ask|trouble) you to|can i get you to|would you mind)) (?:just |now |quickly |also )? (?:the |that |this |a )?(?: (?:(?=[afnprtw])(?:again|for me|for us|please|first|now|today|real quick|right away|as well|when you can)))*|(?:(?=[劳拜方能请麻])(?:请|麻烦|拜托|劳驾|劳烦|能否|能不能|能不能请|方便|能麻烦))(?:你|您)?(?:(?=[一也先再将帮把替来给能请顺])(?:来|先|顺便|再|也|替我|给我|帮忙|帮我|帮我们|帮咱们|给我们|替我们|把|将|能|请|一下)){0,6}(?:(?:(?=[一下个那])(?:一下|下|个|一遍|一眼|那只|那个|那把|那份))?|(?:(?=[也先再给顺])(?:也|先|再|给我|给|顺便))?)(?:(?=[一下了可吧呀呗哈啊啦嘛好成行])(?:一下|下|一回|好|了|吧|哈|呗|啊|呀|嘛|啦|好吗|成吗|可以吗|行吗|行不)){0,4})[ !?.…]*\\Z"),
	],
	[ # polite_framing
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?=[劳另帮拜记请还顺麻])(?:顺便|顺手|另外|还要|麻烦|请|帮忙|帮我|劳烦|拜托|记得))(?:[你您我了呀先也帮忙就下把用再请 ,]{0,10})(?:[给还也都再先去顺便帮忙]{0,4}|[一下那这只个把台张]{0,5})(?:了|一下|好){0,2}[吧哈啊呀呗啦嘛][ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?:(?=[a-z])(?:any chance (?:of |you (?:could|can|would) )|could i (?:ask|trouble|bother) you to |(?:i'd|i would) (?:really )?appreciate it if you (?:could|would) |(?:could|can) you (?:do me |do us )?a (?:quick )?favou?r and )))(?:just |please |possibly )? (?:the |that |this )?(?:[, ]+(?:(?=[afinopt])(?:please|if possible|thanks|thank you|for (?:me|us)||this time|now|once more|again)))*[ !?.…]*\\Z"),
	],
	[ # narrow_reply
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?=[ijlopt])(?:just |only |the |i'll take |i want |let's (?:do|try|go with) |please )){0,3}(?:(?: one)?|(?:one )?(?:to (?:your|my|the) (?:left|right)|(?:nearest|closest|furthest|farthest)(?: to| from)? (?:you|me)))(?:[, .!]+(?:(?=[acfinpt])(?:(?:(?=[a-z])(?:(?:if (?:it(?:'s| is)|that(?:'s| is)) (?:(?=[afo])(?:okay|ok|fine|all right|alright))|if (?:you (?:could|can)|possible|you don't mind|that's doable))|nothing else|no others|and no other|for (?:me|now)|please|thanks|thank you|appreciate it))||(?:i'm )?curious (?:what|how) [a-z ]{1,27})))*[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?:(?=[先劳就我拜给要请还这选那麻])(?:这回|那就|就|要|我要|那|先|还是|那个|那只|那把|这把|这个|这只|我选|我指的是|我挑|我想要|我说的是|选|请|给我|麻烦|拜托|劳驾))[, ]*){0,4}(?:|(?:(?=[一-鿿])(?:(?:(?=[偏右在左最正靠])(?:最|在|靠|左手|右手|正|偏)){0,2}(?:左|右)[手边侧面方的头]*(?:(?=[这那])(?:那个|那只|那件|那台|那把|那边|那种|这一只|这个|这个的))?|(?:离|靠|最靠)[你我](?:(?=[最近远那])(?:最近|最远|那只|最近的|近一点|远一点|近一些|远一些))(?:的|那个)*)))(?:(?=[吧呀呗哈哦啊啦好就的这那])(?:[的啊吧呀哈啦呗哦]|那个|好了|就好|这一只|那一只|那一个)){0,5}(?:[,! ]+(?:(?=[其别剩谢辛麻])(?:|(?:(?=[一-鿿])(?:谢谢[你您啦啊]*|辛苦[你您啦啊了]*|麻烦了|(?:(?=[其别剩])(?:别的|其他的?|其它的?|其余的?|剩下的?))(?:都|就|先|暂时)*(?:(?=[不别放算])(?:不要|不管|不用管|不用|放着|别动|算了))[了吧啊]*)))))*[ !?.…]*\\Z"),
	],
	[ # final_repair
		RegEx.create_from_string("[^]{0,25}(?:(?=[cimostw不其口哦嘴应我打抱按换搞改认让说还选重])(?:(?:(?=[一-鿿])(?:口误|说岔|说拧|嘴瓢|选错|按错|说错|搞反|认反|打错|搞错|让我重选|重来|重新选|选反|抱歉|不好意思|不对|哦不|我的意思是|其实我想|我想说|我指的是|我选的是|我要的[是就]|应该是|还是换|改主意|换成|改成|改选))|\\b(?:(?=[cimostw])(?:sorry|i (?:meant|mean)|my (?:mistake|bad)|wrong (?:way|one|order|item)|oops|whoops|correction|change (?:my (?:choice|pick)|that|it) to|on second thought|make (?:that|it)|the other way (?:round|around)))\\b))[^]{0,28}(?:[ ,]*(?:(?=[ioprt吧呀啊就才那])(?:(?:(?=[一-鿿])(?:那个|那把|那一只|吧|呀|啊|才对|才是|就好))|instead|please|thanks|rather|one|)))*[ !?.…]*\\Z"),
	],
	[ # counted
		RegEx.create_from_string("第[ ]*(?:[一二两三四五六七八九十百零〇]+|[0-9]+)(?![一二两三四五六七八九十百零〇0-9]|次|天|(?:(?=[关回场局段组轮])(?:场|轮|回|组|关|局|段))[了啦啊呵吧哈][,.!…])|(?<![a-z0-9])(?:[0-9]+(?:st|nd|rd|th)|(?:(?=[a-z])(?:(?<!a )(?<!one )second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth|twentieth)))(?![a-z0-9]| (?:(?=[aglt])(?:time|ago|later|thought|thoughts|guess))\\b)"),
	],
	[ # order_left
		RegEx.create_from_string("(?<!往)(?<!向)(?<!到)从?左(?:(?:(?=[一-鿿])(?:起|(?:(?=[侧头手边面])(?:边|侧|手|面|头))?(?:往|向|到)右(?:数|看|算)?|(?:(?=[侧头手边面])(?:边|侧|手|面|头))?(?:数|算)(?:起|过来)?)))"),
	],
	[ # order_right
		RegEx.create_from_string("(?<!往)(?<!向)(?<!到)从?右(?:(?:(?=[一-鿿])(?:起|(?:(?=[侧头手边面])(?:边|侧|手|面|头))?(?:往|向|到)左(?:数|看|算)?|(?:(?=[侧头手边面])(?:边|侧|手|面|头))?(?:数|算)(?:起|过来)?)))"),
	],
	[ # literal_second
		RegEx.create_from_string("(?:(?=[aghjosw])(?:a|one|just a|wait a|spare a|give me a|hold on a)) second(?:[,.! ]|$)"),
	],
	[ # transit
		RegEx.create_from_string(" (?:(?=[not])(?:this|the next|next|the last|our next|our last)) stop[ !?.…]*\\Z"),
	],
	[ # spoken_veto
		RegEx.create_from_string("(?:^|[,;.!?…— ]+)(?:(?:(?=[ajnopruw])(?:wait|nope|oh|actually|never mind|nah|no|okay|um|please|really|just))[, ]+){0,3}(?:(?=[dhijklmnostw])(?:i (?:didn't|did not|don't|do not) mean (?:it|that|that request)|i(?:'ll| will) (?:do (?:that|it)|handle (?:that|it)|take (?:that|it) from here)(?: myself)?|let(?:'s| us) not(?: do (?:that|it))?|(?:just |only |i(?:'m| am| was) (?:just |only )?)?(?:kidding|joking|messing (?:about|around)|teasing)|(?:don't|dont|do not)(?: (?:(?=[cdmst])(?:touch|do|move|try|take|change|start|continue|make))(?: (?:(?=[ait])(?:that|it|this|a thing|anything)))?)?|(?:wait|hang on|hold on)(?: (?:a |one )?(?:sec|second|moment|minute))?|stop|no more|no thanks|never ?mind|scrap (?:it|that)))(?:[ ,]+(?:(?=[afnoprty])(?:(?:(?=[a-z])(?:again|please|now|yet|for now|anymore|thanks|thank you))||though|really|actually|after all|okay|fine|right now))){0,3}[ !?.…]*\\Z"),
		RegEx.create_from_string("(?:^|[ ,!?;.…—])(?:(?:(?=[不你先别哎就暂现等算请还这那都])(?:等等|不|不用|算了|算啦|先|那|暂时|还是|别|就|请|哎|哎呀|都|现在|你|这次))[, ]*){0,4}(?:(?=[不住停别开我打搁放没说逗闹])(?:(?:(?=[我])(?:我|我只|我就是|我是|我只是))?(?:(?=[开没说逗闹])(?:说错了|开玩笑|开个玩笑|说着玩|说说而已|闹着玩|逗你玩|逗你呢|没说要你[做弄拿动管碰]|没让你[做弄拿动管碰]))|住手|打住|停手|停|别|别忙|不要|不用|不必(?:麻烦)?|不要[动管碰弄做]|搁着|放着|不要再[动管碰弄做]|别再[动管碰弄做]))(?:(?=[了吧呀呢哈啊啦嘛就玩的着而])(?:着|玩|就好|就行|而已|的|呢|啦|哈|啊|吧|呀|嘛|了)){0,4}(?:[, ]*(?:谢谢|麻烦了|))?[ !?.…]*\\Z"),
	],
	[ # speech_source
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?=[dhimstwy])(?:did (?:(?=[histwy])(?:you|she|he|they|we|i)) (?:ever |really |just )?(?:say|tell|give|ask)|(?:(?=[hmstwy])(?:she|he|they|we|you|(?:my|the) [a-z]{1,18})) (?:(?=[abcimostw])(?:suggests?|suggested|insists?|insisted|ordered|asked|believes?|wanted|mentioned|claims?|claimed|says?|said|thought|thinks?))|i (?:never|didn't|did not) (?:(?=[ast])(?:say|said|ask|asked|tell|told))|i (?:asked|wanted|told|need) (?:(?=[hst])(?:her|him|them|somebody|someone)) to|do not(?: |,)(?=|)))(?= ||)"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?:[一-龥]{1,5}|)(?:(?=[上之刚当])(?:刚|刚才|刚刚|上次|刚刚还|之前|当时))?(?:(?=[以叫告对建提曾表让说问])(?:问了?我|对[我你他她]说|说过吗|说[你我他她]?要|建议|表示|曾说|以为|提议|告诉我|(?<!没)说(?!的)[, :]*|让你|叫你))|(?:(?=[他你假千她如我是])(?:我说过吗|假如|如果|是否|我不希望你|是不是你说|你是不是说|千万不要|他要|她要|我听说)))[^]{0,48}(?:|)"),
	],
	[ # withdraw_turn
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?:(?=[停先慢等])(?:等一下|等一等|等会儿?|等下|等等|停一下|等我一下|慢着|先等等|停|停停))[ ,.!…]*)?(?:(?=[今先暂现这])(?:先|暂时|现在|这回|今天|这次|暂且))?(?:(?=[不别甭])(?:别|甭|不要|不用|不必|不))(?:(?=[再去帮忙急把替给])(?:急着|再|去|忙着|急于|给我|替我|帮我|把))?(?:)?[了啦哈啊吧]*(?:[,! .…]+(?:我|让我|等我|先让我)(?:(?=[先再得想来自要还])(?:还|先|再|自己|想|要|得|来)){0,3}(?:(?=[决听弄想查比看考试问])(?:想|看|问|弄|听|查|比较|弄清楚|决定|考虑|试))[^]{0,42})?[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?=[cilps])(?:let's |let us |(?:can|could|shall|should) we (?:just )?|please |i(?:'d like| want) to ))?(?:(?=[acdfprsw])(?:scrap|scrub|cancel|call off|forget|drop|abandon|scratch|ditch|skip|retract|withdraw|put off|pass on)) (?:(?=[aceijlmoprtw])(?:it|that|this|everything|the whole thing|(?:that |the |my )?(?:last |previous |whole |entire )?(?:(?=[cijloprt])(?:idea|thing|plan|request|order|command|choice|one|job|task|lot))|about (?:that |this |it |it all |doing | |[a-z]+ing )?(?:(?=[aeit])(?:any(?:thing)?|every(?:thing)?|it|that|this|the whole thing))))(?:[, ]+(?:(?=[afopt])(?:(?:(?=[a-z])(?:altogether|after all|for now|for today|please|thanks|okay|ok))|))){0,3}[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?:(?=[这那])(?:这个|那个|这次|这回|))?(?:(?=[这那])(?:|这一步|这件事|这个|那件事|那一步))(?:(?=[先就暂还这])(?:就|还是|暂时|先|这次)){0,3}(?:(?=[不免别略省算跳])(?:免|免掉|不必|省|算|别做|略过|跳过|不用|省掉|不需要|不做|不弄|不干))(?:(?=[了吧呀咯哈啊啦喽])(?:了|啦|吧|哈|啊|咯|喽|呀)){0,3}|(?:(?=[今先暂现这])(?:这次|今天|现在|这回|先|暂时))?不(?:要|用|必)?(?:|[一-龥]{1,4})[了啦])(?:[,! .…]+(?:(?=[不先多谢麻])(?:(?:(?=[一-鿿])(?:先这样|谢谢|谢谢你|多谢|麻烦了|不用了|谢谢啦|谢了))|))){1,2}[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:)?(?:(?=[先就暂还这])(?:就|还是|暂时|先|这次)){0,3}(?:(?=[不免略省跳])(?:免|免掉|不必|省|略过|跳过|省掉|不用|不需要))(?:(?=[了吧呀咯哈啊啦喽])(?:了|啦|吧|哈|啊|咯|喽|呀)){1,3}[ !?.…]*\\Z"),
	],
	[ # recorded
		RegEx.create_from_string("(?:(?=[上前当我那])(?:上(?:一|两|几|个)(?:(?=[周回天星月次趟])(?:次|回|趟|天|星期|月|周))|前(?:(?=[一两些几段])(?:几|一|两|段|些|些个))(?:(?=[个周回天年日时晚次阵])(?:天|年|次|回|阵|周|日|晚|个月|时间))|上周|上个月|那一天|那天我|当时我|我当初))[^,?.!;]{0,30}"),
		RegEx.create_from_string("(?:(?=[书传帖报攻教新日留短聊视记论评说贴])(?:[帖贴]子|[视短]频|留言|记录|新闻|传闻|攻略|教程|说明|日记|书上|报纸|聊天里|记录里|视频里|评论区|评论里|论坛上))(?:上|里|中)?(?:(?=[也他又她就明有还])(?:有(?:人|个)?|他|她|就|还|又|也|明明))?(?:(?=[写告建提教演表讲说])(?:提到|说|写|提过|讲|表示|建议|告诉|教|演示|说过))[^?.!;]{0,36}"),
	],
	[ # unresolved
		RegEx.create_from_string("\\b(?:(?:(?=[a-z])(?:i (?:(?=[cdh])(?:haven't|have not|can't|cannot|don't|do not|can't yet)) (?:(?=[cdkprt])(?:decided|decide|pick|tell|choose|know|remember))|(?:don't|not|still not) (?:really |quite )?sure|i(?:'d| would) need [^.!?]{1,35}to (?:know|decide|see|tell)|can i (?:pick|choose)))) (?:on )?(?:which|what|who)\\b"),
		RegEx.create_from_string("\\b(?:could|would|can|will) you (?:please )?\ue000 (?:one|any) of (?:them|these|those)(?: for me)?[ !?.…]*\\Z"),
		RegEx.create_from_string("(?:(?=[不分忘想搞没看记还])(?:忘了|记不得|不记得|没记住|搞不清|分不清|想不起|不确定|想不起来|不知道|没决定|没想好|没选好|没挑好|没看清|还没选|看不出来))(?:(?=[了到它应挑是究要该选])(?:(?:(?=[一-鿿])(?:它|了|是|到底|该|要|究竟|应该|选|挑))|)){0,4}(?:哪|谁|什么|啥)"),
		RegEx.create_from_string("(?:名[字称]|叫啥|叫[什么谁]).{0,8}(?:(?=[不忘想没记])(?:忘了|没想起|想不起|不记得|记不[得起]))"),
		RegEx.create_from_string("(?:选|挑)(?:这|那)[张只把本块件个条台副].{0,22}(?:我指|我手指|我指着).{0,10}哪"),
	],
	[ # explicit_preference
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?=[amt])(?:the |that |this |my |a ))?(?: (?!is |was |not |never |nothing |or |no |if |nor |only )[a-z][a-z-]{0,15})?(?: (?:will|would|should) (?:work|do|be (?:(?=[fginp])(?:good|fine|great|ideal|perfect|nice)))(?: (?:(?=[fgjnptw])(?:fine|nicely|perfectly|well|great|for me|just fine|this time)))?|(?: is|'s) (?:(?:the (?:one|item) )?(?:that )?|what )i(?:(?=[ '])(?:'m interested in| am interested in| want| wanted|(?:'d| would) like| mean| meant| choose| pick| asked for))|[, ]+(?:(?=[dfinptw])(?:without (?:a|any) doubt|no (?:doubt|question)|if (?:that's|that is|it's|it is) (?:possible|an option|available|allowed)|for sure|definitely|please|thanks)))(?:[, ]+(?:please|thanks|then|))?[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?:(?=[一今咱就应当得想我现直肯要请还这那首麻])(?:那|这回|这次|现在|今天|肯定|当然|还是|那就|首先|直接|就|一定|得|我|咱们|想|要|应该|麻烦|请)){0,6}(?:(?=[决拿挑用给要请选])(?:用|选|挑|拿|选中|选择|要|决定选|请给|给我))(?:(?=[个这那])(?:个|那个|这个|这只|那只|那张|这张))?[《【]?[》】]?)(?:(?=[了吧呀呗哈啊啦嘛最这那])(?:那个|这个|这只|那只|那个吧|那张|这张|呀|吧|啦|哈|啊|嘛|呗|了|最好)){0,3}(?:[,! ]+(?:(?=[拜谢辛麻])(?:谢谢|麻烦|辛苦|谢啦|拜托))[了你啦哈啊]*|[,! ]+)?[ !?.…]*\\Z"),
	],
	[ # plain_spatial
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?=[gipw])(?:(?:i'll|i will|we'll|we will) (?:have|take|go for|choose)|i (?:choose|want|pick)|give me|please|i'd like)) (?:the |whichever )?(?:(?:one|thing|item) )?(?:nearest|closest|furthest|farthest)(?: to| from)? (?:me|you)(?:[, ]+(?:please|thanks|))?[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:can|could|may) i (?:(?=[cghstuw])(?:see|try|have|get|use|take|choose|watch)) (?:the |that )?[a-z-]{1,16} (?:nearest|closest|furthest|farthest)(?: to| from)? (?:me|you) (?:[, ]+(?:please|thanks|))?[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?as far (?:over )?to the (?:right|left) as (?:it|you|we|i)(?:'ll| will| can)(?: let (?:me|us|you))?(?:[, ]+(?:please|thanks|))?[ !?.…]*\\Z"),
	],
	[ # restart
		RegEx.create_from_string("[,!?.;…— ]+(?:(?=[ahnostw])(?:oops|actually|no|wait|nope|scratch that|that was wrong|hang on))(?:[,!?.;…— ]+(?:(?=[inosw])(?:sorry|wait|no|oops|i (?:was |just )?(?:read|reading|looking at|saw) (?:the )?wrong [a-z]+))){0,2}[,!?.;…— ]+(?:(?:(?:(?=[cilpw])(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind)) )?(?:just |now |quickly )? (?:(?=[amt])(?:the |that |this |my |a ))?(?: (?:(?=[afnpr])(?:again|for me|for us|please|first|now|right away)))?|(?:it's |it is )?(?:(?=[amt])(?:the |that |this |my |a ))? (?:that )?i (?:want|meant|meant you|need) to )[ !?.…]*\\Z"),
		RegEx.create_from_string("[,!?.;…— ]+(?:[啊哎唉呃噢哦]?说(?:(?=[串反岔拧混漏错])(?:岔|错|反|拧|串|漏|混))了|(?:我|让[我咱])?(?:重新|重|再)(?:说|讲|来)(?:一次|一遍|下|过))[,!?.;…— ]+(?:(?=[你先就帮想我把替直给要请麻])(?:我|想|要|请|麻烦|你|先|给|帮我|把|替我|就|直接)){0,5}(?:(?:(?=[做先再来给])(?:做|给|来|先|再))?|)(?:(?=[一下了吧呀呗哈啊啦嘛好看给让试])(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛)){0,5}[ !?.…]*\\Z"),
	],
	[ # reason_clause
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?:(?=[先将帮把替给请麻])(?:把|给|帮我把|请把|麻烦把|请给|帮我给|先把|替我把|替我给|麻烦你把|请你把|将))(?:(?=[也先再帮给顺])(?:也|先|再|给|顺便|帮忙|给我))?|(?:(?=[也做先再来给])(?:做个|也|再|来个|先|给我))?)(?:(?=[一下了吧呀呗哈啊啦嘛好看给让试])(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛)){0,5}[,!.…]+(?:(?=[不以会免好我方省看瞧要让这])(?:免得|省[得的]|这样[我你]|这样就|以免|看看?|瞧瞧?|好让|让我看|方便[我你]|我[好想要]|我没|要不然|不然|会不会))[^]{1,58}[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:(?:(?=[cilpw])(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind)) )?(?:just |now |quickly )? (?:(?=[amt])(?:the |that |this |my |a ))?(?: (?:(?=[afnpr])(?:again|for me|for us|please|first|now|right away)))?(?:[.?! ,]+(?:i've|i have|we've|we have) (?:never|always|only) (?:(?=[hknstuw])(?:seen|heard|noticed|wanted|wondered|used|known|tried|tested))|(?: and |[.?! ,]+(?:so |then |and )?)(?:(?=[cfilsw])(?:see if|let's see|let me see|check if|find out if|see whether|we can see|we'll see|i can see))|[,!?. ]+(?:so (?:that )?(?:i|we) can|in order to|because (?:we|i))) [^]{1,58}[ !?.…]*\\Z"),
	],
	[ # direct_close
		RegEx.create_from_string("[^.!?]{0,40}[,?!…;.]+(?:咱们?|我|你)?(?:(?=[不也你先再可就帮来直给能请顺麻])(?:也|再|来|先|请|麻烦|不如|给我|顺便|帮我|你给|就|能不能|能否|可不可以|能|可以|直接|请你)){0,4}(?:(?=[一下看给让试])(?:一下|下|试试|看看|一遍|一回|一次|给我看看|让我看看|一下试试|一回看看))(?:(?:让我|给我)?(?:(?=[对比看试])(?:比较|比较一下|对比|对比一下|对比对比|比对|比比|看看|试试)))?[吧呀啊呗哈嘛]?[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:can|may|could) i (?:just )? (?:(?=[amt])(?:the |that |this |my |a ))?(?:[, ]+(?:(?=[anpt])(?:|please|now|again|next|this time)))?[ !?.…]*\\Z"),
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:i(?:'m| am| was)|we(?:'re| are| were)) (?:(?=[aglt])(?:looking for|going for|trying for|aiming for|trying to (?:get|make|create|find))) [^.?!]{1,42}[.!?,]+ (?:make (?:(?=[amt])(?:the |that |this |my |a ))? |(?:(?:(?=[cilpw])(?:(?:can|will|would|could) you(?: please)?|please|let's|let us|i'd like you to|would you mind)) )?(?:just |now |quickly )? (?:(?=[amt])(?:the |that |this |my |a ))?(?: (?:(?=[afnpr])(?:again|for me|for us|please|first|now|right away)))?)[ !?.…]*\\Z"),
	],
	[ # short_direct
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:给|帮|麻烦|请)?(?:我|咱们?|我们)(?:(?=[也先再只就正特现还都])(?:都|还|也|就|现在|先|再|正好|特别|只))?(?:(?=[希想要需])(?:想|想要|需要|要|希望))(?:(?=[也先再就帮得想替现给能要请那顺麻])(?:那|就|先|现在|得|要|想|也|顺便|再|帮忙|帮我|替我|给我|能不能|请你|麻烦|请)){0,5}[, .…]*(?:(?=[就是用看还这选那])(?:就|还是|用|选|是|看|那个|这个))?(?:那|这)?(?:(?=[个件只台吧呀呗哈啊啦回场块好对幅张批把本条次款段的盆盏盒种组节])(?:[只台本段张件条个把种对盆块盒批幅组款盏场节次回]|的|吧|呀|呗|好|啦|啊|哈)){0,4}[ !?.…]*\\Z|\\A(?:[, ]*)?(?:(?:(?=[ahortuw呃哎哦唔啊喔嗯欸诶那])(?:(?:(?=[a-z])(?:well|uh|oh|um|actually|hey|okay|ok|right|wow|then))|(?:(?=[一-鿿])(?:哎呀|哎|唔|欸|嗯|呃|喔|啊|那个|诶|哦|那))))[ ,]*)?(?:[, ]*)?(?:我|咱们?|我们)(?:(?=[也先再只就正特现还都])(?:都|还|也|就|现在|先|再|正好|特别|只))?(?:(?=[希想要需])(?:想|想要|需要|要|希望))(?:(?=[也先再就帮得想替现给能要请那顺麻])(?:那|就|先|现在|得|要|想|也|顺便|再|帮忙|帮我|替我|给我|能不能|请你|麻烦|请)){0,5}(?:(?=[一下了吧呀呗哈啊啦嘛好看给让试])(?:一下|一遍|一回|一次|下|看看|试试|给我看|给我看看|让我看看|好了|了|吧|哈|啊|呀|呗|啦|嘛)){0,5}[ !?.…]*\\Z"),
	],
	[ # retract_request
		RegEx.create_from_string("(?:刚[刚才]|前面|上[一个条次]|这[次条个]).{0,14}(?:(?=[命指操要请那])(?:指令|请求|命令|操作|要求|那句话|那句|那个))(?:(?=[你先帮替给请麻])(?:你|给我|帮我|替我|麻烦|请|先)){0,3}(?:(?=[不作别取忽撤收])(?:撤回?|收回|作废|取消|忽略|不要执行|别执行))"),
		RegEx.create_from_string("\\b(?:(?=[cdiruw])(?:withdraw|retract|discard|ignore|undo|cancel)) (?:that|this|the|my) (?:last |previous )?(?:[a-z]+ | )?(?:(?=[ciors])(?:request|command|instruction|selection|operation))\\b"),
	],
	[ # repeat_refusal
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:no|nope|nah)[ ,]+){2,}(?:(?=[cdlns])(?:don't\\b|leave\\b|no\\b|stop\\b|cancel\\b))"),
		RegEx.create_from_string("\\A(?:\ue002[, ]*)?(?:先|还是|算了[, ]*)?不\ue000了?[, ]*不\ue000了?[吧啊啦嘛哈]?(?:$|[,!.…;])"),
	],
	[ # single_refusal
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?=[你先咱就我还])(?:还是|先|就|咱们?|我|你)){0,3}(?:不|别|不用|不必)(?:这个|那个|它)?了[啊吧哈]?(?:[,!.…;]|$)"),
		RegEx.create_from_string("[,!.…;](?:(?=[先就已现还这那])(?:这次|现在|先|那就|还是|就|已经)){0,3}(?:不用|不必|无需)(?:(?=[你再帮给麻])(?:再|你|麻烦|帮[我忙]?|给我)){0,3}(?:|[一-龥]{1,3})了[啊吧啦哈]?[.!…]*$"),
	],
	[ # new_object
		RegEx.create_from_string("\\A(?:[, ]*)?(?:please )? (?:[a-z][a-z'-]{0,19} ){0,3}[a-z][a-z'-]{0,19}[,;.!] *(?:(?=[imns])(?:no|i mean|sorry|i meant|make it))[,;.!] *(?:the |that |this )?(?: please)?[.!… ]*\\Z"),
	],
	[ # choice_question
		RegEx.create_from_string("\\b(?:(?:(?=[a-z])(?:which (?:one )?(?:was|is) it|(?:was|is) it|do (?:we|i) want|should (?:we|i) (?:use|choose|pick))))\\b.{0,36}.{0,16}\\bor\\b.{0,16}"),
		RegEx.create_from_string("(?:好呢?|[呀啊嘛吗])?还是(?:(?=[用要这选那])(?:要|选|用|那个|这个|)){0,2}(?:(?=[?合吗呀呢啊嘛好更来])(?:好呢?|来着|[呢吗呀啊嘛]|更[好合]|合适|\\?))"),
	],
	[ # slot_question
		RegEx.create_from_string("\\b(?:who|which|whose|how (?:many|much|long))\\b.{0,18}\\b(?:(?=[acmostw])(?:said|says|mentioned|wanted|ordered|chose|told|asked))\\b.{0,62}(?:|)"),
		RegEx.create_from_string("(?:.{0,38}|.{0,38}).{0,14}(?:(?=[在得的要])(?:的是|的是不是|的是哪|的叫|的是谁|在哪|要等|得等))(?:(?=[什几叫哪多谁])(?:多少|几[号点时次个分钟]|哪|谁|什么|叫啥))"),
		RegEx.create_from_string("(?:怎么算|算不算|是否算|能不能算).{0,22}(?:\ue001|\ue000)|(?:\ue000|\ue001).{0,22}(?:算不算|算什么)"),
	],
	[ # echo
		RegEx.create_from_string("\\A不[一-龥]{1,3}不[一-龥]{1,3}(?:$|[,.!;])"),
	],
	[ # choice_cue
		RegEx.create_from_string("\\b(?:(?=[bcenostuw])(?:either|both|between|or(?! rather)|which|undecided|torn|can't decide|cannot decide|not sure|still deciding|should(?:n't)? (?:we|i)|could (?:also )?be))\\b"),
		RegEx.create_from_string("哪[个一只项种张件位台]"),
		RegEx.create_from_string("或[者是]|没想好|要不|可能|要不要|没决定|拿不准|还在想|两个都|犹豫|也许"),
	],
	[ # narration
		RegEx.create_from_string("\\b(?:(?=[abcehioqrstuw])(?:if|unless|when(?:ever)?|once|until|before|after|otherwise|every time|in case|said|says?|saying|read(?:s)?|told|asks?|asked|asking|heard|quote|repeat|remind|tells?|wrote|type|example|command|request|order))\\b"),
		RegEx.create_from_string("等[我你他她到\ue001]"),
		RegEx.create_from_string("说|写"),
		RegEx.create_from_string("问[你我]|有人|喊"),
		RegEx.create_from_string("要是"),
		RegEx.create_from_string("假[使设如]|想知道|听清了|一旦|转述|告诉|提醒"),
		RegEx.create_from_string("如果|提示"),
	],
	[ # refusal
		RegEx.create_from_string("\\A(?: *)?(?:(?:please )?(?:(?=[cdins])(?:don't|do not|never|stop|cancel|no|not|ignore))\\b|(?:请|先)?(?:(?=[不别忽])(?:别|不要|不许|不用|不必|忽略)))"),
	],
	[ # speaker
		RegEx.create_from_string("\\A(?: *)?(?:(?=[ghistw不刚好怎感我时有没看])(?:\\b(?:(?=[ghistw])(?:i|we|it|this|that|something|how|what|where|why|getting|was))\\b|(?:(?=[一-鿿])(?:我|没|怎么|刚[刚才]|好像|有点|看不|看起来|感觉|时间|不太))))"),
	],
	[ # focus
		RegEx.create_from_string("\\A(?: *)?(?:(?=[cgjlnptw你先再劳将就帮快把拜替给能请赶顺麻])(?:(?:(?=[一-鿿])(?:请|你|麻烦|劳烦|拜托|帮|替|给|把|将|先|顺便|快|赶紧|能|就|再))||\\b(?:(?=[cgjlnptw])(?:now|please|can you|could you|would you|will you|let's|then|just|go ahead))\\b))"),
	],
	[ # resume_scope
		RegEx.create_from_string("\\A(?: *)?(?:(?=[你先再就帮快替给请赶那麻])(?:请|先|麻烦|你|帮|替|给|那就|再|就|快|赶紧|(?:(?=[一下吧])(?:一下|一遍|一次|下|吧))))"),
		RegEx.create_from_string("\ue000 (?:it|that|this)\\b"),
	],
	[ # final_stop
		RegEx.create_from_string("\\A(?: *)?(?:(?:please |just |let's )?(?:(?=[acdfilnsw])(?:cancel|abort|stop|never ?mind|forget about|leave (?:it|both|everything) (?:alone|for)|(?:do not|don't) (?:(?=[cdgmpst])(?:do|go|start|touch|move|continue|proceed))|(?:we|i) can do (?:it|that) later))\\b|(?:(?=[两你先啊就还都])(?:两个|啊|先|你|都|还是|就)){0,3}(?:(?=[停别取我打撤算])(?:别[弄动碰做]|别管了|打住|停手|停止|算了|算啦|撤[销回]|取消|我收回|我自己来)))"),
	],
	[ # speech_frame
		RegEx.create_from_string("\\A[^,:;.!?…—]{0,52}\\b(?:(?=[acdiprstwy])(?:say(?:s|ing)?|said|tell(?:s|ing)?|told|ask(?:s|ed|ing)?|report(?:s|ed)?|shout(?:ed)?|yell(?:ed)?|wrote|reads?|texted|typed|posted|advised|warned|announced|insisted|instructs?|prompts|displays|suggested|requested|reminded|dictated|repeated|called|wrote down|(?:i|we) (?:just |suddenly )?(?:remember(?:ed)?|recall(?:ed)?)))(?: (?:(?=[afhmtuy])(?:to|at|for|me|you|us|them|him|her|this|that|the following|aloud|again))){0,2}[,:;.!?…—]+ *"),
		RegEx.create_from_string("\\A[^,:;.!?…—]{0,52}(?:(?=[一上交例写印发句叮听告喊复字建想打提显有标消游系菜记讲说转通问])(?:[讲说写喊]|转[述告达]|叮嘱|交代|提醒|提过|告诉|建议|通知|听[到见]|记得|复述|想知道|想学|想问|问[我你]|打字|[印标]着|有人发|发消息|[字句]是|一句话|提示是|消息是|例子|字幕弹出|(?:系统|游戏|菜单|上面)提示|显示))(?:[道过着了我你他她的]|一遍){0,2}(?:如下|是这样|是)?[,:;.!?…—]+ *"),
		RegEx.create_from_string("\\A(?:(?=[ahmt])(?:the|an?|my|his|her|their|this|that)) (?:[a-z]+ ){0,2}(?:(?=[beilmnpqrvw])(?:prompts?|messages?|memo|lines?|recording|voice|note|manual|warning|button|label|quote|poster|example|words?|instructions?|question|passage))(?: (?:(?=[agijpw])(?:is|was|are|were|will be|plays|goes(?: like this)?|just popped up))){0,2}[,:;.!?…—]+ *"),
	],
	[ # future_frame
		RegEx.create_from_string("\\A(?:[, ]*)?(?:\\b(?:(?=[abeilotuw])(?:if(?! (?:possible|you|it|that))|unless|once|until|when(?:ever)?|after(?! all)|before|otherwise|later|tomorrow|as (?:soon|long) as|in (?:case|the event|a few)|(?:at|by|on) (?:(?=[dnst])(?:dawn|sunrise|sunset|nightfall|next|the next))|the moment|every time))\\b|(?:(?=[一万下假到只哪如有等要除])(?:要?等(?!等|会|一下|下|得|不及|了)|如果(?!方便|可以|你|没问题)|假[使如设]|一旦|万一|除非|只有|到时|到那|哪天|有朝一日|到?下[个一回次])))[^,:;.!?…—]{0,64}[,:;.!?…—]+ *"),
	],
	[ # countermand
		RegEx.create_from_string("\\A(?:[, ]*)?(?:(?:please )?(?:(?=[dfin])(?:don't(?: do (?:it|that))?|do not|never|ignore (?:it|that|this)|forget (?:about )?(?:it|that)|not (?:now|right now)|i (?:don't|didn't|did not) (?:agree|consent)(?: to this)?))\\b|(?:先|请)?(?:(?=[不别忽没])(?:别|不许|不要|忽略|没准|不必))(?:(?=[做动执操碰])(?:碰|做|动|操作|执行))?)[,:;.!?…—]+ *"),
	],
	[ # tentative_target
		RegEx.create_from_string("[^]{0,52}(?:(?=[mnopstu不也可或没要说还])(?:\\b(?:(?=[mnopstu])(?:or(?! rather)|maybe|perhaps|possibly|not sure|undecided|torn between|should(?:n't)? we))\\b|(?:(?=[一-鿿])(?:或者|或是|要不(?!是)|要不要|还在想|没决定|不确定|说不定|也许|可能))))[^,:;.!?…—]{0,26}[^]*\\Z"),
		RegEx.create_from_string("[^]{0,32}(?:(?=[cns不拿没犹还])(?:没[有想选]?好|没决定|还没想好|不确定|拿不准|犹豫|\\b(?:can't decide|still undecided|not sure)\\b))[^]*\\Z"),
	],
	[ # postscript
		RegEx.create_from_string("[,:;.!?…—]+ *(?:(?=[acdhimtwy为你怎我找那])(?:(?:(?=[a-z])(?:(?:(?=[acdhiw])(?:what|where|why|whose|how|is|was|has|have|does|did|are|could it be)) [^,:;.!?…—]{0,32}|(?:i|we|you) (?:(?=[acdw])(?:wasn't |was |were |am |are |don't |can't |cannot |didn't ))(?:(?=[aflst])(?:talking|asking|looking|thinking|like|see|find)) [^,:;.!?…—]{0,16}))|(?:the |my |that |this )? (?:(?=[hilsw])(?:is|was|looks?|seems?|would be|has)) (?!(?:(?=[fgnptw])(?:what i|the one i|fine|great|good|perfect|nice))\\b)|(?:(?=[为你怎我找那])(?:怎么|为啥|为什么|你有没|我在说|我不喜欢|找不到|那是|你是不是))[^,:;.!?…—]{0,14}|(?:[的上里]*)(?:(?=[为修到听好怎昨是有看还都])(?:[看听]起|看着|好像|有点|到底|还在|怎么|为什么|是[干谁啥什]|修好|都|昨天))))[^]*\\Z"),
	],
	[ # unbound_repair
		RegEx.create_from_string("[^]{0,64}(?:\\b(?:(?=[acimnorsuw])(?:i (?:actually |really )?(?:meant|mean)(?= [a-z])|make (?:that|it)|i'd rather|replace (?:that|it) with|rather than|scratch that[, ]+|(?:actually|no|sorry|my mistake)[, ]+(?:(?:(?=[a-z])(?:it'?s |the |i |that |let's |wrong |my |wait |on ))|[a-z]{2,}(?=[.?!]|\\Z))|change (?:that |it )?to|switch (?:to|it to)|instead (?:of|try)|on second thought|(?:o+ps|whoops|uh|no)[, ]+(?:wrong|my bad|wait|i need)))\\b|[,;.?!…—]+ *(?:(?=[呀呃哎哦啊嗯噢对我把抱欸等诶])(?:欸|诶|哎|哦|噢|呃|我|啊|呀|哎呀|抱歉|对不起|嗯|等等|等下|把名字)){0,4}(?:(?=[不写听喊嘴对弄念打报抱按换搞改点看认记说读选])(?:(?:(?=[写听喊弄念打报按搞点看认记说读选])(?:弄|看|说|选|听|记|认|写|喊|搞|报|念|打|按|点|读))(?:(?=[串反岔混错])(?:错|岔|反|混|串))|(?:不好意思|抱歉|对不起)[,!.… ]+(?:是|我想|应该|要)|改[成为]|换[成为]|嘴瓢|不[不对是]?[,!.… ]+[一-龥]))|(?:(?=[一-鿿])(?:不[是对][,!.… ]*(?:的?|应该)?是|(?:(?=[不换搞改说])(?:不对|不是|说反了|换成|改[为成]|搞错了))[,!.… ]*(?:我)?(?:(?=[再应换是要该还选])(?:要|是|换|选|该|应该|还|再)))))[^]{1,68}\\Z"),
		RegEx.create_from_string("\ue001[^\ue001]{0,42}(?:不[是对]|[, ]no[, ])[^\ue001]{0,14}是[^\ue001,.!?…;]{1,16}(?=[.!?,…;]|\\Z)[^\ue001]{0,42}\\Z"),
		RegEx.create_from_string("[^]{0,48}(?:(?=[不换改说错])(?:不对|说[错反]了|换成|改[为成]|错了))[^]{1,28}[,.;!… ]*(?:(?=[不先刚就留给还])(?:还|留|先|不|给|刚|就))"),
	],
	[ # unbound_clause
		RegEx.create_from_string("[^]{0,30}[,.;!?…—]+ *(?:(?=[你先再就帮替现请还那麻])(?:请|麻烦|你|再|先|帮忙|帮我|替我|现在|还是|那就|就)){0,4}(?!一下|一点|一次|下|一遍|一回|一个|看看|交给|让我|完|它|那[只个]|这[只个]|给我|我看|了|吧|哈|呗|呀|啊|吗|出来|就|好)[一-龥]{2,20}[^]*\\Z"),
		RegEx.create_from_string("[^]{0,48}[,.;!?…—]+ *(?:please |can you |could you |you )? (?:(?=[amt])(?:the|that|this|a|my)) (?![^.!?;,]{1,28} (?:of|on|for) (?:it|that)\\b|one(?: |$)|same(?: |$)|other(?: |$))[^,.!?; ]{2,32}[^]*\\Z"),
		RegEx.create_from_string("[^]{0,16}[,;.!?…—]+[^]{0,35}[^,.!?;]{1,16}[,;.!?…—]+(?:(?=[不先别我留让])(?:让它|留着|先留|我来|别|不用))"),
		RegEx.create_from_string("(?:(?=[不先别归我留算给让])(?:我来|让它|给我|留着|留下|先留|不用|算了|归我|别管))[^]{0,40}[,;.!?…—]+[^]{0,8}[^,.!?;]{1,20}[^]*\\Z"),
	],
	[ # unknown_anchor
		RegEx.create_from_string("\\b(?:(?=[amoty])(?:the|that|this|a|an|my|our|your)) (?!(?:(?=[bcdefhilmnoprstvw])(?:one|ones|thing|item|object|target|option|choice|side|end|other|same|hand|only|next|front|back|middle|very|left|right|far|near|closest|f[au]rthest|nearest|first|second|third|last|top|bottom|screen|way|lot|two|rest|farther|further|little|bit|view|position|place|direction|camera|reticle|crosshair|crosshairs|point|pair|row))\\b)[a-z][a-z'-]{1,25}\\b[^.,!?;]{0,58}(?:(?=[aotu])(?:\\bto (?:my|your|the) (?:left|right)\\b|\\b(?:on|at) (?:my|your) end\\b|\\bup close\\b|\\bover (?:there|here)\\b|\\bon (?:the|your|my) (?:left|right)\\b))"),
	],
]
const DEFAULTS := [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
const GRAMS := {
	33: [36353],
	34: [272,8708],
	39: [258,8706,17411],
	44: [36353],
	46: [36353],
	59: [36353],
	63: [36353],
	105: [33793],
	8212: [36353],
	8216: [272],
	8217: [272],
	8220: [272,8708],
	8221: [272,8708],
	8230: [36353],
	12300: [272,8708],
	12301: [272,8708],
	12302: [272,8708],
	12303: [272,8708],
	19978: [11268,13316,29185],
	19979: [30721,34305,35073],
	19981: [2306,2562,2818,3073,7681,14594,23043,24578,28933,31745,32769,36097],
	20002: [15873],
	20004: [3332],
	20013: [9476],
	20018: [36097],
	20030: [13344],
	20040: [14082,21762],
	20063: [20482,25345],
	20081: [15873],
	20102: [8450],
	20107: [8224],
	20123: [12864,13060,15106],
	20154: [13060,13320,15106],
	20160: [13064,35841],
	20174: [4868,5124],
	20182: [8200,15106,17420,19970],
	20219: [12864],
	20250: [19970],
	20260: [8961,15873],
	20276: [8224],
	20320: [12808,16130,17666,19202,34049,34305],
	20351: [8196],
	20391: [4354,4866],
	20457: [3336,12864],
	20551: [33312,35073],
	20570: [14596,15361,20738,24578,34561],
	20572: [1,1544,13570,20738,24578,28418],
	20687: [1282],
	20808: [11268,16130,19202,25345,34049,34305],
	20813: [28940],
	20851: [17412,22273],
	20877: [288,7937,8196,8472,13570,14850,16130,21252,30210,34049,34305],
	20889: [14594,33284,34818],
	20960: [520,21762],
	21018: [1026,5889,8452,33793],
	21035: [1794,2562,2818,7681,7938,13574,14608,20738,22785,23042,28418,28929,31745,33537,35329,36356],
	21040: [4868,5124,7432],
	21069: [8196,29185],
	21150: [24578],
	21160: [24578,34561],
	21247: [1800],
	21360: [34818],
	21387: [15873],
	21435: [7937,11268,16130,19202,19970,24578],
	21451: [8224],
	21453: [14594,36101],
	21477: [13072,34818],
	21478: [12864],
	21487: [20226],
	21491: [4098,4866,5122,12546,17922,18434,24065,26626,27649],
	21518: [8196],
	21521: [4868,5124],
	21527: [14082,21762],
	21542: [576],
	21543: [774,11268,16385,34305],
	21548: [8712,14594,15106,25345,34818],
	21557: [8961,15873],
	21568: [16385],
	21578: [34818],
	21591: [774],
	21592: [13320],
	21608: [22273],
	21643: [14096,21762],
	21644: [23300],
	21733: [13320,21762],
	21738: [516,1028,6146,6402,11522,12832,13064,14084,21762,33026],
	21834: [16385],
	21861: [520,1032,21762,35841],
	21862: [16385],
	21898: [260,13314,33288,34818],
	22238: [17412,19713,22273],
	22312: [4868,5124,25601],
	22330: [17412,22273],
	22351: [8961,15873],
	22826: [1282,8961,21762,25858],
	22836: [4354,4866],
	22905: [8200,15106,17420,19970],
	22909: [770,1282,14596,15361,16385,21762,25858,30465],
	22920: [13320,21762],
	22969: [13320,21762],
	22992: [13320,21762],
	23383: [25096,34818],
	23398: [17416,19970],
	23427: [8200,12816],
	23436: [15361],
	23450: [25345],
	23545: [4868,5124,28674],
	23558: [34049],
	23601: [770,2306,4868,5124,9476,11268,12816,16130,19202,25347,34049,34305],
	23616: [17412,22273],
	23700: [14594,36097],
	24038: [3842,4866,5122,12546,17922,24065,26626,27393],
	24049: [20738],
	24086: [29186],
	24110: [770,10754,16130,34049,34305],
	24149: [14144],
	24178: [14596,35841],
	24324: [14598,15361,15873,24578,34561],
	24351: [13320,21762],
	24403: [8196],
	24456: [1282,21762],
	24536: [21506],
	24537: [24578],
	24555: [34049,34305],
	24819: [25345,30465,30977],
	25105: [19202,33793],
	25110: [33028],
	25152: [13344],
	25163: [4356,4866,5122,13320,23298],
	25226: [11268,16130,22273,34049],
	25343: [9476,15361,24578,25345,29698],
	25351: [25345],
	25361: [9476,11272,25347,29698],
	25384: [4416,4868,5124],
	25402: [1282,21762],
	25442: [2306,25345,36097],
	25552: [13344],
	25684: [15873],
	25720: [25858],
	25764: [13570,14338,31233,34561],
	25913: [2306,9729,14594,36101],
	25918: [24578],
	25945: [19970],
	25972: [25345],
	26029: [8961,15873],
	26049: [4384,4866,5122],
	26126: [19713],
	26152: [5892],
	26159: [2306,36098],
	26242: [13570],
	26367: [11268,34049,34305],
	26377: [11522,21762],
	26395: [17412],
	26469: [11268,16130,17416,20738,25345],
	26631: [34818],
	27425: [17412,19713,22273],
	27599: [3344],
	27604: [4868,5124],
	27809: [33793,35586],
	28151: [15873,36097],
	28287: [15873],
	28431: [8961,15873],
	28907: [15873],
	29031: [23300],
	29240: [13320,21762],
	29468: [13314,22280],
	29616: [19970],
	29992: [9476,13826,25345,29698],
	29997: [13584,28929],
	30385: [15873],
	30465: [28940,30465],
	30475: [25858,30465],
	30495: [1282,21762,25858],
	30528: [8961],
	30631: [30465],
	30701: [29186],
	30772: [15873],
	30862: [15873],
	30896: [15873,24578,34561],
	31163: [4868,5124,26626],
	31449: [4866,5122],
	31532: [27137],
	31561: [1538,23041,33282,35073],
	31639: [1540,6657,10498,14850,20738,28932],
	31649: [24578],
	32469: [4868,5124],
	32473: [11268,16130,34049,34305],
	32763: [8961,15873],
	32769: [13320],
	33021: [770,17416,19970,34049],
	33039: [15873],
	33050: [4866,5122],
	33258: [20738],
	33509: [8196],
	34542: [21762],
	34892: [774,16385],
	35010: [15873],
	35201: [770,2306,11268,15361,16130,25347,29698,30465,30977],
	35265: [7432],
	35270: [29186],
	35753: [11268,17666],
	35760: [14594],
	35762: [13344,19970,34818],
	35805: [13072,25096],
	35828: [260,2306,13058,13314,25345,28674,30210,33284,34818],
	35831: [770,11268,16130,19970,26113,26369,34049,34305],
	35841: [576,1088,8256,18946,21762,35841],
	36148: [4868,5124,29186],
	36215: [35841],
	36255: [22273],
	36317: [4868,5124],
	36319: [4868,5124,23300],
	36523: [4368,4866,5122],
	36718: [22273],
	36793: [4354,4866],
	36798: [34818],
	36807: [8450,14088,14596,15361],
	36817: [4360,4870,5126,6913,7169,12034],
	36824: [2306],
	36825: [4866,11268,12804,25345],
	36828: [4610,4866,5122,11778],
	36848: [34818],
	36873: [770,2306,9476,11268,25347,29698],
	37027: [5122,11268,12802,16138,19202,25345],
	37051: [4868,5124],
	37117: [12290,20482,20738,35841],
	37324: [9476],
	37325: [30210],
	38169: [14594,15873,16388,36101],
	38190: [14144],
	38382: [260,13314,15106,28674,33288,34818],
	38395: [25858],
	38500: [2562,2818,3080],
	38543: [3336],
	38656: [514],
	38750: [3076],
	38752: [4868,5124,26626],
	57344: [11265,34049],
	57345: [9473,22017,25345,26627],
	57346: [5121],
	2556013: [8449],
	6357101: [21761],
	6553711: [25345],
	6619250: [9729],
	6750319: [25345],
	6881382: [257,8193,13057,14081,33281,35073],
	6881395: [257,13313,21761,25089,25857,32257,35841],
	6881396: [12801,16129,33793,34306],
	7209060: [27137],
	7209071: [1793,2305,2561,7681,9729,10241,13569,23048,30209,31489,32001,33537,36097],
	7274598: [9474],
	7274603: [17409],
	7274606: [9474],
	7274610: [3329,33025,35585],
	7471204: [27137],
	7536751: [16132],
	7536756: [27137],
	7602280: [27137],
	7667816: [9729],
	7798885: [33793],
	7798888: [21761],
	1308642827: [774,30721,34305],
	1308642858: [20482],
	1308643098: [288],
	1308645086: [30721],
	1308648934: [33312,35073],
	1308649527: [1282],
	1308650273: [30721,34305],
	1308659063: [3344],
	1308659789: [30721,34305],
	1309101568: [288,8196,25104,35073],
	1309299816: [264,29185],
	1309300446: [320,5904],
	1309305633: [288,5920,8452,18952,22273],
	1309316962: [24833],
	1309365982: [8196],
	1309371169: [320,8196,8456,18960],
	1309494797: [23041],
	1309494918: [7681,13826],
	1309495386: [28932],
	1309495693: [14608],
	1309495750: [1800,20226,22530],
	1309495966: [1544],
	1309495976: [9986],
	1309495987: [13570],
	1309497642: [33793],
	1309497730: [2306],
	1309498361: [2306,2564,23041,26881,36101],
	1309498994: [28932],
	1309499140: [1544,28932],
	1309499333: [1544,1800,7681,10242,13590,13826,14608,19458,22530,28418,28941,31747,33537,35329],
	1309499635: [1800,22530],
	1309500446: [1544],
	1309500975: [2562,2818,3077,17924,18178,18689,20226,23041,36097],
	1309503798: [30465],
	1309504425: [1544],
	1309504808: [1796,2566,2818,7681,7938,9986,10242,13590,14612,17924,18178,19458,21249,22530,23042,28418,28941,31747,33537,36364],
	1309506455: [1540,13576,16388],
	1309506465: [14596],
	1309507837: [1800,17666],
	1309509708: [2564,7681],
	1309510017: [1824,2566,2818,7681,7938,9986,13590,14612,17924,18178,18689,22530,23042,28418,28929,33537,35329],
	1309510584: [1800,17666,20226,33537,35329],
	1309510998: [1282],
	1309511689: [1544,2562,3073,9986,17924,18178],
	1309532160: [1808,31490],
	1311395514: [17416],
	1311599458: [1544],
	1312445797: [516,1028,11522,14096,18960,35841],
	1312514319: [24578],
	1312706443: [288,8736,25104],
	1313378557: [20482],
	1313559117: [320,5920,8452,13316,22273,24833],
	1313559566: [1040,8464,19713],
	1314884536: [3586,8961,33028,35585],
	1315327498: [29186],
	1317426199: [514,8224],
	1317426215: [514],
	1317426240: [1040],
	1317426274: [1282],
	1317426506: [1040],
	1317432481: [514,8224,8450],
	1319390947: [34818],
	1320321514: [19970],
	1320836022: [8224],
	1321225800: [576,1056,11522,21762],
	1322144333: [13344,22273],
	1322144755: [23810],
	1322147302: [23554],
	1322151073: [19970],
	1322667802: [13344],
	1322682753: [28674],
	1322683380: [8736,13072],
	1323519735: [514,14096],
	1323585210: [1282],
	1323650618: [28674],
	1323651405: [30465],
	1323651661: [1088,5904,8512,22273],
	1323652110: [288,8196,8456,19713],
	1324848305: [1282],
	1325093537: [13328],
	1325097231: [3336],
	1325109257: [12292],
	1326993736: [16385,25345],
	1327532544: [17412],
	1327535611: [29186],
	1328581537: [13314,22280],
	1329352270: [25858],
	1330602571: [1,1544,28418],
	1330996726: [13072],
	1331453599: [1600,2050,7937,13578,14338,16388,20738,31233],
	1331461986: [1544],
	1331712538: [17412],
	1331717989: [16136],
	1331723993: [16136],
	1331726793: [17440],
	1331728547: [4384],
	1334532944: [34818],
	1340707069: [12292],
	1341020541: [35841],
	1343783653: [288,8196],
	1346853250: [288,8736,13072,25104,28674],
	1346866110: [288,8736,25104],
	1347376115: [4100],
	1347378662: [3844],
	1348226571: [1,7937,10512],
	1348226694: [13576],
	1348231755: [1,7937,20738,28418,34561],
	1348234082: [1,34561],
	1349934100: [21506],
	1363693069: [1552,2566,13570,14608,15361,22530,23042],
	1363693660: [1,14850],
	1363694123: [1,1794,13586,14608,14850,19458],
	1363694157: [13316],
	1363698689: [1544],
	1363698852: [1544],
	1363699006: [1600,2564,13576,14596],
	1363699557: [16385],
	1363703129: [36364],
	1363705619: [1544],
	1363730432: [21249],
	1364020870: [1824,2564,6657,9986,13578,20738],
	1364025239: [30465],
	1364026249: [28940],
	1365807336: [3336],
	1366053962: [13328],
	1366707926: [15876,22785],
	1366708057: [12864,15876,22785],
	1366711171: [22785],
	1366711198: [2306],
	1369001606: [288],
	1369012032: [272,8708],
	1371956767: [5384,16392,16900],
	1373660662: [1040],
	1376145963: [3336],
	1376151440: [17472],
	1377456666: [13316,22273,24833],
	1377458557: [17412],
	1377460813: [264,2052,8208,8452,19970,22273,24833],
	1378569914: [8224],
	1378570330: [1544,10242,13576,28932],
	1378570637: [1800,10512,13586,28418],
	1378570920: [1,1544,2564,7937,9986,14596,18178],
	1378571195: [1544],
	1378572548: [15876],
	1378573938: [1544],
	1378574084: [1544,7937,14596],
	1378574297: [1544,10242,13570,28418],
	1378574373: [1544],
	1378574579: [20226],
	1378575103: [14596,17924,18178],
	1378579462: [2050],
	1378579752: [3073,18689],
	1378580100: [15876],
	1378580656: [1,1600,9986,14596],
	1378581409: [1544,9986,14338,14596,17924,18178,36360],
	1378586633: [3073,14596,17924,18178],
	1378897542: [8464],
	1378901653: [35841],
	1378903542: [35073],
	1378914265: [13570],
	1378914467: [35073],
	1380800809: [22273],
	1380816738: [2052,24833],
	1382632971: [22785],
	1386114261: [14096],
	1386766923: [24578],
	1387491558: [26113,26369,34049],
	1387502206: [770,10754,26113],
	1396919815: [17666],
	1401639472: [8961],
	1402955621: [8512,13316],
	1402955831: [1552],
	1402964957: [13072],
	1404789374: [11272],
	1405963910: [14594],
	1405968532: [1544,24578],
	1406561672: [1,1552,2050,7937,10500,13578,14338,14608,14850,16388,19458,20738,31233,34561],
	1406698098: [25858],
	1407405796: [288,2052],
	1407421423: [14594,26881],
	1407602176: [15876],
	1407605014: [26369],
	1407870729: [35073],
	1407879553: [8196,25346],
	1407930208: [17666,28674],
	1407934993: [260],
	1408128561: [34818],
	1408192229: [774,20994,25345],
	1408193574: [10754],
	1408205053: [8961,33028,35585],
	1408273357: [288,8736,13328],
	1408276322: [16392],
	1408464516: [4098],
	1410095974: [13320,21762],
	1410097423: [17666],
	1410226473: [288],
	1410242402: [19713],
	1410423804: [13320],
	1412190768: [288,13376,21506],
	1412194754: [528],
	1412200256: [25858],
	1412204993: [272],
	1412205556: [320,21506],
	1412205943: [25858],
	1412206535: [8480],
	1412207897: [9729],
	1414166842: [17412],
	1414171593: [13314,19970,33312,34818],
	1417498340: [288,2052,25096],
	1418422327: [25092],
	1422806541: [23041],
	1424379405: [23041,26881],
	1424641536: [528],
	1424642367: [1028],
	1424644393: [35073],
	1424652749: [1040],
	1424658361: [516],
	1424658892: [528,1040],
	1430933005: [23041],
	1432708598: [21762],
	1435127648: [17666],
	1435128781: [9729],
	1436314402: [1284],
	1446278370: [26881,36097],
	1457412404: [19713],
	1462260392: [25858],
	1462260941: [25858],
	1462260970: [32514],
	1464815238: [25858],
	1492162547: [514],
	1493464070: [11268,24578],
	1494061040: [288,8736,13344,34818],
	1494652770: [1282,7428],
	1494896197: [514,1040],
	1494899729: [514,1056,21762],
	1495223942: [13570,20738],
	1495755138: [22280],
	1496600074: [23298],
	1501122330: [13344],
	1501137281: [28674],
	1501137908: [8736,13072],
	1501384326: [2308,8464,16160,16385],
	1501384911: [1040,21762,22280,25858,33793,35841],
	1501385751: [772],
	1501386086: [25345],
	1501387079: [13376],
	1501392033: [514],
	1501394699: [1282],
	1501399977: [30465],
	1501712213: [528,14096],
	1501718428: [264,8196,13120,14144,25104,28674,33344,35073],
	1532454753: [13328],
	1533431578: [17440,21506],
	1533441856: [21506],
	1535921798: [8450],
	1535926800: [8464],
	1535929505: [514],
	1536854401: [17412],
	1543075648: [5380],
	1543269944: [13320],
	1546735117: [13576],
	1546735944: [25345],
	1546736874: [6148],
	1546738045: [24578],
	1546738563: [16385,25346],
	1546741295: [25346],
	1546744167: [23300],
	1546745128: [11272],
	1546750028: [24578],
	1546751455: [23300],
	1546751953: [4868,5124],
	1546752163: [25346],
	1548054838: [25858],
	1548456396: [1282],
	1548705365: [16392],
	1575384708: [3842],
	1576101733: [1600],
	1576173263: [1056,14596,15361],
	1577871131: [17666,30977],
	1580097497: [11268,26369],
	1580098065: [16136,19202,25345,26369],
	1584621046: [21506],
	1593478062: [260,28674,34818],
	1593856371: [14096],
	1593858507: [25601],
	1594119117: [9729],
	1594121100: [8450],
	1594130703: [8961],
	1599234577: [36360],
	1599301110: [13316,22273],
	1600751307: [13328],
	1602572058: [288,19713],
	1603751558: [25345],
	1603763017: [32514],
	1606639859: [17412],
	1608011398: [29452],
	1608016777: [14338],
	1609261943: [14096],
	1610446181: [2562,2818,14338,31233,33537,35329],
	1611550280: [520,1032,11522,13088,14082,18948,21762,33793,35841],
	1611556919: [528,14096],
	1614505519: [1040,21506],
	1614510999: [1040],
	1626559467: [17412],
	1626561382: [34818],
	1626573185: [11272,30977],
	1626573737: [17412,17666],
	1626573921: [13376],
	1626574199: [22280],
	1626576153: [9729],
	1626576366: [34818],
	1626595328: [260],
	1628397597: [528,1088,14144],
	1629456841: [1282,22280,33793],
	1645237271: [772],
	1645301261: [20226],
	1645301454: [17666],
	1645301530: [17416],
	1645302298: [17416],
	1645302715: [1040],
	1645303592: [1088],
	1645306099: [11272],
	1645306631: [16642,29456],
	1645307749: [36364],
	1645309089: [30465],
	1645316481: [11272],
	1645317108: [2052],
	1645318153: [11272],
	1645635119: [35585],
	1645641733: [3336,35585],
	1645644728: [8961],
	1649119161: [4356],
	1649236985: [2310,9730],
	1649626959: [1,1568,10504,13570,14594,14850,20738,24578,28418,34561],
	1649630039: [34818],
	1649631856: [8961],
	1649632685: [1544],
	1649634696: [10242],
	1649638295: [8456,17420],
	1649642828: [13314],
	1649644825: [14594,26881],
	1650952268: [2050],
	1655013048: [29186],
	1655794505: [26881,36097],
	1658610264: [770,10754,15618,26113,26369,34049],
	1661423332: [264,2052,13328,25096],
	1661433664: [5380],
	1661434170: [13328],
	1661572270: [13328,14096],
	1661572377: [26881],
	1662096665: [14594],
	1663585834: [3336],
	1667386922: [14594],
	1667392016: [2306,25345,26881,36101],
	1668184560: [288],
	1668189172: [288,13072],
	1669956210: [25858],
	1670551140: [2562,2818,3077,17924,18178],
	1671788352: [16130,21252],
	1671794641: [4868,5124],
	1671988048: [11272],
	1674596912: [260,8736,13314],
	1674606906: [13328,17412,25096,33344,34818],
	1674611630: [28674],
	1674612679: [34818],
	1674613138: [33312,34818],
	1677817664: [28418],
	1677819758: [1544,13570],
	1679709133: [14594,26881],
	1679711130: [16160,24578],
	1679715831: [14594,15873,16388],
	1679725849: [9729,26881],
	1688489606: [1544,2050,20738],
	1688490837: [1544],
	1688491742: [1,1568,2050,7937,20738],
	1688494985: [1600],
	1688507648: [1,1568,10504,20738],
	1698059998: [1544,14338,20738,31233],
	1698254394: [2306,18689],
	1698254470: [9730],
	1698255843: [14594,23041],
	1698259472: [2306,19202,26881],
	1698264360: [2306],
	1698269569: [2306],
	1698271241: [2306,26881],
	1698395493: [29186],
	1698584286: [15361],
	1698586371: [1544,10512,13570,14608,23042],
	1698592576: [9986,14596,15361,28418],
	1698598855: [2562,2818],
	1700356625: [17472],
	1700362763: [13328,29186],
	1703369559: [13328,25096],
	1706071547: [29186],
	1706643391: [770,20994,26113,30465],
	1706648141: [13316],
	1707184057: [7428,23298],
	1709204808: [2050],
	1709205315: [17666],
	1709206741: [25601],
	1709217536: [13584,14608,31746],
	1709542320: [29186],
	1709789512: [288],
	1709792305: [8452],
	1710641177: [8464],
	1710659060: [33793],
	1712216361: [288,8196,8456],
	1713920297: [320,8196,8452,13120,13316,22273,35841],
	1713923674: [320],
	1714376205: [14096],
	1714377766: [28674],
	1714378085: [25092],
	1714381329: [13376],
	1714392052: [9729],
	1714392065: [11522],
	1715370298: [34818],
	1717203129: [288,8196],
	1727954639: [288,5952],
	1727958004: [28674],
	1728012817: [17666],
	1728074739: [4098],
	1728076157: [25345],
	1728077286: [3842],
	1728092000: [4416,26626],
	1728663174: [15361],
	1728663195: [25858],
	1728663226: [8256,33288],
	1728664032: [25092],
	1728665882: [25092],
	1728670881: [25092],
	1728671929: [1282,21762,25858,33793,35841],
	1728674426: [8456,20994],
	1728679879: [15361],
	1728795595: [13320,21762],
	1730963301: [19970],
	1734696564: [8196,18960],
	1734702912: [544],
	1736527494: [25858],
	1745324976: [13328],
	1745325037: [13328,17412],
	1749831178: [23298],
	1780567807: [288],
	1801673085: [25345],
	1801820836: [514],
	1809078658: [288],
	1809081785: [288,25104],
	1816285024: [10754],
	1822510731: [24578],
	1822511558: [35329],
	1822517001: [514,17440,19970],
	1822518485: [1040,25601],
	1822520616: [14596],
	1822523645: [19970],
	1822528793: [25345],
	1837654127: [25096],
	1844932038: [15873],
	1863281716: [25858],
	1891210521: [14594],
	1899385870: [21252],
	1924762731: [33028,35586],
	1940478902: [4872,13320],
	1940486929: [20738],
	1965578024: [11272],
	1965592519: [15361],
	1965915041: [10242],
	1966827590: [16392],
	1966839650: [16392],
	1967953762: [16392],
	1968786955: [36360],
	1968797504: [9986,15361,36364],
	1968802304: [29186],
	1969590215: [28940],
	1988383723: [32514],
	1988388399: [14594,32514],
	1995405120: [5380],
	1995727781: [16130],
	1996579721: [28940],
	1997229581: [33793],
	1997240075: [30721],
	1997240128: [5380,35841],
	1997247769: [9729],
	1998543229: [514],
	1998546479: [21762],
	1998546697: [14096],
	2000441933: [4384,4866,5122],
	2011533395: [516,1028,11522],
	2024821296: [8961],
	2038524770: [17666,20226],
	2042320106: [6408],
	2047693838: [288,8196],
	2047703881: [1544],
	2061463862: [25858],
	2068401675: [8456],
	2068401946: [1,23041],
	2068402736: [288],
	2068413257: [1,2306,14850,20738],
	2073513606: [1,2306,2564,7937,10242,13578,14596,15361,34561,36360],
	2073515366: [1,7681,13570,34561],
	2099733288: [4384],
	2124447443: [3586],
	2126728800: [21506],
	2127063906: [1544],
	2127519288: [1040,21506],
	2127783775: [8464],
	2128175633: [770,16136,17666,19202,25347,29698,36360],
	2128576223: [3336],
	2129100525: [24578],
	2131984147: [1544,19458],
	2147191761: [528,17472],
	2147573256: [13320],
	2147575343: [260,21506],
	2147575679: [13320],
	2147714641: [17416],
	2148308830: [2818,18178],
	2164085798: [14096,26113],
	2164100084: [288],
	2166001593: [4384,23298],
	2179620337: [19970],
	2183025648: [16392],
	2209057153: [1800],
	2218612520: [4868,5124],
	2286702214: [25345],
	2288548154: [13314,28674],
	2294435462: [25858],
	2301264498: [25858],
	2306952717: [33028,35585],
	2306953056: [770,17666,20226],
	2306957841: [260],
	2306958895: [320,8196,14112,25104,33296],
	2306960450: [260,13328,25096],
	2306962728: [8961],
	2306963076: [16642],
	2306964297: [32514],
	2306968564: [9729],
	2311492046: [16392],
	2311675799: [13314,17412,22280],
	2313392586: [528,1040,17472],
	2339133826: [288],
	2342800954: [17412,22280],
	2342802381: [26881],
	2342819097: [14594],
	2343064460: [1284],
	2343078842: [13344],
	2343128790: [15873,17666],
	2343128928: [17666,20226,28674],
	2343131513: [17666],
	2343132035: [15873,36364],
	2343133713: [260],
	2343587341: [29448],
	2343591765: [29186],
	2343591831: [320,11522,13378,22280,26369,34818],
	2343733731: [13344],
	2344509683: [25104],
	2346014462: [21506],
	2346022720: [16130],
	2346027989: [770,11272,25345,30721],
	2346028999: [21506],
	2346555544: [20738],
	2347731430: [14594],
	2348043789: [13072],
	2348044843: [13072],
	2348045261: [9729],
	2348047508: [26881],
	2348049127: [26881],
	2348049934: [13328,17472,29186],
	2348054148: [23298],
	2348059009: [13120,17412,17666],
	2348059636: [17472],
	2348060615: [13072,13314,17412,17666,22280],
	2348061977: [2306,9729,26881],
	2348240736: [10754,16136,17666,19202],
	2348248130: [2052],
	2348252889: [29698],
	2348257289: [25346],
	2348258798: [528,1040,11522],
	2348896026: [17440],
	2348906469: [13072],
	2367655203: [260],
	2373352743: [34049,34305],
	2379307916: [8464],
	2380223053: [4360,4866,5122,23298],
	2381270714: [13320],
	2381549511: [2562,13576,14608,28940],
	2393591306: [23298],
	2406241354: [19970],
	2406256574: [17472],
	2406256624: [288,13344,33312],
	2411286026: [4368,23298],
	2412203654: [1056,8466],
	2412203802: [288],
	2412205079: [514],
	2412211361: [514,8450],
	2413317645: [1800],
	2413319308: [23300],
	2413319976: [21762,35841],
	2413323823: [3330,16130,19202,25345,32258],
	2413324041: [21762],
	2413332865: [8961,26369],
	2413333983: [23300],
	2413383204: [25346],
	2413383210: [12804],
	2413383999: [4866],
	2413384677: [288],
	2413385438: [25345],
	2413389359: [21762],
	2413389879: [30465],
	2413390625: [25345],
	2413399005: [288],
	2413399993: [7428,12804],
	2413400524: [4866],
	2413590971: [4868,5124],
	2416528941: [29698],
	2416530381: [26881],
	2416534249: [29698],
	2416547097: [14594,26881],
	2417653733: [34818],
	2426621476: [25346],
	2426621482: [12802],
	2426622271: [5122],
	2426625073: [16138,25345,34305],
	2426626577: [19202],
	2426627574: [19970],
	2426627631: [21762,35841],
	2426638265: [7428,23298],
	2426638796: [5122],
	2432519693: [1568,13570],
	2432520747: [1568,10242,13570],
	2432531351: [13570],
	2432534604: [3336,12864],
	2432557056: [3332],
	2446104418: [1282,7428],
	2446157232: [2306,30210],
	2446157669: [14594,26881],
	2501463686: [2306,2564,23041,36100],
	2501480391: [8961],
	2505857332: [16392],
	2515423072: [13072],
	2515427857: [8720,13060],
	2515441134: [528,11522,17472],
	2518652287: [13320],
	2523156102: [3073],
	2523174750: [35073],
	2525974368: [3336],
	2525974463: [12864],
	2525975523: [21762],
	2525980150: [16160],
	2526304449: [1282],
	2533394817: [17666,30977],
	2539672563: [4098],
	2539675110: [3842],
	2539681600: [4384],
	2539803213: [4866,5122,23298],
	2558152639: [26369,34049],
	2558157387: [4356,26369],
	2560393842: [1282],
	2663084262: [770,10754,11268,16138,26113,26369,34049,34305],
	3758096416: [19201,36354],
	3758116486: [9217],
	3758133191: [544],
	3758161952: [25346],
	137445310562: [7425,17409,19457,34561],
	137445310573: [8449,16641,29697],
	137445310578: [10241],
	137445310579: [29956],
	137445376121: [4353],
	137445572713: [7681],
	137445769333: [20993],
	137445834784: [29954,30722],
	137445834854: [30466],
	137445834867: [11266,13569,20993],
	137446228084: [12801,26881],
	137446555765: [13313,17665],
	137446752370: [9730,14593,30209],
	137446883439: [26113],
	167511195749: [10241],
	167511261216: [21761],
	188980658273: [21250],
	210460934260: [23553,23809],
	416613924970: [13313],
	416613924978: [13313],
	416618250337: [14600,28930],
	416618250341: [34820],
	416618381421: [1281,25857],
	416618381422: [22274],
	416618381423: [25857],
	416618381427: [13313,19969],
	416618381430: [34817],
	416618512500: [257,33281,35073],
	416618578031: [257,7425],
	416618578034: [25090,35329],
	416618643557: [769,34049],
	416618709101: [5378,16898,28673,30724],
	416618905707: [4353,4609,21761,35841],
	416618905708: [3329],
	416618905711: [9985,20737],
	416618905714: [513,1025,8449,14593,15362,17409],
	416618905716: [1,1537,10497],
	416618905719: [1025,8449,13313,19969,22288,30466],
	416618971168: [17425],
	416618971247: [9474],
	416619036704: [513,10753,19969],
	416619036711: [1793,3585,17665,20225,33025,35586],
	416619036769: [19969],
	416619036772: [4353,14593],
	416619036775: [24577],
	416619036779: [1,1537,7937,11266,14849,20737,28417,29697],
	416619036783: [12801],
	416619036787: [257,513,7425,13313,19969],
	416619036789: [34820],
	416619036793: [3329,20481],
	416619298914: [4353],
	416619298916: [257,8705,13057,21761,33281],
	416619298917: [513,21761,25601,35841],
	416619298921: [5378,16898],
	416619298926: [34821],
	416619364384: [1537],
	416619364457: [28417],
	416619364459: [257,19969,20225,33281,34817,35841],
	416619364462: [22274],
	416619364473: [17409],
	416619429927: [13569,15617,20993],
	416619429989: [19969,25857],
	416619429992: [1793,2309,2561,2817,9731,14657,18689,24833,36097],
	416619561057: [29697],
	416619757673: [14081,33281],
	416619757683: [8705,13057,13313,19969,32513],
	420913152099: [13569,24577],
	420913152100: [26881,36097],
	420913414176: [25345],
	420913414243: [16132,30466],
	420913414245: [7425],
	420913414246: [257,11009,20993,33281,35073],
	420913676388: [17665],
	420914069618: [1,1537,10241,10497,13569,34561],
	420914069620: [3329,10241,12289,14600,19457,20225,20481,24833,33025],
	420914069621: [1281,7426],
	420914266223: [21761],
	420914462836: [2305,2817,14593],
	420914724896: [4353],
	425208119404: [1537,13569],
	425208119406: [257,13313,25089],
	425208119411: [257,33281,35073],
	425208381548: [1,1537,2305,7937,10241,10497,13569,14849,20481,20737,22529,24577,24833,28930,33537,34561],
	425208578159: [769,10753,12801,19201,25345,29697,32513],
	425208774761: [25345],
	425208774767: [257],
	425208840303: [4353],
	425209036910: [27137,27905],
	425209036915: [21761,25860],
	425209036917: [257,513,769,10753,13313,25089,33025,34049],
	425209233505: [1537,2305,7937,10241,13569,20737,22529,24577,24833,28930,30209,36097],
	425209233525: [28930],
	425209364512: [1025],
	425209430132: [1537],
	429498826850: [11266,35841],
	429498826852: [1537,7937,13569,20737,24833],
	429498826857: [21761],
	429498826860: [10753],
	429498826862: [8193,13313,17665,19969,20225,22274,28673],
	429498826863: [1,1793,2305,2561,2817,7425,7937,8705,9729,14600,18689,19457,23044,24833,28417,30466],
	429498826866: [2305,36097],
	429498826867: [20737],
	429498826869: [24833],
	429498826871: [769,10753],
	429503086692: [21761],
	429503086711: [35073],
	429503348833: [13569],
	429503348835: [12801],
	429503348836: [3585,17409,23056,33025,35585],
	429503348838: [29697],
	429503610979: [34817],
	429503610980: [257,513,1025,8449,11521,13057,13313,14081,18945,21761,25089,28673,35841],
	429503610996: [22529,24833,28930],
	429504004128: [513,28417],
	429504004197: [513,1025,13313,14081,18945,21761,22274,25089,35841],
	429504004205: [3329],
	429504004206: [13313,13825,14624],
	429504004213: [29697],
	429504200815: [1537,7937,13569,14600,22529,24577,24833,28930],
	433793794155: [21761],
	433793794159: [16129,23297],
	433793794169: [513,1025,5128,8449,18945,25090],
	433794252900: [16144],
	433794252908: [16132,30466],
	433798053987: [3329,19969],
	433798053996: [21761],
	433798054003: [769,11266,26113,29697,34049],
	433798054006: [1537,1793,2561,2817,7937,9985,13569,13825,14600,14849,15362,19457,20737,23044,24577,24833,34561],
	433798185057: [257,34817],
	433798250593: [257],
	433798316141: [1281,21761,25345,25860,35841],
	433798316148: [4353],
	433798381670: [4353],
	433798578292: [3329,12289,12801,33025],
	433798774885: [27137],
	433798774895: [1281,25860],
	433798774896: [19969],
	433798840425: [1281,19969,25860,33281,34817],
	433798840431: [34820],
	433798905895: [1281,3585,17665,20225,22274],
	433798905956: [4353,36609],
	433799036960: [10241,13569],
	433799037029: [257,8705,13057,33281,34817],
	433799037039: [8194,34817],
	433799037043: [4353,7425],
	433799168100: [257,1025,7425,8193,13057,13313],
	433799168109: [1,17665],
	433799168115: [257,22786],
	433799168119: [33281,35073],
	433799168121: [3329,33281,35073],
	433799233637: [3329,29442],
	433799233641: [4353,4865],
	433799233646: [22274],
	433799299111: [10241,10753,16144,25345,26113,34049],
	433799299173: [257,8193,8705,13313],
	433799299177: [5377,16897],
	433799299186: [1537,22529,28930],
	433799299191: [9474,33025,35585],
	433799430245: [8449],
	433799561315: [1793,2561,2817,3074],
	433799561328: [513,1025,21761],
	433799626784: [8193,8705,15105],
	433799692389: [1,1537],
	438088761449: [8193,13313,18945],
	438088761463: [13313],
	438088761465: [10753,11011,19969],
	438093021289: [7425],
	438093021292: [1537],
	438093021293: [21761],
	438093021298: [4609],
	438093021302: [769,1281,26370],
	438093283429: [1281,25861],
	438093283447: [35073],
	438093348965: [25090],
	438093545574: [27137],
	438093545582: [9985,13825,14624,35841],
	438093545586: [11266,13313,23553,23809],
	438093938802: [9474],
	438093938805: [1281,27137],
	438094135401: [15105,21761],
	438094332014: [17409],
	438094332018: [3841,4609,11777,17153,26625,29953],
	442383728738: [1793,2561,2817,3074],
	442383728751: [28417,30209],
	442387988598: [1281],
	442388250656: [2305,26881,36097],
	442388250724: [1537,2305,7937,9729,10241,10497,13569,14593,14849,20737,24577],
	442388250740: [25345],
	442388512886: [25345],
	442388840559: [2561,2817,14600,20737,22529,24577,24833,33537,35329],
	442388906016: [10753],
	442388906089: [8449,17425,23056,25345,30724],
	442388906094: [8449],
	442388906095: [13825,14624,17409],
	442388906100: [7426,8449],
	442389299301: [257,11266],
	446678696047: [6145],
	446682955876: [257,8449,17409,21761,25860],
	446682955888: [257,1025],
	446682955890: [17409],
	446682955891: [513,21761,25089,25861,35841],
	446682955892: [12801,16129,23297,33793,34306],
	446682955894: [15362,17425,19969,21761,35841],
	446683152498: [1537,22529,24577,24833,28930],
	446683218017: [8449],
	446683218029: [3329,29442],
	446683218030: [257,1025,5633,8193,10753,11011,13057,14081,14593,16132,19714,19969,21250,33281,34049,35073],
	446683218036: [513,8193,13057,30466],
	446683218038: [3329,6145],
	446683218041: [13313],
	446683480172: [11009,16132],
	446683480174: [2049],
	446683480178: [27137],
	446683480179: [12801,14081,16129,23297,33793,34306],
	446683873391: [26881],
	446683873392: [8449,17425],
	446683873395: [513,3329,14081,29442,35841],
	446683873397: [1025,1793,2050,2305,9729,14593,15874,21761,24577,26881,28673,36097],
	446683873399: [513,1025,11521,13057,14081,18945,19969,21761,33793,35841],
	446684200992: [7425],
	446684201062: [35073],
	446684201064: [27137],
	446684201075: [5377,16897],
	446684528752: [257,8705],
	450973663329: [18945],
	450973663331: [16132],
	450973663336: [1025,8193,8705,13313,15105],
	450973663338: [1025],
	450973663342: [36097],
	450973663344: [12801],
	450973663346: [8193,13313],
	450973663347: [25345],
	450973663348: [2050,2305,17409,20737],
	450973663349: [8449],
	450974122092: [257,10241,16132],
	450974122102: [1025],
	450978054248: [513,1025,29441,32257,33025],
	450978119780: [257,20737,28417],
	450978119785: [33025],
	450978119790: [17665,19969,20225,22274,28673],
	450978185316: [8449,17409,25090],
	450978185334: [25601,28673],
	450978250784: [11266,15617],
	450978316398: [14081],
	450978709605: [11266,14656,17409,21761],
	450978775147: [257,7426,28673],
	450978840690: [13313],
	450979102752: [513,1025,7425,25345,25860],
	450979102830: [1281,17665],
	450979102832: [34817],
	450979102835: [25857],
	450979102836: [9729,14593,26881,36097],
	450979168355: [2305,9729,36097],
	450979430516: [27137],
	455273807970: [17409],
	455274201203: [8449,14593,16144,20993,34049],
	459563597929: [30466],
	459563597935: [1537,3329,20737,24833],
	459563597940: [22276],
	459563597945: [1537,20737],
	459568119909: [24833],
	459568119918: [14624],
	459568119920: [1281],
	459568382064: [1537,2561,2817,13569,14600,15362,19457,22529,23044,24577,24833,28930],
	459568709743: [1025,7426,8449],
	463858565220: [11266,14849,20737],
	463858565223: [12801],
	463858565225: [14081,20737,21761],
	463858565229: [513,1025,1537,2050,11521,21761],
	463858565231: [1537,28930],
	463858565237: [35586],
	463858565241: [769,34049],
	463862825059: [36097],
	463862825070: [8449,17425],
	463862825075: [257,5890,8449,13313,14337,22276],
	463862825076: [257,8193,19714,35073],
	463863021678: [1793,17665,22274],
	463863087203: [31234],
	463863087204: [257,34817],
	463863087206: [3841,7426,12545,16386,17921,18177,18433,26625,36609],
	463863087220: [10241,13825],
	463863349355: [769,1281,19969,21761,25345,25857,29697,35841],
	463863349358: [257,34820],
	463863349363: [1537],
	463863545967: [17665,21250,29697],
	463863742574: [35073],
	463863742575: [1281,21761,25345,25861,35841],
	463863742582: [1281,19969,21761,25857],
	463863808115: [10753,11009],
	463864004709: [20993,22786],
	463864004719: [1025],
	468153532513: [16641],
	468153532518: [1537],
	468153532519: [1537],
	468153532520: [28417],
	468153532521: [29697],
	468153532523: [13313,20737],
	468153532525: [4865],
	468157792359: [257,8193,8705,13313],
	468157792363: [2305,9729,19201,25345,26881,32001,36097],
	468157792377: [3585,17665,35585],
	468158054497: [2305,9731,13057,14593,21761,23056,25345,26881,28417,29697,32001,36097],
	468158054509: [257,7426,8449,21761,25857,34817],
	468158054511: [8705,15105],
	468158054516: [3329,7426,33793],
	468158316647: [257,17409,25089],
	468158709869: [21761,35073],
	468158709874: [13569,20737,28417],
	468159103091: [17665],
	468159365152: [4865],
	468159365235: [1537],
	472448499809: [257,2305,19714],
	472448499812: [11521,18945,34561],
	472448499813: [13313,19969],
	472448499816: [1537],
	472448499817: [17409,21761],
	472448499821: [4865],
	472448499827: [30466],
	472448499831: [9985,10753,11521,14624,16144],
	472448499833: [769,34049],
	472452759656: [1537,24577,31489],
	472452956268: [13569,28417],
	472452956271: [1,1537,2050,14849,20737,22529,24577,24833],
	472452956275: [1537],
	472453021793: [4353,4865,12033,17153,26625,29953],
	472453021796: [23056],
	472453021797: [10753,13825,17425,21761,25860,28673],
	472453021801: [1537,12289,14849,20481],
	472453021811: [22786],
	472453021812: [27137],
	472453021814: [1,1537,1793,7941,10241,10497,13569,14849,17665,19457,19969,20225,20737,22274,22529,24577,28417,28673,30466,33537,34561,35329],
	472453021816: [13313,35073],
	472453152800: [25857],
	472453283939: [17409],
	472453283943: [13313],
	472453283955: [513,14624],
	472453414944: [25601],
	472453415017: [17409,35841],
	472453611625: [8449,17409],
	472453611631: [1793,3585,17665,33025,34817],
	472453677088: [13825],
	472453677100: [14593],
	472453677154: [17665,20225],
	472453677166: [20481],
	472453677168: [1,1537,2305,24577,30209,31489],
	472453677170: [13313,22288],
	472453677172: [1537,1793,2561,2817,3074,6914,7170,7681,13569,15362,17665,18689,20481,23044,28417,33537,35329],
	472453677175: [34049],
	472453939301: [35329],
	472453939305: [17409],
	472453939316: [2308,9730,11266,14657,36097],
	472454004837: [1537,13313,17425,23056,25090,28673,29697,32513],
	472454004840: [27137],
	472454004841: [8194,28673,32513,33281,35073],
	472454004850: [5377,16897],
	472454004851: [8194,13313],
	472454004853: [257],
	472454135917: [1,1537],
	472454332525: [20737],
	472454332527: [3329],
	472454332532: [3329,20481],
	476743467106: [1281,10753],
	476743467110: [10753],
	476743467113: [513,13569],
	476743467115: [25090],
	476743467117: [4865,25345],
	476743467118: [1537,1793,2561,2817,7681,7940,10241,13569,14600,15874,17665,19457,20225,20737,22274,24577,24833,28417,28673,33537,34561,35329],
	476743467119: [17665,20225],
	476743467120: [17665],
	476743467122: [17665],
	476743467123: [14593,16641],
	476743467127: [769,19201],
	476743467129: [513,1025,21761,25601],
	476748054560: [12289],
	476748054644: [1025,19969,22288],
	476748251236: [1793,2561,2817,14600],
	476748382305: [17409],
	476748382313: [257,5378,16898,20737,21761,28417,30724,35841],
	476748447844: [1,1537,13569,14849,20737,22529,24577],
	476748447845: [1537,14337],
	476748513385: [8449,17409,25090],
	476748513389: [257,2049,14337,31234,33281],
	476748513392: [34821],
	476748578855: [1793,2561,2817,7681,7940,13569,14600,14849,15874,17665,19969,20737,22274,23044,24577,28417,33537,34561,35329],
	476748578915: [257,8193,8449,19969,33281,35073],
	476748578921: [257],
	476748578924: [25345,30466],
	476748578932: [1793,2561,2817,28417],
	476748644460: [17409],
	476748644464: [26881,30209],
	476748710004: [29697],
	476748841067: [25345],
	476748841076: [513],
	476748841081: [257,8193],
	476748906612: [1281],
	476748972133: [34820],
	476748972136: [3074,3329],
	476748972137: [25857],
	476749037607: [10753],
	476749037671: [17425],
	476749037684: [9474],
	476749103205: [36609],
	476749168750: [1281],
	476749168755: [13313],
	481038434403: [36609],
	481038434409: [20737],
	481038434414: [1],
	481038434420: [12801],
	481042694259: [8449,13313,28930],
	481042694261: [1,1537,19457,24577],
	481042956402: [31234],
	481043153010: [257,13057],
	481043218531: [10753,19201,25345,29697],
	481043611753: [5378,16898],
	481043611755: [24321],
	481043611763: [34821],
	481043677298: [26370],
	481044004972: [1537],
	481044004980: [7426,28930],
	485338972271: [257,8705,13057,33281,34820],
	489628368995: [12801],
	489628368997: [4609],
	489628369000: [4353,4865],
	489628369004: [3841],
	489628369005: [769,11266],
	489628369010: [4097],
	489628369012: [12289],
	489632628848: [22529,28417,28930],
	489632825445: [2049,8194,13313,14337,28673,30466,32513,33281],
	489632825449: [34820],
	489632825459: [2049,8705],
	489632890919: [10753,11009],
	489632890977: [257,33281,34817],
	489632890982: [10753,17409,25345],
	489632890983: [1537,10241,22529,24577,24833],
	489632890993: [257,2049,14337,31234,33281,34817],
	489632890994: [4353,12033,17153],
	489632890995: [22786],
	489632890998: [13313,14337,22276],
	489633022053: [1,1537,2561,2817,7937,10241,10497,13569,14600,14849,15362,19457,20737,22529,23044,24577,24833,28930,35329],
	489633022063: [21761],
	489633087585: [3585,35585],
	489633153127: [4097,12545,16386,17921,18177,26625,36609],
	489633153131: [22529,24833],
	489633284211: [11266,12801],
	489633349737: [257,13313,22276],
	489633546338: [257,16144],
	489633546347: [1281],
	489633546349: [9474],
	489633546356: [257,8194,13057,33281,34817],
	489633742949: [2305,9729,14593,26881],
	489633808495: [5377,16897],
	489633874017: [3585],
	489633874021: [13825],
	489633874024: [11777,17153,26625,29953],
	489633874030: [21761],
	489633939555: [257,2049,14337,31234,34821],
	489634201705: [17409,30724],
	489634201716: [3329],
	493923336289: [1281],
	493923336292: [14593],
	493923336294: [9474],
	493923336295: [25345],
	493923336301: [1281,13313],
	493923336302: [2050,7681,20737],
	493923336306: [7425],
	493923336307: [1281,16132,30466],
	493923336308: [1281,14081],
	493923336311: [2308],
	493927596134: [17409],
	493927596135: [34820],
	493927596137: [257,8195,8705,13057,13313,14081,15105,24321,28673,32513,33281,34817],
	493927596141: [21250,23297],
	493927596151: [257,1281,7426,8194,21761,25857],
	493927596153: [257,28673,33281,34817],
	493927858276: [257,5896,7425,8449,13313,17409,21761,22276,25857],
	493927858277: [8449,35841],
	493927858290: [4865,12033,17153],
	493927858291: [12033,17153,26625,29953],
	493927858294: [27137],
	493928054881: [1025],
	493928054885: [8705,13313,15105],
	493928054895: [257,513,1025,13313,14081,17409,19969,25089,29697,32257,33025,34817,35585],
	493928120418: [3585,10753,11009,17409,29697,35585],
	493928120420: [4353,4865],
	493928120421: [4353],
	493928120435: [21761,28673,34817],
	493928251493: [257,8194,8705,13057,13313,14081,15105,20225,24321,28673,29697,32513,33281],
	493928251507: [8194],
	493928382565: [1281,21761,25860],
	493928513568: [16132,30466],
	493928513644: [1281],
	493928513645: [3329],
	493928513647: [257,35073],
	493928513650: [2305,9731,14593,26881,32001,36097],
	493928513653: [1281,21761,25345,25861],
	493928775784: [5377,16897],
	493928775785: [1281,28417],
	493928775792: [9729],
	493928841326: [17665],
	493928906864: [257,8193,8449,8705,13057,13313,17409,17665],
	493928906866: [3585,12289,29697,33025,35587],
	493929037925: [25601],
	498218303586: [1537,20737,35841],
	498218303588: [7937,14849],
	498218303589: [20225],
	498218303592: [4353],
	498218303595: [3585,20737],
	498218303597: [4865,30466],
	498218303598: [1,7937,14849,20737],
	498218303605: [16144],
	498218303609: [769,10753,26113],
	498222563435: [769,1537,12801,13569,22529,24833,25345],
	498222563438: [4609,11777],
	498222563443: [25860],
	498222563445: [17409],
	498222563449: [1537,9985,13825],
	498222825573: [27137],
	498222825580: [8194,13313,19969,33281,34817],
	498222825582: [8449,17425],
	498222825590: [3329],
	498222825592: [257,34817],
	498223087715: [25345],
	498223480864: [21505],
	498223480940: [257,8195,8705,13057,13313,15105,17665,28673,32513,33281,34817],
	498223480941: [257,8193,19714,35073],
	498223480943: [7425],
	498223480944: [1,1537,7937,8962,10241,10497,13569,14600,14849,19457,20737,22529,24577,28161,28417,33537,34561],
	498223480946: [33025],
	498223480949: [20737],
	498223677561: [15874],
	498223808617: [33793],
	498223808623: [14081,34820],
	498223874145: [2305,8449,9729,14593,30209,36097],
	498223874164: [257,14081],
	498224005221: [27137],
	498224136304: [33281,34817],
	502513270883: [20993],
	502513270885: [19969],
	502513270887: [6404],
	502513270891: [2050,11521,21761],
	502513270892: [10753],
	502513270893: [769,26113],
	502513270896: [769],
	502513270898: [13313,25090],
	502513270899: [8193],
	502513270900: [769,10753,26113,26370],
	502513729650: [20225],
	502517792883: [29697,34820],
	502517923943: [257,8194,8449,28673,34817],
	502518055028: [10497],
	502518382691: [9985],
	502518382700: [257,8193,33281,35073],
	502518382706: [35073],
	502518382707: [3585,35073],
	502518513775: [257,5952],
	502518644768: [5128],
	502518644839: [10497],
	502518710373: [10753],
	502518710376: [20993],
	502518710389: [257,13313,19969,22288],
	502518775909: [257,8194],
	506812760174: [8449,35073],
	506813415529: [34820],
	511103205473: [10753,16144,25345],
	511103205475: [18945],
	511107465321: [1,1537,2305,7937,14593,20737,24577,28417,30209,36097],
	511107465326: [257,8449,9729,10753,12801,13825,16132,17425,25345,29697,32257],
	511107465331: [257,513,1281,7425,13313,21761,25089,25861,32257,33793,35841],
	511107465332: [8449],
	511107465337: [11266,24066],
	511107727392: [257,16132],
	511107727461: [8193],
	511107727470: [7425],
	511107727474: [257,513,1281,7425,8449,13313,17409,21761,25601],
	511107924065: [513,1025,2049,8193,11521,13057,14081,14337,16641,18945,19969,29441,33793,35841],
	511107924069: [513,1025,4865,6401,11521,19969,33793,35841],
	511107924079: [513,1025,11521,13057,14081,18945,29441],
	511107924089: [513,1025,11521,13057,14081,16144,18945,19969,33793,35841],
	511107989612: [257,513,13313,16132,17409,25089,29697],
	511107989619: [19969],
	511108317299: [1281],
	511108382830: [257,1025,1793,17665,19969,21761,22274,25090],
	511108382834: [257,13057,14081,34820],
	511108382837: [257,513,10753,13313,21761,25089,29697,34049],
	511108579433: [257,8705],
	511108579439: [2305,9729,14593,26881,36097],
	515402432621: [257,8705,13057,18945,33281,34820],
	515403677728: [257,4353,8193,19714],
	519693140067: [26370],
	519693140077: [4865],
	519693140079: [12289],
	519697662049: [7425],
	519697662060: [34817],
	519697662066: [4865],
	519698317429: [5121],
	519698382953: [22288],
	85763216346069: [30721],
	85763273352969: [21762],
	85763314519005: [34818],
	85763364386571: [30721],
	85806165282346: [2052],
	85806165289761: [13316],
	85806168041224: [29185],
	85819072996720: [1544],
	85819089636998: [1544,7937,13826,24833],
	85819108317447: [25601],
	85819116906341: [29444],
	85819129032934: [10242,24833],
	85819134403308: [2818],
	85819149733605: [1800,17666],
	85819149746429: [25601],
	85819242930447: [26881,36097],
	85819284607666: [14594],
	85819326090886: [1544,13826],
	85819335659142: [10512],
	85819348307469: [20226],
	85819348307590: [1,14850],
	85819348344832: [13570],
	85819368099462: [10242],
	85819368114561: [20738],
	85819368115113: [17412],
	85819368119995: [20226],
	85819373084943: [17412],
	85819395703166: [13826],
	85819448184767: [25601],
	85819455917920: [28674],
	85819455928095: [13344],
	85819484622470: [24833],
	85819587389786: [25092],
	85819707117190: [1,1600,6657,7937,13576,20738],
	85819707117408: [13584],
	85819707117965: [10242],
	85819707121266: [20738],
	85819707128737: [2562,10242,13826],
	85819707133296: [4384],
	85819707137723: [10242,13570],
	85819707154432: [13570],
	85819753074771: [29444],
	85819762039706: [3586,29444,35587],
	85819870641901: [1544,24833],
	85819905625613: [20226],
	85819905627210: [528],
	85819905628447: [25601],
	85819905637271: [32516],
	85819905641463: [26113],
	85820048494093: [20226],
	85820048494214: [1,1544,6657,7937,10242,13576,13826,14850,15361,20738],
	85820048494989: [1544,13586,28418],
	85820048499303: [31233],
	85820048504104: [3073],
	85820048510985: [3073],
	85820048531456: [13570],
	85820052688518: [25858],
	85820085133207: [29452],
	85820274936193: [1544,1800,10242,13826,15361,22530,28940],
	85820404625638: [1544,24833],
	85917837201661: [33028],
	86012336295496: [576,1056,11522,13064,14096,18952,21762,35841],
	86029506334603: [8736],
	86085410328536: [21506],
	86085439738253: [288,13576],
	86171555421030: [19970],
	86365618916864: [3344],
	86562309573620: [288],
	86587854048863: [10242],
	86587854054902: [17440,18960],
	86648404929697: [21506],
	86682354093044: [8720],
	86682831640360: [17412],
	86739153080000: [25092],
	86974397239066: [528,13344,14144,17440,30465],
	86974699300919: [514],
	87120430389032: [21506],
	87275044955695: [17440],
	87275114024461: [20226],
	87275114036129: [10242],
	87275315552217: [16136],
	87275449830925: [28674,35841],
	87275464118942: [19970],
	87275464125601: [35841],
	87275732699212: [15618],
	87275746988115: [13376],
	87275755953050: [17440],
	87276083515335: [13344],
	87276261433615: [12292],
	87812267398047: [10242,20738],
	87864578493965: [20482],
	88357375856139: [1,7937],
	89341958836064: [17666],
	89370988989965: [20226],
	89370988990554: [10242],
	89370988991144: [24578],
	89370988994308: [10242],
	89370988999976: [14850],
	89370989005185: [10242],
	89371058066088: [1],
	89371329122127: [1544,10242],
	89371357312832: [10242],
	89371378077184: [24833],
	89371378083134: [1600],
	89371378087744: [1600,10242],
	89371747908425: [14850],
	89371811479315: [10242],
	89372092885047: [1544],
	89509549592064: [12292],
	89568785097233: [26881],
	89568785098287: [14594,16642],
	89568785107329: [9729],
	89667341743400: [20226],
	89667612336657: [17666],
	89830777851913: [29698],
	89912339028349: [16160,25601],
	89912667903257: [25345],
	90187032784389: [29444],
	90273000084524: [8196],
	90273000088141: [8452],
	90273271865873: [17412],
	90273271876596: [13058],
	90345946576168: [20226],
	90345957919732: [8736],
	90345985166982: [10512],
	90346217169425: [13584],
	90346236376863: [2050,20738],
	90346239315467: [2050],
	90346245148294: [24833],
	90346288023628: [14338,20738,31233],
	90346308859712: [13570],
	90346327736810: [17666],
	90346365084177: [20226],
	90346711240326: [24833,34561],
	90346765246993: [13584],
	90346766171885: [1544,10512,13570,24833],
	90367913643578: [10242,10512,13570,14850],
	91548537015821: [28674],
	91548537016875: [1800,20226],
	91742856647116: [8480],
	91944095867123: [21506],
	91944113364017: [10242],
	92158950924399: [34818],
	92180425761673: [1552],
	92270427722683: [21506],
	92271194623840: [17412],
	92287271785455: [10754],
	92287285939846: [16160,16385],
	92287285944064: [16160],
	92287285950084: [15618],
	92549801135750: [33312],
	92550303354823: [13344],
	92679149543953: [1040,21506,28674],
	93121365564913: [17416],
	93245049497135: [23041],
	93777625441839: [23041],
	95512887514151: [1544,13570],
	95512979329421: [288,13576],
	95513217422375: [1544,13570],
	95830734950719: [25092],
	98394715281789: [25092],
	98394723210263: [514],
	98394761549608: [21506],
	98416618918895: [15618],
	98416618923449: [15618],
	100430802935609: [34818],
	100645639182717: [16160],
	100658498784902: [1040],
	101126314495351: [36097],
	101126376945284: [5384,16900],
	101221204906009: [8464],
	101366931345125: [24578],
	101367018376838: [16385],
	101367936536106: [16385],
	101367936542775: [7937,10242],
	101453321887987: [21506],
	103720474530201: [17412],
	103845130111361: [528],
	103992095231770: [21506],
	103992095237679: [2306,26881],
	104454916043689: [13344,21762,28418],
	104455111136295: [16160],
	104455111138150: [21506],
	104455545125649: [288,13344,28418],
	104472094010885: [3586],
	104811732233377: [1600,2050,7937,14850,16388,20738,24578],
	104811797570065: [29185],
	104811909450740: [1544,2050],
	105026162413887: [8456],
	105039582613166: [514],
	105507180286029: [13344],
	105614559176759: [25092],
	105614559181719: [32516],
	105807955651362: [21506],
	106598102830455: [25092,29452],
	106598804852819: [11522,25092,33312,34818],
	106599100272480: [17412],
	106599136453137: [260],
	106599141373572: [9729],
	107822237578884: [15873],
	107826463462812: [35841],
	107826463464972: [28674],
	107826463465715: [10242],
	107826463471589: [3586],
	107826463473917: [17416],
	107826463479552: [20226],
	107826468834829: [3586],
	107826468850049: [17416],
	107826477616698: [13376],
	107826478076911: [17416],
	107826525919495: [8512],
	107826559934612: [20738],
	107826562158309: [17416],
	107826566171636: [13344,28674],
	107826566172615: [8480],
	107826616230131: [288],
	107826616241140: [35841],
	107826730139343: [1056,17412],
	107826753262109: [29185],
	107826765516360: [17440],
	107826765522999: [17440],
	107826780539892: [26881],
	107826803073799: [29456],
	107826803604375: [8456],
	107826815399556: [26881],
	107826815399744: [29456],
	107826852026078: [34561],
	107826868358132: [14594],
	107826881920719: [13316],
	107826888660007: [1544],
	107826888662065: [20738],
	107826888695808: [1040],
	107826955638568: [17412],
	107826976478187: [20226],
	107826976492457: [20226],
	107827142353167: [2306,14594,16642,26881],
	107827142366469: [14594],
	107827151206155: [30721],
	107827151212487: [8480],
	107827318050317: [17416],
	107827333586417: [8480,13570,17416],
	107827460929156: [2306,26881],
	107827465129927: [8480],
	107827465453247: [5384],
	107827496571410: [8480],
	107827497557911: [5892],
	107827502020228: [260,2306,16642],
	107827502020416: [13344],
	107827502026695: [288,28674],
	107827567283941: [288],
	107827570505348: [26881],
	108084513437316: [23298],
	108110695336873: [11268,17412,17666],
	108294614897200: [35841],
	108848665678278: [33028,35586],
	108849356895876: [23298],
	108857887060662: [1544],
	108883704309295: [9729],
	108883716634244: [23298],
	108883749794380: [17412],
	109273869355997: [14850],
	109274686120465: [25346],
	109747038217775: [34818],
	109747446637073: [19970],
	110081321299461: [29444],
	110082513260166: [23041,36097],
	111296800055567: [1568,14594,26881],
	111296894225979: [24578],
	111318963082279: [20738],
	111632027444176: [13328],
	111882014389892: [1282],
	112052720592374: [8480],
	112323480621016: [21506],
	112353358997039: [8208,17440,25092],
	112353461304215: [32516],
	112353694799656: [17412],
	112710242422285: [1544,14608],
	112710242423339: [14850,19458],
	113242653166549: [21506],
	113252110522152: [21506],
	113289673200593: [34818],
	113289673201448: [288],
	113289673214964: [288,17412],
	113289777008283: [25092],
	113290082340352: [35073],
	113290174883593: [514,1040,25092],
	113290407212676: [15618],
	113440410919507: [17412],
	113441082598959: [25346],
	113684798000651: [770],
	114595753389217: [17666],
	118074355781634: [16160],
	118074489009984: [5384,16900],
	119440063286918: [13826],
	119440116243354: [29444,33028,35587],
	119440131648725: [25601],
	119440278966042: [21506],
	119440352315777: [1544,10242,13826],
	119440372095357: [3586,29444,33028],
	119440372108201: [13826],
	119440372108663: [29448],
	119440373942721: [16160],
	119440407615869: [29444],
	119440425250309: [3586],
	119440474197690: [20226],
	119440474198971: [19970],
	119440742772229: [29444],
	119441088663392: [28418],
	119441089122127: [29444],
	119441093593473: [28418],
	119441162066301: [29444],
	119441260976280: [15618,16160],
	120171235986944: [288],
	120432500893231: [34818],
	124689196277749: [288],
	127201213698603: [19458],
	128815968636550: [14596],
	128815968646976: [10242,13826],
	128815976569114: [25092],
	128816239239129: [24833],
	130310638239598: [4866,5122],
	130310936158237: [9729],
	130311022136845: [32514],
	130311022138602: [32514],
	130311022152705: [32514],
	130770869974660: [5384,16900],
	130891129058948: [5384,16900],
	130891501758309: [33793],
	131410191349380: [5384,16900],
	131410820101764: [5384,16900],
	135430217427745: [21506],
	135554771471883: [1,20738,23041],
	135554771483465: [2050],
	135889779784599: [32516],
	135889791503944: [32516],
	139446437498502: [1040],
	139720889761555: [1544],
	141056811831756: [29186],
	141825424589053: [770,10754,26113],
	141825526879306: [11522],
	141825529252809: [11522],
	141826778165478: [26113],
	142843598432101: [34561],
	142843598462976: [1040],
	149861308403738: [514],
	151188453290294: [30465],
	151188453296513: [19970,33028,35585],
	151188858168761: [15618],
	151188858169097: [15618],
	151188960071520: [17666],
	151189132174895: [9729],
	151485622996525: [5384,16900],
	151486056206796: [29186],
	153559611039987: [1282],
	153559611045643: [30465,30721],
	153559611052493: [26881],
	153589340004247: [29444],
	153589340007941: [25092],
	153589340015991: [25092],
	153589629948364: [29186],
	153632445779466: [29186],
	153650297985405: [16160],
	153676274094906: [29186],
	153676274110924: [29186],
	153748252937739: [770],
	153816973282277: [17440],
	153881397779354: [3586,35585],
	153881494244998: [9730,36097],
	153882076666929: [25346],
	153882076669487: [9729],
	153882088993705: [20738,21762,28418],
	153882436337676: [28418],
	153882500486167: [28674],
	153882500499841: [21506],
	153882589744774: [9730,23041,28418],
	153937294806880: [17666],
	153938355376683: [20482],
	155166651441152: [288],
	157703988077073: [16160],
	158086169925173: [288],
	158086266048282: [21506],
	158159337967117: [25092],
	158159337971955: [33028,35585],
	158159590085163: [1544,7937],
	158159590089570: [26881],
	158159590095767: [10242,14850],
	158159698219443: [3586],
	158159698219568: [264],
	158159698223347: [35586],
	158159698235401: [29444],
	158160219299735: [8480],
	158163885051584: [21762],
	158163885066625: [19970],
	158163919133745: [30465],
	158163968019981: [13826],
	158163968026159: [25346],
	158164616762391: [1282],
	158369638601210: [3586],
	158370830569094: [23041],
	158429790360674: [28418],
	158429790368681: [28418],
	159031062714665: [29185],
	159031249953297: [29185],
	159031250672701: [4612],
	159031300804109: [10242],
	159031300810287: [25346],
	159031464710169: [8480],
	159031468450321: [17412],
	159417679696552: [1],
	159417709317861: [12292],
	160311360393225: [26881],
	163935924157335: [20738],
	164374014611016: [25092],
	164850743397899: [528],
	164898680107945: [28418],
	165221214807817: [7440],
	165542262428906: [12292],
	166028562747232: [770],
	167797970859807: [1282],
	174527890214534: [15618,25345],
	246290606719087: [1281],
	246299197112435: [5128],
}


static func candidates(text: String) -> PackedByteArray:
	var gate := PackedByteArray()
	gate.resize(DEFAULTS.size())
	gate.fill(0)
	var window := 0
	for i in text.length():
		var unit := text.unicode_at(i) & 65535
		window = ((window & 0xffffffff) << 16) | unit
		if GRAMS.has(unit):
			for bit: int in GRAMS[unit]:
				gate[bit >> 8] |= bit & 255
		if i > 0 and GRAMS.has(window & 0xffffffff):
			for bit: int in GRAMS[window & 0xffffffff]:
				gate[bit >> 8] |= bit & 255
		if i > 1 and GRAMS.has(window):
			for bit: int in GRAMS[window]:
				gate[bit >> 8] |= bit & 255
	return gate


static func _hit(i: int, gate: PackedByteArray, text: String) -> bool:
	var bits := gate[i]
	if bits == 128:
		return true
	while bits:
		var bit := bits & -bits
		var expression: RegEx = _patterns[i][BIT_INDEX[bit]]
		if expression.search(text) != null:
			gate[i] = 128
			return true
		bits ^= bit
	gate[i] = 0
	return false


const BIT_INDEX := {1:0,2:1,4:2,8:3,16:4,32:5,64:6}


static func _topic(text: String, gate: PackedByteArray) -> bool:
	return (gate[37] != 0 and _hit(37, gate, text))


static func _old_target(text: String, gate: PackedByteArray) -> bool:
	return (gate[60] != 0 and _hit(60, gate, text))


static func _repeated_verb(text: String, gate: PackedByteArray) -> bool:
	return (gate[73] != 0 and _hit(73, gate, text))


static func _echo(text: String, gate: PackedByteArray) -> bool:
	return (gate[128] != 0 and _hit(128, gate, text))


# Rank 0 means no explicit ordinal. A negative value means ask again.
static func _ordinal(text: String, gate: PackedByteArray) -> int:
	if not (gate[106] != 0 and _hit(106, gate, text)):
		return 0
	var marks: Array[RegExMatch] = _patterns[106][0].search_all(text)
	if marks.size() != 1:
		return -1
	var token := marks[0].get_string().replace(" ", "")
	match token:
		"第两": return 2
		"第一": return 1
		"第二": return 2
		"第三": return 3
		"第四": return 4
		"第五": return 5
		"第六": return 6
		"第七": return 7
		"第八": return 8
		"第九": return 9
		"第十": return 10
		"second": return 2
		"third": return 3
		"fourth": return 4
		"fifth": return 5
		"sixth": return 6
		"seventh": return 7
		"eighth": return 8
		"ninth": return 9
		"tenth": return 10
		"eleventh": return 11
		"twelfth": return 12
	var chinese := token.begins_with("第")
	var digits := token.substr(1) if chinese else token.left(-2)
	if digits.is_empty() or digits.length() > 3 or digits.begins_with("0") or not digits.is_valid_int():
		return -1
	var k := digits.to_int()
	if k < 1 or k > 128:
		return -1
	var suffix := "th"
	if k % 100 < 11 or k % 100 > 13:
		suffix = {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")
	return k if chinese or token.ends_with(suffix) else -1

static var _opening := RegEx.create_from_string("\\A(?:(?:(?:(?=[abcdefghijlmnopstwy])(?:the|an?|my|our|this|that|your|just|please|only|both|now|then|first|next|again|either|one of|for me|i (?:(?=[cmpw])(?:mean|meant|want|choose|pick|prefer))|i(?:'ll| would|'d) (?:choose|pick|take|go (?:for|with))|(?:(?:(?=[a-z])(?:i (?:can|could) (?:barely |hardly )?see|(?:i )?lost sight of|all that's left is|(?:it(?:'s| has) )?got(?:ta| to) be)))|give (?:it to|me)|give|try|take|off|do|on|make (?:it|that|mine)|let's (?:do|go with)|how about|i'd like|go (?:with|for)|change (?:(?:that|this|my|the) )?(?:(?:(?=[ciops])(?:pick|choice|selection|one|it)) )?to|switch (?:it )?to|it is|it's|actually|no|yes|to|on|at|of|with|would you|can you|could you))(?: +|\\Z))|(?:(?=[一下不个也你先再别去只对将就帮想我把拜拿换是替来用的直给能要请跟轮还这选那麻])(?:一下子?|一遍|一次|下|拜托|麻烦你?|帮忙|帮我|替我|请你?|给我|来个?|想要?|就要?|我要|我选|想选|别给|不用给|直接给|还是给|能给|轮到|我是说|还是|用|拿|跟|把|将|给|先|再|只|选|换成?|是|去|也|去把|[一这那个][个件只张台棵辆把套种条对组位颗枚本]?|对着|用|要|的|我|你)) *){1,12}")
static var _spatial := RegEx.create_from_string("\\A(?:(?:(?=[cfnv])(?:far |very |closest |farther |furthest |farthest |nearest ))?(?:right|left)(?:most|[- ]hand)?|(?:nearest|closest|furthest|farthest)(?: to (?:me|you))?)(?: +|\\Z)|\\A(?:(?=[你侧准右在头对屏左我手挨旁最正画的离紧贴距跟边近这远那里镜靠面])(?:画面|屏幕|你|我|离[我你]|距离[我你]|在|靠|挨着?|旁边|正对着?|紧靠|贴近|准星|对着|镜头|跟前|面前|手|这边|那边|最近|最远|最|左|右|边|头|侧|面|近|远|里|的|那个|这个|那只|这只|那件|这个)){1,12}")
static var _axistail := RegEx.create_from_string("\\A(?:(?=[bcino])(?:near(?:est)?|close(?:st)? to|beside|by|in front of|next to|on (?:the |your |my )?(?:left|right))) *(?:me|you)?\\Z")
static var _closing := RegEx.create_from_string(" +(?:(?=[afinprtw])(?:please|for me|thanks?|right now|now|next|again|this time|first|if you can|if possible|would you|will you|then)) *\\Z")
static var _locator := RegEx.create_from_string("\\A(?:(?:(?=[abfinouw])(?:in|at|by|under|above|behind|beneath|beside|near|over|on|with|from|inside|outside|next to|below|of|within|between)) +|(?:(?=[上下前后旁背边里附面])(?:旁边|旁的|边上|里面|面的|上方|下方|背后|附近|前面|后面)))")
static var _unfinished := RegEx.create_from_string("(?:\\b(?:and|or(?! rather)|versus|vs)\\b|或[者是]?|和|以及)[^,.!?;]{0,42}|[^,.!?;]{0,42}(?:\\b(?:or(?! rather)|versus|vs)\\b|或[者是]?)|[,.;! …—]+(?:(?=[aimns不换改说])(?:(?:(?=[aimns])(?:no|sorry|i mean|i meant|make it|scratch that|actually))\\b|不对|改成|换成|说错了|说反了))[^.!?;]{1,36}\\Z")


static func _whole(text: String, gate: PackedByteArray, p_has_verb: bool, p_has_item: bool, p_many_verbs: bool, p_many_items: bool, p_offer: bool) -> String:
	var p_multi = (p_many_items or p_many_verbs)
	if ((gate[0] != 0 and _hit(0, gate, text)) or (gate[8] != 0 and _hit(8, gate, text))):
		return "cancel:withdrawn"
	if (gate[113] != 0 and _hit(113, gate, text)):
		return "cancel:withdrawn"
	if ((not (gate[114] != 0 and _hit(114, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[112] != 0 and _hit(112, gate, text)))):
		if (p_has_item and p_has_verb and (not p_multi) and (gate[125] != 0 and _hit(125, gate, text)) and (not (gate[1] != 0 and _hit(1, gate, text))) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[41] != 0 and _hit(41, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text)))):
			return "last"
		if ((gate[122] != 0 and _hit(122, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[2] != 0 and _hit(2, gate, text))) and (not (gate[57] != 0 and _hit(57, gate, text)))):
			return "cancel:withdrawn"
		if (p_offer and (not p_has_item) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[75] != 0 and _hit(75, gate, text))) and (not (gate[57] != 0 and _hit(57, gate, text))) and (not (gate[79] != 0 and _hit(79, gate, text)))):
			if ((gate[123] != 0 and _hit(123, gate, text)) or (gate[124] != 0 and _hit(124, gate, text))):
				return "cancel:withdrawn"
		if (p_many_items and (p_has_verb or p_offer) and (gate[126] != 0 and _hit(126, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text)))):
			return "clarify:undecided"
		if (p_has_item and p_has_verb and (gate[127] != 0 and _hit(127, gate, text)) and (not (gate[75] != 0 and _hit(75, gate, text)))):
			return "none:question"
	if ((gate[114] != 0 and _hit(114, gate, text)) and (not (gate[75] != 0 and _hit(75, gate, text)))):
		return "none:reported"
	if ((gate[111] != 0 and _hit(111, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[23] != 0 and _hit(23, gate, text))) and (not ((gate[110] != 0 and _hit(110, gate, text)) and (gate[35] != 0 and _hit(35, gate, text)) and (not (gate[119] != 0 and _hit(119, gate, text)))))):
		return "cancel:withdrawn"
	if ((gate[112] != 0 and _hit(112, gate, text)) and (not (gate[63] != 0 and _hit(63, gate, text))) and (not (gate[90] != 0 and _hit(90, gate, text))) and (not (gate[59] != 0 and _hit(59, gate, text))) and (not (gate[97] != 0 and _hit(97, gate, text)))):
		return "none:reported"
	if ((p_has_verb or (p_offer and (p_many_items or (not p_has_item)))) and (gate[115] != 0 and _hit(115, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[6] != 0 and _hit(6, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text)))):
		return "clarify:undecided"
	if (p_has_verb and p_many_items and (gate[118] != 0 and _hit(118, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[41] != 0 and _hit(41, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text)))):
		return "last"
	if (((gate[87] != 0 and _hit(87, gate, text)) or (gate[84] != 0 and _hit(84, gate, text))) and (not (gate[75] != 0 and _hit(75, gate, text)))):
		return "none:reported"
	if ((gate[88] != 0 and _hit(88, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text)))):
		return "cancel:withdrawn"
	if (p_has_item and (not p_multi) and (p_offer or p_has_verb) and (gate[89] != 0 and _hit(89, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text))) and (not (gate[79] != 0 and _hit(79, gate, text))) and (not (gate[4] != 0 and _hit(4, gate, text)))):
		return "single"
	if ((gate[81] != 0 and _hit(81, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[55] != 0 and _hit(55, gate, text)))):
		return "cancel:withdrawn"
	if ((gate[97] != 0 and _hit(97, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[55] != 0 and _hit(55, gate, text)))):
		return "cancel:withdrawn"
	if ((gate[95] != 0 and _hit(95, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text)))):
		return "cancel:withdrawn"
	if ((gate[96] != 0 and _hit(96, gate, text)) and (not (gate[35] != 0 and _hit(35, gate, text))) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[55] != 0 and _hit(55, gate, text)))):
		return "cancel:withdrawn"
	if (p_many_items and (p_has_verb or p_offer) and (gate[90] != 0 and _hit(90, gate, text)) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[55] != 0 and _hit(55, gate, text))) and (not (gate[41] != 0 and _hit(41, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text)))):
		return "last"
	if ((not p_multi) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text))) and (not (gate[41] != 0 and _hit(41, gate, text)))):
		if ((not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text)))):
			if (p_offer and p_has_item and (not p_has_verb) and (gate[116] != 0 and _hit(116, gate, text)) and (not (gate[79] != 0 and _hit(79, gate, text)))):
				return "single"
			if ((p_has_verb or p_offer) and (not p_has_item) and (gate[117] != 0 and _hit(117, gate, text)) and (not (gate[7] != 0 and _hit(7, gate, text)))):
				return "single"
		if (p_has_item and p_has_verb and (not (gate[79] != 0 and _hit(79, gate, text))) and (not (gate[6] != 0 and _hit(6, gate, text)))):
			if (gate[121] != 0 and _hit(121, gate, text)):
				return "single"
			if ((gate[119] != 0 and _hit(119, gate, text)) and (not (gate[111] != 0 and _hit(111, gate, text))) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[53] != 0 and _hit(53, gate, text))) and (not (gate[40] != 0 and _hit(40, gate, text)))):
				return "single"
			if ((gate[120] != 0 and _hit(120, gate, text)) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[23] != 0 and _hit(23, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[53] != 0 and _hit(53, gate, text))) and (not (gate[78] != 0 and _hit(78, gate, text)))):
				return "single"
	if (p_offer and p_has_item and (not p_has_verb) and (not p_multi) and (gate[85] != 0 and _hit(85, gate, text)) and (not (gate[41] != 0 and _hit(41, gate, text)))):
		return "none:topic"
	if (p_offer and p_has_item and (not p_has_verb) and (not p_multi) and (gate[86] != 0 and _hit(86, gate, text)) and (not (gate[23] != 0 and _hit(23, gate, text))) and (not (gate[7] != 0 and _hit(7, gate, text))) and (not (gate[41] != 0 and _hit(41, gate, text))) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text))) and (not (gate[56] != 0 and _hit(56, gate, text))) and (not (gate[6] != 0 and _hit(6, gate, text))) and (not (gate[79] != 0 and _hit(79, gate, text))) and (not (gate[33] != 0 and _hit(33, gate, text)))):
		return "single"
	if (p_offer and (not p_has_verb) and (not p_has_item) and (gate[91] != 0 and _hit(91, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[7] != 0 and _hit(7, gate, text))) and (not (gate[2] != 0 and _hit(2, gate, text))) and (not (gate[6] != 0 and _hit(6, gate, text))) and (not (gate[15] != 0 and _hit(15, gate, text))) and (not (gate[16] != 0 and _hit(16, gate, text))) and (not (gate[17] != 0 and _hit(17, gate, text))) and (not (gate[18] != 0 and _hit(18, gate, text))) and (not (gate[21] != 0 and _hit(21, gate, text)))):
		return "clarify:no_target"
	if ((gate[98] != 0 and _hit(98, gate, text)) or (gate[100] != 0 and _hit(100, gate, text))):
		return "none:question"
	if (p_has_item and (not p_has_verb) and (gate[101] != 0 and _hit(101, gate, text)) and (not (gate[31] != 0 and _hit(31, gate, text)))):
		return "none:observation"
	var p_direct = ((not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text))) and (not (gate[23] != 0 and _hit(23, gate, text))))
	if (p_direct and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text)))):
		if (p_has_verb and p_has_item and (not p_multi)):
			if (gate[103] != 0 and _hit(103, gate, text)):
				return "single"
			if ((gate[102] != 0 and _hit(102, gate, text)) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[79] != 0 and _hit(79, gate, text))) and (not (gate[4] != 0 and _hit(4, gate, text)))):
				return "single"
		if (p_offer and (not p_multi) and (not p_has_verb) and (gate[104] != 0 and _hit(104, gate, text))):
			return "single"
		if (p_many_items and (not p_many_verbs) and (p_offer or p_has_verb) and (gate[105] != 0 and _hit(105, gate, text)) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[11] != 0 and _hit(11, gate, text))) and (not (gate[7] != 0 and _hit(7, gate, text)))):
			return "last"
	if ((gate[56] != 0 and _hit(56, gate, text)) and (not p_many_items) and (not (gate[57] != 0 and _hit(57, gate, text)))):
		return "cancel:withdrawn"
	if ((gate[74] != 0 and _hit(74, gate, text)) and (not (gate[63] != 0 and _hit(63, gate, text))) and (not (gate[25] != 0 and _hit(25, gate, text)))):
		return "none:question"
	if (gate[78] != 0 and _hit(78, gate, text)):
		return "none:reported"
	if ((gate[79] != 0 and _hit(79, gate, text)) and (not (gate[59] != 0 and _hit(59, gate, text)))):
		if ((gate[32] != 0 and _hit(32, gate, text)) or (gate[34] != 0 and _hit(34, gate, text))):
			return "none:reported"
		return "cancel:withdrawn"
	if ((gate[69] != 0 and _hit(69, gate, text)) and (not (gate[75] != 0 and _hit(75, gate, text)))):
		if ((gate[1] != 0 and _hit(1, gate, text)) or (gate[2] != 0 and _hit(2, gate, text)) or (gate[52] != 0 and _hit(52, gate, text))):
			return "none:reported"
		return "cancel:withdrawn"
	if ((gate[58] != 0 and _hit(58, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[55] != 0 and _hit(55, gate, text)))):
		return "cancel:withdrawn"
	if ((gate[80] != 0 and _hit(80, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text)))):
		return "cancel:withdrawn"
	if ((gate[34] != 0 and _hit(34, gate, text)) or (gate[52] != 0 and _hit(52, gate, text))):
		if (p_has_verb and (gate[59] != 0 and _hit(59, gate, text)) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[7] != 0 and _hit(7, gate, text))) and (not (gate[6] != 0 and _hit(6, gate, text)))):
			return "last"
		return "none:reported"
	if ((gate[68] != 0 and _hit(68, gate, text)) and (not (gate[75] != 0 and _hit(75, gate, text))) and (not (gate[63] != 0 and _hit(63, gate, text)))):
		if ((gate[53] != 0 and _hit(53, gate, text)) or (gate[40] != 0 and _hit(40, gate, text))):
			return "cancel:withdrawn"
		return "none:reported"
	if (p_many_verbs and (gate[77] != 0 and _hit(77, gate, text))):
		return "clarify:multiple"
	if ((gate[73] != 0 and _hit(73, gate, text)) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text)))):
		return "last"
	if (p_has_verb and (gate[76] != 0 and _hit(76, gate, text)) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[2] != 0 and _hit(2, gate, text)))):
		return "last"
	if ((gate[83] != 0 and _hit(83, gate, text)) and (not (gate[9] != 0 and _hit(9, gate, text))) and (not (gate[57] != 0 and _hit(57, gate, text)))):
		return "clarify:multiple"
	if (p_has_verb and (not p_multi) and (gate[82] != 0 and _hit(82, gate, text)) and (not (gate[2] != 0 and _hit(2, gate, text))) and (not (gate[23] != 0 and _hit(23, gate, text))) and (not (gate[41] != 0 and _hit(41, gate, text)))):
		return "single"
	if ((gate[65] != 0 and _hit(65, gate, text)) and (not (gate[7] != 0 and _hit(7, gate, text))) and (not (gate[6] != 0 and _hit(6, gate, text)))):
		if (not p_multi):
			return "single"
	if ((not p_many_items) and (gate[15] != 0 and _hit(15, gate, text)) and (gate[16] != 0 and _hit(16, gate, text)) and ((gate[71] != 0 and _hit(71, gate, text)) or (gate[70] != 0 and _hit(70, gate, text))) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text)))):
		return "last"
	if (p_multi and (gate[57] != 0 and _hit(57, gate, text)) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[11] != 0 and _hit(11, gate, text)))):
		return "last"
	if (p_multi and (gate[57] != 0 and _hit(57, gate, text)) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (gate[53] != 0 and _hit(53, gate, text)) and (not (gate[10] != 0 and _hit(10, gate, text)))):
		return "last"
	if ((not p_multi) and (p_has_item or p_has_verb or p_offer) and (not (gate[41] != 0 and _hit(41, gate, text))) and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[55] != 0 and _hit(55, gate, text))) and (gate[62] != 0 and _hit(62, gate, text)) and (not (gate[12] != 0 and _hit(12, gate, text)))):
		return "single"
	if ((not p_many_items) and (not (gate[12] != 0 and _hit(12, gate, text))) and (not (gate[9] != 0 and _hit(9, gate, text))) and (not (gate[55] != 0 and _hit(55, gate, text))) and ((gate[53] != 0 and _hit(53, gate, text)) or (p_offer and (not p_has_item) and (not p_has_verb) and (gate[54] != 0 and _hit(54, gate, text))))):
		return "cancel:withdrawn"
	if (gate[32] != 0 and _hit(32, gate, text)):
		return "none:reported"
	if ((not p_multi) and (not (gate[41] != 0 and _hit(41, gate, text))) and (not (gate[31] != 0 and _hit(31, gate, text)))):
		if ((p_has_item or p_offer) and ((gate[61] != 0 and _hit(61, gate, text)) or (gate[64] != 0 and _hit(64, gate, text)))):
			return "single"
		if ((p_has_item or p_offer) and (gate[63] != 0 and _hit(63, gate, text)) and (not (gate[7] != 0 and _hit(7, gate, text))) and (not (gate[6] != 0 and _hit(6, gate, text)))):
			return "single"
		if ((gate[66] != 0 and _hit(66, gate, text)) and (p_has_verb or p_offer) and (not (gate[7] != 0 and _hit(7, gate, text))) and (not (gate[2] != 0 and _hit(2, gate, text))) and (not (gate[1] != 0 and _hit(1, gate, text)))):
			return "single"
		if ((gate[67] != 0 and _hit(67, gate, text)) and (not (gate[7] != 0 and _hit(7, gate, text))) and (not (gate[2] != 0 and _hit(2, gate, text))) and (not (gate[1] != 0 and _hit(1, gate, text)))):
			return "single"
	var p_change = (p_multi and (gate[38] != 0 and _hit(38, gate, text)))
	if ((gate[33] != 0 and _hit(33, gate, text)) and (not p_change) and (not (gate[36] != 0 and _hit(36, gate, text)))):
		if ((gate[41] != 0 and _hit(41, gate, text)) and (not (gate[51] != 0 and _hit(51, gate, text)))):
			return "cancel:withdrawn"
		return "none:past"
	if ((gate[40] != 0 and _hit(40, gate, text)) and (not p_change) and (not (gate[10] != 0 and _hit(10, gate, text))) and (not (gate[51] != 0 and _hit(51, gate, text)))):
		return "cancel:withdrawn"
	if ((gate[45] != 0 and _hit(45, gate, text)) and (not (gate[25] != 0 and _hit(25, gate, text)))):
		return "none:question"
	if (p_change and (not (gate[31] != 0 and _hit(31, gate, text))) and (not (gate[11] != 0 and _hit(11, gate, text))) and (not (gate[41] != 0 and _hit(41, gate, text)))):
		return "last"
	var p_polite = (gate[42] != 0 and _hit(42, gate, text))
	var p_clause = (gate[44] != 0 and _hit(44, gate, text))
	if ((gate[1] != 0 and _hit(1, gate, text)) and (not (gate[22] != 0 and _hit(22, gate, text))) and (not (gate[43] != 0 and _hit(43, gate, text))) and (not (p_polite and (not (gate[51] != 0 and _hit(51, gate, text)))))):
		if ((gate[6] != 0 and _hit(6, gate, text)) and (not (gate[51] != 0 and _hit(51, gate, text))) and (not (gate[23] != 0 and _hit(23, gate, text))) and (not p_multi)):
			return "cancel:withdrawn"
		return "none:reported"
	if (((gate[31] != 0 and _hit(31, gate, text)) and (not (gate[35] != 0 and _hit(35, gate, text)))) or (gate[30] != 0 and _hit(30, gate, text))):
		return "cancel:withdrawn"
	if ((gate[29] != 0 and _hit(29, gate, text)) and ((not p_has_verb) or (not (gate[3] != 0 and _hit(3, gate, text)))) and (not (gate[6] != 0 and _hit(6, gate, text)))):
		return "none:background"
	if (gate[14] != 0 and _hit(14, gate, text)):
		if (p_has_verb or p_has_item or p_offer):
			return "clarify:undecided"
		return "none:conversation"
	if ((gate[2] != 0 and _hit(2, gate, text)) and ((gate[4] != 0 and _hit(4, gate, text)) or (not (gate[3] != 0 and _hit(3, gate, text)))) and (not (gate[25] != 0 and _hit(25, gate, text))) and (not p_polite)):
		return "none:question"
	if ((gate[5] != 0 and _hit(5, gate, text)) and (not (gate[3] != 0 and _hit(3, gate, text))) and (not p_polite) and (not p_clause)):
		return "none:observation"
	if p_many_items:
		if ((gate[39] != 0 and _hit(39, gate, text)) and (not (gate[10] != 0 and _hit(10, gate, text)))):
			return "first"
		if ((gate[13] != 0 and _hit(13, gate, text)) and (not (gate[12] != 0 and _hit(12, gate, text)))):
			return "clarify:multiple"
		var p_first = (gate[11] != 0 and _hit(11, gate, text))
		var p_last = (gate[10] != 0 and _hit(10, gate, text))
		if (p_first and p_last):
			return "clarify:conflicting"
		if p_first:
			return "first"
		if (p_last or (gate[9] != 0 and _hit(9, gate, text))):
			return "last"
		if ((gate[6] != 0 and _hit(6, gate, text)) or (gate[7] != 0 and _hit(7, gate, text))):
			return "cancel:withdrawn"
		return "clarify:multiple"
	if (p_has_item and (gate[12] != 0 and _hit(12, gate, text)) and (not p_many_verbs)):
		return "exclude"
	if (p_many_verbs and (gate[9] != 0 and _hit(9, gate, text))):
		return "last"
	if (((gate[27] != 0 and _hit(27, gate, text)) or (gate[28] != 0 and _hit(28, gate, text))) and (not (gate[6] != 0 and _hit(6, gate, text))) and (not (gate[18] != 0 and _hit(18, gate, text)))):
		return "single"
	if (((gate[6] != 0 and _hit(6, gate, text)) or ((gate[7] != 0 and _hit(7, gate, text)) and (p_has_item or p_has_verb))) and (not (p_has_verb and p_has_item and (gate[35] != 0 and _hit(35, gate, text)) and (not (gate[41] != 0 and _hit(41, gate, text)))))):
		if ((gate[26] != 0 and _hit(26, gate, text)) and p_has_item and p_offer):
			return "single"
		return "cancel:withdrawn"
	if p_many_verbs:
		return "clarify:multiple"
	if ((not p_has_verb) and (not p_offer)):
		return "none:no_action"
	if ((not p_has_verb) and p_has_item and (not ((gate[86] != 0 and _hit(86, gate, text)) or p_clause or p_polite or (gate[99] != 0 and _hit(99, gate, text)) or (gate[17] != 0 and _hit(17, gate, text)) or (gate[18] != 0 and _hit(18, gate, text)) or (gate[15] != 0 and _hit(15, gate, text)) or (gate[16] != 0 and _hit(16, gate, text)) or (gate[21] != 0 and _hit(21, gate, text))))):
		return "none:unrelated"
	if ((gate[106] != 0 and _hit(106, gate, text)) and (not (gate[109] != 0 and _hit(109, gate, text)))):
		return "single"
	if ((not p_has_item) and ((gate[92] != 0 and _hit(92, gate, text)) or (gate[93] != 0 and _hit(93, gate, text)) or (gate[94] != 0 and _hit(94, gate, text)))):
		return "single"
	if ((not p_has_verb) and (not p_has_item) and (not ((gate[17] != 0 and _hit(17, gate, text)) or (gate[18] != 0 and _hit(18, gate, text)) or (gate[15] != 0 and _hit(15, gate, text)) or (gate[16] != 0 and _hit(16, gate, text)) or (gate[21] != 0 and _hit(21, gate, text))))):
		if ((gate[50] != 0 and _hit(50, gate, text)) or (gate[13] != 0 and _hit(13, gate, text))):
			return "clarify:no_target"
		return "none:conversation"
	if ((not p_has_item) and (not p_has_verb) and ((gate[15] != 0 and _hit(15, gate, text)) or (gate[16] != 0 and _hit(16, gate, text))) and (not (gate[49] != 0 and _hit(49, gate, text)))):
		return "none:background"
	if ((gate[13] != 0 and _hit(13, gate, text)) and (not (gate[24] != 0 and _hit(24, gate, text))) and (((not p_clause) and (not p_polite)) or (gate[48] != 0 and _hit(48, gate, text)))):
		return "clarify:multiple"
	return "single"


static func _boundary(text: String, gate: PackedByteArray, p_has_verb: bool, p_has_item: bool, p_many_items: bool, p_cancel: bool, p_preview: bool) -> String:
	if (not p_has_item):
		if ((gate[135] != 0 and _hit(135, gate, text)) or (gate[0] != 0 and _hit(0, gate, text)) or (gate[111] != 0 and _hit(111, gate, text)) or (gate[81] != 0 and _hit(81, gate, text)) or (gate[97] != 0 and _hit(97, gate, text))):
			return "veto"
		if (p_cancel and (gate[6] != 0 and _hit(6, gate, text))):
			return "soft_stop"
	if ((gate[129] != 0 and _hit(129, gate, text)) or (gate[14] != 0 and _hit(14, gate, text)) or (p_many_items and (not p_preview) and (gate[13] != 0 and _hit(13, gate, text)))):
		if (p_has_verb or p_has_item):
			return "choice"
		return "doubt"
	if ((not p_has_verb) and (not p_has_item) and (gate[131] != 0 and _hit(131, gate, text))):
		return "source"
	if ((gate[34] != 0 and _hit(34, gate, text)) or (gate[52] != 0 and _hit(52, gate, text)) or (gate[130] != 0 and _hit(130, gate, text)) or (gate[69] != 0 and _hit(69, gate, text)) or (gate[79] != 0 and _hit(79, gate, text)) or (gate[131] != 0 and _hit(131, gate, text)) or (gate[112] != 0 and _hit(112, gate, text))):
		return "blocked"
	if p_has_verb:
		if (p_preview and (not p_many_items) and ((gate[133] != 0 and _hit(133, gate, text)) or (gate[44] != 0 and _hit(44, gate, text)) or (gate[42] != 0 and _hit(42, gate, text)))):
			if p_has_item:
				return "command"
			if (gate[134] != 0 and _hit(134, gate, text)):
				return "predicate"
		return "blocked"
	if p_has_item:
		if ((not p_preview) and (not p_cancel) and (not (gate[7] != 0 and _hit(7, gate, text)))):
			if ((gate[2] != 0 and _hit(2, gate, text)) or (gate[101] != 0 and _hit(101, gate, text))):
				return "comment"
			return "remark"
		return "blocked"
	if ((gate[132] != 0 and _hit(132, gate, text)) and (not p_cancel) and (not (gate[6] != 0 and _hit(6, gate, text)))):
		return "remark"
	return "empty"


static func _scoped(text: String, gate: PackedByteArray, p_has_verb: bool, p_has_item: bool, p_many_items: bool, p_offer: bool, p_veto: bool, p_choice: bool, p_doubt: bool, p_command: bool, p_predicate: bool, p_blocked: bool, p_remark: bool, p_comment: bool, p_deny: bool, p_base_preview: bool) -> String:
	if ((gate[34] != 0 and _hit(34, gate, text)) or (gate[52] != 0 and _hit(52, gate, text)) or (gate[112] != 0 and _hit(112, gate, text)) or (gate[114] != 0 and _hit(114, gate, text))):
		return ""
	if (p_veto and (not (gate[104] != 0 and _hit(104, gate, text))) and (not (gate[89] != 0 and _hit(89, gate, text))) and (not (gate[35] != 0 and _hit(35, gate, text))) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[78] != 0 and _hit(78, gate, text)))):
		return "cancel:withdrawn"
	if ((p_has_verb or p_offer) and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[78] != 0 and _hit(78, gate, text))) and (not (gate[79] != 0 and _hit(79, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text))) and (not (gate[41] != 0 and _hit(41, gate, text)))):
		if (p_many_items and (p_choice or p_doubt)):
			return "clarify:undecided"
		if (p_has_verb and (not p_has_item) and p_doubt and (not p_base_preview)):
			return "clarify:undecided"
	if (p_base_preview and (not (gate[59] != 0 and _hit(59, gate, text))) and (not (gate[75] != 0 and _hit(75, gate, text)))):
		if (p_deny and p_command and (not (gate[22] != 0 and _hit(22, gate, text)))):
			return "none:reported"
		if (p_comment and p_many_items and ((gate[9] != 0 and _hit(9, gate, text)) or (gate[57] != 0 and _hit(57, gate, text))) and (not (gate[11] != 0 and _hit(11, gate, text))) and (not (gate[60] != 0 and _hit(60, gate, text))) and (not (gate[12] != 0 and _hit(12, gate, text)))):
			return "none:observation"
	if ((not p_base_preview) and (not p_blocked) and p_has_verb and p_has_item and p_remark and (not (gate[32] != 0 and _hit(32, gate, text))) and (not (gate[79] != 0 and _hit(79, gate, text))) and (not (gate[69] != 0 and _hit(69, gate, text))) and (not (gate[41] != 0 and _hit(41, gate, text))) and (not (gate[40] != 0 and _hit(40, gate, text))) and (not (gate[6] != 0 and _hit(6, gate, text))) and (not (gate[111] != 0 and _hit(111, gate, text))) and (not (gate[15] != 0 and _hit(15, gate, text))) and (not (gate[16] != 0 and _hit(16, gate, text))) and (not (gate[17] != 0 and _hit(17, gate, text))) and (not (gate[18] != 0 and _hit(18, gate, text))) and (not (gate[21] != 0 and _hit(21, gate, text)))):
		if p_command:
			return "last"
		if (p_predicate and (not p_many_items)):
			return "single"
	return ""


static func _veto(text: String, gate: PackedByteArray, p_has_verb: bool, p_has_item: bool, p_many_items: bool, p_offer: bool) -> String:
	if (not p_many_items):
		if (p_has_verb and (not p_has_item) and (gate[143] != 0 and _hit(143, gate, text)) and (not (gate[57] != 0 and _hit(57, gate, text)))):
			return "clarify:unresolved_reference"
		if (((gate[141] != 0 and _hit(141, gate, text)) or (gate[142] != 0 and _hit(142, gate, text))) and (not (gate[135] != 0 and _hit(135, gate, text)))):
			return "clarify:unresolved_reference"
	if ((gate[59] != 0 and _hit(59, gate, text)) or (gate[75] != 0 and _hit(75, gate, text))):
		return ""
	if (p_has_verb and (not (gate[22] != 0 and _hit(22, gate, text)))):
		if ((gate[136] != 0 and _hit(136, gate, text)) or (gate[137] != 0 and _hit(137, gate, text))):
			return "none:reported"
		if ((gate[138] != 0 and _hit(138, gate, text)) and (not (gate[34] != 0 and _hit(34, gate, text))) and (not (gate[52] != 0 and _hit(52, gate, text)))):
			return "cancel:withdrawn"
	if (p_many_items and (p_has_verb or p_offer)):
		if (gate[139] != 0 and _hit(139, gate, text)):
			return "clarify:undecided"
		if (gate[140] != 0 and _hit(140, gate, text)):
			return "none:observation"
	return ""


static func _axis(text: String, gate: PackedByteArray) -> String:
	if (gate[106] != 0 and _hit(106, gate, text)):
		if ((gate[107] != 0 and _hit(107, gate, text)) and (not (gate[108] != 0 and _hit(108, gate, text)))):
			return "left"
		if ((gate[108] != 0 and _hit(108, gate, text)) and (not (gate[107] != 0 and _hit(107, gate, text)))):
			return "right"
	if ((gate[92] != 0 and _hit(92, gate, text)) and (not (gate[93] != 0 and _hit(93, gate, text)))):
		return "left"
	if ((gate[93] != 0 and _hit(93, gate, text)) and (not (gate[92] != 0 and _hit(92, gate, text)))):
		return "right"
	if ((gate[27] != 0 and _hit(27, gate, text)) and (not (gate[18] != 0 and _hit(18, gate, text)))):
		return "player_near"
	if ((gate[28] != 0 and _hit(28, gate, text)) and (not (gate[18] != 0 and _hit(18, gate, text)))):
		return "actor_near"
	var p_left = (gate[15] != 0 and _hit(15, gate, text))
	var p_right = (gate[16] != 0 and _hit(16, gate, text))
	var p_near = (gate[17] != 0 and _hit(17, gate, text))
	var p_far = (gate[18] != 0 and _hit(18, gate, text))
	var p_sight = (gate[21] != 0 and _hit(21, gate, text))
	if (p_near and p_far):
		if ((gate[46] != 0 and _hit(46, gate, text)) and (not (gate[47] != 0 and _hit(47, gate, text)))):
			p_near = (not p_far)
		if ((gate[47] != 0 and _hit(47, gate, text)) and (not (gate[46] != 0 and _hit(46, gate, text)))):
			p_far = (not p_near)
	if (p_left and p_right and (not p_sight) and (not p_near) and (not p_far)):
		if ((gate[70] != 0 and _hit(70, gate, text)) and (not (gate[71] != 0 and _hit(71, gate, text)))):
			if (gate[72] != 0 and _hit(72, gate, text)):
				return "right"
			return "left"
		if ((gate[71] != 0 and _hit(71, gate, text)) and (not (gate[70] != 0 and _hit(70, gate, text)))):
			if (gate[72] != 0 and _hit(72, gate, text)):
				return "left"
			return "right"
	if ((p_left and p_right) or (p_near and p_far) or (p_sight and (p_left or p_right or p_near or p_far))):
		return "conflict"
	if p_left:
		return "left"
	if p_right:
		return "right"
	if p_sight:
		return "gaze"
	if (p_near or p_far):
		var p_player = (gate[19] != 0 and _hit(19, gate, text))
		var p_actor = (gate[20] != 0 and _hit(20, gate, text))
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


static var _parts := RegEx.create_from_string("[^,;.!?…—]+")


static func _policy(text: String, gate: PackedByteArray, has_verb: bool, has_item: bool, many_verbs: bool, many_items: bool, offer: bool) -> String:
	var pick := _joined(text, gate, has_verb, has_item, many_verbs, many_items, offer)
	if ":" in pick:
		return pick
	var refusal := _veto(text, gate, has_verb, has_item, many_items, offer)
	return pick if refusal.is_empty() else refusal


static func _joined(text: String, gate: PackedByteArray, has_verb: bool, has_item: bool, many_verbs: bool, many_items: bool, offer: bool) -> String:
	var pick := _whole(text, gate, has_verb, has_item, many_verbs, many_items, offer)
	if pick.begins_with("cancel:"):
		return pick
	if offer and not has_verb and not has_item and _echo(text, gate) and ":" in pick:
		for k in range(2, 5):
			if k * 2 <= text.length() and (k * 2 == text.length() or text[k * 2] in ",.!;"):
				if text.left(k) == text.substr(k, k):
					return "cancel:withdrawn"
	if ((gate[34] != 0 and _hit(34, gate, text)) or (gate[52] != 0 and _hit(52, gate, text)) or (gate[112] != 0 and _hit(112, gate, text)) or (gate[114] != 0 and _hit(114, gate, text))):
		return pick
	var parts := _parts.search_all(text)
	if parts.size() < 2 or parts.size() > 7:
		return pick
	var veto := false
	var choice := false
	var doubt := false
	var command := false
	var predicate := false
	var blocked := false
	var remark := false
	var comment := false
	var deny := false
	var seen := false
	for span: RegExMatch in parts:
		var part := span.get_string().strip_edges()
		if part.is_empty():
			continue
		var v := part.count(VERB)
		var n := part.count(NOUN)
		var local := candidates(part)
		# Only _boundary consumes this local plan. Prove its result independent
		# of that plan using necessary lexical bits, never a confidence shortcut.
		# A negative bit is definitive. A positive bit may still fail its regex.
		var need := (n == 0 and (local[6] != 0 or local[132] != 0)) or \
				(n > 1 and local[13] != 0) or (v == 0 and n > 0) or \
				(v > 0 and n <= 1 and (local[133] != 0 or local[44] != 0 or local[42] != 0))
		var plan := ""
		if need:
			plan = _whole(part, local, v > 0, n > 0, v > 1, n > 1, offer)
		var role := _boundary(part, local, v > 0, n > 0, n > 1, plan.begins_with("cancel:"), ":" not in plan)
		if v > 0 or n > 0:
			blocked = blocked or command or predicate
			veto = false
			comment = false
			choice = false
			doubt = false
		veto = veto or role == "veto" or (role == "soft_stop" and (has_verb or not has_item))
		deny = deny or (not seen and role == "source")
		seen = seen or v > 0 or n > 0
		comment = comment or role == "comment"
		choice = choice or role == "choice"
		doubt = doubt or role == "doubt"
		command = command or role == "command"
		predicate = predicate or role == "predicate"
		blocked = blocked or role in ["source", "blocked"]
		remark = remark or (not command and not predicate and role in ["remark", "comment"])
	var answer := _scoped(text, gate, has_verb, has_item, many_items, offer, veto, choice, doubt, command, predicate,
			blocked, remark, comment, deny, ":" not in pick)
	return pick if answer.is_empty() else answer
# END command_grammar.py

# Only masked syntax from this exact grammar. All world-dependent checks
# run on the caller's current frame, including names that are also verbs.
const SHAPES := {
	"\ue001": "name",
	"the leftmost one": "left",
	"the rightmost one": "right",
	"the one closest to you": "actor_near",
	"the one farthest from you": "actor_far",
	"the one closest to me": "player_near",
	"the one farthest from me": "player_far",
	"the one under the crosshair": "gaze",
}


# An unambiguous stand-alone stop needs no alias lookup or object scan.
static func _withdrawn(input: String) -> bool:
	return input.length() <= 64 and Ledger._plain(input, 64) and not _reserved(input) and \
			_patterns[0][0].search(_normalize(input)) != null


static func _reserved(value: String) -> bool:
	return VERB in value or NOUN in value or ADDRESS in value or "\ue003" in value


static func _normalize(value: String) -> String:
	var line := value.strip_edges().to_lower()
	if line.is_empty():
		return line
	if not line.is_valid_ascii_identifier() and _fold.search(line) != null:
		if _spaces.search(line) != null:
			line = _spaces.sub(line, " ", true).strip_edges()
		line = line.replace("’", "'").replace("‘", "'").replace("，", ",").replace("、", ",")
		line = line.replace("。", ".").replace("！", "!").replace("？", "?")
		line = line.replace("；", ";").replace("：", ":")
		while "  " in line:
			line = line.replace("  ", " ")
	return line


static func _alias_valid(value: Variant) -> bool:
	return Rules.plain(value, 64) and not _reserved(value) and value.strip_edges() == value \
			and value[0] not in Rules.SEPARATOR_SPACES and value[-1] not in Rules.SEPARATOR_SPACES


## Configure once per vocabulary. No alias is interpreted as a pattern.
## In strict mode find the visible referent first. Ask again if its
## verb is unavailable, even when another observation could take it.
func configure(verbs: Dictionary, addresses: Array = [], strict_reference: bool = false) -> bool:
	_strict_reference = strict_reference
	_vocabulary = []
	_alias_starts.clear()
	_actions = {}
	if verbs.is_empty() or verbs.size() > 128 or addresses.size() > 16:
		return false
	var terms := []
	for action in verbs:
		if not Rules.valid_id(action, 64) or not verbs[action] is Array:
			return false
		if verbs[action].is_empty() or verbs[action].size() > 64:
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
	# Same-spelling ties always share a bucket and keep registration order.
	# Separate one-character aliases to avoid constructing substrings.
	if terms.size() >= 32:
		for term: Array in terms:
			var alias: String = term[0]
			var key := alias.unicode_at(0)
			if alias.length() >= 2:
				key = ((key+1)<<21) | alias.unicode_at(1)
			if not _alias_starts.has(key):
				_alias_starts[key] = []
			_alias_starts[key].append(term)
	for action in verbs:
		_actions[action] = true
	return true


var _alias_starts := {}


func _terms(text: String, hits: Dictionary) -> void:
	# Search each candidate spelling at all its occurrences with the
	# original word boundary and collision rules. No cached match results.
	if _alias_starts.is_empty() or text.length()*2 >= _vocabulary.size():
		for term: Array in _vocabulary:
			var word: String = term[0]
			if text.contains(word):
				_match_alias(text,hits,word,term[1],term[2])
		return
	var seen := {}
	var last := -1
	for i in text.length():
		var ch := text.unicode_at(i)
		if _alias_starts.has(ch) and not seen.has(ch):
			seen[ch] = true
			for term: Array in _alias_starts[ch]:
				_match_alias(text,hits,term[0],term[1],term[2])
		var pair := ((last+1)<<21) | ch
		if last >= 0 and _alias_starts.has(pair) and not seen.has(pair):
			seen[pair] = true
			for term: Array in _alias_starts[pair]:
				_match_alias(text,hits,term[0],term[1],term[2])
		last = ch


static func _word(c: int) -> bool:
	return (c >= 97 and c <= 122) or (c >= 48 and c <= 57) or c == 95


static func _match_alias(text: String, hits: Dictionary, alias: String, kind: String, key: String) -> void:
	var pos := text.find(alias)
	while pos >= 0:
		var end := pos + alias.length()
		if (pos == 0 or not _word(text.unicode_at(pos - 1)) or not _word(text.unicode_at(pos))) and \
				(end == text.length() or not _word(text.unicode_at(end - 1)) or not _word(text.unicode_at(end))):
			if not hits.has(pos) or hits[pos].width < alias.length():
				hits[pos] = {"kind": kind, "width": alias.length(), "term": alias, "ids": {}}
			var slot: Dictionary = hits[pos]
			if slot.width == alias.length():
				if slot.kind != kind:
					slot.kind = ""
				slot.ids[key] = true
		pos = text.find(alias, pos + 1)


# Most aliases in a large scene never occur in a single utterance.
# Search them in native code before allocating any normalized text.
static func _noun(text: String, hits: Dictionary, value: String, id: String) -> void:
	if text.findn(value) < 0 and not value.begins_with(" ") and not value.ends_with(" ") and \
			(value.is_valid_ascii_identifier() or _fold.search(value) == null):
		return
	var folded := _normalize(value)
	if folded in text:
		_match_alias(text, hits, folded, NOUN, id)


# A short name can outlive its intended target. Require any local qualifier to
# occur with that name on a visible row. No hidden catalog is consulted.
func _bind(line: String, noun: Dictionary, items: Array, spatial: bool, words: Dictionary = {}) -> bool:
	if _unfinished.search(line) != null:
		return false
	# Leave real ties to clarification or the complete ranked review.
	if noun.ids.size() != 1:
		return true
	var at: int = noun.offset
	if at < 0:
		return true
	var stops := ",.;:?!…—" + VERB + ADDRESS
	var a := at
	var b := at + 1
	while a > 0 and line[a - 1] not in stops:
		a -= 1
	while b < line.length() and line[b] not in stops:
		b += 1
	var left := _opening.sub(line.substr(a, at - a).strip_edges(), "").strip_edges()
	var right := line.substr(at + 1, b - at - 1).strip_edges()
	if spatial:
		left = _spatial.sub(left, "").strip_edges()
	right = "" if _locator.search(right) == null or (spatial and _axistail.search(right) != null) else _closing.sub(right, "").strip_edges()
	if left.is_empty() and right.is_empty():
		return true
	var key: String = noun.term
	if not left.is_empty():
		key = left + (" " if _word(left.unicode_at(left.length() - 1)) and _word(key.unicode_at(0)) else "") + key
	if not right.is_empty():
		key += (" " if _word(right.unicode_at(0)) and _word(key.unicode_at(key.length() - 1)) else "") + right
	key = key.replace("的", "")
	for item: Dictionary in items:
		if not noun.ids.has(item.id):
			continue
		var label: String = words[item.label] if words.has(item.label) else _normalize(item.label)
		if not _strict_reference and (label == noun.term or not _contains_whole(label, noun.term)):
			return true
		if _contains_whole(label.replace("的", ""), key):
			return true
		for alias: String in item.names:
			var full: String = words[alias] if words.has(alias) else _normalize(alias)
			if _contains_whole(full.replace("的", ""), key):
				return true
		return false
	return false


static func _contains_whole(label: String, key: String) -> bool:
	if key.is_empty():
		return false
	var pos := label.find(key)
	while pos >= 0:
		var end := pos + key.length()
		if (pos == 0 or not _word(label.unicode_at(pos - 1)) or not _word(key.unicode_at(0))) and \
				(end == label.length() or not _word(label.unicode_at(end)) or not _word(key.unicode_at(key.length() - 1))):
			return true
		pos = label.find(key, pos + 1)
	return false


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
func _read(input: String, items: Array, offered_verb: String, scope: Variant = null, scan: Variant = null, scene: Dictionary = {}) -> Dictionary:
	return _read_catalog(input, items, offered_verb, scope, scan, scene, {})


func _read_catalog(input: String, items: Array, offered_verb: String, scope: Variant,
		scan: Variant, scene: Dictionary, words: Dictionary, forms: Dictionary = {}) -> Dictionary:
	if _actions.is_empty() or not Ledger._plain(input, 256) or _reserved(input) or \
			(offered_verb != "" and not _actions.has(offered_verb)):
		return _end("none", "invalid")
	var text := _normalize(input)
	# Plainness and reserved characters were checked immediately above.
	if input.length() <= 64 and Rules.units(input) <= 64 and _patterns[0][0].search(text) != null:
		return _end("cancel", "withdrawn")
	if not forms.is_empty():
		return _parse_catalog(text, items, offered_verb, scope, scan, scene, words, forms)
	return _read_normalized(text,items,offered_verb,scope,scan,scene,words)


func _read_normalized(text: String, items: Array, offered_verb: String,
		scope: Variant, scan: Variant, scene: Dictionary, words: Dictionary = {}) -> Dictionary:
	return _parse_catalog(text, items, offered_verb, scope, scan, scene, words, {})


# An index can reject an impossible spelling. Only the current, fully
# validated frame supplies the associated IDs, in its original row order.
# Fall back to the ordinary scan when many forms or widths are plausible.
static func _scan_public(text: String, items: Array, hits: Dictionary, forms: Dictionary) -> bool:
	var candidates := {}
	var probes := 0
	for width: int in forms:
		var count := text.length() - width + 1
		if count <= 0:
			continue
		probes += count
		if probes > items.size() * 12:
			return false
		var bucket: Dictionary = forms[width]
		for pos in count:
			var word := text.substr(pos, width)
			if bucket.has(word):
				for raw: String in bucket[word]:
					candidates[raw] = true
					if candidates.size() > 4:
						return false
	if not candidates.is_empty():
		for item: Dictionary in items:
			var names: Array = item.names
			var label: String = item.label
			for raw: String in candidates:
				if raw == label or names.has(raw):
					_noun(text, hits, raw, item.id)
	return true


func _parse_catalog(text: String, items: Array, offered_verb: String,
		scope: Variant, scan: Variant, scene: Dictionary, words: Dictionary, forms: Dictionary) -> Dictionary:
	var hits := {}
	_terms(text, hits)
	# On internal re-reads a name occupying the whole line is conclusive
	# only after all same-width noun, verb and address ties are recorded.
	if scan == null and not scene.is_empty() and scene.terms.has(text.length()):
		var bucket: Dictionary = scene.terms[text.length()]
		if bucket.has(text):
			for entry: Array in bucket[text]:
				_noun(text, hits, entry[0], entry[1])
	if scan != null or scene.is_empty() or not hits.has(0) or hits[0].width != text.length():
		if forms.is_empty() or not _scan_public(text, items, hits, forms):
			_nouns(text, items, hits, scene, words)
	# Only for the internal re-read, after longest-match alias resolution.
	# An exact, unique name has no ordinal, second-place tie or modifier.
	# Do not use this shortcut for a caller that needs scope, token offsets
	# or any extra characters on either side of the name.
	if scan == null and scope == null and offered_verb != "" and hits.has(0):
		var single: Dictionary = hits[0]
		if (single.kind == NOUN and single.width == text.length() and single.ids.size() == 1
				and SHAPES.get(NOUN,"") == "name" and _unfinished.search(NOUN) == null):
			var only: Dictionary = {}
			for item: Dictionary in items:
				if single.ids.has(item.id):
					if not only.is_empty():
						only = {} # Malformed duplicate id. Take the ordinary path.
						break
					only = item
			if not only.is_empty():
				if offered_verb not in only.verbs:
					return _end("clarify", "unavailable")
				return {"route":"preview", "verb":offered_verb, "target":only.id, "reason":"name"}
	# Expose the uncollapsed token map only to this synchronous caller.
	# The policy below can merge repeated mentions or return early.
	if scan != null:
		scan.text = text
		scan.hits = hits
	var verbs := []
	var names := []
	var parts := PackedStringArray()
	var head := 0
	var compressed := 0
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
		elif slot.kind == NOUN:
			names[-1] = slot
		slot.offset = pos - compressed
		compressed += slot.width - 1
		parts.append(text.substr(head, pos - head))
		parts.append(slot.kind)
		head = pos + slot.width
	parts.append(text.substr(head))
	var line := "".join(parts)
	if scan != null:
		scan.masked_line = line
		scan.hit_order = offsets
	var axis: String = SHAPES.get(line,"") if offered_verb != "" and verbs.is_empty() and names.size() <= 1 else ""
	var pick := "single"
	var ordinal := 0
	if axis == "" or (axis == "name") != (names.size() == 1):
		var gate := candidates(line)
		# A mention of the discarded noun can follow the replacement.
		# Collapse only when the references point to the same set of IDs.
		if names.size() == 3 and names[0].ids == names[2].ids and _old_target(line, gate):
			names.pop_back()
		if verbs.size() == 3 and verbs[0].ids == verbs[2].ids and _repeated_verb(line, gate):
			verbs = [verbs[2]]
		if names.size() >= 2 and names.size() <= 3 and names[0].ids.size() > 1 and _topic(line, gate):
			var group: Dictionary = names[0].ids
			var related := true
			for i in range(1, names.size()):
				if names[i].ids.size() >= group.size() or not group.has_all(names[i].ids.keys()):
					related = false
			if related:
				names.pop_front()
		pick = _policy(line, gate, verbs.size() > 0, names.size() > 0, verbs.size() > 1, names.size() > 1, offered_verb != "")
		if ":" in pick:
			return _end(pick.get_slice(":", 0), pick.get_slice(":", 1))
		axis = _axis(line, gate)
		if axis == "conflict" or verbs.size() > 2 or names.size() > 2:
			return _end("clarify", "conflicting")
		ordinal = _ordinal(line, gate)
	if ordinal == 0 and (names.size() == 1 or (names.size() == 2 and pick == "last")) and pick != "exclude" \
			and not _bind(line, names[-1], items, axis != "name", words):
		return _end("clarify", "unresolved_modifier")
	if ordinal < 0 or (ordinal != 0 and axis in ["name", "gaze"]):
		return _end("clarify", "unresolved_order")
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
		if scope != null:
			for item: Dictionary in items:
				if verb in item.verbs:
					scope[item.id] = verb
		return _end("clarify", "no_target")
	var target := ""
	var capabilities := not _strict_reference and (\
		line.contains("you can " + VERB) or line.contains("能" + VERB + "的") or line.contains("可以" + VERB + "的"))
	var available := false
	var best := INF
	var second := INF
	var ordered: Array = []
	# Quantize gaze only for comparison. Keep the original frame for confirmation.
	var lens: PackedFloat32Array
	if axis == "gaze":
		lens = PackedFloat32Array([0.9,0.0])
	for item: Dictionary in items:
		if not noun.is_empty() and noun.ids.has(item.id) == exclude:
			continue
		var supports: bool = verb in item.verbs
		if scope != null and supports and ordinal == 0:
			scope[item.id] = verb
		if capabilities and not supports:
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
				lens[1] = item.alignment
				cost = -lens[1]
		if ordinal:
			ordered.append([cost, item.id, supports])
			continue
		if cost < best:
			second = best
			best = cost
			target = item.id
			available = supports
		elif cost < second:
			second = cost
	if ordinal:
		if ordered.size() < ordinal:
			return _end("clarify", "unresolved_order")
		ordered.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		var chosen: Array = ordered[ordinal - 1]
		if (ordinal > 1 and chosen[0] - ordered[ordinal - 2][0] <= 0.001) or \
				(ordinal < ordered.size() and ordered[ordinal][0] - chosen[0] <= 0.001):
			return _end("clarify", "ambiguous_order")
		if not chosen[2]:
			return _end("clarify", "unavailable")
		if scope != null:
			scope[chosen[1]] = verb
		return {"route": "preview", "verb": verb, "target": chosen[1], "reason": "ordinal"}
	if not available:
		return _end("clarify", "unavailable")
	if second - best <= 0.001 or (axis == "gaze" and (best > -lens[0] or second - best <= 0.00100012)):
		return _end("clarify", "ambiguous")
	return {"route": "preview", "verb": verb, "target": target, "reason": "exclude" if exclude else axis}


static func _nouns(text: String, items: Array, hits: Dictionary, scene: Dictionary, words: Dictionary = {}) -> void:
	if not scene.is_empty() and scene.has("starts") and not scene.starts.is_empty() and scene.count >= 50:
		var starts: Dictionary = scene.starts
		var seen := {}
		var prior := -1
		for i in text.length():
			var unit := text.unicode_at(i)
			if starts.has(unit) and not seen.has(unit):
				seen[unit] = true
				for term: String in starts[unit]:
					for entry: Array in scene.terms[term.length()][term]:
						if entry[0] == term:
							_match_alias(text,hits,term,NOUN,entry[1])
						else:
							_noun(text,hits,entry[0],entry[1])
			var pair := ((prior+1)<<21) | unit
			if prior >= 0 and starts.has(pair) and not seen.has(pair):
				seen[pair] = true
				for term: String in starts[pair]:
					if text.contains(term):
						for entry: Array in scene.terms[term.length()][term]:
							if entry[0] == term:
								_match_alias(text,hits,term,NOUN,entry[1])
							else:
								_noun(text,hits,entry[0],entry[1])
			prior = unit
		return
	if not scene.is_empty() and scene.count <= 256 and scene.has("visible"):
		for term: String in scene.visible:
			if text.contains(term):
				for entry: Array in scene.terms[term.length()][term]:
					if entry[0] == term:
						_match_alias(text, hits, term, NOUN, entry[1])
					else:
						_noun(text,hits,entry[0],entry[1])
		return
	# A slice probe is cheaper than a live fold plus a literal search.
	# Bound the number of probes to twice the size of the validated roster.
	if not scene.is_empty() and scene.count * 2 <= text.length() * scene.terms.size():
		for width: int in scene.terms:
			if width > text.length():
				continue
			var terms: Dictionary = scene.terms[width]
			for term: String in terms:
				if text.contains(term):
					for entry: Array in terms[term]:
						if entry[0] == term:
							_match_alias(text, hits, term, NOUN, entry[1])
						else:
							_noun(text,hits,entry[0],entry[1])
		return
	if scene.is_empty() and not words.is_empty():
		for item: Dictionary in items:
			var id: String = item.id
			var label: String = item.label
			var folded_label: String = words.get(label, "")
			if folded_label.is_empty() or text.contains(folded_label):
				_noun(text,hits,label,id)
			for alias: String in item.names:
				var folded_alias: String = words.get(alias, "")
				if folded_alias.is_empty() or text.contains(folded_alias):
					_noun(text,hits,alias,id)
		return
	if scene.is_empty():
		for item: Dictionary in items:
			_noun(text, hits, item.label, item.id)
			for alias: String in item.names:
				_noun(text, hits, alias, item.id)
		return
	# Probe all possible literal spans. Invoke the original matcher for all
	# spellings and IDs, including overlapping occurrences and homonyms.
	var seen := {}
	for width: int in scene.terms:
		if width > text.length():
			continue
		var bucket: Dictionary = scene.terms[width]
		for pos in text.length() - width + 1:
			var word := text.substr(pos, width)
			if bucket.has(word) and not seen.has(word):
				seen[word] = true
				for entry: Array in bucket[word]:
					_noun(text, hits, entry[0], entry[1])
