"""A final pass over typed arguments in short, compound player turns.

The earlier heads vote on the utterance as a whole. This pass distinguishes
the withdrawn object from the requested action, and the recipient from the
person doing the walking. The patterns only see text. Their output is a
reference, never the host's action or a world ID.
"""
if __package__:
    from .role_rules import pair
else:
    from role_rules import pair

# Short, bounded spans keep a request in the same clause as its argument.
Z = r"(?:^|[，。！!；;、？?,…～~：:— ]|不如|还是|改为|改成|改叫|现在|那就|但是|倒是|倒不如|不然|先来|这次|我想|我要|想让|刚好|要不)"
E = r"(?:^|(?<=[,.:;!?—]) ?|(?:so|just|but|and|rather|instead|actually|now|then|first|please|maybe|okay|ok|well|can you|could you|would you|mei|hey|me|really|also) )"
ZSTOP = r"[，。！？；;!?.,、…~～ ]"
ESTOP = r"[,.!?;:—]"
TAIL = r"(?:[，。！？!?., 、…～~]*(?:行吗|好[吗不]|好不好|行不行|可以吗|拜托|谢谢[你啊啦]?|多谢|先|啊|呀|吧|呢|哈|了|啦|咯|嗷|嘛|得了|就行了?|就好[了啦]?|就成|梅|小梅|拜托了|谢谢你呀)){0,3}[，。！？!?., 、…～~]*$"
END = r"(?:[ ,.!?]*(?:please|thanks|thank you|cheers|ok|okay|all right|yeah|after all|for now|for (?:a )?(?:sec|moment)|anymore|at all|actually|mei|then|instead|would you|right now|mate|buddy|i think|for me)){0,3}[ ,.!?]*$"
SHADE = r"(?:[红蓝][色的]?|[左右][边侧]?|近[点的]?|这|那)?(?:一?把)?(?:[红蓝][色的]?|[左右][边侧]的?)?(?:雨?伞|那把|那一个|那个)"
ITEM = r"(?:the |that |this |a |an |either |any |these |those |your |my )?(?:(?:red|blue|left|right|near|nearest|closer|other|new|last) )?(?:umbrellas?|broll(?:y|ies)|ones?|it|them|those|that|either|both|anything)"
SHADE_Z = r"(?:拿|递|给|借|选|找|取|送|带|挑|去取|帮[忙我]|帮忙[取拿]|给我[拿取]|去拿)"
SHADE_E = r"(?:bring|pass|carry|pick(?: up)?|hand|fetch|get|choose|grab|take|find|lend|select|go (?:for|with)|give|use)"
Z_COLOUR = r"(?:[红蓝](?:色的?|的|[那这]把|雨?伞)?|[左右](?:[手]?[边侧方]的?|手|面|头|的))"
E_COLOUR = r"(?:red|blue|left|right)"
Z_WHO = r"(?:你|您|小梅|梅|她|它)"
E_WHO = r"(?:you|mei|her|yourself)"
Z_SITE = r"(?:这|那|最|靠|身|手|跟|旁|面|眼|脚|身子|边|眼皮|站的)"
Z_DOOR = r"(?:大门|房门|屋门|木门|门口|门那[边头儿里]|门前|门边|门外|门旁|出入口|出口|外边|外面|外头|屋外|门那块|门跟前|门那边|门那儿|门那里|门[这那]头)"
E_DOOR = r"(?:door(?:way)?|front door|exit|threshold|entrance|porch|way out|outside)"
E_FUEL = r"(?:stove|fire(?:place)?|hearth|logs?|wood|firewood|flame|kindling|burner)"
ZH_GET = r"(?:拿|取|选|给|替|劳驾|借|找|送|递|帮|挑|来|想|要|撑|用|就|行|够|得|省|省事)"
EN_GET = rf"(?:{SHADE_E}|please|can i|could i|could you|would you|i'd|i'll|i want|i need|i'm after|i prefer|i would|i will|my choice|my pick|fine|for me|the one|that one|whichever|whatever|go with|go for|i'm happy)"

