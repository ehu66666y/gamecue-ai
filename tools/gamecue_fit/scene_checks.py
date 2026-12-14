"""Bounded, bilingual non-action cues for a proposed scene reference.

These expressions can veto a preview or request clarification. They never
name an entity or perform a positive selection. Only the current text enters
the matcher. Expressions ship as fixed source, never loaded from dialogue.
"""
if __package__:
    from .role_rules import RULES, pair
    from .scene_focus import FOCUS
    from .scene_phrases import PHRASES
else:
    from role_rules import RULES, pair
    from scene_focus import FOCUS
    from scene_phrases import PHRASES

# Keep the high-signal constraints shared with the opt-in Grounded policy.
SHARED = ("prohibited", "guarded", "observer", "speaker_guard", "countermand",
          "not_selection", "conflicting_verb", "unsupported", "landmark",
          "different_copy", "description", "real_question", "information_only", "explicit_stop")
GUARDS = {k: RULES[k] for k in SHARED}

GUARDS.update(FOCUS)
GUARDS.update(PHRASES)
GUARDS.update({
    # A self-contained withdrawal may refer to an earlier quoted request.
    # Do not mistake a report of someone else's stop command for a new one.
    "withdraw_now": pair(
        r"(?:^|[，。！？!, ]+)(?:劳驾|请|麻烦|还是|那就|先|你|立即|赶快|赶紧|都|小梅|梅|马上|现在|快|那个|暂时|再|啊|我看|干脆){0,4}"
        r"(?:别继续(?:走|拿伞|取伞|拿|取|递伞|带路|送伞|过来)?(?!说)|(?:不要|不用|别)再?(?:帮我|替我|给我)?(?:去)?(?:取|递|拿|借|带|送|找)(?:雨)?伞|"
        r"(?:都|全|一个|两把|两个|那两把|这两把|它们)(?:都|我)?(?:不用|别(?:拿|取|送|碰)|不要|不想要|算了|不借|不必|放着)|"
        r"等我一[下会]|暂停一下|原地不动|到此为止|先到这吧|放下手头的|取消(?:上一个|刚才的?|之前的?|刚刚的?|前面那[个句]|这个|这次|一切|所有|那个|拿伞|取伞|借伞))"
        r"(?:的|事|活|工作|命令|指令|请求|任务|行动|吧|了|哦|啦|哈|啊|谢谢|谢谢你|呢|儿|一会|了吧|[，。！？!,. ]){0,8}$|"
        r"(?:刚才|上次|之前|刚刚|我.{0,2}说的|把我).{0,18}(?:撤销|撤回|作罢|算了|作废|取消|当(?:我)?没(?:说|问|提|叫)(?:过)?)(?:了|吧|哈|哦|啦|啊|谢谢|[，。！？!,. ]){0,6}$",
        r"(?:^|(?<=[,!;.])\s*)(?:please |ok |mei |can you |could you |i say |you can |just |oh |actually ){0,4}"
        r"(?:drop|ignore|cancel|withdraw|stop|end|skip|abort|scratch|belay|retract|forget|disregard|take back) "
        r"(?:(?:this|your|my|that|the|our|any|last|whole|first|original|second|previous|current|earlier|umbrella|old|prior) ){0,5}"
        r"(?:request|task|idea|order|instruction|plan|command|umbrella|job|errand|business|thing|what i|i (?:even |ever )?asked|everything|[\"“]).{0,42}$|"
        r"(?:^|(?<=[,!;.])\s*)(?:please |mei |just |hey |you can |actually |ok |right now ){0,4}"
        r"(?:(?:don't|do not) (?:continue|proceed|go on|carry on|finish|(?:take|bring|get|fetch|hand|grab|touch|pick|give) (?:me |us )?(?:either|any|both))|"
        r"halt(?: right)?|hold your position|stand down|(?:hold on|hang on|wait)[!. ]+i (?:just |still )?need (?:a|to)|"
        r"i (?:won't|will not|don't need to|don't want to) borrow|i don't need either).{0,40}$|"
        r"(?:said|says|say|told me to) stop (?:and )?(?:so do i|i agree|me too)|"
        r"(?:don't|do not) (?:bring|take|get|fetch|pick|hand|give)(?: me| us)? .{0,28} or (?:the |that )?other(?: one)?[.! ]*$"
    ),
    "redirect": pair(
        r"(?:而是|改成|换成|还是|改要|改拿|但|另外|不过|[，。！,;!])(?:那就|请|现在|先|你|还|再|干脆|我|要|直接|麻烦|给我|帮我|替我){0,4}"
        r"(?:拿|去|带|点|递|生|领|走|挑|选|选中|开|换|改|给|蓝|红|左|右)",
        r"(?:but |instead |and then |[,!.;]\s*|rather |now )(?:could you |you |would you |i |i'll |just |can you |please |then |now |actually ){0,4}"
        r"(?:bring|give|pass|take|fetch|hand|get|light|go|lead|start|walk|switch|pick|want|choose|make|instead|do that|actually|but|red|blue)|"
        r"instead|except|apart from|rather than|other than|and (?:grab|bring|get|choose|go|start|leave|light|fetch|show)"
    ),
    "decline": pair(
        r"作废|不用(?:了|啦|哦|找了|拿了|送了|再|帮忙|去啦)|当(?:我|成我)?没(?:说|提|问|叫|要)|"
        r"(?:先|就)?(?:撤掉|撤销|撤回|取消|作罢|放弃|收回|免了|划掉|算了吧|退掉|退了|不必了|作废|不必去)|"
        r"别帮我(?:拿|带|取|找)|(?:都|也|全都)(?:不必|不要|不拿|不用|别[拿动带管选碰]|不需要)|"
        r"(?:不用|不要|不必|用不着|别|没必要)(?:再|你|给我|帮我|替我){0,3}(?:跑|忙|过来|拿了|借了|取了|去了|送了|带了|去拿)|"
        r"够用|已经有|不缺伞|谢绝|不想借了|借伞.{0,5}(?:算了|取消)|免得麻烦|心领了|谁也别",
        r"(?:i |we )?(?:don't|do not|won't|will not|no longer|never) (?:be needing|need|want)(?! (?:you|to) (?:to )?(?:walk|go|have|take|reach|move|be|stretch))|"
        r"(?:call(?:ing)?|put(?:ting)?|hold(?:ing)?) (?:it |that |this |the whole thing )?off|take (?:that |it )?back|"
        r"don't worry about (?:getting|bringing|fetching|it|the umbrella)|(?:please |just )?leave (?:the|my|that) (?:red |blue )?(?:umbrella|one) (?:where it is|alone|right there|there|in place)|put a pin in|i'll (?:grab|pick|take|get) .{0,12}myself|(?:won't|will not) be (?:using|borrowing|taking)|skip (?:the |that |this )?(?:idea|umbrella|task|whole|both|it)|drop (?:it|that|the request)|i (?:can manage|have my own)|no thanks|not today|let it be|"
        r"leave (?:both|them|it|those|everything)|stay (?:put|where you are|still|inside)|"
        r"(?:forget|disregard|ignore) (?:what i|that|it|i)|changed my mind about|stop (?:bringing|trying|getting|fetching|moving)|"
        r"don't bother|don't trouble|hands off|neither|cancel(?:led|ed)?|abort|withdraw|belay|i'll (?:go without|pass|handle it)"
    ),
    "retelling": pair(
        r"(?:伞|门|木柴|柴火|炉子)(?:都|又|还|今天)?(?:没干|不好用|漏|有点|看起来|好像|真是)|我(?:上回|上次|以前|明明|刚才|原来).{0,9}(?:问过|拿过|借了|还了|看见|用过)|"
        r"(?:昨天|以前|之前|前天|上回|上次).{0,13}(?:问|去过|看见|见过|说过|借了|你让我)|"
        r"^(?:谁|哪个人).{0,12}(?:拿走|把我的|借了|拿了|动了|给我拿走|收走|用了)|"
        r"梦[里见]|做梦|梦到|想象|假如|大概会|昨天晚上|昨晚|上回我们|回忆起|你还记得|"
        r"^(?:我|你)?站(?:在)?[你我](?:边上|身边|旁边|附近)(?:就行|就好|别动)?[。.!！ ]*$",
        r"(?:i|you|he|she|they|we) (?:actually |once |used to )?(?:owned|had|went to|borrowed|saw|held|chose|wore|asked about|took) (?:a |an |the |that |those |some )?.{0,18}(?:blue|red|umbrella|door|wood)|"
        r"is no good|why's|i dreamt|i dreamed|in a dream|what would happen|imagine|i was thinking about|i had a dream|"
        r"^(?:i'm|i am|you're|you are) (?:just |right |standing |sitting ){0,3}(?:near|close to|beside|by|behind|next to) (?:you|me)[.! ]*$"
    ),
    "active_choice": pair(
        r"(?:我选|我挑|我要|我拿|我点的|我想要|给我来|还是要|帮我拿|帮我选)(?:那|这|一把|把|另外|另一|最|离|右|左|蓝|红|你|我)",
        r"(?:i(?:'ll| will|'d)? (?:go (?:for|with)|take|choose|pick|be taking|have|want)|i'm picking|make mine|swap (?:me )?over to|switch to|can i (?:have|take|borrow|get))(?: (?:the|a|that|one|this|red|blue|which|your|either|an|any))"
    ),
    "leave_object": pair(
        r"(?:蓝|红|左|右|手边|旁边|边上).{0,6}(?:别动|别碰|不拿|放那|搁那|留那[儿里]?|放回去|留给|不要了|算了|我不想要)(?:[啊吧了哈啦呢。！!,. ，]){0,4}$|"
        r"^(?:麻烦|拜托|劳驾|请|你|帮我|你来|先|把|将){0,5}(?:那把|这把|一把)?(?:蓝|红|左|右).{0,5}(?:放回|还给|收起|撑开|丢掉|扔掉|保留|留下|留在|放下|归还|留着)",
        r"^(?:mei |please |can you |could you |would you |you |just |go )*(?:hand back|give back|put (?:away|back|down)|set down|return|fold|repair|keep|leave|open|unfold|throw away)"
        r" (?:the |a |that |this |my |your |their )?(?:red|blue|left|right|nearest|closest|furthest|farthest|umbrella)"
    ),
    "choice_issue": pair(
        r"挑不出|手滑发|不知道选|没选好|没挑好|离(?:他|她|他们|她们|任何人|大伙|我们)最|我说的那|另一把[蓝红]|还没想好|没决定|没想清楚|问我一遍|想想再|想想看|纠结|好还是|还在想|拿不准|你来选|我选不出",
        r"that one (?:right )?there|(?:match(?:ing|es)?|goes with) (?:my|his|your)|not decided|undecided|let me think|can't decide|ask me again"
    ),
    "veto_item": pair(
        r"(?:别|不要|不想|别再|别替我|不用)(?:拿|取|给我|带|送|递|借|换|选).{0,6}(?:蓝|红|伞|一把|那把|这把)|伞.{0,6}别拿",
        r"(?:don't|do not|never|stop) (?:go |just )?(?:give|grab|take|fetch|bring|hand|pick|pass) (?:me |us )?(?:a |the |that )?(?:blue|red|umbrella)"
    ),
    "veto_job": pair(
        r"(?:别|不要|不许|严禁|不准|不能|没让|别再|不用|禁止|先别).{0,8}(?:门|火|柴|去|走|点|生|动|出)",
        r"(?:don't|do not|stop|don't you|mustn't|not to|never|no need|shouldn't|forbidden|can't)\b.{0,36}\b(?:door|fire|stove|go|lead|walk|move|light|exit|leave|start)"
    ),
    "barred": pair(
        r"(?:不|未)(?:准许|同意|允许|可以(?!给|拿|帮|带|走|去)|许可)|(?:禁止|严禁|切莫|用不着|别再|不必|别|别给我|千万别|不让|不准|勿|不许|别给|不要|(?<!能)不能)"
        r"(?:再|帮忙|帮我|你|替我|给我|拿着|继续|真|去|把|往|到|先|赶紧){0,5}(?:去|走|点|带|取|找|拿|借|生(?!气)|送|递|碰|出|动|靠近|过来)|"
        r"(?:别|不许|不要|没说|不让|不想让|没让|(?<!能)不能|不必|不该|不需要|别急着)(?!是|是说)[^，。,;]{0,8}(?:门|出口|火|炉|柴)",
        r"(?:never(?! mind)|not allowed|shouldn't|mustn't|must never|prohibited|forbidden|refuse|avoid|don't you dare|stop trying)|"
        r"(?:don't|do not|do nothing|no need|didn't|did not|not to|don't want|rather you didn't|won't|stop)"
        r"(?: (?:ever|you|please|go|to|for|try|even|just|and|actually|need|anywhere|near|by|me|continue|on)){0,7}"
        r" (?:go|walk|lead|move|follow|step|light|ignite|start|make|build|bring|hand|pass|grab|fetch|take|get|touch|pick|choose|give|carry|use|change|switch)(?! (?:far|so far|too far|all the way|out of your way|a step|another step to get|more))"
    ),
    # A refusal names something to leave alone. The complement of that set
    # is not an offer, even when it happens to consist of exactly one item.
    "negative_action": pair(
        r"(?:别(?!人|的|处|是|家|扭|名)|(?<!能)不能|(?<!要)不要|勿|莫|不准|不可以|不许|禁止|严禁|不用|没必要|用不着|无需|不必|"
        r"不想(?:要)?(?:你|让)|(?:没有|从没|没)(?:要|叫|让|要求)|不该|不应该|不让|请勿|不要再|不需要|没人让|没有人让|谁让|什么时候让|哪里让|不许你|不允许|未允许|禁止你)"
        r"(?:你|您|让|急着|真|再|马上|就|现在|忙着|继续|去|来|先|帮忙|帮我|给我|替我|把|那个|也|往|到|为我|出门|赶着|还|试着){0,7}"
        r"(?:拿|挑|捡|选|换|碰|取|带|领|引|借|递|还|动|给|交|搬|带路|扔|揽|伸手|抓|拣|买|找|送|传|点|生(?:一|个|些|点|堆|把|盆|起|上|一堆|一个|着|篝|暖){0,3}火|开火|烧|开门|出门|去门|走到|往外|去外)|"
        r"(?:别|不要|不许|禁止|勿|不准|无需|不必|不用|不能|没人让你|谁让你|没叫你|没让你)(?:再|试着|老是|给我)?把[^，。,;；!?！？]{1,16}(?:动|给|带|取|拿|递|捎|碰|搬|点|烧|送|交)|"
        r"(?:红|蓝|左|右|离[你我]|[你我][身手脚旁跟]).{0,9}(?:别|不要|不必|禁止)(?:再|你|替我|给我|帮我|去){0,4}(?:拿|取|递|带|动|给|送|碰|选|借|挑)",
        r"(?:don't|do not|didn't|did not|doesn't|does not|stop|quit|avoid|no need|never|wouldn't|please not|not to|"
        r"(?:must|can|may|ought|should|will|shall|might) not|mustn't|shouldn't|can't|cannot|needn't|not allowed to|not telling|not asking|not requesting|not authorizing|"
        r"who (?:said|told) (?:you|him|them)(?: could| to)?|why (?:would|should) i (?:ever )?ask|not supposed to|won't|wasn't|weren't|was not|were not|refuse to|would rather you didn't|rather you not)"
        r"(?: (?:please|ever|really|you|even|just|go|again|actually|immediately|also|now|need|want|trying|try|start|continue|ask|asking|to|keep|anywhere|and|me|for|yourself|have)){0,10}"
        r" (?:get|getting|bring|bringing|fetch|fetching|use|using|take|taking|give|giving|choose|choosing|touch|touching|"
        r"carry|carrying|pass|passing|pick|picking|hand|handing|grab|grabbing|return|look for|select|switch|change|"
        r"walk|go|move|lead|head|follow|step|visit|open|light|start|make|ignite|build|burn)"
        r"(?! (?:too far|so far|all the way|far|out of your way|across the room|to the other side|much|any further))"
    ),
    "refusal_only": pair(
        r"^(?:你|我|请|啊|哎|梅|小梅|梅姐|真的|还是|就|暂时|现在|坚决|这个|这次|改成|先|拜托|[，,。 ]){0,8}"
        r"(?:不要|别选|不是|不拿|不想要|不碰|不用|别动|不借|不选)(?:最|更|这|那|你|我|一|把|个|件|离|靠|在|近|远|边|旁|手|脚|身|侧|的|是){0,12}"
        r"(?:蓝|红|左|右|近|远)(?:色|那|这|只|条|件|把|个|边|面|那把|伞|的|了|吧|啦|哈|啊|哦|谢谢|[，。！ ,.!]){0,10}$",
        r"^(?:please |mei |hey |no |i |, |actually |sorry ){0,6}(?:not|don't want|don't need|do not want|skip|no) "
        r"(?:the |a |that |this |one |on |very )*(?:red|blue|left|right|nearest|closest|farthest|furthest)"
        r"(?: one| side| umbrella| please| thanks| after all| today|[.,! ]){0,8}$"
    ),
    "negated_set": pair(
        r"(?:不要|别拿|不是|不选|不想要|都别|都不|不用|不拿|不借|不碰).{0,14}(?:不要|别拿|不是|不选|不想要|都别|都不|不用|不拿|不借|不碰)|"
        r"(?:别|不要|不用)(?:选|拿|给我|改选|换成|改成|取|带|送)?(?:别的|另外|另一|其他)",
        r"(?:no|not|don't|do not|skip|forget|don't want|neither)\b.{0,52}\b(?:no|not|don't|do not|neither|nor|skip|forget)|"
        r"(?:don't|do not|never)\b.{0,54}\b(?:instead of|rather than|the other|anything else)|leave\b.{1,44}\b(?:here|there|alone|where it is|in place)"
    ),
    "narrator": pair(
        r"(?:他|她|它|别人|大伙|我爸|我妈|隔壁|某人|人家|同伴|那位|小[王李明张猫狗]|以前|昨天|回放|图里|上局|当时).{0,14}(?:说|去|有|走|站|让|帮|把|选|拿|点|叫|往|用|选了|喜欢)|"
        r"(?:让我去|我看到|我望见|[我你他她]觉得|看起来|好漂亮|好好看|好重|好贵|有点重|好沉|坏了|破了|漏水|湿了|脏了|不是我的|我有一把|我最?喜欢|我家的|记起来|让我想起|使我想起|谁的|人来人往|谁叫你)|"
        r"我(?:站|在|就站|就在|离你|靠着|住在)|你(?:离我|就在|站在|站我|站得|站这|离得|真是)|"
        r"^(?:(?:啊|喂|哎|嘿|[，,。 ]){0,3})(?:我有|我能|[他她它]的|[他她它]会|今天我|刚才我)",
        r"(?:the |that |a |this |some |my |your )?(?:woman|man|kid|girl|boy|person|companion|stranger|child|villager|friend|npc|dog|cat|guard|sailor) (?:will|would|brings|takes|goes|walks|said|offered|was|is|could|wants)|"
        r"(?:i|we|she|he|it|they|you) (?:[mc]ay|can|could|would|might|must|plan to|intend to|should|ought to|will|almost|already|am|live|are|seem to|like|prefer|have|own|saw|hear|watched|see|found|remember|chose|usually|used to)|"
        r"(?:he'll|she'll|they'll|she|he|they|someone|somebody|i'm standing|i'm going|i'm heading|it would be|can i go|did you|are we|can we go|i'll be right|my favou?rite|would i|go right ahead|thanks for|thank you for|have you seen)|"
        r"(?:said|told|says|asked|asking|wants|likes|wanted|remember|reminds|rhymes|owned|normally|mentioned|describes|shown|quoted|reads|yelled|shouted|used to|is broken|is no good|there's|there is|i am|we were|was|were|had|why would|would it|do i have to|which would|does he|does she|would i|we have|i think)"
    ),
    "unresolved": pair(
        r"第[三四五六七八九十]|旁边那[一把个]|和.{0,4}中间|绿[色的伞]|黄[色的伞]|另外一把[红蓝]|另一把[红蓝]|[你我]和[你我]|离[小老阿][^梅]|^[你我]离[你我]|"
        r"[左右]边.{0,2}还是.{0,2}[左右]|还是[^，。]{0,7}[吗呢?？]|(?:最|更)?好看|不确定|哪种颜色|上次那个|指给|指着|指过|指的那",
        r"the third|everyone|the other (?:blue|red)|green|yellow|purple|which colour|which color|which one should|"
        r"the one i (?:pointed|showed|mentioned)|i pointed|i showed|you and (?:me|i)|me and you|i'm unsure|not sure|"
        r"(?:another|second|different) (?:red|blue)|what if|there (?:please|thanks)|what about both"
    ),
    "delayed": pair(
        r"(?:等一[会下]|等会儿?|等到|稍等|稍后|晚[点些]|待会儿?|之后|一会儿?|天亮|回[头来]|将来|改天|先别|先不要|以后).{0,10}"
        r"(?:再(?:来|去|带|给|递|取|拿|走|把|点|开|找|借|到|动|送|说|选)|才(?:给|去|走|取|拿|能)|以后[你再]|之后[你再])|"
        r"(?:等我|等你|等他|等她|等雨).{0,8}(?:指令|开口|同意|发话|示意|信号|喊|答应|叫你|停了|小点了)",
        r"(?:in (?:a|one|two|three|five|ten|[0-9]+) (?:seconds?|minutes?|hours?|days?|weeks?)|"
        r"not yet|only (?:after|when)|until (?:i|the|it|they|you|he|she)|when (?:i|we|they|she|he|it|the)|once (?:i|we|you|the)|"
        r"wait (?:for (?:me|my|the)|until|till)|later on|later this (?:morning|evening|week)|not (?:right )?now)"
    ),
    "weather": pair(
        r"天气|预报|气象|下雨|暴雨|雨[会还下停天多势点滴大水]|雨.{0,7}(?:停|下|小|晴|大)|天[气会还冷晴阴亮好]|明早|明天|明日|明儿|太阳|降水|气温|放晴|晴天|刮风|会晴|打雷|打伞|带伞|下雪|风雨|乌云",
        r"rain(?:s|ed|ing|y|fall)?|forecast|weather|sun(?:ny|shine)?|clouds?|storm(?:s|y|ing)?|pour(?:ing)?|"
        r"tomorrow|showers?|snow(?:ing)?|drizzle|drizzling|windy|temperature|clear up|sky|skies|let up|dry out|dry up|gonna clear"
    ),
    "which": pair(
        r"哪一?把(?:不漏|比较好|更好|更合适|合适|该拿|好用)|到底(?:借|要|拿|选)哪一?把|哪一?把我(?:要看|得看)",
        r"which (?:one |umbrella )?(?:should|would|can|could|do) (?:i|we) (?:take|choose|pick|borrow|get|use|have|try|go for)|"
        r"which (?:would|do|should) you (?:prefer|recommend|suggest)"
    ),
    "inquiry": pair(
        r"拿到.{0,10}(?:没|吗|嘛|没有|了吗)|(?:拿|取|带|借|放|用了|去了|开了|点了).{0,7}(?:了没|过没|了没有|了吗|了嘛|过吗)|"
        r"(?:会不会|有没有|能否|是否|会|不会|容易|要|怎么)(?:漏|坏|湿|修|收费|断|卡|着火)|"
        r"(?:是谁的|谁拿的|谁拿着|谁买的|能卖吗|卖不卖|卖多少|卖多少钱|多少钱|好用吗|好看吗|贵不贵|哪买的|能用吗|有多大|有多重|啥颜色|什么颜色|有没有货|用什么做的)|"
        r"(?:聊聊|谈谈|说说|介绍下|介绍一下|想知道|打听|跟你说|做个例子|打个比方|举个例|假设|假如|要是我说|如果我说|如果我让你|如果说)|"
        r"(?:先|请|你|要|给我|陪我)?(?:回家|回村|回房|去商店|到商店|去学校|上船|去码头|去镇上)",
        r"^(?:(?:so|hey|mei|well|ok|and|then)[, ]+)*(?:what if|what happens if|suppose|let's say|let's imagine|"
        r"(?:i|we|you|he|she|they) (?:already |still )?(?:have|own|had|bought|saw|borrowed) (?:a|an|the|my|our|his|her|your)|"
        r"(?:i|we) (?:just )?(?:want to know|wonder|was wondering about|am thinking about)|"
        r"(?:can|could|shall|should|do) (?:you|we|i) (?:talk|chat|discuss|hear|learn|know|borrow both|read|compare|see|remember|tell me about)|"
        r"(?:how much|how old|how heavy|how many|what colou?r|whose|what's wrong with|what is wrong with|what is it about|who has|where did|where can i|why did|why do|did i|are you going to|did you|have you already))|"
        r"is (?:it |that |the )?(?:expensive|cheap|wet|leaking|worth it|yours|mine|his|hers|theirs|any good|still available)|"
        r"(?:can we|let's|how about we) (?:talk|chat|discuss)|"
        r"(?<!the )(?:go|going|went|walk|lead|follow|take) (?:me |us )?(?:home|back home|to (?:the )?(?:harbou?r|shop|village|school|ferry|station))"
    ),
    "third_party": pair(
        r"(?:给|送给|交给|递给)(?:我[爸妈哥妹姐弟朋同家]|他|她|它|别人|邻居|那个人|小朋友)",
        r"(?:to|give|for|hand|pass|bring|deliver) (?:my (?:mother|mom|sister|sibling|brother|dad|father|friend|neighbou?r)|him|her|them|someone|that person)"
    ),
    "two_objects": pair(
        r"红.{0,28}蓝|蓝.{0,28}红|左.{0,24}右|右.{0,24}左",
        r"(?:red|scarlet)\b.{0,88}\bblue|blue\b.{0,88}\b(?:red|scarlet)|left\b.{0,88}\bright|right\b.{0,88}\bleft"
    ),
    "external_question": pair(
        r"存档|读档|设置|画质|分辨率|改名|账户|账号|按键|怎么退出|修改.{0,4}名字",
        r"save (?:file|game|my game|this game)|display name|settings|resolution|account|main menu|how to quit|key binding|graphics"
    ),
    "hard_veto": pair(
        r"(?:别|不要|不许|没有)(?:拿|取|给|选).{0,4}(?:另外|其他|另一|别的)|(?:擦|晾|晒|扔|丢|洗|修|折|撑|开|收|卖|送他|送她|举起|烧掉)(?:掉|起来|一[下把]|一下|干净|手里|那|这)?(?:那把|这把|一把|把)?[蓝红].{0,2}伞|"
        r"(?:不要|别)(?:改选|改成|换成|去换|改变)|^(?:我|你)(?:就在|就在这|正好在|站在|坐在).{0,6}(?:旁边|身边|附近|隔壁)[。.!！ ]*$|"
        r"(?:我家|住在|看向|往[左右]边看|往[左右]转)|^(?:他|她|小猫|小狗|有人).{0,10}(?:去了|走到|走去|去门|站在|喜欢)",
        r"(?:get|bring|fetch|hand|grab|give|pass) (?:me |us )?(?:some |a |the |that )?(?:firewood|logs?|wood|kindling)(?! (?:burning|lit|alight|going|started|on fire))|"
        r"why (?:would|should|do|did)|(?:don't|do not|never)\b.{0,70}\bthe other|i'm unsure|no longer sure|i am unsure|just kidding|isn't an order|never mind the command|"
        r"^(?:i|we) (?:must|should|would|can|might|could|want to|am|are) (?:go|light|walk|head|move|take|leave)|"
        r"(?:he|she|they|someone)(?:'ll| will| can)? (?:go|light|walk|bring|pass|take|grab)|"
        r"(?:^|\s)(?:i'll be right|go right ahead|you are right|i am close|i am right|i almost left|we are close|i am near|i live|thanks for bringing)"
    ),
    "hypothetical": pair(
        r"等(?:到|你|我|雨|天|他|她|门|铃声).{0,12}(?:再|才|,|，|之后|就)|如果.{0,10}(?:就|请|你再|那你)|条件|万一|假设|要是.{0,10}再",
        r"when(?:ever)? (?:i|you|we|the|it|he|she|they)|unless|only if|if (?:the|it|we|they|he|she|there|any)|if i (?:tell|call|say|order|ask|wave|signal|give|nod|clap)|"
        r"until (?:i|you|we|the)|before you|as soon as|after (?:i|we|you|the)|suppose|hypothetically"
    ),
    "commitment": pair(
        r"(?:就选|我还是要|这次我要|就那|就这|选[蓝红]|我改|拿去|拿来|去拿|帮我|给我|递过来|改成|麻烦了|留下|留着|我要|换成|劳驾|劳烦|拜托|你来|能不能|能帮|帮忙|改口|选错|还是拿|走几步|费劲|少走|省事|省力|顺手|伸手|最近|最远)",
        r"(?:could|can|will|would) (?:you|ya|we)|i'll (?:use|borrow|have|take|go)|i'd (?:take|like|go)|"
        r"mind (?:grabbing|bringing|fetching|taking|giving|passing)|(?:pick|grab|bring|fetch|give|hand|pass|get|show|lead|escort) (?:me|us)|"
        r"on second thought|instead|vote|dibs|prefer the one|change of plans|typo|misspoke|meant|switch|choice|i'm going with|please|i need|mistake|my bad|pls|ta|away from|on the left|on the right|"
        r"whatever|whichever|closest|easiest|quickest|most convenient|nearest|farthest|furthest|easier|steps|less work|least effort|to reach|i'll owe|for me|go with"
    ),
    "retain": pair(r"不用换|不换了|保持原样", r"no need to change|stick with"),
    "self_origin": pair(r"本人|自己|我这|你那|我身|你身|我俩", r"myself|yourself|from here|where i'm|where you're"),
    "imperative": pair(r"麻烦|劳驾|请|带我|帮我|给我|陪我|跟我|领我",
                       r"can you|could you|will you|would you|mind (?:getting|taking|bringing|going)|please|(?:light|start|lead|take|walk|show) (?:me|the|a|that|us)"),
    "non_task": pair(
        r"开门|打开|关门|拿柴|拿点柴|给点柴|取柴|送柴|不是叫|绕开|别靠近|会不会|可能|多远|有多|什么|危险|为什么|干嘛|怎么去|怎么走|早饭|早餐|天气",
        r"get the door|open|unlock|lock|close|shut|bring (?:me )?(?:some )?(?:firewood|wood)|"
        r"(?:how far|how long|what would|how do|do i|is the|is it|when can|can i|where|why|what happens)|"
        r"warm (?:my|our|your) hands|light coming|coming from|breakfast|forecast|is that|weather|dangerous|unsafe"
    ),
    "afterthought": pair(
        r"(?:不对|改成|还是拿|换成|刚说错|说错了|最后|其实|更想|要的是|重新|就拿|就给我|然后|转去|先去|你先|带我|领我|先把|现在|先帮|但我要|我选|我挑|就要|给我拿|帮我拿|而是)",
        r"but (?:now|i|can|could)|actually|make (?:that|it)|instead|changed my mind|on second thought|rather|"
        r"i'll (?:take|have|go with)|this time|i'd like|i meant|i mean|switch to|change to|go with|let's|how about|"
        r"now (?:go|bring|pass|get|take|please|lead|walk|light|can|could|would)"
    ),
})

