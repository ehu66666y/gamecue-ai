using System;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // Only the masked line enters these patterns. No target names or
        // utterances from a game are compiled into the reader.
        static class Discourse
        {
            internal static readonly bool Recover = true;
            static Regex Build(string s) => new Regex(s, RegexOptions.CultureInvariant,
                                                      TimeSpan.FromMilliseconds(20));
            internal static readonly Regex FirmStop=Build("(?:^(?:[, ]*)?(?:(?=[哎啊喂欸等])(?:哎呀?|啊|欸|喂|等一下))?[,! ]*(?:快|都|给我)?(?:(?=[住停到打撤收])(?:住手|停手|打住|停下来|停一下|撤销|收手|停住|到此为止))(?:[啊吧了呀]|[,.;!?…]|$)|(?:^|[,.!?])(?:(?=[先就现算还这])(?:先|就|这次|这回|现在|还是|算了))?(?:别|甭|不要)(.{1,4})(?:别|甭|不要)\\1|(?:这回|这次|今天|先|就|还是|得了|都|给我|直接|^.{1,5})(?:先|就)?(?:(?=[不免别省算])(?:免了|省了|算了不做了|不要了|别弄了))(?:[吧啊了]|[,.;!?…]|$)|^(?:[:,! ]*)?(?:no[,! ]+)?(?:abort (?:that|it|this|the (?:request|order|move))|forget (?:the whole thing|the request|my last (?:line|order|command))|cancel (?:that|everything|the (?:request|order|action)))(?: now)?[.?!]*$)");
            internal static readonly Regex Report=Build("(?:(?=[himstwy上他你先刚别又咱她就居总我有每没竟老被让还])(?:没(?:有)?(?:被|让.{1,6}|给)?(?:过|成|错|完)(?:它|)?(?:[呢啊吧了么吗嘛]+)?[.?!…]*$|(?:(?=[又就居总每竟老还])(?:总会|就会|还会|又会|就能|居然|竟然|老是|总是|每次都|就))(?:(?=[偷开自莫])(?:自己|自动|自行|偷偷|莫名其妙|开始))(?:在那儿?)?(?:(?=[么了吗呢啊的起])(?:了|起来|啊|呢|么|吗|的))?[.?!…]*$|(?:被|让)(?:(?=[人他你别她它我谁队])(?:人|谁|别人|队友|它|他|她|我|你|))(?:给|偷偷)?(?:过|完|走|了)(?:(?=[了吗吧呀呢啊啦的])(?:的|啦|啊|了|吧|吗|呀|呢))?[.?!…]*$|(?:(?=[他你先刚别咱她我有])(?:我|你|咱们|他|她|他们|别人|有人|刚才|先前))(?:(?=[上刚已有自还])(?:自己|已经|刚才|上次|有没有|还|有没))?(?:过|完了)(?:那|这)?(?:(?=[个件只张条])(?:个|张|件|只|条))?(?:没|没有|[不难好用成咋吗呢啊吧, ?]{0,9})[.?!…]*$|^(?:(?=[似原天好明本看])(?:本来|原本|天生|好像|似乎|看着|明显|看起来))?(?:就|是|还|一直)?比[^,]{1,12}$|^(?:(?=[mty])(?:the |my |your |that |this ))? [^,.;!?]{1,36} (?:than|compared (?:to|with)) (?:(?=[mty])(?:the |my |your |that |this ))?[.!?]*$|^(?:(?=[histwy])(?:i|you|we|they|she|he|))(?:(?=[ '])(?:'ve| have|'d| had| has))? (?:(?=[aefjno])(?:just |already |actually |finally |also |even |never |only |once |apparently )){1,3} (?:(?=[amty])(?:the |that |my |a |your ))?(?: (?:(?=[abfilmowy])(?:before|yesterday|last|once|myself|already|on my |for |in |with |a while ago))[^,!?]*)?[.!?]*$|^(?:(?=[mty])(?:the|that|this|my|your)) (?:|) (?:(?=[histwy])(?:i|we|you|they|he|she)) [^,.;!?]{1,40} (?:|) (?:was|were|has|had|made|got|didn't|[a-z]+ed|[a-z]+ on)\\b[^]*$|^(?:the )?[^,;.!?]{0,35} (?:since|after|before) (?:a |the |my |your )?[.?!]*$|^(?:[, ]*)?(?:刚才|上次|先前|刚刚)(?:(?=[他你咱她我])(?:你|我|他|她|咱们))?的.{0,5}[^]{0,24}$))");
            internal static readonly Regex Aside=Build("(?:^(?:(?=[ !,哈哎哦啊嗯好欸等诶])(?:哦|诶|欸|嗯|好|等一下|等会儿?|等下|等我下|等我一下|哈哈?|哎|啊|[,! ])){0,4}(?:(?=[你刚前我旁最耳键麦鼠])(?:我(?:先|要|得|去)?(?:(?=[出去吃喝回接])(?:接个?电话|去趟|回个?消息|喝口水|吃个|出门|去一下|接下|去下))|你们聊|鼠标|键盘|耳机|麦克风|(?:旁边|前面|最后|刚才)那(?:行|段|句)(?:话|字|文|台词)?(?:(?=[写好有还里])(?:好像|里|还|写|有))))|(?<![a-z0-9_])(?:(?:(?:(?=[hmty])(?:your|my|his|her|their)) mic(?:'s| is| was)|you're (?:still )?on (?:the )?mic|(?:it|he|she|that) (?:(?=[agosu])(?:usually|always|often|generally|sometimes)) [a-z]{3,}s))(?![a-z0-9_]))");
            internal static readonly Regex Deferred=Build("(?:要是|要不然|如果|万一|除非|才可以|才行动|假[如设装]|(?:(?=[下先回尚待改明晚等过还])(?:[等待]我|下次|回头再|明天|晚点|待会|还没|尚未|先别|改天|过会))|算了|别动[了啊,.?!]*$|别做|别再|甭|不要了|取消|撤[销回掉]|停手|收回|搁着|暂缓|作废|作罢|反悔|不干|打住|我自己|交给我|不用了|不对.{0,4}(?:$|忘|哪)|(?:(?=[先再我没让还])(?:还|我|再|先|让|没))?(?:(?=[决忘想搞犹琢纠考选])(?:想想|想好|想一想|决定|考虑|犹豫|琢磨|纠结|搞清|忘了|忘记|选好|想一下))|(?:(?=[其别另或要])(?:另[一外]|别的|其他|要么|或者))|到底是|[随任]便|拿不准|说不准|不确定|不知道|记不清|一[会边]儿?|两个|全部|一起|都(?:要|行|可以)|接着|随后|之后|然后|再给|和|跟|另外|好像没|只[是想]说|(?:(?=[刚只听已才看说])(?:刚|才|只|已经|说|听|看))过|上次|昨天|从前|曾经|有人|有人说|测试|台词|玩笑|开玩|闹着|玩(?:儿|的)|试(?:麦|音|声音|一下麦)|复述|朗读|背诵|跟读|条件|就是问|能否说|问一下|问问|会怎样|会怎么样|怎么会|为什么|啥意思|什么意思|告诉我|知不知道|有人问|提示|写着|写的|他们|他[说问]|她[说问]|[“”‘’《》「」\\\"]|(?<![a-z0-9_])(?:if(?! (?:you (?:please|don't mind)|it's (?:no )?(?:trouble|bother)|possible|you can(?:[.!?]|$)))|unless|once|until|before|after|then|whatever happens|otherwise|tomorrow|later|yet|waiting|whenever|when(?! you )|ever|yesterday|earlier|already|previously|heard|such as|again and|asked|told|they|he|she|somebody|someone|said to|made me|myself|i'll (?:do|take)|let me|i can handle|i'll handle|hold off|never ?mind|nevermind|don't bother|cancel|forget (?:it|that|the )|ignore|stop|abort|revoke|withdraw|scratch (?:that|it)|drop it|leave (?:that|it|everything) alone|not now|changed my mind|no more|no need|skip (?:it|the )|can't (?:remember|decide|tell)|nothing|kidding|kid|joking|joke|jokes|practi\\w*|mic|messing|teasing|fooling|testing|test|pretend\\w*|example|hypothetical|script|quote|quoted|read|reading|tooltip|line|tutorial|repeating|explain|did you|could i|why|how come|what |who|whether|possibly|either|neither|only one of|any |both|all of|or(?! (?:two|three)\\b)|the others?|another one|haven't|maybe|think|thinking(?! of)|consider|changed|undecided|unsure|decid\\w*|not sure|sure about|torn|might|still thinking|second guess|next time)(?![a-z0-9_])|\\b(?:(?=[acdhisw])(?:as soon as|what(?:'s| was)|how (?:(?=[cdmt])(?:can|do|does|did|much|many|to))|where (?:is|was)|do you know|can you tell|could you tell|would you (?:say|tell)|say |which (?:one|)|is (?:it|there|this|that)|someone's|i was (?:told|wondering)|i used to|i remember))\\b)");
            internal static readonly Regex Negative=Build("(?:(?=[acdilmnrsw不先别并拒没甭])(?:别(?!让|把.{1,5}碰)|甭|没|并不|不想|不要|不用(?!换)|不需要|不肯|(?<!能)不能(?!把|请|帮|给||)|不再|不许|不必|不准|拒绝|不做|先不|不[要许能想必]{0,1}|不|(?<![a-z0-9_])(?:(?=[acdilmnrsw])(?:don't(?! mind)|dont|do not|not|never|isn't|shouldn't|mustn't|can't|can't do|cannot|wasn't|couldn't|won't|wouldn't|leave|avoid|rather than|without|instead of|skip))(?![a-z0-9_])))");
            internal static readonly Regex EndStop=Build("(?:(?:(?=[!,.:;?…不但你先哎哦啊嗯现还])(?:[!?.,;:…]|但|不过|还是|先|现在|啊|哎|嗯|哦|你))(?:(?:(?=[也你先再决可啊就快我现请还这那都])(?:我|再|先|你|这次|就|还是|都|也|请|快|啊|那个|这|决定|现在|可|还是别)){0,4})(?:(?=[不停先别到取够慢我手撤放暂没留等算缓])(?:停|慢着|缓缓|等等?|等下|等一下|等会儿?|不用|不要|取消|撤回|先别|不行|算了|够了|别|不|没事|暂缓|停一下|停下|停下来|到这|到此为止|手下留情|放下|先放放|我来|暂停|停手|别碰|别弄|别动|留着))(?:(?=[一了吧呀哈哦啊啦])(?:了|吧|啊|呀|啦|哈|哦|了吧|一下))?[,!?.…]*$|(?<![a-z0-9_])(?:(?:(?=[abcdefghilnopstw])(?:hold (?:on|up|everything)|pause|forget|wait|hang (?:on|tight)|leave it|hold it|scratch that|no|not|actually|nope|nah|don't|enough|wrong|wrong one|too late|changed my mind|on second thought|sorry,? no|give me a (?:second|moment)|let's not|not today|stop it|let it be|belay that|i take (?:it|that) back))(?: please)?[.?!…]*$)(?![a-z0-9_]))");
            internal static readonly Regex HardNo=Build("(?:^[,!.?…; ]*(?:[: ,]*)?(?:(?=[不先别取我暂还])(?:别|先别|不要|暂时|别再|不准|不许|不能|不想|取消|不用|不需要|我不|还不))|^(?:[ ,!]*)?(?:please |just |actually |oh,? )?(?:(?=[adfilns])(?:don't|do not|never|no |no |not |i don't|i can't|leave it alone|avoid|skip |abort|nothing|no thanks|no need|forget it))\\b)");
            internal static readonly Regex ProhibitAxis=Build("(?:(?=[abcefhimnopstuy下中从倒右左挨旁朝离第背跟边那隔靠])(?:旁边|挨着|背后|边上|下面|隔壁|那个方向|中间的|第二|倒数|从.{0,4}数|左边.{1,5}右|右边.{1,5}左|靠近|离|跟|附近|朝|的[左右]|(?<![a-z0-9_])(?:(?=[abcefhimnopstuy])(?:either side|other side|towards?|around|against|besides?|near|by the|under|below|behind|between|across|beyond|next to|opposite|second|third|penultimate|furthest from (?:(?=[hitu])(?:him|her|the|us|it|))|closer? to (?:(?=[hitu])(?:him|her|the|us|it|))|their|his|her|its|your left|your right|our|our left|our right|my left|my right|your view|you're (?:looking|staring)))(?![a-z0-9_])))");
            internal static readonly Regex Ask=Build("(?:(?=[ !,.;?cdghijklmnopstw…你先劳去只可咱就帮干弄我把拜改替最来现直给能要让请赶还麻])(?:(?:^|[,.!?;… ]|)(?:(?=[你先劳去只可咱就帮干弄我把拜改替最来现直给能要让请赶还麻])(?:你|请|麻烦|劳驾|拜托|能不能|可不可以|要不|能否|能|就|给我|帮我|帮忙|替我|赶紧|先|要|咱们|咱|去|只|来|直接|让我看看|让我瞧瞧|还|还是|最好|先给|把|把它|给它|弄成|我想让你|我想|就要|改成|现在|干脆)){0,6}(?!过|会|吗|没|了没|完没|的话|的是谁|了以后|之后|的那个)|(?:(?=[你先劳可就帮干我把拜替给能要请麻])(?:请|麻烦|能不能|能否|我想让你|帮忙|帮我|给我|替我|拜托|劳驾|你给|先|要不|干脆|把|给|你先|就|可不可以))[^.;?!]{0,14}|(?:(?=[,…也你倒先再吧呢咱啊就帮我来的给请还这那都])(?:的|那个|那只|那把|这只|那份|那个|这把|那块|你|倒是|来|先|就|咱们|你给|请|给我|我想|帮忙|还是|给|再|也|都|啊|吧|呢|,|…)){0,5}(?:下|好|一下|了?吧|了?呗|点|呀|啊|嘛|一|起来|成|行|上|$|[,!.?])|(?:^|[,.?!;…] | )(?:(?=[cdghijklnopstw])(?:ok(?:ay)? |well |hey |just |so |let's |now |please |can (?:you|we) |could (?:you|we) |would you (?:kindly |mind )?|will you |i (?:really )?(?:want|need) (?:you to |a )|i'd (?:like|love) (?:to |you to )|do |help me |(?:go ahead|try) and |how about |kindly )){0,4}(?:[ ,.!?…]|$)|\\b(?:(?=[cmw])(?:can|could|will|would|mind if)) (?:you|we) (?:(?=[ghjkmp])(?:just |please |kindly |maybe |help |go ahead and )){0,4}|\\b(?:(?=[hilmw])(?:when you|i could use (?:a |you to )|i need you to|i'd like you to|i want you to|help me|i need a|i want to|i want a|make me|let's)) ))");
            internal static readonly Regex Modify=Build("(?:改成|改为|改用|改给|改做|改.{0,2}[]|换(?!不)|重来|重说|说错|说岔|嘴(?:快|瓢|滑)|点错|选错|错了|不对|打错|其实|才对|干脆|应该|原来是|还是|我要的是|我的意思是|我说的是|我指的是?|我选|就它|做法照旧|说的是|(?:(?=[就应得要这])(?:这次|就|应该|得|要不))选|这张是给|^是|明明是|搞错|口误|要不|反了|(?<![a-z0-9_])(?:(?:on )?second thought(?:s)?|actually|(?:i )?meant(?: to say)?|i mean|i'll take|i want|i'd rather|i was (?:pointing at|thinking of)|make that|rather|instead|i'm sorry|sorry|hang on|hold up|wrong|wait|no|nope|nah|oops|go with|change|switch|swap|better idea|the opposite|the other|other|[a-z]+ i meant|let's try|correction|i got (?:it|that) wrong)(?![a-z0-9_]))");
            internal static readonly Regex Deliberate=Build("(?:(?=[!,.?acgijklmnpstw…你先只呀呃哈哎哟哦唉啊喂嗯对就帮干应我把换改是替欸现直给能要让请还选麻])(?:(?:(?=[你先只就帮干换改替现直给能要请还麻])(?:要不|干脆|还是|现在|就|麻烦|先|能不能|你给|换成|改成|直接|能否|请|给我|替我|帮我|只))(?:[把给让对往向用就还是它那这个你我来一也只的]|){0,8}|(?:它|[给把对让]它|)(?:(?=[一可吧呗啦好就怎算行])(?:吧|呗|啦|算啦|好[了吗]|行吗|可[以好]|行不|一下|怎么样|就行))|^(?:[哦哎呀啊呃嗯欸唉哈哟喂,!?…]|){0,7}(?:(?=[就应我换改是要选])(?:改(?:成|为|用|给)?|就换(?:成|回)?|换(?:成|回)?|是|要的是|选(?:择)?|我说的是|应该是|应该选|我要的是))|(?:^|[.,!?] )(?:(?=[acgjklnptw])(?:could you |can (?:you|we) |would you |just |please |let's |go ahead and |kindly |try |now |actually )){1,3}(?: |[.?!,]|$)|(?:^|[.,!?] )(?:(?=[acimns])(?:i meant|make that|switch (?:it )?to|swap (?:that|it) (?:for|with)|change (?:it )?to|no,? |actually,? )) ?(?:that |the )?))");
            internal static readonly Regex Select=Build("(?:(?:^|[,.?!…]|)(?:[哦啊嗯好哎呀欸呃唔再先就要来是的个给选定只那这行吧算挑上把拿换成我用得对让咯才]|\\s){0,10}|(?:(?=[可吧呀呢啊好就才的算行这那])(?:吧|才对|算了吧|就行|可以|行了|就它|啊|呀|呢|好了|这个|那个|的话))|(?:^|[,.?!…] | )(?:(?:(?=[acdfghijlmnopstuwy])(?:the|my|your|that|this|our|just|it'?s|now|i|pick|choose|prefer|want|need|do|go|with|for|please|make|only|how|about|use|try|say|let's|maybe|choose|take|a|an)) ){0,6}(?:(?:'s)? fine| is fine| please| then| will do| would| one|[.,!?…]|$))");
            internal static readonly Regex It=Build("(?:它|还是|(?:(?=[一了吧呗才算])(?:了?吧|呗|算啦|一下|才好))|(?<![a-z0-9_])(?:(?=[acijlpst])(?:it|that|this|instead|let's|again|same|just|please|can we|could we|the opposite))(?![a-z0-9_]))");
            internal static readonly Regex Switch=Build("(?:(?=[abcefghimnorstuw不别口嘴我才打换改放是点留看而认说还选错])(?:改[为做成给用去叫]?|口误|说错|错了|[点选看打]错|嘴快|嘴瓢|说岔|不对|换成|才对|是|[别不]是|认错|还是|不[,!]|而是|我的意思|我要的是|我说的是|放着|留着|不要碰|(?<![a-z0-9_])(?:(?=[abcefghimnorstuw])(?:no|oops|er|uh|gah|sorry|instead|but|rather|i meant|meant to say|hold on|wait|actually|make that|scratch|change|hang on|second thought|i want|the other|i mean|forget))(?![a-z0-9_])))");
            internal static readonly Regex Reset=Build("(?:(?:(?=[不口嘴应我才换改是说错])(?:改为|改成|改用|改|换成|说错|错了|口误|不对|嘴瓢|嘴快|才对|我说的是|我要的是|应该是|是))(?:(?=[ !,…了再吧呀哎我才把是给要这那都])(?:吧|了|给|把|才|我|那个|是|要|呀|哎|这次|都|再|[,!…… ]||)){0,6}(?:|)|(?:^|[,.!?]) (?:(?=[aeghimnsuw])(?:no|wait|um|uh|sorry|actually|er|gah|hang on|hold on|i mean|i meant|meant to say))(?:,? (?:(?=[ailpst])(?:i meant|i mean|the|that|let's|actually|please|sorry|))){0,4}[ ,]+(?:|)|(?:|)(?: (?:that|it|the|)){0,3} instead)");
            internal static readonly Regex Tail=Build("(?:别让(?:(?=[他她它我])(?:它|他|她|我|))?(?:[一-鿿]{1,9})[.!?]*$|(?:[,!?.…])别(?:(?=[动压挤碰蹭])(?:动|碰|压|蹭|挤))(?:着|到)?(?:我的|我|了)?[^,.?!…]{1,8}(?:就(?:行|好|成))?[.!?]*$|[,!?] (?:no [a-z]{4,}|i can't (?:see|reach|hear) [^,]{1,16}|so i can't [^,]{1,16})[.!?]*$)");
            internal static readonly Regex LeadEdit=Build("(?:^(?:[哎嗯啊呀,!? ]|){0,6}(?:(?=[不等错])(?:不|等等|等下|等会|错了))[,!.?…]|^(?:[a-z]+, ){0,2}(?:(?=[hnow])(?:no|wait|oh|hang on|hold up|nah|nope))[,!?.] )");
            internal static readonly Regex Inquiry=Build("(?:(?:(?=[另挑换改是选那])(?:换|改|改成|换成|另一个|选|挑|那种|那个|是))(?:(?=[可呢够好如怎行])(?:呢|如何|怎么样|行吗|可以吗|够吗|好不好|好么))|(?:^|[,.!?] )(?:can we |could we |let's |how about )?(?:make that |go with |choose |pick )?(?:one of (?:the )?|a |an |another )?(?:(?=[ !,.?s])(?:s| instead|,| please|[.?!])))");
            internal static readonly Regex Joint=Build("(?:(?=[abenptw一两再各同并接然而还都顺])(?:一[并起]|两个|一个个|各自|都(?:(?=[做来行要])(?:要|来|行|做|))|再来(?!一[个枚只份张条本块盒件次片])|还要|还有|接着|接下来|顺便|(?:然后|并且|同时|而且)|和|跟|(?<![a-z0-9_])(?:(?=[abenptw])(?:both|and then|then|also|as well|at once|together|each|next one|too|plus|and the|as well as|while you))(?![a-z0-9_])))");
            internal static readonly Regex Axis=Build("((?:(?:(?=[偏挨最靠顶])(?:最(?:靠|偏|边上[的那])?|靠最?|顶|挨着|偏))左(?:(?=[侧头手方的端边那面])(?:边|侧|面|手|端|那|的|头|方))|(?<![a-z0-9_])(?:(?:(?:(?=[aot])(?:to|on|at|toward|over on|all the way (?:to|on))) (?:my |the )?(?:very |far |extreme )?left|(?:(?=[efv])(?:very |furthest |farthest |far |extreme ))left|leftmost))(?![a-z0-9_])))|((?:(?:(?=[偏挨最靠顶])(?:最(?:靠|偏|边上[的那])?|靠最?|顶|挨着|偏))右(?:(?=[侧头手方的端边那面])(?:边|侧|面|手|端|那|的|头|方))|(?<![a-z0-9_])(?:(?:(?:(?=[aot])(?:to|on|at|toward|over on|all the way (?:to|on))) (?:my |the )?(?:very |far |extreme )?right|(?:(?=[efv])(?:very |furthest |farthest |far |extreme ))right|rightmost))(?![a-z0-9_])))|((?:(?:(?=[在挨离距跟靠])(?:离|距离|挨|靠|跟|在))你(?:(?=[位现站身这那附])(?:这边|现在|站的地方|这里|身边|位置|附近|那边))?(?:(?=[更最比离算紧身隔靠])(?:离得|身边|更|紧|靠得|隔得|最|最近|算|比较)){0,3}近|(?<![a-z0-9_])(?:(?:the |one |very )?(?:nearest|closest)(?: (?:(?=[iopt])(?:thing|object|item|one|piece|target)))? (?:from|to|where|by) (?:where )?you|you are|you're (?:standing|at))(?![a-z0-9_])))|((?:(?:(?=[在挨离距跟靠])(?:离|距离|挨|靠|跟|在))你(?:(?=[位现站身这那附])(?:这边|现在|站的地方|这里|身边|位置|附近|那边))?(?:(?=[更最比离算紧身隔靠])(?:离得|身边|更|紧|靠得|隔得|最|最近|算|比较)){0,3}远|(?<![a-z0-9_])(?:(?:the |one |very )?(?:farthest|furthest)(?: (?:(?=[iopt])(?:thing|object|item|one|piece|target)))? (?:from|to|where|by) (?:where )?you|you are|you're (?:standing|at))(?![a-z0-9_])))|((?:(?:(?=[在挨离距跟靠])(?:离|距离|挨|靠|跟|在))我(?:(?=[位现站身这那附])(?:这边|现在|站的地方|这里|身边|位置|附近|那边))?(?:(?=[更最比离算紧身隔靠])(?:离得|身边|更|紧|靠得|隔得|最|最近|算|比较)){0,3}近|(?<![a-z0-9_])(?:(?:the |one |very )?(?:nearest|closest)(?: (?:(?=[iopt])(?:thing|object|item|one|piece|target)))? (?:from|to|where|by) (?:where )?me|i am|i'm (?:standing|at))(?![a-z0-9_])))|((?:(?:(?=[在挨离距跟靠])(?:离|距离|挨|靠|跟|在))我(?:(?=[位现站身这那附])(?:这边|现在|站的地方|这里|身边|位置|附近|那边))?(?:(?=[更最比离算紧身隔靠])(?:离得|身边|更|紧|靠得|隔得|最|最近|算|比较)){0,3}远|(?<![a-z0-9_])(?:(?:the |one |very )?(?:farthest|furthest)(?: (?:(?=[iopt])(?:thing|object|item|one|piece|target)))? (?:from|to|where|by) (?:where )?me|i am|i'm (?:standing|at))(?![a-z0-9_])))|((?:(?:(?=[准屏我正视镜])(?:我|我的|屏幕|准星|正中|镜头|视线))(?:(?=[一准屏正现的目眼视这])(?:眼下|视野里?|正在|目前|现在|正|一直|眼睛|这会儿|眼前|眼里|屏幕|视野|视线|准星|的)){0,5}(?:(?=[中对指朝正盯看瞄])(?:盯|看着|瞄|正中|中间|指着|指的|对准|看向|中央|朝向))|(?<![a-z0-9_])(?:(?:(?:what |one |that |this )?(?:i am|i'm|i)(?: (?:(?=[cdjrs])(?:just|currently|directly|right|still|really)))? (?:(?=[afglps])(?:looking|staring|gazing|aiming|pointing|focused|focusing|squinting))(?: (?:(?=[djrs])(?:square|squarely|right|directly|straight|just)))? (?:at|on)|(?:center|centre|middle) of (?:my|the) (?:(?=[cdsv])(?:view|screen|vision|sight|crosshairs?|display))|(?:in|under) my (?:cursor|crosshairs?|reticle)))(?![a-z0-9_])))");
            internal static readonly Regex UnknownFrame=Build("(?:(?=[abcefhilnopstuwy他你别她它对我离视谁跟靠])(?:别人|你看|他|她|它的|它那|靠它|离它|对方|跟它|你那边的[左右]|[它你我谁]的?[左右](?:手|边|侧)|视野外|(?<![a-z0-9_])(?:(?=[abcefhilnopstuwy])(?:facing|next to|besides?|behind|across|opposite|between|either|other side|one of|next|several|third|last|from it|his|him|her|it is|its|their|closer to|further than|farther than|closer than|around|other|used to|used to be|was|were|previous|earlier|yesterday))(?![a-z0-9_])))");
            internal static readonly Regex Common=Build("(?:(?=[ijlopstw就这那])(?:那种|那件|那个|那只|那边|这只|那把|那台|这个|那个|这个|那条|那团|那个|这张|[]{2}|就[要是]|^(?:吧|,|的|那)|(?<![a-z0-9_])(?:(?=[ijlopstw])(?:shaped like|that|like|the one|please|the|other|this|just|with|in the))(?![a-z0-9_])))");
            internal static readonly Regex Doubt=Build("(?:(?=[ !,.;?acghilmnsw…不也仍先其再哎在应思想我拿换改是暂正没犹现琢目等算纠给考要让还这都需])(?:(?:我|现在|还|仍然|都|暂时|正|目前|这会儿|^)(?:(?=[不也仍先再在正没要还需])(?:先|再|还|也|仍|需|要|正|正在|在|没|不得不)){0,4}(?:(?=[再思想拿犹琢纠考])(?:考虑|考虑考虑|琢磨|犹豫|拿不准|纠结|思考|想一想|考虑一下|再想会儿|再想想))(?:(?=[一中了会吧呢哈啊好完明清看着])(?:呢|一下|会儿?|看看|中|着|好|完|了|吧|哈|啊|清楚|明白)){0,4}[.!?…]*$|我(?:(?=[仍其暂根现自还都])(?:还|仍|都|自己|根本|现在|暂时|其实))?(?:还|没|也)?(?:没[有能]?|不)(?:(?=[决同定想打拿清知确选])(?:打算|知道|确定|决定|定下|选好|拿定|想好|同意|清楚))(?:选|挑|哪|要|怎么|是谁||呢|吧|的|啊|关|做|用|换|怎么|到底|是|该|拿|行|[,?!…;.]|$)|(?:等|让|给)我(?:多|再|先|仔细)?(?:(?=[做想拿捋斟琢考])(?:考虑|想想|想一想|想(?:个|一)?下|斟酌|琢磨|捋一捋|拿定主意|做决定))|(?:[,;.…!?]|^)(?:(?=[不其哎应我换改是算还])(?:不对|哎呀?|其实|我|我是|我要|我想|换成|还是|改成|算了|不是|应该是|我说的|我是说|是那个)){1,4}(?:(?=[就是的这那])(?:那个|那|这|就|是|的))?\\.{2,}$|(?<![a-z0-9_])(?:(?:(?:i|we) )?(?:(?=[chs])(?:haven't|have not|hadn't|still haven't|can't|cannot|couldn't)) (?:(?=[aeqry])(?:quite |yet |really |actually |even ))?(?:(?=[cdfmprstw])(?:picked|chosen|settled|made up|decided|worked out|make up|pick|decide|choose|figure out|settle on|remember|recall|tell which))|(?:let|give|allow) (?:me|us) (?:(?=[abjlmopst])(?:just |a |one |another |second |pause |moment |minute |time |to |bit |to just |another |little )){0,6}(?:(?=[cdprtw])(?:think|consider|decide|choose|pick|weigh|reconsider))|(?:i|we) (?:need|want) (?:more )?time to (?:decide|choose|think)|i'm (?:not sure|undecided|still thinking))(?![a-z0-9_])|(?:^|[ ,.;!])(?:(?=[acimnsw])(?:i (?:meant|mean|want)|actually|sorry|no,? i mean|wait,? i meant|switch to|change (?:to|that to)|make that))(?: (?:(?=[admot])(?:that|the|a|my|other|different|this))){1,3}[.?!…]*$))");
            internal static readonly Regex Background=Build("(?:[^我你,？！.?]说(?:是|要|刚|下|上|让|给|把|要是|可以|会|能|想|的|好|请|明|今|昨|不|这|那|有|[,]|\\s||)|(?:和|跟|对)我[讲说]|不是我|不是|不是那个|可不(?:是|要)|可能|未必|大概|假如|假定|要不是|早就|本来|本应|原本|自动|自行|自己|总是|上回|其实我只|我最?喜欢|这句话|看到|看见|发现|听到|听说|谁知道|当时|翻译|念出来|引用|照读|复读|读一遍|抄一遍|用不着|用不到|我自己来|已经有了|不再需要|演示|教学|例子|例句|说一遍|拼写|描述|解释|(?:|)(?:(?=[了以会到多够太它得怎是更有现的真能要还这那需])(?:它|这个|那个|的话|以后|真的|现在|还|有没有|是不是|会|会不会|得|了|到底|怎么|能|要|太|更|多少|有多|够|需不需要)){0,4}(?:后果|安全|危险|费|累|耗|贵|快|慢|疼|麻烦|好处|什么|多久|多长|多远|多少钱|几|值|风险|难不难|容易|管用|作用|需要|得分|[一-鿿]不[一-鿿])|(?<![a-z0-9_])(?:(?:(?=[cdw])(?:can|could|would|will|did|do)) (?:you|we) (?:please |maybe |just |kindly )?(?:(?=[depqrstw])(?:say|translate|repeat|spell|explain|define|describe|quote|pronounce|read|type|print|write out|teach|tell me))|i (?:can|could) (?:(?=[abjos])(?:just |about |barely |almost |still |only ))*(?:(?=[hmrstw])(?:make out|hear|see|spot|watch|tell|read))|wonder(?:ing)?|apparently|they say|i heard|wording|discuss\\w*|mentioned|spelling|means|meaning|i was just|reminds me|i once|i saw|i've seen|used to|has been|have been|went|would it|does it|did it|does that|has anyone|as an example|makes me|i (?:(?=[aehlmr])(?:love|like|adore|hate|miss|enjoy|remember))|favorite|favourite|asked me|is my|is the|is a|as if|what would|how (?:(?=[efhlmos])(?:safe|hard|long|fast|far|many|often|much|expensive)))(?![a-z0-9_])|(?<![a-z])(?:(?=[adhimsw])(?:is|was|are|were|does|did|should|must|has|have)) (?:(?=[ahimostwy])(?:it|that|this|the|my|our|a|there|he|she|we|you|anyone))\\b)");
            internal static readonly Regex Clarified=Build("(?:(?=[ipt就我才重])(?:重说|重来|我说的是|就要|才对|(?<![a-z0-9_])(?:(?=[ipt])(?:that one|this one|instead|please|i meant|i mean|i want))(?![a-z0-9_])))");
            internal static readonly Regex StrongEdit=Build("(?:(?:(?=[不只干换改要请还麻])(?:干脆|要不|还是|不如|改成|换成|请|麻烦|只要))(?:[你给把我那就它个这还是先]|){0,7}(?:它|吧|好|呢|就行|算啦|[?.!]|$)|(?:^|[ ,.!?])(?:(?=[ahnow])(?:oh,? |wait,? |no,? |actually,? |on second thought,? |hang on,? ))*(?:(?=[cijlpw])(?:let's|please|just|can we|could we|would you|i want to)) (?: it| that| this)?(?: instead| please)?[?,.! ]*$)");
            internal static readonly Regex TakeLast=Build("(?:(?:(?=[不其嘴我换搞改是点等而说请还错])(?:换成|改为|改成|改|其实|而是|我要|是|请把|等一下|还是|不对|搞错|说错|点错|错了|嘴瓢|嘴快))(?:[一-鿿,!.?… ]{0,9})(?:|)|(?:^|[,;.!?] )(?:(?=[aghimnosw])(?:wait|on second thought|hold on|no|oops|sorry|actually|hang on|i meant|i mean|gah|oh|i'd rather|i want to|make that))(?:(?:[,!? ]+)(?:(?=[ailnopstw])(?:i meant|i mean|i want to|the|that|let's|actually|please|sorry|oh|wait|no|))){0,4}[ ,]+(?:|))");
            internal static readonly Regex KeepFirst=Build("(?:(?:[,.!?]|^)(?:(?=[先另可后就已得想我继要还那])(?:另一个|我|后面|先|那边|想|要|继续|还要|还是|就|得|已经|可以|那|那个)){0,5}(?:(?:留|保留|护)着|(?:(?=[你先就得我继还])(?:先|就|得|还是|继续|你|我|还))?(?:(?=[先已我放没留那])(?:留着|放着|我有|那个我有|那份我有|没干|已经|先不动)))|(?:^|[.,!?] )(?:i (?:want|need) to |please |just )?(?:keep|save|leave|hold on to) (?:the |that |my )?)");
            internal static readonly Regex Repeated=Build("(?:(?:(?=[再接然继还顺])(?:再|然后|接着|还要|顺便|继续))|(?:过|后|完).{0,6}|(?<![a-z0-9_])(?:(?=[abot])(?:twice|again|and then|one more|both|then|as well|and also))(?![a-z0-9_]))");
            internal static readonly Regex Detached=Build("(?:.{0,18}(?:(?=[!,.?…不与但到另和或换改旁替离而要跟还那靠])(?:[,!.?…]|靠|跟|离|与|和|另|到|要|换|不要|但是|不是|替|改成|还是|或者|那边|旁边|而不是)).{0,20}|(?<![a-z0-9_])(?:(?=[abcfilnorstvw])(?:for|instead|than|next to|other|swap|rather|change|like that|no|not|and|versus|but|by|from|behind|between|near|before|after|over|with|at|opposite|beside|or|replacing))(?![a-z0-9_]))");
            internal static readonly Regex Qualifier=Build("(?:(?:^|[ ,.])(?:the |that |other |this )?[,.;] (?:the|that|this|the very) (?:[a-z]+ )?| ?|(?:(?=[一似形的般这那])(?:那[个层种条团件棵只]|这[个层种条团件棵只]|似的|形状的|的那种|那一只|那把|一样的|形的|般的|的那个))| (?:(?=[cilnostw])(?:shaped like |in the shape of |that looks like |with a |like |of |called |named |with the shape of ))(?:the |an? )?)");
            internal static readonly Regex OrderTail=Build("(?:(?:^|[,;.!?…])(?:(?=[你先哎啊好就帮把用直给要请还那麻])(?:你|麻烦|请|帮我|要不|还是|先|给我|把|那个|就|用|直接|[哎好啊]|)){0,5}(?:(?=[你先再就帮快慢我稍给请赶那麻])(?:稍微|稍|再|先|请|给我|我想|给它|你|麻烦|帮忙|帮我|请你|那[个把团条件只]|就|慢慢|快|赶紧)){0,3}(?:(?=[一上下了你再可吧呀呗啊好就成来点给行谢起])(?:一点|点|成|行|好|一下|行不行|可以|行吗|你看|好吧|吧|啊|呀|好吗|了吧|上|下来|起来|给我|来|再|呗|谢谢|就行)){0,5}(?:$|[,.!?…])|^(?:please |hey,? |,? )?(?:(?=[cjw])(?:can you |will you |could you |would you |just ))? (?:(?=[amt])(?:the |a |an |that |this |my ))?(?:(?=[ ,])(?: for me| please| now| already| instead|, please))?(?:$|[.,!?…]))");
            internal static readonly Regex LastWord=Build("(?:(?:^|[，、;.,!?…—]) *(?:(?:(?=[ahnopsw])(?:no|wait|actually|sorry|please|ok|well|hey))[ ,.!]+){0,3}(?:(?=[acdfhnsw])(?:stop|halt|cancel|abort|nevermind|never mind|hold it|stand down|scratch that|forget it|drop it|withdraw that|do nothing))(?: please| now| right now)?[!.,…]*$|(?:^|[，、;.,!?…—]) *(?:(?=[不你别哎啊喂快请都])(?:不|快|都|请|你|啊|别|喂|哎)){0,2}(?:(?=[住停到取打撤算给])(?:住手|停下来|停下|停手|打住|停|撤销|取消|算了不做了|撤回指令|给我停下|到此为止))(?:(?=[一了吧啊啦])(?:吧|啊|啦|了|一下))?[!.…]*$)");
            internal static readonly Regex LiteralMeta=Build("(?:(?<![a-z0-9_])(?:(?:i|you|someone|somebody|she|we|they|he|other player|another player|my friend|the guide|the game|that person|[a-z]+ in chat) (?:(?=[ahjo])(?:had |has |just |once |also |already ))?(?:(?=[aeiortuw])(?:asked|told|urged|wanted|instructed|requested|invited|expected|reminded|ordered|advised)) (?:(?=[hmtuy])(?:you|him|me|her|us|them)) (?:not )?to)(?![a-z0-9_])|(?<![a-z0-9_])(?:(?:(?=[depqrstw])(?:read(?: out)?|spell|say|translate|repeat|type|explain|quote|define|pronounce|recite|sing|write)) (?:(?=[mt])(?:the |this |that |my |those |these ))?(?:(?=[ceilmpsvw])(?:phrase|words?|sentence|command|line|example|caption|instructions?|verb|message)))(?![a-z0-9_])|(?:(?=[他你刚别同她广我有那队])(?:他|有人|别人|你|同伴|她|队友|同事|广播|那人|我刚才|我刚刚|刚才我))(?:(?=[刚已还])(?:已经|刚才|还|刚|刚刚))?(?:(?=[写告坚想提要让说])(?:说|告诉|要求|让我问|提到|写了|坚持|想要))(?:(?=[他你叫应得我要让])(?:你要|应该|要你|得|让我|要我|他们|叫你|让你|你得|我要|应该让你|我必须))|(?:(?=[写念抄拼翻解说读重])(?:念|读|说|翻译|解释|拼|写|抄|重复))(?:(?=[一下出给])(?:出|一下|一遍|给我听|给我看|下))?(?:(?=[这那])(?:这个|那句|这段|这个|这行|这条|这句))(?:(?=[例口台命字指词话])(?:字|词|话|例句|口令|指令|命令|台词)))");
            internal static readonly Regex ExcludeOnly=Build("(?:^(?:[哦嗯啊唉哈欸对错不,!.?… ]|){0,5}(?:(?=[倒其刚可并我才指真要说选])(?:说的|指的|选的|要的|我|其实|真|可|倒|并|才|刚才)){0,4}(?:(?=[不别又可并没])(?:不是|可不是|又不是|不该是|没说|并非|不要|别选|没选))(?:(?=[这那])(?:那个|那个叫|那只|那条|这次|这把|这件|这个))?(?:(?=[了吧呀呢哈啊啦嘛才那])(?:那只|那个|了|啊|哈|呀|呢|吧|啦|嘛|才对))*[.?!…]*$|^(?:[ ,:]+)?(?:i (?:didn't|don't|never|did not) (?:(?=[acmsw])(?:mean|say|choose|ask for|want|suggest)) |not |anything but |except )(?:the |that |this |my )?(?: one)?[.?!]*$)");
            internal static readonly Regex NotAddressed=Build("(?:^(?:小[一-鿿]|老[一-鿿]|阿[一-鿿]|[一-鿿]{1,3}(?:(?=[先同哥姐小师老队])(?:哥|姐|老师|师傅|同学|队长|先生|小姐|同伴|同事)))[,! :]+(?:(?=[你先去帮快把替给请])(?:你|去|请|你们|快|先|替|给|帮|把)){0,5}|^(?!(?:(?=[abcdefghjlmnopqrstuwy])(?:hey|h(?:i|uh|ello|m+)|oh+|wo+w|ow|u+h+|u+m+|er+|e+h+|a+h+|ok(?:ay)?|alright|no+|now|hold|look|yes|yeah|yep|you|nope|wait|hey|sure|oops|nah|sorry|actually|fine|like|right|well|please|just|quick|man|dude|mate|friend|buddy|pal|boss|thanks|listen|stop|next|cool|yup|so|first|anyway|then|last|wrong|great|good|easy|finally|perfect|done))\\b)[a-z]{2,18}[,;:]+ (?:(?:(?=[cfghjkmpwy])(?:you|go|can|could|would|will|please|kindly|just|help|me|first)) ){0,5})");
            internal static readonly Regex Description=Build("(?:(?=[adhilmnostwy以你刚哪回将就已待意改明是稍等过这])(?:^(?:[ ,!?]*)?(?:(?=[你刚就已这])(?:你|已经|刚才|刚|就|这就|你把|你已经))?(?:(?:过|完|好)?(?:(?=[个你我的这那])(?:这|那|个|我|你|的)){0,4}|(?:已经|刚才|就)?(?:完|好|过)?)了(?:(?=[么吗呀啊嘛没])(?:么|吗|没|没有|啊|嘛|呀))?[!?]*\\?[!?]*$|^(?:[ ,!?]*)?(?:(?=[你意是])(?:你(?:(?=[想意指是说问])(?:说|问|指|想要|说的是|指的是|是说|意思是))|你的意思(?:是)?|意思是|你刚才说|你是要|是不是让))(?:把|要我|让|我|说|去|是|给|帮|先|你|[,]|\\s){0,6}[^,.!?]{0,36}\\?[?!]*$|^(?:(?=[以哪回将待改明稍等过])(?:过会儿?|过一阵子?|改天|明天|将来|以后|待会儿?|稍后|回头|等到|哪天))(?:(?=[,也会你再可咱大就我是能要])(?:我|我们|咱们|大家|你|就|可以|再|能|要|会|也|是不是|,)){0,7}|^(?:(?=[ailnost])(?:later(?: on)?|in a while|in the future|tomorrow|some ?day|one day|next time|afterward[s]?))(?:,? (?:(?=[cijmpswy])(?:we|you|i|can|could|should|will|just|may|might|probably|maybe|i'll|we'll|you'll))){1,7} |^(?:so,? |wait,? |hang on,? )?(?:(?=[adiwy])(?:(?:(?=[adw])(?:do |did |are |were |would ))?you (?:(?=[amst])(?:mean|meant|mean to say|said|saying|talking about|asking|asking me to))|am i supposed to|you want me to|are you sure|did i hear|did you say|i'm supposed to|is it safe to)) [^,.;!?]*\\?[?!]*$|^(?:(?=[moty])(?:the |that |my |this |our |your ))?(?: one| item| thing)? (?:(?=[hlnrsw])(?:needs|wants|has|says|worries|looks|seems|requires|shows)) [^,;?!]{1,60}[.!?]*$|^(?:,? )? (?:the |that |my |a )?\\? (?:(?=[ahinortwy])(?:in|at|on|with|are|right|really|here|this|what|who|you serious|why|how|now|is)) [^?]{0,35}\\?[!?]*$))");
            internal static readonly Regex NounUse=Build("^(?:the |that |this |my )?(?: one)?[,;.]? (?:(?=[abdorsu])(?:back|over|up|down|straight|right|all the way|right back|back again)) ((?:(?=[afiot])(?:to|into|onto|at|on|in|from)) (?:the |a )?)(?: please|, please)?[.!]*$");
            internal static readonly Regex Substitute=Build("(?:^(?:(?=[ !,.?…不停哎唉啊好等算])(?:哎|等下|停|等等|不|算了|唉|好|啊|[,!.?… ]|)){0,5}(?:(?=[不先别甭])(?:先别|别|不要|不用|甭))(?:(?=[这那])(?:那个|那只|那件|那条|那把|这次))?(?:(?=[了先吧啊啦那])(?:那只|那个|那条|那件|那把|先|了|啦|啊|吧)){0,3}[,.!…]+(?:(?=[你就我改直给请还])(?:给我|我|改|就|还是|请|你|直接)){0,3}(?:(?=[换改要选])(?:换|改|改成|换成|换回|换到|选|要))(?:那个|那只|那件|那把)?[啊呢吧了呀呗,!?.]*$|^(?:no,? |wait,? |actually,? )?(?:don't|skip|do not)  (?:the |my |that |this )?[,!.;] (?:please |actually |just )?(?:(?=[cgmpsu])(?:switch to|change to|make (?:it|that)|use|pick|go with)) (?:the |that |this )?(?: one| please| instead)*[.?!]*$)");
            internal static readonly Regex Contrast=Build("(?:^leave (?:it|this|that) (?:(?=[aiotw])(?:in|inside|on|there|out|as it is|open|where it is|alone for now))(?:,? (?:and|but)|,|\\.|;) (?:just |instead |actually |please )? (?:that|it|this)(?: instead| please| now| for me)*[.!]*$|^它(?:先)?别(?!动|碰|拿|再|弄|做|管)[一-鿿]{1,4}[,.](?:(?=[先就帮往换改直给还])(?:还是|往里头|往里|就|给它|直接|改成|换成|帮我|先)){0,4}(?:(?=[一去吧好就])(?:就行|吧|去|一下|好了|就好))*[.!]*$)");
            internal static readonly Regex Unit=Build("(?:^(?:[, ]*)?(?:(?=[你先帮往把现给请麻])(?:把|给|往|帮我把|请把|请给|麻烦|现在可以|你就|先))(?:(?=[这那])(?:那个|这只|这个|那只|那把|那台))?(?:(?=[上中内后根的边里])(?:上面|里|里面|上|中|内|边上|后面|的外面|的底座|的边|的封面|根部))?(?:(?=[你先帮替给请麻])(?:你|请|替我|给我|麻烦|帮我|先))?(?:(?=[一了可吧呗好就成点行谢])(?:就行|了|吧|呗|一下|点|就好|成吗|行吗|行不行|可以吗|好吗|谢谢))*[.!?]*$|^(?:(?=[再多帮来给要请])(?:来|再来|要|请给我|帮我|给我|再给我|多来|再做))一[个件枚条份块本次张只盒片](?:吧|呗|啊|行吗)?[.!?]*$|^(?:please |just |could you |can you )?(?:(?=[abglmpt])(?:|add|put|give|make|let|take|bring)) (?:my |this |that |the )?(?: )?(?: (?:(?=[fiot])(?:to|into|on|in|for)) (?:my |the )?[a-z]+)?(?: please|, please| for me)?[.?!]*$)");
            internal static readonly Regex Restate=Build("(?:^(?:[,:,!? ]*)?(?:(?=[你先就帮干我把替来直给要请那麻])(?:请|麻烦|给|帮我|帮|你|先|替我|就|直接|把|给我|来|要|干脆|我要|那就)){0,4}(?:(?:(?=[你先就帮给])(?:你|先|就|给我|帮我))?|(?:(?=[一下个这那])(?:那|这|个|下|一下)){0,3})(?:(?=[一了吧呀呗呢哦啊啦])(?:吧|呗|啊|呀|啦|哦|呢|了|一下))?[,;.!?…]+(?:[一-鿿]{1,6}还没[一-鿿]{1,7}[,.!…]+|(?:(?=[ !,.…不刚口呃哎哦啊我等说还错])(?:不对|口误|说错了|刚才说反了|等等|哎呀|哦|呃|还是|我看|不|啊|等会|错了|[.!,… ])){0,6})(?:(?=[我换改直要还])(?:改成|改用|换成|要不还是|改为|改|还是|直接改成|我说的是|我是说))(?:(?=[先只就帮往把直给])(?:给我|给它|把它|先|就|直接|只|给|往|帮我)){0,3}(?:(?=[一可吧呀呗啊啦好它就算行])(?:它|吧|啊|就行|呀|一下|算啦|好了|呗|啦|行吗|可以吗)){0,3}[.!?…]*$|^(?:,? )?(?:(?:(?=[cgijpw])(?:please|can you|could you|would you|just|i want you to|go ahead and)) ){0,3} (?:(?=[amt])(?:a |my |their |the |that |this ))?[,.;!?… ]+(?:(?:(?=[aehimnosuw])(?:nope|uh|oh|no|nah|hang on|wait|oops|er|sorry|hold on|hold up|stop|actually|i meant|i mean|my bad|scratch that|on second thought))[,;.!?… ]+){1,5}(?:(?:(?=[cdijlmpwy])(?:please|just|do|you|can we|could you|why don't you|let's|i'd rather|i want to|i need to|i meant to|meant to say)) ){0,3}(?: (?:(?=[finpt])(?:it|that|this|that one|instead|please|now|for me))){0,4}(?:[,.!]+ (?:sorry|thanks|please|my bad))?[.?!]*$)");
            internal static readonly Regex ClassEdit=Build("(?:^(?:[嗯哦啊哎呃唔欸,.…!? ]|){0,8}(?:(?=[其就应我换改是要还选那])(?:那就|那是|就选|就|改成|换成|要|是|我要|应该是|我指的是|其实是|我说的是|选|就这个|还是选)){0,2}(?:(?=[先吧呀呗呢啊好就才这那])(?:那[只条个件把台块团颗枚棵]|这个|那个|才对|吧|啊|呢|呀|先|就行|好了|呗)){0,3}(?:[,!…]+(?:(?=[就我])(?:就|我|我是|我刚才|我说的|我刚刚))?(?:(?=[指要说选])(?:指的|指着的|指的是|选的|说的|选的是|说的是|指|要))(?:那|这)[件个把台只块团条张]|[,!…]*谢谢)?[.!?]*$|^(?:,? )?(?:(?=[hijlmpt])(?:please |just |this |that |the |it's |let's do |let's go with |i meant |how about |make it |i'd like |i want )){1,4}(?: one)?(?:[, ]+(?:(?=[finopt])(?:now|please|thanks|instead|thank you|for me|if you please|of course))){0,3}[.?!]*$)");
            internal static readonly Regex Join=Build("(?:(?: ?|那[条个件把台团只块枚棵]|这[条个件把台团只块枚棵]|的那[条个件把台团种只块枚棵]|那一[个只件]|一样的|形状的)| (?:(?=[cilnst])(?:shaped like|in the shape of|that looks like|like|called|named)) (?:a |an |the )?)");
            internal static readonly Regex NeedChoice=Build("(?:(?:|哪个|哪[一件台张枚只个条]).{0,22}(?:(?=[不你具哪拿看还选])(?:你(?:就)?(?:随便选|随便挑|看着办)|不太清楚|拿不准|不知道挑|还没选定|选哪|看不见|看不清|哪一[个件只条]都行|具体哪))|(?<![a-z0-9_])(?:(?=[acehnosw])(?:either one|either |whichever |any of them|any |not sure which|no idea which|can't see (?:the |which)|can't tell which|haven't picked|still picking|one of (?:those|the|these) [a-z]+s))(?![a-z0-9_]))");
            internal static readonly Regex ChangeOnly=Build("(?:(?=[acdfhlnsw不住停先别取撤收算])(?:不用|不要|先不|不必|别|不准|取消|停下|住手|撤销|停手|收回|算了|(?<![a-z0-9_])(?:(?=[acdfhlnsw])(?:cancel|drop|stop|don't|not|leave|skip|never|forget|scratch|wait|abort|hold off|do nothing|do not))(?![a-z0-9_])))");
        }

        // An affirmative score can support an edit. It must never fill a
        // missing identity, create an affordance or carry a rejected target.
        bool OfferedComplement(string offered, Match part, Span verb)
        {
            string suffix=part.Groups[1].Value+verb.Alias;
            foreach (var x in vocabulary)
                if (x.role==Verb && x.key==offered && x.alias.EndsWith(" "+suffix, StringComparison.Ordinal))
                    return true;
            return false;
        }

        Result Enrich(Result result, Utterance u, string text, TurnContext frame,
                      long tick, string offered, string subject)
        {
            var found=ReadEarlier(result,u,text,frame,tick,offered,subject);
            string line=u.Line;
            if (found.Route=="stale" || found.Reason=="timeout" || text.Length>160 ||
                line.Length>144 || line.IndexOf('\0')>=0) return found;
            int verbs=u.Actions.Count, nouns=u.Names.Count;
            if (found.Route!="cancel" && (Discourse.LastWord.IsMatch(text) || Discourse.FirmStop.IsMatch(line)))
                return Hold("withdrawn_order","cancel");
            if (found.Route!="cancel" && (verbs>0 || nouns>0) && Discourse.Report.IsMatch(line))
                return Hold("described_event","none");
            var doubt=Discourse.Doubt.Match(line);
            if (found.Route=="preview" && doubt.Success &&
                !u.Actions.Any(s=>s.Position>=doubt.Index+doubt.Length))
                return Hold("pending_revision");
            if (found.Route!="cancel" && (nouns+verbs>0))
            {
                if (verbs>0 && Discourse.LiteralMeta.IsMatch(text)) return Hold("quoted_request","none");
                if (nouns==1 && Discourse.ExcludeOnly.IsMatch(line)) return Hold("excluded_only");
                if (verbs>0 && Discourse.NotAddressed.IsMatch(line)) return Hold("unknown_listener","none");
                if (Discourse.Description.IsMatch(line)) return Hold("commentary","none");
            }
            if (found.Route=="preview" && glossary!=null && offered!="" && verbs==1 && nouns==1 &&
                u.Targets.Count==1 && found.Verb!=offered && HasVerb(offered))
            {
                var prep=Discourse.NounUse.Match(line);
                if (prep.Success)
                {
                    if (!Discourse.Recover || !OfferedComplement(offered,prep,u.Actions[0]))
                        return Hold("noun_usage");
                    return Review(BindEditPair(offered,u.Targets.First(),"offered_phrase",text,frame,tick),u,subject);
                }
            }
            if (!Discourse.Recover || found.Route=="preview" || glossary==null ||
                nouns>3 || verbs>3 || line.Length<2) return found;
            switch (found.Reason)
            {
            case "missing_selection":
            case "unavailable":
            case "not_available":
            case "aliased_actor":
            case "unconfirmed":
            case "continuation":
            case "quoted_turn":
            case "timeout":
            case "deferred":
            case "suspended":
            case "ambiguous_exclusion":
            case "unknown_verb":
            case "turn_expired":
            case "unseen_landmark":
            case "ambiguous_identity":
            case "wrong_antecedent":
            case "ambiguous_verb":
            case "multiple_actions":
            case "condition_unverified":
            case "withdrawn_tail":
            case "excluded_pair":
            case "pending_object":
            case "ambiguous_reference":
            case "alias_collision":
            case "unknown_origin":
            case "modifier_alias":
            case "unresolved_replacement":
            case "speaker_observation":
            case "reported_event":
            case "request_rejected":
            case "explicit_withdrawal":
            case "cancelled_pair":
            case "role_collision":
            case "past_effect":
            case "reporting":
            case "incomplete_request":
                return found;
            }
            if (nouns==0 && verbs==0 && Discourse.Aside.IsMatch(line))
                return Hold("side_conversation","none");
            if (offered!="" && !HasVerb(offered)) return found;
            if (doubt.Success) return found;
            if (nouns==0 && verbs==0 && offered=="" && !Discourse.Axis.IsMatch(line)) return found;
            if (Discourse.Background.IsMatch(line)) return found;
            if (nouns==1 && verbs==2 && u.Verbs.Count==2 && u.Targets.Count==1 &&
                u.Actions[0].Ids.Count==1 && u.Actions[1].Ids.Count==1 &&
                Discourse.Restate.IsMatch(line))
                return Review(BindEditPair(u.Actions[1].Ids.First(),u.Targets.First(),"restated_predicate",
                                           text,frame,tick),u,subject);
            if (nouns==1 && u.Targets.Count==0 && found.Route!="clarify" &&
                Discourse.NeedChoice.IsMatch(line) && !Discourse.ChangeOnly.IsMatch(line))
                return Hold("which_item");
            bool prior=subject!="" && offered!="";
            if (prior && verbs==1 && u.Verbs.Count==1)
            {
                if (nouns==2 && u.Targets.Count==2 && offered==u.Verbs.First() &&
                    u.Names[0].Ids.Contains(subject) && Discourse.Substitute.IsMatch(line))
                    return BindEditPair(offered,u.Names[1].Ids.First(),"exchanged_item",text,frame,tick);
                if (nouns==0 && offered!=u.Verbs.First() && Discourse.Contrast.IsMatch(line))
                    return BindEditPair(u.Verbs.First(),subject,"exchanged_action",text,frame,tick);
            }
            if (offered!="" && nouns==1 && u.Targets.Count==0 && verbs==0 &&
                found.Route=="none" && Discourse.Inquiry.IsMatch(line) &&
                !Discourse.Deferred.IsMatch(line)) return Hold("which_item");
            if (Discourse.Deferred.IsMatch(line) || Discourse.EndStop.IsMatch(line) ||
                Discourse.HardNo.IsMatch(line) || Discourse.Joint.IsMatch(line)) return found;
            bool spatial=(nouns==0 || u.Targets.Count==0 && nouns==1);
            Match direction=spatial ? Discourse.Axis.Match(line) : Match.Empty;
            if (direction.Success && (direction.NextMatch().Success ||
                Discourse.ProhibitAxis.IsMatch(line) || Discourse.UnknownFrame.IsMatch(line))) return found;
            if (spatial && !direction.Success && (!prior || verbs==0 || nouns>0)) return found;
            bool revision=Discourse.Modify.IsMatch(line);
            bool restore=Discourse.TakeLast.IsMatch(line);
            bool keep=Discourse.KeepFirst.IsMatch(line);
            bool repeat=Discourse.Repeated.IsMatch(line);
            bool precise=Discourse.StrongEdit.IsMatch(line);
            bool compound=nouns>1 && u.Targets.Count==1 && Discourse.Qualifier.IsMatch(line) &&
                          u.Names.All(s=>s.Ids.Contains(u.Targets.First()));
            if (nouns>1 && !compound && u.Targets.Count<=1 && Discourse.Detached.IsMatch(line)) return found;
            bool direct=Discourse.Deliberate.IsMatch(line);
            bool negative=Discourse.Negative.IsMatch(line);
            bool tail=Discourse.Tail.IsMatch(line);
            if (negative && !tail) return found;
            if (found.Reason=="reported" && !(prior && revision && Discourse.Clarified.IsMatch(line))) return found;
            bool edited=revision || Discourse.LeadEdit.IsMatch(line);
            // A false start is admissible only with an explicit replacement.
            if (found.Route=="cancel" && !tail && !direct && !edited) return found;

            string verb="";
            bool derived=verbs==0 && offered=="";
            if (derived)
            {
                if (prior || !direction.Success && nouns!=1 && !compound) return found;
                verb=LexemeVerb(compound ? line.Replace("\ue001 \ue001","\ue001").Replace("\ue001\ue001","\ue001") : line);
                if (verb=="") return found;
            }
            bool unit=nouns>0 && Discourse.Unit.IsMatch(line);
            bool switchPoint=Discourse.Switch.IsMatch(line);
            bool reset=restore || Discourse.Reset.IsMatch(line);
            string signature=compound ? Discourse.Join.Replace(line,"\ue001",1) : line;
            bool single=signature!=line;
            bool chosen=nouns>0 && verbs==0 && offered!="" && Discourse.ClassEdit.IsMatch(signature);
            bool selected=chosen || nouns>0 && Discourse.Select.IsMatch(signature);
            bool request=verbs>0 && (unit || Discourse.Ask.IsMatch(line) || Discourse.OrderTail.IsMatch(line));
            bool shared=!single && u.Names.Any(s=>s.Ids.Count!=1);
            var vote=SegmentHead.Shared.Scores(signature,prior ? 2 : offered=="" ? 0 : 1,shared);
            double confidence=vote[0]-Math.Max(vote[1],Math.Max(vote[2],vote[3]));
            double minimum=chosen ? -0.3 : derived && unit ? -4.5 : unit ? -.7 : derived ? -1.5 : prior && precise ? -1.65 : prior && direct ? -0.1 :
                direction.Success || direct && edited ? 0.35 : 0.85;
            if (confidence<minimum) return found;
            if (found.Route=="cancel" && confidence<1.35 && !(prior && direct || derived && tail)) return found;
            if (verbs>0)
            {
                if (u.Actions.Any(v=>v.Ids.Count!=1)) return found;
                if (u.Verbs.Count==1) verb=u.Verbs.First();
                else if (verbs==2 && reset && switchPoint && vote[4]>0)
                    verb=u.Actions[1].Ids.First();
                else return found;
                if (!request && !direct && !edited && !direction.Success &&
                    (!prior || !Discourse.It.IsMatch(line))) return found;
                if (!prior && offered!="" && verb!=offered && !edited && !direct) return found;
                if (verbs>1 && (!switchPoint && !reset || repeat)) return found;
            }
            else if (!derived)
            {
                verb=offered;
                if (!direction.Success && !selected && !edited && !direct && !reset) return found;
            }
            if (verb=="" || !HasVerb(verb)) return found;
            if (direction.Success)
            {
                if (glossary.Missing(text,frame)) return found;
                int i=0;
                while (i<Queries.Length && !direction.Groups[i+1].Success) ++i;
                if (i>=Queries.Length) return found;
                string query=nouns==0 ? Queries[i] : Queries[i].Replace("one",u.Names[0].Alias);
                var next=live.Ask(query,frame,tick,verb);
                if (next.Route=="preview" && next.Verb==verb && next.Reason==Reasons[i] &&
                    (nouns==0 || u.Names[0].Ids.Contains(next.TargetId)))
                    return Review(new Result(next,"viewpoint"),u,subject);
                live.Invalidate();
                return found;
            }

            string target="";
            if (nouns==0)
            {
                if (!prior || verbs==0 || !direct && !edited && !Discourse.It.IsMatch(line)) return found;
                target=subject;
            }
            else if (u.Targets.Count==1 && u.Names.All(s=>s.Ids.Contains(u.Targets.First())))
            {
                if (nouns>1 && !single && !Discourse.Common.IsMatch(line) && !edited && !request) return found;
                target=u.Targets.First();
            }
            else if (nouns==2 && u.Targets.Count==2 && switchPoint && Math.Abs(vote[5])>.32)
            {
                if (!keep && !Discourse.TakeLast.IsMatch(line,u.Names[0].Position+1)) return found;
                if (keep && Discourse.TakeLast.IsMatch(line,u.Names[0].Position+1)) return found;
                target=u.Names[keep ? 0 : 1].Ids.First();
            }
            else if (nouns==3 && reset && switchPoint && u.Targets.Count==2 &&
                     u.Names[2].Ids.Count==1 && u.Names[1].Ids.Count==1 &&
                     u.Names[0].Ids.Contains(u.Names[1].Ids.First()) && vote[5]>0) target=u.Names[2].Ids.First();
            if (target=="" || glossary.Missing(text,frame)) return found;
            string reason=derived ? "word_form" : nouns==0 ? "retained_item" :
                verbs==0 ? "retained_action" : "spoken_edit";
            var fresh=BindEditPair(verb,target,reason,text,frame,tick);
            if (fresh.Route!="preview") return found;
            return Review(fresh,u,subject);
        }
    }
}