PHRASES = {
    # A word on a button, recalled dialogue or an overheard request cannot
    # authorize a preview. Include cancelled speech as an object of discussion.
    "metatalk": pair(
        r"(?:取消|撤[回销]|停止|停下|确认|选择|后退|返回|按|暂停|打断|切换|重来|终止|退出|中止)(?:按钮|键|按键|图标|选项|提示|字样|标志|框|界面|功能|怎么用)|"
        r"如果.{0,10}(?:撤|取[消了]|停|按钮|按下)|(?:按|点|戳)(?:了|这|那个|到|一下|错|中)?(?:取消|停止|撤回).{0,16}(?:吗|么|还|会|可以|是不是|有)|"
        r"(?:怎么|为什么|哪里|在哪|能不能|会不会|可以|是否).{0,9}(?:取消|撤回|撤销|停下|打断).{0,16}(?:吗|么|的|键|作|能|又)|"
        r"(?:[中半]途|半路|路上).{0,5}(?:停|撤|取消).{0,16}(?:会|有|能|可以)|"
        r"(?:文字|画面|屏幕|菜单|手柄|按键|字幕|说明|图标|教程).{0,14}(?:取消|选择|停止|拿伞)|"
        r"(?:这个|那个|这|那)[红蓝]色?.{0,12}(?:颜色|搭|好[看亮]|好像|有点|深|浅|挺|真)|"
        r"(?:问一下|想问|知道|谁知|刚刚?|到底|刚才).{0,16}(?:是不是|拿过|拿完|有没有|了没|了吗|去哪)|"
        r"(?:网络|掉帧|卡[顿住]|延迟|帧数|存档[点键]|掉线|手柄|鼠标|帧率|贴图|按钮|图标).{0,13}(?:多少|好[高低卡慢]|在哪|怎么|坏|不起|看不|[0-9]|又|了[呀吗吧])",
        r"(?:cancel|stop|back|withdraw|quit|confirm|undo|pick|interact|pause|select|skip|menu|abort) (?:button|key|icon|box|option|command|prompt|symbol|text|binding|label|word|control)|"
        r"(?:button|option|prompt|key|menu|screen|hud|tooltip|game|instruction|sign|word|say|says|mean|means|why).{0,20}(?:cancel|stop|undo|paused?|abort|confirm)|"
        r"(?:what|how|can|could|if|does|do i|would).{0,26}(?:hit|tap|click|press|select|push|choose) (?:the )?(?:cancel|stop|back|undo|quit|confirm)|"
        r"(?:why|when|does|what|how).{0,24}(?:music|rain|wind|game|timer|screen|sound|storm|animation|song|phone).{0,12}(?:stop|paused?|freeze|cut)|"
        r"tell(?:ing)? (?:my )?(?:left|right) from (?:my )?(?:right|left)|(?:my |the )?(?:ping|frame rate|framerate|lag|fps|screen|memory usage|camera angle) (?:is|was|just|dropped|hit|seems|feels|went|has|looks)|"
        r"can (?:other|another|different|multiple|two|both) (?:players?|people|npcs?|characters?)"),
    "past_voice": pair(
        r"(?:你|他|她|他们|同伴|路人|老板|大家|客人|小孩|那人|有人|别人|小姑娘|人家|店主|旅客|船夫|小梅|梅|朋友|老板娘).{0,10}(?:说过|提起|讲过|叫我|劝我|问我|说过|说起|不是说|还说|自己说|说的|说要|喊过|让你|想让我|说你|说他|说她|夸过|告诉我|嚷|嘀咕)|"
        r"(?:听见|听到|听说|据说|有人说|记不记得|还记得|我记得|我记着|想起来|回忆|那[一件]次|之前|有一?回|刚刚?|上[一次回]|头一次|第一次|当年|那时候|那天|原先|小时候|以前|昨天|昨晚|从前|前几天).{0,28}(?:挑|选|拿|递|带|要|生火|烧|借|走|取|撑|[红蓝]|门|火|近|远|顺手)|"
        r"(?:还在争|在讨论|聊起|正在说|听人|一个要|嘴里|小声说|跟我提|谁让你|你刚才|你当时|你上次|当时你|你之前|那时候我|我那时|以为|说起来|我上回)|"
        r"(?:[红蓝]|[左右]边|伞|近|生火|门口).{0,16}(?:过的|来着|多方便呀|很方便呢|说过|说来着|那回|那天|那次|那时候|了没|了吗|了没有|是吧|的画面)",
        r"(?:according to|what if|turns out|like (?:you|he|she|they) said|turns out|i heard|i remember|i recall|i saw|reminds me|that (?:time|day)|back when|used to|when i was|remember (?:how|when|you|the time)|once upon|yesterday|last (?:year|time|night|week))|"
        r"(?:he|she|they|you|someone|somebody|friend|visitor|kid|stranger|man|woman|innkeeper|lady|guy|people|girl|boy|guide|it|my .{1,9}) (?:always |just |once |already |just now |even |often |was |were |had |still |also |used to |kept |had been |just been ){0,3}(?:said|told|asked|heard|says|wanted|shouted|saying|reckons?|called|mentioned|remembers?|suggested|insisted|claimed|thought|thinks?|whispered|talking|explained|joked|was talking about|swears?|begged)|"
        r"(?:friend|sister|brother|she|he|they|friend's|sister's|brother's) (?:has|got|wants|owns|took|chose|prefers|had|likes)|"
        r"(?:wasn't|weren't|was|isn't|is) there (?:also |a |an |another |the )?(?:red|blue|umbrella)|"
        r"(?:did|didn't|don't|do) you (?:remember|recall|say|ask|mean|tell|know)|you (?:did|were|used to|like|normally|usually|always)"),
    "hard_reject": pair(
        r"不是让你|没让你|不让你|谁[说让]|你不能|不准|不许|禁止|严禁|你敢|千万[别不]|千万不要|你可不许|我才不[要会想]|怎么能|"
        r"(?:先别|不要|不想|别再?|不能|没叫|不需要|不希望|用不着|不许)(?:你|帮|替|再|给|我|去|试|先|现在|小梅|梅|试着){0,5}"
        r"(?:领[我路]|带[我路]|点|点火|生火|烧|取暖|走|出|去|往|靠近|移|跑|站|开|碰|取|拿|送|递|用|挑|找|选|动)(?!远|那么远|多远|冤枉路|太远|来回|那么多|太多|好远)|"
        r"如果.{0,12}(?:再|就|拿|帮|去|给我)|假[如设]|万一|到时候|等.{0,12}(?:回来|雨停|会儿|一[下会]).{0,10}再|明天再|下次|待会儿?再|稍后",
        r"(?:never|don't|do not|stop|can't|shouldn't|must not|won't|cannot|wouldn't|not allowed to|not asking you to|not telling you to|don't want (?:you|anyone) to|didn't ask you to|not (?:going|supposed) to|not to|you are not to) (?:even |you |ever |just |go |try (?:and |to )?|let |help |please |start |actually |yet |think about |think of ){0,4}"
        r"(?:take|bring|visit|follow|go|guide|walk|head|lead|move|retrieve|show|start|make|build|light|leave|open|get|grab|give|hand|pass|pick|fetch|choose|touch|set|carry|reach|come)|"
        r"(?:who (?:said|asked)|why (?:would|did|should)|hypothetically|if we|if i|if it rains|if the|if tomorrow|what if|imagine|unless|once it|later on|tomorrow|next time|in an hour|when i get back)"),
    # Reserve a terminal withdrawal before trying to solve an elliptical
    # choice. A refusal of one option can still precede a replacement.
    "end_refusal": pair(
        rf"(?:撤[销回去掉]|取消|作废|收回|作罢|撤单|撤了|清掉|删除|忽略|忘了|别理|别执行|先别执行|不用执行|不[再用]继续|不要继续|不想继续|放弃|终止)(?:掉|下|了|的|我|这|刚|刚才|刚刚|先前|前面|前|之前|上|原来|上面|方才|先|先前的|我说的|发的|说的|提的|操作|前一个|第一个){{0,4}}"
        rf"(?:那|这|上|前|这次|所有|全|那一|最后一)?(?:个|件|句|事儿?|把|一条|条|单|一个|一下|一步|步|次|一单)?(?:请求|操作|提议|行动|命令|指令|打算|动作|任务|委托|安排|要求|决定|点的|选择|计划|话|想法|事|拿伞|拿[红蓝]?伞|伞的事)?{TAIL}|"
        rf"(?:收回|算了|停下|打住|暂停|住手|停手|别动|别碰|别弄|别走|别[再去]了|别[去忙跑拿取递做送挑找选带]了?|先搁着|就这样|别管了?|别继续|不要了?|不[要想]伞了|不拿了|不借了|不想了|不需要了?|不选了?|不[弄做搞送去了动]|别再来|都不[要用了]|不要拿了?|先不用|就不用了?|不用[了啦咯吧啊]|不必[了啦]|免了|不用管|不劳烦|不麻烦你[了啦啊]?|用不着|先不了|我自己(?:来|弄|拿|搞|去|取|找|挑|选|解决|处理|搞定|就行)|就让我自己来|我来就好|我来吧|就算了|不用你了|就不打扰[了你]|不用劳驾|歇着吧|留在原地|原地等我|退回来|快回来|先回来|回去吧|中止|终止|作废|不作数|不算数?|当我没(?:说过?|问过?|提过?|讲过?|提|说|问))"
        rf"{TAIL}|"
        rf"(?:不用|不必|不要|不需要|不打算|不想[拿借要]?|不取|不拿|不要你拿|用不着|不想用|都别[管动]|先放下)(?:那|这)?(?:一?把)?(?:[红蓝]色?的?)?(?:雨?伞|两把|那把|它了|了){TAIL}|"
        rf"(?:伞|这事|[蓝红]的|两把|都).{{0,10}}(?:先|就)?(?:放|搁|留|待|摆)(?:在|到)?(?:一边|原处|原位|那[里儿]?|这[里儿]?|着|一放|不动|原地|那儿不动){TAIL}",
        rf"(?:stop(?: right there| now| it| walking| moving| that| coming| doing (?:it|that))?|cancel(?: it| that| this| everything| the whole thing| the request| my request| my last request| that request| that order| the order| the plan| the trip)?|"
        rf"(?:call|knock) (?:this|it|that|the whole thing) off|(?:scrap|scratch|forget|disregard|ignore|retract|withdraw|drop|skip|abandon|undo|ditch|drop|kill|abort|cancel|clear|erase|take back) (?:my |the |that |this |that last |my last |the last |the whole |my previous |that previous )?(?:one|that|it|all|thing|request|plan|idea|instruction|command|order|choice|decision|trip|umbrella|umbrellas|what i said|what i asked|what i just said|what i just asked|whole thing|errand)(?: (?:about|for|to (?:take|get|grab|fetch)) {ITEM})?|"
        rf"let (?:somebody|someone|anyone) else (?:have|take|use|keep) {ITEM}|"
        rf"(?:take|cross) (?:it|that|this|(?:that |the |my )?(?:request|plan|order|umbrella)) (?:off|out of) (?:the |your |my )?(?:list|queue|plans|table)|"
        rf"leave {ITEM} (?:right )?(?:be|alone|there|here|as (?:it is|is)|where (?:they are|it is)|untouched|put|in place)|"
        rf"(?:that's|it's|that is|this is|make that) a (?:hard )?(?:no|pass)(?: (?:for|on|to) {ITEM})?|"
        rf"i(?:'ll| will) (?:get|handle|manage|take care of|do|fetch|grab|find|take|sort) (?:it|this|that|that one|the umbrella|one) myself|i(?:'ve| have)? changed my mind|"
        rf"no (?:need|thanks|thank you|longer|umbrella|umbrellas|more)|no need (?:to .{{1,18}}|for {ITEM})|i(?:'m| am) (?:good|fine) without (?:one|it|that|an umbrella)|"
        rf"don't (?:bother|do it|do that|move|go|continue|touch it|touch that|bring (?:it|one|anything)|need (?:it|one|that)|worry about it)|never ?mind|forget (?:about )?it|hold (?:it|up|off|on)|stand down|halt|let it go|stay put|stay there|don't come any (?:farther|further)|come back|back off){END}"),
    "current_choice": pair(
        rf"(?:就(?:定|拿|选|用|换|给|挑|要|这把)|定[了下]|选定|换(?:成|回)|改(?:成|选|要|用|主意)|不如|还是|其实|干脆|给我|递给我|你拿|麻烦|我[想要选用]|来一?把|帮我|劳驾|挑|拿|借|送|选|我就|我改口|我说的是|我想要的是|我指的是|我决定|我想了想|我更想|就找|改拿|就让你拿).{{0,10}}{Z_COLOUR}|"
        rf"{Z_COLOUR}.{{0,10}}(?:给我|拿来|拿过来|递来|递给我|就好|就成|行了|就行|好了|拜托|劳驾|定了|我要|我来用|我要了|给我留|留给我|给我拿|借来|借我|算我|才对|更好)|"
        rf"{Z_COLOUR}.{{0,10}}(?:吧|呗|就它|就这个|就是它){TAIL}",
        rf"(?:{SHADE_E}|i'd (?:like|prefer|love|take|use|go for|go with|rather (?:take|have))|i(?:'ll| will) (?:have|take|choose)|could i (?:have|get|use)|can i (?:have|use)|let's|i want|go(?:ing)? for|what i want is|my pick is|put me down for|i'm after|i meant|i mean|actually|scratch that|i'll settle for|i could use|i prefer|make (?:it|that)) .{{0,26}}{E_COLOUR}|"
        rf"{E_COLOUR}(?: one| umbrella| one over there| one instead| one on the .{{1,10}}| one'll)? (?:it is|for me|please|i want|is (?:my choice|the one i want|what i want|the one|my pick)|would be (?:nice|great|good)|is good|instead|then|if you|should (?:work|do)|after all|thanks)|"
        rf"{E_COLOUR}.{{0,38}}(?:one|that|it) (?:please|for me|will do|after all)|{E_COLOUR}.{{0,20}}(?:can i (?:have|get|use)|could i (?:have|get|use)) (?:it|that)"),
    "explicit_edit": pair(
        r"(?:改口|[改换][成选用要回]|改主意|变卦|最后[就选]|还是[要选用拿]|我说错了?|说反|刚.{0,7}(?:报|选|挑|按|点|讲|看|选|打)错|不对|弄错|等等|等下|哎不|哦不|啊呸|说成|其实|更正|应该是|我的意思|我要的是|我想要的是|我指的是|就定|定了|还[是要]换|不如选|你改|临时|忘[了掉]|算了|当我没说|那把不算|换掉|换一个|上一[把个]|搞反|重来)|"
        r"(?:[红蓝]).{0,22}[，,。!?… ].{0,10}(?:选|挑|拿|要|用|就|改|换|定|我想|递).{0,8}[红蓝]",
        r"(?:i mean|i meant|i misspoke|actually|no wait|on second thought|hang on|wait|scratch|my mistake|wrong|not what i meant|i said|go for|go with|i'll switch|switch|rather|i (?:changed|change) my mind|change (?:that|it|of|my)|instead|sorry|forget|after all|put me down for|did i say|than the|i'll have|i'll take|i'd prefer|i prefer|i changed|spoke too soon|correction|it is|make (?:it|that))"),
    "new_exclusion": pair(
        rf"(?:除[了去开]?|唯独|避开|排除|去掉|不要选|不要[那这]|不能是|不是|不要|不碰|别[用拿选借挑]|别给我|不要给我).{{0,8}}{Z_COLOUR}.{{0,22}}(?:另一|其[他余]|剩下|别的|随便|那一?把|那个|就行|都[行可拿]|拜托|以外|之外|以外的|外的)|"
        rf"(?:给我|递|拿|来|借|选|要|就找|挑|我用).{{0,10}}(?:[除不]了?|并非|不要|除了|只要不|不是|非).{{0,4}}{Z_COLOUR}.{{0,10}}(?:以外|之外|那一?把|就成|那[一个]|别的|那[边个])|"
        rf"{Z_COLOUR}.{{0,8}}(?:除外|就免了|排除在外|留在原地|不要动|放一边|不用拿|别碰).{{0,20}}(?:给我|就|挑|拿|选|取|换|另|用|剩下的)|"
        rf"(?:取|拿|递|选).{{0,10}}{Z_COLOUR}.{{0,5}}(?:除外|不算|不[要选])",
        rf"(?:anything but|all but|other than|except|excluding|skip|rule out|leave out|other one (?:not|than)|aside from|rather than|instead of) (?:the |that |the one (?:in|on the) )?{E_COLOUR}|"
        rf"(?:{SHADE_E}|please|give me).{{0,30}}(?:that isn't|that's not|not the|not that|different from|but the) (?:one (?:in|on the) )?{E_COLOUR}|"
        rf"{E_COLOUR}.{{0,16}}(?:is out|off the table|out of the question|is a no|ruled out|not an option).{{0,32}}(?:other|one|remaining)"),
    "omit_final": pair(
        rf"{Z_COLOUR}.{{0,32}}(?:不是|别要|才不是|不要|不用|不是说|别拿|不拿|别挑|别给我|而不是|也别拿|也不用|别选|不选|去掉|排除).{{0,5}}{Z_COLOUR}(?![^{ZSTOP[1:-1]}]{{0,10}}[红蓝]).{{0,10}}$|"
        rf"{Z_COLOUR}.{{0,26}}{Z_COLOUR}.{{0,8}}(?:算了|留着|算啦|不要了|先放着|别动|就不[要用]|先不[要拿]|别碰|留在那|就算了){TAIL}",
        rf"{E_COLOUR}.{{0,36}}(?:instead of|no need for|rather than|leave|skip|not|don't want|no more|not the|except) (?:the |that |the one (?:in|on the) )?{E_COLOUR}.{{0,34}}$|"
        rf"{E_COLOUR}.{{0,42}}{E_COLOUR}.{{0,8}}(?:is out|can wait|won't do|stays here|is a no){END}"),
    "declined_item": pair(
        r"(?:不用|不必|别[去拿挑借用带碰]|免了|不需要|都不|不[想要带拿用借]|先不|不劳|先别|先算|先免|先放|先等等|别管|别操心|不着急|先缓|算了|撤回|取消|[谁哪]还要).{0,12}(?:伞|[这那两哪]把|两[个件]|[红蓝]|取|拿|递|挑|送|选|借)|"
        r"(?:伞|[红蓝]|[哪这那两]把|两[个件]|拿|出去|点火|生火|去门口).{0,14}(?:先别|先不|先放|不急|不用|免了|等等|暂时|一会|再说|回头|晚点|再选|一边|待会|待着|下次|放着|搁着|留着|作废|收回|取消|不去|算了|先算|都不要|不要了|不挑|不弄|不点|不出|不走|不拿|不选)|"
        r"(?:两把|这俩|都).{0,4}(?:先放|放着|别拿|不要)|(?:就|我)[不先]用[了啦]|(?:放弃|取消|不用)(?:拿|去拿|这回事)|"
        r"(?:再挑|再[拿借选]|回来|待会|等我).{0,8}伞",
        rf"(?:no need|forget|skip|leave|don't|do not|never mind|hold off|scratch|not (?:taking|having|bringing|going|that|the)|keep|shelve|instead of|rather than|hang on to|no|cancel|take back|ignore|drop|not interested in|pass on|put off|scrap).{{0,36}}(?:{ITEM}|(?:getting|taking|bringing|finding|carrying|choosing|fetching)|blue|red|rain gear|fire|door|going outside)|"
        r"(?:umbrella|both|those|one|they|choice|pick|decide|that|choosing).{0,27}(?:can (?:wait|stay)|later|for later|some other time|for now|after|when|can come|put it off)|"
        r"(?:neither|leave both|forget it|not now|not either|i'm set|don't bother|don't need|not interested|i'll get my own|i'll grab my own|leave it|changed my mind|rain can wait|change of plan|nevermind)"),
    "new_place": pair(
        rf"{Z}(?:小?梅|那|行|好|请|请你|能|能不能|可不可以|你|您|你能|帮[我忙]?|麻烦[你了]?|先|给我|现在|直接|劳驾|就|我|想|要|我想|我更想|我想让你|替我|去|改为|让我|让我先){{0,7}}"
        rf"(?:去|走|走去|往|到|去趟|走一趟|跑|带|领|陪|引|送|上|过去|领路|动身|领着|带着|引着|带路|带上|找|找条|挪|靠)(?:我|我们|咱们|过去|去|一趟|趟|到|向|上|去趟|去一趟|一?下|过|出|那|这|那个|边|站|带我|跟着|往|过来|一下|从|走|直奔|到那|到这|往那|往这){{0,4}}{Z_DOOR}|"
        rf"(?:你|梅|能|麻烦|请|先|帮|劳驾|想让你|要你).{{0,9}}(?:带我|带我们|领我|引我|陪我|领着我|送我).{{0,5}}(?:出去|出门|走出|出[这屋去]|离开|{Z_DOOR})|"
        rf"(?:去|走[去到]|去趟|带我去|带路到|到|先去|领着我去){Z_DOOR}.{{0,9}}(?:等我|站|去吧|行吗|好[吗不]|吧|带路|先|谢谢|一趟)|"
        r"(?:想让你|要你|请你|可否|能否|能|拜托|不如|你先|麻烦你|让你)(?:[先就去])?(?:领|带|引|送)(?:我|我们)(?:出|走出|出去)",
        rf"{E}(?:can |could |would |will |you |ya |mei |please |i |want |i'd |i'll |rather |prefer |need |like |what |to |have |mind |how |about |you'd |quickly |over |just |kindly |now ){{0,9}}"
        rf"(?:go(?:ing)?|head(?:ing)?|move|come|walk(?:ing)?|step|run|take|show(?:ing)?|lead(?:ing)?|guide|bring|escort|point|take|stand|wait|follow|meet|head on|pop|go on|make your way|lead the way|walk on)"
        rf"(?: (?:me|us|over|on|out|straight|right|up|down|through|to|toward|towards|by|at|the|that|this|there|back|first|outside|with|near|your|our|all|way|as|far|door|together|across|around|room|from|here)){{0,8}} {E_DOOR}|"
        r"(?:lead|guide|bring|take|walk|show|escort|help|see|let) (?:me|us) (?:straight |right |on )?(?:out(?:side)?(?: of (?:here|this (?:place|room|house|cabin)))?|through the door)|"
        r"(?:a guide|lead the way|show me the way|need you|walk with me|show us the way|help me) (?:to |out |over |towards? ){1,3}(?:the )?(?:exit|door|doorway|outside)"),
    "new_heat": pair(
        rf"{Z}(?:小?梅|你|那|能|不|可|可以|不能|可不可以|你能|试[试着]?|看看|看|想|要|请|先|就|直接|再|现在|帮[忙我]?|给我|麻烦|劳驾|替我|来|把|让|去){{0,8}}"
        r"(?:[这那一堆些根点湿干潮的块木柴火劈炉子膛里边盆灶台上取暖屋积冷壁橱旁咱们家地方门前有树枝头儿还下新小]{0,12}(?:生|点|升|烧|燃|引|弄|打)[起好上燃个一团堆下着把旺烤小点了开]{0,5}(?:火|炉|灶|柴)|"
        r"[这那一堆些根点湿干潮的块]{0,8}(?:木头|树枝|柴[火堆]?(?:再|给我)?|木柴|炉[火子]?|灶|壁炉|火).{0,10}(?:点[着上]?|烧|燃|生起|生个|点起|引火|烤|弄[起旺])|"
        r"生[个把一下堆团点]?火|点(?:火|[起燃][这那一根小把堆点些湿的干潮]{0,6}(?:柴|木|火|炉))|把[柴火].{0,8}(?:烧|燃|点|生))|"
        r"(?:请|拜托|能不能|帮[个我忙]?|麻烦|要不|试试|想让你|要你|我想|我需要).{0,12}(?:点燃|点个火|点着|烧起来|生火|生个火|烧个火|点上火|把火.{0,4}点)|"
        r"(?:想烤|烤个|生个|点个)火.{0,12}(?:帮[我忙]?|请|能|行吗|试|点[上着]|拜托)",
        rf"{E}(?:you |we |me |us |i |want |i'd |can |could |will |would |please |try |trying |to |rather |you'd |it's |it's time |help |instead |can we |see |if |maybe |let's |mind |go |and |just |could we |how |about |any |chance |think |do |ya ){{0,9}}"
        rf"(?:(?:light|lighting|start|starting|ignite|igniting|make|making|build|building|kindle|kindling|spark|burn|burning|stoke|coax|have|put on|set up|set|lay|do|want|need)"
        rf" (?:me |us |up |a |the |some |one |that |this |those |these |warm |nice |little |small |big |damp |wet |pile of |bit of |your |our |good |real |hot |proper ){{0,6}}{E_FUEL}|"
        rf"(?:get|getting|set|getting us|have|turn|put|want|see|try) .{{0,30}}{E_FUEL}.{{0,19}}(?:going|started|to light|to burn|burn|burning|lit|on|alight|to catch|to take|catching|aflame|fired up))|"
        rf"(?:could|would|mind|try|help me|please|let's|any chance|want you to|rather you|how about|can we|can you|like to).{{0,32}}(?:coax|light|start|ignite|build|make|spark|stoke|kindle|get)(?:ing|ed)? .{{0,32}}{E_FUEL}"),
    "declined_job": pair(
        r"(?:不[想要用必再]|别|不许|不能|没让|不要|不用|晚[一点]|之后|不准|我自己|让别人|由我|我来|等一等|假如|如果|才不|还不|还不能|先不).{0,9}(?:点[上起个把着燃火]|生[个起堆]?火|烧[火柴]|引火|点[湿木柴]|点[燃炉]|带路|[给带领引送]我出|[给带领引送]我去|走[到去]|走到|走向|去[趟那大]?门|出门|出去)|"
        r"(?:(?:门[口边]?|木柴|柴火|炉子|生火|湿柴|点火|点炉|去门口|外面|火).{0,4}(?:先不|别去|不用|不要|别生|别开|别点|等[一会]|暂时不|再说)|"
        r"(?:谁|为什么|已经|怎么|怎么才能|啥时候|时候|有没有|哪里|记得|刚才|看见|听说|是谁|假如|要是|等雨停).{0,18}(?:走|点|烧|去门|带我出|火|炉子)|"
        r"门.{0,11}(?:开开|打开|推开|锁|关上)|(?:锁|开|关)[一下个这那扇大木房]{0,4}门)",
        rf"(?:don't|never|not|no need to|can't|do not|no|won't|shouldn't|without|avoid|wait to|wish i could|going to|i can|i could|i'll|i will|she|they|he|someone|let me|let me know|you used to|if (?:you|we|i)|trying to|used to|before you) .{{0,22}}"
        rf"(?:ignite|light|start|build|burn|make|get .{{0,20}}(?:burning|going)|(?:go|take|lead|walk|head|guide|bring) .{{0,16}}(?:{E_DOOR}|out))|"
        rf"(?:not|no|can't|won't|don't|didn't|forgot|couldn't) .{{0,10}}(?:fire|stove|wood|door|outside)|"
        r"(?:how (?:to|do|does|can)|what happens|is it|are you|did|could have|when (?:will|can)|why|permission to|how long|where is|who|is the|want to know|anyone|where does|where's|think i|think we|would it|is there|do i|should i|may i|can i|i wonder) .{0,28}(?:door|outside|fire|light|wood|stove|exit|way out)|"
        r"(?:(?:open|shut|lock|unlock|close|latch|break|knock|answer|check) .{0,16}door|door .{0,9}open)"),
    # Distance belongs to a person. Cost is a separate relation and may
    # only be reduced to distance when the game explicitly opts in.
    "effort_me": pair(
        r"省[得了]?我|我(?:不用|少|不必|不[再需]|得|来|能).{0,7}(?:走|动|跑|迈|绕|费|够|取)|(?:对我|让我|给我|我自己).{0,5}(?:省[事力劲心]|方便|顺手|好够|最省事)|"
        r"(?:我拿|我取|我自己拿|由我|我走|我去拿|我去取|我够).{0,8}(?:省|方便|容易|近|快|好拿|少|顺手)",
        r"(?:(?:save|spare|cost|require|for) me|my) .{0,18}(?:walk|step|effort|work|trip|reach|time|hassle|stretch)|"
        r"(?:easiest|quicker|least .{0,10}|easier|less .{0,12}|most convenient|closer|simpler) (?:one )?for me|"
        r"(?:i can|i have to|i don't have to|i only have to) .{0,12}(?:walk|reach|step|stretch)"),
    "effort_you": pair(
        rf"(?:给|替|让|劳烦|麻烦|省得|免得|省|省了|用不着|不用|省着|使|不让)?{Z_WHO}.{{0,10}}(?:[顺随]手|方便|省[事心力了点劲步时工]|好[拿取够找弄]|最?容[易得]|最?轻松|费[事劲力]|不用[跑走绕多]|[少不免别没省].{{0,4}}(?:[跑绕走迈来伸折挪动]|折腾|费劲|麻烦)|最?快(?:能|[拿到]|的)|省几步|简单)|"
        rf"(?:省|少|免|顺).{{0,6}}{Z_WHO}.{{0,6}}(?:事|心|步|跑|走|动|力|劲|时间|路|麻烦|折腾)|"
        r"(?:拿|取|挑|递|给|选|借|找|用).{0,18}(?:拿[着来]?顺手|顺手|更?省力|省事|少走|方便拿|最方便|省得[多来再]|最?不费[事力劲]|最?好[拿取够]|最?容易够)|"
        r"(?:不用|不必|别|少|无需|免得|省得|用不着|不让你).{0,5}(?:多?[跑走绕迈动]|来回|折腾).{0,8}(?:多|太|远|路|那[么样]|来回|冤枉|很|步)|"
        r"(?:越|最|更)?[顺随]手.{0,9}(?:那把|哪个|哪把|的[一那这]|[拿给选递])|(?:最省|省[事力劲]|方便|好[取够拿]|最不费|不麻烦).{0,6}(?:那[个把]|给我|就[用要选拿]|拿过来|哪一?把)",
        r"(?:saves?|spares?|costs?|takes?|requires?|make) (?:you|yourself|mei|her) .{0,20}(?:walk|steps?|effort|trip|time|legwork|trouble|hassle|stretch|bother|work|walking|running)|"
        r"(?:convenient|convenience|handier|handiest|easiest|easy|easier|quicker|quickest|fastest|simpler|simplest|shorter|shortest|least|less|littlest|fewest|fewer|minimum|handy).{0,26}(?:for you|for her|for mei|to (?:get|grab|reach|pick|take|fetch)|walk|steps?|effort|trouble|hassle|work|distance|legwork|running|stretch|reach|bother|of a trip|footwork)|"
        r"(?:you|mei|her|your|no need to|don't|don't want you to|won't make you).{0,18}(?:less|least|fewest|shortest|fewer|easiest|quickest|most convenient|closest to hand|needn't|not have to|don't have to|don't need to|as little).{0,20}(?:reach|walk|distance|steps?|cross|effort|trip|move|fetch|go|cover|running|work)|"
        r"(?:don't|needn't|not have to|won't have to|no need to|don't need to|least|save you|save yourself).{0,15}(?:go|walk|come|run|move|step|reach|travel|stretch|trip).{0,16}(?:far|farther|further|much|as much|more than|extra|all the way|out of your way)|"
        r"whatever(?:'s| is) (?:easiest|handiest|handy|convenient|easier)|as little (?:walking|running|effort|work|distance)|"
        r"whichever.{0,10}(?:easiest|quicker|fastest|handiest|easier|closest to hand|most convenient)"),
    "anchor_me": pair(
        r"(?:离|靠|挨|贴|近|距|接近|就在|更靠近|挨着|旁边是|就在|离着)我|我[的这]?(?:身[边旁前后]|左手边|右手边|手[旁边头]|脚边|旁边|这头|这里|这边|这儿|那边|面前|眼前|跟前|周围|身侧|附近)|我[这那一]头|我站[的着]",
        r"(?:(?:near(?:er|est)?|clos(?:e|est|er)|furthest|farther|further|farthest|far|next|right|over|just|here|beside|by|behind|with|at|on|around|alongside|nearest) (?:over |right |up |here |out |there |next |to |from |beside |near |by |with |toward |around |where |in front of ){0,5}(?:me|myself|my (?:side|end|feet|foot|hand|chair|spot|position|elbow|shoulder)|where i(?:'m| am| stand)))|"
        r"(?:my|this) (?:side|end|half|way)|over here|on my left|on my right|with me|where i'm (?:standing|at)|at my feet|nearest me|farther from me"),
    "anchor_you": pair(
        rf"(?:离|靠|贴|挨|就在|距|挨着|近|旁边是|接近){Z_WHO}|"
        rf"{Z_WHO}(?:的)?(?:身[边旁侧前]|面前|旁边|手边|跟前|眼前|脚边|那[边头里儿]|这一?头|周围|那里|附近|站的|手[边头]|一伸手)|就近",
        r"(?:near(?:er|est)?|close(?:r|st)?|furthest|farthest|farther|further|far|next|right|by|beside|over|behind|at|on|around|alongside) "
        r"(?:over |right |up |to |from |beside |by |near |there |where |in front of ){0,5}(?:you|mei|yourself|her|your (?:feet|side|end|hand|chair|elbow|position))|"
        r"(?:your|mei's|her) (?:side|end|way|feet|half|elbow|seat|arm|leg)|where you (?:stand|are)|where you're standing|to hand|on your (?:left|right)"),
    "move_toward": pair(
        rf"(?:{ZH_GET}|就在|递过来|交给|帮个忙).{{0,18}}(?:离|旁|近|远|那[边头儿]|这[边头儿]|身[边旁]|跟前|靠|就近|[顺手]|省|不费)|"
        r"(?:近|远|[那这]一?[头边]|手[边头]|身[边旁]|脚边|旁边|跟前|顺手|省[事力]|方便).{0,22}(?:这把|那把|那一个|我想|我用|给我|我要|吧|拜托|劳驾|[取拿选挑送递借]|就好|就行|谢谢|就[那个它]|那一?个|那一?件)|"
        rf"^(?:小?梅[，, ]?)?(?:就|选|要|给我)?(?:离|靠|挨着)?(?:我|{Z_WHO}).{{0,8}}(?:近|远|旁|身|跟前|脚边|那[头里边儿]|这[头边里儿]|手[边头]).{{0,6}}{TAIL}",
        rf"{EN_GET}.{{0,48}}(?:near|nearest|close(?:r|st)?|by|with|furth(?:er|est)|farth(?:er|est)|beside|next|side|end|over here|reach|eas(?:y|ier|iest)|walk|convenient|steps?|effort|trip|distance|stretch|travel|saves?|hassle|quicker|feet|far|works? for|running|handy|least|less|handiest|going)|"
        r"(?:side|end|here|by me|nearest|close(?:r|st)?|to me|to you|reach|fewest|least|walk|steps?|quicker|arm's length|distance|fetch|by you|your feet|easy|easier|handy|easiest).{0,36}(?:please|i(?:'ll| will| want| like| need| choose| pick)|my pick|that one|for me|thank|would you|i'd like|if you|i'm after|i'd prefer|will (?:do|work))|"
        r"(?:that's|that is|it's|it is|i mean|how about|any chance|i'm happy with|i had my eye on|i'll have|you choose|go ahead|that sounds good).{0,24}(?:near|by|close|side|beside|next to)"),
    "reference_block": pair(
        r"(?:碰过|拿过|选过|提到|哪[把一支个].{0,8}(?:更好|更快|更贵|更结实|好看|比较好|更[实亮新旧轻大小合]|更方便吗|更近吗)|为什么|为啥|怎么回事|到底是|觉不觉得|是不是|谁的|你自己用|自己留着|不用动|别动|别理|不要[红蓝]|别[拿送递选取]|想知道|能告诉|真[是有]|看起来|看上去|有点像|不拿|不借|我有|你有|已经有|手里的|[他她]想|还没说|准备好|拿不到)|"
        r"(?:别人|姑娘|小[孩姐]|同伴|同学|朋友|老板|姐姐|弟弟|自己|那[个边]人).{0,9}(?:要|想|希望|喜欢|需要|拿|说)|"
        r"(?:落在|放在|留在|放着|留着|还是[红蓝]色?的?[呢吗么]?|[红蓝].{0,12}还是[红蓝]).{0,6}(?:[吗么呢?？]|好看|哪个)|"
        r"(?:你|您).{0,5}(?:拿着|自己|就拿|拿去).{0,5}用[吧了]?|[我你他她]刚|我才发现|想起来了",
        r"(?:which (?:of|one|is|umbrella|would|do)|who|whose|asked|i wonder|what if|what colour|what color|when i|why|where (?:is|did|was|are)|do you think|you think|does|did you|could it|i like|looks?|seems?|reminds|has (?:a|the)|mine|your own|no longer|neither|can't|don't want|not (?:for me|the one|that one|taking)|haven't decided|is there|is that|wasn't|which is|i have|i own|your (?:own|umbrella)|you (?:use|keep|take|want|prefer|like|think|pick for yourself)|had a|that time|why not|not asking|don't give|don't bring|not picking)|"
        r"(?:give|hand|take|bring|pass|grab|fetch).{0,24}(?:for|to) (?:her|him|them|someone|my (?:friend|brother|sister|father|kid)|that (?:woman|man|person)|the (?:lady|boy|girl|man|other))"),
    "speech_without_choice": pair(
        r"(?:拿不定|不确定|不清楚|分不[出清]|不知道[怎哪要]|没[有]?想好|犹豫|你来定|你来[挑选]|不[知会好]道?[挑选]|没[有]?决定|想不[好出]|还没拿定|我该[挑选]|该[挑选]哪|哪个好|哪[一把个].{0,8}(?:更[好合轻]|比较好|你[会说挑]|最[好新])|跟.{0,6}搭的|哪把是我的|搭配|合适的|你认为|同一把|上次那[个把]|最好用的|最结实|新的那把|看不出|[选挑]一个好的)",
        r"(?:i (?:haven't|can't|cannot|couldn't|don't|still haven't) (?:decide|decided|choose|make up|made up|pick|tell|know which)|back and forth|torn between|either one is (?:good|fine)|not sure which|up to you|whichever (?:one )?(?:looks|will|works|weighs|makes|keeps|folds|fits|goes|you like|you want|is (?:better|newer|lighter|stronger|prettier|safer|best))|same (?:one|umbrella) (?:as|you)|the one from last|you (?:decide|choose for me)|whichever (?:is )?best|whichever (?:one )?matches)"),
    "weather_ask": pair(
        r"(?:明[天晚早]|今天|这周|晚上|一会|等会|过会|今[晚夜]|这[儿边]|外[头面]|待会|接下来|下[周午个]|周末|会不会).{0,22}(?:风|雷|天气|天[晴气色]|雨|雪|冰雹|放晴|晴天|转晴)|"
        r"(?:天气|下雨|刮风|风雨|雷阵雨|打雷|雨势|风大).{0,16}(?:吗|么|会|变|啥时候|怎么样|咋样|如何|[？?])",
        r"(?:forecast|thunderstorms?|lightning|thunder|downpour|drizzle|rainfall|showers|storm(?:y|s)?|weather|snow(?:ing)?|windy|hail).{0,22}(?:today|tomorrow|tonight|coming|later|soon|this (?:week|afternoon|evening)|anytime)|"
        r"(?:will|when|what|any|are we|will there|chance|do you think|how long|is there|is it|think we'll).{0,29}(?:rain|raining|thunderstorms?|storm|snow|shower|hail|weather|lightning|thunder|sunny|drizzle|windy|wind|windier)"),
    "ordinary_question": pair(
        r"(?:名字|叫什[么名]|有名[字称]|叫什么|怎么[念写读]|怎么[产生做]|哪[个里儿]能|哪[里儿]|在哪|多[高重远长]|怎么走|邮局|几点|几岁|知不知|你知道).{0,22}(?:[？?吗嘛么哪])",
        r"(?:random question|by the way|hey|say|curious|i wonder|out of curiosity|do you know|could you tell me|can you tell me).{0,24}(?:do|who|when|where|what|how|why|can|ever|any|is|are|does|did|will|you|[?])"),
    "laugh_request": pair(
        r"(?:笑话|段子|逗我笑|搞笑的|幽默的).{0,8}(?:听|来|吧|呀|听听|[吗呢？?])|(?:来|讲|说|听|编).{0,8}(?:笑话|段子)",
        r"(?:tell|give|got|hear|know|share|make|say|could use|how about).{0,24}(?:jokes?|puns?|funny|laugh)"),
}