GUARDS.update({k: RULES[k] for k in ("quote", "new_task", "request", "correction", "player", "actor_position", "memory", "report", "only_except",
                                     "other", "ignite_request", "ignite", "exit_request", "move")})


def guard(key, delta, hit):
    if hit("withdraw_end") and not (hit("quote") and not hit("withdraw_now") and hit("report")):
        return "cancel"
    replacement_job = key == "now_wood" or key == "now_exit"
    replacement = key == "pick_red" or key == "pick_blue" or key == "pick_left" or key == "pick_right"
    if (replacement_job or replacement or key == "exit" or key == "wood") and hit("scope_block"):
        return "none"
    if replacement_job or replacement:
        if not replacement_job and (hit("hold_all") or hit("negated_set") and not hit("two_objects")):
            return "cancel"
        if hit("delayed") and not (replacement_job and hit("old_offer")):
            return "clarify"
        if hit("third_party") or hit("external_question") or hit("hard_veto") or hit("which"):
            return "clarify"
        if hit("speaker_guard") or hit("inquiry") or hit("hypothetical"):
            return "none"
        if replacement_job:
            if hit("deny_new_task"):
                return "cancel"
            return "wood" if key == "now_wood" else "exit"
        if hit("negative_action") and not hit("two_objects") and not hit("old_action"):
            return "cancel"
        if hit("unsupported") or hit("choice_issue") or hit("different_copy"):
            return "clarify"
        if key == "pick_red" or key == "pick_blue":
            return "red" if key == "pick_red" else "blue"
        return "left" if key == "pick_left" else "right"
    if hit("withdraw_now") and not hit("redirect"):
        return "cancel"
    movement = key == "exit" or key == "wood"
    explicit = (key == "red" or key == "blue" or key == "left" or key == "right" or
                key == "!red" or key == "!blue" or key == "!left" or key == "!right")
    proposal = (key != "none" and key != "clarify" and key != "cancel" and key != "unknown" and
                key != "hello" and key != "joke" and key != "forecast" and key != "breakfast")
    if not proposal:
        if key != "cancel" and hit("decline") and not (hit("report") or hit("memory") or hit("quote")):
            return "cancel"
        if key != "cancel" and hit("which"):
            return "clarify"
        if key == "forecast" and not (hit("weather") or hit("sky")):
            return "unknown"
        return key
    if not movement and hit("scope_block"):
        return "none"
    if hit("delayed") or hit("which") and not hit("answered_self"):
        return "clarify"
    veto = hit("negative_action")
    if hit("refusal_only"):
        return "cancel"
    if veto and not (hit("other") or hit("only_except") or hit("redirect") and (hit("two_objects") or movement)):
        return "cancel"
    if hit("inquiry"):
        return "none"
    if hit("third_party") and not (hit("two_objects") or hit("other")):
        return "clarify"
    if hit("external_question"):
        return "unknown"
    if hit("retelling") and (hit("speaker_guard") or not hit("active_choice")):
        return "none"
    if hit("leave_object") and not hit("redirect") and not hit("other") and not hit("correction"):
        return "clarify"
    if hit("hard_veto") or hit("choice_issue") or hit("real_question") and hit("information_only") and not hit("imperative"):
        return "clarify"
    picked = hit("active_choice")
    if hit("prohibited") or (hit("negated_set") and not hit("other") and not picked):
        return "cancel"
    replacement = hit("veto_item") and hit("two_objects") and hit("redirect") and not hit("negated_set")
    revision = hit("afterthought") or picked or replacement or (hit("redirect") and (hit("other") or hit("switch_origin")))
    direct = revision or hit("commitment")
    if hit("countermand") and not revision and not hit("retain"):
        return "cancel"
    if hit("decline") and not revision and not (movement and hit("new_task")) and not (direct and hit("request")):
        return "cancel"
    if hit("guarded") and (hit("hypothetical") or (not direct and explicit and not hit("correction"))):
        return "none"
    if hit("unresolved") and not revision and not hit("other"):
        return "clarify"
    if movement:
        if hit("non_task") or hit("unsupported"):
            return "clarify"
        if hit("speaker_guard") or hit("observer") or hit("narrator") and not direct and not hit("imperative"):
            return "none"
        if hit("barred") and (not hit("veto_item") or hit("veto_job")):
            return "cancel"
        if key == "wood" and not hit("ignite_request") and not hit("ignite"):
            return "clarify"
        if key == "exit" and not hit("exit_request") and not hit("move"):
            return "clarify"
        return key
    other_origin = hit("landmark") and (explicit or not hit("actor_position") and not hit("player") and not hit("self_origin"))
    if other_origin or hit("different_copy") and explicit and not revision:
        return "clarify"
    if hit("conflicting_verb") and not revision:
        return "clarify"
    if hit("barred") and not revision and not hit("only_except") and not hit("other"):
        return "cancel"
    if hit("explicit_stop") and not revision and not hit("other"):
        return "cancel"
    if hit("observer") and not revision and not hit("request"):
        return "none"
    if (hit("not_selection") or hit("description")) and not direct and not hit("request") and (explicit or delta <= 18):
        return "none"
    if hit("narrator") and not direct and (explicit or delta <= 28 and not hit("request")):
        return "none"
    return key
