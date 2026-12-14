"""Semantic vocabulary for the small companion controller.

Terms label observable language, never entity IDs or permissions. Longest
matching phrase wins. Entries are normalized with the same tokenizer as input.
Extend the groups for the register of a particular game, then rebuild.
"""
import re

TOKEN = r"[a-z0-9]+(?:'[a-z]+)?|[㐀-鿿]|[?!.,:;，。！？、；：…—“”「」《》\"‘’]"


def tokens(s):
    return re.findall(TOKEN, s.lower().replace("’", "'").replace("‘", "'"))


# Short, reusable semantic units. Keep examples and tuning data out of this table.
CONCEPTS = {
    "cut": (
        ",|，|。|.|、|;|；|!|！|…|—|right then|接下来|then|而|换句话说"
    ),
    "query": (
        "?|？"
    ),
    "blue": (
        "蓝|蓝色|蔚蓝|天蓝|宝蓝|深蓝|浅蓝|湖蓝|蓝蓝|淡蓝|blue|navy blue|sky blue|dark blue|light blue|cobalt blue|blue's|"
        "bluish|blueish"
    ),
    "red": (
        "红|红色|大红|绯红|鲜红|朱红|红红|赤色|火红|深红|red|scarlet|crimson|cherry red|bright red|dark red|red's|reddish|"
        "red colored"
    ),
    "left": (
        "左手边|左边|左侧|偏左|靠左|最左|左手|左面|左|left|left hand|left side|leftmost|on the left"
    ),
    "right": (
        "右手边|右边|右侧|偏右|靠右|最右|右手|右面|右|right|right hand|right side|rightmost|on the right"
    ),
    "distractor": (
        "衣服|外套|衣裳|袜子|裙|鞋|车|钥匙|帽子|灯|背包|箱子|墙|头发|天空|shirt|hat|coat|jacket|dress|boots|hair|car|lamp|key|"
        "wall|sky|pack|bag|box"
    ),
    "irrelevant": (
        "没错|正好|恰好|对啊|i left|left behind|left it|left my|right now|right away|right here|all right|"
        "that's right|that's correct|left over|i'm right|you're right|you know|不用换|不拉几|别生气|你说|我说的|我说|"
        "要我说|误会|没有错|来着|我讲|你讲|暖色|火红色|我开玩笑|couldn't care less|on my screen|my screen|i'm easy|don't mind|"
        "not the color|lock in|i said yes|i'm not sure|what i mean|at most|in fact|i'll just|不用麻烦|不管|"
        "别管|i guess|自己就不|没那么|没问题|不能选错|别问|不想让|不用管颜色|别误会|少废话|不用考虑|不讲究|不挑|不喜欢|比起|算起来|不是很|别介意|不必管|只是说|我说的是|"
        "颜色无所谓|不管什么|不重要|i wasn't|i would|i don't mind|don't worry about|not sure if|no matter|"
        "i was going to|gonna say|by the way|leave it to|i'll make|go with the"
    ),
    "near": (
        "right next|身侧|beside|最近|最靠近|更近|就近的|近点|离得近|靠近|近的|近些|近一点|近|不远|紧挨|贴着|贴近|靠着|挨着|挨|贴|触手可及|就能摸|近在|"
        "边儿上|nearest|closer|closest|nearer|near|tight against|not far|less far|least far|least distant|"
        "shorter distance|shortest distance|less distance|less walking|nearby|almost touching|"
        "right up against|近一些|身旁边|挨得|蹭|紧贴|跟脚|贴脸|挨近|身前|贴身|顺手边|贴脸的|脸上|身子边|正好在|正前方|正底下|旁|碰着|跟脚边|很近|紧靠|没多远|"
        "紧挨着|right up|right at|within|under|right in front of|right there by|leaning against|against|"
        "sitting beside|closest by|the nearest|right beside|toward the side of|close by|by the side of|"
        "leaning on|up against|almost on|at the foot of|next door to|within reach|not as far|"
        "not so far|省得走远|不用走老远|别走太远|不用走很远|别跑远|不用走远|不用跑很远|不跑远|不用挪窝|不必走很远|不够远|没那么远|closer of the two|"
        "not that far|the shorter walk|with the shorter walk|with the shortest walk|fewer steps|"
        "within arm's reach|不用跑远|最近的|近一点的|稍近|较近|不用走太远|不至于跑远|挨得近|举手可得|just a step away|a step away|"
        "closer by"
    ),
    "noun": (
        "伞|雨伞|阳伞|折叠伞|东西|物件|物品|装备|umbrella|umbrellas|brolly|brollies|parasol|item|items|gear|stuff"
    ),
    "one": (
        "一把|那把|这把|那一个|这一个|那只|那个|这个|那件|那支|那根|那条|那款|那顶|这款|那边那个|one|the one|that one|this one|the kind|"
        "the thing|that thing|it"
    ),
    "other": (
        "另外|另一个|另一个颜色|另一把|另一|其它那|剩下|相反|反过来|对面那|other|other one|the other|the other one|remaining|rest|"
        "opposite|剩|剩的|隔壁那|另外一|另个|另把|另一种|另外那个|反选|别的那个|remaining one|what's left|one left|"
        "one that's left|one that's left over|one that is left|the other color|the remaining|"
        "opposite one|anything else"
    ),
    "both": (
        "两把都|两把一起|都要|俩都|全要|两个都|全拿|都拿来|都给我|都可以|随便|都行|随意|任选|闭眼挑|随便挑|随便拿|随便选|都想要|无所谓|任意|both|all of them|"
        "either one|either|i don't care which|any one|you decide|you pick|your call|up to you|"
        "whichever you want|whatever you like|take your pick|at random|random"
    ),
    "or": (
        "或者|二选一|纠结|犹豫|挑不出|选不出|选不好|分不清|拿不定|没想好|不知道选|没决定|or|or maybe|can't decide|not sure|torn|"
        "undecided|which of|which one|haven't decided|can't choose|hard to choose|还是说要|或是|要不然就|"
        "or instead|or else|or should i|or do i|or possibly"
    ),
    "point": (
        "指的|指着|指到|指过|我指|刚指|手势|眼神|刚说的|刚才那个|老地方|老样子|平常那|上次那|老规矩|老规矩了|平时那|老那把|那个那个|你知道的|pointing|point at|"
        "pointed|pointing at|you know which|you know the one|the usual|as always|that there|over there|"
        "the same one|same as before|i meant that|我刚才说的那|刚刚那个|一贯|看着的|刚说的那|这边这|指一下|你知道|上回的|usual one|"
        "same one|i pointed|over here|the one i showed|that one there"
    ),
    "mine": (
        "我的|你的|你自己那把|属于|主人|我那把|你那把|谁的|那把是我|mine|yours|hers|his|belong|belongs|belongs to|whose"
    ),
    "self": (
        "自己就能|我能自己|自己来|自己动手|我来吧|自己拿|我有|我带着|我带了|我已经有|我不缺|已有|找到了|淋着|淋雨|自己走|已经拿|自己取|我没事|我来就好|我搞定|搞定了|我准备好|"
        "i got it|i've got it|i can handle|i'll manage|i'll do it|i'll get it|i've got|i have my|"
        "brought my|do it myself|on my own|my own umbrella|already have|already got|i found|found my|"
        "sorted it|i can manage|got my|i'll be fine|i'll go|i'll get|i can take|i'll risk|i'll run|"
        "i'm heading|i'm going|i plan to|i'll do|my own way|i'm leaving|i'm staying|i'll stay|"
        "my own boots|我自己能|我自个来|已经有|我带伞|我有伞|自己解决|有伞|有一把|找到|淋点雨|我去叫|自己就行|自个儿|自个拿|斗篷|雨衣|帽衫|就不出去|不出屋|"
        "there's one here|staying in|i'm staying in|i'll stay in|i can do it|myself thanks|"
        "i can take care|i'll take care|i'll sort|i'll find|i'll walk|i can get|have one|got a|"
        "i'm covered|own one|i'd rather stay|i have a|hood|hoodie|raincoat|poncho|spare umbrella|"
        "get wet|my chances|without one|i'll handle|i've changed|i'll be alright|can manage|i'm sorted|"
        "雨披|自理|有备份|下线|出发了|回家了|我能行|有备用|不淋|回了|自带|自有|心意领|我用不上|i'm set|i'm good now|in my bag|"
        "don't need it|got my own|handle it|rather stay|stay home today|covered already"
    ),
    "actor_loc": (
        "你那里|你那边|你这边|你那儿|你手上|你手里|你所在|你站的|你站那|你在的|你那头|你这头|小梅那|你那一侧|你那片|你那端|你这儿|你那|你的位置|your end|"
        "your side|your spot|your position|where you are|where you're|where you stand|"
        "where you're standing|on your end|your way|your hand|your arms|your reach|your chair|"
        "under you|your location|from you|你手头|你这块|以你|算你的|梅姐那|梅那|离它|从你|看你的|你的方向|你那一边|from your|"
        "to your position|where you|where you'd|for yourself|your hands|your shoes|your knees|"
        "your bad knee|your wrist|your leg|your legs|your back|from there|your side of|your own feet|"
        "your side's|你站着|你站那儿|standing on|your step|you stand|your step count|at your end|over by you|"
        "at your side|from where you're|你跟前|你身后|by your shoes|by your side|by your boots|"
        "within your grasp|在你跟前|你站的位置|你周围|挨你|from where you're standing|on your side of|on your end of|"
        "touching your boots|next to your boots|靠你|mei's side|mei's end|on mei's side|next to mei|"
        "where you're stood|on your side|near your feet|从你站的|离你这边|你站那边|跟你挨着|离小梅|离梅姐|小梅手边|在小梅那边|小梅身边|"
        "在你手头|你的脚下|你脚跟"
    ),
    "actor_loc here": (
        "your feet's|your shoulder|你那侧|你那一头|by you|your feet|at your feet|by your feet|next to you|"
        "beside you|your elbow|你侧边|你面前|你身前|你身边|你脚底|你手旁|你脚下|你手边|你背后|你眼前|你旁边|你的脚边|靠你的|你旁|你边上|你站的那|挨着你|"
        "at your elbow|within your reach|close to you|next to where you|under your nose|behind you|"
        "your fingertips|你的手|挨着你的|挡你|你脚边|your boot|your foot|your nose|your doorstep|your toe|"
        "your toes"
    ),
    "near actor_loc": (
        "nearest to you|贴你|近你|靠近你|你最近"
    ),
    "player_loc": (
        "我这里|我这边|我那边|我这儿|我这头|我所在|我站的|我站这|我在的|我这一个|我这一侧|我这片|我这端|我这|我的位置|my end|my side|my spot|"
        "my position|where i am|where i'm|where i stand|where i'm standing|on my end|my hand|my arms|"
        "my reach|my chair|under me|my location|from me|我手头|咱这|我在这|我这块|以我|算我的|按我的|看我的|我的方向|俺这|从我这|我这一边|"
        "from my|to my position|where i|where i'd|for myself|my hands|my shoes|my knees|my bad knee|"
        "my wrist|my leg|my legs|my back|from here|my side of|my own feet|my side's|我站着|我站这儿|my step|"
        "i stand|my step count|at my end|over by me|at my side|from where i'm|我跟前|我身后|by my shoes|"
        "by my side|by my boots|within my grasp|离我站的|我站的位置|我所在的地方|我周围|这边我|挨我|脚挨着我|"
        "from where i'm standing|closest on my end|on my side of|on my end of|touching my boots|"
        "next to my boots|挨着我|贴我|靠我|跟我挨着|跟我挨在|贴着我|在我手头|我脚跟|离我这边|从我站的|我站这头|on my side|where i'm stood|"
        "by my shoe|near my feet"
    ),
    "player_loc here": (
        "my feet's|my shoulder|我眼前|我这侧|我身边|我这一头|by me|my feet|at my feet|by my feet|next to me|"
        "beside me|my elbow|我面前|我身前|我脚底|我手旁|我脚下|我手边|我背后|我旁边|我的脚边|靠我的|我旁|我边上|我站的那|at my elbow|"
        "within my reach|close to me|next to where i|under my nose|behind me|my fingertips|我的手|挨着我的|挡我|"
        "我脚边|my boot|my foot|my nose|my doorstep|my toe|my toes"
    ),
    "near player_loc": (
        "nearest to me|近我|靠近我|我最近"
    ),
    "destination": (
        "给我|递我|递给我|帮我|替我|送我|带给我|放我这|往我这|递过来|给咱|给俺|到我手里|for me please|over to me|to me please|pass me|"
        "hand me|hand it to me|give me|bring me|fetch me|get me|toss me|lend me|grab me|can i have|"
        "can i get|could i get|hook me up|may i have|my way|could you get me|can you get me|"
        "could you pass me|can you pass me|pass to me|bring to me|hand to me|到我这|递我一下|劳烦递给我|劳驾你带给我|"
        "will you grab me|pass one my way"
    ),
    "actor": (
        "按你的|你|您|你自己|咱梅|小梅|阿梅|妹子|哥们|you|your|u|ur|you're|you'd|you'll|you've|yourself|ya|your own|"
        "for you|you can|you could|you have|you need|you'd have|you gotta|you only|you won't|you don't|"
        "you can just|梅姐|梅姨|劳驾您|劳驾你|小妹|梅梅|梅子|你本人|你丫|您老|阁下|你能|你会|你也|你只要|you'd have to|you've got|"
        "you have to|you need to|you'd need to|you've got to|按你自己|小梅本人|看你自己|以你自己|你自己现在|你自个儿|你自个|你自已|"
        "你自己个儿|you personally|you yourself|where you are standing"
    ),
    "address": (
        "梅|同伴|朋友|老兄|兄弟|伙计|老铁|大哥|美女|mei|buddy|pal|friend|dude|bro|mate|girl|folks"
    ),
    "player": (
        "my own|我自己来|我自个|我|俺|我自己|小爷|老子|咱自己|本人|i|i'm|i'll|i'd|i've|my|me|myself|for me|i can|i could|"
        "i have|i only|i won't|i need|i gotta|i'd have|我自己去|我自己来拿|我来拿|咱家|我本人|me personally|would i|我来|"
        "自己|我会|i have to|i'd have to"
    ),
    "request": (
        "拿给我|咱|请|行不行|帮|劳驾|拜托|能不能|能给|能帮|帮忙|去帮我|可以吗|可以帮|可以给|麻烦你|麻烦您|帮个忙|帮咱|麻烦给|劳烦|劳烦你|来个|来把|来一把|我要|要不你|"
        "我选|咱选|能否|给咱们|我想要|我要用|我用|想要|借用|借我|借个|就要|想借|帮忙拿|来|把|给|给个|给下|给一下|please|pls|plz|kindly|could you|"
        "can you|will you|could ya|can ya|would you|mind|could we|can we|can i|could i|may i|i'd like|"
        "i would like|i'll have|i'll use|i choose|i prefer|can we get|can u|could u|can you just|"
        "any chance|gimme|would love|i'll need|let's|let me have|i'd take|i want you|i want to borrow|"
        "i wanna|i need you|do me a favor|would you please|我就要|牵我|带我走|帮我个忙|我想拿|咱俩|可以不可以|借给我|麻烦帮|给我吧|"
        "等你拿|递一下呗|好不好呀|整点|给个面子|替咱|我更想|我会选|会选|can we please|let's get|i'd go with|i'm after|"
        "i'm going with|do you mind|would you kindly|can we do|i could use|could you get|i'd love|"
        "i'll pick|hand us|来一|问你要|借咱|劳您|想借个|help me|let me get|i'll be taking|let's have|my vote goes|"
        "my vote|gets my vote|my pick|i'm feeling|now bring|pick for me|choose for me|请给|我来选|我要拿|借给|"
        "帮我挑|就选"
    ),
    "here": (
        "眼前|就近|身边|手边|手旁|脚下|脚边|胳膊边|正旁边|面前|旁边|身旁|旁侧|边上|一旁|跟前|脸前|眼皮底下|触手|脚旁|近处|眼皮子底下|就在|at hand|"
        "by the side|next to|alongside|at the feet|at the foot|nearest to|by the feet|elbow|"
        "right under|arm's length|standing over|right next to|in front of|here by|at the toes|"
        "under the nose|by the hand|underfoot|closest to"
    ),
    "unsupported": (
        "close|开门|门打开|开下门|门开|解锁|上锁|锁门|关门|门关|开一下门|打开|撬|卖掉|扔掉|丢掉|拆掉|毁|修理|修好|吹灭|灭火|扑灭|熄火|浇灭|关火|把火灭了|拿去卖|买|"
        "偷|染|砸|open|unlock|lock|shut|break|smash|burn down|throw away|sell|steal|fix|repair|paint|dye|"
        "trade|buy|swap colors|put out|douse|extinguish|turn off|put away|soak|destroy|kick|drop kick|"
        "jump|throw out"
    ),
    "shift": (
        "next|先不|先算了|先放|先缓|先搁|先不用|先把|先去吧|先往|先|再说|等会儿再|回头再|等下再|要紧|不如|要不|优先|转头|现在|这回|今天先|放一边|暂时|暂且|之前先|"
        "那就|就先|不急|回头|first|before|for now|in the meantime|what about|now|right this second|just|only|"
        "let's just|for the moment|priority|one thing|another thing|something else|more important|"
        "urgent|new plan|new idea|change of plans|meanwhile|at the moment|in a minute|for a bit|later|"
        "wait till later|can wait|save it for later"
    ),
    "far": (
        "最远|较远|远一点|更远|离得远|远点|远的|偏远|稍远|远些|远那|远|够不到|够不着|摸不着|不近|走得远|多走|多跑|绕远那|远端|远离|far|further|furthest|"
        "farthest|farther|distant|more distant|most distant|longer walk|longer trip|harder|extra steps|"
        "more steps|more walking|more of a walk|out of reach|beyond reach|less close|not close|"
        "too far away|不挨|不贴|吃力|更费劲|最费劲|最难|最麻烦|难拿|最不方便|比较费|要多走|得走|多费|麻烦点|最够不到|不顺手|反方向|远一些|隔得|最不顺手|"
        "hardest|most work|most effort|more work|most steps|greatest distance|more effort|longest|"
        "most walking|longer|long walk|not near|not nearest|not closest|far side|hard to reach|"
        "have to stretch|a hike|other end|bigger trek|extra walk|away from|a ways from|less convenient|"
        "耗力|要走|脚程长|费你|路程长|最累|最费|隔着|那么远|老远|着不着|麻烦的那|最费力|绕远|更累|不好够|不够近|far off|more than a step|"
        "the long way|hard to get to|out of your way|go out of your way|a stretch|more of a stretch|"
        "nowhere near|not within reach|across the room|can't reach|not within|can't quite|long way|"
        "the trek|the hike|way out of|远路|更费|要多|longer route|longest reach|out of the way for|last one|"
        "way over there|less accessible|farthest away|farther away|across the room from|费脚|隔好远|隔了好远|"
        "隔得老远|隔老远|隔了老远|远一点儿|隔了老大一截|远点儿|隔得远|不好拿|不容易拿|没那么近|不是最近|难够|最难拿|最难够|not as close|not so close|"
        "not that close|the longer walk|harder to reach|hardest to reach|the longest walk|"
        "least convenient|further off"
    ),
    "from": (
        "离|距离|以|相对|从|按|站在|站着|为准|角度|位置|起点|算起|眼里|from|starting|relative to|compared to|closer than|"
        "standing|stand|side|position|between|on the side|to get to"
    ),
    "go": (
        "出发|领路|带路|带我|领我|带着我|引路|带咱|走吧|咱走|咱们走|过去|走去|前往|走到|走一趟|走向|同行|先走|赶路|先去|领着|走起|带上我|指路|跟我来|去|沿着|离开|走|"
        "到|go|head|head over|take me|walk to|walk me|lead|lead me|show me|guide|guide me|escort|"
        "let's go|move to|move over|wander|make for|make your way|out of here|go through|come with me|"
        "come along|follow|follow me|meet me|come to|come on|run|come over|let's get going|go ahead|"
        "walk over|off to|walk us|swing by|take us|陪|陪着|指条路|带一段|走过去|出来|迈向|朝|带下路|领下路|走一走|移步|动身|领着咱|过去一下|"
        "带个路|前进|直奔|奔|跟上|guide us|guided|tour|over to|over by|out we go|tag along|walk with|walking to|"
        "coming|toward|towards|lead us|lead on|show us|show the way|walk through|out this way|"
        "follow along|after you|this way|that way|outside with me|to the doorway|to the entrance|"
        "wander over|march|come with|off we go"
    ),
    "cost": (
        "right there|right by|费劲|费事|折腾|费力|成本|距离短|路程短|路短|拿着方便|顺手|好拿|好取|好够|好抓|方便|省|少走|少跑|不必走|别走远|不用走|不想走|"
        "不用跑|不用绕|不必跑|不费|不用挪|用不着走|懒得走|不用动|不需要走|不需要跑|不用迈|走最少|费最少|费的劲|伸伸手|抬手|一伸手|伸手|够得着|够得到|就够到|就碰到|随手|最少|"
        "轻松|省事|省心|省力|省劲|省点|好办|省得|免得|简单|省脚|省时间|路最短|拿起来|手一伸|easier|easiest|quickest|quicker|easy|easily|"
        "convenient|convenience|conveniently|simplest|simple|handy|handiest|handier|fastest|faster|"
        "little effort|least|less|fewest|fewer|shortest|shorter|minimum|few|no need to walk|"
        "don't walk far|without|won't have to|don't have to|don't need to walk|save|saves|spare|lazier|"
        "laziest|lazy|no trouble|barely|hardly|reach|reachable|reach for|get to first|first thing|"
        "quick|on hand|within easy reach|closest at hand|省事儿|懒|省时|节约|少|最短|最小|最轻|简单点|越少|手够|直接能|方便点|容易|"
        "最容易|好点|拿得到|一抬手|顺道|顺路|不必动|不用动弹|最便捷|最快|快些|最先|不用起|不用抬|不用弯|不用站|不必挪|不动脚|一步|半步|不费力|一探|一转|走几步|几步|两步|"
        "抬手就|伸下手|动动手|够着|摸到|一把就|不想跑|脚程短|一踮|零|短|走最短|手头|light work|no effort|one step|least hassle|"
        "hassle free|don't go far|one move|don't make|no need to move|without having|no walking|"
        "no moving|as little|few steps|first one|bang|as close|trouble free|take it easy|easy on|"
        "short trip|best for|spare yourself|short way|bare minimum|within easy|no extra|no more than|"
        "minimal|immediately|instantly|less of|no fuss|reaching|right where|from there without|"
        "just a step|抬抬手|轻松点|轻松些|紧着|痛快|一抬|秒拿|好够到|一碰|一够|顺手点|省路|少点|省点力|省脚力|动动|顺便拿|讲究效率|少动|就能拿|别绕远|不绕远|"
        "别跑太远|越少越好|少费|近水楼台|最省|好拿到|快点拿|比较省|conserve|shortest walk|less of a hike|"
        "within touching distance|lightest|in easy reach|make life easy|handiness|most easily|"
        "easier on|walk less|stay where|don't go out of|not far at all|readily|less of a stretch|"
        "nearest available|多费劲|用最少力|少费劲|不费劲儿|够起来|随手可得|少费事|顺便就能|能摸着|最省劲|saves me a few steps|"
        "saves you a few steps|close at hand|easier to grab|easiest to grab|easiest to pick up|"
        "a hand's reach|just about touch|an arm's length"
    ),
    "nope": (
        "我自己搞|not yet|无需|不管了|skip it|算啦|not today|别了|不了|不要了|不必|免了|用不着|无需了|不需要|不必了|用不上|不借了|不拿了|都不要|都不用|"
        "都不|都别|都算了|不要任何|谁也别|一把都不|不用啦|省省|没必要|不麻烦|麻烦了算了|我不要|改天|没事|没关系了|得嘞不用|甭|不劳|不用管|免啦|不想要了|nope|nah|"
        "no thanks|no thank you|no need|no need to|no longer|not necessary|neither|neither one|"
        "not anymore thanks|never mind|nevermind|nvm|forget it|forget that|forget about it|"
        "forget the whole thing|don't worry|don't bother|don't trouble|don't need|needn't|don't want|"
        "don't want anything|i'm fine|i'm good|i'm okay|i'm all set|we're good|all good|got it covered|"
        "i'll pass|pass on|leave it|leave them|leave those|leave both|leave everything|keep it|"
        "keep them|keep both|miss me|belay|not interested|unnecessary|i'm out|i'm done|we're done|"
        "i'm alright|we're fine|let it be|skip|算啦算啦|不用拿|不用了|不用去|不需要了|搁着|拉倒吧|免了吧|白折腾|不劳烦|不劳驾|用不着你|不出门|"
        "不出去了|不去了|不走了|不借|别麻烦|不弄|别忙了|不必费|先免了|省了吧|费心了|取消了|放着吧|还是算了|放下吧|放回|放着|不想借|算了哈|先不要|别动了|先不借|跳过|赖得|"
        "不需要你|不拿啦|无需帮忙|别帮忙|收起来|不用给|不用帮|别拿了|别去拿|别跑了|不带了|别费心|不劳您|谢了不用|别白跑|别费劲|用不到|不要伞|没事儿了|别折腾了|别管了|nm|"
        "nah thanks|no thx|no ty|none of them|no umbrellas|no umbrella|forget i asked|ignore that|"
        "forget i said|my mistake|wrong person|wrong button|take it back|take that back|"
        "leave those alone|leave it alone|don't do|do nothing|nothing for me|won't need|count me out|"
        "don't worry about it|never mind that|never mind me|you can stop|save your energy|"
        "save your breath|save yourself the trouble|change of heart|forget the|changed plans|"
        "plans changed|no point|take it easy for now|no longer need|you don't need to|not needed|"
        "don't bring anything|don't get anything|not going out|scratch the|forget about|cancel it|"
        "stay inside|don't lift a finger|leave it be|don't fetch|don't go for|that won't be necessary|"
        "keep them both|take a break|all set|disregard that|ignore my|no more help|none for me|"
        "don't come|not going|not coming|you can go|we're staying|back out of it|可别|算咯|算球|不必麻烦|收工|罢手|"
        "心领|好意领|先不要了|改日|目前不用|收回请求|别给我拿|以后再说|别来了|不要啦|别真|可别真|我不需要|不用再|免得麻烦|算喽|hands off|you're off|"
        "off the hook|don't get me|stay home|stay indoors|no use|false alarm|forget about that|"
        "got this|sit this|won't be needing|全都别|不要碰|i don't need|i don't want|i don't need it|"
        "i don't want it|take back|skip both|pass on both|no to both|without it|go without|"
        "i'll go without|need neither|don't need any|don't need one|don't need a|that's fine|先别拿|都别动|"
        "都别拿|不了吧|都不想|不用帮忙|停止吧|不用管了|没需要|放弃了|不要伞了|不需要伞|不必拿|都别碰|先算啦|别去了|不用送|别送|不要管"
    ),
    "effort": (
        "脚程|麻烦走|步|路|腿|跑|挪|绕|伸|探|伸胳膊|踮|弯腰|迈|动弹|不动|走动|抬|胳膊|拐弯|体力|手|力气|劲|碰得到|够到|跨|费|effort|work|legs|"
        "steps|step|move|moving|walking|trip|walk|way|reach out|stretching|stretch|lean|leaning|arm|"
        "arm's|arms|hop|pace|paces|strain|bending|bother|lifting|energy|hassle|trouble|distance|trek|"
        "detour|cross|foot|feet|shoes|hand's|finger|fingertips|touch|elbow room|下班|能拿|伸手拿|步子|跑腿|走路|绕路|"
        "绕道|绕圈|抬脚|费力气|走法|膝盖|能摸|动|弯|伸手去|老腰|爬|迈开|累|费时间|起身|弯下|挪窝|时间|一趟|跑一趟|伸长|脚|腿脚|trip over|extra|"
        "out of the way|detours|movement|reaching out|standing up|get up|getting up|budge|"
        "walking around|walking over|take a step|walk over to|knees|knee|back|lean over|heel|sweat|"
        "sweating|waste|wasting|stand up|bending over|time|move a muscle|trekking|footwork|hike|risk|"
        "route|stroll|path|exertion|my luggage|步行|脚力|两三步|路程|几步路"
    ),
    "go door": (
        "出门|出去|往外|往门|出屋|走出|到门|walk out|go outside|step out|step outside|go out|head out|let's leave|"
        "get out|get me out|let's get out|to the door|to the exit|门口去|带我出去|领我出去|离开屋子|到外面|走出去|出去了|出发去门口|"
        "head outside|walk outside|take me out|outside please|walk to the exit|get us out|"
        "get out of here|lead me out|lead the way out|exit please|show me out|show us out|guide me out|"
        "walk up to the doorway|go to the doorway|walk to the door|带我走到门口|领我去出口|walk me out|"
        "walk us out|walk out with me|come outside with me|walk outside with me|lead us out|"
        "take us out of here|show the way out|show me the way out|take me outside|come out with me|"
        "head outdoors|go on outside|step outdoors|go out first|head out first|go on out|"
        "leave the room|leave this room|go out the door|head to the door|送我出门|送我到门口|带我到门口|带我离开|带我出屋|"
        "到出口|到门口|离开这里|离开这屋|走出屋子|离开小屋|先出去|陪我出去|带个路出去|带咱出去|带我去外面|出去一趟|去外边|去外面|往门口走|到门边|去门口|到出口去|走到门口|"
        "往外面走|去出口|去外头|上门口|领路出去|带我离开这儿"
    ),
    "door": (
        "门口|门外|门边|门前|门旁|门槛|门框|屋门|门边上|大门|出口|外面|屋外|外头|入口|门|door|doorway|exit|entrance|gate|porch|"
        "outdoors|outside|threshold|way out|front door|doorstep|front gate|doors|entry|hallway|"
        "the exit|cabin door|door frame|front entrance|outside door|outside entrance|nearest exit|前门|"
        "门洞|屋门口|大门口|出口那边|屋外头|出入口|门外边"
    ),
    "fire": (
        "柴火|炉火|炉子|火炉|暖炉|壁炉|炉|火苗|火塘|火堆|篝火|火盆|柴|火|木头|木柴|灶|暖和|暖暖|烤火|烧水|暖|火种|火焰|火星|灶台|stove|wood|fireplace|"
        "fire|campfire|firewood|flame|flames|furnace|logs|log|kindling|hearth|blaze|bonfire|embers|"
        "burner|woodstove|wood burner|warmth|heat|coals|warmer|warm|fire pit|wood pile|firebox|炉膛|炉台|"
        "灶火|火把|炉灶|火光|柴堆|火场|灶膛|壁炉里|木料|火啊|火啦|火星子|charcoal|coal|those sticks|bon fire|heater|heat going|"
        "heat in here|炭火|柴火炉|柴禾|wood stove|wood fire|log fire"
    ),
    "light fire": (
        "点火|生火|烧火|升火|把火|把炉|把柴|来点火|get a fire|get the fire|get a flame|get some heat|get some warmth|"
        "get the stove|get the fireplace|get that fire|get this fire|生个火|起个火|点个火|点炉|点堆火|开火|火生|火点|点一堆火|"
        "起火堆|生起火|light a fire|build a fire|make a fire|make fire|light the stove|light the fire|"
        "light up the stove|start a fire|warm us up|warm me up|heat the room|warm this place|"
        "warm up the room|给个火|生个小火|生点火|烧个火|引个火|烧起来暖暖|生堆火|烧堆火|弄一堆火|把火点起来|把火生起来|弄个火堆|get us a fire|"
        "get a fire started|get this fire lit|get that fire lit|get a fire going|ignite the logs|"
        "start the stove|light us a fire"
    ),
    "light": (
        "取暖|烤烤|fire up|起火|点燃|引燃|燃起|烧起来|点上|烧上|生上|燃起来|旺起来|点起来|烧旺|生起来|点着|点个|点一|点一下|生个|生堆|烧个|烧起|升起|点起|引火|"
        "把壁炉|点这|着火|生|烧|燃|生一|烧一|烤|light|ignite|light up|start|build|make|kindle|rekindle|heat up|"
        "warm up|warm us|warm me|burn|burning|lit|going|spark|set fire|set alight|stoke|roaring|toasty|"
        "blazing|heat the|warm the|起一|点点|给点|点了|升个|点亮|弄点|点旺|暖起来|暖一暖|烧热|火热|烘|引着|点吧|点好了|开起来|搞热|lighting|"
        "light it|set it going|setting|firing up|make it burn|start up|light this|get going|burn up|"
        "stoking|heated|blaze up|crank up|heat it|warm it|warming|生起|点把|点堆|烤暖|弄暖|取个暖|起个|暖和起来|"
        "make a warm|warm it up"
    ),
    "cold": (
        "湿|潮|没着|不着|没火|冷|凉|冻|淋|发抖|发冷|熄灭|冻死|wet|damp|soaked|cold|freezing|chilly|chill|cool|shivering|"
        "out cold|unlit|out of fuel|dry off|soaking"
    ),
    "pick": (
        "could i have|let me borrow|can i borrow|交给我|i'll borrow|拿|拿来|拿给|拿一下|拿去|拿上|挑|选|取|递|递一下|递来|借|抓|"
        "带来|送来|捎|捡|拎|取来|捎来|要|用|拉过来|传|给一下吧|塞|丢来|整一把|fetch|bring|pass|hand|take|pick|pick up|choose|grab|"
        "get|borrow|give|send|lend|snag|carry|use|toss|collect|go with|reach over|retrieve|pass over|"
        "hand over|chuck|throw|slide|swing|give us|pass us|pick out|拿回来|递回来|找回来|取回来|带回来|给我带回来|送回来|"
        "替我拿回来|弄回来|捎回来|还我|拣|递上|递下|捎上|拿了来|bring back|pass it over|do me a favor and bring|"
        "could i borrow|have you hand|bring round|gimme back|hand it back|hand it over|拿回|还回来|还给我|拿来给我|"
        "给我捎|取来给我|递给咱|捎给我|拣把|get hold of|to get hold of|i'd like to borrow"
    ),
    "prefer": (
        "我借|i'll take|i'm taking|i'll go for|i want|i'll go with|i pick|i'd prefer|选这个|我要这个|这次|最终|才是|"
        "才对|就它|就行|就好|好了|得了|合适|最合适|中意|更想|喜欢|适合|配|搭|prefer|choose that|my choice|definitely|it is|"
        "that's the one|that'll do|ideal|perfect|works|works for me|will do|sounds good|would be great|"
        "i like|i'd rather|matches|match|the winner|goes with|我要的是|我中意|比较中意|settle on|i'll take that|"
        "my pick is|i'm going for|我拿|i'd sooner have|i'd like the|i'll stick with|i'll select|"
        "that's what i want|that one works|i'm choosing|hand that over|make mine|better choice|就这个|"
        "就这一把|就那一把|就这个了|我要挑|我挑|我这次想要|我现在要|给我选"
    ),
    "courtesy": (
        "would ya|would you mind|多谢|感谢|谢啦|谢谢|辛苦|拜托了|好不好|行吗|好吗|好么|可以不|可以嘛|行不|成不|吧|呗|呀|哈|哦|啊|啦|呢|好嘞|"
        "thanks|thank you|thank ya|ta|thx|cheers|if you can|if that's okay|if you don't mind|"
        "would be nice|would be lovely|if possible|appreciate it|please do|ok|okay|matey|alright|yeah|"
        "yep|yes|yup|sure|能不能先|能帮个忙吗|可以帮忙吗|if that's ok|if that's alright|if that's all right|"
        "if you will|when you get a sec|if you have a second|whenever you get a chance|actually please|"
        "if it's alright|if you would|if that's cool|if that's fine|if you please|if it's ok|"
        "if convenient|please and thanks"
    ),
    "repair": (
        "改|改成|改主意|反悔|重来|说错|口误|看错|弄错|听错|拿错|算错|错了|点错|手滑|打错|选错|不对|其实|等等不对|等下不对|刚说错|变卦|换|换成|重选|还是|才对吧|纠正|"
        "说反|弄反|收回刚才|撤回刚才|说的是|说的是那个|最后|决定了|我改|应该是|改口|我是说|rather|actually|wait no|no wait|scratch that|"
        "hold on no|changed my mind|change my mind|i mean|i meant|make it|make that|correction|instead|"
        "i said|sorry i meant|switch|swap|change|switch to|swap to|on second thought|second thought|"
        "on second thoughts|thinking about it|on reflection|my bad|oops|wrong one|wrong color|"
        "i meant to say|typo|i've decided|after all|i changed|other way around|start over|final answer|"
        "mistake|replace|no sorry|forget what i said|我点的是|我想选的是|不算刚才的|弄反了|不是刚才那个|我改拿|我改选|我选错了|更正|"
        "i stand corrected|i misspoke|second thoughts|changed my pick|came out wrong|"
        "i got it backwards|scratch the first|change my pick to|啊不对|不不不|诶不|不是这个|sorry i mean|"
        "sorry make|sorry the|oh no actually|no wait the|oops the|hang on the|wait the"
    ),
    "stop": (
        "缓一缓|停|停下|停手|停住|停止|暂停|先停下|叫停|停一停|打住|住手|收手|站住|别动|原地|不许动|退下|回去吧|回来|到此为止|到这就行|可以了|够了|打消|罢了|作罢|拉倒|"
        "作废|取消|中止|终止|撤销|撤回|取消掉|撤了|撤单|撤|结束|打断|收回|别继续|别往前|不准走|别走|别靠近|别过来|stop|halt|stop here|freeze|"
        "stay put|stay there|stay where you are|stay still|stand by|stay|stand down|stand still|"
        "don't move|no further|don't go|don't go anywhere|no more|come back|that's enough|enough|abort|"
        "cancel|canceled|cancelled|revoke|undo|withdraw|cease|disregard|standby|kill that|let it go|"
        "quit|drop it|drop that|drop everything|stop it|pause|hold|hold it|hold up|hold on|hold off|"
        "put on hold|hang on|scratch it|call it off|skip that|back out|back off|cut it out|缓一下|算了算了|停步|"
        "暂停下|等一下先|站那|别往|退回|退回去|停一下|停掉|先等|放弃|退单|退下吧|取消任务|清空|不玩了|原地等|原地待命|不用做|到这儿|撤了吧|先打住|不用再去|别往前走|说停|"
        "back up|as you were|cut it|hold your horses|hold still|stop moving|stay back|"
        "stand down please|stop there|not another step|stay right there|cancel that|call off|let's not|"
        "drop the whole thing|kill it|hold that thought|back up a sec|break off|don't go ahead|"
        "cease and desist|put that on hold|stay right where|pause that|don't proceed|no action|"
        "hold fire|let's stop|abort that|we're done here|all stop|stand fast|wait right there|"
        "don't take another step|stand easy|belay that"
    ),
    "but": (
        "但是|但|可是|不过|偏要|然而|反而|只要|结果|倒是|反正|可我|而是|不过我|但我|还不如|只是|but|though|yet|except that|only if|"
        "that said|however|although|even if|even though|anyway|regardless|still|despite|"
        "rather than that"
    ),
    "except": (
        "不考虑|除了|除外|之外|只排除|排除|以外|只要不是|唯独|只要别|不要选|别给|别递|换掉|不要那把|留下|留着|留给|留在|except|other than|apart from|"
        "exclude|but not|leave the|keep the|save the|skip the|without the|anything other than|除开|只剔除|"
        "排掉|出局|选剩下的|留下来|让给|排除掉|不包括|out of the running|off the table|rule out|ruled out|ruling out|"
        "is out|off limits|isn't an option|no chance for|besides|not counting|out of contention|"
        "save that"
    ),
    "all": (
        "都|全|两把|两件|俩|两个|全都|哪个都|哪把都|一个也|一把也|一把都|哪一把都|任何|任何一个|一件也|全部|both of them|either of them|"
        "both of those|any of them|anything|any|all|any more|the whole thing|the two|these two|"
        "those two"
    ),
    "wait": (
        "等等|等下|等一等|等一下|等一会|等会儿|等会|等着|缓缓|慢着|慢点|算了|算了吧|别忙|别急|别折腾|不急了|不忙|打扰了|没事了|没啥事|wait|wait a sec|"
        "wait a moment|wait a minute|wait up|hang on a sec|one second|timeout|time out|not now|"
        "not anymore|leave it for now|on hold|next time|another time|maybe later|let's wait|"
        "give me a minute|just a moment|second|slow down|easy there"
    ),
    "neg": (
        "先别|不|别|不用|keep your|就不|don't touch|不许|不准|切勿|不要|不想|别再|别去|不去|不走|别拿|别碰|不要拿|别帮|不拿|不选|不点|不带|别把|不是|"
        "非|没让|没叫|不必再|不该|没说|不打算|没要|没想|没有|不想要|没|不能|没必要了|不用你|勿|休想|就别|no|not|don't|do not|didn't|did not|"
        "never|won't|wasn't|wouldn't|nothing|can't|cannot|shouldn't|should not|aren't|without taking|"
        "forget|leave|ignore|ditch|lose|keep|avoid|don't you|please don't|don't bring|don't pick|"
        "don't take|don't choose|doesn't|need not|not to|not asking|not asking you|不再|还不|not the one|"
        "isn't the"
    ),
    "past": (
        "couldn't|之前|曾经|记得|记忆|记起|回忆|想起|想当年|当年|上次|上回|以前|从前|小时候|童年|那年|去年|昨天|昨儿|昨晚|前天|当时|那天|那时候|当初|那会儿|老是|"
        "老早|往常|过去的|刚才|刚刚|早就|刚把|总是|偶尔|经常|每次|每回|一直|那次|那阵子|做梦|梦见|梦到|回放|过去了|把伞给了|过一次|想起来|刚借过|曾|从小|ago|"
        "remember|remind|reminded|reminds|remembered|memory|memories|miss when|replay|last|last time|"
        "last night|last year|yesterday|earlier|first time|used to|once|back then|back when|already|"
        "in the past|as a kid|growing up|young|kid|childhood|days|the day|always|dream|dreamt|dreamed|"
        "other day|was|were|had|gave|took|grabbed|carried|fetched|brought|went|kept|went to|tried|"
        "liked|picked|chose|opened|got stuck|ran|stood|told|wanted|looked|took me|helped|did|we'd|"
        "normally|昨日|往年|那时|怎么又|几年前|第一回|那回|前几天|旧存档|印象里|还记|记忆里|倒带|记录里|以前那|前两天|我爸|我妈|小时|存档里|他曾|见过|见到过|放过|"
        "看见|看过|拿过|借过|拿了|说起过|想到了|梦里|过去几年|昨晚的|remember when|that time|the time|back on|back in|"
        "when i was|once upon|that day|we used|we always|used one|memories of|i remember|saw you|"
        "i'd forgotten|as kids|reminds me|reminds me of|was going|was getting|last round|playthrough|"
        "playthroughs|previous|ago now|the first|before we got|memory lane|sounded|回想|想想当年|上局|上一局|那会|"
        "从来|上把|那一场|印象|头回|儿时|旧日|前一把|那一回|i used to|last game|earlier today|gone|in those days|when we|"
        "there was|old save|years ago|还记得|想当初|記得|还在想|想想那|记得那会儿|picture|picture you|that one time|"
        "that morning|before today|back home|kept thinking"
    ),
    "continue": (
        "别停|不要停|不用停|不准停|不能停|别取消|没让你停|继续|接着|接着走|照旧|照常|别停下|别停住|别管我|别中断|别停手|别撤|不要取消|不用取消|don't stop|"
        "do not stop|don't cancel|do not cancel|no stopping|don't pause|keep going|continue|"
        "keep walking|don't quit|don't wait|carry on|don't hold back|go on|no need to stop|"
        "not telling you to stop|not a command|no command|no orders|not an order|not asking you to|"
        "not asking for|别停了|不要停下|不能停下|不用停下|不用停了|不用停手|不停|别停啊|不要取消啦|别叫停|用不着停|不是让你停|don't you stop|"
        "don't mind me|don't you dare stop|no cancel|don't give up|no need to cancel|don't stop now|"
        "don't stop walking|don't stop moving|no i'm not asking|not a request|not a suggestion|"
        "not giving orders|never said to stop"
    ),
    "said": (
        "说|说过|说了|说的|喊|叫道|喊道|吼|讲|说要|念|嚷|复述|重复|转述|听见|听到|听说|据说|唱|说起|台词|字幕|录音|录像|回声|传来|写着|写的|纸条|字条|告示|提示|"
        "屏幕|频道|广播|发来|聊天|消息|听起来|报信|日记|剧本|读作|指令|按钮|故事|一句|有人|有个人|系统|说让|有人说|say|says|said|saying|tell|"
        "tells|told me|told you|asked|called|wrote|written|reading|reads|yell|yelling|yelled|shouting|"
        "shouted|shouts|screamed|talking|story|quoted|quote|quoting|repeating|repeated|hearing|heard|"
        "hear|heard someone|sounds|sounds like|sign|note|message|line|word|phrase|command|example|"
        "subtitle|subtitles|dialogue|recording|chat|recorded|heard you|broadcast|radio|voice|text|"
        "screen|script|button|means|mentioned|system|read|replay says|telling|goes|calls|instructions|"
        "asks|saw|直说|大喊|话里|歌词|歌名|对话框|听到过|说完|对话|喊着|刚讲|大叫|给你读|我念|小声|听着|纸上|写到|写道|标语|命令|文字|写了|原话|讲的|念叨|名字叫|"
        "传话|屏幕上|提过|提起|玩笑而已|写的是|the words|referring|voice line|the line|texted|yells|says to|asking|"
        "read out|type|typing|typed|spelled|say it|jotted|caption|sing|singing|speech|sound|goes like|"
        "somebody said|talking about|announcement|title|tutorial|tooltip|wording|spell|pronounce|"
        "translate|repeat|pretend|recalled|story about|my friend said|judge|hear that|whispered|"
        "announcer|muttered|mumbling|talk about|remember saying|引用|报道|引号|传达|吩咐|叫你|让你去|让你拿|消息说|发在|原文|"
        "口头禅|quotes|called out|named|titled"
    ),
    "third": (
        "他|她|他们|她们|别人|爸爸|妈妈|老爸|老妈|朋友说|那人|店主|哥|姐|弟|妹|老板|村民|路人|小孩|伙伴|玩家|队友|教练|客人|船夫|旁白|卫兵|旁边那人|he|she|"
        "they|someone|somebody|him|her|them|friend of mine|player|team|teammate|guard|kid's|mother|"
        "father|mom|dad|mum|grandma|grandpa|aunt|uncle|sister|brother|cousin|neighbour|neighbor|npc|"
        "friend said|another player|guy|man|kid said"
    ),
    "if": (
        "如果|假如|假设|比方|比如|倘若|要是|若是|万一|的话|要让|算不算|是不是|想象|好像|似乎|将来|我想去|打算|计划|可能|也许|估计|应该|本来|差点|以为|准备|一定会|据我|"
        "if|unless|imagine|hypothetically|suppose|supposed|assuming|what if|even when|if i|if we|"
        "if someone|whether|in case|would it|should i|should we|would happen|would that|i think|"
        "i might|i thought|i wonder|i wish|probably|maybe|might|likely|might have|plan|planning|plans|"
        "intend|could be|seems|looks|looks like|seem|usually|possible"
    ),
    "ask": (
        "什么|怎么|为何|哪|哪个|哪把|哪种|怎么样|啥|几时|何时|为什么|哪里|几点|多远|多少钱|谁|怎么着|难道|能吗|吗|嘛|有没|会不会|到底|咋|是否|怎么会|啥时候|为啥|"
        "what|what's|whats|who|which|where|when|whose is|how|how'd|how's|why|why is|is it|isn't it|"
        "will it|does|do i|do we|will we|do you|do you know|would you say|is that|does it|are we|"
        "are you|can it|is there|is the|are there|huh|is|are|has|tell me about|know|much|long|far is"
    ),
    "connect": (
        "和|跟|与|还有|也|然后|同时|又|再|之后|再去|之前先去|顺便|还要|一边|都要做|and|and then|also|plus|while|as well|along with|"
        "after|too|as well as|at the same time"
    ),
    "breakfast": (
        "早餐|早饭|早膳|breakfast|brunch|brekkie|brekky|brekkie menu|早点吃|早餐吃|吃早饭|吃早餐|早上吃|明早吃|吃早点|早上有啥吃|"
        "first meal|morning meal"
    ),
    "food": (
        "早点|吃啥|吃什么|吃点啥|吃点什么|吃的|吃|餐|食堂|菜单|饭|包子|面包|粥|鸡蛋|牛奶|eat|eating|food|menu|meal|toast|eggs|pancakes|"
        "bacon|bread|cook|oatmeal|cereal|cooking|serve"
    ),
    "morning": (
        "明早|明儿早|早上|一早|早起|清早|起床|天亮|天明|清晨|早晨|早|天一亮|明晨|morning|mornings|wake up|sunrise|dawn|daybreak|"
        "first thing in the morning|am"
    ),
    "forecast": (
        "天气|预报|气象|天儿|天怎么样|下雨|雨停|停雨|雨会|会下|会晴|转晴|放晴|晴天|雨天|落雨|雨势|雨下|有雨|雨还|阴天|乌云|气温|温度|雨|晴|风大|雪|天气预报|"
        "weather|forecast|rain|rainy|raining|shower|showers|storm|stormy|sunny|sun|shine|clear up|"
        "clear skies|dry|snow|cloudy|raindrops|drizzle|pouring|pour|temperature|wind|windy|"
        "umbrella weather|clouds|skies"
    ),
    "tomorrow": (
        "明天|明日|明儿|明个|明晚|明儿个|tomorrow|tomorrow's|tomorrows|tmr|tmrw|next day"
    ),
    "joke": (
        "笑话|段子|乐子|讲个笑|笑一个|逗乐|好笑|搞笑|逗我|幽默|梗|笑点|逗逗|解闷|开心一下|joke|jokes|funny|pun|puns|laugh|laughing|"
        "humor|humour|cheer me up|amuse|comedy|hilarious|riddle|giggle|laughs|chuckle|crack me up"
    ),
    "hello": (
        "你好|您好|哈喽|哈啰|嗨|嘿|早安|下午好|晚上好|早上好|中午好|好久不见|见到你|最近好吗|最近怎么样|你好呀|你好啊|别来无恙|hello|hi|hiya|howdy|hey|"
        "hey there|yo|good morning|good evening|good afternoon|greetings|nice to see|how are you|"
        "how are things|how's it going|how you doing|what's up|long time no see|nice to meet|sup|"
        "welcome|good to see"
    ),
    "filler": (
        "那个啊|呃|嗯|呐|哈啊|诶|哎|哎呀|欸|喔|噢|诶呀|哟|喂|呀呀|唉|嘞|就|嘛嘛|好|快|呀呀呀|你看|听我说|啦啦|这次嘛|我想|让我想想|那个啥|er|um|uh|uhm|"
        "well|hm|hmm|ahem|so|look|hey uh|really|come on now|kind of|sort of|like|anyway then|"
        "let me see|basically|literally|pretty|please just|my dad's|我爸的|我朋友的|我妹妹的|我哥的|my friend's|"
        "my brother's|my sister's|my mum's|don't mind the color|no rush|随便啥颜色|不用考虑颜色|不在乎颜色|"
        "don't mind the colour"
    ),
    "actor cost": (
        "你方便|你少走|你不必走|你不用动|你容易|你拿起来|you don't have to|you won't have to|you won't need|you hardly|"
        "you barely|easy for you|easier for you|easiest for you|you can reach|least effort for you|"
        "you could reach|make it easy on yourself|你用不着动|你不用跑|省得你|你最省力|方便你|你懒得|most convenient for you|"
        "handy for you|handiest for you|easy on your legs|saves you walking"
    ),
    "player cost": (
        "我方便|我少走|我不必走|我不用动|我容易|我拿起来|i don't have to|i won't have to|i won't need|i hardly|i barely|"
        "easy for me|easier for me|easiest for me|i can reach|least effort for me|i could reach|"
        "make it easy on me|我不用跑|省得我|我最省力|方便我|我懒得|most convenient for me|handy for me|handiest for me|"
        "easy on my legs|saves me walking"
    ),
    "far actor_loc": (
        "far from you|离你远"
    ),
    "far player_loc": (
        "far from me|离我远"
    ),
    "effector": (
        "递给你|给你拿|给你用|你用|你自己用|留给你|你拿着|留给他|给她|送给|替他|给人家|对方|for him|for her|for them|for your friend|"
        "to him|to her|to them|give it to|give him|give her|give them|take it to|for somebody else|"
        "keep for yourself|you keep"
    ),
    "quote": (
        "“|”|「|」|:|：|\"|《|》"
    ),
    "reject": (
        "别选|除去|except for|anything but|anything except|not the|whichever isn't|淘汰|isn't|is not|no to|"
        "not that|不是那|只要不|不是这|不要那一|别挑|不要挑|别用|没选|do not select|whichever is not"
    ),
    "neg red": (
        "不是红"
    ),
    "neg blue": (
        "不是蓝"
    ),
    "neg left": (
        "不是左"
    ),
    "neg right": (
        "不是右"
    ),
    "from player": (
        "从我|按我|离我|就我|为我|照我|换成我|relative to me|on foot for me|i was the one|i were|i went|i were to|"
        "my effort|i'd need"
    ),
    "from actor": (
        "you'd need|按你|离你|照你|替你|为你|relative to you|you went|you were to|your effort"
    ),
    "player pick": (
        "我去拿|i'll grab|i'll fetch|我自己拿|我去取|我自己取|我要去拿|i'll go get|i'll pick up"
    ),
    "compare": (
        "还是说|还是要|还是拿|还是选|哪个好|哪把好|哪个更好|哪把更好|要哪把|分不清楚|挑哪一把|选哪一把|which is|which would|which one should|"
        "which to|which umbrella should|which should|can't make up|torn between|should i choose"
    ),
    "number": (
        "头一|头一个|第一|数起|数第|头把|第一把|first one from|first from|first one on|first on"
    ),
    "begin": (
        "而不是|instead of|rather than|over the|as opposed to|而非|不是要|可不是|不是说|不要那个|without moving|"
        "instead of the|rather than the|over that|over this|相比之下不选|不是要你选"
    ),
    "pick player_loc": (
        "递我旁边|拿我旁边|取我旁边|借我旁边|给我旁边|拿我手边|递我手边|递我身边|拿我身边|拿来我这边"
    ),
    "actor far": (
        "out of your reach|farthest from you|furthest from you|你够不着|farther from you|离你最远|"
        "longer walk for you|further from you|你多走几步|你多跑两步|离你更远|你够不到|你走最远|从你那边看最远|你费劲才能拿到|"
        "a hike for you|a longer walk for you|you'd reach last"
    ),
    "player far": (
        "out of my reach|farthest from me|furthest from me|我够不着|farther from me|离我最远|"
        "longer walk for me|further from me|我多走几步|我多跑两步|离我更远|我够不到|我走最远|从我这边看最远|我费劲才能拿到|a hike for me|"
        "a longer walk for me|i'd reach last"
    ),
    "defer": (
        "先放着|留在原地|留着不用|先别动那|别碰它|先不动|留在那里|就放那儿|leave it where it is|not that side|stay where it is|"
        "leave that alone|where it is"
    ),
    "actor near": (
        "离你近|near you|closest to you|closer to you|你顺手|你够得着|省得你走远|你不用走远|你不用走老远|省得你跑远|你不用走很远|你不必跑远|"
        "你不必走远|你不用跑很远|你触手可及|离你更近|你就近|你一伸手|你够得到|你踮脚能拿到|by your hand|you'd reach first|"
        "you can almost touch|you can reach first"
    ),
    "player near": (
        "离我近|near me|closest to me|closer to me|我顺手|我够得着|省得我走远|我不用走远|我不用走老远|省得我跑远|我不用走很远|我不必跑远|我不必走远|"
        "我不用跑很远|我触手可及|离我更近|我就近|我一伸手|我够得到|by my hand|i'd reach first|i can almost touch|"
        "i can reach first"
    ),
}


def vocabulary():
    terms = {}
    for tag, row in CONCEPTS.items():
        for phrase in row.split("|"):
            term = " ".join(tokens(phrase))
            if not term or term in terms:
                raise ValueError(f"Invalid or duplicate term {phrase}: {tag}/{terms.get(term)}")
            terms[term] = tag
    return dict(sorted(terms.items()))