PHRASES.update({
    # Veto a positive override in the presence of a competing speech act.
    # Cancellation and "the other one" are considered separately.
    "telling": pair(
        r"你.{0,7}(?:说|提|讲|问).{0,16}(?:近|顺手|省|方便|拿着)|(?:他|她|人家|朋友|别人|同伴|有人|老师|孩子|室友|同学|阿姨|里面|门外|隔壁|旁边|路人|队友|那人|[奶爷姐弟妈爸]妈?).{0,10}(?:提到|说|问|让|叫|喊|想|要|去[拿借]|拿着|站着|举着|喜欢|有[一件把个])|"
        r"(?:刚才|上[回次]|之前|那时|曾经|有[一过]回|有[一过]次|第一次|头一次|昨[天晚]|前[天年]|以前|当年|上次|小时候).{0,18}(?:选|挑|让你|给我|去了|拿|送|想要|说|讲|生火|走到|带|火|门口)|"
        r"一个要.{0,12}一个要|回忆|录像|录音|字幕|那[个场]故事|牌子|告示|台词|转述|喊着|他们|我还以为|刚[才刚]?[不没]还|想起|好像|已经有|我(?:也)?有",
        r"^(?:i |mei,? i )?(?:watched|saw|overheard|remember|heard|owned|know i|used to|have|had|swore|thought|thought i|asked about)|"
        r"(?:owned|watched|watching|said to|he said|she said|they said|you said|who said|was saying|reckons?|according to|someone|told me|my friend|my brother|sister|as a kid|i could swear|last time|once saw|there was|remind|used to|apparently|earlier|last week|yesterday|before i|story|loading screen|tip about|overheard|think i heard|i thought|the sign|sign reads|text says|reading|i noticed|i have a|i've got a|a while ago)"),
    "another_choice": pair(
        r"(?:重新[拿选挑]|再[挑选]一|改主意|更正|选错|按错|点错|说反|说错|报错|换成|改[成选要]|我指的是|换掉|改口|决定[选拿挑]|这次[要我选用]|还是[要选]|应该是|就定|就选|我要的?是|现在就[要选]|其实[要我]|那[个句条]不算)",
        r"(?:put me down for|make (?:it|that)|go for|go with|pick instead|no actually|i actually|i meant|i'll take|i prefer|rather have|switched|after all|changed my mind|decided|settled on|new choice|i changed|scratch that|i mean|sorry|instead of|forget what i said|take .{0,8} instead|change of plan)"),
    "strict_veto": pair(
        r"改天|下次|明天|以后|将来|晚点|等我|等下|现在先不|稍后|过会|等会|以后再|待会|今天别|暂时不|禁止|不能|不准|不许|别再|千万|[没不]叫|[没不]让[你她]|别去|[不没别]想让|别给我|记得别|不要给|录音|小说|说的|他说|她说|别人|那个人|隔壁|那个孩子|小孩|片段|牌子|故事|再拿|门外那人|想问|我能|你有没有|有了|已有|你是不是|算了|[他她]的|替她|给她|给他|帮她|替他|帮他|[离靠]她|她的|取不到|压根没|不劳烦|不想去|不要了|不用[取拿挑递送]|跳过|都不要|[选要]哪|什么颜色|什么名字|名字|颜色的|我就站|太近|这么近|这么远|那么近|修理|修好|换把|买|丢|弄坏|打开|[帮叫]我想|都别|不着急|没说|[别不]拿",
        r"(?:do not|don't|never|i forbid|i refuse|not telling|won't|was asked|can't|no (?:more|thanks)|won't be|no longer|next time|eventually|next week|later|tomorrow|someone else|somebody|you or me|me or you|dare|my friend|the woman|the boy|the girl|my brother|my sister|for him|for her|for them|to him|to her|to them|don't want|unless|might|did i|was i|if (?:i|you|she|he|it|we|that|the)|when (?:i|you)|what (?:if|colour|color|size|time)|which|why|how to|so close|too close|that close|so far|that far|i've got|i already|already have|i own|i have|i like|i love|colour of|color of|stand here|am standing|bought|lost|is it|was it|wasn't|last (?:night|time)|cancel|red (?:skies|sky|car|coat)|blue (?:skies|sky|car|coat)|rather than|isn't|is not|not the|forget the|is mine|it's mine|as opposed to)"),
    "task_request": pair(
        r"(?:帮[忙我]|你|梅|劳驾|请|现在|拜托|能|试|要不|能否|先|就|带我|带路|领我|替我|引我|送我|陪我|给我|我想|我更想|麻烦|咱们|改成|换成|要你).{0,24}(?:生火|生[个一团堆把]|烧|把[炉柴木这那火]|火|柴|点|炉|出去|出[这屋去]|到[外门]|门[外口前旁边那]|到大门|外面|屋外|门口|出口|出去|出屋|出门)|"
        r"(?:生火|门[外口边前]|木柴|柴火|炉子|出[去屋门]).{0,16}(?:[试点生燃烧]|好吗|行吗|可以吗|去吧|吧|嘛|好不好|先|等我)|"
        r"^(?:点|生|领|走到|走去|去[趟下]?|带|到|送|引).{0,9}(?:火|木柴|门口|外[面头边]|出口|门前)",
        r"(?:can|could|will|would|mind|mei|go|try|want|i'd|i need|you|show me|help|guide|lead me|how about|please|walk me|go|head|take me|we|let's|trying|instead|rather|chance).{0,43}(?:light|ignite|start|lit|burn|catch|burning|going|fire|stove|door|exit|outside|way out|take me out|lead me out|to the door)|"
        r"^(?:light|start|build|make|ignite|go|head|walk|take me|bring me|lead|guide|escort|try|turn on)"),
    "task_switch": pair(
        rf"(?:不用|先不|别|不[要必用]|暂时|算了|借伞|取消|没必要|先放|留着|待会|等会|改[成叫]|两把|红的|蓝的|[我要那]把|伞|这事).{{0,20}}{ZSTOP}.{{0,12}}(?:你|梅|请|我要|我想|现在|能|帮|麻烦|试试|先|可以|去趟|走到|领我|带我|引我|送我|给我).{{0,18}}(?:火|炉|柴|木头|门口|外面|出口|出去|出屋|带我|外头|门边)|"
        rf"(?:换成|改为|还是|先去|先帮|先试|你试试|我想|你去|要你).{{0,18}}(?:点火|生火|去门口|门口|点[燃着]|炉火|柴|烧[起个上])",
        r"(?:umbrella|brolly|one|them|those|that|both|now|they|neither|forget it|i'll take|i'll get|i'll grab|instead|choose|pick|decide|no thanks|choice|red|blue|later|now).{0,48}(?:you |please |can |mind |could |would |rather |let's |let us |try |how about |lead |guide |show |walk |take |go |light |start |get |see if |head |make ).{0,44}(?:fire|stove|light|lit|burn|wood|logs|door|outside|way out|out of|exit)"),
    "immediate_no": pair(
        r"撤回|撤销|作废|不算|取消|放弃|就别|先不[要用管拿取去送]|别拿了|我自己来|跳过|打住|停下|别碰|我不需要|我不要|就算了|不麻烦你|放着吧|先放一边|不想借|不用麻烦|不麻烦|不带了|不打伞|不想要|我就不|[这两那]把.{0,7}(?:都不要|不想要|先算了)|留在原地|放回去|留那|回去吧|别去了",
        r"(?:abort|abort it|stand down|withdraw|undo|stop(?: it| moving| walking| now)?|don't bother|didn't mean|cancel|leave it alone|back off|drop it|won't (?:be needing|need|be taking)|no need|don't need|never ?mind|call it off|no thanks|forget it|no umbrella|neither|scrap|stay put)"),
})

