"""Bilingual signals shared by the Godot and Unity input policies.

Only trusted source expressions get compiled into the engines. Object names,
action permissions and destinations stay in the host, outside this lexicon.
"""


def pair(zh, en):
    return rf"(?:{zh})|(?<![a-z0-9_])(?:{en})(?![a-z0-9_])"


RULES = {
    # Stop and refusal. The actor can decline the entire offer or just one option.
    "hard": pair(
        "停(?:下|住|手|步|一[会下]|止|了吧|吧|一停)|(?:^|[，。 ,])(?:停+|别动|打住|住手|站住|中止|终止|暂停|别走|别过来|别再动|立即停|立刻停|喊停|先停)(?!雨)|"
        "原地(?:别动|不动|待|等|站)|先别(?:动|走|去|过来|继续)|不许动",
        "stop(?! (?:by|at|near|in|raining|pouring|the rain|outside|to|for a|over|on the way|it raining))|"
        "halt|freeze|abort|stand down|stay put|don't (?:move|take another step|go any ?where|"
        "come any (?:closer|further))|quit moving|hold it|hold your position|stay (?:there|where you are|"
        "still)"
    ),
    "stop_word": pair(
        "^(?:啊|哎|喂|梅|小梅|先|请|你|就|还是|那个|行|好|嗯|暂时|麻烦|再|都|那么|那|现在|快|马上|别|立刻|给我|跟我|原地|[，。 ,.!！？]){0,12}(?:不|不了|"
        "停+|不用|等等|等一下|等会儿?|等下|等一等|等一会儿?|等一会|算|算啦|够了|别|住手|打住|不要|别了|不必|不借|不拿|不选|不带|不了|先不了|缓缓|慢着|停一停|别管我|别忙活|"
        "收手|先放着)(?:啊|啦|吧|呀|了|噢|哦|哈|谢谢|拜托|小梅|梅|好嘛|[，。 ,.!！？]){0,12}$",
        "^(?:(?:uh|hey|okay|ok|well|mei|please|wait|hang on|no|er|actually|oh|sorry|just|yeah|"
        "um)[, .!]+){0,6}(?:no|nope|wait|wait a (?:bit|sec|second|minute|moment)|pause|hold|hold on|stop|"
        "quit|cancel|leave it|enough|don't|skip|stay|not yet|never mind|forget it|pass|nah|"
        "later)(?:[,.! ]*(?:please|a sec|now|a minute|mei|thanks|thanks anyway|thank you|for now|right now|"
        "right there)){0,5}[,.! ?]*$"
    ),
    "explicit_stop": pair(
        r"(?:^|[,，。!！;；]|(?:我说|我是说|听我的|我让你|我叫你|我现在|现在|赶紧|马上|立刻|立马|请你|拜托))\s*(?:请|你|小梅|先|快|给我|就|这次|马上|真的|还是|"
        "快点|立即|暂时|现在){0,4}(?:撤(?:单|了|销|回|掉)|取消|叫停|打住|停+(?:下|手|住|步|止|一停)?(?!雨)|住手|站住|中止|暂缓|暂停|作罢|作废|收回|不必了|"
        "不(?:再|必|用|要|许)?(?:继续|动了|跑了|拿了|取了|走了|做了|帮了|借了|送了)|别(?:继续|再动|拿了|再拿|递了|走了|来了|动|跑了|送了|过来|管了|忙了|忙活了|往前)|"
        "到此为止|原地待命|算了|算啦)(?:手|来|下|掉|一下|一会儿?|脚步|动作|请求|刚才的|全部|一切|这个|那个|上个|这次|上一条|上一句|所有|指令|刚才|刚刚|任务|命令|操作|吧|呀|"
        "啊|了|啦|哈|哦|马上|谢谢|小梅){0,8}(?=$|[，。 ,.!！；;])",
        r"(?:^|(?<=[,.;!])|i said|i mean|actually|now|please|but|i'm saying|i told you to)\s*(?:(?:please|"
        "just|now|really|actually|seriously|immediately|mei|can you|could you|i mean|i say) ){0,5}(?:stop|"
        "stop it|cancel|undo|revoke|hold on|hold it|stand down|stand still|halt|freeze|abort|stay put|pause|"
        "never mind|nevermind|forget it|scratch that|drop it|enough|call it off|quit|quit it|cut it out|"
        "(?:don't|do not) (?:continue|go on|go ahead|proceed|keep going|move|bring it|take it|bother|"
        "come closer))(?: (?:that|this|the|it|all|everything|my|last|previous|order|command|request|action|"
        "instruction|task|moving|walking|running|helping|right|now|here|there|immediately|already|please|"
        "thanks|mei)){0,9}(?=$|[,.;!])"
    ),
    "clear_end": pair(
        "当.{0,5}没(?:提|问|说|讲|开口|找)|作罢|作废|[都全统]别|[都全]不(?:拿|要|选|用|借|带|碰)|[一哪]把(?:也|都)?(?:别|不)|全(?:部|都)?(?:取消|撤|"
        "免)|一个也不要|[不没]需要(?:伞|雨伞|了|啦|你帮|给炉|先给|快生火|赶紧给|请给|先给炉子)|(?:不用|不必|不要|甭|免得|别)(?:再|你|替我|给我|帮我|麻烦|特意|专门|"
        "劳烦){0,3}(?:拿了|去了|跑这|跑一趟了|管了|折腾了|忙了|麻烦了|费事了|费心了|找了|管我了|做了|忙活了)|(?:今天|现在|暂时|我们|我|我就|我又|我也|我不想|"
        "我决定)不(?:再|打算|用|要|想)?(?:出去|出门|借伞|借了|去啦|走了)|我(?:刚|刚刚|自己|早就|已经|这边)?(?:有伞了|带了伞|带伞了|找到了伞|带了雨衣)|(?:取消|撤回|"
        "撤销|收回|忽略|忘掉|忘了|算了).{0,8}(?:请求|要求|指令|刚才说|刚说|上句|刚才那|上个|上一条|上一句|这事|这个事)",
        "(?:undo|withdraw|retract|revoke|take back|cancel|disregard|forget|ignore|scratch|reverse|scrap|"
        "drop|rescind) (?:(?:about|that|what|whatever|everything|the|this|my|our|your|last|previous|earlier|"
        "whole|you|just|i) ){0,6}(?:said|asked|told|request|asking|order|instruction|command|idea|deal|"
        "thing|favor|favour|plan)|(?:say(?:ing)? |a )?no to (?:both|either|any|that|them)|(?:neither|"
        "none of|not (?:taking|borrowing|using|needing|having|interested in)|(?:don't|won't|wouldn't|"
        "no longer|do not|can't|never did) (?:really |be |actually |even |ever )?(?:need|want|take|use|"
        "be needing|borrow|bring|touch))(?: (?:either|one|an umbrella|both|any|anything|them|those))|"
        "(?:keep|leave|put back|drop|skip|return|forget|hold on to|let go of|pass on|reject) (?:both|them|"
        "everything)|(?:i'm|we're|i am|we are) (?:going without|staying (?:in|here)|not (?:going|heading|"
        "stepping) out)|(?:i|we)(?:'ll| will| can| would rather| might as well|"
        " decided to) (?:just )?(?:go without|do without|manage without|do (?:it|this) myself|"
        "take care of it myself|pass on both|sit this out)"
    ),
    "new_abort": pair(
        "^.{0,3}(?:取消|撤[销回掉]|终止|暂停|作废|撤单|作罢)|我说(?:了)?停|^(?:你|请|都|先|还是|就|那|麻烦|咱|咱们|暂时|"
        "要不){0,5}(?:把.{0,10})?(?:放回|还回|搁回|留下|放下|放那|放着|收起来|拿回|退回|退掉|归还|别碰|别动|别去|别拿了|别忙了|算啦|拉倒|罢了|免了|不麻烦你了|"
        "到这儿|取消掉|跳过|先缓一缓|等我|等等我)(?:去|吧|着|了|一下|一会儿?|就好|就行|啊|啦|哈|谢谢){0,4}[。！!.,， ]*$|都不要|都别拿|也不要.{0,6}(?:也不|"
        "也别)|(?:不要|别拿|不选|不想要).{1,12}(?:也不|也别|不要|别拿|不选)|(?:不拿|不借|别拿|不用拿|不要拿|不带|不用了|不要了|别去|不借了|都不要|不需要了|不去|算了|"
        "停下|作罢|撤销|撤回|别过去|等我一下|等等我|立即终止|取消)[。，！!., ]*$",
        "^(?:please |just |okay |mei |nah |actually ){0,4}(?:(?:leave|"
        "keep) (?:[a-z']+ ){0,5}(?:where (?:it is|they are)|there|alone|in place)(?! (?:and|but|then))|"
        "wait (?:up|for me)|back off|turn back|come back|hold (?:it|up|off|on)|don't do (?:that|it)|"
        "stand by|stand down|forget about it)|^(?:please )?(?:return|put back|take back) (?:that|this|the|"
        "it|them)|^(?:please )?(?:cancel|abort|revoke|withdraw|never mind|scratch|undo|forget|"
        "stop)(?! (?:by|at|near|the rain|to))|(?:don't|do not) (?:go ahead|continue|proceed|keep moving|"
        "keep going|go on)|(?:not|don't|neither|do not) .{1,32}(?:or the other|nor|not|either one|don't|"
        "do not)"
    ),
    "retire": pair(
        "当.{0,6}没[提问说喊叫开讲]|当没|[算作]废|撤[回销掉单了]|取消|别.{0,6}(?:拿|送|递|借|挑|带|碰|继续|找|动|行动|选择|过来|跑一趟|帮|去|费心)|不(?:再|想|"
        "用|必|要|打算|需要|打算再|想再)?(?:拿|借|带|去|用|出门|出去|要|选|走|挑|麻烦|送|给|劳烦|递|取|打扰|弄|撑|帮|执行|"
        "继续)(?:[那这把个一件]*[雨伞东西]*[吧啦呀了哈呢咯哦]|伞|雨伞)|不要.{0,3}了|[都两]别|用不着|作罢|收回|到此为止|暂时不用|先不用|别再来|不麻烦|一[把个]也?不|"
        "都(?:不要|免|不|留|别)|什么也?都?不|不必了|不用了|不需要了|别忙活|甭[动管拿去]|停(?:下|了吧|手|一停)|搁着吧|暂停|算[了啦]|[别甭]再|(?:请求|事|委托|"
        "订单).{0,4}(?:消|停|免|放|了结|忘|撤)|我(?:已经|自己)?有(?:把|伞|雨伞|雨衣|备用)|自己带[了着]|我自己(?:去|来|能|找|拿)|别(?:真|替我|帮我)",
        "calling off|call (?:it |that |this )?off|never ?mind|nvm|cancel(?:ling|ed|led)?|(?:undo|retract|"
        "rescind|withdraw|end|quit|drop|skip|ditch|abandon|close|stop|scrap|disregard|scratch|dump|forget|"
        "ignore|pause|revoke) (?:the|my|this|that|it|what|all|both|everything|asking|our|i|about|any|your|"
        "me)|take (?:back (?:my|that|the)|(?:my|the|that) (?:request|order|whole thing) back)|i(?:'ll| will|"
        " can) (?:just )?(?:pass|manage|go without|do it myself)|(?:leave|keep|skip|drop|put back|"
        "pass on) (?:both|them|those|everything)|neither|none of|let's not|let's (?:just )?drop|don't bring|"
        "(?:don't|don't really|do not|won't|won't be|don't actually|can't|no longer|not|rather not|"
        "wouldn't) (?:be )?(?:needing|borrowing|taking|taking either|using|want|need|give|send|bring|borrow|"
        "fetch|grab|tell|take|bother|pick|have to|want to|go|carry|use|pass|touch|move)|no (?:more|longer|"
        "need|thanks|thank you)|say no|(?:i'm|i am|we're|we are) (?:all set|sorted|good(?! with)|fine|ok|"
        "covered)|as you were|all good|stop here|leave it|let it go|stay put|hold off|let's forget|"
        "both (?:can|should) stay|go without|i won't be|i can handle|don't trouble|no longer needed|"
        "pass on both"
    ),
    "withdraw": pair(
        "取消|撤[回销掉单了]|撤了|当.{0,6}没(?:说|提|问|讲|开口|喊|叫|借)|就此打住|作[废罢]|划掉|收回|到此为止|免了|拉倒|算[了啦咯了吧]|(?:先|就|还是|那我|"
        "我)?不(?:要|用|必|劳|去|走|动|借|拿|带|取|挑|选|需要|麻烦|打扰|想要|想借|想拿|想带|想出门|出门|出去|用了|去了|玩|稀罕|让你|欠|好意思麻烦)(?:再)?(?:了|啦|"
        "吧|啊|哦|哈|呢|伞|你|那|这|借|拿|给|去|送|取|递|劳|忙|找|管|带|麻烦|替|帮|任何|两|哪|一|什么|雨伞|出门|[，。,.!?？！ ]|$)|没(?:必[要需]|有必要|需求|"
        "事了|用处|想要)|用不[着到上]|用不上|你别(?:去|拿|走|给|带)|(?:请|还|先)?别(?:再|来|管|忙|动|帮|给|替|拿|取|带|送|递|去|跑|找|折腾|操心|麻烦|走|过来|"
        "干|借|往|碰|继续|说|弄|出门|挑|选|理|费心)|甭(?:去|忙|管|拿|借|动|找|带|给|操心|麻烦)|不必|不劳|无需|免得麻烦|取消掉|都(?:不|别|免|算|留|放|扔|搁)|"
        "(?:一个|一[个把件样]|什么|哪[个把])也?都?不|(?:你|都)?留着吧|放(?:回|那|下吧|着吧)|搁(?:着吧|回去)|收起来|先放[一着]|下次再|暂时不要|(?:我|咱)(?:就|"
        "可以|能)?自己(?:来|拿|弄|去|带|想办法|解决|处理|有|找|搞)|(?:我|自己|已经|刚)(?:也|还|已经)?(?:找[到着]|自带|带了|有了|有自|有一|带着|拿了|有把|有伞|"
        "有雨衣|有备用)|(?:手上|手里|包里|身上)有|空手.{0,4}(?:去|走)|淋(?:点|着|雨)就|宁[可愿]淋|不借[了啦]|打消|打扰了|拒绝|不要帮",
        "cancel(?:led|ing)?|withdraw|scratch|disregard|never ?mind|nvm|forget|ignore (?:it|that|this|me|"
        "what|my|the|everything)|drop (?:it|that|the|this|everything)|call (?:it|this|that|the whole thing|"
        ".{0,18}request) off|call off|take (?:it|that|the request|my request) back|(?:i |we )?(?:pass on|"
        "pass$)|(?:i'll|i'd|we'll|i will) (?:just )?(?:pass|manage|do it myself|handle|go without|"
        "be (?:fine|okay|ok)|go bare|risk|take my chances|brave)|i can (?:manage|handle|do it|take care|"
        "do this|go without)|(?:i'm|i am|we're|we are) (?:all set|fine|good|ok|okay|sorted|covered|set|"
        "going without|not taking|not going|not borrowing)|(?:i|we) (?:have (?:mine|my|an umbrella|one|"
        "a raincoat|our)|brought|found|got (?:my|a ride|one|mine)|already have|already brought|don't need|"
        "no longer need|won't need)|(?:i've|we've) (?:got (?:mine|my|a ride|one|an umbrella|a raincoat|"
        "a coat)|found|brought|already)|(?:i|we)(?:'d| would) (?:rather|prefer|better) (?:not|go without|"
        "do without|pass)|(?:don't|do not|won't|wouldn't|can't|cannot|not gonna|never) (?:really |actually |"
        "even |be |want to |need to |have to |go )?(?:bother|need|want|bring|get|pick|grab|take|lend|borrow|"
        "fetch|go|do|come|move|pass|give|send|walk|trouble|carry|help|touch|use|choose|ask|look)|"
        "no (?:thanks|thank you|need|more|longer|help|umbrella|umbrellas|rush|trouble|point|way)|nope|nah|"
        "negative|nothing (?:for|from)|neither|none of|not (?:today|now|either|any|interested|necessary|"
        "this time)|not after all|without (?:it|one|an umbrella|any|both|either|anything)|(?:keep|leave|let|"
        "put|skip|give up|return|hold|hang on to|take back|save) (?:it|them|that|things|those|everything|"
        "the two|the pair|both|all|the umbrellas?)|(?:they|both|those|it) can (?:stay|wait)|"
        "help (?:is )?(?:not|no)|(?:go|walk|run) (?:it |home )?(?:without|in the rain)|changed my mind|"
        "as you were|hold (?:off|on|up)|hang on|leave me|stand by|(?:say|saying) no|you're good|it's fine|"
        "all good|no worries"
    ),
    "explicit_cancel": pair(
        "都(?:别|不|免)|哪.{0,3}都不|一[把件个样]也?不|什么都不|取消|打住|作废|就算[了啦]|撤[销回]|当.{0,6}没(?:提|问|说|讲)|(?:不用|不要|不拿|不借|不带|"
        "不需要|别拿|先不|不选|不走|不去|不想要)(?:了|啦|任何)|收回|到此为止|没必要|不必了",
        "neither|not either|don't need (?:any|either)|anything (?:at all|anymore)|no (?:thanks|thank you|"
        "longer)|cancel|abort|disregard|no to both|never ?mind|scratch that|forget (?:it|that|the whole)|"
        "don't bother|leave (?:both|them|everything)|keep (?:them|both)|pass on both|(?:i'll|i will) pass|"
        "none of (?:them|those)|stay put|no more"
    ),
    "countermand": (
        "别(?:再)?(?:换|改)|不用(?:再)?(?:换|改)|不要(?:再)?(?:换|改)|不想(?:换|改)|没(?:要|让|说|叫)|别听.{0,5}说|don't (?:change|"
        "switch|swap|cancel)|do not (?:change|switch|swap|cancel)|not asking|wasn't asking|didn't ask|"
        "didn't tell"
    ),
    "no_action": pair(
        "别.{0,6}(?:门|去|出去|生火|点火|烧|拿|送|带路)|不要(?:去|向|往|出|到|点|生|烧|领)|不想(?:去|点|走|拿|带|生|出)|不出(?:去|门)|"
        "别[把给].{0,3}[伞它]|(?<!能)不能(?:出|点|开|走)|不准|禁止|别动|别改|不用换|不要换|没(?:叫|说|让)|不是让|并没|没打算|不要改|不[必用].{0,5}(?:生火|"
        "烧火|出门|门口)",
        "don't|do not|don't ever|shouldn't|won't|not to|never (?:walk|take|go|bring|light|start|head|change|"
        "switch|fetch)|not asking|didn't (?:ask|want|say)|not (?:to|a request|a command|an order)|"
        "wasn't (?:asking|telling)|mustn't|no need to|avoid|without (?:leaving|touching|bringing|lighting)"
    ),
    "prohibited": pair(
        "禁止|严禁|不许|不允|不准|不可以|切勿|不该|不得|请勿|莫要|休想|别擅自|千万不要|千万别|不让你|不让他|不让她|(?<!能)不能(?:去|走|点|拿|带|生|递|出)|"
        "免得.{0,5}(?:去|拿|点)",
        "(?:not allowed|not permitted|forbidden|prohibited|forbid|forbidding|not authorized|must not|"
        "mustn't|should not|shouldn't|better not|under no circumstances|don't you dare|do not dare|"
        "promise not|never ever)|(?:do not|don't)[ ,]+(?:i|repeat|please|ever|listen|under|actually|"
        "even think)"
    ),
    "temporary": (
        "(?<![a-z])(?:don't (?:worry|bother|have to|need to)|no need|without|not having|won't have|"
        "won't need|needn't|don't want you|don't make|don't go|don't walk)(?: to)? .{0,19}(?:mov|walk|"
        "com[ei]|run|stretch|stand|step|reach|stoop|bend|trouble|far|away|extra|across|leav|effort|here|"
        "closer)|(?:无需|不用|不必|没必要|不想|不需|不要|别|甭).{0,7}(?:动|挪|走|费|累|跑|特地|折腾|麻烦|到我|起身|起立|过来|站起|绕|离开|弯|抬|迈|管你|顾虑|"
        "考虑)"
    ),

    # Speaker and time. Use full-sentence guards before choosing a clause.
    "quote": pair(
        "[“”「」『』‘’《》]|\\\"",
        "quoting|hypothetically|hypothesis|speak for|repeat after|read aloud"
    ),
    "quoted": (
        r"留言|[‘]|(?:^|[ ,])'[^']+'|\b(?:told|heard someone|she said|he said|someone|they said|was shouting|"
        "somebody)\\b|^(?:他说|她说|有人说|[“\"「『])|\\b(?:he|she|they|somebody|someone|the [a-z]+|my [a-z]+) (?:just |"
        r"had |once )?(?:said|told|says|asked|yelled|called|shouted|wants|wanted|suggested)\b|转述|复述|说过|录音|转告|"
        "台词|听到|听见|听人说|念叨|嘱咐|说想|[人友母兄弟娘父姐妹伙客爸妈叔林王李张]说|跟.{0,3}说|传话|提到|据说|在问|发消息|告诉我|平时.{0,8}说|载入画面|"
        r"loading screen|the tip|(?:他|她|某人|有人|人家|别人).{0,4}(?:说|让|要|问|喊|讲|叫)|(?:上|里)写|\b(?:quote|quoting|"
        r"recording|sign says|overheard)\b"
    ),
    "report": pair(
        "(?:他|她|人家|有人|别人|大家|谁|邻居|老[王李张]|同伴|朋友|[爸妈哥姐弟妹叔姨爷奶]|老板|那人|小[明林张王李陈]|店[家主员]|船[夫长]|门卫|孩子|客人|身后|旁边|外面|"
        "那边|对面|那位|路人|客[人商]|[某谁])(?:们|在.{1,6}|刚才|之前|刚刚|刚|好像|总|曾经|还|也|又|是|就|昨晚|曾|当时|以前|对我|跟我|跟你|对你|一直|那会儿|不是|"
        "正|在|老|常|会|想|都|来|正在|说是|常常){0,4}(?:说|喊|让|叫|问|嘀咕|嚷|念|讲|想要|选|要拿|要借|要去|要我|告诉|交代|建议|嘱咐|打算|拜托|吩咐|请求|提到|声称|"
        "求|挑|看上)|[说讲喊问叫提写念读看见聊]过|听(?:人|谁|他|她|别人|小.{1}|到|见|说)|(?:上|纸|牌|信|书|条|幕|签)(?:在|是|还|都|也)?(?:写|说|印|贴|标|"
        "念|讲|喊|提)|转述|复述|学.{0,4}说|台词|转告|引用|录音|字幕|有人|传闻|听来的|说的是|据说|在说|你刚.{0,3}说|你说要|我(?:刚|以前|上次|那时|之前|"
        "也曾).{0,6}(?:说|讲|问|喊|提|叫)|(?:有人|那位|那个人).{0,8}(?:说|喊|问|叫|想|要|打算)|(?:念|喊|叫|问|嚷|嘀咕|说)[的着了]?[句道]|让你帮我转|"
        "转达|别人让",
        "said|says?|saying|told|tells|asked|asks|yell(?:ed|ing|s)|shout(?:ed|s|ing)|heard|overheard|"
        "read(?:s|ing)?|wrote|written|quoted?|quoting|mentioned|mentions?|called out|was asking|ordered|"
        "suggested|wanted|repeated|muttered|mumbled|whispered|talked|talking about|insisted|announced|"
        "recording|retelling|retell|reminded|in the story|was told|requested|reported|(?:she|he|they|"
        "someone|somebody|my friend|my brother|my sister|my dad|my mom|a guy|that guy|a kid|a boy|the man|"
        "the woman|the girl|the kid|the innkeeper|the captain) (?:want|need|would|call|holler|think|prefer|"
        "choose|pick|went|ask|like|thinks|went|kept|seem|wants|wishes|wished|wants me|needs|wanted|will|"
        "took|picked|chose|tells|is|was|wants you|had|has|could|might|would like|prefer)(?:s|ed|ing)?|"
        "what you said|that line|i was just|according to|remember (?:when|how)|a quote|instructions? (?:on|"
        "from|in)|(?:sign|note|letter|message|script|book|text|board|poster|diary|song|story|paper|"
        "recording) (?:on|in|by|said|goes|says|reads|was|about|is|told)|told me to"
    ),
    "memory": pair(
        "昨天|昨[晚天日]|前天|以前|从前|从小|过去(?!走|取|拿|递|一下|那边)|曾经|那时|那年|那天|那会|那阵|小时候|小时[候侯]?我|我小时|儿时|童年|年少|记得|记不记得|记忆|"
        "想起|回想|印象|仿佛|好像在哪|梦里|梦[到见]|忘了|忘不了|上[次周回个月学]|前[年些几阵]|当年|当时|去年|曾[用经有拿去挑选想]|之前|原来|往年|有一年|有一回|有一次|"
        "头一[回次]|第一次|那件事|[见遇用带点拿借挑选看住坐撑掉收走穿去烤捡吃买试路丢弄换见捡选借]过|那时候|旧日|总是|经常|常常|那阵子|头一天|念小学|小学时|上学时|中学|幼儿园|来过|原本|"
        "当初|刚才|刚刚|方才|记起来|还记|还想得起|老家|在学校|读书|回忆|曾有|往事|原先|很久|前一阵|之前的|年[纪轻]",
        "yesterday|earlier|remember(?:ed|ing)?|reminds?|reminded|brings? back|back then|back when|back home|"
        "used to|in college|in school|years since|one time|last spring|first time|that time|"
        "i actually owned|owned a|got lost|at school|growing up|as a (?:child|kid|boy|girl)|when (?:we|i|"
        "you|he|she) (?:were|was|used|had|lived|grew|came|went|first|met)|last (?:night|year|time|summer|"
        "winter|week|month|spring|fall|visit|trip|rain|storm)|(?:a|years?|weeks?|days?|months?|long) ago|"
        "in those days|(?:other|that) (?:day|night|time|year|summer|winter|morning|afternoon|evening)|once|"
        "previously|back in|before we met|old days|childhood|memories|memory|reminds me of|still (?:see|"
        "picture|recall|remember)|(?:i|we|you) (?:had|always|used|were|was|took|lost|chose|picked|saw|found|"
        "gave|bought|kept|left|borrowed|owned|dropped|carried|lit|lent|walked|ran|went|could still|decided|"
        "passed|did|held|broke|met|wanted|thought|forgot|lived|spent|first)|had one|(?:saw|had|owned|bought|"
        "lost|borrowed|picked|looked|looked like|kept|carried|held|chose|walked|wore|stood|lent|gave|went|"
        "belonged|reminds|took|left) (?:my|me|one|a|the|that|these|those|this|her|his|your|it)|(?:was|"
        "were) (?:my|a|the|his|hers|her|your|ours|mine|standing|using|with)|back at|recall|dream(?:ed|t)?|"
        "nostalgic|i've seen|have seen|years? back|a while back"
    ),
    "observer": pair(
        "(?:他|她|它|他们|她们|那人|别人|有人|大叔|孩子|同伴|店主|朋友|客人|老板|隔壁|(?<![帮替给让为带叫递送陪领问把])我)(?:已经|刚刚|一直|在那|正在|准备|又在|打算|"
        "好像|好像在|打算去|正要|在|正|老是|每天|要去|想去|刚才)?(?:去门|走到|走向|走在|往门|去找|出门|出去了|生火|点火|点着|点燃|烧火|拿了|借了|选了|带走|挑了|喜欢|选的)|"
        "(?:看到|听说|听到|看见|看着|记得|梦到|目睹|刚看|好像|拍到).{0,12}(?:门|火|拿|递|走|去)|我(?:可以|能不能|能|可不可以|应该|想自己|是不是要|"
        "让谁).{0,6}(?:门|生火|点火|出门|出去)|(?:你|您)(?:是不是|会不会|有没有|昨天|之前|已经|刚才|怎么|平时|总是).{0,12}(?:火|门|走|出)|(?:台词|例句|"
        "假设|演习|演示|提示语|日志|任务描述|念一遍|翻译|扮演|照着念|说一句|演一遍|重述|重复一遍|听写|开玩笑说|写着|写的是)",
        "(?:i|we|he|she|they|you|someone|the (?:man|woman|guard|player)|my friend) (?:just |once |already |"
        "always |was |were |will |might |had )?(?:saw|watched|noticed|watching|spotted|dreamed|sounded|"
        "seemed|imagined|remembered|walked|headed|left for|lit|picked|took|chose|carried|used to|sent)|"
        "(?:he|she|they|someone|your friend|my friend|the (?:man|woman|guard|kid|girl|boy)) (?:is |was |"
        "were |has |have |had |just |will |can |should |could |would |always |usually )?(?:go|walk|head|"
        "light|start|make|fetch|bring|prefer|pick|carry|choose|like|want|take|grab|need|tell|ask|stand)(?:s|"
        "ing|ed)?|(?:can|may|could|should|would|did|shall|will) i (?:go|light|walk|head|leave|start|set|"
        "make|step)|translate|rehearse|repeat (?:this|the|after|what)|in the (?:example|script|tutorial)|"
        "example (?:sentence|text)|roleplay|pretending|just kidding"
    ),
    "speaker_guard": pair(
        "(?:我(?:不能|不想|不希望|不同意|不许|没打算|不打算|不让|不需要)|不愿意|不可(?!以吗)|没同意|拒绝|未经同意)|(?:哎|喂)?(?:你|您)?(?:先)?(?:问问我|问我|"
        "等我同意|等我确认|等我说|跟我确认|等我开口)|(?:去|到|走|跑|靠近|走到).{0,6}(?:门|出口|外面|外头).{0,6}(?:会(?!儿)|要|有多|危险|难|干什么|干嘛|干吗|"
        "要多|要几|有什么|是不是)|(?:他说|她说|说去|说要|说想|说是|叫你|让你|打算|决定|想要|说过|已经|计划|好像|刚才).{0,4}(?:点火|生火|走到|去门|到门|出门)|(?:他|"
        "她|它|小狗|小猫|别人|有人)(?:会|得|在|打算|决定|想|能|要|去|可以)?(?:走|去|拿|递|挑|带|借|点|生|叼|喜欢)|(?:门|炉|火|柴).{0,8}(?:是什么|何时|"
        "危险|干嘛|为什么|怎么了|怎么回事|有点|[要有]多远)|我(?:可以|能不能|能|应该|打算|想)自己|我(?:的|自己).{1,6}也是|(?:伞|雨具)(?:能|可以|会)(?:用|打开|"
        "漏|撑)|会修",
        "^(?:do|did|have|had|are|were|why would) you(?! mind)|(?:i|we) (?:can|could|might|may|will|often|"
        "usually|always|won't|would not) (?:go|bring|carry|head|walk|light|take|leave|start|make|"
        "use(?! some))|(?:(?:that|this|the) (?:woman|man|girl|boy|friend|cat|dog|guard) (?:will |can |is |"
        "wants to )?(?:bring|grab|fetch|walk|take|go)|(?:he|she|they|we|somebody|[a-z]+(?: (?:woman|man|"
        "girl|boy|friend|brother|sister|mother|father))?) (?:(?:already|usually|often|always|sometimes|will|"
        "may|might|could|can|would|is|was) ){0,2}(?:wants|likes|prefers|chooses|wears|holds|owns|brought|"
        "liked|preferred|loves|has|plans to|told|orders))|there's light|light (?:comes?|coming|shines?)|"
        "it (?:is|would be) (?:unwise|dangerous|unsafe|hard|impossible)|the plan|is it|(?:watch|saw|"
        "see) (?:him|her|them)|no one should|nobody should|refuse to|(?:don't|didn't|"
        "do not) (?:actually )?want you to|i would rather you|i repeat|under any circumstances|thanks for|"
        "thank you for"
    ),
    "conditional": pair(
        "假[如设使]|如果|要是|万一|倘若|等(?:到|我|咱|他|她|雨|天|下|你|会|一会|风|有)|以后再|再说[吧。]|一会儿?再|前提|除非|比如|模拟|明天再|待会|稍后|想象|真要是|"
        "将来|下次|改天",
        "if|unless|once you|after (?:we|you|it|the rain)|provided|suppose|assuming|say we|imagine|"
        "hypothetical(?:ly)?|would have|might|could have|what if|(?:when|whenever) (?:you|i|we|the|it)|"
        "tomorrow|next time|later on|maybe later|in case|as soon as"
    ),
    "guarded": pair(
        "(?:如果|若是|假如|假使|假设|要是|万一|倘若|除非|一旦|只要(?![别不])|假如说|前提是|比方说|比如说|想象|打个比方|假装)(?!可以|能不能|有空|你?方便|你有空|你不介意|"
        "不麻烦|不费事|两把都能用|图|你愿意|都行)|(?:等(?:到|着|下雨|雨|天|我|你|他|她|它|咱们|门|铃|有|风|那|一会儿?再)|接到|听到|看到).{0,14}(?:再|才|就|"
        "之后|以后|的话|[，,])|到时候|在.{1,8}(?:之前|以后|之后)|(?:以后|待会|明天|回头|过会|稍后|等会)再(?:给我|请你|让你|帮我|送|拿|带|去|点|生|走)",
        "(?<!even )if(?! (?:possible|you can(?:[,.?!]|$)|you (?:don't mind|have time|get a chance)|"
        "it's (?:ok|okay|alright|available|going spare)|that's|you please|convenient|both|either|"
        "you heard me))|unless|once (?!again)|after (?:we|you|it|the|that|i|she|he)|whenever(?! you can)|"
        "before (?:you|we|they|she|he)(?! go[.!?]?$)|until|when(?! you (?:get a (?:sec|chance|moment)|can|"
        "have time))|in case|as soon as|provided|assuming|hypothetical|imagine|suppose|pretend|would have|"
        "could have|next time|maybe later|later on|in (?:a |two |three |five |[0-9]+ )(?:minute|second|"
        "hour)s?"
    ),
    "time_shift": pair(
        "现在(?:我|你|就|先)|[这今]次|这回|改[成拿选要]|再给我|我(?:改|重新|说错)|口误|讲错|看错|说反|嘴瓢|打错|改口|重新[选挑]|我要的是|我指的是|才对|别听|不对|"
        "刚才.{0,5}(?:错|改|不要|不算|算了)|换成|当.{0,6}没[说讲]",
        "i mean|meant|i misspoke|i meant to|i got it wrong|typo|no wait|on second thought|this time|"
        "actually i|but now|now i (?:need|want|prefer|choose|pick)|right now|please instead|instead|rather|"
        "i'd (?:sooner|like|rather)|i'll (?:take|have|go|pick)|swap|switch|make that|change it|mixed up|"
        "changed my mind|mistake|after all"
    ),

    # Corrections and competing choices. Recheck an exclusion against live geometry.
    "cut": (
        r"[,，。！？!?;；…—.]+|\b(?:but(?!\s+(?:the |that )?(?:one\b|red\b|blue\b))|then|and (?:now |"
        r"instead )?(?=(?:get|give|pass|hand|bring|take|go|walk|light|fetch|grab|i'll|i want)\b))\b|(?:不过|但是|"
        "然后|可是)|(?=重新选|改拿|换成|改成|改要|还是拿|我选|我就要|我现在|我想要|还是选|就选|我要的是)"
    ),
    "repair": pair(
        "选错|讲错|说错|没说清|想错|搞错|打错|写错|看错|记错|挑错|嘴[快瓢滑]|口误|弄反|反了|改口|说反|看岔|算了|换|改[成用拿选变挑要借主]|不对|等一下|等等|等会|先等|且慢|慢着|"
        "说的是|我的意思|我指|指的是|是说|要的是|想的是|想要的是|重新[选挑拿]|重来|才对|才是|不是|算[啦咯]|最终|最后|又想|倒不如|不如|想了想|纠正|还是选|还是拿|还是要|我选|我要|"
        "更想|偏要|反悔|决定|原本|改[了下]|讲反|之前那句|更正|实[际在]上|别听|听错|其实|当我没|重新来|哎不|呃不|啊不|不不",
        "actually|oops|wait|nope|no no|no wait|hold on|hang on|scratch|instead|rather|i meant|what i meant|"
        "i mean|meant to|misspoke|slip of|sorry|typo|wrong|mistake|error|messed up|my bad|second thought|"
        "on reflection|you know what|thinking about it|mind|i changed|switch|swap|i change|change (?:it|"
        "that|my)|make (?:it|that)|correct(?:ion)?|take that back|after all|cancel that|i prefer|i choose|"
        "i'll go|i'll take|i want|give me|i pick|i'm taking|i've decided|was the one|i had in mind|go with|"
        "settled on|better|this time|right now|now (?:i|we)|not what i|didn't mean|i'd like|meant was|"
        "now that|forget|never mind|nah"
    ),
    "correction": (
        "说错|错了|有误|口误|嘴[快瓢滑]|等会|算了|看错|搞错|换|改成|还[是选]|不对|弄反|重[来选新]|改口|不不|我说的是|我是说|我的意思|要的是|才是|才对|现在|这次|"
        r"刚才.{0,4}(?:算|不)|\b(?:oops|mistake|mistaken|wrong|sorry|instead|scratch|mis\w+|meant|correction|"
        "i mean|i'd rather|i changed|changed my mind|make that|wait|rather|actually|swap|switch|typo|"
        r"this time|after all|now i|no i|second thought|other one)\b"
    ),
    "later_choice": pair(
        "改[拿成要用选主挑口了]|换[为个把成拿一选下]|(?:就|最|又|来|后|再|还是|我|另|重新|想|现在|这次)[拿选要挑借用]|(?:拿|给|递|取|帮|带|借).{0,8}(?:我|来|"
        "上)|我要|我想|我的意思|才[是对]|是说|不对|就.{0,8}[吧啦了]|(?:说错|口误|嘴瓢|打错|写错|看错|错了|改口)|你[拿递带取]|更想|改.{0,5}的|我用|换|"
        "还是.{0,6}(?:的|吧)|说反",
        "actually|i mean|meant|typo|hold on|wrong|my bad|switch|swap|instead|i'll|i'd|i (?:choose|want|need|"
        "pick|prefer|will)|can i|can you|could i|could you|let's|give|pass|bring|fetch|hand|grab|take|toss|"
        "pick|please|thanks|mind (?:lending|bringing|handing|getting)|what i|i'm (?:after|taking|going)|"
        "make (?:it|that)|rather|got it wrong|mistake|correction|go with|after all|this time|now|the other"
    ),
    "neg_ref": pair(
        "(?:不[要是选拿挑用想借带喜去]|不要给我|留[给下着]|别[拿给带选递碰用取]|(?<!行)不行[啊呀啦]|(?<!好)不好[啊呀啦]|放[回下着那]|给别人|别人的|让给|不(?:太)?喜欢|"
        "不合适|排除|除了|留在|归[别他她你]|用不惯|避开|剩下|差点意思|不适合|搁原地|免了|就不要|没法用|给(?:我[爸妈哥姐妹弟]|他|她|你自己))",
        "leave|except|anything but|not|isn't|don't|do not|keep|save(?! (?:you|your|me|my))|reserve|exclude|"
        "skip|for (?:him|her|them|my (?:brother|friend|sister|dad|mother|mum|mom|father)|yourself)|"
        "stay(?:s)?|avoid|belongs|to (?:my friend|you instead|someone else|somebody else)|wrong (?:one|"
        "side)|alone|won't|can't|neither|never|not yours|pass on|without (?:the|this|that)|rule out"
    ),
    "other": pair(
        "另(?:外)?(?:的|一|那|这|个|把)|另外|剩(?:余|下)|其余|别的|反过来|换一把|换一个|换个|换把|另一|另外那|另一边|除外|剩的|非.{1,4}的那把",
        "other|another|remaining|whichever (?:isn't|is not)|anything (?:but|except)|all but|one (?:that's|"
        "that is) (?:not|left over)|whichever (?:one )?(?:isn't|is not)|opposite|either except"
    ),
    "only_except": pair(
        "除了|以外|排除|除去|只要(?:不是|别|不)|哪.{0,2}都行.{0,6}别|只拿[一把个]?不",
        "anything (?:but|except)|any (?:one |of .{0,6} )?(?:but|except)|except for|anything other than|"
        "whichever (?:one )?(?:isn't|is not)|one (?:that |which )?(?:isn't|is not)|one that's not|"
        "as long as (?:it|you|that) (?:isn't|don't)|everything except"
    ),
    "unclear": pair(
        "都[可行好要想喜不错一]|两[个把件].{0,3}(?:都|一起|随便)|随[你意便]|哪个|哪[一个把边种]|怎么办|还没想|还没选|没想|搞不清|不[知确清晓]|没定|拿不定|挑不出|看不清|"
        "看你|决定不了|选不[出好]|分不清|看不见|我指|指的|就它|就那|换[个一]|都一样|别的|那[个把件只一边种头]|这[个把件只一边种头]|亮[的点]|新[的一点]|大[的一点些]|"
        "[轻厚宽窄小耐结实高贵好矮长短防修坏干净潮湿结牢漂亮便宜破重旧][点的些]|合适|合身|结实|好看|顺眼|最大的|最小的|刚才那个|那个|这边|那边|看不|不记得|说不[准清]|你决定|你选|拿把|"
        "一把|[指说讲]的|那[种只一个]|都可以",
        "one|ones|both|either|any|whichever|pick|choose|your call|up to you|you decide|no preference|"
        "whatever|it's that|that|this|those|these|it|i meant|can't decide|smaller|larger|lighter|bigger|"
        "better|oldest|newest|newer|dry|drier|lightest|longest|warmer|wide|clean|pretty|umbrella|umbrellas|"
        "thing|pointing|undecided|not sure|dunno|don't know|depends|doesn't matter|hard to choose|no idea"
    ),
    "debate": pair(
        "到底|哪.{0,2}更|拿不定|挑不[出好]|选不[出好]|都要|都想要|都给我|一起带|还是.{0,8}(?:[呢吗嘛？?]|好[啊呀吧嘛呢]?$)|或者|犹豫|纠结|都想拿|我还没|"
        "你觉得.{0,8}好|不知道.{0,3}(?:选|要|挑)|没(?:决定|拿定|想好)|哪个更好|选哪[个把].{0,5}好|两难",
        "or|either|both|torn|undecided|can't choose|can't pick|can't decide|can't make up|not sure|"
        "haven't decided|which would|which should|what if|maybe|between|how to choose|you decide|you choose|"
        "hard to choose|whichever (?:looks|is better)|toss up|toss-up"
    ),
    "deixis": (
        r"那[把只个件边头一块种]|这[把只个件边头一块种]|就它|指[着的]|我.{0,4}指|\b(?:this|that|it|one|those|these|there|other|pointing|"
        r"pointed)\b"
    ),
    "different_copy": pair(
        "(?:另外|另外的|别的|其他的|另)(?:一|那|这)?(?:把|个|只|件).{0,6}(?:伞|的)|别的一把",
        "(?:the other|another|a different) [a-z]+ (?:one|umbrella|parasol)|another one just like"
    ),

    # Positive requests and unsupported verbs. A noun alone cannot license an idle task.
    "request": pair(
        "给我|给咱|帮[帮个我忙]|请|劳[烦驾]|麻烦|替[我咱]|递|借我|借来|借[一把个]|想借|我借|取[那来一]|交给|挑|拿|就选|我[来想要选用带就]|我打算|想要|还想|这次|现在|这回|"
        "把.{0,10}(?:带[来上过]|给|送|拿|递|借)|我就[要用]|我要|换成|改成|给[我咱]|就[那这它用]|选|归我|就[要好行]|来[个把一]|可以[给借带]|能不能|能帮|过来|行吗|"
        "行不|好不|给一下|就它|就是.{0,6}那把|要.{0,6}那把|那把[吧哈呀]|带上|给[我下]|你去|你来|就.{0,5}吧|[借递拿带挑选用]一",
        "give|pass|hand|lend|let me|can (?:i|we|you)|will (?:i|we|you)|could (?:i|we|you)|would (?:you|we)|"
        "do you mind|mind (?:if|bringing|fetching|grabbing|passing|giving|picking|getting|handing|lending|"
        "letting)|gimme|toss|pick|snag|need|bring|choose|fetch|take|want|selected|borrow|select|i'll|i will|"
        "i prefer|i'd like|i'd rather|i'm going with|i'm after|i'm taking|i'm choosing|i am going with|(?:i|"
        "we) would like|mine please|for me|please|thanks|lets? go with|let's|let us|go for|go with|i mean|"
        "i meant|instead|swap|switch|make (?:it|that)|change (?:it|that)|grab|get|use|give me|i choose|"
        "i like|i'd go|i think i'll|send|i call|throw|i pick|i'll have"
    ),
    "item_order": pair(
        "(?:给|递|借|拿|选|取|挑|送|传|丢|带)(?:一?[把个件]|一下|到|过来|我|给我|来|下|走|那|这|离|你|您)|把.{1,10}(?:递|拿|给|带|交|送|借|传|取|丢|挑|"
        "选)|(?:我想|我要|想要|我就|帮我|给我|替我|我用|我选|劳驾|麻烦|帮忙|能不能帮|帮我挑|帮我选|请你|借我|我要借)|^(?:来|给|递|借|拿|选|取|挑|送|传|带|请拿|请给|"
        "请借|请递)|(?:给我|借我|拿来|递来|我要了|给一下|归我|选它|来一把|拿一下|要一把|我想要)(?:吧|呀|哈|嘛|啊|了|吗)?[。!！?？ ]*$",
        "(?:bring|pass|give|toss|hand|send|throw|lend|fetch|get|grab|offer|find|save|pick|choose|"
        "carry) (?:me|us|one|an?|the|that|this|whichever|whatever|any)|^(?:bring|pass|give|toss|hand|send|"
        "lend|fetch|get|grab|pick|choose|carry)|(?:i|we) (?:need|want|would like)|i'd like|i'll (?:take|"
        "have|borrow|use|go with)|(?:could|can|may|might) i (?:get|use|take|have|borrow)|(?:can|could|would|"
        "will) you (?:please )?(?:get|bring|pass|give|toss|hand|send|lend|fetch|grab|pick|choose|carry)|"
        "gimme|for me|please$"
    ),
    "direct_task": pair(
        "^(?:啊|哦|哎|诶|那|咱们?|我们|梅姐?|小梅|你|您|请|好|现在|还是|先|再|要不|就|也|快|赶快|赶紧|赶忙|立刻|马上|一起|直接|过来|顺便|来|麻烦|劳驾|帮我|替我|给我|"
        "把|把那|去){0,8}(?:走|去|带|陪|领|送|跟|跑|往|向|到|上|守|站|看|帮|咱|我们|出|离开|前往|挪|烧|生|弄|整|拢|加|升|添|点|引|燃|把|开|来|暖|烤|取暖)|"
        "(?:快生火|赶紧给|先给|请|劳驾|我想让你|麻烦你?|帮我|替我|陪我|带我|领我|给我|能帮|帮忙|能不能|能把|你来|你给|你帮|咱俩|咱们|咱先|要不先)|(?:门|炉|火|"
        "柴).{0,10}(?:呗|可以吗|好吗|好不|行不|行吗|一下|你来|你去|你给|你帮)",
        "^(?:(?:hey|mei|well|now|actually|please|instead|just|go|let's|let us|we should|quick|then|and|"
        "first|also|maybe|better|come|you|kindly|go ahead and) ){0,6}(?:head|step|lead|guide|escort|walk|"
        "follow|run|go|leave|move|hurry|come|bring|show|join|take|meet|stand|wait|approach|guard|check|pop|"
        "slip|sneak|exit|light|relight|kindle|rekindle|turn on|stoke|start|make|build|prepare|ignite|"
        "fire up|spark|heat|warm|tend|get|set up|put)|would you|could you|will you|can you|can we|could we|"
        "let's|let us|why don't (?:we|you)|how about|give me a hand|help me|any chance you could|"
        "i'd rather you|would you mind|you could|lend (?:us|me) a hand|please|would ya|will ya|if you can|"
        "i'd like (?:you|to)|mind (?:getting|lighting|going|taking|bringing|walking|starting|making|"
        "building)|(?:lead|show|take|guide|escort|walk) (?:me|us)|i (?:need|want) you to"
    ),
    "new_task": pair(
        "带我|送我|领我|陪我|陪咱|跟我|咱[俩们]|我们先|前往|去[一下门屋]|帮.{0,6}(?:点|生|烧)|点火|点[个下燃]|生[上个一堆火]|火.{0,6}点|烧[起个]|[走去]到|帮忙|"
        "你[先去]|先[点带拿取帮]|给我|递[一给]|拿[一过]",
        "let's|let us|please|instead|first|bring me|i'd|can you|will you|can we|could we|could you|"
        "would you|help me|show me|walk me|take me|guide me|lead me|come with|how about|mind (?:getting|"
        "bringing|lighting|walking)|get me|head (?:over|on|to|out)|go (?:stand|out|to|over)|light (?:a|the|"
        "that)|let me"
    ),
    "exit": pair(
        "出[去来门屋]|离开(?:这|小|房|屋|木|此|这[里儿]|室|家|吧)|屋外|外[头面边]|到外|往外|出这|走出|领.{0,4}出|带.{0,4}出|送.{0,4}出|这儿出去|[门出]口|"
        "门(?:[边旁那前外跟]|那里|那儿|的方向|这[里儿]|那[里儿])|门[那这][边头]|[到去往看守站走]门|出路|屋[子]?外|咱们?走(?:了|吧)|这就走|开路|咱们?撤|带路",
        "out(?:side)? (?:of (?:here|the |this |that |our )|with me|for (?:a|some)|together|now|please|first|"
        "a bit)|outside|(?:head|go|get|let's get|make it|walk|lead|step|move|come|show|guide|escort|take|"
        "bring|let|sneak|pop|run|follow|help|see|join|slip|check|peek|hurry|help) (?:us |me |you |on |"
        "right |straight |back |over |a bit |our way |your way |further |just |quickly |to go |"
        "to get )?(?:on )?out|way out|way to (?:the )?(?:door|exit)|(?:let's|can we|we should|help me|"
        "time to|want to|need to|i'd like to) (?:go|leave|head off|get going|exit)(?: now| here| this| the|"
        " together|$)|head for (?:the )?exit|walk me (?:home|there)|fresh air"
    ),
    "exit_request": pair(
        "(?:带|陪|领|送|拉|跟|指引)(?:着|下)?(?:我|咱|我俩|我们|大家).{0,5}(?:出去|离开|出屋|出这个|走出|出门|外[面边头]|屋外|离开|门|室外|外走)|(?:请|先|"
        "一起|去|快|咱[们俩]?|我们|带路|走吧|帮我|你|趁早|赶紧|就)(?:从这|一起|先|走|往|带路|去|这就|陪我|向|到|出去|朝|想)?(?:出去|外[面边头]|出门|出屋|离开|屋外|"
        "到外|透透气|走吧|室外)|(?:去|到|走|跑|移|站|守|前往|带我去|领我去|往|挪|看下|看看|等我|陪我|迎我).{0,5}(?:门[前口边外旁那里儿]?|出口)|(?:出去|出门|出屋|"
        "离开这[里儿]|走出|到外|离开).{0,4}(?:吧|一趟|瞧瞧|透透气|待会|好吗|一下)|^出去$|咱们?走吧",
        "(?:head|step|lead|walk|escort|guide|go|bring|follow|move|hurry|run|join|come|meet|stand|wait|guard|"
        "approach|visit|point|slip|pop|sneak|leave|watch|look|exit|take|show|check|let|"
        "help) (?:[a-z']+ ){0,5}(?:exit|doorway|door|entrance|gate|threshold)|(?:head|step|lead|escort|walk|"
        "go|guide|bring|take|follow|come|get|see|join|let|run|show|slip|pop|sneak|move|came|went|coming|"
        "walking|stepping) (?:me |us |with me |on |right |straight |back |over |come |you |all |the way |"
        "on our way |my way |to get |everyone |together ){0,3}(?:outside|out(?! of (?:the two|these|those|a|"
        "all)))(?! to (?:eat|buy))|(?:let's|let us|can we|we should|i'd like to|time to) (?:leave|head off|"
        "get going|exit|go(?=[.,!? ]*$))|^outside|fresh air|way out (?:of here|please)|(?:you|meet|"
        "waiting) by the (?:door|exit)"
    ),
    "move": pair(
        "领|走|去|过来|跟|到|一[起块]|带|拉我|送我|跑|陪|出[去门]|指路|咱|守|站|引|跟着|撤|离开|向前|开路|往外|挪|等等我|看[一下看]|待在|过去|先到|动身",
        "walk|lead|show|escort|take|bring|guide|go|head|let|leave|exit|hurry|run|accompany|wait|move|stand|"
        "guard|come|step|meet|follow|see|join|point|check|get|make|approach|visit|pop|stay|out|start|reach|"
        "walk over|fresh air"
    ),
    "warm": pair(
        "火|柴|炉|炭|暖[和暖一]|取暖|烧[起上着]|烤[手火一下]|热[起乎]来|暖.{0,4}(?:房|屋|手|身|和|家)",
        "fire|flame|stove|logs?|wood|firewood|fireplace|kindling|hearth|campfire|heat|warmer|"
        "warm(?:ing)? up|warm (?:us|it|me|this|the)|something burning|embers?|coals?"
    ),
    "ignite": pair(
        "生[起个上堆把一了点燃着]?火|[燃点引升]火|[点生燃烧升添加弄整引架搭续旺拢]上|点|烧|烤|生个|生起|生一|取暖|暖[和暖]|热.{0,3}来|暖.{0,4}(?:房|屋|手|身)|"
        "把.{0,5}生|点燃|加[把些点]|生[起来堆]|着[起来]|弄[堆个一]|[添加续]柴|来[堆把个点]火|帮.{0,8}生|火.{0,4}生|弄[点个]火|来[点个]暖",
        "light(?:ing)?|lit|relight|rekindle|ignite|kindle|spark|stoke|start|set up|put on|make|build|"
        "light up|tend|get|kick|turn on|burn(?:ing)?|heat up|warm|heat|going|fired up|start(?:ed|ing)?|"
        "fire up|going again|warmer"
    ),
    "ignite_request": pair(
        "(?:(?<![要借来一点拿取带有])点|引燃|生|烧|升|架|开|弄|整|拢)(?:起|起个|一[下把堆个]|下|个|把|上|上个|堆|点|这|燃|那个|一下那|这个|着那堆)?(?:木柴|篝火|"
        "炉|火|柴|壁炉|营火|炭)|点[着上燃]|[引生烧升]上|烧[起来着]|生[起来]|引着|添柴|生个|[炉火柴].{0,7}(?:你[来给]?点|给点|点了|生上|点点|来点|升起|烧热|生好)|"
        "帮.{0,6}(?:取暖|暖和|暖下)|先.{0,3}取暖|来点热",
        "(?:light(?:ing)?|relight|rekindle|ignite|kindle|spark|stoke|start(?:ing)?|build|make|prepare|tend|"
        "turn on|set up) (?:[a-z']+ ){0,4}(?:logs?|wood|kindling|firewood|fire|flame|hearth|heater|"
        "fireplace|stove|campfire|burner|coals?)|get(?:ting)? (?:[a-z']+ ){0,6}(?:going|started|burning|lit|"
        "fired up|roaring|alight)|warm (?:things|us|me|the|this|it)|heat (?:this|the|it|up)|fire up|"
        "put (?:a|the) fire on"
    ),
    "unsupported": pair(
        "开.{0,3}门|门.{0,3}开|关.{0,3}门|门.{0,3}关|锁门|解锁|上锁|砸门|(?:去|请|你|帮我)敲门|踹门|灭火|熄火|灭了|浇灭|扑灭|把.{0,4}熄|修[理好]|灭掉|"
        "关掉",
        "open(?:ing)?|close (?:the|that|this|a|it|our)|shut|locked|unlock|lock|break|knock (?:on|at|the)|"
        "repair|fix|put out|extinguish|douse|turn (?:the .{1,12} )?off|snuff"
    ),
    "conflicting_verb": pair(
        "卖|买|修理|修一下|修.{1,3}伞|擦.{0,4}伞|扔掉|丢掉|丢弃|烧掉|染成|涂成|清洗|捡起来扔|数一数|数数|拆开|拆掉|放进|藏起来|还给|晾干|挂回|晾起来|收起来|收好|别碰|"
        "损坏|毁掉|打开|关上|放回",
        "sell|buy|paint|dye|destroy|discard|burn|hide|repair|fix|wash|clean|mend|put down|fold|unfold|hang|"
        "return|store|stow|pack|count|throw away|put away|lay down|put (?:it|them|"
        "the [a-z]+(?: umbrella)?) (?:down|back|away)|throw (?:it|them|the [a-z]+(?: umbrella)?) away"
    ),

    # Spatial evidence. The host owns availability, visibility, distance and route costs.
    "actor": pair(
        "(?:离|靠|跟|挨|贴|在|让|比|省|替|从|就|按|看|距|给|让)(?:着|近)?(?:你|小梅|同伴|她|他|它)|(?:你|小梅|同伴)(?:边上|旁|边|这|那|身|面|眼|手|脚|"
        "跟|右|左|那头|所在|自[己个]|附近|最近|伸|抬|弯|站|够|得|方便|好拿|不|省|少|最|一|两|几|拿|捡|取|递|顺|走|要走|跑|费|路|更|能|用|的|来拿|来说|就近)|"
        "那边离你|您(?:的|那|手|这|身|能)|你来|你现在|你只|你先",
        "you(?:'re|'d|'ll)?|your|yourself|mei|her|him|companion|yours"
    ),
    "actor_position": pair(
        "(?:离|靠|跟|挨|贴|在|距)(?:着|近)?(?:你|小梅|同伴|她|他|它)|你(?:旁|这边|那边|那头|身|面|眼|手|脚|跟|所在|自己|附近|最近|伸|抬|站|够得|够着|踮)|"
        "(?:对|让|省|替)你(?:来说|省|去|少|只|轻松|不|费|拿|好|一|顺)",
        "(?:by|from|beside|near|to|next to|at|on|close to) (?:you|mei|her|him)|your (?:side|end|feet|arm|"
        "hand|spot|boots?|shoes?|position|reach|elbow|place|part|nose)|you(?:'re| are) standing|where you|"
        "you (?:have to|can reach|could reach|need to|stand|sit|don't have to|won't have to)|yourself"
    ),
    "player": pair(
        "(?:离|跟|挨|靠|贴|让|在|从|看|省|免得|比|就|按|距|对|站)(?:着|近)?我|我(?:的(?:脚|手|旁|左|右|身|位置|方向|距离|腿|这|那|面|角度|力)|这|那|手|脚|"
        "身|旁|面|跟|眼|站|够|伸|抬|弯|捡|自[己个]|附近|得|这头|这里|现在|最|边|省|少|顺|好[拿接够]|就能|能[拿接够]|拿起来|取起来|接[起得]|取时|不用|不必|"
        "不[挪用动走]|无需|去拿|去取|来拿|来取|走|要走|来说|个人|更|几步|只要|只需|容易|不用)|给我省|方便我|我[一两几步]",
        "by me|near(?:est|er)? me|(?:near(?:est|er)?|close(?:st|r)?|next|closer|closest|nearest) to me|"
        "(?:beside|between|from|around|at|alongside|save|saves|helps|on|costs|sparing) me|my (?:side|end|"
        "hand|feet|foot|arm|legs|elbow|boots?|shoes?|spot|position|character|face|nose|reach|fingers|steps?|"
        "part|place|direction|shoulder|way|perspective|point of view|walk|effort)|myself|i (?:can|could|"
        "have to|need to|don't have to|won't have to|won't need to|would have to|am standing|stand|am|reach|"
        "walk|move|sit|need fewer|have less|barely|don't need to)|i'd (?:have|need|walk|reach|only)|"
        "where (?:i|i'm)|for me (?:to|personally)|for me$|on me|me (?:a|the|some|having|to|any|less|more|"
        "doing|from) (?:few|steps?|effort|walk|walking|move|moving|reach|work|trouble|legwork|steps)"
    ),
    "near": pair(
        "近|靠[着近]?[我你]|挨|贴[着你我身]|附近|旁|跟前|身[侧边旁]|眼前|脚[下边旁跟]|手[旁边头]|面前|[我你][这那][头边里儿]|[我你]边上|[我你]那把|[我你]这把|"
        "距离.{0,4}(?:短|小)|一步|咫尺|身前|在[我你]跟前",
        "near(?:by|est|er)?|close(?:st|r)?|beside|next to|right at|(?:right )?by (?:me|you|mei|her|him|my|"
        "your)|alongside|at (?:my|your)|touching (?:my|your)|least space between|(?:my|your|"
        r"mei\x27s) (?:side|end|feet|boots?|spot|elbow|hand|foot|shoulder|side|nose|fingers)|right here|"
        "shortest distance|within (?:arm's|arm|easy|easy arm's|an arm's|your arm's|my arm's) reach|"
        "next (?:to|by)|where (?:you|i'm|i am) (?:stand|are)|a step away|a step from"
    ),
    "far": pair(
        "远|更难|距离.{0,4}(?:长|大)|隔.{0,5}一截|最费|最多步|最难|不靠近|隔.{0,3}(?:很远|一段)|多走|更费|走得多",
        "far(?:ther|thest)?|further|furthest|distant|opposite end|harder|hardest|longer walk|longest walk|"
        "most (?:steps|effort|walking)|more of a walk|less close|longest distance|most distant|"
        "more (?:walking|steps)|other (?:side|end)|not (?:as )?(?:close|near|right next to)"
    ),
    "effort": pair(
        "顺[路手便]|[最省].{0,3}(?:劲|力|脚|步|功夫|工夫|路|事|距离|时间)|伸[伸个一下出只]?手|够[着得上到]|抬手|抬胳膊|省|少[走迈跑动费挪花]|[容易轻方便省好顺随就]手|"
        "举手|够得到|不用.{0,6}[挪跑走动起迈弯伸费站]|不(?:必|需|用|想|要|劳|能|让|得).{0,7}[挪跑走动起迈弯伸费站]|不费|没几步|别.{0,5}(?:费|累|折腾|跑|多走|"
        "来回)|走.{0,5}(?:步|少|路|短)|少.{0,4}步|省得|动[下一下]手|不[挪动]|不怎么|几步|几下|就能[拿取接]|方便|最[快短小少简便利易好轻顺]|容易|轻松|不累|就近|"
        "省心|好[够拿捡取递抓接]|[使费]劲|更[好容易简轻省]|[不没]麻烦|[抬弯伸]个|随手|不用挪|探身|一[伸抬抬迈跨步弯探]|动动|没那么|最不|路程|步数|能[摸够]到",
        "easier|easiest|easy|easily|handy|handier|handiest|effort|reach(?:ing|able)?|steps?|less|least|"
        "fewest|fewer|shortest|shorter|quickest|quicker|convenient|convenience|trouble|hassle|legwork|"
        "barely|minimum|easier to|stretch|walk (?:little|less)|without (?:getting|having|moving|going|"
        "taking|walking|leaving|budging)|don't (?:need|have) to|won't (?:need|have) to|without (?:you|me)|"
        "save(?:s)? (?:you|me|your|my)|spare (?:you|me)|grab (?:easily|quickly)|stand still|put (?:your|"
        "my) hand|at hand|on hand|arm's length|closest to hand|right there|a single step|simple(?:r|st)? to|"
        "at a stretch|lean(?:ing)? over|needn't|within reach|without (?:a|any)|little (?:movement|walking|"
        "effort)"
    ),
    "left": pair(
        "左(?:边|手|侧|头|面|方|端|首|起|半|[那的这数]+)|(?:偏|最|在|靠|往|从|拿|要|选)左|^左$",
        "left(?:most)?|lhs"
    ),
    "right": pair(
        "右(?:边|手|侧|头|面|方|端|首|起|半|[那的这数]+)|(?:偏|最|在|靠|往|从|拿|要|选)右|^右$",
        "(?:the|on|at|my|your|to|from) right|right (?:hand|one|side|umbrella)|rightmost|rhs|^right$"
    ),
    "landmark": pair(
        "第[三四五六七八九十0-9]|(?:伞|箱|门|炉|衣|灯|墙|桌|树|椅|包)(?:[左右旁]边|[前后]面|附近|隔壁|旁[的那]|旁[边的])|(?:离|靠近|"
        "挨着)(?![你我您她他它梅哪得]|小梅|近|远|不|那|这)[一-鿿]{1,5}(?:[最更]?[远近]|的那)|递给(?:他|她|他们|她们|别人|那人)|(?:给|让)(?:他|她|"
        "它)(?:拿|带|选|递)",
        "(?:third|fourth|fifth|last but one|[3-9](?:rd|th))|(?:next to|to the (?:left|right) of|"
        "on (?:the )?(?:left|right) of|by|closer to|closest to|beside|behind|in front of|from) (?:that|this|"
        "the|another|a|him|her|them|my friend|someone|other)|(?:give|hand|bring|send|pass|offer|take|"
        "lend) (?:her|him|them|the (?:girl|boy|man|woman))|to (?:him|her|them|someone else)"
    ),

    # Facts and mentions. A question or description may mention an item without requesting it.
    "question": pair(
        "谁|怎么|为什么|为何|什么|多少|何时|在哪|哪儿|是不是|谁的|[多几]久|几时|几点|问一下|会不会|啥|哪[个把边]|有没有|干吗|[吗呢]$|[?？]",
        "where|what|whose|why|which|who|when|how|did (?:i|you)|are (?:you|they|we|there)|is (?:he|that|this|"
        "the|it|there)|do you (?:think|know|remember|have|like)|would you say|can you tell|could you tell|"
        "wonder"
    ),
    "real_question": (
        "谁的|哪.{0,3}(?:好看|漂亮|好用|是谁|更好|值钱|耐用)|谁.{0,4}(?:挑|拿|买|送)|哪儿买|在哪[里儿]?|[有多]几把|多少钱|什么价|为啥|为什么|要不要|该(?:不该|"
        "选|拿)|可(?:不可|不可以看)|(?:what|which) (?:would|did|should|color|colour)|how (?:many|much)|where (?:is|"
        r"are|did|do)|who(?:se)?\b|why\b|is (?:the|that|this) |do you (?:know|think|remember|like)|"
        "are (?:the|either|both|you) |tell me|should (?:i|we) "
    ),
    "information_only": pair(
        "(?:你|您)(?:觉[得着]|知道|记不记得|还记得|认为|觉得呢|能告诉我|喜不喜欢|喜欢).{0,16}(?:吗|么|哪|[?？])|谁(?:的|拿|买|用|借)|会不会(?:坏|漏|下雨|"
        "丢)|[哪怎].{0,4}(?:买|来的|修|洗)|(?:好不|漂不漂|好看|好用|漂亮|值多少钱|值不值|有多重|防水|耐用|多贵|哪来的|坏了|漏水|漏雨|什么[颜材]|多少钱)(?:看|用|"
        "色|质|的|呀|啊)?(?:吗|么|不|呢|[?？])",
        "how (?:much|many|old|heavy|expensive|long)|who(?:se| owns| bought| made| carries| picked)|(?:do|"
        "did|would) you (?:like|want|pick|prefer|choose|recommend|think|know|remember|buy|own)|what (?:do|"
        "would|did) (?:you|i|they)|(?:does|did) (?:the|that|this|either)|(?:tell|talk to|remind) me about|"
        "what (?:colou?r|price|kind|material)|where (?:do|did|have|is|are|can i)|what(?:'s| is) (?:the|that|"
        "this)"
    ),
    "info": pair(
        "谁的|有几|在哪里|多少钱|什么颜色|哪种[好颜]|谁[拿借买]|怎么用|为啥|为什么|怎么回事|什么样|是谁|买的|谁送|看起来|像是|很好看|真好看|挺好看|挺漂亮|很漂亮|好漂亮|真漂亮|"
        "我喜欢|[?？]的",
        "whose|who|why|how (?:much|many|long|old)|what (?:color|colour|does|is|did)|where (?:are|is|did)|"
        "do you (?:like|know)|can you tell|which (?:one )?(?:is|was|looks)|is (?:that|the|this)|do i need|"
        "would you say|looks?|seems?|belongs?|tell me|i like|i love|pretty|beautiful"
    ),
    "description": pair(
        "(?:我|你|他|她|它|有人|大家|梅)(?:正|一直|都|已经)?(?:站在|坐在|躲在|放在|就在|走在|待在|待着|蹲在|藏在)|有点[远近]|太(?:近|远)了|(?:[还没刚不]|已经|"
        "还是|没有|看着|真|蛮|看上去|特别|太|更|很|好像|挺)(?:亮|暗|新|旧|贵|便宜|好看|丑|难看|漂亮|脏|干|湿|破|坏|重|沉|值钱|碍事|显眼)|(?:坏了|丢了|断了|碎了|"
        "漏水|漏雨|还没干|长得像|放哪|放在|是谁|是[你他她]的)",
        "(?:i'm|i am|you're|we're|he's|she's|they're|i was|he was|she was) (?:just |still |"
        "already )?(?:standing|sitting|waiting|walking|crouching|hiding|looking|staying)|(?:is|isn't|was|"
        "wasn't|looks?|seems?|feels?|it's|that's|one's|umbrella's|are|were) (?:(?:too|still|already|so|"
        "quite|very|a bit|really|all|pretty|just|rather|kind of|not) ){0,3}(?:far|close|near|ugly|lovely|"
        "cute|bright|dark|pretty|shiny|broken|open|heavy|cheap|expensive|beautiful|dirty|clean|mine|yours|"
        "hers|his|theirs|ours|lost|wet|a mess|dry|damaged|out of reach|missing|gone|torn|leaking|over there|"
        "tiny|huge|smaller|larger|big|small)|i was wondering|do you see|i can see|i see|i'm looking at|"
        "i'm facing|you can see"
    ),
    "not_selection": pair(
        "(?:[他她它]|隔壁|别人|小狗|小猫|孩子).{0,5}(?:拿着|叼|递|拿走|拿了|选了|带着)|(?:最喜欢|的颜色是|喜欢|爱穿|是.{1,6}的[。！?？]?$|上有|有[一个只]洞|"
        "帮忙[修擦]|修[一下理]|修修|修好|擦一|好远|这么近|太近|住在|站在|往.{1,4}看|墙上|写的|看到了)|第[三四五六七八九十0-9]|(?:我和你|你和我)|(?:之间|"
        "中间)[的那]|指过|指着的|我指的",
        "(?:my |the )?(?:favou?rite|colou?r is|colou?r of|colou?r (?:of|is))|(?:there is|there's|there are|"
        "he has|she has|mine is|i own|(?<!can )(?<!could )(?<!may )i have|i already have|i like|"
        "i prefer (?:the )?[a-z]+ (?:cars|skies)|i live|i almost|no one left|i just|i wish|why would)|has a|"
        "was a|is no good|is (?:mine|his|hers|my(?! pick| choice)|your|their)|has been|rhymes|doesn't|"
        "does not|(?:am|are) looking|(?:i|you) pointed|i showed|(?:for|to|bring|give|lend) everyone|wears|"
        "likes"
    ),
    "hello": pair(
        "你好|嗨|好久不见|哈[哈喽啰罗]|早安|早上好|下午好|日安|晚上好|[你还最近]好吗|最近[可好怎]|吃了没|在吗|在不在|问好|哟|嘿|见到你|早啊|好久没[见碰]|[您你]好",
        "hi|hiya|hello|hey+|howdy|hi there|morning|good (?:morning|evening|afternoon|day)|greetings|"
        "long time|how (?:are|do|have) you|how's (?:life|everything|it|your)|what's up|sup|nice to see|"
        "good to see|yo|been a while|there you are"
    ),
    "weather": pair(
        "天气|雨(?:啥|势|什么|怎|天|还|会|得|要|停|下|能|到|几|多|大|小|越|快|看|有)|下[着大]?雨|[停有落淋阵暴风大]雨|天公|雨[小大]|晴|预报|放晴|阴天|天[气色会能]",
        "weather|rain(?:y|ing|s|fall)?|storm|forecast|downpour|clear up|sunny|sunshine|raining|pouring|"
        "shower|clouds|dry up|let up|blow over|drizzle"
    ),
    "breakfast": pair(
        "早(?:餐|饭|点|上吃|上那顿|晨吃)|吃早|早.{0,7}(?:吃|饭|喝|顿|菜)|(?:明天|明儿).{0,5}吃|第一顿|早膳|早上.{0,4}(?:有啥|有什)|(?:早餐|早饭)",
        "breakfast|brekk?y|brekk?ie|morning (?:meal|food)|eat (?:in the |this |tomorrow )?morning|"
        "morning menu|morning.{1,20}eat|menu.{1,20}morning|first meal|brunch"
    ),
    "joke": pair(
        "段子|笑话|逗[逗个我乐]|讲.{0,5}(?:笑|搞笑)|开个玩笑|说个乐|搞笑|冷幽默|来个梗|幽默",
        "jokes?|funny|laugh|pun|hilarious|crack me up|make me smile|humou?r|cheer me up|comedy"
    ),
}
