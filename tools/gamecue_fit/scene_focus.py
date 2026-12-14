"""Resolve the scope of an edit without treating every word as a command.

A negative in the premise need not apply to the replacement. Identify an
independent imperative on the far side of an edit. Only the last named
concept or a typed task can be selected, never an object ID. Reject embedded
requests, deferred actions, speculation and quoted examples. The host still
checks live objects and confirmation after the full line is processed.
"""
if __package__:
    from .role_rules import pair
else:
    from role_rules import pair


# Keep every open segment short. The two backends run the same source using
# PCRE2 and System.Text.RegularExpressions. No user-defined patterns.
ZH_BREAK = r"(?:^|[，,。！？!？?…。；;：:、 /～~—]|改成|要不然|不如|倒不如|那就|还是|要不|转头|这次|换个事|改主意了)"
EN_BREAK = r"(?:^|(?<=[.,!?;:/~—-]) ?|(?:instead|rather|actually|but|then|anyway|for now|so|first|maybe|and now|please|ok|okay|could we|can we|now|instead of that) )"
ZH_ORDER = (r"(?:啊|呀|那|嗯|快|快点|赶紧|先|现在|这样|干脆|这会儿|小梅|梅姐|梅|请|麻烦|劳驾|拜托|你|您|给我|帮我|替我|你能|"
            r"我们|咱们|帮忙|咱|可否|能否|能不能|能先|能|可不可以|能帮我|给咱|给咱们|帮个忙|直接|倒是|还是|先去|去){0,5}")
EN_ORDER = (r"(?:(?:mei|please|pls|hey|now|well|just|go|quick|instead|rather|you|first|maybe|actually|also|actually yeah|"
            r"right now|new plan|how about|how about you|why don't you|do me a favor|would you mind|let's|"
            r"(?:could|can|would|will) (?:you|we|ya)|i(?:'d like| want| need) you to|see if you can) ){0,4}")
ZH_GATE = r"(?:屋门|大门|门边上?|门那儿|门前|门旁|门口|门外|外头|外面|屋外|门那边|门这边|出口|入口|门那|门边|外边|门廊|前门)"
EN_GATE = r"(?:(?:(?:the|that|this|front|main|back|cabin|nearest|outer|house) ){0,3}(?:door|doorway|entrance|way out|exit|gate|porch)|outside|outdoors)"
ZH_GATE_ORDER = (
    ZH_BREAK + ZH_ORDER +
    r"(?:(?:跟|和|带(?:上|着)?|领(?:上|着)?|陪(?:着)?|带着|送|领一下|带一下)(?:我们?|咱俩?|大家)?(?:一起)?(?:走|出|出去|离开|去|走到|走向|到|往|从|出到|走去|上|下去)?|"
    r"(?:去|到|往|走到|走去|赶到|走向|前往|走近|过去|走上|挪到|移到|跑到|靠近|绕到|来|站到|到达|回到|站在))"
    r"(?:一下|一趟|一会儿?|看看|一下那|那边的|下|外头的|那扇|屋子|房间|小屋的|屋子里的|这间屋的|那)?"
    + ZH_GATE +
    r"|"+ ZH_BREAK + ZH_ORDER +
    r"(?:带|陪|领|送)(?:着|上)?(?:我|我们|咱们)(?:出去|出门|离开这里)"
)
EN_GATE_ORDER = (
    EN_BREAK + EN_ORDER +
    r"(?:(?:walk|lead|show|take|guide|bring|escort|walk with|come with|accompany)(?: me| us)?"
    r"(?: all the way| right| over| back| straight| along| out)?(?: over)?(?: up| down)? (?:to |towards? |through |by |near |as far as )?|"
    r"(?:head|come|walk|run|move|hurry|go|get to|have a look at|have a peek at|check out|make your way|pop|follow me|go stand|stand|wait|meet me|be|take a look|take a peek)"
    r"(?: right| straight| on)?(?: over| out| back| across)?(?: up| down)? (?:to |towards? |for |by |at |through |beside |near |next to |in front of )?)"
    + EN_GATE +
    r"|" + EN_BREAK + EN_ORDER + r"(?:walk|lead|show|take|guide|bring|escort) (?:us|me) (?:on )?out(?! (?:of town|for a|for the|to dinner|to eat))"
)
ZH_STOVE = r"(?:火堆|火塘|木柴|柴火|柴堆|那堆柴|火炉|炉火|篝火|火盆|营火|壁炉|炉子|炉膛|小炉|柴|炉|火)"
EN_STOVE = r"(?:(?:the|a|this|that|some|those|our|my|small|little|wet|damp|cold|old|in here|pile of) ){0,4}(?:fire|stove|hearth|logs?|firewood|wood|kindling|campfire|fireplace|burner)"
ZH_FIRE_ORDER = (
    ZH_BREAK + ZH_ORDER +
    r"(?:(?:点|点燃|点起|生|升|升起|生起|燃|引燃|烧|起|开|架|燃起)(?:个|一?把|一下|下|这把|一?堆|着|了|上|旺|点|一点|起|这个|那堆|起那堆|这堆|旺点|好|屋里|一点儿|炉里的){0,3}"
    + ZH_STOVE + r"|(?:把|将|让)?(?:这|那|里头的|旁边的|屋里的|一堆|堆|点|湿|潮|潮湿的|受潮的|生个|冷|那边的){0,3}" + ZH_STOVE +
    r"(?:你|你先|你来|就|麻烦|拜托|给咱|给|帮我|现在|给我|先|赶紧|帮忙|都|也|把它){0,4}(?:点[了上着燃起]|点一点|点一下|生起来|生上|烧起来|燃起来|弄着|点燃))"
)
EN_FIRE_ORDER = (
    EN_BREAK + EN_ORDER +
    r"(?:(?:light|lighting|relight|start|starting|spark|kindle|build|make|set up|ignite|fire up)(?: up| us| me)? " + EN_STOVE +
    r"|(?:get|getting|set|put|have) " + EN_STOVE + r" (?:on|on fire|going|started|burning|alight|lit|ablaze|running|fired up))"
)