PHRASES.update({
    "real_exclusion": pair(
        r"(?:排除|去掉|除[了去]|[红蓝].{0,7}除外|剩下那把|另一把|别的那|避开|非[红蓝]|选不是|拿不是|给我不是|要不是|不[是要][红蓝].{0,7}那一?把)",
        r"anything but|except|aside from|other than|exclude|rule out|excluding|that isn't|that's not|different from|but the|the one not"),
    "direct_fetch": pair(
        r"帮忙?[借拿取递送挑]|拿给|递给|请|借我|给我|帮我|麻烦|我要|我想|我选|我用|拜托|劳驾|[近远边头].{0,5}(?:就好|就行|就成|给我|那个吧|可以吗|优先)|这头的|那头的",
        r"bring|grab|go for|pick up|pass|hand|fetch|give me|take|have|please|i'd|i'll|i want|i choose|for me|would you|i'm after|i would|i will|sounds good|go with"),
    "non_weather": pair(r"名字|名[字称]|叫什|怎么[念读]|哪里|在哪|哪儿|邮局|多重", r"random question|post office|nearest town|what is it called|does .{1,10} have a name"),
    "negate_both": pair(r"(?:[红蓝]|[左右]).{0,20}(?:[红蓝]|[左右]).{0,7}(?:都[别不]|两把不|也不要|也不拿|我都不|算了吧)|都不用|都不要|我不需要", r"(?:forget|skip|leave) .{0,10}(?:red|blue).{0,10}and|neither|both|not either|i don't want|not interested"),
    "effort_stop": pair(
        r"不要了|不想[借要带拿]|不用[拿取带借给挑递]|不[再要]用伞|算了|打住|别拿|就不|别操心|不麻烦你|不用了|别管|已经|我自己|在哪里|我能|你能不能[看问]|不需要|你[不别]给|拒绝|让我[来去]|改天|[一稍]会儿|别人|说你|没叫你|别给|不选",
        r"i'll do it|i don't need|i don't want|instead of|stop|never mind|don't get|don't bring|don't pick|nobody|narrator|whether|which|why|i (?:have|had|was)|are you|cancel|no thanks|have my own|i didn't|i wouldn't|report|you said|tell me|i wonder|where is|is (?:either|there|it)|the tip"),
    "save_walk": pair(
        r"不[必用].{0,7}(?:那么远|那么多|太远|太多)|省[着得].{0,6}(?:多|来回)|别.{0,3}跑远|走[的得]最少|省[点了]?你|不用.{0,8}多走|不用.{0,7}跑.{0,4}远",
        r"saves? you|spares? you|don't have to|least (?:walking|effort)|don't go any (?:farther|further)|shorter walk for you|fewest steps for you"),
    "real_stop_job": pair(
        r"别的事|从前|你敢|不准|禁止|别给我|[不别]要?(?:带|点|生|开)|开门|开[扇个下]门|门打开|我能|我可以|我刚|我自己|先别动|先停|说过|上一回|故事|以前|自己能|去取柴|捡柴|取木头|怎么[生点]|听到|听见|等我",
        r"forget it|stop|don't go|don't lead|don't light|don't start|don't take me|no fire|tell me|do not|dare|forbid|never|sign|reads|watched|try not|close|open|should i|can i|could i|wood for|(?:get|fetch|pick up|bring|chop|gather|carry|collect|grab) (?:the |some |those |more |these |that )?(?:wet |damp )?(?:firewood|logs|wood)(?! (?:burning|started|going|lit|to burn|to catch))|i saw|dreamt|watching|when i|if it rains|myself|what would|who|imagine|before you|permission"),
})

PHRASES.update({
    "speech_object": pair(
        r"(?:(?:你|他|她|我们|有人|他们|那人|朋友|老板|路人|大家|同学|小梅|梅|人家)(?:当初|还|都|曾经?|也|刚[不还]{0,2}|刚自己|刚刚?|有[次回]|本来|现在|在|刚才|之前|昨晚|昨天|好像|大概|咋|怎么)?(?:问[我你]|说|提起|讲|喊|告诉我|叫人|讨论|争论)|"
        r"(?:上[回次]|前天|有回|曾经|头一次|那会儿|还记得|以前|之前|昨晚|昨天|当年|记得).{0,18}(?:[选挑借拿递带说]|[红蓝]|生火|火|门|顺手)|有[一两]个要|他俩|一个要|曾经|我以前|早知道|听人说|从前)",
        r"(?:(?:he|she|they|you|someone|my friend|a man|kid|innkeeper) (?:once |just |actually |were |already |used to |had |was |always )?(?:said|asked|told|reckons?|suggested|said|yelled|called|shouted|says|wants|would like|wanted)|"
        r"(?:woman|man|he|she|they|boy|kid|girl|friend|guide|someone|guy) (?:will|is|would|can|must|asked|went|wanted|wants|should|has|is going to|took|brought|chose|was)|say the word|i forbid|according to|overheard|earlier you|i remember|i recall|last time you|you were saying|you said|the sign|narrator|loading screen|a story|(?:[a-z]+) (?:told me|told you|said to|says to)|wasn't there|was there|i used to|they want|my friend's got)"),
    "tail_redo": pair(
        rf"(?:[刚才]{{1,2}}|上[个一]|先前|刚刚|之前).{{0,14}}(?:不算|说错|作废|收回|换掉|点错|选错|改掉|讲错|搞反|口误).{{0,12}}(?:再|换|改|选|挑|用|要|来|[拿借递]|给我).{{0,6}}{Z_COLOUR}|"
        rf"{Z_COLOUR}(?:伞|那把|那边)?.{{0,7}}(?:不要|不用|放着|不算|撤[回销]|换掉|先不).{{0,12}}(?:改|换|选|要|拿|挑|给我).{{0,6}}{Z_COLOUR}|"
        rf"(?:选|改|换|就定|我要|先来|要拿|给我拿|就用){Z_COLOUR}.{{0,7}}(?:撤回|别管|撤掉|换掉|忘[了掉]|收回|取消).{{0,6}}(?:上|刚|前|原)|"
        rf"{Z_COLOUR}(?:伞|色|的)?[，。,. !].{{0,5}}(?:刚|之前|上次).{{0,4}}(?:说错|讲错|报错|弄错|误选|点错|搞反)|"
        rf"(?:说错了?|换掉|报错|我改口|就定|不对|哎不).{{0,18}}{Z_COLOUR}.{{0,10}}(?:吧|定了|才对|就好){TAIL}",
        rf"(?:i meant|i mean|(?:forget|ignore|disregard) what i said|did i say|scratch that|changed my mind).{{0,48}}"
        rf"(?:go for|pick|take|have|give|bring|i mean|i meant|actually|sorry|choose|make|change|red is|blue is).{{0,9}}{E_COLOUR}|"
        rf"(?:(?:i meant|i mean|i'll take|i'd like|give me|go for) (?:the )?{E_COLOUR}.{{0,15}}instead|{E_COLOUR} (?:is|was) (?:the one|what) i want)|"
        rf"(?:leave (?:that|it) there|forget that|not that one|not (?:the )?(?:red|blue)).{{0,16}}(?:{SHADE_E}).{{0,17}}{E_COLOUR}"),
    "switch_out": pair(
        rf"(?:先不|不[用要借拿]|取消|先别|暂时不|算[了啦]|不用生|不要[红蓝]|回来再说|不点|等会再|生火吗|改[成为]|伞[先就不]|伞[都全]|还没想好|我再想想).{{0,32}}{ZSTOP}.{{0,14}}"
        rf"(?:[去走]趟?|走到|领我|带我|带路|送我|引我|往|先到|上|陪我|出).{{0,5}}(?:门[口那前外边]|大门|出口|外面|出去|屋外)|"
        r"^(?:请你|你|梅|你先|请|先|直接)?(?:走到|去趟|去|跑到|跑去|站到|先到|到|去一趟).{0,4}(?:门口|门外|大门|出口).{0,6}等[我一下]",
        rf"(?:can|could) i get you to (?:go|lead|take|walk|head|show|escort|guide).{{0,26}}(?:{E_DOOR}|out)|"
        rf"(?:i'll (?:grab|choose|pick|take|get|decide)|neither|skip|forget|not now|leave|hold off|instead of|no need|no umbrella|later|the fire|that fire|not that one|that can wait).{{0,52}}(?:go|show|take|guide|walk|head|lead|bring|come|instead).{{0,24}}(?:{E_DOOR}|me out)"),
    "switch_heat": pair(
        rf"(?:取消|不[用要管借拿去出]|暂时不|待会|不急|先别|算[了啦]|先放|别[管拿]|不去了|不走|门.{{0,6}}等下|先不|别选|先放|先不拿).{{0,28}}{ZSTOP}.{{0,20}}(?:帮|你|能|去|想|试|替我|麻烦|把|来|先).{{0,12}}(?:点[燃火着炉柴上]|生[团个堆]?火|炉火|火点|[烧取]暖|烧[个起上])[^{ZSTOP[1:-1]}]{{0,8}}|"
        r"^(?:试试看|要不|不然|试试|要不要)?(?:试[试着]?看?)?(?:能不能|可不可以)(?:把|帮我).{0,9}(?:柴|火|炉).{0,6}(?:点[燃着起上]|烧[起上])",
        rf"(?:neither|leave|don't bother|let's not|instead|forget|no umbrella|no need|rather|hold off|pick one later|when i'm|the door|not going).{{0,58}}"
        rf"(?:get|can|help|you|need|please|start|try|let's|light|warm|make|rather|see if).{{0,37}}(?:{E_FUEL}|burning|lit|on fire)|"
        rf"(?:think you|see if you|any chance|is there any chance|could you|can we).{{0,18}}(?:coax|light|ignite|start|get).{{0,31}}(?:{E_FUEL}|burning|lit|fire)"),
    "switch_block": pair(
        r"别[再去].{0,4}(?:点|生火|门口)|[别不](?:要|让|带|帮我|替我|给我|让你|再)?(?:去|来)?(?:带我|点火|生火|走到|走去|上门)|门.{0,5}(?:打开|开开)|[开关锁].{0,4}门|禁止|不准|千万|我自己|我能[去点走]|我可以|假[如设]|如果|打住|算了就|待这|等下再|别动|我到时候|告诉我|听别人|有人说|你[说讲]过|假设|你刚刚说|为什么|怎么[点走生]|你[敢看]|[明后]天|说着玩|[他她]说|故事|牌子",
        r"no need (?:for you )?to|would rather you|didn't|wouldn't|not to|don't bother (?:going|to go|lighting|to light|starting|to start|making|to make)|who|why|did you|reads?|watch(?:ed|ing)|claimed|someone|they said|said to|overheard|i saw|do not|don't (?:take|lead|show|light|start|go|make|guide)|not allowed|used to|would have|imagine|never|cancel everything|tomorrow|hypothetical|tell|if i|if the|if it|if we|heard|stop|open|close|lock|later on|forget it|how do|how can|should i|i wonder|carry the wood|get some firewood"),
})