# Repair evidence is deliberately independent from target identification.
# Order comes from the tag sequence, not from which alternative matches first.
FOCUS = {
    "withdraw_end": pair(
        r"(?:到此为止|不用了|作废|都(?:不选|不借|不用|不想要|不要|不要拿|不拿)|不需要(?:你|帮忙|伞|了|雨伞)|我用不着|甭忙了|不必了|都别拿|请停下|别动了|不拿了|不带伞|我(?:就|还是|现在|想想还是|决定|这次)?不(?:要|借|用|拿)了|这次不用|放弃|谁都别拿|哪把[也都]不|我不想要了|"
        r"算了(?:吧|啊|啦|哦|算了)?|当(?:我|做我)?没(?:说|提|问|讲|要|喊|叫过)|收回(?:刚刚|刚才|上面|先前)?(?:说的|提的|问的)?(?:那句|这句|的话|那句话|上句|命令|请求)|到这[里儿]就好|取消(?:了|这个|它|命令|上句|刚才的)?|停下吧|不用管了|还是不[要拿借]了)"
        r"(?:了|哈|吧|啦|喔|啊|呀|嘛|呢|伞|雨伞|好了|真的|谢谢(?:你|啦|了)?|不好意思|抱歉|我改主意了|别动|别管我|别去了|小梅|梅|[，。！？!?,.、 ]){0,10}$|"
        r"(?:别|不要|不想|我不|不必|不用|都别).{0,6}[蓝红左右].{1,13}(?:也(?:别|不|不用)|都不|都别)[^，。？！?!,]{0,10}$|"
        r"(?:[红蓝左右].{0,6}不[用借拿要]|别拿|不要红|不要蓝).{0,12}(?:也别|也不要|别给我|不拿了)|"
        r"(?:不要|不用|算了|免了|别动|取消)你?[，。!！, ]*(?:不|我就不|我还是不)(?:需要|要|用|借|带)了",
        r"(?:scratch (?:that|the whole thing|it)|forget (?:it|that|everything|the whole thing)|nothing for (?:me|now)|nevermind|never mind|i(?:'ll| will) pass|i(?:'m| am) (?:good|okay|all set)|(?:will|gonna|have to) pass|"
        r"don't (?:bring|fetch|give|get|pick) (?:me )?(?:anything|either)|stop(?: right (?:there|now))?|don't move|stay there|no thanks|no umbrella(?: either)?|i take (?:it|that) back|cancel(?: (?:my|that|the|this))?(?: (?:request|order|last (?:part|one)))?|i don't need (?:one|any|it))"
        r"(?:[,.?! ]|please|though|after all|today|now|actually|for now|mei|thank you|thanks|nah|sorry|again){0,14}$|"
        r"neither(?: please)?(?:[,.! ]| of (?:them|those))+(?:even if|i'm not|i don't|[. !]*$)|"
        r"(?:forget|drop|cancel|call off) the (?:whole )?(?:order|umbrella|fetch|request|plan|trip|errand)(?: thing)?(?: (?:now|please|entirely))?[.? !]*$|"
        r"(?:not|don't|do not).{0,22}(?:red|blue|left|right).{0,40}(?:don't|do not|neither|not).{0,28}(?:either|neither)"
    ),
    "new_item": pair(
        r"(?:[，。；,;！!?？]|而是|我就|现在|改成|改拿|不如|其实我|倒是|还是|就拿|先给我|只要)[^。！？!?，,;；别不没]{0,9}(?:(?:拿|带|拎|挑|选|借|取|递|来|捎|给我|要|给俺|给咱|给下|拿回)(?:那|这|一|下|一下|把|来|那支|给我|个|就|上|点){0,4}[红蓝左右]|"
        r"[红蓝左右](?:[色边手的这把那]|伞|那支|那一把){0,5}(?:给我|递我|借我|交给我|帮我|就[好行]|请|拿给我|麻烦|归我))",
        r"(?:(?<=[.,!?;]) ?|but |actually |instead |and now |just |rather )"
        r"(?:(?:please|just|could you|would you|can you|mei|so|now|instead|i'll|only|then|alright|i'll just|i|go) ){0,4}"
        r"(?:bring|fetch|pass|lend|give|get|grab|hand|let me borrow|take|pick|i'd like|i'd love|want|let me take|i'll take|need|i'll go with|i'd prefer|i'll have|prefer) (?:me |us )?(?:a |the |that |your |my )?(?:red|blue|right|left)"
    ),
    "old_action": pair(
        r"(?:不用|不要|先别|不必|先不|不去|别|放下|甭|等会|免了|放着|不点|省省|不挑|暂时别管|取消)[^，,。？！?!;；]{0,12}(?:[门炉火柴]|出[门去口]|带路|挑选?|走[路了]?|那把|过来)|"
        r"(?:[门炉火柴]|出口|屋外|带路|拿伞|挑伞|挑颜色|换伞).{0,6}(?:免了|算了|别[去点带拿挑]|先[放等]|不用|不要|不管|不去了|不用了|等会|不着急)",
        r"(?:no need|don't|do not|not to|never mind|forget|stop|skip|wait|leave|drop|hold off)\b.{0,44}\b(?:door|trip|stove|fire|wood|logs?|hearth|campfire|exit|outside|going|lead|light|travel|walking|anywhere|any ?farther|picking|fetching|bringing|bring|go|carry|take me|it|that)"
    ),
    "total_override": pair(
        r"(?:别|不要|不用|免了|甭管|不管)(?:管|分|提|看|想|讲)(?:什么|哪个|啥)?(?:左右|左边右边|方向|颜色)(?:了|啦|啊|吧)?[。,. !！]*$",
        r"(?:never mind|ignore|skip|forget|forget about) (?:the )?(?:left and right|colou?rs?|sides?)(?: thing)?[.! ]*$"
    ),
    "scope_block": pair(
        r"(?:要是|如果|倘若|假如|若是|万一|换做|设想|举例|比方|可能会|想象|下次|明天再|可惜|要不要我|我刚(?:才)?在想|未必|讲讲|说说怎么|跟我讲|解释|哪个单词|(?:哪一?把|哪个).{0,10}(?:最[远近]|更[远近])(?:啊|呢|嘛|呀|吗|[?？])?[ 。！!？?]*$|你觉得|你会不会|你会选|你会拿|能不能教|教我|你会用|你知道|词语|读音|发音|怎么读|怎么说|英文|英语|汉语|中文|方言|翻译|啥意思|说法|倒是说说|听得清|怎么才能|怎么用|举个例子|算不算|谁会|我好像|推测|我忘了|我想知道|看得清吗|还记得吗)|"
        r"(?:伞|红|蓝|左|右|[近远]点?).{0,9}(?:是不|大不大|多大|有多|漏不漏|为什么|怎么|贵吗|多重|什么样|看[来着]|是不是|有没有|未必|怎么说|哪个|重不重|能用吗|真假|怎么样|好不好看|好用吗|为什么|真有|有什么|靠不靠|重吗)|"
        r"(?:上回|上次|之前|曾经|前天|去年|前几天|刚才|昨天).{0,14}(?:好像|大概|忘记|一直|不记得|应该|是不是|说的是|在想)|"
        r"(?:他|她|别人|小孩|朋友|同伴|那人|旁边|邻居|老板|玩家|游戏|家伙|爷爷|奶奶|妈妈|爸爸|阿姨|大叔|他们|那谁)(?:说|刚说|觉得|提议|喊|告诉我|叫|会|去|要|问|想|建议|让我|说完)|"
        r"(?:叫|让|别|不要|不许|不能|不必|不想).{0,8}[红蓝左右][^，。！？,;]{0,4}(?:换|改|代替).{0,5}[红蓝左右]",
        r"(?:instead of|rather than) (?:the )?(?:red|blue|right|left) (?:one )?if|"
        r"(?:don't|do not|not to|never|no need|mustn't|cannot|didn't)\b.{0,30}\b(?:red|blue|left|right)\b[^.,!?;]{0,18}\b(?:instead of|rather than|to replace|over|for)\b.{0,12}\b(?:red|blue|left|right)|"
        r"(?:imagine|hypothetically|suppose|explain|translate|what (?:does|do|if|about|would|did|color|colour|happened|is)|why (?:did|does|do|is|are|can|would)|"
        r"how (?:come|do|can|much|would|did|to|can i|often|many|long|could|far|big|heavy)|could you tell me|how's|how is|(?:would|could|can) you say|tell me (?:how|why|about|whether)|"
        r"would (?:picking|choosing|buying|taking|borrowing)|i (?:usually|sometimes|often|always|remember)|maybe next time|maybe tomorrow|next time i|if i (?:ask|asked|wanted|were|was|said)|if you (?:did|had|could have|were|wanted)|"
        r"would that|i was thinking about|pretend|just wondering|what's (?:that|the)|how about (?:you|we) (?:say|talk)|is it true|did you know|i thought (?:i|we|she|you)|"
        r"you(?:'re| are) (?:offering|asking|saying|telling)|(?:i|we|you) (?:recognize|recognise|mix up)|(?:he|she|somebody|they|my friend) (?:told|asked|said|said to|suggested|chose))"
    ),
    "prefer_depart": pair(r"更想让你带我(?:出去|走到门口)|改成带我出门",
                         r"(?:would|i'd|we'd) rather (?:have )?you (?:led|lead|show|showed|take|took|walk|walked|escort|escorted) (?:me|us) (?:out|outside|to the door)"),
    "second_self": pair(r"(?:另外|另|另一|剩下那)一?[个把].{0,8}(?:我自己|我能自己)",
                       r"(?:other|remaining) (?:one|umbrella)(?: on my own| myself)"),
    "fresh_depart": pair(ZH_GATE_ORDER, EN_GATE_ORDER),
    "fresh_warm": pair(ZH_FIRE_ORDER, EN_FIRE_ORDER),
    # Negation cannot jump across a clause separator. In an affirmative
    # replacement, an intervening object is required to release the veto.
    "deny_new_task": pair(
        r"(?:别|不许|不想|不用|没让|不准|没叫|不必|禁止|不要|停下|不能|不能再|不该|不让|无需)[^，。,.！？!?；、;伞红蓝]{0,14}(?:[门炉柴火]|出去|出口|出门|走到|生个|点个|带我|去|走)|"
        r"^(?:不准|先别|别|不要|不能|禁止|不许|停下)[，。,.！ !]{1,3}(?:带我|我想|陪我|跟我|去|点|生|你要|你去)",
        r"(?<!why )(?:don't|do not|not to|not telling|stop|never(?! mind)|mustn't|shouldn't|won't|no need|don't want|won't need|didn't|can't|cannot|aren't)\b"
        r"(?:(?!\b(?:red|blue|umbrellas?)\b)[^.,;?!]){0,52}\b(?:leave|go|walk|move|door|gate|exit|outside|fire|wood|logs?|stove|hearth|out|ignite|light|start)|"
        r"(?:don't|do not|don't you dare|no need|never|stop|not yet)[.,;! ]{1,4}(?:light|go|move|walk|take|lead|bring|start|build|make|head)[^.,;!?]{0,30}(?:door|stove|hearth|wood|fire|outside|exit|gate)"
    ),
    "veto_edit": pair(
        r"(?:别|不要|不用|不准|不能|没说|不许|[没不]让).{0,5}[红蓝左右][^，。,.！？!？、;]{0,5}(?:换|改|而是|代替)[^，。,.！？!？、;]{0,5}[红蓝左右]|不许|不用[，, ]?你|不[要许]再|不想[换改]|没有[叫让]|只举例|谁让|没[要叫让]|为啥|怎么能|能不能别|别乱|[或还]是[红蓝左右].{0,3}(?:啊|吗|呢|？|[?])$",
        r"(?:don't|do not|not to|can't|never|didn't|shouldn't|wouldn't|not allowed|stop|no need to) (?:try to )?(?:use|change|swap|switch|replace|trade|exchange|substitute|go from)|"
        r"i didn't (?:mean|say|want|ask)|not asking|not an order|don't you dare|who (?:told|asked|said)|don't (?:tell|say|think)|why (?:don't|not)|could you not|i thought|i used to|i owned|i once|by the way"
    ),
    "old_offer": pair(
        r"(?:伞|拿|选|借|挑|蓝|红|选项|那把|颜色|这事|这件事|那个|那件事|这把).{0,13}(?:先放一放|之后|晚点|先搁|免了|先别|等下|以后|等等|不要|再说|回头|再选|晚点|放|搁|算了|改天|再挑|等等|不急|别管|不必|不要|算啦|不借|再议)|"
        r"(?:别|不要|不想|甭|不要再|先不|先别|不必|不用|不急|不拿|不带|不选|算了|等一下|改|换|晚点|回头|等等|等会|等我|暂时|不管|不忙|不急着|放下|忘了|跳过|不挑|先放).{0,10}(?:伞|蓝|红|拿|选|借|挑|这个|那个|那把|颜色|这个事|这个了|我这|过来)|"
        r"(?:不借了|不带了|不用了|放那吧|我再想想|换个事|换件事|换一下|先不管|算了|等等再说|不纠结了|慢着|不急|放着先|计划有变)",
        r"put off|in the meantime|save (?:it|that|this) for|instead|forget (?:it|that|the|those|about|my)|never mind|nevermind|"
        r"(?:skip|hold|hold up|scratch|cancel|ignore|no rush|drop|leave|wait on|enough with|don't|do not|who cares|later|forget|before|no more|not now|keep|worry about|no need|doesn't matter|delay|stop|neither)\b.{0,48}\b(?:order|bring|umbrella|umbrellas|fetch|grab|choosing|picking|red|blue|getting|give|pass|hand|pick|that|over|either|both|those|them|choice|color|colour)|"
        r"(?:pick|choose|decide|umbrella|umbrellas|one|red|blue|either|both|that|thinking|colour|color|matter)\b.{0,40}\b(?:after|once|later|first|forget|can wait|don't|on hold|hold on|for now|can stay|before|not now|never mind|can come|next)|"
        r"new plan|change of plan[s]?|actually|changed my mind|better idea|one more thing|different thing|still thinking|wait up|leave it|cancel that|hold that thought"
    ),
    "job_condition": pair(
        r"(?:如果|假如|假设|要是|前提是|等到|等我|等你|等他|等她|等天|等雨|但愿|也许|可能|只有|除非|下次|一会[儿]?再|要等).{0,24}(?:火|柴|炉|门|出去|屋外|外面|走|出口)|"
        r"(?:门|出口|火|炉|走|屋外|外面|出去).{0,15}(?:还没|等|不行|等下|晚点|如果|要是|假设|取消|算了|停下|别动|开玩笑|说着玩|别去了|别去|不要|别再|先别|吗还是|了吗|了没|干嘛|为什么|怎么|的话)|"
        r"(?:晚点|明天|以后|等会|待会|稍后|一会儿?|以后|下回).{0,10}(?:再|才)(?:带|陪|跟|去|点|生|走|拿|来|给|领|出)|"
        r"问你|不允许|你说过|不是让|不是说|没叫你|当我没说|就说说|怎么能|不准|严禁|为什么|我自己|你要是|先停下|立即停|不是真的|试着说|讨论|复述|别乱来|不许|开个玩笑",
        r"(?:if (?:i|the|it|you|we|they|you're)|unless|as soon as|later on|next time|tomorrow|when (?:you|i|we|the|it|he|she)|after (?:we|you|he|she)|waiting for|what about|why would|what happens|could have|imagine|pretend|don't tell|didn't say|told you|not saying|haven't asked|never said|did i say|remember|how do|how can|not asking|how far)\b.{0,94}\b(?:fire|wood|stove|exit|door|doorway|outside|lead|walk|light|hearth|warm|out)|"
        r"(?:fire|logs?|wood|stove|door|gate|exit|entrance|porch|out|hearth|doorway|outside)\b.{0,42}\b(?:later|tomorrow|when|after|unless|if|said|says|did you|do you mean|cancel|no wait|no thanks|stop|never mind|don't|do not|not yet|i'll do|i will do|next time|what|why|or|not now|just kidding)|"
        r"i was only|scratch that|that was a joke|just kidding|i'm kidding|i take it back|you must not|forbidden|not allowed|what i meant by"
    ),
    "editing": pair(
        r"说错|选错|说反|拿错|打错|颜色搞反|弄反|写错|刚刚错|看错|记错|不对|纠正|我反悔|换[到成作回个]|我改|重新选|还是(?:捎|拿|带|挑|选|给我)|我最后|我决定|改口|手误|搞错|改要|改拿|改选|等等我还是|我其实是要|不想选|改[红蓝左右]|是说要|要的是|然后改|算了[，,。 ]?(?:我|还是|换)",
        r"actually|no wait|no sorry|wait no|oops|sorry|scratch that|instead|rather|changed my mind|i meant|i mean|i said the wrong|take that back|"
        r"make (?:it|that)|swap|on second thought[s]?|my bad|wrong (?:one|colou?r)|wrong way|mix(?:ed)? up|typo|correction|i was wrong|reverse|mistake|misspoke|switch|change (?:to|that)"
    ),
    "reject_last": pair(
        r"(?:不要|而非|不是|别|不拿|不用|不选|不借|而不是|才不|免了|排除|别给|别拿|留着|放下|放着|不要给我|别动|不要动|别给我|别取|放回)(?:那把|这把|另一把|拿|带|选|把|取|拿成|拿错|选成|给成|挑成)?[红蓝左右](?![^红蓝左右]*[红蓝左右])|"
        r"[红蓝左右][^红蓝左右]{0,6}(?:别碰|别动|不要了?|就算|算了|免了|放着|留着|留给|搁着|搁下|搁那|放回|别拿|别给|放那|别送|不用|给他|给她|给你|给人|你拿|我拿|你[自已己]{0,2}用|你[自已己]{0,2}留|归你|留在|别管|就不|你留|留原地|搁原地|先放|不借|不要带)[^红蓝左右]*$",
        r"(?:not|rather than|instead of|over|opposite of|don't|do not|no need|except|skip|forget|don't need|leave|keep|spare|put|drop|forget about|cancel|avoiding|anything but)\b(?:(?!\b(?:red|blue|left|right)\b)[^,.;!?]){0,28}\b(?:red|blue|left|right)(?!.*\b(?:red|blue|left|right)\b)|"
        r"(?:red|blue|left|right)(?!.*\b(?:red|blue|left|right)\b)(?: one| umbrella)? (?:for you|is yours|can stay|can wait|stays|is fine there|is fine where|goes back|is off|is out|is not|is no good|to stay|for later|can go to|goes to|is for you)"
    ),
    "answered_self": pair(
        r"(?:哪把|哪一把|哪个).{0,20}(?:就要|就选|就借|就拿|就用)",
        r"(?:which|what) (?:one|umbrella).{0,56}[?.,] (?:that one|i'll take that|that please)"
    ),
    "switch_origin": pair(
        r"(?:就近|换另一|就在|改成|改要|改拿|改选|换成)(?:我|你|那|另|拿|给|一)",
        r"(?:get|grab|bring|take|pick|fetch|pass) (?:me )?(?:the one|what(?:'s| is) (?:handy|close|near))"
    ),
    "take": pair(
        r"给我|递我|来一把|换成|拿来|帮我|我要|帮忙带|我要拿|递来|递过来|带来|给咱|给俺|拿回|就它|换[红蓝左右]|[我咱](?:最终|就|想|还是|要|打算|先)?(?:借|拿|来|挑|要|用|选|带)|"
        r"(?:[拿递取换带挑借用选捎给]|来一把)(?:[那这一]|给[我咱]|色|把|伞|那把|那支|那柄){0,3}[红蓝左右]|[红蓝左右].{0,5}(?:借我|这把|那把|给俺|给我|我要|就好|递过来|归我|就行|带来|我用|我拿)|"
        r"^(?:麻烦|请|就|要|嗯|我想要|我要|借我|来|拿|给[我咱]|递给我|劳驾|帮我|小梅|还是|那就){0,3}[红蓝左右](?:[边手侧色那的伞把一对张款支个柄]|了|吧|哈|呀|啊|好|谢谢|麻烦了|可以吗|就好|就行|可以|谢谢啦|[，。！？!,. ]){0,9}$",
        r"i(?:'ll|'d| will| would| do)? (?:take|pick|choose|keep|have|like to borrow|like to take|go (?:for|with)|need|want|prefer|use|borrow)|make (?:it|that|mine)|i'm (?:taking|borrowing|going with)|i want|let me (?:have|borrow)|"
        r"(?:bring|pick|grab|pass|hand|give|fetch|get|gimme|lend|send|toss|hurry up and get|snag|trade me for|choose)(?: back| over)?(?: us| me)?(?: your| the| that| a| this| my| one| little| other){0,3} (?:red|blue|left|right|scarlet|other)|"
        r"(?:can|could|may|would) i (?:borrow|get|have|use|take)|"
        r"(?:red|blue|left|right)(?: one| side| umbrella)?(?: is my choice| it is| for (?:me|my)| if you (?:can|would)| would be (?:nice|lovely|great|perfect)|['’]s going with me| goes with me| please| thanks| would do)"
    ),
    "hold_all": pair(
        r"谁都|开玩笑|随口|开个玩笑|没说要|哪个都|两(?:把|个)都(?:不|别|不要|甭|算了)|全不要|都不要|都别|统统|啥也别|都放着|哪个也不|都不用|都不需要|都取消|我可没|别乱|就问问|问一下|只是[举问说]|试试你|试着念|先不拿(?:了|了吧)|还不[确知]|摇摆|要不要|二选一|还没[定选决]|我自己拿|不需要了|反正不要|你别动|你先停|最后都不|都算了|不要给我换|别给我换|不要再换|别改|别换|不用换|不要改|又想|也[成行]|不是说要|哪[一把个]*[都也]|两种都|两把都想|帮我挑吧|哪一[把支]|[都也]不想",
        r"neither|kidding|only joking|just asking|no thanks|not now|hold off|cancel (?:it|both|everything|the whole)|stop (?:there|now|moving)|not either|don't bring (?:anything|either)|don't need (?:any|one|either|anything)|don't get either|i'll handle|i'll get (?:it|one|that) myself|forget both|forget it|i'm good|never mind(?: the whole thing)?[. !]*$|i changed my mind[.! ]*$|(?:i'm|still) deciding|do i want|or (?:maybe|should i)|don't (?:swap|change|switch)|do not (?:swap|change|switch)|without either|not sure|hypothetically|just as an example|only meant it|was a joke"
    ),
    "report_frame": pair(
        r"他(?:跟我|和我|刚才|刚)?(?:说|想|去|喊|叫|让我)|她(?:跟我|和我|刚才|刚)?(?:说|想|去|喊|叫|让我)|有人说|听到|听见|告诉我|"
        r"(?:[你我他她]|刚才|有人|谁|那个|队友|旁边|隔壁|店主|有人|同伴|别人|爷爷|朋友).{0,6}(?:喊|嘀咕|嚷|讲|说过|问我|让我|让你|问你|说的是|还说|说你|说他|说她|问过|说要|说让|教我|提到)|"
        r"故事|对话|回忆|以前|曾经|假设|举个例|告示|重复|广播|纸条|旁白|台词|学你|学我|念一遍|听起来|这句话|传来|原话|录音|屏幕|聊天|念出来|字幕|回放|那个词|这句|是不是|我只是|要是|你说过|当时|那天|之前|昨天|复述",
        r"i remember|owned|story|wrote|yesterday|last (?:time|night|week)|the other day|(?:he|she|we|i|you|they|[-a-z]+) (?:just |once |also |always |usually |had |originally |previously )?(?:said|says|asked|yelled|called out|shouted|spoke|requested|heard|whispered|told|wanted|typed|joked|called|did say|sent|tells|remembers|wants|meant to say)|"
        r"repeat|on the (?:wall|radio|sign)|what (?:do|does|did|if)|how (?:to|do|did)|voice|chat|story|recording|message|heard|read|quote|story|as an example|an example|narrator|request was|that line|used to|i thought (?:he|we|she|you|they)|someone|another player|npc|dialogue|in my dream|pretend|saying|you mean"
    ),
    "lost_choice": pair(
        r"哪(?:些|几|一|个|两|种|款|把).{0,8}(?:颜色|伞|选择|选项|能拿|能选|比较好|比较结实|比较大|比较轻|不漏|最好用)|"
        r"(?:可|能|让|想|要|还)(?:以|选|挑|我|给我|让我|再){1,3}哪(?:一|两|个|些|几|种|把|款)|"
        r"(?:选项|颜色|选择|哪几种|哪两把|两种|两把).{0,9}(?:告诉|说一次|选|哪|列|看|来着|什么|有哪些|比较|重说|再说|还记得|想不|不清)|"
        r"跟.{1,8}(?:一个颜色|同颜色|同款|颜色一样|帽子一样)|我(?:平时|常用|原先|平常|往常|惯用|总用|以前用)|"
        r"(?:拿|选|想要|上回|上次|平常|昨晚|昨儿|先前|截图|昨天|之前).{0,12}(?:那一?[把支]|那[种款个])|我还没想好|还没决定|随便哪个|随便哪把|一般[哪用]|[想挑选]不好|[选挑]不出",
        r"(?:which|what) (?:two |other |actual |of (?:the|these|your|those) )?(?:colou?rs?|umbrellas?|variants?|ones?|choices?|options?|kinds?|alternatives?) (?:are|is|can|could|would|might|do|did|was|were|have|should|had|look|looks|seem|seems)|"
        r"what (?:can i|do i|is there to) (?:choose|pick)|choices|my options|my other option|which (?:one |of them )?(?:would you|should i|do you|do i|would be|was mine)|which .{0,20}(?:available|choosing|got|again)|"
        r"same colou?r|the usual|my usual|(?:one|umbrella) (?:you|we|i|my friend|they) (?:said|had|borrowed|saw|used|were|was|always|took|spoke|mentioned|picked|showed|got)|"
        r"whichever (?:one |one's |is |looks )?(?:works|better|less likely|least likely|won't leak|sturdier|stronger|looks better|biggest|most reliable)|(?:one|umbrella) (?:from|in) (?:that|last|my|your)|not sure which|(?:my|your) favou?rite (?:one|umbrella)"
    ),
    "sky": pair(
        r"(?:下雨|天气|降雨|放晴|天晴|雨量|天公|淋雨|会晴|天会|会下|雨会|有雨|有阳光|天预报|还下|雨还|好天气|晴天|阴天|下雪|天儿|刮风|雨停|下到|雨.{0,6}(?:停|下完|小点|小些|下多久))",
        r"weather|forecast|rain(?:y|s|ing|fall)?|sun(?:shine|ny)?|clear up|dry out|cloudy|snow(?:ing)?|storm|(?:need|bring|use|pack|want) (?:an? |the |our |my )?umbrellas? (?:again )?(?:tomorrow|in the morning)"
    ),
    "salute": pair(
        r"(?:你好|哈[喽罗啰]|早啊|早呀|早安|晚上好|好久不见|好久没见|下午好|早上好|嗨|打招呼|打声招呼|问个好|也在线|在嘛|近来好|你还好|近况|在不在呀|见到你)",
        r"hi|hi there|hey there|heya|heyya|howdy|hello|hiya|happy to see|good (?:to see you|morning|evening|afternoon|day)|what's up|how(?:'s| is) it going|how (?:have you|are you)|how've you been|long time no see|nice to see|say hi"
    ),
    "distant_pronoun": pair(
        r"(?:离|靠近|挨着|在|从)(?:他|她)(?:身|近|远|最|比|更|那|手|这|旁|边|最近)|(?:他|她)(?:身边|手边|那边|那儿|身旁|左边|右边)",
        r"(?:by|near|beside|from|to|next to|close to) (?:him|her|them|that (?:guy|woman|person|man))|(?:his|her|their) (?:side|feet|left|right)"
    ),
}