PHRASES.update({
    # Two referents occur in speech about a change. Anchor on the
    # independent request, not on the most frequent or last noun.
    "tail_self": pair(
        r"(?:[，。！？,?! ]|可是|不过|还是|就要|就用|帮我|给我|改成|请|麻烦|带上|指的?是?|只要|想要?|递|选|拿|挑|用|往).{0,7}(?:我[这那][边头儿侧]|在我[旁边]|我脚边|我手边|挨着我这|离我[最近]|我这[里儿]|靠我[近点])(?:的|这|那|一|雨|把|那个|那边|这头|[，。,！!]|给我|吧|就|$)",
        r"(?:but|so |could|can|would|please|i'd|give|i want|i'll|i would|i need|i mean|for me|pick|fetch|bring|hand|pass|choose).{0,36}(?:right here|here by me|close to me|closest to me|nearest to me|near me|nearer to me|closer to me|by me|on my side|where i'm standing|next to me)"),
    "tail_actor": pair(
        r"(?:[，。！？,?! ]|可是|不过|还是|就要|就用|帮我|给我|改成|请|麻烦|指的?是?|只要|想要?|递|选|拿|挑|用|往).{0,7}(?:你[这那][边头儿侧]|你脚边|你手边|离你[最近]|你那[里儿]|靠你[近点])(?:的|这|那|一|雨|把|[，。,！!]|给我|吧|就|$)",
        r"(?:but|so |could|can|would|please|i'd|give|i want|i'll|i would|i need|i mean|for me|pick|fetch|bring|hand|pass|choose).{0,36}(?:over there|close to you|closest to you|nearest to you|near you|nearer to you|closer to you|by you|on your side|where you're standing|next to you)"),
    "spare": pair(
        r"另一把.{0,4}留|[你我]那[边头].{0,4}留|[你我][那这][头边].{0,8}(?:就|吧|不要|留|放|不用动|不拿|别动)|我还是|你要是愿意|要是方便|就[帮给]|[给拿递]我|我想|[得的]费事",
        r"i know|can you|give me|could you|keep the|save the|i'd like|i want|it would be|it'd|i would like|i prefer|i meant"),
    "social": pair(r"大家好|好久不见|你好呀|我来[啦了]|早上好|嗨喽|晚上好|你[好早]|下午好", r"hi|hiya|hello|hey|good morning|good evening|good afternoon|greetings"),
    "ask_humor": pair(r"笑话|[搞逗]笑|来[一个点]{1,2}段子|开[个点]玩笑", r"joke|laugh|something funny"),
    "nondirect": pair(
        r"(?:我|大家|小时候|天[啊呀]|你看|我们).{0,8}(?:今天|小时候|没想到|真是|以前|想起来|记得|想起|这地方|总算)|[我你]爸|昨[晚天]|回忆|远看|看.{0,6}还以为",
        r"i can't believe|can't believe|odd how|seems? quiet|it's (?:so |really |pretty )?(?:quiet|strange|weird|odd|funny|crazy|nice|lovely|beautiful)|looks like|why'd|how come"),
})

PHRASES.update({
    # Preserve the direction of a replacement and the subject of a
    # "no more walking" constraint. Neither is an unconditional stop.
    "replace_last": pair(
        rf"{Z_COLOUR}.{{0,24}}(?:啊呸|口误|说错|改口|不对|重新选|还是(?:选|给我|拿|要)|定[了下]|诶就|就定|我要的是|那我选|可我(?:想|偏)|不过我(?:要|想)|我要[换用]).{{0,15}}{Z_COLOUR}|"
        rf"{Z_COLOUR}.{{0,22}}(?:选[了定]?|就要|还是要|换成|改成|就用|就拿|就借|改拿|改要|改选|改用|还想用|我还是[拿想挑选用要]).{{0,4}}{Z_COLOUR}.{{0,8}}(?:[吧啦]|[定说]了|就行|就好|好了|没错){TAIL}",
        rf"{E_COLOUR}.{{0,58}}(?:(?:but |actually |sorry |wait |rather |i'll |let's |could i have |make it |i mean |no[,]? |i'd like |i meant |i really want ).{{0,18}}{E_COLOUR}|{E_COLOUR} it is)|"
        rf"(?:instead of|leave that there|forget that|on second thought|my mistake).{{0,25}}(?:{SHADE_E}|i(?:'ll| would| want)|switch|change).{{0,11}}{E_COLOUR}"),
    "replace_first": pair(
        rf"{Z_COLOUR}.{{0,18}}(?:之前|先前|刚才|前面|上次|原来).{{0,9}}{Z_COLOUR}.{{0,7}}(?:说错|当我没|选错|不要|别管|算了|别当真|不算)",
        rf"{E_COLOUR}.{{0,25}}(?:instead of|rather than|in place of|not|forget|not like) (?:the |that )?{E_COLOUR}"),
    "question_pair": pair(
        r"哪[个把种边款]|选啥|什么[颜色款]|(?:红|蓝|左|右).{0,6}(?:还是|或者|好呢|好[啊呀嘛]).{0,10}(?:蓝|红|左|右).{0,5}(?:好[啊呢嘛]?|呢|[？?])|纠结|犹豫|拿不[准定]|记不清|选不出",
        r"which|what (?:colour|color|one)|or the|(?:red|blue|left|right) or|between|can't decide|can't tell|haven't decided|back and forth|as last time|other day"),
    "spatial_contrast": pair(
        r"另一把.{0,5}留|你那[边头].{0,5}留|我[这那][边头].{0,6}留|留在那|愿意[多少]走|还是想|还是给|选我|挑你|我这[边头]|你那[边头].{0,3}放|我说的是|我的意思|我指的?是?|我为准|以你为准|在我[旁边]|靠我这[头边]|挨着[我你]|身旁这把|你跟前|我跟前|离我更?近的|离你更?近的",
        r"but (?:i|can|could|would|you)|actually (?:i|can|could|would)|prefer|nearer to|by (?:you|me) instead|one over here|give me (?:the )?one (?:closer|by|near)"),
    "only_effort": pair(
        r"(?:给|拿|挑|选|递|借|带|那把|一把|来个|就近).{0,14}(?:别跑远|不用走远|不用多走|不必多走|少走|少跑)|"
        r"(?:不要|别|不用|不必)[走跑]远.{0,12}(?:拿|挑|给|选|借|带|那把)",
        r"(?:get|fetch|bring|take|hand|give|choose|pass).{0,30}(?:don't go (?:any )?f[au]rther|no need to (?:walk|go) (?:all|that|so)|no extra walking)|"
        r"(?:don't go any f[au]rther|no extra walking).{0,26}(?:get|fetch|bring|take|hand|give|choose|pass)"),
    "if_okay": pair(
        r"如果(?:方便|不麻烦|你没[有空]|可以的话)|要是(?:你方便|方便|可以|不麻烦|你愿意)",
        r"if (?:you (?:don't mind|can|would|could)|possible|that's (?:alright|okay|ok|fine)|it's (?:ok|fine|all right|up for grabs|all the same)|that works|the .{0,24} (?:is|are) (?:fine|okay|ok|alright))"),
    "natural_pick": pair(
        rf"(?:[给递借拿选]我|帮我|我要|我选|我就选|我选定|我想[用要拿借]|[借拿]给我|拿来给我).{{0,10}}{Z_COLOUR}|{Z_COLOUR}.{{0,8}}(?:给我[吧啦嘛]|拿给我|借我|就行|就好)",
        rf"(?:i'd (?:quite |really |actually )?like|i'll (?:take|have|go with)|give me|may i have|can i (?:have|take)|could i have|i want|i choose|please (?:get|bring|pass)|go for).{{0,16}}{E_COLOUR}|"
        rf"{E_COLOUR}.{{0,14}}(?:for me|can i have it|could i take it|i'll have that)"),
})

# Authority matters before slot ranking. Repeating a command as a quote,
# asking about a rule, and revoking consent must stay inert even when the
# quoted command has a perfect colour / action / spatial match.
PHRASES.update({
    "denied_authority": pair(
        r"(?:(?:我[可并又才还真也都]{0,3}|根本|明明|谁也?|从来|完全|压根儿?)?(?:根本|并|可|从来|压根)?[没不未](?:有|曾|有过|会|需要|打算|想|曾经|肯|敢|应该|愿意|允许)?"
        r"(?:让你|准你|许可|允许|委托|同意|叫你|托你|让您|拜托你|授权|同意|命令|说[要过]|答应|要求)|"
        r"(?:明明|之前|刚才|刚刚|我都|我说)[说叫让请过你得了]*[别不](?:要|用|去|允许|该|准)?(?:去|再|帮我|给我)?(?:拿|挑|带|给|选|借|生火|点|开|递|动|往|走|跑|去)|"
        r"不准你?|绝对不|禁止|不许你?|别擅自|谁让你|别自作主张|不可以[你拿取带挑拣]|你无权|谁[叫允]许?你|不打算|可以不(?:把|[挑选带拿给去让帮动往递走借点]|生火))",
        r"(?:(?:i|we) (?:have |had |really |ever |actually |certainly |definitely |surely |just )?(?:didn't|haven't|hadn't|never|did not|don't|wouldn't|would not|do not|won't|can't|cannot|couldn't|shouldn't)"
        r" (?:ever |even |actually |really )?(?:ask(?:ed)?|tell|told|authori[zs](?:ed?|ing)|say|want|mean|like|need|allow|expect|intend|suggest|let|give|go|take|choose|bring|pick|make|start|fetch|hand|light|get)|"
        r"(?:nobody|no one|none of us) (?:said|requested|ever|told|wants?|asked|would|should|let|may)|"
        r"(?:(?:you |we |they |i )?(?:aren't|are not|ain't|weren't|not|never|wasn't|isn't) (?:ever )?(?:allowed|permitted|supposed|authori[sz]ed|meant) to)|"
        r"(?:you|we|he|she|they) (?:wouldn't|would not|shouldn't|should not|may not|must not|mustn't|cannot|can't|can't just|dare not) (?:go|take|choose|bring|pick|make|start|fetch|hand|light|be|carry|get)|"
        r"forbidden|i forbid|without (?:my |any )?permission|you have no right|who (?:said|told|allowed|asked|wants) you)"),
    "reported_clause": pair(
        r"(?:听说|可听到|听到有人|据说|还记得[我你他她]|[别人男女客同老外生朋孩妈爸爹娘哥姐男女友学板伙牌他她师妹弟客主][人家伴生物]?|那[人个]|故事里|说书人|标语|日记|教程|你刚才|你昨天|上一轮|上一次|你[是自]己?|朋友|旁白|路人)"
        r"(?:会|刚才|已经|当时|总是|明明|只|一直|好像|原来|之前|曾经?|原本|跟我|都|刚|不是|还|不还|好像|正|本来|当初|现在|叫人|过来|刚刚)?"
        r"(?:说[过要的了让你]|说[给拿借选带点]|喊[我你]|叫你|问过|让我|叫我|让你|想让|写[着的过]|告诉|想要|要[帮给拿选带走]|让[他她])|"
        r"听说你|[木招标告门牌]牌.{0,5}(?:写|说)|写着|刚[才刚]?(?:自己|不还|还不是)说|"
        r"(?:[我你]还?记得|以前|曾经|上[回局次]|昨[天晚]).{0,5}(?:我|你|他|她)?.{0,3}(?:叫你|说你|让你|想让|以为|想要|你想|你要)|"
        r"问[问下].{0,5}(?:怎么|会不会|是不是|如何)|(?:猜|看看|告诉我|知道)[我你他她]?(?:会不会|能不能|想不想|怎么|如何)|[他她]要.{0,4}(?:拿|借|选|带|帮|生火|给|去|点|挑|往|走)",
        r"(?:(?:he|she|they|somebody|someone|something|everybody|anyone|that guy|the lady)(?:'ll|'d| will| would| could| shall| is going to| might| wants?| has to| said| asked)|"
        r"(?:asked|told|said|promised|ordered|tells|asking|ask|tell|let|said for) (?:her|him|them|me|you|someone|everyone|anyone|my friend|that man|your friend) (?:to|can|could|would|will|should|had to|have to)|"
        r"(?:i said|i heard|i told|we said|they said|she said|he said|i remember) (?:you|she|he|they|it|we|when)|you were (?:supposed|going|meant) to|"
        r"(?:remember when|what happens|what about|what if|why would|why should|how would|how do|how would|what will|can you tell me if|how can|suppose|imagine|say i|if someone|in the event|if you were)|"
        r"(?:the |a )?(?:sign|note|label|rule|book|page|tip|message|card|instruction|post|prompt|voice|guide|owner|narrator|captain|teacher|screen) (?:told|asked|says|reads|said|instructed)|"
        r"(?:yesterday|last night|the other day|last time|formerly) (?:you|she|they|i|we)|"
        r"we could (?:take|go|pick|choose|get|make|start|bring|go|head|light))"),
})