def focus(key, role, delta, last, first, score, hit):
    colour = last("red blue")
    side = last("left right")
    named = last("red blue left right")
    pair_named = (last("red") > 0 and last("blue") > 0 or last("left") > 0 and last("right") > 0)
    two = pair_named and (side == 0 or colour == 0)
    direction = last("player_loc actor_loc cost near far here")
    job = last("fire door")
    offered_item = last("noun one")
    request = last("pick request destination prefer")
    veto = last("stop nope wait neg")
    quoted = last("quote")
    speech = last("said past")
    fix = last("repair but")
    vague = key == "clarify" or key == "unknown" or key == "none"
    selection = role == "relative" or role == "named"
    # Resolve a question about the available choices before considering a
    # request. A user can ask to repeat their options while saying "wait".
    if (vague or key == "cancel" and last("nope") == 0) and quoted == 0 and (named + direction == 0 or last("or") > 0):
        if job == 0 and not hit("decline") and not hit("hold_all") and hit("lost_choice") and not hit("withdraw_now") and not hit("negative_action"):
            if not hit("report_frame") or last("one point") > 0 or last("ask query") > 0:
                return "clarify"

    if named == 0 and quoted == 0 and not selection:
        if (vague or key == "cancel") and job == 0 and (speech == 0 or last("ask query") > speech) and not hit("withdraw_now") and not hit("negative_action"):
            if hit("external_question") and last("ask query") > 0:
                return "unknown"
            if direction == 0 and hit("salute") and not hit("decline") and last("stop") == 0:
                return "hello"
            if role == "unknown" and last("ask query") > 0 and offered_item == 0 and not hit("report_frame") and direction == 0:
                return "unknown"
        if (vague or key == "cancel" or role == "forecast") and last("tomorrow morning forecast ask") > 0 and hit("sky"):
            if last("breakfast") + last("if") == 0 and (last("tomorrow") > 0 and speech == 0 or last("ask query") > 0) and not hit("withdraw_now") and not hit("decline"):
                return "forecast"

    if two and last("query") > named and last("compare or") > fix and veto == 0 and quoted == 0:
        return "clarify"
    if quoted != 0 or last("continue") != 0:
        return key
    if named > 0 and (hit("old_action") or hit("total_override")) and (hit("take") or hit("new_item")) and not hit("report_frame"):
        if hit("total_override") and colour > 0 and last("red") + last("blue") == colour:
            return "pick_red" if colour == last("red") else "pick_blue"
        if not pair_named and named > job and direction <= named and veto < named and hit("new_item") and not hit("veto_edit"):
            if side == 0:
                return "pick_red" if last("red") > 0 else "pick_blue"
            if colour == 0:
                return "pick_left" if last("left") > 0 else "pick_right"
    if veto == 0 and fix > 0 and hit("prefer_depart") and not hit("job_condition") and not hit("report_frame"):
        return "now_exit"
    if job > 0 and (last("go light") > 0 or role == "wood" or role == "exit"):
        # A deference such as "not the umbrella" cannot license motion.
        # Require a complete instruction for the new task on its own.
        if not hit("unsupported") and not hit("report_frame") and not hit("job_condition"):
            door = last("door") > 0 and hit("fresh_depart")
            stove = last("fire") > 0 and hit("fresh_warm")
            if (door or stove) and (veto == 0 or hit("old_offer") or hit("old_action") or last("stop nope wait") == 0 and last("neg") > job):
                if door and stove:
                    return "clarify"
                if named == 0 or hit("old_offer") or fix > named:
                    if not hit("deny_new_task") and not hit("hypothetical") and not hit("hard_veto") and not hit("third_party"):
                        return "now_exit" if door else "now_wood"
    if named > 0 and job == 0 and (two or selection or key == "clarify" or key == "none"):
        # Match the repair against the same semantic slot. The host must
        # still verify the eligible candidates, even for an explicit name.
        edit = hit("editing")
        choose = hit("take") or two and (request > 0 or hit("new_item"))
        if (two or edit) and direction <= named and (edit or choose) and not hit("veto_edit") and not hit("hold_all") and not hit("unsupported") and not hit("hypothetical") and not hit("inquiry"):
            if not hit("report_frame") or edit and fix > speech and speech > 0 and named > fix and choose and not hit("retelling"):
                if two and not hit("third_party") and not (role == "clarify" and hit("unresolved") and not edit) and last("or both") <= fix and (last("compare") <= fix or last("query") == 0):
                    reject = hit("reject_last")
                    old = last("neg stop nope reject except defer") > 0
                    if (edit or old or reject or fix > first("red blue left right") or hit("new_item")) and not (old and last("all both") > named):
                        if last("neg stop nope") > named and not reject:
                            return key
                        if reject and first("neg stop nope reject except") > 0 and first("neg stop nope reject except") < first("red blue left right"):
                            return key
                        if not reject and (key == "!red" or key == "!blue" or key == "!left" or key == "!right"):
                            return key
                        if reject and not choose and not edit:
                            return key
                        if colour > 0:
                            return "pick_blue" if (last("blue") == named) != reject else "pick_red"
                        return "pick_left" if (last("left") == named) != reject else "pick_right"
                if edit and not two and last("other reject except neg stop nope") == 0 and (fix > 0 and named > fix or choose) and role != "relative":
                    if colour > 0 and side == 0:
                        return "pick_blue" if last("blue") == named else "pick_red"
    # Distance-based effort stays typed, so it still requires a host with
    # that effort metric. An approximate prediction is not a path cost.
    if named + job == 0 and direction > 0 and (selection or key == "clarify" or role == "clarify"):
        if last("other") > 0 and hit("second_self") and last("other") > direction and first("one") > 0:
            if key == "!player_far" or key == "!actor_far":
                return "player_far" if key == "!player_far" else "actor_far"
            if key == "!player_near" or key == "!actor_near":
                return "player_near" if key == "!player_near" else "actor_near"
        if hit("distant_pronoun"):
            return "clarify"
        if key == "clarify" and last("cost") > 0 and last("near far player_loc actor_loc") == 0 and request > 0 and offered_item > 0:
            if veto + speech + last("or both point third other compare") == 0:
                if last("self") > 0 and last("actor") == 0:
                    return "player_cost"
                if last("effector") > 0 and last("player") == 0:
                    return "actor_cost"
    return key