PHRASES.update({
    "clear_restart": pair(
        r"(?:[，。？！!?,;]|但是?|可是|偏要|不过|所以|那就).{0,9}(?:我[偏还就只非]?[想要选用]|给我|拿[红蓝]|就拿|要的[是就]|麻烦你|请你|我指的).{0,10}(?:[红蓝左右]|靠我|离我|最[方轻省容])|"
        r"不想让你.{0,6}(?:跑远|费劲|辛苦|麻烦|多走).{0,14}(?:帮我|就拿|挑|拿你)",
        r"(?:(?<=[,.!?]) *|(?:but|so|actually|now) )(?:so |then |actually |now |just |please )?(?:bring me|get me|give me|let me have|the (?:one|umbrella) i want|i want|i'll have|i'll take|let's go with|i'd like) .{0,18}(?:red|blue|left|right|the other)|"
        r"(?:i'll have|i'll take|i want) .{0,14}(?:red|blue|left|right).{0,12}(?:who cares|no matter|whatever)"),
})


def compose(key, role, delta, last, first, score, hit):
    named = last("red blue left right")
    colour = last("red blue")
    side = last("left right")
    here = last("actor_loc player_loc here near far cost")
    object_word = last("noun one")
    target = last("fire door")
    neg = last("stop nope wait neg")
    no = key == "cancel"
    empty = key == "none" or key == "unknown" or key == "clarify"
    aside = key == "hello" or key == "joke" or key == "breakfast" or key == "forecast"
    live = not no and not empty and not aside
    choice = named > 0 or here > 0 or role == "relative" or role == "named" or object_word > 0
    # An utterance about a command has no authority to issue it.
    if (hit("denied_authority") or hit("reported_clause")) and not hit("clear_restart"):
        if no:
            if hit("metatalk") and not hit("explicit_stop"):
                return "none"
            return key
        if (hit("denied_authority") and not hit("quote") and not hit("metatalk") and (hit("immediate_no")
            or hit("negative_action"))):
            return "cancel"
        return key if aside or empty else "none"
    if ((no or (live and named == 0)) and hit("nondirect") and not hit("negative_action")
        and not hit("decline") and not hit("explicit_stop") and not hit("immediate_no")
        and not hit("declined_item") and not hit("direct_fetch") and not hit("task_request")):
        return "none"
    if hit("metatalk"):
        if no and hit("immediate_no") and hit("explicit_stop") and not hit("speech_object"):
            return "cancel"
        return "none"
    if hit("quote"):
        return key
    if last("continue") > 0:
        if hit("ask_humor") and not hit("negative_action") and not hit("speech_object"):
            return "joke"
        if not hit("new_place") or not hit("switch_out"):
            return key

    # Keep both ends of a correction. "Blue instead of red" has
    # the same result as "instead of red, blue" with the opposite slot order.
    pair = (last("blue") > 0 and last("red") > 0) or (last("left") > 0 and last("right") > 0)
    edited = named > 0 and hit("another_choice")
    willing = named > 0 and hit("current_choice")
    fresh = named > 0 and edited and (willing or last("repair") > 0)
    corrected = named > 0 and (hit("tail_redo") or (pair and hit("replace_last"))) and not hit("negate_both")
    if named > 0 and (colour == 0 or side == 0) and not hit("third_party") and not hit("prohibited"):
        if (pair and hit("question_pair") and not live and not no and not hit("real_question")
            and not hit("negative_action")):
            return "clarify"
        once = ((colour > 0 and last("red") == first("red") and last("blue") == first("blue"))
                or (side > 0 and last("left") == first("left") and last("right") == first("right")))
        if (pair and once and hit("replace_first") and not hit("negate_both") and not hit("withdraw_end")
                and not hit("question_pair") and not hit("speech_object") and not hit("negative_action") and not hit("negated_set")):
            if colour > 0:
                return "blue" if colour == last("red") else "red"
            return "right" if side == last("left") else "left"
        if (empty and hit("if_okay") and hit("natural_pick") and not hit("negative_action")
            and not hit("speech_object") and not hit("new_exclusion") and not hit("immediate_no") and not pair):
            if colour > 0:
                return "red" if colour == last("red") else "blue"
            return "left" if side == last("left") else "right"
    if no and hit("withdraw_end") and not hit("real_exclusion") and not corrected:
        return key
    if hit("speech_object") and not corrected and not fresh:
        if (live and not (not hit("speaker_guard") and (hit("direct_fetch") and hit("explicit_edit")
            or hit("spatial_contrast") and hit("redirect")))):
            return "none"
        return key
    # A refusal may target the old offer, followed by an independent task.
    if (hit("switch_out") and not hit("switch_heat") and hit("new_place") and not hit("switch_block")
        and not hit("speaker_guard")):
        return "exit"
    if (target > 0 or role == "wood" or role == "exit") and not hit("switch_block"):
        if not live or hit("task_switch") or hit("declined_item"):
            if hit("switch_out") and not hit("switch_heat"):
                return "exit"
            if hit("switch_heat") and not hit("switch_out"):
                return "wood"
    if (target > 0 or last("go light") > 0 or role == "wood" or role == "exit") and hit("task_request"):
        switch = hit("task_switch") and hit("declined_item")
        if (not live or switch) and not hit("unsupported") and not hit("third_party") and not hit("declined_job"):
            move = hit("new_place")
            heat = hit("new_heat")
            if (move or heat) and not (hit("telling") or hit("speaker_guard") or hit("real_stop_job")):
                if ((switch or (not no and not hit("hard_reject") and not hit("deny_new_task")
                    and not hit("job_condition")))):
                    if move and heat:
                        return "clarify"
                    return "exit" if move else "wood"

    if (neg > 0 or no or empty or role == "cancel" or choice) and hit("end_refusal"):
        if hit("speech_object") and not hit("withdraw_now") and not hit("withdraw_end") and not hit("immediate_no"):
            return "none" if not no else key
        if not corrected and not fresh and not (live and (pair or (last("fire door") > 0 and hit("new_task")))):
            if not live or hit("immediate_no") or not hit("past_voice"):
                return "cancel"

    if named == 0 and target == 0 and (empty or aside or (no and neg == 0)):
        if hit("social") and last("request ask query") == 0 and not hit("non_weather") and not choice:
            return "hello"
        if no and hit("nondirect") and not hit("immediate_no") and not hit("negative_action"):
            return "none"
        if (hit("ask_humor") and not hit("negative_action") and not hit("speech_object")
            and not hit("information_only")):
            return "joke"
        if no:
            return key
        if hit("laugh_request"):
            return "joke"
        if (hit("ordinary_question") and not hit("weather_ask") and (empty or hit("non_weather"))
            and (not choice or (hit("non_weather") and not hit("direct_fetch")))):
            return "unknown"
        if hit("weather_ask") and last("ask query tomorrow forecast") > 0 and not hit("past_voice"):
            if not hit("negative_action") and not hit("decline") and role != "breakfast":
                return "forecast"

    if (corrected and (not hit("negated_set") or (not pair and hit("tail_redo")))
        and not hit("withdraw_end") and not hit("third_party") and not hit("negative_action")
        and not hit("question_pair") and not hit("prohibited")):
        if hit("speech_object") and not hit("natural_pick"):
            return key
        if colour > 0 and side == 0:
            return "red" if colour == last("red") else "blue"
        if side > 0 and colour == 0:
            return "left" if side == last("left") else "right"
    if (hit("only_effort") and hit("save_walk") and not hit("negative_action")
        and not hit("speaker_guard") and not hit("explicit_stop")):
        return "actor_cost"
    if hit("telling") and not fresh:
        return key
    if (empty or no or pair) and hit("speech_without_choice") and not fresh:
        if not hit("withdraw_now") and not hit("negative_action"):
            return "clarify"
    if not choice and not (no or empty):
        return key

    if named > 0 and (colour == 0 or side == 0) and named > target:
        omit = hit("omit_final")
        excepted = hit("new_exclusion")
        if not live and hit("immediate_no") and not fresh and not excepted:
            return "cancel"
        if (hit("third_party") or hit("different_copy") or hit("scope_block") or hit("hard_veto")
            or hit("unsupported")):
            return key
        if not pair and excepted and hit("real_exclusion") and not hit("quote") and not hit("negated_set"):
            if not hit("third_party") and not hit("two_objects") and not hit("report") and not hit("speaker_guard"):
                if colour > 0:
                    return "!red" if colour == last("red") else "!blue"
                return "!left" if side == last("left") else "!right"
        if no or live:
            return key
        if hit("unresolved"):
            return key
        if pair and (willing or excepted or edited) and not hit("negated_set") and not hit("hold_all"):
            if not hit("speech_without_choice") and not hit("real_question") and not hit("negate_both"):
                if (omit and not live or edited and named > last("or both")) and not hit("reference_block"):
                    if colour > 0:
                        if omit:
                            return "blue" if colour == last("red") else "red"
                        return "red" if colour == last("red") else "blue"
                    if omit:
                        return "right" if side == last("left") else "left"
                    return "left" if side == last("left") else "right"
        if not live and not pair and willing and not hit("strict_veto") and not hit("reference_block"):
            if (not hit("unresolved") and not hit("hold_all") and not hit("speech_without_choice")
                and not hit("negative_action")):
                if (not hit("information_only") and not hit("inquiry") and not hit("hard_reject")
                    and not hit("hypothetical") and not hit("prohibited")):
                    if (not hit("conflicting_verb") and not hit("report_frame") and not hit("delayed")
                        and not hit("different_copy")):
                        if colour > 0:
                            return "red" if colour == last("red") else "blue"
                        return "left" if side == last("left") else "right"

    # No name survived. Compare recipient, reference point and walking cost.
    if named > 0 or target > 0 or aside or (not choice and not empty and not no):
        return key
    if (hit("spare") and hit("spatial_contrast") and last("far") == 0 and not hit("speaker_guard")
        and not hit("negative_action") and not hit("withdraw_end") and not hit("question_pair") and not hit("inquiry")):
        if not hit("prohibited") and not hit("explicit_stop") and (live or hit("direct_fetch") or hit("if_okay")):
            if hit("tail_self") and not hit("tail_actor"):
                return "player_near"
            if hit("tail_actor") and not hit("tail_self"):
                return "actor_near"
    if not hit("move_toward") or hit("speech_without_choice") or hit("reference_block") or hit("third_party"):
        return key
    if (hit("hard_reject") or hit("withdraw_now") or hit("withdraw_end") or hit("prohibited")
        or hit("immediate_no") or hit("scope_block")):
        return key
    if hit("speaker_guard") or ((hit("negative_action") or hit("decline")) and not hit("save_walk")):
        return key
    if hit("effort_you") and not hit("effort_me") and not hit("effort_stop"):
        if not live or hit("save_walk"):
            return "actor_cost"
    if hit("effort_me") and not hit("effort_you") and not hit("effort_stop") and not live:
        return "player_cost"
    if not empty or hit("strict_veto") or hit("which") or hit("inquiry") or hit("information_only"):
        return key
    if (hit("negative_action") or hit("delayed") or hit("explicit_stop") or hit("new_exclusion")
        or hit("other") or hit("decline")):
        return key
    if last("far") == 0 and hit("direct_fetch"):
        human = hit("anchor_me")
        actor = hit("anchor_you")
        if human and not actor:
            return "player_near"
        if actor and not human:
            return "actor_near"
    return key
