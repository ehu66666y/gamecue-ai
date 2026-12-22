using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        static readonly char[] DeicticMarkers = { '左', '右', '近', '准', '瞄', '十', '挨', '俩', '和', '最', '远' };

        // A non-spatial command should not initialize or search the grammar.
        static bool DeicticCandidate(string text) =>
            text.IndexOfAny(DeicticMarkers) >= 0 || text.IndexOf(' ') >= 0 &&
            (text.Contains("left") || text.Contains("right") || text.Contains("sight") ||
             text.Contains("reticle") || text.Contains("crosshair") || text.Contains("nearest") ||
             text.Contains("closest") || text.Contains("next to") || text.Contains("both") || text.Contains("farthest") || text.Contains("furthest") ||
             text.Contains("you and me") || text.Contains("me and you") || text.Contains("two of us"));

        static class DeicticForms
        {
            static Regex Form(string pattern) => new Regex(pattern,
                RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
            internal static readonly Regex Shared = Form("(?:离|距|距离)(?:你和我|我和你|我们|你们|他们|她们|咱们|咱俩|我俩|两个人|双方|大家|彼此)[^,!?。]{0,6}[近远]|(?:nearest|farthest|closest|furthest|closer|farther|further) [a-z -]{0,28}(?:to|from) (?:both|us|you and|me and|them|the (?:two|pair) of|everyone)");
            internal static readonly Regex Hint = Form("最[左右]|俩|你和我|我和你|我们|你们|他们|她们|咱们|两个人|双方|大家|彼此|both|farthest|furthest|two of us|you and me|me and you|(?:to|on) (?:my|the) (?:left|right)|从[左右]|由[左右]|[左右](?:边|侧)?最|没(?:有)?别的|(?:里|中),?(?:就|先)?(?:选|挑|要)|准星|瞄准镜|十字线|[你我它]最近|挨着|离刚才|(?:left|right)(?: to |-)|(?:left|right)(?:most | edge| end)|(?:extreme|very) (?:left|right)|sights?|reticle|crosshair|(?:nearest|closest|next) |(?:pick|choose|take|select|go with) (?:the )?(?:left|right|one on)");
            internal static readonly Regex[] Forms = {
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?(?:那就|就|先)?(?:选|挑|要|我要|我想要|选中|选择|换成|改成|把)?(?:请你?|麻烦你?|给我|帮我|替我)?(?:(?:一下|下)?)?(?:从|由)(?<side>[左右])(?:手边|侧|边|头|端)?[往到向至](?<end>[左右])(?:手边|侧|边|头|端)?(?:数(?:起|过来)?)?,?(?:那就|就|先)?(?:选|挑|要|我要|我想要|选中|选择|换成|改成|把)?(?:请你?|麻烦你?|给我|帮我|替我)?(?:(?:一下|下)?)?(?<rank>头一?|首|第[一二三四五六七八九十1-9])[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束](?<kind>(?:|[㐀-鿿]{1,8}?))??(?:,?(?:,?)?(?:帮我|给我|替我|请你?|劳驾|麻烦你?)?(?:给它|把它|给这个|给那个)?(?:一下|下|好)?)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?(?:counting |going |reading )?(?:from )?(?:the )?(?<side>left|right)(?: to |-(?:to-)?)(?:the )?(?<end>left|right),? (?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?(?:(?:the|that|this) )?(?<rank>first|second|third|fourth|fifth|sixth|[1-9](?:st|nd|rd|th))(?: (?<kind>(?:|[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2}?)))?(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?(?:(?:the|that|this) )?(?<rank>first|second|third|fourth|fifth|sixth|[1-9](?:st|nd|rd|th))(?: (?<kind>(?:|[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2}?)))? (?:counting |going |reading )?(?:from )?(?:the )?(?<side>left|right)(?: to |-(?:to-)?)(?:the )?(?<end>left|right)(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?(?:那就|就|先)?(?:选|挑|要|我要|我想要|选中|选择|换成|改成|把)?(?:请你?|麻烦你?|给我|帮我|替我)?(?:(?:一下|下)?)?(?:最?靠|偏)(?<side>[左右])(?:边|侧)?最(?:边上|边儿上|边|外侧|外边|末端|尽头)的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束](?<kind>)?(?:,?(?:,?)?(?:帮我|给我|替我|请你?|劳驾|麻烦你?)?(?:给它|把它|给这个|给那个)?(?:一下|下|好)?)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?(?:(?:the|that|this) )?(?<kind>one|) (?:at|on|to) (?:the |my )?(?:very |far |extreme |outer )?(?<side>left|right)(?:most)?(?: edge| end)(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?(?:(?:the|that|this) )?one (?:at|on) (?:the|my) (?:very|extreme) (?<side>left|right)(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?(?:那就|就|先)?(?:选|挑|要|我要|我想要|选中|选择|换成|改成|把)?(?:请你?|麻烦你?|给我|帮我|替我)?(?:(?:一下|下)?)?最(?<side>[左右])(?:边|侧|头|端)的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束](?<kind>(?:|[㐀-鿿]{1,8}?))?,(?<edge>(?:边上|旁边|外侧|边儿上)(?:已经|再)?(?:没有|没)别的了?)(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?(?:(?:the|that|this) )?(?<side>left|right)most (?<kind>(?:|[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2}?)), (?<edge>(?:nothing (?:else )?(?:further|farther) (?:over|out)|nothing (?:else )?beyond it))(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?[这那]?(?<count>[二两三四五六2-6])[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束]?(?<kind>(?:|[㐀-鿿]{1,8}?))(?:里头|里面|之中|当中|里|中),?(?:就|先)?(?:选|挑|选择|要|挑出|挑选)(?:那|在)?(?<extreme>最)?(?:靠)?(?<side>[左右])(?:边|侧|手边|头)的?(?:(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束])?(?:,,|,)(?:请你?|帮我|替我)?(?:(?:把|给)(?:它的?)?(?:把手|手柄|轮胎|轮子|齿轮|链条|转轴|轴承|接头|拉链|铰链|外壳|盖子|边框|标签|底座)|给它|把它)?(?:一下|下)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:among|of|between|out of|from) (?:the|those|these) (?<count>two|three|four|five|six|[2-6]) (?<kind>(?:|[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2}?)), (?:pick|choose|take|select|go with) (?:(?:the|that|this) )?(?:one (?:on|to) (?:the |my )?)?(?<side>left|right)(?<extreme>most)?(?:-hand)?(?: one)?, (?:, )?(?:please )? (?:it|that one|(?:its|the) (?:handle|grip|tire|tyre|wheel|gear|chain|axle|bearing|connector|zipper|hinge|shell|lid|rim|label|base))(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?(?:那就|就|先)?(?:选|挑|要|我要|我想要|选中|选择|换成|改成|把)?(?:请你?|麻烦你?|给我|帮我|替我)?(?:(?:一下|下)?)?(?<gaze>(?:在|对着|正对着?)?(?:我的?|这)?(?:准星|瞄准镜|十字准星|十字线)(?:正中间?|正中央|正中心|中心)的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束])(?:,?(?:,?)?(?:帮我|给我|替我|请你?|劳驾|麻烦你?)?(?:给它|把它|给这个|给那个)?(?:一下|下|好)?)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?(?:(?:the|that|this) )?(?<gaze>one (?:that )?(?:(?:i've got|i have|i've|i got) )?(?:cent(?:ered|red)|lined up|squarely|dead cent(?:er|re)) (?:in|under) (?:my|the) (?:sights?|reticle|crosshairs?))(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?(?:那就|就|先)?(?:选|挑|要|我要|我想要|选中|选择|换成|改成|把)?(?:请你?|麻烦你?|给我|帮我|替我)?(?:(?:一下|下)?)?(?<relative>(?:离|挨着?|紧挨着?)(?:它|(?:刚才|上次|之前)?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束])(?:最近|更近)?的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束])(?:,?(?:,?)?(?:帮我|给我|替我|请你?|劳驾|麻烦你?)?(?:给它|把它|给这个|给那个)?(?:一下|下|好)?)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?(?<relative>(?:the |that )?(?:one )?(?:closest|nearest|next) to (?:it|that one|the (?:last|previous) one))(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?(?:那就|就|先)?(?:选|挑|要|我要|我想要|选中|选择|换成|改成|把)?(?:请你?|麻烦你?|给我|帮我|替我)?(?:(?:一下|下)?)?(?:离|距离?|挨)(?<who>[你我])最近的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束](?:,?(?:,?)?(?:帮我|给我|替我|请你?|劳驾|麻烦你?)?(?:给它|把它|给这个|给那个)?(?:一下|下|好)?)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?(?:(?:the|that|this) )?(?:one )?(?:closest|nearest) (?:to )?(?<who>me|you)(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:could|can|would|will) you (?:please )? (?:(?:the|that|this) )?(?<kind>one|) (?<extremum>farthest|furthest|nearest|closest)(?: away)? (?:from|to) (?<joint>both of us|us both|you and me|me and you|the two of us|us)\\?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:(?:i'm after|i'll go for|i'd like|let's have|can i get|i'm looking for) |(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?)(?:(?:the|that|this) )?(?<gaze>(?:one )?(?:right |squarely |dead )?(?:in|at) (?:the )?(?:cent(?:er|re)|middle) of (?:my|the) (?:sights?|crosshairs?|reticle)(?:,? (?:that|this) one)?)(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:(?:i'm after|i'll go for|i'd like|let's have|can i get|i'm looking for) |(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?)(?:(?:the|that|this) )?(?<kind>one|) (?:furthest|farthest|furthermost|farthest over|all the way) (?:to|on) (?:my|the) (?<side>left|right)(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?(?:请你?|麻烦你?|帮我|替我|给我|我想要|我要|选|就选|就要|先)?(?:给|把|对|将)?(?:(?:一下)?)?最(?<side>[左右])(?:边|侧|头|端)(?:的)?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束](?<kind>)?(?:,?(?:,?)?(?:帮我|给我|替我|请你?|劳驾|麻烦你?)?(?:给它|把它|给这个|给那个)?(?:一下|下|好)?)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:(?:i'm after|i'll go for|i'd like|let's have|can i get|i'm looking for) |(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?)(?:(?:the|that|this) )?(?<kind>one|) (?<extremum>farthest|furthest|nearest|closest)(?: away)? (?:from|to) (?<joint>both of us|us both|you and me|me and you|the two of us|us)(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:(?:i'm after|i'll go for|i'd like|let's have|can i get|i'm looking for) |(?:just )?(?:(?:can|could|would|will) you )?(?:please )?(?:(?:pick|take|choose|go with|go for|make it|i want|i'll take|select|) )?)(?:(?:the|that|this) )?(?<extremum>farthest|furthest|nearest|closest) (?<kind>one|) (?:from|to) (?<joint>both of us|us both|you and me|me and you|the two of us|us)(?:, (?:, )?(?:please )? (?:it|that|that one))?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?(?:请你?|麻烦你?|帮我|替我|给我|我想要|我要|选|就选|就要|先)?(?:给|把|对|将)?(?:(?:一下)?)?(?:离|距|距离)(?<joint>我们俩|我俩|咱俩|咱们俩|你和我|我和你|我们两个)(?:都)?最(?<extremum>[远近])的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束](?<kind>)?(?:,?(?:,?)?(?:帮我|给我|替我|请你?|劳驾|麻烦你?)?(?:给它|把它|给这个|给那个)?(?:一下|下|好)?)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
            };
            internal static readonly Regex[] Conflict = {
                Form("^(?:(?:(?:行|行吧|好|好的|好吧|嗯|来吧|对|对了),)?(?:,?)?[这那]?(?<count>[二两三四五六2-6])[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束]?(?<kind>(?:|[㐀-鿿]{1,8}?))(?:里头|里面|之中|当中|里|中),?(?:就|先)?(?:选|挑|选择|要|挑出|挑选)(?:那|在)?(?<extreme>最)?(?:靠)?(?<side>[左右])(?:边|侧|手边|头)的?(?:(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束])?,(?:,)?(?:给|把)(?:一下|下)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|多谢|谢啦))?[.!]?)$"),
                Form("^(?:(?:(?:yes|yeah|sure|ok|okay), )?(?:,? )?(?:among|of|between|out of|from) (?:the|those|these) (?<count>two|three|four|five|six|[2-6]) (?<kind>(?:|[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2}?)), (?:pick|choose|take|select|go with) (?:(?:the|that|this) )?(?:one (?:on|to) (?:the |my )?)?(?<side>left|right)(?<extreme>most)?(?:-hand)?(?: one)?, (?:, )? (?:the )?(?:,? (?:please|thanks|thank you|for me))?(?:, )?[.!]?)$"),
            };
        }

        // The order of visible items is not a coordinate. Count from the
        // explicitly named start, within the named set, before permissions.
        Result DeicticChoice(Result shown, Utterance u, string text, TurnContext frame,
                              long tick, string offered, string subject)
        {
            if (u.Line.Length > 128 || u.Line.IndexOf('\0') >= 0 ||
                text.Any(c => c >= 0xe000 && c <= 0xe1ff)) return null;
            if (u.Names.Count > 1)
                return shown.Route != "cancel" && DeicticForms.Conflict.Any(r => r.IsMatch(u.Line))
                    ? Hold("conflicting") : null;
            Match m = null;
            foreach (var expression in DeicticForms.Forms)
            {
                m = expression.Match(u.Line);
                if (m.Success) break;
            }
            if (m == null || !m.Success)
                return shown.Route == "preview" && DeicticForms.Shared.IsMatch(u.Line)
                    ? Hold("missing_observers") : null;
            // Only a complete "nothing beyond it" extremum can contain a
            // negative tail. Never reinterpret a withdrawal in another form.
            if (shown.Route == "cancel" && !(shown.Reason == "withdrawn" && m.Groups["edge"].Success))
                return null;
            if (u.Actions.Count == 0 && offered == "") return null;
            if (u.Actions.Count > 1 || u.Actions.Count == 1 && (u.Verbs.Count != 1 ||
                SpatialInflected.IsMatch(u.Actions[0].Alias))) return Hold("which_action");
            string op = u.Actions.Count == 0 ? offered : u.Verbs.First();
            if (offered != "" && offered != op || !HasVerb(op)) return Hold("which_action");
            if (glossary.Missing(text,frame)) return Hold("missing_selection");
            if (m.Groups["relative"].Success) return Hold("missing_axis");
            if (m.Groups["gaze"].Success)
            {
                // Let the host apply its current gaze threshold and tie rule.
                var gaze = live.Ask(Queries[6],frame,tick,op);
                if (gaze.Route != "preview" || gaze.Reason != Reasons[6] || gaze.Verb != op)
                    return Hold("which_object");
                return Review(new Result(gaze,Reasons[6]),u,subject);
            }

            string side = m.Groups["side"].Value, origin = m.Groups["who"].Value;
            int axis = origin != "" ? (origin == "me" || origin == "我" ? 4 : 2)
                     : side == "left" || side == "左" ? 0 : 1;
            if (m.Groups["end"].Success && side == m.Groups["end"].Value) return Hold("conflicting");
            string token = m.Groups["rank"].Value;
            if (token.Length > 0 && token[0] == '第') token = token.Substring(1);
            int rank = token == "" || token == "头" || token == "头一" || token == "首" ? 1 : ClassNumber(token);
            string word = m.Groups["kind"].Value;
            int required = ClassNumber(m.Groups["count"].Value);
            bool literal = word == Item.ToString();
            if (u.Names.Count != (literal ? 1 : 0)) return Hold("conflicting");
            HashSet<string> peers;
            if (literal) peers = u.Names[0].Ids;
            else if (required == 0 && (word == "" || word == "one"))
                peers = new HashSet<string>(frame.Items.Select(i => i.Id),StringComparer.Ordinal);
            else peers = ClassMembers(word,required != 0,frame);
            if (peers == null || peers.Count == 0) return Hold("missing_selection");
            if ((word != "" && word != "one" && peers.Count < 2) ||
                required != 0 && (peers.Count != required || required > 2 && !m.Groups["extreme"].Success) ||
                m.Groups["edge"].Success && !literal && word != "" && !ClassWitness(word,peers,frame))
                return Hold("which_object");
            if (m.Groups["joint"].Success)
            {
                string kind = m.Groups["extremum"].Value;
                int offset = (kind == "furthest" || kind == "farthest" || kind == "远") ? 1 : 0;
                string a = ClassRank(peers,2+offset,1,frame);
                string b = ClassRank(peers,4+offset,1,frame);
                if (a == "" || a != b) return Hold("observer_disagreement");
                return ClassBind(shown,u,text,frame,tick,subject,op,a,"explicit_axis");
            }
            var id = ClassRank(peers,axis,rank,frame);
            return ClassBind(shown,u,text,frame,tick,subject,op,id,Reasons[axis]);
        }

        static class Request
        {
            internal static readonly LiteralGuard Witness = new LiteralGuard("^(?:(?:(?:just now|earlier|yesterday|apparently|well|hey)[ ,]+)?(?:(?:i|we) (?:heard|saw|read|overheard|remember) (?:that )?)?(?:(?:the|a|an|your|our|my|that|this) )?(?!(?:i|i'd|i'm|i'll|we|you|please|just|now|could|would|can|to|never|don't|do|did|almost|nearly|was|meant) )(?:[a-z][a-z'-]{0,23}||)(?: [a-z]{1,16})? (?:says?|said|ask(?:ed|s)?|told|yelled|shouted|wrote|ordered|suggested|proposed|advised|wanted|wants|claimed|announced|promised|whispered|wonders|insists?|replied)(?:$|[ ,:;!?._])|(?:please |could you |can you )?(?:(?:try )?(?:saying|reading|repeating) (?:the words?|it|this|that)|(?:repeat|translate|spell|paraphrase) (?:the |what |this |that ))|(?:how (?:can|do|would) (?:you|we|i) (?:say|spell|translate)|did (?:|(?!i |we )[a-z]+) (?:say|tell|ask))(?: |:)|(?:刚刚|刚才|之前|昨天|当时|刚(?!想|问)|有人|上次)?(?:(?:我|我们)?(?:听到|听见|看到|记得|听说))?(?:|[他她它谁][们]?|有人|大家||(?!(?:我|你|咱|先|再|让|就|别|请|不要|不对|不是|我想|刚才说|刚刚说|上次说|刚问|本来|前面|刚想|差点|哎|啊|能让|重说|不用|刚刚那条|刚那条|那条|刚才那))[㐀-鿿]{1,6})(?:先前|刚刚|刚才|昨天|之前|又|正|曾经|刚|开口|亲口|在那|已经)?(?:(?:说|喊|问|写|讲|叫道|提到|命令|交代|表示|建议|要求|嘱咐|提醒|回复|提议)(?!错|反了|串|岔|个|句|清楚)|让(?:我|我们|咱们)|想自己|打算自己|的建议是|上写着)|(?:你)?(?:跟我|跟着我|照着)(?:念|读|说)|请?(?:翻译|复述|朗读)(?:一遍|一下|这句)?|(?:我)?之前怎么说)", 20, "\u0001did |\u0001how can |\u0001how do |\u0001how would |\u0001你照着念|\u0001你照着读|\u0001你跟我念|\u0001你跟我读|\u0001你跟着我念|\u0001你跟着我读|\u0001复述|\u0001朗读|\u0001照着念|\u0001照着读|\u0001翻译|\u0001请复述|\u0001请朗读|\u0001请翻译|\u0001跟我念|\u0001跟我读|\u0001跟着我念|\u0001跟着我读| advised| announced| ask| claimed| insist| ordered| promised| proposed| replied| said| say| shouted| suggested| told| wanted| wants| whispered| wonders| wrote| yelled|paraphrase |reading|repeat |repeating|saying|spell |translate |交代|写|叫道|命令|喊|嘱咐|回复|建议|想自己|打算自己|提到|提议|提醒|表示|要求|让咱们|让我|讲|说|问");
            internal static readonly LiteralGuard Reclaim = new LiteralGuard("[.?!;。！？；] *(?:now (?:i want you to|please)|(?:but )?(?:i want you to |(?:,? )?please )|(?:不过|但是|现在|那先|那就|可我)?(?:我让你|我现在要你|请你|你现在|麻烦你|我偏|帮我|我的照办))|[,，](?:(?:不过|但是|现在|那先|那就|可我)(?:我让你|请你|你现在|麻烦你|我偏|帮我)|我偏|我现在)", 20, ",我现在|i want you to |now i want you to|now please|please |你现在|帮我|我偏|我现在要你|我的照办|我让你|请你|麻烦你|，我现在");
            internal static readonly LiteralGuard Nominal = new LiteralGuard("^(?!.*[ ,]please[!., ]*(?:$|it's ))(?:(?:(?:my|your|his|her|their|our|the|that|this|its|another|a|an|'s|'s) (?:[a-z'-]+ ){0,2} (?:on|in|of|under|from|by|around|near|with|for|between|beside|at|over|behind|above|against|inside|outside|to|was|is|had|has|came|fell|went|looks?|seems?|broke|worked)\\b)|(?:(?:the |our |your |my )? (?:just |already |really |had |has |must have |hasn't )?(?:[a-z]+(?:ed|ing)|tore|ripped|took|got|left|put|ate|lost|found|broke|kept|drew|made|saw|needs?|wants?|likes?|hates?|wears?) (?:[a-z]+ ){0,2}(?:the|a|an|its|our|your|his|her|their|my|that|this) (?:[a-z]+ ){0,2}(?:$|[ ,.;!?])))", 20, "\u0001my  |\u0001our  |\u0001the  |\u0001your  |\u0001 | above\u0003| against\u0003| around\u0003| at\u0003| behind\u0003| beside\u0003| between\u0003| broke\u0003| by\u0003| came\u0003| fell\u0003| for\u0003| from\u0003| had\u0003| has\u0003| in\u0003| inside\u0003| is\u0003| look\u0003| looks\u0003| near\u0003| of\u0003| on\u0003| outside\u0003| over\u0003| seem\u0003| seems\u0003| to\u0003| under\u0003| was\u0003| went\u0003| with\u0003| worked\u0003");
            internal static readonly LiteralGuard Care = new LiteralGuard("^(?:(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}|)(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4} *[,;.!?…]+ *(?:(?:别|不要|可别|尽量别|注意别|当心别|小心别)(?:弄(?:破|坏|碎|脏|皱|湿|乱|丢|混)|碰坏|摔坏|摔碎|打破|划伤|搞坏|伤着|吓着|饿着|迟到|误(?:了)?(?:点|事|时间)|太(?:狠|热|薄|浓|重|响|慢|浅|稀|高|低|快|猛|深|烫|用力|大力|着急))(?:它|了|啊|啦|呀|哈|哦|吧){0,2}|别的(?:我|咱们)?(?:就|都|暂时|先)?不(?:听|看|要|动|碰|管|用)(?:了|啦|哈|哦|吧)?)|(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3} (?:the )?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}(?:[,!.] |,? but |,? and )(?:please )?(?:do not|don't|try not to) (?:break|drop|crush|spill|scratch|hurt|wake|scare|dent|rip|damage|bend|tear|lose|spoil|wet|dirty|overdo) (?:it|them|this one|the edges|her|him)(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}) *[.!?。！？…]*$", 20, "do not|don't|try not to|不要|别");
            internal static readonly LiteralGuard AxisCare = new LiteralGuard("^(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:(?:离[我你](?:身边)?(?:最)?(?:近|远))|(?:最|靠|在最)?[左右](?:边|侧|头)|(?:我(?:正|现在)?(?:在)?看(?:着|的)?|我指着|准星上))(?:的|那|这|一|个|件|路|条|把|本|箱|包|盏|艘|根|只|张|台|支|枚|扇|位|块){0,6}(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4} *[,;.!?…]+ *(?:(?:别|不要|可别|尽量别|注意别|当心别|小心别)(?:弄(?:破|坏|碎|脏|皱|湿|乱|丢|混)|碰坏|摔坏|摔碎|打破|划伤|搞坏|伤着|吓着|饿着|迟到|误(?:了)?(?:点|事|时间)|太(?:狠|热|薄|浓|重|响|慢|浅|稀|高|低|快|猛|深|烫|用力|大力|着急))(?:它|了|啊|啦|呀|哈|哦|吧){0,2}|别的(?:我|咱们)?(?:就|都|暂时|先)?不(?:听|看|要|动|碰|管|用)(?:了|啦|哈|哦|吧)?) *[.!?。！？…]*$", 20, "准星上|右侧|右头|右边|左侧|左头|左边|我在看|我指着|我正在看|我正看|我现在在看|我现在看|我看|离你最近|离你最远|离你身边最近|离你身边最远|离你身边近|离你身边远|离你近|离你远|离我最近|离我最远|离我身边最近|离我身边最远|离我身边近|离我身边远|离我近|离我远");
            internal static readonly LiteralGuard PlayerGaze = new LiteralGuard("^(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3}(?: )?(?:the |this |that )?one (?:(?:right )?(?:under|in|at|beneath|by) (?:my |the )?(?:reticle|crosshairs?|cursor)|i(?:'ve| have) got my (?:eye|eyes|cursor|sights|crosshairs?|reticle) on|i(?:'m| am) (?:staring|looking|aiming|pointing) at)(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}(?:[.!,]+ (?:that's|that is) (?:the one|what) i (?:need|want|meant))? *[.!?。！？…]*$", 20, "aiming|crosshair|cursor|i have got my |i've got my |looking|pointing|reticle|staring");
            internal static readonly LiteralGuard PassiveAside = new LiteralGuard("^(?:[ ,!]*)?(?:你这[一-鿿]{1,6}(?:挺|很|怪|真|还|也|有点)[一-鿿]{1,8}|i(?:'m| am) still (?:laughing|thinking|wondering|smiling) about .+) *[.!?。！？…]*$", 20, "i am still |i'm still |你这");
            internal static readonly LiteralGuard CourtesyChoice = new LiteralGuard("^(?:(?:if you(?:'ve| have) got (?:a|one) (?:minute|moment|second|sec)|when you can),? (?:please )? (?:the|that|a|this) (?:,? (?:okay|please|would you))?|there(?:'s| is) a  [a-z ']+[.!] (?:could|would|can) you  it|(?:could|would|can) you  (?:a|the)  and leave it (?:here|there)) *[.!?。！？…]*$", 20, "\u0001can you  |\u0001could you  |\u0001if you|\u0001there|\u0001when you can|\u0001would you  ");
            internal static readonly LiteralGuard SelfRepair = new LiteralGuard("^(?:(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:i (?:said|wanted|was thinking of|asked for|picked) (?:the )?[, ]+(?:but )?i (?:meant|want|mean)|(?:the )?[ ,.!]+(?:no[, ]+|sorry[, ]+|scratch that[, ]+)(?:i (?:meant|want|mean) )?) (?:the )?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:我说的是|我要的是|我想要的是|本来想选|原来是|刚才选的)? *[,;.!?…]+ *(?:不对[, ]*)?(?:说错了[, ]*)?(?:其实是|我是说|本来是说|应该是|我想要的是|我要的是|改成|换成)(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4}) *[.!?。！？…]*$", 20, "i asked for |i picked |i said |i wanted |i was thinking of |no|scratch that|sorry|其实是|应该是|我想要的是|我是说|我要的是|换成|改成|本来是说");
            internal static readonly LiteralGuard NewObject = new LiteralGuard("^(?:(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:(?:i (?:got (?:the )?[a-z]+ mixed up|mixed (?:it|them|those|things) up|changed my mind|was wrong|made a mistake)|wrong (?:one|target|item)|not that one|on second thought|scratch that) *[,;.!?…]+ *)?(?:(?:please |could you |can you |let's |go ahead and |actually |instead |would you ){0,2})(?:change|swap|switch|replace|make|turn|use|choose|pick|do|try|take)(?: (?:it|that|this|the target|the one|the order))?(?: (?:for|with|to))? (?:the )?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}(?:(?:,? and |[,.] )(?:(?:please )?(?:ignore|skip|cancel|forget|drop|leave|disregard|never mind|scratch|hold off on|give up on) (?:the )?(?:old|other|last|previous|earlier|first|original) (?:job|one|order|request|instruction|action|thing|task)(?: alone)?))?|(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:还是|那|要不|算了|麻烦你|请|帮我|就|给我|那就|其实|我要|应该|其实是|我是说|先|你|再|现在){0,3}(?:换|改|挑|选|用|变|要|来|弄)(?:成|做|到|为|作|去|那个|个)?(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4} *[,;.!?…]+ *(?:之前|刚才|原来|前面|上一?|另[外]?|其他|刚刚|刚才说的|刚说的|最初)(?:的)?(?:那|这)?(?:个|件|种|把|个东西|件事|个动作|一项|项|一个|一个指令|一条|条|个活儿)(?:的)?(?:先|还是|就|也|都|暂时)?(?:别|不|不要|别再|算了|不用|免了|保留|停|消停|取消|放着|别动|不动|不做|先放着|先算了|不管)(?:了|吧|它|哈|呢|啦|啊|哦|先){0,2}) *[.!?。！？…]*$", 20, "change|choose|do|make|pick|replace|swap|switch|take|try|turn|use|上|之前|其他|刚刚|刚才|刚说的|前面|原来|另|最初");
            internal static readonly LiteralGuard LeaveSubject = new LiteralGuard("^(?:(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:先)?(?:算了|留着|放下|先放着|免了|别动|不要了|别管|不动|搁着|先不动|先放一边|不用了|先不要|先不管)(?:吧|了|啊|啦)? *[,;.!?…]+ *(?:还是|那|要不|算了|麻烦你|请|帮我|就|给我|那就|其实|我要|应该|其实是|我是说|先|你|再|现在){0,3}(?:换|改|挑|选|用|变|要|来|弄)(?:成|做|到|为|作|去|那个|个)?(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4}|(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:leave|skip|forget|ignore) (?:the )?(?: alone| for now)? *[,;.!?…]+ *(?:(?:please |could you |can you |let's |go ahead and |actually |instead |would you ){0,2})(?:change|swap|switch|replace|make|turn|use|choose|pick|do|try|take)(?: (?:it|that|this|the target|the one|the order))?(?: (?:for|with|to))? (?:the )?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}) *[.!?。！？…]*$", 20, "forget |ignore |leave |skip |不动|不用了|不要了|先不动|先不用了|先不管|先不要|先先不动|先先不管|先先不要|先先放一边|先先放着|先免了|先别动|先别管|先搁着|先放一边|先放下|先放着|先留着|先算了|免了|别动|别管|搁着|放下|留着|算了");
            internal static readonly LiteralGuard ChangeBoth = new LiteralGuard("^(?:(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:先)?(?:算了|留着|放下|先放着|免了|别动|不要了|别管|不动|搁着|先不动|先放一边|不用了|先不要|先不管)(?:吧|了|啊|啦)? *[,;.!?…]+ *(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4}|(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:先)?(?:算了|留着|放下|先放着|免了|别动|不要了|别管|不动|搁着|先不动|先放一边|不用了|先不要|先不管)(?:吧|了|啊|啦)? *[,;.!?…]+ *(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4}|(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:leave|skip|ignore|forget) (?:the )?(?: alone| for now)? *[,;.!?…]+ *(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3} (?:the )?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}) *[.!?。！？…]*$", 20, "forget |ignore |leave |skip |不动|不用了|不要了|先不动|先不用了|先不管|先不要|先先不动|先先不管|先先不要|先先放一边|先先放着|先免了|先别动|先别管|先搁着|先放一边|先放下|先放着|先留着|先算了|免了|别动|别管|搁着|放下|留着|算了");
            internal static readonly LiteralGuard ReplaceJob = new LiteralGuard("^(?:(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:(?:i changed my mind|no wait|new plan|on second thought) *[,;.!?…]+ *)?(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3} (?:the )?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}(?:,? and |[,.] )(?:(?:please )?(?:ignore|skip|cancel|forget|drop|leave|disregard|never mind|scratch|hold off on|give up on) (?:the )?(?:old|other|last|previous|earlier|first|original) (?:job|one|order|request|instruction|action|thing|task)(?: alone)?)|(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:我自己来|我来|我来吧|刚才那[个条]算了|前面那[个条]取消|上一个不算了|上一条撤掉|前面那条算了) *[,;.!?…]+ *(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:|)(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4}|(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:|)(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4} *[,;.!?…]+ *(?:之前|刚才|原来|前面|上一?|另[外]?|其他|刚刚|刚才说的|刚说的|最初)(?:的)?(?:那|这)?(?:个|件|种|把|个东西|件事|个动作|一项|项|一个|一个指令|一条|条|个活儿)(?:的)?(?:先|还是|就|也|都|暂时)?(?:别|不|不要|别再|算了|不用|免了|保留|停|消停|取消|放着|别动|不动|不做|先放着|先算了|不管)(?:了|吧|它|哈|呢|啦|啊|哦|先){0,2}) *[.!?。！？…]*$", 20, "cancel|disregard|drop|forget|give up on|hold off on|ignore|leave|never mind|scratch|skip|上|之前|其他|刚刚|刚才|刚说的|前面|原来|另|我来|我自己来|最初");
            internal static readonly LiteralGuard Instead = new LiteralGuard("^(?:(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:(?:它|这[个件只])(?:坏了|受伤了|伤了|摔了|破了|湿了|掉了|脏了) *[,;.!?…]+ *)?(?:先|暂时|这回|这次|就|还是|我看|都)?(?:别再|别|不要|不必|不用|甭|先不|不|取消|先别|免得)(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4} *[,;.!?…]+ *(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4}|(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:don't|do not|skip|never mind|stop) (?: it| that| this| that one| the same one)? *[,;.!?…]+ *(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3} (?:it|this|that|that one|the same one)(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}) *[.!?。！？…]*$", 20, "do not |don't |never mind |skip |stop |不必|不用|不要|不|免得|别再|别|取消|甭");
            internal static readonly LiteralGuard KeepFirst = new LiteralGuard("^(?:(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:它|这个|这一个)?(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4} *[,;.!?…]+ *(?:先|暂时|这回|这次|就|还是|我看|都)?(?:别再|别|不要|不必|不用|甭|先不|不|取消|先别|免得)(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4}|(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3} (?:it|this|that|that one|the same one)(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}(?:,? (?:and|but) |[.!;,] )(?:don't|do not|skip|never mind|stop) (?: it| that| this| that one| the same one)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}) *[.!?。！？…]*$", 20, "do not|don't|never mind|skip|stop|不必|不用|不要|不|免得|别再|别|取消|甭");
            internal static readonly LiteralGuard Dismiss = new LiteralGuard("^(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:它|这个|这一个)?(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4} *[,;.!?…]+ *(?:那|这|刚才那|上个|那个)?(?:一步|个活|个|件事|项|动作|一件事)(?:先|就|暂时)?(?:免了|算了|不用了)(?:吧)? *[.!?。！？…]*$", 20, "不用了|免了|算了");
            internal static readonly LiteralGuard DirectCorrection = new LiteralGuard("^(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3} (?:the )? *[,;.!?…]+ *(?:(?:wait|oops|no)[,. ]+)?(?:what (?:am i saying|was i thinking|did i just say)|i (?:meant|misspoke|mixed (?:them|it) up)|wrong one|wrong (?:name|thing|target)|sorry|my mistake) *[,;.!?…]+ *(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3} (?:the )?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2} *[.!?。！？…]*$", 20, "i meant|i misspoke|i mixed it up|i mixed them up|my mistake|sorry|what am i saying|what did i just say|what was i thinking|wrong ");
            internal static readonly LiteralGuard Explicit = new LiteralGuard("^(?:(?:(?:okay|ok|actually|hold on|sorry|hang on|wait|um|uh|hey|oh|nope|no|you know what|my bad|)[,.! ]+){0,3}(?:(?:i (?:said the wrong thing|misspoke|mixed (?:them|it) up|was wrong)|sorry about that) *[,;.!?…]+ *)(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3} (?:the )?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:请|能不能|可不可以|麻烦你|麻烦|劳驾|劳烦你)(?:顺手|现在|给我|请你|帮忙|帮我|替我|你|把|给){0,3}(?:|)(?:这(?:首歌|首|张|条|个|件|本|段))?(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4}) *[.!?。！？…]*$", 20, "misspoke|mixed |said the wrong thing|sorry about that|was wrong|劳烦你|劳驾|可不可以|能不能|请|麻烦");
            internal static readonly LiteralGuard NamedFragment = new LiteralGuard("^(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:先)?(?:别|暂时别|不|先不|不用)([一-鿿]{1,3}?)(?:了)? *[,;.!?…]+ *(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:它|这个|这一[只件个]|这一个)(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4} *[.!?。！？…]*$", 20, "它|这一个|这一件|这一只|这个");
            internal static readonly LiteralGuard PriorFragment = new LiteralGuard("^(?:(?:哦|哎|嗯|呃|那|好|对了|算了|等下|等一下|等等|不对|说错了|等等啊|不是|要不|哦对|还是|那就|行)[!, .…]*){0,3}(?:[,! ]*)?(?:它|这个|这一个)?(?:给我|帮我|替我|麻烦你|麻烦|请你|请|你|您|劳烦你|能否|能不能|咱们|让你|要不你|先|去|就|直接|还是|给它|现在|这次|改成|换成|改去|换个|把它|只|把|再|来){0,5}(?:它|一下|下|一遍|一次|一回|起来|先|了|就好|就行|就成|好了|吧|哈|呗|啦|嘛|啊|哦|呀|呢|好吗|得了){0,4} *[,;.!?…]+ *(?:(?:先别|先不|暂时不|不要|不用|不)([一-鿿]{1,3}?)(?:了|吧)?|([一-鿿]{1,3}?)(?:就|先)?(?:免了|算了|不用了)) *[.!?。！？…]*$", 20, "不|先别|免了|算了");
            internal static readonly LiteralGuard FinalWithdrawal = new LiteralGuard("^(?:[^“”\"「」]|“[^“”]*”|\"[^\"]*\"|「[^「」]*」)*[.?!;…]+ *(?:(?:no|nope|actually|wait|stop|on second thought)[,! ]+(?:please )?(?:cancel|drop|call off|stop) (?:the|that|this|my) (?:whole|entire|previous) (?:order|task|thing|job|request|plan)|(?:不|不对|等等|算了|等一下|停|还是算了)[!, ]*(?:把)?(?:整[个条件]|所有|全部|整个的|刚才的)(?:动作|请求|命令|任务|操作|指令|计划)(?:都)?(?:取消|作废|撤销|停下|撤回)(?:了|吧|掉)?) *[.!?。！？…]*$", 20, "entire |previous |whole |任务作废|任务停下|任务取消|任务撤回|任务撤销|任务都作废|任务都停下|任务都取消|任务都撤回|任务都撤销|动作作废|动作停下|动作取消|动作撤回|动作撤销|动作都作废|动作都停下|动作都取消|动作都撤回|动作都撤销|命令作废|命令停下|命令取消|命令撤回|命令撤销|命令都作废|命令都停下|命令都取消|命令都撤回|命令都撤销|指令作废|指令停下|指令取消|指令撤回|指令撤销|指令都作废|指令都停下|指令都取消|指令都撤回|指令都撤销|操作作废|操作停下|操作取消|操作撤回|操作撤销|操作都作废|操作都停下|操作都取消|操作都撤回|操作都撤销|计划作废|计划停下|计划取消|计划撤回|计划撤销|计划都作废|计划都停下|计划都取消|计划都撤回|计划都撤销|请求作废|请求停下|请求取消|请求撤回|请求撤销|请求都作废|请求都停下|请求都取消|请求都撤回|请求都撤销");
            internal static readonly LiteralGuard PrivateOrder = new LiteralGuard("(?:做|选|挑|用|给|把|换成)(?:我|你看不见的)(?:刚才)?(?:画[了过]?线|[的]?清单上|做[了过]?标记|标出来|圈[了出]?来?|划[了过]?线|记下来)(?:的|上|那|这)|(?:one|item|task|that) (?:i (?:underlined|circled|marked|wrote down)|on my (?:private )?list)\\b", 20, "i circled\u0003|i marked\u0003|i underlined\u0003|i wrote down\u0003|on my |做了标记上|做了标记的|做了标记这|做了标记那|做标记上|做标记的|做标记这|做标记那|做过标记上|做过标记的|做过标记这|做过标记那|划了线上|划了线的|划了线这|划了线那|划线上|划线的|划线这|划线那|划过线上|划过线的|划过线这|划过线那|圈上|圈了上|圈了来上|圈了来的|圈了来这|圈了来那|圈了的|圈了这|圈了那|圈出上|圈出来上|圈出来的|圈出来这|圈出来那|圈出的|圈出这|圈出那|圈来上|圈来的|圈来这|圈来那|圈的|圈这|圈那|标出来上|标出来的|标出来这|标出来那|清单上上|清单上的|清单上这|清单上那|画了线上|画了线的|画了线这|画了线那|画线上|画线的|画线这|画线那|画过线上|画过线的|画过线这|画过线那|记下来上|记下来的|记下来这|记下来那");
            internal static readonly LiteralGuard HistoricalOnly = new LiteralGuard("(?:你(?:先前|之前|刚才|前面|上次|上一轮).{1,36}(?:了吗|了没|了么|没有|了嘛)|(?:你)?(?:查一?查|看看|核对)(?:一下)?(?:记录|历史|日志)|(?:check|look at) (?:the |my |your )?(?:history|records?|logs?)) *[.!?。！？…]*$", 20, "check |look at |你上一轮|你上次|你之前|你先前|你刚才|你前面|查一查一下历史|查一查一下日志|查一查一下记录|查一查历史|查一查日志|查一查记录|查查一下历史|查查一下日志|查查一下记录|查查历史|查查日志|查查记录|核对一下历史|核对一下日志|核对一下记录|核对历史|核对日志|核对记录|看看一下历史|看看一下日志|看看一下记录|看看历史|看看日志|看看记录");
            internal static readonly LiteralGuard SpokenIndex = new LiteralGuard("^(?:(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:correction|scratch that|wait|let's (?:start over|try again)|new plan|刚才说错了|我说错了|重新来|(?:咱们|我们)?重新选|重新挑|选错了) *[,;.!?…]+ *)?(?:[、,和跟或与]|(?:the |that |this )?(?: or | and |, )(?:the |that |this )?) *[,;.!?…]+ *(?:please )? ((?:(?:前|后)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])|第[一二](?:[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅]))|(?:the )?(?:first|second|former|latter)(?: (?:one|item|task|of (?:these|those|the) two))?)(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:correction|scratch that|wait|let's (?:start over|try again)|new plan|刚才说错了|我说错了|重新来|(?:咱们|我们)?重新选|重新挑|选错了) *[,;.!?…]+ *)?(?:[、,和跟或与]|(?:the |that |this )?(?: or | and |, )(?:the |that |this )?) *[,;.!?…]+ *(?:再|先|请|就|麻烦|劳驾|帮我|现在|来){0,2}(?:|把|给|对|将)((?:(?:前|后)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])|第[一二](?:[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅]))|(?:the )?(?:first|second|former|latter)(?: (?:one|item|task|of (?:these|those|the) two))?)(?:)?(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:correction|scratch that|wait|let's (?:start over|try again)|new plan|刚才说错了|我说错了|重新来|(?:咱们|我们)?重新选|重新挑|选错了) *[,;.!?…]+ *)? (?:the |that |this )?(?: once)?(?: or |, | and ) (?:the |that |this )?(?: once)? *[,;.!?…]+ *(?:please )?(?:do|choose|pick|take) ((?:(?:前|后)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])|第[一二](?:[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅]))|(?:the )?(?:first|second|former|latter)(?: (?:one|item|task|of (?:these|those|the) two))?)(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:correction|scratch that|wait|let's (?:start over|try again)|new plan|刚才说错了|我说错了|重新来|(?:咱们|我们)?重新选|重新挑|选错了) *[,;.!?…]+ *)?(?:[给对把将]?(?:一下|一遍|来)?|)[,、或](?:[给对把将]?(?:一下|一遍|来)?|) *[,;.!?…]+ *(?:就|请)?(?:做|选|挑|要|改成)(?:这两[件个项]里[的]?|其中的)?((?:(?:前|后)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])|第[一二](?:[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅]))|(?:the )?(?:first|second|former|latter)(?: (?:one|item|task|of (?:these|those|the) two))?)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}) *[.!?。！？…]*$", 20, "first|former|latter|second|前|后|第一|第二| that  and  | that  once and  | that  once or  | that  once,  | that  or  | that ,  | the  and  | the  once and  | the  once or  | the  once,  | the  or  | the ,  | this  and  | this  once and  | this  once or  | this  once,  | this  or  | this ,  |  and  |  once and  |  once or  |  once,  |  or  | ,  ");
            internal static readonly LiteralGuard OpposedIndex = new LiteralGuard("^(?:(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:correction|scratch that|wait|let's (?:start over|try again)|new plan|刚才说错了|我说错了|重新来|(?:咱们|我们)?重新选|重新挑|选错了) *[,;.!?…]+ *)?(?:[、,和跟或与]|(?:the |that |this )?(?: or | and |, )(?:the |that |this )?) *[,;.!?…]+ *(?:leave|keep) ((?:(?:前|后)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])|第[一二](?:[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅]))|(?:the )?(?:first|second|former|latter)(?: (?:one|item|task|of (?:these|those|the) two))?)(?: alone| untouched| as is)(?: and |, ) ((?:(?:前|后)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])|第[一二](?:[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅]))|(?:the )?(?:first|second|former|latter)(?: (?:one|item|task|of (?:these|those|the) two))?)(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:correction|scratch that|wait|let's (?:start over|try again)|new plan|刚才说错了|我说错了|重新来|(?:咱们|我们)?重新选|重新挑|选错了) *[,;.!?…]+ *)?(?:[、,和跟或与]|(?:the |that |this )?(?: or | and |, )(?:the |that |this )?) *[,;.!?…]+ *((?:(?:前|后)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])|第[一二](?:[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅]))|(?:the )?(?:first|second|former|latter)(?: (?:one|item|task|of (?:these|those|the) two))?)(?:别动|不动|不碰|先别动|别碰|算了|先留着) *[,;.!?…]+ *(?:目前|这回|这次|现在|那就|还是|就|先|改成|换成|我要|再|请|能不能|你|帮我|给我|麻烦){0,3}(?:|把|给|对|将)((?:(?:前|后)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])|第[一二](?:[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅]))|(?:the )?(?:first|second|former|latter)(?: (?:one|item|task|of (?:these|those|the) two))?)(?:)?(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}) *[.!?。！？…]*$", 20, "keep |leave |不动|不碰|先留着|别动|别碰|算了");
            internal static readonly LiteralGuard Complement = new LiteralGuard("^(?:(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:leave (?:the |that |this )? alone|i [a-z]{2,20}ed (?:the |that |this )? (?:earlier|before|already)|(?:no, )?wrong (?:one|item|target)|careful not to (?:break|drop|damage) anything|(?:the )?(?:wait|countdown|round)(?:'s| is) over) *[,;.!?…]+ *)?(?:now )?(?:i'd like you to |please |could you )?(?: |same (?:job|thing|action) on )the other (?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}(?:, (?:would you|please))?|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:别(?:动|碰|管)|我(?:刚才)?已经(?:[给对把将]?(?:一下|一遍|来)?|)了|指错了|选错了|搞错了|小心,?别(?:摔坏|弄坏|碰坏)东西|(?:倒数|倒计时|这轮)结束了) *[,;.!?…]+ *)?(?:目前|这回|这次|现在|那就|还是|就|先|改成|换成|我要|再|请|能不能|你|帮我|给我|麻烦){0,3}(?:|把|给|对|将)另(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])(?:)?(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}the other  (?:is|looks like) a better (?:pick|choice|option) *[,;.!?…]+ *do it on that one instead) *[.!?。！？…]*$", 20, "do it on that one instead|same action on the other |same job on the other |same thing on the other |对另|将另|把另|给另| the other |另");
            internal static readonly LiteralGuard QuotedWithdrawal = new LiteralGuard("^(?:(?:(?:the )?(?:[a-z]{1,18}||) (?:said|says|reads?|wrote|reported) |i wrote )(?:“[^\"“”「」]{1,60}”|\"[^\"“”「」]{1,60}\"|「[^\"“”「」]{1,60}」)(?: by mistake)?(?: +but |, but | *[,;.!?]+ *)(?:now )?(?:i(?:'m| am) (?:asking|telling) you to |i want you to |please |you should )(?:cancel|call off|stop|drop) (?:this|that|the|my) (?:whole |entire |previous )?(?:job|order|request|plan|thing|task)|(?:(?:||[一-鿿]{1,6})(?:说的是|说|写的是|上写着|写着|误写成了|讲的是)|不用管(?:[一-鿿]{1,4})里那句|别管[一-鿿]{1,4}上的)(?:“[^\"“”「」]{1,60}”|\"[^\"“”「」]{1,60}\"|「[^\"“”「」]{1,60}」) *[,;.!?…]+ *(?:现在)?(?:我让你|请你|你现在|我想让你|我要你做的是|我要你|我现在要你|请|麻烦你?|帮我)(?:把)?(?:整[条个件]?|刚才的|这条|这个|上一个)?(?:命令|请求|操作|任务|动作)(?:取消|撤回|撤销|作废|停下)(?:掉|了|吧)?|(?:(?:||[一-鿿]{1,6})(?:说的是|说|写的是|上写着|写着|误写成了|讲的是)|不用管(?:[一-鿿]{1,4})里那句|别管[一-鿿]{1,4}上的)(?:“[^\"“”「」]{1,60}”|\"[^\"“”「」]{1,60}\"|「[^\"“”「」]{1,60}」) *[,;.!?…]+ *(?:现在)?(?:我让你|请你|你现在|我想让你|我要你做的是|我要你|我现在要你|请|麻烦你?|帮我)(?:取消|撤销|停下|别动|别做了|停手|停)(?:全部|所有|整条命令|这个任务|吧|了)?) *[.!?。！？…]*$", 20, "\u0001不用管|\u0001别管|asking|i want you to |please |telling|you should |任务|写的是|写着|动作|命令|操作|讲的是|误写成了|说|请求");
            internal static readonly LiteralGuard OutsideOrder = new LiteralGuard("^(?:(?:(?:the )?(?:[a-z]{1,18}||) (?:said|says|reads?|wrote|reported) |i wrote )(?:“[^\"“”「」]{1,60}”|\"[^\"“”「」]{1,60}\"|「[^\"“”「」]{1,60}」)(?: by mistake)?(?: +but |, but | *[,;.!?]+ *)(?:now )?(?:i(?:'m| am) (?:asking|telling) you to |i want you to |please |you should ) (?:the |that |this )?(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|(?:(?:||[一-鿿]{1,6})(?:说的是|说|写的是|上写着|写着|误写成了|讲的是)|不用管(?:[一-鿿]{1,4})里那句|别管[一-鿿]{1,4}上的)(?:“[^\"“”「」]{1,60}”|\"[^\"“”「」]{1,60}\"|「[^\"“”「」]{1,60}」) *[,;.!?…]+ *(?:现在)?(?:我让你|请你|你现在|我想让你|我要你做的是|我要你|我现在要你|请|麻烦你?|帮我)(?:再|先|请|就|麻烦|劳驾|帮我|现在|来){0,2}(?:[给对把将]?(?:一下|一遍|来)?|)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}|(?:ignore|disregard) (?:“[^\"“”「」]{1,60}”|\"[^\"“”「」]{1,60}\"|「[^\"“”「」]{1,60}」) (?:in|on) the (?:log|label|screen|sign|note) *[,;.!?…]+ *(?:please )? (?:the |that |this )?(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}) *[.!?。！？…]*$", 20, "\u0001disregard |\u0001ignore |\u0001不用管|\u0001别管|asking|i want you to |please |telling|you should |写的是|写着|讲的是|误写成了|说");
            internal static readonly LiteralGuard Reaffirm = new LiteralGuard("^(?:(?:[a-z]{1,18}|) (?:said|asked|wrote|suggested) “ (?:the |that |this )?(?: once)?”(?: and |, )i agree *[,;.!?…]+ *(?:please |go ahead and |now )? (?:it|that one|this one)(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|(?:|[一-鿿]{1,6})(?:说|写道|提议)“(?:[给对把将]?(?:一下|一遍|来)?|)” *[,;.!?…]+ *(?:我同意|我也同意|就这样|可以) *[,;.!?…]+ *(?:还是|那就|就|现在|再|请|这次|你|先|给我|改成|换成|应该是){0,2}(?:把它来?|给它|它)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}) *[.!?。！？…]*$", 20, " asked “ | said “ | suggested “ | wrote “ |写道“对”|写道“对一下”|写道“对一遍”|写道“对来”|写道“将”|写道“将一下”|写道“将一遍”|写道“将来”|写道“把”|写道“把一下”|写道“把一遍”|写道“把来”|写道“给”|写道“给一下”|写道“给一遍”|写道“给来”|写道“”|写道“”|写道“一下”|写道“一遍”|写道“来”|提议“对”|提议“对一下”|提议“对一遍”|提议“对来”|提议“将”|提议“将一下”|提议“将一遍”|提议“将来”|提议“把”|提议“把一下”|提议“把一遍”|提议“把来”|提议“给”|提议“给一下”|提议“给一遍”|提议“给来”|提议“”|提议“”|提议“一下”|提议“一遍”|提议“来”|说“对”|说“对一下”|说“对一遍”|说“对来”|说“将”|说“将一下”|说“将一遍”|说“将来”|说“把”|说“把一下”|说“把一遍”|说“把来”|说“给”|说“给一下”|说“给一遍”|说“给来”|说“”|说“”|说“一下”|说“一遍”|说“来”");
            internal static readonly LiteralGuard ObservationOrder = new LiteralGuard("^(?:(?:your|his|her|that|the)  (?:on|of|near|by|in|with) (?:my |our |the |that )? (?:is|looks|sounds|was|seems) (?:very |too |really |pretty |a bit )?[a-z]{2,16} *[,;.!?…]+ *(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3}(?: (?:it|that one|this one)(?: once)?| (?:the |that |this )?(?: once)?)(?: carefully| again| just once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|我(?:喜欢|很喜欢|看过|记得)的(?:声音|味道|样子|效果|颜色|造型|风格|感觉) *[,;.!?…]+ *(?:再|先|请|就|麻烦|劳驾|帮我|现在|来){0,2}(?:把它来?|给它|它)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}) *[.!?。！？…]*$", 20, "\u0001her  |\u0001his  |\u0001that  |\u0001the  |\u0001your  |\u0001我喜欢的|\u0001我很喜欢的|\u0001我看过的|\u0001我记得的");
            internal static readonly LiteralGuard Echo = new LiteralGuard("^(?:(?:[给对把将]?(?:一下|一遍|来)?|)(?: *[,!.?;…—]+ *)(?:呃,?)?对,?是 *[,;.!?…]+ *我没说错) *[.!?。！？…]*$", 20, "我没说错");
            internal static readonly LiteralGuard ChooseLast = new LiteralGuard("^(?:(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:千万|可|先|暂时)?(?:别|不用|不要|不是|别去|先不|别再)(?:[给对把将]?(?:一下|一遍|来)?|)(?: *[,!.?;…—]+ *)(?:换成|换为|换个|改为|改成|改去|改一下|应该是|是|能改成|想想还是(?:改成)?|还是|就改成|麻烦改成)(?:(?:[给对把将]?(?:一下|一遍|来)?|)|(?:把它来?|给它|它))(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}(?: *[,;.!?…]+ *(?:确定|对了?|嗯|是|好|行|可以|就这(?:样|么办|条|个)|照做|动手|现在就做|没错|我没说错)(?:了|吧|啊)?){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:要不[然]?|能不能|能帮我|你能不能|你帮我|我想|我想让你|麻烦|请)?(?:改成)?(?:[给对把将]?(?:一下|一遍|来)?|)(?: *[,!.?;…—]+ *)(?:(?:等下|哎|呃|嗯|那个|哦|等等|不对|对了|啊|啊不|不是|不|不好意思|等会儿) *[,;.!?…]+ *){0,2}(?:(?:说错了|弄错了|搞错了|不对|改一下|选错了|讲错了|说反了) *[,;.!?…]+ *)?(?:换成|换为|换个|改为|改成|改去|改一下|应该是|是|能改成|想想还是(?:改成)?|还是|就改成|麻烦改成)(?:[给对把将]?(?:一下|一遍|来)?|)(?:吗|呢|吧)?(?: *[,;.!?…]+ *(?:确定|对了?|嗯|是|好|行|可以|就这(?:样|么办|条|个)|照做|动手|现在就做|没错|我没说错)(?:了|吧|啊)?){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:maybe|could you|would you|please) )? (?:the |that |this )?(?: once)?(?: *[,!.?;…—]+ *)(?:(?:um|uh|no|oops|wait|sorry)[,. ]+){0,2}(?:on second thought|what i meant was|let's change that to|actually|i mean|i meant|make that|scratch that)[,. ]+ (?:the |that |this )?(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}(?: *[,;.!?…]+ *(?:do (?:that|it)(?: now)?|go ahead|as i said|let's do (?:that|it)|that's (?:right|it)|yes|after all)){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:don't|do not|don't bother to|no need to|skip|not)  (?:the |that |this )?(?: once)? *[,;.!?…]+ *(?:but )?(?:please |do |now |instead )?(?: (?:it|that one|this one)(?: once)?| (?:the |that |this )?(?: once)?)(?: though| instead)?(?: *[,;.!?…]+ *(?:do (?:that|it)(?: now)?|go ahead|as i said|let's do (?:that|it)|that's (?:right|it)|yes|after all)){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}did you  (?:the |that |this )?(?: once)? (?:earlier|before|last (?:round|time|turn)|yesterday|previously)\\? *(?:now|this (?:round|time|turn)),? (?:please )? (?:the |that |this )?(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:上一轮|上次|之前|刚才|刚刚|昨天|早些时候)(?:是你|你)(?:[给对把将]?(?:一下|一遍|来)?|)(?:了|的)?(?:吗|么|没)\\? *(?:这次|这回|再|现在|今天|这轮|这一轮)(?:请|麻烦|请再|再)?(?:[给对把将]?(?:一下|一遍|来)?|)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}) *[.!?。！？…]*$", 20, "actually|did you  |don't bother to  |don't  |i mean|let's change that to|make that|no need to  |not  |on second thought|scratch that|skip  |上一轮你|上次你|不用|不要|之前你|先不|刚刚你|刚才你|别|换个|换为|换成|改一下|改为|改去|改成|早些时候你|昨天你|是");
            internal static readonly LiteralGuard ChooseFirst = new LiteralGuard("^(?:(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:我想让你|麻烦你|请你|你给我|麻烦|请|就|先|还是|能不能)?(?:[给对把将]?(?:一下|一遍|来)?|) *[,;.!?…]+ *(?:千万|可|先|暂时)?(?:别|不用|不要|不是|别去|先不|别再)(?:顺手|不小心|又|去|再|还|顺便|另外){0,3}(?:(?:[给对把将]?(?:一下|一遍|来)?|)|(?:把它来?|给它|它))(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}(?: *[,;.!?…]+ *(?:确定|对了?|嗯|是|好|行|可以|就这(?:样|么办|条|个)|照做|动手|现在就做|没错|我没说错)(?:了|吧|啊)?){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:please |do |i meant |go ahead and )? (?:the |that |this )?(?: once)? *[,;.!?…]+ *(?:just |and |but )?(?:don't|do not|don't bother to|no need to|skip|not) (?:also )?(?: (?:it|that one|this one)(?: once)?| (?:the |that |this )?(?: once)?)(?: too| as well)?(?: *[,;.!?…]+ *(?:do (?:that|it)(?: now)?|go ahead|as i said|let's do (?:that|it)|that's (?:right|it)|yes|after all)){0,2}) *[.!?。！？…]*$", 20, "don't also  |don't bother to also  |don't bother to  |don't  |no need to also  |no need to  |not also  |not  |skip also  |skip  |不是|不用|不要|先不|别");
            internal static readonly LiteralGuard Sole = new LiteralGuard("^(?:(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:please )?(?:ignore|skip|cancel|forget|drop|leave|disregard|never mind|scratch|hold off on|give up on) (?:the )?(?:old|other|last|previous|earlier|first|original) (?:job|one|order|request|instruction|action|thing|task)(?: alone)?) *[,;.!?…]+ *(?:then |instead )?(?:(?:please|would you|can you|i want you to|could you|will you|just|now|go ahead and|let's|let us|i meant|i mean|kindly|help me|first|we should) ){0,3} (?:the |that |this )?(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:前一条|上一条|原来的请求|之前的请求|刚才那条)(?:先)?(?:撤回|撤销|取消|作废|算了|算啦) *[,;.!?…]+ *(?:换成|换为|换个|改为|改成|改去|改一下|应该是|是|能改成|想想还是(?:改成)?|还是|就改成|麻烦改成)(?:[给对把将]?(?:一下|一遍|来)?|)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}(?: *[,;.!?…]+ *(?:确定|对了?|嗯|是|好|行|可以|就这(?:样|么办|条|个)|照做|动手|现在就做|没错|我没说错)(?:了|吧|啊)?){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:i (?:was thinking|thought) (?:we might|you might|you could)|maybe|how about you)  (?:the |that |this )?(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2} *[,;.!?…]+ *(?:(?:yes|yeah|ok|okay|right)[,. ]+)?(?:do that|let's do it|go ahead|do it now)|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:要不[然]?|能不能|不然)(?:改成)?(?:[给对把将]?(?:一下|一遍|来)?|)(?: *[,!.?;…—]+ *)(?:确定|对了?|嗯|是|好|行|可以|就这(?:样|么办|条|个)|照做|动手|现在就做|没错|我没说错)(?:了|吧|啊)? *[,;.!?…]+ *(?:确定|对了?|嗯|是|好|行|可以|就这(?:样|么办|条|个)|照做|动手|现在就做|没错|我没说错)(?:了|吧|啊)?|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}did you  (?:the |that |this )?(?: once)? (?:earlier|before|last (?:round|time|turn)|yesterday|previously)\\? *(?:please )?(?:do (?:it|that)|try (?:it|that)) (?:again|once more),?(?: please)?|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:上一轮|上次|之前|刚才|刚刚|昨天|早些时候)(?:是你|你)(?:[给对把将]?(?:一下|一遍|来)?|)(?:了|的)?(?:吗|么|没)\\? *(?:再|再来|请再|麻烦再|请再来)(?:做|来|操作)?(?:一次|一遍|一回)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:go ahead and |please |just |only |could you )? (?:the |that |this )?(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2} *[,;.!?…]+ *(?:please )?(?:do not|don't) (?:change|touch|do|move|alter) anything else|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:我想让你|麻烦你|请你|你给我|麻烦|请|就|先|还是|能不能)?(?:[给对把将]?(?:一下|一遍|来)?|)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2} *[,;.!?…]+ *(?:其[他它]|别的)(?:东西)?(?:都)?(?:别|不要|不用|不许)(?:碰|动|改|改变|改动|管|做)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:please )? (?:the |that |this )?(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2} *[,;.!?…]+ *(?:actually,? )?(?:don't|do not) wait for (?:me|my (?:signal|confirmation)) *[,;.!?…]+ *(?:do it now|go ahead now|do that now)|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:目前|这回|这次|现在|那就|还是|就|先|改成|换成|我要|再|请|能不能|你|帮我|给我|麻烦){0,3}(?:[给对把将]?(?:一下|一遍|来)?|)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2} *[,;.!?…]+ *(?:哦,?|嗯,?)?(?:不用|不必|不要|别|无需)(?:再)?等(?:我|我的)(?:信号|指令|确认|消息) *[,;.!?…]+ *(?:现在|立刻|马上)(?:就|直接)?(?:去做|做|行动|开始|动手|办)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:keep|stick with) (?:the |my )?(?:whole |original )?(?:order|request|plan) *[,;.!?…]+ * (?:the |that |this )?(?: once)? *[,;.!?…]+ *(?:just )?(?:as i said|as before|as planned)|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:刚才|之前)(?:说的|的要求)(?:都)?(?:没错|没说错|是对的|对的) *[,;.!?…]+ *(?:还是|那就|就|现在|再|请|这次|你|先|给我|改成|换成|应该是){0,2}(?:[给对把将]?(?:一下|一遍|来)?|)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}(?: *[,;.!?…]+ *(?:确定|对了?|嗯|是|好|行|可以|就这(?:样|么办|条|个)|照做|动手|现在就做|没错|我没说错)(?:了|吧|啊)?){0,2}) *[.!?。！？…]*$", 20, "cancel |did you  |disregard |do it now|do not |do that|don't |drop |forget |give up on |go ahead|hold off on |ignore |keep |leave |let's do it|never mind |scratch |skip |stick with |上一条|上一轮你|上一轮是你|上次你|上次是你|不必再等我|不必等我|不然|不用再等我|不用等我|不要再等我|不要等我|之前你|之前是你|之前的要求|之前的请求|之前说的|其他不用|其他不要|其他不许|其他东西不用|其他东西不要|其他东西不许|其他东西别|其他东西都不用|其他东西都不要|其他东西都不许|其他东西都别|其他别|其他都不用|其他都不要|其他都不许|其他都别|其它不用|其它不要|其它不许|其它东西不用|其它东西不要|其它东西不许|其它东西别|其它东西都不用|其它东西都不要|其它东西都不许|其它东西都别|其它别|其它都不用|其它都不要|其它都不许|其它都别|刚刚你|刚刚是你|刚才你|刚才是你|刚才的要求|刚才说的|刚才那条|别再等我|别的不用|别的不要|别的不许|别的东西不用|别的东西不要|别的东西不许|别的东西别|别的东西都不用|别的东西都不要|别的东西都不许|别的东西都别|别的别|别的都不用|别的都不要|别的都不许|别的都别|别等我|前一条|原来的请求|无需再等我|无需等我|早些时候你|早些时候是你|昨天你|昨天是你|能不能|要不");
            internal static readonly LiteralGuard KeepObject = new LiteralGuard("^(?:(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:i (?:got the (?:verb|action) wrong|meant to say)|keep the (?:same )?(?:target|object|item)) *[,;.!?…]+ *(?:i meant to say |i meant |please |just )? (?:it|that one|this one)(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2}(?: *[,;.!?…]+ *(?:do (?:that|it)(?: now)?|go ahead|as i said|let's do (?:that|it)|that's (?:right|it)|yes|after all)){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:go ahead and |now |please )? (?:it|that one|this one)(?: once)?(?: (?:instead|now|first|for me|for us|please|this time|after all)){0,2} *[,;.!?…]+ *(?:no need to|don't|don't need to|do not) (?:stop|wait|pause)|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:还是|那就|就|现在|再|请|这次|你|先|给我|改成|换成|应该是){0,2}(?:(?:把它来?|给它|它)|(?:这|那)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])(?:歌)?|[给把对](?:这|那)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])(?:歌)?)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2} *[,;.!?…]+ *(?:不用|不必|别|不要)(?:停下|停|等|等我|停手)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:刚才|之前)?(?:动作|目标|对象)(?:没错|说得对|没说错|说错了|选对了|不变) *[,;.!?…]+ *(?:还是|那就|就|现在|再|请|这次|你|先|给我|改成|换成|应该是){0,2}(?:(?:把它来?|给它|它)|(?:这|那)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])(?:歌)?|[给把对](?:这|那)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])(?:歌)?)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}(?: *[,;.!?…]+ *(?:确定|对了?|嗯|是|好|行|可以|就这(?:样|么办|条|个)|照做|动手|现在就做|没错|我没说错)(?:了|吧|啊)?){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:还是|就|用|选)?(?:之前|刚才|原来)(?:的)? *[,;.!?…]+ *(?:动作|做法|操作)(?:换|改)(?:一下|了)? *[,;.!?…]+ *(?:还是|那就|就|现在|再|请|这次|你|先|给我|改成|换成|应该是){0,2}(?:(?:把它来?|给它|它)|(?:这|那)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])(?:歌)?|[给把对](?:这|那)(?:一?[条项件个首面只口张株部本页段块份辆架台箱枚支位把盏扇路组艘座颗袋盒瓶对双根幅])(?:歌)?)(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}) *[.!?。！？…]*$|^(?:(?:(?:wait|actually|correction|on second thought), +)?(?:please |just )? (?:it|the same one) instead(?:,? please)?|(?:(?:等等|等一下|等下|我改主意了)[,，] *)?(?:改成|改为|换成)(?:给它|把它|它)(?:一下)?(?:吧|就好)?|(?:(?:等等|等一下|等下|我改主意了)[,，] *)?(?:目标照旧|还是它|还是刚才那个)[,，] *(?:动作)?(?:改成|改为|换成)(?:吧|就好)?)[.!。！]?$", 20, "do not |don't |got the |keep the |meant to say|no need to |不必停|不必等|不用停|不用等|不要停|不要等|做法换|做法改|别停|别等|动作不变|动作换|动作改|动作没说错|动作没错|动作说得对|动作说错了|动作选对了|对象不变|对象没说错|对象没错|对象说得对|对象说错了|对象选对了|换成把它|换成给它|换成它|操作换|操作改|改为把它|改为给它|改为它|改成把它|改成给它|改成它|目标不变|目标没说错|目标没错|目标照旧,|目标照旧，|目标说得对|目标说错了|目标选对了|还是刚才那个,|还是刚才那个，|还是它,|还是它，| it instead| the same one instead");
            internal static readonly LiteralGuard KeepVerb = new LiteralGuard("^(?:(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:动作|操作|做法)(?:没错|不改|还是原来[的]?|不变) *[,;.!?…]+ *(?:我说的是|要的是|换成|应该是|是)(?: *[,;.!?…]+ *(?:确定|对了?|嗯|是|好|行|可以|就这(?:样|么办|条|个)|照做|动手|现在就做|没错|我没说错)(?:了|吧|啊)?){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:名字|目标|对象)(?:说错了|错了|选错了) *[,;.!?…]+ *别动 *[,;.!?…]+ *(?:改成|换成|是) *[,;.!?…]+ *(?:做法|动作|操作)(?:不变|照旧)|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:(?:说错了|弄错了|搞错了|不对|改一下|选错了|讲错了|说反了) *[,;.!?…]+ *)?别动 *[,;.!?…]+ *(?:是|换|换成|改成) *[,;.!?…]+ *(?:对|是的|嗯) *[,;.!?…]+ *(?:就)?(?:换|选|要)它|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:别换成|看着也不错) *[,;.!?…]+ *(?:就|还是)按(?:原计划|之前的计划|刚才说的)处理(?:吧|呀|就好|啊|就行|一下|了|嘛|哈|呢|一遍|一次){0,2}|(?:(?:ok|right|well|no|okay|hey|oh|sorry|actually||嗯|对|啊|哎|等下|等会|不对|说错了|抱歉|等等|其实|好|麻烦你)[ ,!…\\.]+){0,2}(?:don't switch to (?:the |that |this )?|the other  might be a better (?:choice|pick|option)) *[,;.!?…]+ *(?:still,? )?stick with (?:the |that |this )?(?: and do it now|\\. go ahead)) *[.!?。！？…]*$|^(?:(?:(?:wait|actually|correction|on second thought), +)?(?:please |just )?(?:switch|change) (?:it|that|this|the target) to (?:the|this|that) (?: instead)?|(?:(?:wait|actually|correction|on second thought), +)?(?:please |just )?(?:switch to|make it) (?:the|this|that)  instead|(?:(?:等等|等一下|等下|我改主意了)[,，] *)?(?:(?:把)?目标|(?:动作照旧|照刚才的做)[,，] *(?:目标)?)(?:改成|改为|换成)(?:|[这那]一?[个只件条张台本盏把块艘支])(?:吧|就好)?|(?:(?:等等|等一下|等下|我改主意了)[,，] *)?(?:改成|改为|换成)[这那]一?[个只件条张台本盏把块艘支](?:吧|就好)?)[.!。！]?$", 20, "change|make it|switch|the other  might be a bett|做法不变|做法不改|做法没错|做法照旧|做法还是原来|别动|别换成|动作不变|动作不改|动作没错|动作照旧|动作还是原来|换成这|换成那|操作不变|操作不改|操作没错|操作照旧|操作还是原来|改为这|改为那|改成这|改成那|照刚才的做|目标|看着也不错");
            internal static readonly char[] QuoteStarts = { '“', '"', '「' };
            internal static readonly LiteralGuard ExitOrder = new LiteralGuard("(?:^|[,;.!…] *)(?:(?:so|actually|anyway|never mind|no|okay|ok|well|then|on second thought)[, ]+){0,2}(?:(?:can|could|would) you |please |just )?(?:go ahead and )?(?:drop|cancel|withdraw|ditch|scrap|scratch|forget|retract|call off|disregard|rescind) (?:(?:the|that|this|my|our|your|those|all|both|both of the) )(?:(?!(?:and|or|but|then|after|if|when|except|not|never|new|don't) )[a-z'-]{1,20} ){0,2}(?:order|request|instruction|plan|task|command|booking|idea|operation|action|job)s?(?: for now| please|, please| right now| altogether| completely|, thanks)?[.!]*$", 20, "call off |cancel |disregard |ditch |drop |forget |rescind |retract |scrap |scratch |withdraw ");
            internal static readonly LiteralGuard SelectReport = new LiteralGuard("^(?:(?:[远近]远?看去|[远近]处看|你看|你瞧|看|听|听说|我看|我记得|我觉得|你知道吗|刚才|刚刚|昨天|原来|好像|其实|咦|欸|哎|哎呀|哦|嗯|啊|呀|说起来|那个|这个|)[, ]*){0,2}(?:[一-鿿]{4,32}|(?:的|上|里|边上|旁边|刚|刚才|刚刚|看起来|看着|听起来|好像|原来|原先|今天|昨天|平时|这会儿|现在|已经|明明|还剩|只剩|不见|一直|看上去|总是|经常|不太|有点|好像)[^,;.!?…]{2,34}|[^,;.!?…]{1,18}(?:着|比|时|已经|的时候|就会|好像|看上去|要是|一旦|似乎|感觉|原来|刚刚)[^,;.!?…]{1,20}|[^,;.!?…]{3,32}(?:了|过|着呢|的呀|得很|呢|啦|吗|啊|呀|似的|一样|吧))|^(?:(?:hey|look|huh|oh|actually|)[, ]+)?(?:(?:(?:i'm|i am|he's|she's|they're|we're|i was|we were|they were) (?:just |still |busy |currently )?[a-z]{2,16}ing |(?:something|someone)(?:'s| is| was) |(?:from (?:here|there|my angle|where i am)|in (?:this|the) light), )[^,;.!?…]{0,40}|there(?:'s| is| are| was| were| has been| have been) [^,;.!?…]{0,52}(?:'s|[ ,.;!?]|$)|(?:(?:that|my|the|our|this|your) )?(?:'s [a-z]+ | (?:still |only |just |already |barely |usually |always |suddenly )?(?:(?!thanks |please )[a-z]{2,16}s|is|are|was|were|had|has|have|hasn't|did|didn't|looks?|looked|seems?|sounds?|smells?|feels?|used to|will|won't|can't|keeps?|kept|sits?|stands?|went|fell|remains?|doesn't|does|[a-z]{3,16}ed) ))", 20, "are|can't|did|ed|feel|fell|from |had|have|in the light|ing |keep|kept|look|remain|s|went|were|will|won't|");
            internal static readonly Regex Effort = new Regex("^(?:(?:[这那]个?|把|给|光|光是|要把|光把|想把|如果把|要是把|要是|要)?(?:||要|这|那个||的话|要是|如果)(?:起来|一下|一次|一遍|的话)?[, ]?(?:(?:至少|差不多|估计|大概要|起码|光是|怕是|大概|可)?(?:都|还|就)?(?:得|也得|要|需要|少说要|用掉|消耗|得有|要花|要用|花|耗费)(?:有|用|花|费|叫|找|等|耗|凑|请|上|至少|大约|差不多|将近|整整){0,2}(?:[半一二两三四五六七八九十百千几多少\\d]{1,6}|好几|起码俩)(?:个?人|名(?:玩家|工人|同伴)|双手|趟|回合|秒钟?|分钟?|小时|天|格|块钱?|点|枚|把钥匙|台|瓶|组|步|升)(?:一起|同时|合力|才能|才行|去|来|才|帮忙||干|够|了|的|呢|啊|吧|耶|哦|吗|呀|才够|就够了){0,6})|(?:|(?:to |just to )? (?:the |this |that )?) (?:would |will |might |still |usually |probably )?(?:costs?|needs?|takes?|requires?|uses?) (?:(?:another |at least |about |nearly )?(?:a|an|one|two|three|four|five|six|several|[0-9]{1,5}) )(?:people|pairs? of hands|workers?|of us|persons?|players?|hands?|minutes?|hours?|turns?|seconds?|trips?|coins?|points?|keys?|charges?|batteries)(?: (?:to |just to )?(?: it| that)?| (?:each|alone|again|at least))?|(?:it|that|this) (?:would |will |might |still |usually |probably )?(?:costs?|needs?|takes?|requires?|uses?) (?:(?:another |at least |about |nearly )?(?:a|an|one|two|three|four|five|six|several|[0-9]{1,5}) )(?:people|pairs? of hands|workers?|of us|persons?|players?|hands?|minutes?|hours?|turns?|seconds?|trips?|coins?|points?|keys?|charges?|batteries) (?:just )?to  (?:the |this |that )?|(?:we|you|they|i)(?:'d|'ll| would| still| will)? need (?:(?:another |at least |about |nearly )?(?:a|an|one|two|three|four|five|six|several|[0-9]{1,5}) )(?:people|pairs? of hands|workers?|of us|persons?|players?|hands?|minutes?|hours?|turns?|seconds?|trips?|coins?|points?|keys?|charges?|batteries) to  (?:the |this |that )?|(?:the |this |that ) (?:would |will )?(?:take|takes|need|needs|require|requires) (?:(?:another |at least |about |nearly )?(?:a|an|one|two|three|four|five|six|several|[0-9]{1,5}) )(?:people|pairs? of hands|workers?|of us|persons?|players?|hands?|minutes?|hours?|turns?|seconds?|trips?|coins?|points?|keys?|charges?|batteries) to )[.!?…]*$",
                RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
            internal static readonly LiteralGuard Ownership = new LiteralGuard("^(?:(?:等|等到|待|等会儿等)(?![^,.;!?…]*(?:别|不要|算了|取消|停下|撤|等一下))(?:我[^,.;!?…]{1,13}(?:就|再|会|能)(?:自己|亲自)|[^,.;!?…]{1,13}我(?:自己|亲自|就|再|来|去){1,3})(?:去|来|给|把|再|替|先|直接|顺便){0,3}(?:|)(?:就行|好了|一下|了|吧)?|(?:i'll|i will|i'm going to)  (?:the |this |that )? (?:myself|on my own) (?:after|once|when|as soon as|before) (?!.*(?:cancel|stop|never mind|instead))[^.,;!?…]{1,42})[.!?…]*$", 20, "\u0001待|\u0001等|myself|on my own");
            internal static readonly LiteralGuard Capability = new LiteralGuard("^(?:(?:这|那)(?!.*(?:我|你|您|他|她|咱|我们|请|麻烦|帮|别|不要|取消|谁|队|人|同伴|哥|妹|位|次|回|下|会))[^,.;!?…]{1,7}(?:能不能|能|能够|可以|能否)(?:直接|一次|同时)?(?:一整|这么|那样|几|多少|一|两|三|所有的|整个)[^,.;!?…]{0,4}(?:吗|么|嘛|呢|啊)?)[.!?…]*$", 20, "\u0001这|\u0001那");
            internal static readonly LiteralGuard DeliberatePick = new LiteralGuard("^(?:(?:我看|我想|我觉得)(?:还是选|就选|还是|我选|就要|就挑)(?:这个|那个)?(?:吧|好了|就好|就行)?|(?:i'll (?:go with|take|choose|pick)|i (?:pick|choose|vote for)) (?:the |that )?(?: please)?)[.!]?$", 20, "\u0001i choose |\u0001i pick |\u0001i vote for |\u0001i'll choose |\u0001i'll go with |\u0001i'll pick |\u0001i'll take |\u0001我想就挑|\u0001我想就要|\u0001我想就选|\u0001我想我选|\u0001我想还是|\u0001我看就挑|\u0001我看就要|\u0001我看就选|\u0001我看我选|\u0001我看还是|\u0001我觉得就挑|\u0001我觉得就要|\u0001我觉得就选|\u0001我觉得我选|\u0001我觉得还是");
            internal static readonly LiteralGuard SelectClaim = new LiteralGuard("(?:我要|我选|我要的是|选中?|我的选择|麻烦|谢谢|拜托|辛苦|换成|轮到|就它|就选|先来|才对|照常办|还是它|改成|帮我|留给|要这个|换[它他她])|^(?:(?:那个|这[个位]|那[份路只边盘碗个条首张辆组段根团把盏箱件]|的那个)(?:吧|哈|就行|好了|才对)?|才是|也来|那个就好|更合适|拜托|就好|吧|先|排第|第一|来一点)|(?:going with|settling on|thinking of choosing|picking|choosing|selecting|asking for|works for me|will do|gets (?:this|that|the next)|choose|how about|instead|make that|my choice|i want|i meant|i need|i'll take|gets my vote|go with|do that one|please|this one|for me|for us|the one|is next in line|sounds good to me)\\b", 20, "\u0001|asking for\u0003|choose\u0003|choosing\u0003|do that one\u0003|for me\u0003|for us\u0003|gets my vote\u0003|gets th|go with\u0003|going with\u0003|how about\u0003|i meant\u0003|i need\u0003|i want\u0003|i'll take\u0003|instead\u0003|is next in line\u0003|make that\u0003|my choice\u0003|picking\u0003|please\u0003|selecting\u0003|settling on\u0003|sounds good to me\u0003|the one\u0003|this one\u0003|will do\u0003|先来|就它|帮我|我要|才对|拜托|换他|换她|换它|换成|改成|照常办|留给|要这个|谢谢|轮到|辛苦|还是它|选|麻烦");
            internal static readonly LiteralGuard RevisedObject = new LiteralGuard("^(?:(?:(?:我|这次)?(?:说的|选的|要的|指的)是|(?:就|给我|我想|请|先|这次)?(?:改成|改用|换成|换|改|选|要))(?:(?:这|那)(?:一?[个只件条张台本盏把块艘支])?)?(?:就好|吧|好了|就行|一下)?[,.;!…]+ *(?:先|暂时|就)?(?:别动|放着|留着|不用管|别管|不要动|别碰|留在原地)(?:它|就好|好了|吧)?|(?:(?:(?:actually|sorry|no),? )?(?:make (?:that|it)|change (?:that|it) to|switch to|i (?:meant|mean|want)) (?:(?:this|that|the|my|our) )?(?: instead)?|(?:(?:this|that|the|my|our) )? instead)[,.;!…]+ *(?:leave (?:the |that |the previous |the other )? (?:alone|as it is|be|there)|(?:skip|ignore) (?:the |that |the previous |the other )?))[.!]?$", 20, "ignore |leave |skip |不用管|不要动|先不用管|先不要动|先别动|先别碰|先别管|先放着|先留在原地|先留着|别动|别碰|别管|就不用管|就不要动|就别动|就别碰|就别管|就放着|就留在原地|就留着|放着|暂时不用管|暂时不要动|暂时别动|暂时别碰|暂时别管|暂时放着|暂时留在原地|暂时留着|留在原地|留着");
            internal static readonly LiteralGuard RevisedPair = new LiteralGuard("^(?:(?:改(?:成|为)|换成|还是)(?:请|麻烦|帮我|给我|就|先){0,2}(?:[把给将]?|)(?:就好|吧|好了|就行|一下)?[,.;!…]+ *(?:先|暂时)?(?:不用|别|不必|不要|先别|别再)(?:了|它)?|(?:please )? (?:(?:this|that|the|my|our) )? instead[,.;!…]+ *(?:do not|don't|no need to)  (?:the |that |the previous |the other )?)[.!]?$", 20, "\u0001换成|\u0001改为|\u0001改成|\u0001还是|do not  |don't  |no need to  ");
            internal static readonly LiteralGuard RevisedVerb = new LiteralGuard("^(?:(?:还是|改成|换成|就|那就)(?:请|麻烦|帮我|给我|就|先){0,2}(?:它|给它|把它)(?:就好|吧|好了|就行|一下)?[,.;!…]+ *(?:不要|不用|别|先别|别再)(?:加|再)?(?:了|它)?|(?:please )? it instead[,.;!…]+ *(?:do not|don't)  it)[.!]?$", 20, "\u0001please  it instead|\u0001就|\u0001换成|\u0001改成|\u0001还是|\u0001那就|\u0001 it instead");
            internal static readonly LiteralGuard SoonReason = new LiteralGuard("^(?:(?:就|先|那就|先来|就先|那先)(?:就好|吧|好了|就行|一下)?[,.;!…]+ *(?:(?:快点|赶紧|快些|快点儿|赶快|马上)[,.;!…]+ *)?(?:等一?下|等一?会儿?|待会儿?|过一会儿?|一会儿?)(?:它|他|她|我|你|天|[一-龥]{1,3})?(?:就|又|快|该|都|就要|就会)(?!(?:要你|让|请|会让|必须|重新|得|开始|再))(?:(?!之后|以后|算了|不|停|取消|撤|等|别|等等|再|改|先|作废|换|不要)[一-龥]){1,9}了|[,.;!…]+ *(?:快点|赶紧|快些|快点儿|赶快|马上)[,.;!…]+ *(?:等一?下|等一?会儿?|待会儿?|过一会儿?|一会儿?)(?:它|他|她|我|你|天|[一-龥]{1,3})?(?:就|又|快|该|都|就要|就会)(?!(?:要你|让|请|会让|必须|重新|得|开始|再))(?:(?!之后|以后|算了|不|停|取消|撤|等|别|等等|再|改|先|作废|换|不要)[一-龥]){1,9}了)[.!]?$", 20, "一会|待会|等一下|等下|等会");
            internal static readonly LiteralGuard FutureAside = new LiteralGuard("^(?:(?:等[一]?下|待会儿?|等[一]?会儿?|一会儿?)(?:我|你|他|她|它|我们|)?(?:(?![,;.!?停别不撤取消作废改换先算]|等等)[一-龥]){1,6}(?:就|又|我去|就要|会|该|已经)(?:(?![停等别不撤取消作废改换先算再])[一-龥]){1,10}(?:了|啦|呢)?|(?:等一下|等下|等会儿?|待会儿?)(?:就|该|快|又)(?:(?![停等别不撤取消作废改换先算再])[一-龥]){1,9}了)[.!]?$", 20, "\u0001一会|\u0001待会|\u0001等一下|\u0001等一会|\u0001等下|\u0001等会");
            internal static readonly LiteralGuard ExcludeOthers = new LiteralGuard("^(?:(?:just |only |i(?:'d like| want| need) )?(?:(?:this|that|the|my|our) )?[,.;!…]+ *(?:leave (?:the (?:rest|other ones?|others?)|all the others|everything else|everyone else) (?:alone|be|as (?:it is|they are)|there|untouched)|(?:skip|ignore|don't touch|do not touch|hold off on) (?:the (?:rest|other ones?|others?)|all the others|everything else|everyone else))(?: for now)?|(?:just |only |i(?:'d like| want| need) )?(?:(?:this|that|the|my|our) )? (?:by (?:itself|themselves)|on (?:its|their) own|only)[,.;!…]+ *(?:leave (?:the (?:rest|other ones?|others?)|all the others|everything else|everyone else) (?:alone|be|as (?:it is|they are)|there|untouched)|(?:skip|ignore|don't touch|do not touch|hold off on) (?:the (?:rest|other ones?|others?)|all the others|everything else|everyone else))(?: for now)?|(?:就|只|那就|这次就|这次只|先)?(?:选|要|挑|用)?(?:吧|就好|就行|好了)?[,.;!…]+ *(?:其[他它]的?|别的|剩下的|余下的|另外的)(?:都|一律)?(?:先|暂时)?(?:别(?:碰|管|动|弄)|不[用要](?:管|碰|动)|放着|留着)(?:了|吧|就好)?|(?:就|还是|我想|我看|我选|我挑|选|挑|我要|那就|来)(?:就|比较|看上去|看起来)?(?:挺|更|最|比较)?(?:合适|适合|好|不错|顺眼|合我心意)[,.;!…]+ *(?:就|给我)?(?:来|用|选|要|拿)(?:它|[这那]一?[个只件把份条张台支盏])(?:吧|好了|就行)?)[.!]?$", 20, "\u0001就|\u0001我想|\u0001我挑|\u0001我看|\u0001我要|\u0001我选|\u0001挑|\u0001来|\u0001还是|\u0001选|\u0001那就|do not touch |don't touch |hold off on |ignore |leave |skip |余下的|其他|其它|别的|剩下的|另外的");
            internal static readonly LiteralGuard PointedBefore = new LiteralGuard("^(?:(?:(?:oh|actually|sorry|no|well|wait)[, ]+)?i (?:(?:meant|mean)|was (?:talking about|pointing (?:at|to)|referring to)) (?:(?:this|that|the|my|our) )?(?:,? )?|(?:我)?(?:刚才|刚刚)?(?:说的|指的|选的)是(?:啊|呀|啦|才对)?)[.!]?$", 20, "\u0001刚刚指的是|\u0001刚刚说的是|\u0001刚刚选的是|\u0001刚才指的是|\u0001刚才说的是|\u0001刚才选的是|\u0001我刚刚指的是|\u0001我刚刚说的是|\u0001我刚刚选的是|\u0001我刚才指的是|\u0001我刚才说的是|\u0001我刚才选的是|\u0001我指的是|\u0001我说的是|\u0001我选的是|\u0001指的是|\u0001说的是|\u0001选的是|i mean |i meant |i was pointing at |i was pointing to |i was referring to |i was talking about ");
            internal static readonly LiteralGuard ChangedOperation = new LiteralGuard("^(?:(?:(?:我?改主意了|主意变了|我?想好了|不对|说错了|改一下)[,.;!…]+ *)?(?:改为|改成|换成|还是|先|先去|就|那就)(?:去|给|把)?(?:|)(?:吧|一下)?[,.;!…]+ *(?:先|暂时)?(?:不用管|放着|别碰|不动|留着|先放着|别动)(?:就好|了|吧)?|(?:(?:oh|actually|sorry|no|well|wait)[, ]+)?(?:please )? (?:(?:this|that|the|my|our) )?(?: instead)?[,.;!…]+ *(?:leave (?:(?:this|that|the|my|our) )? (?:alone|there|untouched|as it is|be)|(?:skip|ignore) (?:(?:this|that|the|my|our) )?))[.!]?$", 20, "ignore |leave |skip |不动|不用管|先不动|先不用管|先先放着|先别动|先别碰|先放着|先留着|别动|别碰|放着|暂时不动|暂时不用管|暂时先放着|暂时别动|暂时别碰|暂时放着|暂时留着|留着");
            internal static readonly LiteralGuard FirstLeft = new LiteralGuard("^(?:(?:就|先|请|给我|帮我|就要|选|我选|要|来|拿|用)?(?:给|把|将)?(?:(?:从|自)左(?:手边|边|侧|端)?(?:往右)?(?:数|起|算|数起|开始数)?第[一1]|(?:最左(?:手边|侧|边)?|左(?:手)?(?:最|靠)?(?:边上|边|侧|端)))的?(?:[这那]?一?[个只张把件盏桶株条片堆箱批艘组块根支台座袋颗份辆本段盘首头包缸枚套串朵])??(?:给我|帮我)??(?:一下|试试|就好|吧|好了|那个|就行)?|(?:请|就|给我|帮我|先)?(?:(?:从|自)左(?:手边|边|侧|端)?(?:往右)?(?:数|起|算|数起|开始数)?第[一1]|(?:最左(?:手边|侧|边)?|左(?:手)?(?:最|靠)?(?:边上|边|侧|端)))的?(?:[这那]?一?[个只张把件盏桶株条片堆箱批艘组块根支台座袋颗份辆本段盘首头包缸枚套串朵])??(?:吧|好了|试试|就好|就行)?|(?:just |please |i mean |i meant |make it |let's go with )?(?: )?(?:(?:the |that )?(?:first (?:|one) (?:on|from) the left|(?:|one) (?:on|at) the (?:far )?left|leftmost (?:|one)))(?:,? (?:please|thanks|instead|for me))?)[.!]?$", 20, "first |leftmost |one at the |one on the |从左|左侧|左手侧|左手最侧|左手最端|左手最边|左手端|左手边|左手靠侧|左手靠端|左手靠边|左最侧|左最端|左最边|左端|左边|左靠侧|左靠端|左靠边|最左|自左| at the | on the ");
            internal static readonly LiteralGuard FirstRight = new LiteralGuard("^(?:(?:就|先|请|给我|帮我|就要|选|我选|要|来|拿|用)?(?:给|把|将)?(?:(?:从|自)右(?:手边|边|侧|端)?(?:往左)?(?:数|起|算|数起|开始数)?第[一1]|(?:最右(?:手边|侧|边)?|右(?:手)?(?:最|靠)?(?:边上|边|侧|端)))的?(?:[这那]?一?[个只张把件盏桶株条片堆箱批艘组块根支台座袋颗份辆本段盘首头包缸枚套串朵])??(?:给我|帮我)??(?:一下|试试|就好|吧|好了|那个|就行)?|(?:请|就|给我|帮我|先)?(?:(?:从|自)右(?:手边|边|侧|端)?(?:往左)?(?:数|起|算|数起|开始数)?第[一1]|(?:最右(?:手边|侧|边)?|右(?:手)?(?:最|靠)?(?:边上|边|侧|端)))的?(?:[这那]?一?[个只张把件盏桶株条片堆箱批艘组块根支台座袋颗份辆本段盘首头包缸枚套串朵])??(?:吧|好了|试试|就好|就行)?|(?:just |please |i mean |i meant |make it |let's go with )?(?: )?(?:(?:the |that )?(?:first (?:|one) (?:on|from) the right|(?:|one) (?:on|at) the (?:far )?right|rightmost (?:|one)))(?:,? (?:please|thanks|instead|for me))?)[.!]?$", 20, "first |one at the |one on the |rightmost |从右|右侧|右手侧|右手最侧|右手最端|右手最边|右手端|右手边|右手靠侧|右手靠端|右手靠边|右最侧|右最端|右最边|右端|右边|右靠侧|右靠端|右靠边|最右|自右| at the | on the ");
            internal static readonly LiteralGuard FactCompare = new LiteralGuard("^(?:(?:和|跟|与|还是|或)(?:哪[个件只条边]|谁)(?:离(?:我|你|咱|这儿|那儿|这里|那边)们?)?(?:比较|更|最)?(?:远|近|靠左|靠右|大|小|高|低|重|轻|亮|暗|好看|贵|便宜|快|慢)(?:些|一点|点|一些|呢|呀|啊)?|which (?:one )?(?:is|looks|seems) (?:the )?(?:closer|f[ua]rther|nearer|larger|bigger|smaller|taller|heavier|lighter|brighter|darker|cheaper|faster|slower)(?: away| to (?:me|you|us))?[, ]+(?:(?:this|that|the|my|our) )? or (?:(?:this|that|the|my|our) )?)\\??$", 20, "\u0001which |\u0001与哪个|\u0001与哪件|\u0001与哪只|\u0001与哪条|\u0001与哪边|\u0001与谁|\u0001和哪个|\u0001和哪件|\u0001和哪只|\u0001和哪条|\u0001和哪边|\u0001和谁|\u0001或哪个|\u0001或哪件|\u0001或哪只|\u0001或哪条|\u0001或哪边|\u0001或谁|\u0001跟哪个|\u0001跟哪件|\u0001跟哪只|\u0001跟哪条|\u0001跟哪边|\u0001跟谁|\u0001还是哪个|\u0001还是哪件|\u0001还是哪只|\u0001还是哪条|\u0001还是哪边|\u0001还是谁");
            internal static readonly LiteralGuard RushReason = new LiteralGuard("^(?:(?:just |only |i(?:'d like| want| need) )?(?:(?:this|that|the|my|our) )?[,.;!…]+ *(?:hurry|quick|quickly|hurry up|now|make it quick|be quick)[,.;!…]+ *(?:we(?:'re| are) (?:running out of|losing) (?:time|light|daylight|visibility|it)|(?:we|i)(?:'ll| will) (?:lose|miss) (?:the |our |my )?(?:light|daylight|chance|train|window|bus|ride|boat|moment|opportunity|it))(?: (?:soon|in (?:a|one|two|a few) (?:minute|hour|second)s?))?)[.!]?$", 20, "i will lose |i will miss |i'll lose |i'll miss |losing|running out of|we will lose |we will miss |we'll lose |we'll miss ");
            internal static readonly LiteralGuard SoonReport = new LiteralGuard("^(?:(?:等[一]?下|等[一]?会儿?|待会儿?|一会儿?)(?:它|我|你|他|她|)?(?:(?!再|不要|不用|取消|撤|停|换|改|不|算|先|别|等|放弃|放着)[一-龥]){2,9}[,.;!…]+ *?(?:(?!不|撤|停|忘|先|别|等|算|取消|暂停|换|改)[一-龥]){0,7}(?:就|肯定|会)(?:(?!等|停|撤|别|取消|作废|放弃|算了|不要|不必|不用|改|换)[一-龥]){2,9}了)[.!]?$", 20, "\u0001一会|\u0001待会|\u0001等一下|\u0001等一会|\u0001等下|\u0001等会");
            internal static readonly LiteralGuard Commentary = new LiteralGuard("^(?:(?:[, ]*)?我(?:[正还一]?在|刚在|一直在|最近在|正想|刚才在|自己在|打算自己|刚刚在)(?:找|寻找|琢磨|学|学习|练习|考虑|研究|想办法|考虑怎么|准备|等)(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,16}(?:(?:(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,5}|(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,5})(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,8})|(?:[, ]*)?我(?:已经|一直|刚才|刚刚|之前|刚|刚才一直|好像|也)?(?:在|正|还在)?(?:看见|看到|看着|瞧见|听见|听到|目睹|注意到|盯着|见过|发现|看)(?:了|过)?(?:你|他|她|)(?:刚才|已经|正在|在|刚|一直在|又在|上次|刚刚)?(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,9}(?:(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,7}|(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,7})(?:过|了|有一阵|好[久几]|有一会|的时|都快|的时候|已经|又|挺|真|可|没|是)(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,12}|(?:[, ]*)?(?:(?:也|才|倒|本来|一直)?是(?:最|挺|特别|很|非常|比较|尤其|真)(?:难|方便|不容易|容易|麻烦|费劲|好|不好)的(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,6}|(?:给|把|对)?(?:了也|起来|之?后|也?很难|最难|容易|挺难|很难|要花|得到|也会)(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){2,13}|(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,5}(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,6}(?:多[少久大长]|几[个分钟秒张天小时])(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,9}\\?)|(?:[, ]*)?的(?:现在|后来|刚才|之前|一直|今天|已经|又|刚刚|上次|好像)?(?:变|移|挪|掉|落|消失|不见|丢|跑|偏|出|看|歪|松|损|坏|才|还是|也|真|很|是|在)(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){1,15}|(?:[, ]*)?(?:i(?:'ve| have| had| was| am|'m) (?:just |been |still |already |also |recently |busy |currently ){0,2}(?:seen|observing|noticed|watch(?:ed|ing)|looking for|trying|learning|preparing|practicing|practising|figuring out)|i (?:just |already |recently )?(?:saw|watched|heard|helped|remember|remembered|noticed)) (?:(?!(?:please|stop|never|instead|cancel|don't|and|but|now|wait) )[a-z'-]+ ){0,10} (?:a |the |that |this |our |my )?(?: (?:again|earlier|already|today|last night|for (?:a while|ages|hours|days|a bit|minutes|months)|yesterday))?|(?:[, ]*)?(?:(?:it(?:'s| is| was)|that(?:'s| is| was)) (?:very |quite |too |really |so |surprisingly )?(?:difficult|hard|easy|tough|expensive|tricky|impossible|a pain) to  (?:a |the |that |this )?(?: (?:without|with|on|during|at|in) (?:[a-z]{1,17} ){0,4}[a-z]{1,17})?|(?:a|the|this|that)  (?:is|was|looks|seems) (?:really |very )?(?:hard|difficult|easy|impossible|tough) to [a-z]{2,13} (?:even )?(?:after|when|if|once) (?:you|i|they)  it))[.!]?$", 20, " heard| helped| remember| saw|a pain to  |difficult to |easy to |expensive to  |figuring out|hard to |impossible to |learning|looking for|noticed|observing|practicing|practising|preparing|seen|tough to |tricky to  |trying|watched|watching|几个|几分|几天|几小|几张|几时|几秒|几钟|多久|多大|多少|多长|好的|容易的|我|方便的|费劲的|难的|麻烦的|的|之后|也会|也很难|了也|后|容易|很难|得到|挺难|最难|要花|起来");
            internal static readonly LiteralGuard LocatedNote = new LiteralGuard("^(?:(?:就|只有|就只有|好像|这[个只]|[那这]个)?(?:那儿|这儿|这里|那里|旁边|头顶|下面|上面|前面|那里边|边上|旁|后面|身上|那边|下面的|那块)(?:现在|刚才|一直|好像|似乎|好像还|还有|刚刚|居然)?(?:有|没|还在|多了|出现|少了|变成)(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){1,16})[.!]?$", 20, "上面|下面|前面|后面|头顶|旁|身上|边上|这儿|这里|那儿|那块|那边|那里");
            internal static readonly LiteralGuard Titled = new LiteralGuard("^(?:(?:|他|她|我|你|它|有人|人家)?(?:(?!别|取消|算了|请|撤|作废|麻烦|不要|不用|帮我|停下|先停)[一-龥]){0,16}(?:取名|起名|定名|名字|题目|标题|书名|取名叫|起名叫|取名为|叫作|叫做)(?:叫|是|为)?《[^《》]{1,32}》)[.!]?$", 20, "书名《|书名为《|书名叫《|书名是《|取名《|取名为《|取名为为《|取名为叫《|取名为是《|取名叫《|取名叫为《|取名叫叫《|取名叫是《|取名是《|叫作《|叫作为《|叫作叫《|叫作是《|叫做《|叫做为《|叫做叫《|叫做是《|名字《|名字为《|名字叫《|名字是《|定名《|定名为《|定名叫《|定名是《|标题《|标题为《|标题叫《|标题是《|起名《|起名为《|起名叫《|起名叫为《|起名叫叫《|起名叫是《|起名是《|题目《|题目为《|题目叫《|题目是《");
            internal static readonly LiteralGuard DisputedSubject = new LiteralGuard("(?:对象|目标|人选|名字|物品|东西|人)(?:我)?(?:弄|选|说|搞|认|挑)?错(?:了|啦)?[,.;!… ]|\\b(?:got|had|picked|chose|named|gave|said|meant) (?:the |a )?(?:wrong (?:one|target|object|item|name|person)|(?:target|item|object|name|person) wrong)\\b", 20, "item wrong\u0003|name wrong\u0003|object wrong\u0003|person wrong\u0003|target wrong\u0003|wrong |东西|人|名字|对象|物品|目标");
            internal static readonly LiteralGuard RetainNamed = new LiteralGuard("(?:按(?:原计划|之前的计划|刚才说的)处理|stick with (?:the |that |this )?)", 20, "stick with |按之前的计划处理|按刚才说的处理|按原计划处理");
            internal static readonly LiteralGuard ComparePeer = new LiteralGuard("(?:看着也不错|the other  might be a better )", 20, "the other  might be a bett|看着也不错");
            internal static readonly LiteralGuard RevOutcome = new LiteralGuard("^(?:(?:[, ]*)?(?:(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:[把将给]|)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:拿去|拿来|拿去给我|送去|带去)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){1,2})(?:一下|一点|好|起来)?(?:吧|啊|呀|就行)?[,.;!…]+ *(?:(?:别|不要|可别|千万别)(?:又|再)?(?:让[它他她]|把[它他她])?(?:(?:撒|洒|散|掉|摔)(?:满地|一地|到处都是|出来|出去|下来)|(?:磕|碰|撞|弄|摔|打|划|压|磨|烫|砸|挤|撕)(?:坏|伤|碎|破|裂|着|到)|磕|打翻|弄丢|弄湿|洒掉|弄脏|摔倒|滑倒|绊倒|烧焦)(?:了)?[啊呀哦哈]?|(?:别|不要|可别|千万别)让(?:大家|别人|人家|他们|她们|他|她|我|我们|客人|顾客|队友|孩子|大伙儿?|[一二三四五六七八九十两0-9]{1,3}(?:号桌?|桌|排|组|队|位))(?:再|又)?(?:等急|等久|久等|等太久|等太长时间|着急|等烦)(?:了)?[啊呀]?|(?:我|我们|咱们)?(?:等一?下|等一?会儿?|待会儿?|过一会儿?|马上|一会儿?)(?:我|我们|咱们|他们|她们)?就(?:得|要|要拿来|得拿来|需要|要拿去|得拿去)(?:用到?|用上|用得上|用它|用这个)(?:了)?[啊呀]?)|(?:[, ]+)?(?:(?:could|would|can|will) you )?(?:please |just )? (?:(?:the|this|that|my|our) )?(?: for me| first| please)?[,.;!…]+ *(?:(?:don't|do not) let (?:it|that|him|her|them) (?:fall|drop|break|spill|tip over|fall over|slip|get (?:wet|lost|hurt|damaged|cold|dirty|burnt)|wait too long)(?: again)?|(?:don't|do not) keep (?:us|them|me|him|her|everyone) waiting(?: too long)?|(?:i|we|they)(?:'ll| will)? (?:need|have to use) (?:it|that|them) (?:soon|shortly|in a (?:minute|moment|bit)|in (?:two|a few) minutes)))[.!]?$", 20, "do not keep |do not let |don't keep |don't let |i have to use |i need |i will have to use |i will need |i'll have to use |i'll need |they have to use |they need |they will have to use |they will need |they'll have to use |they'll need |we have to use |we need |we will have to use |we will need |we'll have to use |we'll need |不要|别|就得拿去用|就得拿来用|就得用|就要拿去用|就要拿来用|就要用|就需要用");
            internal static readonly LiteralGuard RevDegree = new LiteralGuard("^(?:(?:[, ]*)?(?:(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:[把将给]|)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:拿去|拿来|拿去给我|送去|带去)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){1,2})(?:一下|一点|好|起来)?(?:吧|啊|呀|就行)?[,.;!…]+ *(?:别|不要|可别|千万别)得?(?:太|过于)(?:狠|重|用力|快|深|猛|紧|多|久|高|低|短|长|近|远|薄|厚)了?[啊呀]?|(?:[, ]+)?(?:(?:could|would|can|will) you )?(?:please |just )? (?:(?:the|this|that|my|our) )?(?: for me| first| please)?[,.;!…]+ *(?:but )?(?:don't|do not)  (?:it |that |them )?too (?:hard|much|fast|tightly|deep|high|low|short|long|far|close))[.!]?$", 20, "do not  |don't  |不要太|不要得太|不要得过于|不要过于|别太|别得太|别得过于|别过于");
            internal static readonly LiteralGuard RevRethink = new LiteralGuard("^(?:(?:算了|不对|改主意了|(?:等等|等一?下|等一?等|等一?会儿?|且慢|慢着|先停一下))[,.;!…]+ *(?:还是|改成|改为|换成|那就)?(?:先)?(?:[把将给让][它他她]|[它他她])(?:一下)?(?:更|比较)(?:稳妥?|好|安全|合适|靠谱|保险|省事|划算|方便|快|有用)(?:些|一点)?|(?:等等|等一?下|等一?等|等一?会儿?|且慢|慢着|先停一下)[,.;!…]+ *(?:先|还是|那就|干脆|就|改成)(?:先)?(?:[把将给让][它他她]|[它他她])(?:一下)?算了|(?:等等|等一?下|等一?等|等一?会儿?|且慢|慢着|先停一下)[,.;!…]+ *(?:还是|改成|改为|换成|那就)(?:先)?(?:[把将给让][它他她]|[它他她])(?:一下|一点|好|起来)?(?:吧|啊|呀|就行)?|(?:or )?(?:better yet|better still|even better)[,.;!…]+ *(?:(?:could|would|can|will) you )?(?:please |just )? (?:it|him|her|that|the same one)(?: instead)?|(?:wait|hold on|hang on|on second thought|actually)[,.;!…]+ *(?:instead[, ]+|let's (?:just )?|please ) (?:it|him|her|that|the same one)(?: instead)?)[.!]?$", 20, "\u0001不对|\u0001且慢|\u0001先停一下|\u0001慢着|\u0001改主意了|\u0001等一下|\u0001等一会|\u0001等一等|\u0001等下|\u0001等会|\u0001等等|\u0001算了|better still|better yet|even better|instead|let's |please |将他一下算了|将他算了|将她一下算了|将她算了|将它一下算了|将它算了|把他一下算了|把他算了|把她一下算了|把她算了|把它一下算了|把它算了|给他一下算了|给他算了|给她一下算了|给她算了|给它一下算了|给它算了|让他一下算了|让他算了|让她一下算了|让她算了|让它一下算了|让它算了|他一下算了|他算了|她一下算了|她算了|它一下算了|它算了");
            internal static readonly LiteralGuard RevSetAside = new LiteralGuard("^(?:(?:改|改成|改为|换成)(?:先)?(?:|[把将给])(?:一下|一点|好|起来)?(?:吧|啊|呀|就行)?[,.;!…]+ *(?:先|暂时)?(?:搁|留|放)(?:在|到)?(?:一边|一旁|旁边)(?:吧|就好)?|(?:instead[, ]+|actually[, ]+)?(?:[, ]+)?(?:(?:could|would|can|will) you )?(?:please |just )? (?:(?:the|this|that|my|our) )?(?: for me| first| please)? instead[,.;!…]+ *(?:set|put|leave) (?:(?:the|this|that|my|our) )? (?:aside|to one side|alone)(?: for now)?)[.!]?$", 20, " instead|先搁一旁|先搁一边|先搁到一旁|先搁到一边|先搁到旁边|先搁在一旁|先搁在一边|先搁在旁边|先搁旁边|先放一旁|先放一边|先放到一旁|先放到一边|先放到旁边|先放在一旁|先放在一边|先放在旁边|先放旁边|先留一旁|先留一边|先留到一旁|先留到一边|先留到旁边|先留在一旁|先留在一边|先留在旁边|先留旁边|搁一旁|搁一边|搁到一旁|搁到一边|搁到旁边|搁在一旁|搁在一边|搁在旁边|搁旁边|放一旁|放一边|放到一旁|放到一边|放到旁边|放在一旁|放在一边|放在旁边|放旁边|暂时搁一旁|暂时搁一边|暂时搁到一旁|暂时搁到一边|暂时搁到旁边|暂时搁在一旁|暂时搁在一边|暂时搁在旁边|暂时搁旁边|暂时放一旁|暂时放一边|暂时放到一旁|暂时放到一边|暂时放到旁边|暂时放在一旁|暂时放在一边|暂时放在旁边|暂时放旁边|暂时留一旁|暂时留一边|暂时留到一旁|暂时留到一边|暂时留到旁边|暂时留在一旁|暂时留在一边|暂时留在旁边|暂时留旁边|留一旁|留一边|留到一旁|留到一边|留到旁边|留在一旁|留在一边|留在旁边|留旁边");
            internal static readonly LiteralGuard RevChange = new LiteralGuard("^(?:(?:[, ]*)?(?:(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:[把将给]|)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:拿去|拿来|拿去给我|送去|带去)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){1,2})(?:一下|一点|好|起来)?(?:吧|啊|呀|就行)?[,.;!…]+ *(?:(?:等等|等一?下|等一?等|等一?会儿?|且慢|慢着|先停一下)[,.;!…]+ *)?(?:先|暂时)?(?:别|不要|不用)(?:再)?(?:它|他|她)?了?[,.;!…]+ *(?:还是|改成|改为|换成|那就)(?:先)?(?:|(?:[把将给让][它他她]|[它他她]))(?:一下|一点|好|起来)?(?:吧|啊|呀|就行)?|(?:[, ]+)?(?:(?:could|would|can|will) you )?(?:please |just )? (?:(?:the|this|that|my|our) )?(?: for me| first| please)?[,.;!…]+ *(?:(?:wait|hold on|hang on|on second thought|actually)[,.;!…]+ *)?(?:don't|do not)  (?:it|that|him|her)[,.;!…]+ *(?:(?:could|would|can|will) you )?(?:please |just )? (?:it|him|her|that|the same one) instead)[.!]?$", 20, "do not  |don't  |换成|改为|改成|还是|那就");
            internal static readonly LiteralGuard RevMiss = new LiteralGuard("^(?:(?:(?:actually|on second thought|then|well|no|wait|you know what|never mind)[,.;!…]+ *)?(?:let's |please |just |i think (?:we'll|i'll) )?give (?:it|this|that|that one|this one) a miss(?: for now| today)?)[.!]?$", 20, "give ");
            internal static readonly LiteralGuard RevReverse = new LiteralGuard("^(?:(?:[, ]*)?(?:(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:[把将给]|)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:拿去|拿来|拿去给我|送去|带去)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){1,2})(?:一下|一点|好|起来)?(?:吧|啊|呀|就行)?[,.;!…]+ *(?:(?:等等|等一?下|等一?等|等一?会儿?|且慢|慢着|先停一下)[,.;!…]+ *)?(?:先|暂时)?(?:别|不要|不用)(?:再)?(?:它|他|她)?了?[啊呀吧]?|(?:[, ]+)?(?:(?:could|would|can|will) you )?(?:please |just )? (?:(?:the|this|that|my|our) )?(?: for me| first| please)?[,.;!…]+ *(?:(?:wait|hold on|hang on|on second thought|actually)[,.;!…]+ *)?(?:but )?(?:don't|do not)  (?:it|that|him|her)(?: after all| anymore| again)?)[.!]?$", 20, "do not  |don't  |不用再|不用|不要再|不要|别再|别");
            internal static readonly LiteralGuard RevControl = new LiteralGuard("(?:^| )(?:stop|cancel|abort|withdraw|wait|never mind|don't|do not|not|forget it|hold on)(?: |$)|^(?:先|暂时)?(?:别|不要|不用|先不|暂不)|取消|撤销|算了|停下|等一下|等等|[!?,;…]", 20, "\u0001不用|\u0001不要|\u0001先不|\u0001先先不|\u0001先别|\u0001先暂不|\u0001别|\u0001暂不|\u0001暂时不用|\u0001暂时不要|\u0001暂时先不|\u0001暂时别|\u0001暂时暂不|!|,|;|?|abort|cancel|don't|forget it|hold on|never mind|not|stop|wait|withdraw|…|停下|取消|撤销|等一下|等等|算了");
            internal static readonly LiteralGuard RevOnSignal = new LiteralGuard("^(?:(?:等|等到)我(?:发|给|发出)(?:你)?信号(?:以后|后)?再(?:[, ]*)?(?:(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:[把将给]|)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){0,2}(?:拿去|拿来|拿去给我|送去|带去)|(?:请你?|麻烦你?|帮我|替我|给我|劳驾|赶紧|快点?|现在|先){1,2})(?:一下|一点|好|起来)?(?:吧|啊|呀|就行)?[,.;!…]+ *(?:(?:别|不要|可别|千万别)(?:又|再)?(?:让[它他她]|把[它他她])?(?:(?:撒|洒|散|掉|摔)(?:满地|一地|到处都是|出来|出去|下来)|(?:磕|碰|撞|弄|摔|打|划|压|磨|烫|砸|挤|撕)(?:坏|伤|碎|破|裂|着|到)|磕|打翻|弄丢|弄湿|洒掉|弄脏|摔倒|滑倒|绊倒|烧焦)(?:了)?[啊呀哦哈]?|(?:别|不要|可别|千万别)让(?:大家|别人|人家|他们|她们|他|她|我|我们|客人|顾客|队友|孩子|大伙儿?|[一二三四五六七八九十两0-9]{1,3}(?:号桌?|桌|排|组|队|位))(?:再|又)?(?:等急|等久|久等|等太久|等太长时间|着急|等烦)(?:了)?[啊呀]?|(?:我|我们|咱们)?(?:等一?下|等一?会儿?|待会儿?|过一会儿?|马上|一会儿?)(?:我|我们|咱们|他们|她们)?就(?:得|要|要拿来|得拿来|需要|要拿去|得拿去)(?:用到?|用上|用得上|用它|用这个)(?:了)?[啊呀]?)|(?:[, ]+)?(?:(?:could|would|can|will) you )?(?:please |just )? (?:(?:the|this|that|my|our) )?(?: for me| first| please)? (?:when|if|once) i (?:signal|give (?:you )?the signal)[,.;!…]+ *(?:(?:don't|do not) let (?:it|that|him|her|them) (?:fall|drop|break|spill|tip over|fall over|slip|get (?:wet|lost|hurt|damaged|cold|dirty|burnt)|wait too long)(?: again)?|(?:don't|do not) keep (?:us|them|me|him|her|everyone) waiting(?: too long)?|(?:i|we|they)(?:'ll| will)? (?:need|have to use) (?:it|that|them) (?:soon|shortly|in a (?:minute|moment|bit)|in (?:two|a few) minutes)))[.!]?$", 20, "\u0001等到我发|\u0001等到我给|\u0001等我发|\u0001等我给|signal");
            internal static readonly HashSet<string> Recoverable = new HashSet<string>(StringComparer.Ordinal)
            { "information", "reported", "reported_context", "question", "statement", "factual", "unrelated", "unresolved_name", "modifier", "observed_offer", "unresolved_modifier", "missing_reference", "not_a_commitment", "no_target", "no_action", "unspecified", "conversation", "past", "no_verb", "clause_report", "undecided", "unresolved_reference", "multiple", "alternatives", "pending_choice", "incomplete_repair", "not_a_request", "withdrawn", "negated_request", "clause_stop", "unresolved_scope", "decision", "intent_disagreement", "unseen_landmark" };
            internal static readonly LiteralGuard Polite = new LiteralGuard("\\b(?:please|pls|plz|kindly|go ahead|mind|for me|for us|do me a favor|give me|lemme|get me|i need|i want|we need|we want|would like|i'd like|i'd love|let's|lets|let us|let me|i'll have|i'll take|i'm after|i'd rather|can (?:you|we|i|he|she|it)|could (?:you|we|i|he|she)|would (?:you|ya|it)|will (?:you|ya)|how about|can ya|could ya|go with|pick|choose|try|make (?:that|it)|have (?:the|it|him|her))\\b|请|麻烦|劳驾|拜托|辛苦|替我|帮|给[我咱]|我[想要]|咱们|来[点个一下]|让|要不|不如|能[否给让]|可以[给让]|能不能|行不行|好不好|成不成|就[它他她]", 20, "\u0002can |\u0002choose\u0003|\u0002could |\u0002do me a favor\u0003|\u0002for me\u0003|\u0002for us\u0003|\u0002get me\u0003|\u0002give me\u0003|\u0002go ahead\u0003|\u0002go with\u0003|\u0002have |\u0002how about\u0003|\u0002i need\u0003|\u0002i want\u0003|\u0002i'd like\u0003|\u0002i'd love\u0003|\u0002i'd rather\u0003|\u0002i'll have\u0003|\u0002i'll take\u0003|\u0002i'm after\u0003|\u0002kindly\u0003|\u0002lemme\u0003|\u0002let me\u0003|\u0002let us\u0003|\u0002let's\u0003|\u0002lets\u0003|\u0002make |\u0002mind\u0003|\u0002pick\u0003|\u0002please\u0003|\u0002pls\u0003|\u0002plz\u0003|\u0002try\u0003|\u0002we need\u0003|\u0002we want\u0003|\u0002will y|\u0002would |不如|劳驾|可以给|咱们|好不好|就他|就她|就它|帮|成不成|我想|我要|拜托|替我|来一|来下|来个|来点|给咱|给我|能不能|能否|能给|行不行|要不|让|请|辛苦|麻烦");
            internal static readonly LiteralGuard Imperative = new LiteralGuard("(?:^|[,;!.?…] *)(?:(?:oh|hey|ok|okay|yeah|actually|fine|now|just|then|buddy|next|no|wait|hmm|uh) +|[ ,]*|[那就先再去快给把请嘛好对嗯啊呀哎]+)*(?:[ ,.!?]||下|一下|个|了|吧|起来|走|$)|^[ ,]*(?:就|你|先|再|请|帮我|给我|也|直接)*(?:[.!?]|个|一下|吧|哈|呀|$)", 20, "\u0001|");
            internal static readonly LiteralGuard Closing = new LiteralGuard("(?:吧|呗|嘛|啦|哈|哟|咯|喽|成吗|好[吗嘛]|行[吗不]|就[够行好]|得了|就可以|辛苦了|谢谢|拜托|thanks|thank you|please|now|right away|right now|real quick|will you|would ya|go ahead|after all|yep|yeah|okay)[.!,?~… ]*(?:[.!? ]*)?$", 20, "after all|go ahead|now|okay|please|real quick|right away|thank you|thanks|will you|would ya|yeah|yep|吧|呗|咯|哈|哟|啦|喽|嘛|好吗|就可以|就够|就好|就行|得了|成吗|拜托|行不|行吗|谢谢|辛苦了", 166);
            internal static readonly LiteralGuard Inquiry = new LiteralGuard("\\b(?:why|how|who|what|where|whose|when|which|whether|meant to|supposed to|do you think|i wonder|anyone know|tell me|is that|is it|are we|does|did|do they|didn't|was|were)\\b|怎么|干[嘛吗]|为[什啥]|咋|吗|嘛|行不行|谁|哪里|哪[个儿]|什么时候|几[个次]|是不是|能[不否]|[是的]吧|[?]", 20, "\u0002anyone know\u0003|\u0002are we\u0003|\u0002did\u0003|\u0002didn't\u0003|\u0002do they\u0003|\u0002do you think\u0003|\u0002does\u0003|\u0002how\u0003|\u0002i wonder\u0003|\u0002is it\u0003|\u0002is that\u0003|\u0002meant to\u0003|\u0002supposed to\u0003|\u0002tell me\u0003|\u0002was\u0003|\u0002were\u0003|\u0002what\u0003|\u0002when\u0003|\u0002where\u0003|\u0002whether\u0003|\u0002which\u0003|\u0002who\u0003|\u0002whose\u0003|\u0002why\u0003|?|为什|为啥|什么时候|几个|几次|吗|咋|哪个|哪儿|哪里|嘛|怎么|是不是|是吧|的吧|能不|能否|行不行|谁", 165);
            internal static readonly LiteralGuard Observation = new LiteralGuard("\\b(?:looks?|seems?|feels?|sounds?|smells?|appears?|reminds?|keeps?|love|hates?|cool|great|nice|wow|weird|funny|slow|quick|quickly|kinda|sort of|again and again|every|each|always|usually|often|a bit|a little|too much|so (?:much|many)|pretty|still|rather|different|amazing|cute|better|worse|doesn't|isn't)\\b|好[像看听]|感觉|觉得|真[有是不好像带可够奇厉棒牛漂]|还[挺真是]|有点|有些|挺|太[好快慢大久可奇容]|这么|那么|似乎|可爱|漂亮|真是|好[快慢难厉棒奇大可]|看着|听着|听起来|看起来|怎么回事|都[会在是]|老是|每[次回天]|一直|总是|经常|居然|竟然|明明|有意思|喜欢|没想到|正常吗", 20, "\u0002a bit\u0003|\u0002a little\u0003|\u0002again and again\u0003|\u0002always\u0003|\u0002amazing\u0003|\u0002appear|\u0002better\u0003|\u0002cool\u0003|\u0002cute\u0003|\u0002different\u0003|\u0002doesn't\u0003|\u0002each\u0003|\u0002every\u0003|\u0002feel\u0003|\u0002feels\u0003|\u0002funny\u0003|\u0002great\u0003|\u0002hate\u0003|\u0002hates\u0003|\u0002isn't\u0003|\u0002keep|\u0002kinda\u0003|\u0002look\u0003|\u0002looks\u0003|\u0002love\u0003|\u0002nice\u0003|\u0002often\u0003|\u0002pretty\u0003|\u0002quick\u0003|\u0002quickly\u0003|\u0002rather\u0003|\u0002remind|\u0002seem\u0003|\u0002seems\u0003|\u0002slow\u0003|\u0002smell|\u0002so many\u0003|\u0002so much\u0003|\u0002sort of\u0003|\u0002sound|\u0002still\u0003|\u0002too much\u0003|\u0002usually\u0003|\u0002weird\u0003|\u0002worse\u0003|\u0002wow\u0003|一直|似乎|可爱|听着|听起来|喜欢|太久|太可|太大|太奇|太好|太容|太快|太慢|好像|好厉|好可|好听|好大|好奇|好快|好慢|好棒|好看|好难|居然|怎么回事|总是|感觉|挺|明明|有些|有意思|有点|正常吗|每回|每天|每次|没想到|漂亮|看着|看起来|真不|真像|真厉|真可|真够|真奇|真好|真带|真是|真有|真棒|真漂|真牛|竟然|经常|老是|觉得|还是|还真|这么|那么|都会|都在|都是", 164);
            internal static readonly LiteralGuard Past = new LiteralGuard("\\b(?:yesterday|already|earlier|before|last|yet|again|after|back when|just now|was|were|had|have been|has been|has|been|seen|saw|remember|heard|[a-z]+ed|went|came|did)\\b|[之以]前|刚[才刚]|上[次回一]|[昨前]天|已经|[了过]没|[说听看见做试问记]过|当时|那[会时天]|原来|本来|之前|刚[把给在]|[了过][的就]|完[了后以]|过|了", 20, "\u0002after\u0003|\u0002again\u0003|\u0002already\u0003|\u0002back when\u0003|\u0002been\u0003|\u0002before\u0003|\u0002came\u0003|\u0002did\u0003|\u0002earlier\u0003|\u0002had\u0003|\u0002has\u0003|\u0002has been\u0003|\u0002have been\u0003|\u0002heard\u0003|\u0002just now\u0003|\u0002last\u0003|\u0002remember\u0003|\u0002saw\u0003|\u0002seen\u0003|\u0002was\u0003|\u0002went\u0003|\u0002were\u0003|\u0002yesterday\u0003|\u0002yet\u0003|ed\u0003|上一|上回|上次|之前|了就|了没|了的|以前|做过|刚|前天|原来|听过|完了|完以|完后|已经|当时|昨天|本来|看过|见过|记过|试过|说过|过就|过没|过的|那会|那天|那时|问过|了|过", 163);
            internal static readonly LiteralGuard CommentTail = new LiteralGuard("(?:|).{0,22}(?:那[会时]|[这那]一?[次个段下]|之后|以后|的时候|时[好我就]|完[就那]|[得有]点|[好挺真太]像|真[的是]|其实|感觉|[得的]好|多[久远少]|还[好挺]|就[不没歪]|听[着起]|看[着起]|不错|一点都|也[很不太]|会不会|得[a-z]*很|[不没]太|真|挺|这么|那么|一直|特别|地[很真挺]|[真好蛮太]厉害)|\\b(?:on the last|the last time|last time|whenever|anytime|it was|seems? like|looks? like|sounds? like|feels? like|is the|are the|did the|was the|does the|meant to|supposed to)\\b|.{0,12}\\b(?:is|gets?|seems?|sounds?|was|looks?|feels?|keeps?|came|has|appears?)\\b", 20, "\u0002anytime\u0003|\u0002appear|\u0002are the\u0003|\u0002came\u0003|\u0002did the\u0003|\u0002does the\u0003|\u0002feel\u0003|\u0002feel like\u0003|\u0002feels\u0003|\u0002feels like\u0003|\u0002get\u0003|\u0002gets\u0003|\u0002has\u0003|\u0002is\u0003|\u0002is the\u0003|\u0002it was\u0003|\u0002keep|\u0002last time\u0003|\u0002look\u0003|\u0002look like\u0003|\u0002looks\u0003|\u0002looks like\u0003|\u0002meant to\u0003|\u0002on the last\u0003|\u0002seem\u0003|\u0002seem like\u0003|\u0002seems\u0003|\u0002seems like\u0003|\u0002sound|\u0002supposed to\u0003|\u0002the last time\u0003|\u0002was\u0003|\u0002was the\u0003|\u0002whenever\u0003|一点都|一直|不太|不错|之后|也不|也太|也很|以后|会不会|其实|听着|听起|地很|多久|多少|多远|太像|太厉害|好像|好厉害|完就|完那|就不|就歪|就没|得|感觉|挺|时好|时就|时我|有点|没太|特别|的好|的时候|看着|看起|真|蛮厉害|还好|这一下|这一个|这一次|这一段|这下|这个|这么|这次|这段|那一下|那一个|那一次|那一段|那下|那个|那么|那会|那时|那次|那段");
            internal static readonly LiteralGuard Attributed = new LiteralGuard("\\b(?:said|says?|saying|asking|they|told|allegedly|promised|wrote|called|mentioned|quote|word|message|read|heard|saw|taught|means?|meaning|chat|dialogue)\\b|(?:[他她它谁你们人家]|刚才|之前|).{0,6}(?:说|讲|喊|问|叫|提过)|写着|听说|原话|台词|指令|口令|词儿|消息|字幕|这句话|文本|报错|名字", 20, "\u0002allegedly\u0003|\u0002asking\u0003|\u0002called\u0003|\u0002chat\u0003|\u0002dialogue\u0003|\u0002heard\u0003|\u0002mean\u0003|\u0002meaning\u0003|\u0002means\u0003|\u0002mentioned\u0003|\u0002message\u0003|\u0002promised\u0003|\u0002quote\u0003|\u0002read\u0003|\u0002said\u0003|\u0002saw\u0003|\u0002say\u0003|\u0002saying\u0003|\u0002says\u0003|\u0002taught\u0003|\u0002they\u0003|\u0002told\u0003|\u0002word\u0003|\u0002wrote\u0003|写着|原话|口令|叫|台词|名字|喊|字幕|报错|指令|提过|文本|消息|讲|词儿|说|这句话|问");
            internal static readonly LiteralGuard Future = new LiteralGuard("\\b(?:if|once|when|until|unless|while|later|tomorrow|soon|after|first|before|as soon as|next time|eventually|then|only if|maybe|perhaps|might|would|in case)\\b|如果|假如|万一|等[你我到他她它会]|待会|以后|过会|再[说等做]|的话|就能|才[能会]|要是|之前|先|然后|回头|明天|下次|考虑", 20, "\u0002after\u0003|\u0002as soon as\u0003|\u0002before\u0003|\u0002eventually\u0003|\u0002first\u0003|\u0002if\u0003|\u0002in case\u0003|\u0002later\u0003|\u0002maybe\u0003|\u0002might\u0003|\u0002next time\u0003|\u0002once\u0003|\u0002only if\u0003|\u0002perhaps\u0003|\u0002soon\u0003|\u0002then\u0003|\u0002tomorrow\u0003|\u0002unless\u0003|\u0002until\u0003|\u0002when\u0003|\u0002while\u0003|\u0002would\u0003|万一|下次|之前|以后|假如|先|再做|再等|再说|回头|如果|就能|待会|才会|才能|明天|然后|的话|等他|等会|等你|等到|等她|等它|等我|考虑|要是|过会");
            internal static readonly LiteralGuard Negative = new LiteralGuard("\\b(?:don't|dont|can't|not|won't|isn't|wasn't|nothing|neither|no|none|never|without|except|avoid|unless|instead of|skip)\\b|不|别|甭|没|莫|停|禁止|不用|无需|[取撤]消|除[了非]", 20, "\u0002avoid\u0003|\u0002can't\u0003|\u0002don't\u0003|\u0002dont\u0003|\u0002except\u0003|\u0002instead of\u0003|\u0002isn't\u0003|\u0002neither\u0003|\u0002never\u0003|\u0002no\u0003|\u0002none\u0003|\u0002not\u0003|\u0002nothing\u0003|\u0002skip\u0003|\u0002unless\u0003|\u0002wasn't\u0003|\u0002without\u0003|\u0002won't\u0003|不|停|别|取消|撤消|无需|没|甭|禁止|莫|除了|除非", 174);
            internal static readonly LiteralGuard Stop = new LiteralGuard("\\b(?:stop|revoke|withdraw|abort|cancel|undo|take .{0,24}back|take back|call .{0,24}off|hold|hang on|pause|scratch|forget|drop|ignore|belay|nevermind|never mind|leave|skip|disregard|wait|hold up|scrap|cancelled|changed my mind|my bad|enough|off)\\b|停|别|甭|不用|免了|算[啦了吧]|放弃|作废|不[弄要用了必准许]|撤|等[等下会]|收[回手]|到此为止|取消|先缓|当我没|改主意", 20, "\u0002abort\u0003|\u0002belay\u0003|\u0002call |\u0002cancel\u0003|\u0002cancelled\u0003|\u0002changed my mind\u0003|\u0002disregard\u0003|\u0002drop\u0003|\u0002enough\u0003|\u0002forget\u0003|\u0002hang on\u0003|\u0002hold\u0003|\u0002hold up\u0003|\u0002ignore\u0003|\u0002leave\u0003|\u0002my bad\u0003|\u0002never mind\u0003|\u0002nevermind\u0003|\u0002off\u0003|\u0002pause\u0003|\u0002revoke\u0003|\u0002scrap\u0003|\u0002scratch\u0003|\u0002skip\u0003|\u0002stop\u0003|\u0002undo\u0003|\u0002wait\u0003|\u0002withdraw\u0003|back\u0003|不了|不准|不弄|不必|不用|不要|不许|作废|停|先缓|免了|别|到此为止|取消|当我没|撤|收回|收手|改主意|放弃|甭|等下|等会|等等|算了|算吧|算啦");
            internal static readonly LiteralGuard Edit = new LiteralGuard("\\b(?:actually|wait|other|different|another|change|swap|switch|instead|meant|mean|rather|scratch|hang on|oops|wrong|nope|nah|but|no|sorry|make (?:that|it)|same|as before|after all|take that back|correction|new plan)\\b|换|算了|还是|改|错|反悔|口误|不[对是]|另|等等|[前后]面|重[来新]|刚才|变成|刚刚|说[的岔反漏]|先别|先不|照[原旧]|一样|就[她他它这]", 20, "\u0002actually\u0003|\u0002after all\u0003|\u0002another\u0003|\u0002as before\u0003|\u0002but\u0003|\u0002change\u0003|\u0002correction\u0003|\u0002different\u0003|\u0002hang on\u0003|\u0002instead\u0003|\u0002make |\u0002mean\u0003|\u0002meant\u0003|\u0002nah\u0003|\u0002new plan\u0003|\u0002no\u0003|\u0002nope\u0003|\u0002oops\u0003|\u0002other\u0003|\u0002rather\u0003|\u0002same\u0003|\u0002scratch\u0003|\u0002sorry\u0003|\u0002swap\u0003|\u0002switch\u0003|\u0002take that back\u0003|\u0002wait\u0003|\u0002wrong\u0003|一样|不对|不是|先不|先别|刚刚|刚才|前面|反悔|变成|口误|另|后面|就他|就她|就它|就这|换|改|照原|照旧|等等|算了|说反|说岔|说漏|说的|还是|重新|重来|错");
            internal static readonly LiteralGuard Anaphora = new LiteralGuard("\\b(?:that|it|them|this|one|there|same|again|instead|likewise|both|other|previous|last|he|she|him|her|too|do that|as well|still)\\b|[她他它]|[这那](?:个|种|把|件|儿|里|边|位|份|条|回|次|块|张|只|台|段|次|一)|上[回个]|原来|刚[刚才]|照旧|一样|同[样一]|另[一外]|继续|就[好行]|再来", 20, "\u0002again\u0003|\u0002as well\u0003|\u0002both\u0003|\u0002do that\u0003|\u0002he\u0003|\u0002her\u0003|\u0002him\u0003|\u0002instead\u0003|\u0002it\u0003|\u0002last\u0003|\u0002likewise\u0003|\u0002one\u0003|\u0002other\u0003|\u0002previous\u0003|\u0002same\u0003|\u0002she\u0003|\u0002still\u0003|\u0002that\u0003|\u0002them\u0003|\u0002there\u0003|\u0002this\u0003|\u0002too\u0003|一样|上个|上回|他|再来|刚刚|刚才|原来|另一|另外|同一|同样|她|它|就好|就行|照旧|继续|这一|这个|这件|这份|这位|这儿|这只|这台|这回|这块|这张|这把|这条|这次|这段|这种|这边|这里|那一|那个|那件|那份|那位|那儿|那只|那台|那回|那块|那张|那把|那条|那次|那段|那种|那边|那里", 177);
            internal static readonly LiteralGuard Underspecified = new LiteralGuard("\\b(?:which|neither|any|both|one of|either|or|unsure|some|one|something|somewhere|what if|can't decide|that thing|over there)\\b|哪|[一任]个|那[个边]|这个|[另随]一|两[件个只]|其中|还有|不知|犹豫|或者|还是|随便|挑|选", 20, "\u0002any\u0003|\u0002both\u0003|\u0002can't decide\u0003|\u0002either\u0003|\u0002neither\u0003|\u0002one\u0003|\u0002one of\u0003|\u0002or\u0003|\u0002over there\u0003|\u0002some\u0003|\u0002something\u0003|\u0002somewhere\u0003|\u0002that thing\u0003|\u0002unsure\u0003|\u0002what if\u0003|\u0002which\u0003|一个|不知|两个|两件|两只|任个|其中|另一|哪|或者|挑|犹豫|还是|还有|这个|选|那个|那边|随一|随便");
            internal static readonly LiteralGuard Addressed = new LiteralGuard("|(?:你|[a-z])?(?:帮我|能否|劳烦|请你)|\\b(?:you|ya|we|our|us|me)\\b", 20, "\u0002me\u0003|\u0002our\u0003|\u0002us\u0003|\u0002we\u0003|\u0002ya\u0003|\u0002you\u0003|劳烦|帮我|能否|请你|");
            internal static readonly LiteralGuard PauseDetail = new LiteralGuard("\\b(?:ignore that|scratch that|call (?:it|this|that)(?: [a-z]+)? off|take (?:it|that|this) back|take back .{0,22}(?:request|order|command)|cancel|abort|stop|retract|forget (?:it|that|i)|revoke|don't do it|hold off|hold on|never mind|do nothing|without me)\\b|撤[销掉回消了]?|取消|别[去再弄动做]|停[一下住手着]|收回|不要[做去动]|先不用|打住|别按|先算了|作废|暂停|别管了", 20, "\u0002abort\u0003|\u0002call |\u0002cancel\u0003|\u0002do nothing\u0003|\u0002don't do it\u0003|\u0002forget |\u0002hold off\u0003|\u0002hold on\u0003|\u0002ignore that\u0003|\u0002never mind\u0003|\u0002retract\u0003|\u0002revoke\u0003|\u0002scratch that\u0003|\u0002stop\u0003|\u0002take |\u0002without me\u0003|不要做|不要动|不要去|作废|停一|停下|停住|停手|停着|先不用|先算了|别做|别再|别动|别去|别弄|别按|别管了|取消|打住|撤|收回|暂停");
            internal static readonly LiteralGuard Place = new LiteralGuard("\\b(?:left|leftmost|right|rightmost|nearest|closest|closer|farthest|furthest|further|farther|facing|looking|gaze|pointing|sight|eyes|crosshair|cursor|front|middle|near)\\b|左|右|最近|最远|近[点一的]|远[点一的]|眼前|指[着的]|面前|正前|准星|看[向着的]|视线|旁边|挨着|靠近", 20, "\u0002closer\u0003|\u0002closest\u0003|\u0002crosshair\u0003|\u0002cursor\u0003|\u0002eyes\u0003|\u0002facing\u0003|\u0002farther\u0003|\u0002farthest\u0003|\u0002front\u0003|\u0002further\u0003|\u0002furthest\u0003|\u0002gaze\u0003|\u0002left\u0003|\u0002leftmost\u0003|\u0002looking\u0003|\u0002middle\u0003|\u0002near\u0003|\u0002nearest\u0003|\u0002pointing\u0003|\u0002right\u0003|\u0002rightmost\u0003|\u0002sight\u0003|准星|右|左|指的|指着|挨着|旁边|最近|最远|正前|看向|看的|看着|眼前|视线|近一|近点|近的|远一|远点|远的|靠近|面前", 146);
            internal static readonly LiteralGuard Conditional = new LiteralGuard("\\b(?:unless|if|only when|whenever|as soon as|until|assuming|suppose|provided|depending|once|then|later|tomorrow|next time|in case)\\b|如果|万一|假[设如]|要是|等到|否则|下次|明天|过[一会]|待会|回头|的话|之后再|才[会能]|前提|条件", 20, "\u0002as soon as\u0003|\u0002assuming\u0003|\u0002depending\u0003|\u0002if\u0003|\u0002in case\u0003|\u0002later\u0003|\u0002next time\u0003|\u0002once\u0003|\u0002only when\u0003|\u0002provided\u0003|\u0002suppose\u0003|\u0002then\u0003|\u0002tomorrow\u0003|\u0002unless\u0003|\u0002until\u0003|\u0002whenever\u0003|万一|下次|之后再|假如|假设|前提|否则|回头|如果|待会|才会|才能|明天|条件|的话|等到|要是|过一|过会");
            internal static readonly LiteralGuard Renewal = new LiteralGuard("(?:[,;.?!…]|—)\\s*(?:[, ]*)?(?:|(?:then |now |but |so )?(?:please|let's|could|can|go|try|give|make|do|i'd|i want|just) |[再快请给来帮就让去把改换我先还]||.{0,7})|(?:就|还是|不如|麻烦|换成|改成|给).{0,8}[]", 20, "!|,|.|;|?|—|…|不如|就|换成|改成|给|还是|麻烦");
            internal static readonly LiteralGuard CommandBody = new LiteralGuard("(?:^|[;,.!?…] *)(?:[, ]*)?(?:[请快先替给让把就麻烦帮我咱们来试想要能可不再去好那你劳烦一下]+.{0,6})?[].{0,9}[](?:[吧哈呗嘛呀哦了呢走好下]+|一下|一点|起来|一下子)?(?:[,!.?]|$)|\\b(?:can|could|will|would|mind|i'd like|i need|i want|want you|let's|please|why don't we|how about|okay|go ahead|just|try|for me|lets|help)\\b.{0,26}[]", 20, "\u0002can\u0003|\u0002could\u0003|\u0002for me\u0003|\u0002go ahead\u0003|\u0002help\u0003|\u0002how about\u0003|\u0002i need\u0003|\u0002i want\u0003|\u0002i'd like\u0003|\u0002just\u0003|\u0002let's\u0003|\u0002lets\u0003|\u0002mind\u0003|\u0002okay\u0003|\u0002please\u0003|\u0002try\u0003|\u0002want you\u0003|\u0002why don't we\u0003|\u0002will\u0003|\u0002would\u0003||");
            internal static readonly LiteralGuard Service = new LiteralGuard("\\b(?:can|may|could) i (?:please )?(?:order|have|get|request|see|hear|buy|receive|listen to|borrow)\\b", 20, "\u0002can i |\u0002could i |\u0002may i ");
            internal static readonly LiteralGuard WrongListener = new LiteralGuard("^(?!(?:yes|yeah|yep|yup|hey|hi|hiya|hello|okay|ok|great|cool|sorry|now|alright|well|then|fine|actually|please|right|quick|thanks|wait|oops|hm|hmm|um|uh|oh|aha|no|nope|nah|listen|look|instead|first|next|finally|nice|perfect|sweet|sure|deal|again|stop|so|alrighty|and|but|yo|go|good|done|correction|aww|aw|psst|heyho|huh|ah|quickly|honestly|great|ohh)[!,])[a-z]{2,18}[!,] *(?:please |can you |could you |would you |will you |i need you |kindly |)|^(?:小|老|阿|大)[㐀-鿿]{1,3}[!,] *(?:请|你|现在|帮|麻烦|快|给我|把|让|去|)|^(?!(?:[a-z-]+ )?(?:i|you|we) )(?:[a-z-]+ ){1,2}(?:will|shall|can|would|should|might|is going to) (?:probably |just )?(?: |[.,!?]|$)|^(?:小|老|阿|大)[㐀-鿿]{1,3}(?:将会?|[就也]?会|打算|准备|要[去来])(?:[去给把来]?)?", 20, "\u0001大|\u0001小|\u0001老|\u0001阿|!|,|can |is going to |might |shall |should |will |would ", 134, "AgBCAD4AAAAtAEQAYQB+AGIAfgBjAH4AZAB+AGUAfgBmAH4AZwB+AGgAfgBpAH4AagB+AGsAfgBsAH4AbQB+AG4AfgBvAH4AcAB+AHEAfgByAH4AcwB+AHQAfgB1AH4AdgB+AHcAfgB4AH4AeQB+AHoAfgAnWbwAD1y8AAGAvAA/lrwAAAAAADgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbABEAG0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAPAAAACAAvgAhAPYALAD2AC0ARABhAH4AYgB+AGMAfgBkAH4AZQB+AGYAfgBnAH4AaAB+AGkAfgBqAH4AawB+AGwAfgBtAH4AbgB+AG8AfgBwAH4AcQB+AHIAfgBzAH4AdAB+AHUAfgB2AH4AdwB+AHgAfgB5AH4AegB+AAAABgE2AAAALQBEAGEARABiAEQAYwAaAWQARABlAEQAZgBEAGcARABoAEQAaQBUAWoARABrAEQAbABEAG0AjgFuAEQAbwBEAHAARABxAEQAcgBEAHMAyAF0AEQAdQBEAHYARAB3AAICeABEAHkARAB6AEQADgAAACAA9gBjADwCaQBCAmsARgJwAEoCdwBOAgDg//8SAAYBIQBUAiwAVAJfTm4CGk9yAsZRgAIGXIQCMVxuAlNilAKBiZgCOAAAACAAvgAtAEQAYQCeAmIARABjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAA4AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwARABtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzANgCdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQASA2oARABrAEQAbABEAG0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAvgAtAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwBEAGgATANpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAA4AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkAhgNqAEQAawBEAGwARABtAEQAbgBEAG8AwANwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEAAQAAABhAPoDbwD+AwIAAAAgAAIEAgAAAGkABgQCAAAAbAAKBAQAAABpAA4EbwASBBgAAAAgAFQCYE///7tT//8uXv//61///4pi//+wcxYE2X4aBKmL///3i///u54eBADg//8CAAAAGk9yAgwAAAC7UyIEimIiBGVnIgTZfiIEAOD//wHgJgQCAAAAB1lyAg4AAAAaT3ICu1MiBIpiIgRlZyIE2X4iBADg//8B4CYEAgAAAJd7cgIEAAAAu1NyAmVncgI4AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwARABtAEQAbgAqBG8ARABwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADgAAAAgAGQELQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbABEAG0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAvgAtAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwCcBGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAA4AAAAIAC+AC0ARABhANYEYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwARABtAEQAbgBEAG8AEAVwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbABKBW0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAvgAtAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AIQFdgBEAHcARAB4AEQAeQBEAHoARAACAAAAbgC+BQIAAAB1AMIFAgAAAG4AxgUCAAAAbgDKBQIAAABlAM4FAgAAAGwA0gUCAAAAdQDWBQIAAAAoV///AgAAABFi//8CAAAA5nD//wIAAAAB4CYEAgAAAADg//84AAAAIADaBS0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwARABtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADYAAAAtAEQAYQBEAGIARABjABoBZABEAGUARABmAEQAZwAUBmgARABpAFQBagBEAGsARABsAEQAbQCOAW4ARABvAEQAcABEAHEARAByAEQAcwDIAXQARAB1AEQAdgBEAHcAAgJ4AEQAeQBEAHoARAA4AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABOBmkARABqAEQAawBEAGwARABtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbACIBm0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAvgAtAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AMIGdgBEAHcARAB4AEQAeQBEAHoARAA4AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwAKgRtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbAD8Bm0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAAgAAACAANgcCAAAAbAA6BwIAAABlAD4HAgAAAGQAQgcCAAAAYQBGBwIAAABsAEoHAgAAAGwATgc4AAAALQBEAGEARABiAEQAYwAaAWQARABlAEQAZgBEAGcARABoAEQAaQBUAWoAUgdrAEQAbABEAG0AjgFuAEQAbwBEAHAAjAdxAEQAcgBEAHMAyAF0AEQAdQBEAHYARAB3AAICeABEAHkARAB6AEQAAODGBzgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbABEAG0ARABuAEQAbwDSB3AARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAvgAtAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQAKgR1AEQAdgBEAHcARAB4AEQAeQBEAHoARAA4AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwAKgRtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbAAMCG0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAvgAtAEQAYQBEAGIARABjAEQAZAAqBGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAACAAAAeQBGCAIAAABkAEoIAgAAAGUATggCAAAAbABSCAIAAABzAFYIAgAAACAAWggCAAAAZABeCDgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbABEAG0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBiCHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAvgAtAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAJwIcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAALAAAAIAD//yEA//8sAP//LgD//z8A//84AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkA1ghqAEQAawBEAGwARABtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQAKgRlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbABEAG0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAAgAAAG8AEAkCAAAAIAAUCQIAAABkABgJAgAAAHkAHAkCAAAAZQAgCQIAAAB5ACQJAgAAACAAKAk4AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwARABtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzACwJdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbABEAG0ARABuAEQAbwBmCXAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAvgAtAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4AoAlvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAACAAAAdQDaCQIAAAB5AN4JAgAAACAA4gkCAAAAIAD//wIAAAAgAP//AgAAAG8A5gkCAAAAeQDqCTgAAAAgAL4ALQBEAGEARABiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbABEAG0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AO4JdQBEAHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAvgAtAEQAYQBEAGIAKApjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAA4AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAGIKaABEAGkARABqAEQAawBEAGwARABtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEAAIAAAAgAP//AgAAAG8AnAoCAAAAeQCgCgIAAAB1AKQKAgAAAG8AqAo4AAAAIACsCi0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwARABtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEADgAAAAgAL4ALQBEAGEA5gpiAEQAYwBEAGQARABlAEQAZgBEAGcARABoAEQAaQBEAGoARABrAEQAbABEAG0ARABuAEQAbwBEAHAARABxAEQAcgBEAHMARAB0AEQAdQBEAHYARAB3AEQAeABEAHkARAB6AEQAOAAAACAAIAstAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAACAAAAdQBYCwIAAABvAFwLAgAAACAA//8CAAAAdQBgCzgAAAAtAEQAYQBEAGIARABjABoBZABEAGUARABmAEQAZwBEAGgARABpAFQBagBEAGsARABsAEQAbQCOAW4ARABvAEQAcABEAHEARAByAEQAcwDIAXQARAB1AEQAdgBEAHcAAgJ4AEQAeQBEAHoARAAA4MYHOAAAACAAvgAtAEQAYQBEAGIAZAtjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAA2AAAALQBEAGEARABiAEQAYwAaAWQARABlAEQAZgBEAGcARABoAEQAaQBUAWoARABrAEQAbABEAG0AjgFuAEQAbwBEAHAARABxAEQAcgBEAHMAyAF0AJ4LdQBEAHYARAB3AAICeABEAHkARAB6AEQAAgAAACAA//8CAAAAdQDYCwIAAAAgAP//OAAAACAAvgAtAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsANwLbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQBEAHoARAA4AAAAIAC+AC0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwARABtAEQAbgBEAG8AKgRwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEAAIAAAAgAP//OAAAACAAvgAtAEQAYQBEAGIARABjAEQAZABEAGUARABmAEQAZwBEAGgARABpAEQAagBEAGsARABsAEQAbQBEAG4ARABvAEQAcABEAHEARAByAEQAcwBEAHQARAB1AEQAdgBEAHcARAB4AEQAeQAWDHoARAA4AAAAIACsCi0ARABhAEQAYgBEAGMARABkAEQAZQBEAGYARABnAEQAaABEAGkARABqAEQAawBEAGwARABtAEQAbgBEAG8ARABwAEQAcQBEAHIARABzAEQAdABEAHUARAB2AEQAdwBEAHgARAB5AEQAegBEAA==");
            internal static readonly LiteralGuard AskingPermission = new LiteralGuard("^(?:[, ]*)?(?:(?:may|could|can) i (?:please )? (?:the |that |this |a )?(?: myself)?|我(?:自己)?(?:能|可以|能不能|能否)(?:把|给)?(?:|)(?:一下|这个|这首歌)?[吗么])\\?*$", 20, "can i |could i |may i |我可以|我能|我自己可以|我自己能", 135);
            internal static readonly LiteralGuard Translate = new LiteralGuard("^(?:[, ]*)?(?:(?:please |can you |could you )?(?:translate|repeat|read|parse|explain|rewrite|spell|quote|echo|say|type|print) (?:[a-z ]{0,26}['“‘\\\"]|(?:the |this )(?:phrase|sentence|line|words?)\\b)|(?:请|帮我|麻烦|给我|你能|替我){0,3}(?:翻译|念一?遍|复述|重复|解释|读一?下|拼写|写出)(?:一?下)?(?:这[几个句段条]|[“‘「『'\\\"]|[冒:]))", 20, "", -1, "AgAwACwAAABjADIAZQA4AHAAPgBxAEYAcgBKAHMATgB0AFQAYE9aAJlRXgANWWIALl5mAPVfagD8YnAA/2Z0ANl+eAD7f3wA44mAAPeLhAD7i6IAzZGoALuerAAC4LAAAAAAAAQAAABhAOAAbwDkAAQAAABjAOgAeADsAAYAAABhAPAAbAD0AHIA+AACAAAAdQD8AAIAAABlAAABBAAAAGEACAFwAAwBBAAAAHIAEAF5ABQBAgAAAP2AhAACAAAA+lEYAQIAAADwjxgBAgAAABFihAAEAAAAAE4wAU2QGAECAAAAmVEYAQIAAAARYoQAAgAAABFihAACAAAA0YsYAQIAAADKkRgBHAAAAGBPWgCZUV4ADVliAC5eZgD1X2oA/GJwAP9mdADZfngA+398AOOJgAD3i4QA+4uiAM2RqAC7nqwABAAAAABONAELThgBAgAAAA1ZGAECAAAA5nCEAC4AAAAgALAALACwAGMAMgBlADgAcAA+AHEARgByAEoAcwBOAHQAVABgT1oAmVFeAA1ZYgAuXmYA9V9qAPxicAD/ZnQA2X54APt/fADjiYAA94uEAPuLogDNkagAu56sAAIAAABuADgBAgAAAHUAPAECAAAAaABAAQIAAABwAEQBAgAAAHIASAECAAAAZQBMAQIAAABpAFABAgAAAG8AVAEGAAAAYQBYAXAAXAF3AGABAgAAAHkAZAECAAAAZQBoAQIAAABhAGwBAgAAAHAAcAEWAAAAIgD//ycA//86AP//GCD//xwg//8MMP//DjD//wBOdAELTngBklH//9mPjAECAAAATZAYAQIAAAALThgBAgAAACAAmAECAAAAbACcAQIAAABvAGQBAgAAAGwAoAECAAAAcwCkAQIAAABhAKgBAgAAAG4ArAECAAAAdACwAQIAAABkAGQBAgAAAGUAtAECAAAAcgC4AQIAAAAgALwBAgAAAGwA/AECAAAAbgAAAgIAAABlAGQBAgAAAAtOeAESAAAAIgD//ycA//86AP//GCD//xwg//8MMP//DjD//5JR///Zj4wBCgAAACpO///gUf//5VP//2Fn//+1a///AgAAAHkABAICAAAAZAAIAgIAAABhAAwCAgAAAGUAZAECAAAAcwAQAgIAAAB0AGQBAgAAAGUAZAECAAAAYQAUAgIAAABpABgCPgAAACAAHAIiAP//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bgAkBm8AHAJwABwCcQAcAnIAHAJzABwCdAAcAnUAHAJ2ABwCdwAcAngAHAJ5ABwCegAcAhgg//8cIP//PgAAACAAHAIiAP//JwD//2EAHAJiABwCYwAcAmQAHAJlABwCZgAcAmcAHAJoABwCaQAcAmoAHAJrABwCbAAcAm0AHAJuABwCbwAcAnAAHAJxABwCcgBkBnMAHAJ0ABwCdQAcAnYAHAJ3ABwCeAAcAnkAHAJ6ABwCGCD//xwg//8+AAAAIAAcAiIA//8nAP//YQAcAmIAHAJjABwCZAAcAmUAHAJmABwCZwAcAmgAHAJpABwCagAcAmsAHAJsABwCbQAcAm4ApAZvABwCcAAcAnEAHAJyABwCcwAcAnQAHAJ1ABwCdgAcAncAHAJ4ABwCeQAcAnoAHAIYIP//HCD//z4AAAAgABwCIgD//ycA//9hABwCYgAcAmMAHAJkABwCZQAcAmYAHAJnABwCaAAcAmkAHAJqABwCawAcAmwAHAJtABwCbgAcAm8AHAJwABwCcQAcAnIA5AZzABwCdAAcAnUAHAJ2ABwCdwAcAngAHAJ5ABwCegAcAhgg//8cIP//PgAAACAAHAIiAP//JwD//2EAHAJiABwCYwAcAmQAHAJlAP//ZgAcAmcAHAJoABwCaQAcAmoAHAJrABwCbAAcAm0AHAJuABwCbwAcAnAAHAJxABwCcgAcAnMAHAJ0ABwCdQAcAnYAHAJ3ABwCeAAcAnkAHAJ6ABwCGCD//xwg//8+AAAAIAAcAiIA//8nAP//YQAkB2IAHAJjABwCZAAcAmUAHAJmABwCZwAcAmgAHAJpABwCagAcAmsAHAJsABwCbQAcAm4AHAJvABwCcAAcAnEAHAJyABwCcwAcAnQAHAJ1ABwCdgAcAncAHAJ4ABwCeQAcAnoAHAIYIP//HCD//z4AAAAgABwCIgD//ycA//9hABwCYgAcAmMAHAJkABwCZQAcAmYAHAJnABwCaAAcAmkAHAJqABwCawAcAmwAHAJtABwCbgAcAm8AHAJwABwCcQAcAnIAHAJzABwCdABkB3UAHAJ2ABwCdwAcAngAHAJ5ABwCegAcAhgg//8cIP//PgAAACAAHAIiAP//JwD//2EAHAJiABwCYwAcAmQA//9lABwCZgAcAmcAHAJoABwCaQAcAmoAHAJrABwCbAAcAm0AHAJuABwCbwAcAnAAHAJxABwCcgAcAnMAHAJ0ABwCdQAcAnYAHAJ3ABwCeAAcAnkAHAJ6ABwCGCD//xwg//8+AAAAIAAcAiIA//8nAP//YQAcAmIAHAJjABwCZAAcAmUAHAJmABwCZwAcAmgAHAJpABwCagAcAmsAHAJsABwCbQAcAm4AHAJvABwCcAAcAnEAHAJyABwCcwCkB3QAHAJ1ABwCdgAcAncAHAJ4ABwCeQAcAnoAHAIYIP//HCD//z4AAAAgABwCIgD//ycA//9hABwCYgAcAmMAHAJkABwCZQDkB2YAHAJnABwCaAAcAmkAHAJqABwCawAcAmwAHAJtABwCbgAcAm8AHAJwABwCcQAcAnIAHAJzABwCdAAcAnUAHAJ2ABwCdwAcAngAHAJ5ABwCegAcAhgg//8cIP//PgAAACAAHAIiAP//JwD//2EAHAJiABwCYwAcAmQAHAJlAP//ZgAcAmcAHAJoABwCaQAcAmoAHAJrABwCbAAcAm0AHAJuABwCbwAcAnAAHAJxABwCcgAcAnMAHAJ0ABwCdQAcAnYAHAJ3ABwCeAAcAnkAHAJ6ABwCGCD//xwg//8+AAAAIAAcAiIA//8nAP//YQAcAmIAHAJjABwCZAAcAmUAHAJmABwCZwAcAmgAHAJpABwCagAcAmsAHAJsABwCbQAcAm4AJAhvABwCcAAcAnEAHAJyABwCcwAcAnQAHAJ1ABwCdgAcAncAHAJ4ABwCeQAcAnoAHAIYIP//HCD//z4AAAAgABwCIgD//ycA//9hABwCYgAcAmMAZAhkABwCZQAcAmYAHAJnABwCaAAcAmkAHAJqABwCawAcAmwAHAJtABwCbgAcAm8AHAJwABwCcQAcAnIAHAJzABwCdAAcAnUAHAJ2ABwCdwAcAngAHAJ5ABwCegAcAhgg//8cIP//PgAAACAAHAIiAP//JwD//2EAHAJiABwCYwAcAmQAHAJlAP//ZgAcAmcAHAJoABwCaQAcAmoAHAJrABwCbAAcAm0AHAJuABwCbwAcAnAAHAJxABwCcgAcAnMAHAJ0ABwCdQAcAnYAHAJ3ABwCeAAcAnkAHAJ6ABwCGCD//xwg//8=");
            internal static readonly LiteralGuard LeaveAlone = new LiteralGuard("(?:^|[.!?,;] *)(?:[,! ]*)?(?:(?:[请先把给让]|这个|这件|那个){0,3}(?:暂时|就|先|暂且)?(?:别|不要|不准|不许|不[用要]?)(?:再)?(?:动|碰|管|弄|处理|拿|改)(?:了|吧|啊|啦)?|(?:please )?(?:leave (?:the |that |this |my )? (?:alone|untouched|as is)|(?:don't|do not|never) (?:touch|move|change) (?:the |that |my )?))[.! ~…]*$", 20, "do not |don't |leave |never |不|先不|先别|别|就不|就别|暂且不|暂且别|暂时不|暂时别", 133);
            internal static readonly LiteralGuard EntireOrder = new LiteralGuard("(?:^|[ ,.!?;])(?:(?:i )?(?:cancel|revoke|retract|reject|withdraw|disregard|forget|drop|scrap|abort|scratch|undo|belay|stop|kill|void|take back|call off|ignore|delete) (?:(?:(?:both|all|every|each|either)(?: of (?:my |the )?(?:them|those|these))?|(?:(?:my|our|the|this|that|your|those|these) )?(?:whole |entire |last |previous |current |original |two |earlier )?(?:orders?|commands?|instructions?|moves?|requests?|plans?|actions?|ideas?|proposals?|things?))(?: (?:my |our |these |the )?(?:orders?|requests?|commands?|actions?|instructions?|moves?))?|it all|everything|all of it)|call (?:(?:(?:both|all|every|each|either)(?: of (?:my |the )?(?:them|those|these))?|(?:(?:my|our|the|this|that|your|those|these) )?(?:whole |entire |last |previous |current |original |two |earlier )?(?:orders?|commands?|instructions?|moves?|requests?|plans?|actions?|ideas?|proposals?|things?))(?: (?:my |our |these |the )?(?:orders?|requests?|commands?|actions?|instructions?|moves?))?|it all|everything|all of it) off|take (?:(?:(?:both|all|every|each|either)(?: of (?:my |the )?(?:them|those|these))?|(?:(?:my|our|the|this|that|your|those|these) )?(?:whole |entire |last |previous |current |original |two |earlier )?(?:orders?|commands?|instructions?|moves?|requests?|plans?|actions?|ideas?|proposals?|things?))(?: (?:my |our |these |the )?(?:orders?|requests?|commands?|actions?|instructions?|moves?))?|it all|everything|all of it) back)(?: *(?:, *)?(?:please|thanks|now|for now|sorry|actually|ok|okay))?[?.!,~ …]*$|(?:(?:整[个条段]|所[有说]|两[个条项句次]|上[一个条句]|全[部都]|前后|这[个条句])[^?.!,;]{0,7}(?:撤[销回掉]|作废|取消|取[消回]|别[再去做]|停[下掉止]|不[做算用])|(?:取消|撤[销回掉]|作废|收回|清空|忘掉)(?:上[条句个]|刚[才刚]|这[条句个]|所有|全[部都]|两[条句个]|整个)(?:的|[我的那这条句个]){0,4}(?:命令|操作|指令|请求|要求|安排|计划|动作|任务|建议)?)(?:了|吧|啦|啊|呀|哈)?[?!.,… ]*$", 20, " back|abort |belay |call |cancel |delete |disregard |drop |forget |ignore |kill |reject |retract |revoke |scrap |scratch |stop |undo |void |withdraw |不做|不用|不算|作废|停下|停掉|停止|别做|别再|别去|取回|取消|忘掉|撤回|撤掉|撤销|收回|清空", 137);
            internal static readonly LiteralGuard Deferred = new LiteralGuard("\\b(?:(?:(?<!starts )(?:in|after)|give (?:me|it|them)) (?:a|an|one|two|three|four|five|six|seven|eight|nine|ten|fifteen|twenty|thirty|eleven|twelve|thirteen|fourteen|sixteen|seventeen|eighteen|nineteen|forty|fifty|sixty|half a|half an|a few|a couple(?: of)?|several|some|[0-9]{1,4}(?:\\.[0-9]{1,3})?) (?:more )?(?:secs?|seconds?|mins?|minutes?|hours?|days?|rounds?|turns?|ticks?)|(?:set|save|schedule|reserve|hold|leave|keep) (?:that|this|it|the [a-z]+) (?:for|until|till)(?![^]{0,22})|for (?:the )?(?:next|following|second|third|fourth|fifth|last|final|[0-9]+(?:st|nd|rd|th)) (?:lap|round|level|match|run|game|stage|day|turn|wave|night|time)|after (?:the |my |your |our |his |her |another |that |this )(?:[a-z]+ ){0,3}[a-z]+(?=[. ,!?]*$)|at (?:noon|sunset|daybreak|sunrise|dawn|dusk|midnight|[0-9]{1,2}(?::[0-9]{2}|[ ]?[ap]m))|but (?:only |just )?(?:after|when|once)|the (?:moment|minute|second|instant) (?:the|a|an|we|they|you|it|i|he|she)|not (?:right )?now[, ]+(?:in|after|next|later|wait)|as (?:soon|long) as (?!you can))\\b|(?:时间|日期|时机|点儿)(?:就|先)?[定改放排在]|(?:等到|等[着我你他她它]|待[到我你]|直到|留到|放到|要到|等[一会下]{1,2}再)[^,.?!;]{0,12}(?:[再才能时后]|明[天早晚]|下[一轮次场回]|结束|开[始局])|(?:[零一二两三四五六七八九十半几百0-9]{1,5}(?:秒钟?|分钟?|小时|天|轮|回合|局)半?[以之]?后|等(?:第|到|[一二三四五六七八九十]|提示|信号)[^,.!?;]{0,15}(?:再|才)|(?:正午|中午|日[出落]|黄昏|午[后时]|半夜|凌晨|午夜|明早|今晚|天[亮黑])[^,.!?;]{0,10}再?[]|倒计时[^,.!?;]{0,8}(?:再|才|之后)|下一[场轮局回关天](?:才|再|开始|开局)|改[到在成]明[早天晚])", 20, "\u0002after |\u0002as long as |\u0002as soon as |\u0002at |\u0002but |\u0002for |\u0002give it |\u0002give me |\u0002give them |\u0002in |\u0002not now|\u0002not right now|\u0002the instant |\u0002the minute |\u0002the moment |\u0002the second | for\u0003| till\u0003| until\u0003|下一关再|下一关开始|下一关开局|下一关才|下一回再|下一回开始|下一回开局|下一回才|下一场再|下一场开始|下一场开局|下一场才|下一天再|下一天开始|下一天开局|下一天才|下一局再|下一局开始|下一局开局|下一局才|下一轮再|下一轮开始|下一轮开局|下一轮才|中午|今晚|倒计时|凌晨|分之后|分以后|分半之后|分半以后|分半后|分后|分钟之后|分钟以后|分钟半之后|分钟半以后|分钟半后|分钟后|午后|午夜|午时|半夜|回合之后|回合以后|回合半之后|回合半以后|回合半后|回合后|天之后|天亮|天以后|天半之后|天半以后|天半后|天后|天黑|小时之后|小时以后|小时半之后|小时半以后|小时半后|小时后|局之后|局以后|局半之后|局半以后|局半后|局后|待你|待到|待我|改到明天|改到明晚|改在明天|改在明晚|改成明天|改成明晚|放到|日出|日期先在|日期先定|日期先排|日期先改|日期先放|日期在|日期定|日期就在|日期就定|日期就排|日期就改|日期就放|日期排|日期改|日期放|日落|时机先在|时机先定|时机先排|时机先改|时机先放|时机在|时机定|时机就在|时机就定|时机就排|时机就改|时机就放|时机排|时机改|时机放|时间先在|时间先定|时间先排|时间先改|时间先放|时间在|时间定|时间就在|时间就定|时间就排|时间就改|时间就放|时间排|时间改|时间放|明早|正午|点儿先在|点儿先定|点儿先排|点儿先改|点儿先放|点儿在|点儿定|点儿就在|点儿就定|点儿就排|点儿就改|点儿就放|点儿排|点儿改|点儿放|留到|直到|秒之后|秒以后|秒半之后|秒半以后|秒半后|秒后|秒钟之后|秒钟以后|秒钟半之后|秒钟半以后|秒钟半后|秒钟后|等|要到|轮之后|轮以后|轮半之后|轮半以后|轮半后|轮后|黄昏", 140, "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bgAOCjQAAABhABIKYgASCmMAEgpkABIKZQASCmYAEgpnABIKaAASCmkAEgpqABIKawASCmwAEgptABIKbgASCm8AEgpwABIKcQASCnIAEgpzABIKdAASCnUAEgp2ABIKdwASCngAEgp5ABIKegASCgIAAABhAEoKAgAAAHQATgoCAAAAbgBSCgIAAABuAFYKAgAAAHQAWgoCAAAAIAAeCQIAAAAgAB4JNAAAAGEA//9iAP//YwD//2QA//9lAP//ZgD//2cA//9oAP//aQD//2oA//9rAP//bAD//20A//9uAP//bwD//3AA//9xAP//cgD//3MA//90AP//dQD//3YA//93AP//eAD//3kA//96AP//AgAAACAAHgkCAAAAdABeCgIAAAAgAB4JBAAAAHIAiAdzAGIKAgAAAHIAZgoCAAAAcwBqCgIAAABhAG4KAgAAAGgAcgoCAAAAZQD//wYAAABhAJYEbwB2CncAogQCAAAAYQB6CgIAAABhAH4KBAAAAGEAggplAIYKAgAAAGEAigoCAAAAaQCOCgQAAABvAJIKdQCWCgIAAAB0AJoKBAAAAGkAngp1AKIKAgAAAGEApgoCAAAAdwCqCgIAAABoAAYHAgAAAGQABgcCAAAAaACuCgIAAAAgALIKAgAAAGQA//8CAAAAbADACgIAAABlAMQKAgAAAG4AGAUCAAAAZQDICgQAAAAgAOIEbgAYBQIAAABlAMwKAgAAAGUA0AoCAAAAbAAYBQIAAABuABgFAgAAAGUA1AoCAAAAZgDYCgIAAABuAP//AgAAAGEA3AoCAAAAZQDgCgIAAABhAOQKAgAAACAA6AoCAAAAcgD//wIAAABsAOwKAgAAAHQA8Ao2AAAAIACmB2EAEgpiABIKYwASCmQAEgplABIKZgASCmcAEgpoABIKaQASCmoAEgprABIKbAASCm0AEgpuABIKbwASCnAAEgpxABIKcgASCnMAEgp0ABIKdQASCnYAEgp3ABIKeAASCnkAEgp6ABIKAgAAAG4A9AoCAAAAZQD4CgIAAAB0APgKAgAAAGQA+AoCAAAAaAD8CgIAAAAgAB4JAgAAACAAHgkCAAAAIAAeCQIAAAAgAP//AgAAAGsA//8CAAAAdAD//wIAAABuAAALAgAAAHkA//8CAAAAbQAECwIAAABwAP//AgAAAHYACAsCAAAAdAAMCwIAAABnABALAgAAAHUAFAsCAAAAbgD//wIAAABhABgLAgAAAG0AHAsCAAAAcgAgCwIAAAB2ACQLAgAAAGkAKAsCAAAAaQAqBwwAAABkABYGaAAaBm0ALAtyACQGcwAoBnQALAYCAAAAZQAwCwIAAABuABgFAgAAAG4AGAUCAAAAbgAYBQIAAABlADQLAgAAAG4AGAUCAAAAdAA4CwIAAAB0ADwLAgAAAHgAQAsCAAAAaQBECwIAAABuAFgFAgAAAGwA//8CAAAAaQBICwIAAAB0APgKAgAAACAATAsCAAAAZQBcCwIAAABjAPoGAgAAAGUA//8CAAAAZQBgCwIAAABjAGQLAgAAAGgAaAsCAAAAbgBsCwIAAABnAHALAgAAAGUA//8CAAAAbgD//wIAAABlAP//AgAAAG4AdAsCAAAAaQA6BwIAAAAgAHgLAgAAAG4AGAUCAAAAZQCICwIAAABlAIwLAgAAAHQA//8CAAAAdAD//wIAAABsAP//DgAAAGEA//9oAJALaQD//3MAlAt0AJgLdwCcC3kAoAsCAAAAcgCkCwIAAABsAP//AgAAAGgA//8CAAAAdAD//wIAAABkAP//AgAAAGUA//8CAAAAZwAGBw4AAABkABYGaAAaBm0AHgZvAKgLcgAkBnMAKAZ0ACwGAgAAAHIA//8CAAAAcgD//wIAAABlAP//AgAAAGgArAsCAAAAaACwCwIAAABlAP//AgAAAG8AtAsCAAAAIAAeCQIAAABmABgFAgAAAGUA//8CAAAAZQD//wIAAAB1AP//");
            internal static readonly LiteralGuard Permission = new LiteralGuard("\\b(?:on (?:the )?condition|contingent on|only (?:with|after|upon|if|once|when|in case)|there(?:'s| is) (?:one |a )?(?:catch|condition)|(?:has to|have to|must|needs to) [a-z ]{1,25} first|(?:grant(?:s|ed)?|gives?|gave|have|has|need|needs?|get|got|seeking|without|with) (?:[a-z']+ ){0,3}(?:consent|permission|approval|authorization|the go ahead)|provided that|assuming that)\\b|[.?!,;] *should (?:the|a|an|they|we|it|you|i|he|she) [a-z]{2,}|(?:前提|条件|假设|等到|许可[了吗]|得看|征得|只[要有].{0,10}[才就](?:能|可以|不)|必须先|允许[你我他她])|(?:[若须需得等要]|未经|没[有得])[^.,!?;]{0,7}(?:允许|批准|同意|点头|放行|许可|授权|确认)|(?<![能可])(?:不能|不可以|不许|不准|不得|严禁|禁止|不允许|不应该|暂缓)[^,!.?;]{0,6}(?![^,.?!;]{0,4}[,!?;.] *(?:改|换|请|帮|给|快|再|去|让|把|))", 20, "\u0002assuming that\u0003|\u0002contingent on\u0003|\u0002on condition\u0003|\u0002on the condition\u0003|\u0002only |\u0002provided that\u0003|\u0002there| first\u0003|approval\u0003|authorization\u0003|consent\u0003|permission\u0003|should |the go ahead\u0003|不准|不可以|不应该|不得|不能|不许|严禁|假设|允许|前提|只有|只要|同意|征得|得看|必须先|批准|授权|放行|暂缓|条件|点头|确认|禁止|等到|许可", 139);
            internal static readonly LiteralGuard SelfAction = new LiteralGuard("\\b(?:i(?:'ll| will| want to| can| would rather| prefer to) (?:do|handle|take|try) (?:that|this|it|the [a-z]+) (?:myself|on my own)|my job to |let me (?:do|try) (?:this|it|that) myself|leave (?:it|that|this) to me|(?:you )?(?:just|only) (?:watch|observe|stand by))\\b|(?:留给我|[交让还]给我[来去做弄]|我(?:自[个己](?:[动来去做弄尝试]*|负责[这那]个)|想自己|亲自[去来]?|包[了下]|来就[好行])|你[就先只]?(?:看着|旁观|别管|不用管)(?:就|好|行|吧|啊))", 20, "\u0002leave |\u0002let me |\u0002my job to | myself\u0003| on my own\u0003|observe\u0003|stand by\u0003|watch\u0003|交给我做|交给我去|交给我弄|交给我来|亲自去|亲自来|亲自|你不用管|你先不用管|你先别管|你先旁观|你先看着|你别管|你只不用管|你只别管|你只旁观|你只看着|你就不用管|你就别管|你就旁观|你就看着|你旁观|你看着|包下|包了|来就好|来就行|留给我|自个|自己|让给我做|让给我去|让给我弄|让给我来|还给我做|还给我去|还给我弄|还给我来", 141);
            internal static readonly LiteralGuard MentionOnly = new LiteralGuard("\\b(?:imagine (?:that |if )?(?:we|i|they|you|he|she)|in theory|theoretically|hypothetically|purely (?:as a|for)|say we (?:could|were)|supposing (?:we|i|you)|what if (?:we|i|you) (?:were|had|could)|(?:^|[.!] |the way )you  (?:the |a |that |this )? (?:like|as if|as though))\\b|(?:(?:远看|近看|[看听]到|看[着见]|瞧[着见])你.{0,5}|[](?:的|那|这)[声下段刻会][^;!?]{0,22}(?:[听看]到|听[起上]|好[看听]|[像似]|声音|有点|当时)|[]那(?:一刻|会儿|瞬间|一声)|刚[才刚].{0,20}[]了[吗么]|[]了[吗么].{0,4}刚才)", 20, "\u0002hypothetically\u0003|\u0002imagine |\u0002in theory\u0003|\u0002purely |\u0002say we |\u0002supposing |\u0002theoretically\u0003|\u0002what if |as if\u0003|as though\u0003|like\u0003|刚刚|刚才|听到你|看到你|看着你|看见你|瞧着你|瞧见你|近看你|远看你|的下|的会|的刻|的声|的段|这下|这会|这刻|这声|这段|那一刻|那一声|那下|那会|那刻|那声|那段|那瞬间|的下|的会|的刻|的声|的段|这下|这会|这刻|这声|这段|那一刻|那一声|那下|那会|那刻|那声|那段|那瞬间", 142);
            internal static readonly LiteralGuard Affirm = new LiteralGuard("^(?:[,! ]*)?(?:(?:yes[, ]+|okay[, ]+|please )?(?:(?:go ahead|proceed|go on) with (?:(?:this|that|the|our|my) (?:last |original |previous |prior |earlier |current |same | )?(?:request|order|plan|move|operation|command|instruction|idea)(?: i (?:just )?(?:gave|made|sent))?|it|that)|(?:(?:i'm (?:happy|fine|good|okay) with (?:(?:this|that|the|our|my) (?:last |original |previous |prior |earlier |current |same | )?(?:request|order|plan|move|operation|command|instruction|idea)(?: i (?:just )?(?:gave|made|sent))?|it|that)|(?:(?:this|that|the|our|my) (?:last |original |previous |prior |earlier |current |same | )?(?:request|order|plan|move|operation|command|instruction|idea)(?: i (?:just )?(?:gave|made|sent))?|it|that) (?:still stands|is (?:right|correct|fine))|that was (?:meant|intended) for this (?:one|time|round|turn|stage))[,.!;… ]+)?(?:go (?:for it|ahead)|do (?:it|that)|proceed|let's do (?:it|that)|(?:carry out|continue with|follow|execute) (?:(?:this|that|the|our|my) (?:last |original |previous |prior |earlier |current |same | )?(?:request|order|plan|move|operation|command|instruction|idea)(?: i (?:just )?(?:gave|made|sent))?|it|that)))|(?:(?:好[的啊吧]?|对[啊了]?|是的|没错|我?(?:考虑好|想好|决定好)了)[.,! ]*)?(?:(?:按|照|就按|还是按)(?:刚才|刚刚|前面|上次|刚|刚说|之前)?(?:那[一个条句]|上一?[条个句]|[前上]面(?:提|说)的?|才说的|才的|提的|的|原[先来](?:的)?)(?:命令|任务|指令|要求|安排|计划|动作|请求)?(?:办|做|来|走|执行|继续)(?:吧|啊|就好|就行)?(?:[,.!;… ]+(?:照[常旧办做]|照原计划|按原计划|继续|执行|现在[就去]|原样)(?:去|来|给我|就)?(?:办|做|弄|执行|继续)?(?:就[行好]|吧|了|啊)?)?|(?:刚才|刚刚|前面|上次|刚|刚说|之前)?(?:那[一个条句]|上一?[条个句]|[前上]面(?:提|说)的?|才说的|才的|提的|的|原[先来](?:的)?)(?:命令|任务|指令|要求|安排|计划|动作|请求)?(?:(?:还[是算]?|仍[然旧]?)?算数|没错|照旧|还有效|不变|确定了)?[ ,.!]*(?:照[常旧办做]|照原计划|按原计划|继续|执行|现在[就去]|原样)(?:去|来|给我|就)?(?:办|做|弄|执行|继续)?(?:就[行好]|吧|了|啊)?|(?:号|编号|名字|目标|位置)?(?:已经)?(?:核过|确认|核实|看过|检查过|查过)了[,.!;… ]+(?:刚才|刚刚|前面|上次|刚|刚说|之前)?(?:那[一个条句]|上一?[条个句]|[前上]面(?:提|说)的?|才说的|才的|提的|的|原[先来](?:的)?)(?:命令|任务|指令|要求|安排|计划|动作|请求)?(?:照[常旧办做]|照原计划|按原计划|继续|执行|现在[就去]|原样)(?:去|来|给我|就)?(?:办|做|弄|执行|继续)?(?:就[行好]|吧|了|啊)?|(?:照[常旧办做]|照原计划|按原计划|继续|执行|现在[就去]|原样)(?:去|来|给我|就)?(?:办|做|弄|执行|继续)?(?:就[行好]|吧|了|啊)?(?:就好|就行)))[.!~ ]*$", 20, "carry out |continue with |do it|do that|execute |follow |go ahead|go for it|go on with |let's do |proceed|上一个|上一句|上一条|上个|上句|上条|上面提|上面说|前面提|前面说|原先|原来|原样|就好|就行|执行|按原计划|照做|照办|照原计划|照常|照旧|现在去|现在就|的|继续|那一|那个|那句|那条|位置已经查过了|位置已经核实了|位置已经核过了|位置已经检查过了|位置已经看过了|位置已经确认了|位置查过了|位置核实了|位置核过了|位置检查过了|位置看过了|位置确认了|号已经查过了|号已经核实了|号已经核过了|号已经检查过了|号已经看过了|号已经确认了|号查过了|号核实了|号核过了|号检查过了|号看过了|号确认了|名字已经查过了|名字已经核实了|名字已经核过了|名字已经检查过了|名字已经看过了|名字已经确认了|名字查过了|名字核实了|名字核过了|名字检查过了|名字看过了|名字确认了|已经查过了|已经核实了|已经核过了|已经检查过了|已经看过了|已经确认了|查过了|核实了|核过了|检查过了|目标已经查过了|目标已经核实了|目标已经核过了|目标已经检查过了|目标已经看过了|目标已经确认了|目标查过了|目标核实了|目标核过了|目标检查过了|目标看过了|目标确认了|看过了|确认了|编号已经查过了|编号已经核实了|编号已经核过了|编号已经检查过了|编号已经看过了|编号已经确认了|编号查过了|编号核实了|编号核过了|编号检查过了|编号看过了|编号确认了", 155);
            internal static readonly LiteralGuard SameSubject = new LiteralGuard("^(?:[,! ]*)?(?:(?:好[的啊吧]?|对[啊了]?|是的|没错|我?(?:考虑好|想好|决定好)了)[.,! ]*)?(?:(?:(?:按钮|键|地方|选项|指令|动作|操作)?(?:点|按|选|说|弄|写|打)错了?[,.!;… ]+)?(?:(?:还[是用]|就[用是])(?:[原那这][来个只把件面]的?)?|(?:选对了?|是对的?|没错|对了?|就对了|不用换|不要[变换]|不[变换改]|照旧|保持不变|还是原来那[个件只面把条份位])|(?:别|不用|不要|不必)(?:换|变|改)(?:物体|目标|对象|东西)[ ,]*(?:就对了|不变|没错))(?:[,!. ]*(?:动作|操作)?(?:改[为成用]|换[为成用]|照样|按原计划|就?按刚才的|[还就]是|照旧|就|直接|给它|把它)?[它他她]?(?:一下|就行|就好|好了|吧|啊|了)?)?|(?:same|keep (?:the|that)|stick with the) [,.!;… ]+(?:just |please |instead )? (?:it|that)(?: instead| now)?)[.!~ ]*$", 20, "keep that |keep the |same |stick with the |不必变东西|不必变对象|不必变物体|不必变目标|不必换东西|不必换对象|不必换物体|不必换目标|不必改东西|不必改对象|不必改物体|不必改目标|不用变东西|不用变对象|不用变物体|不用变目标|不用换东西|不用换对象|不用换物体|不用换目标|不用改东西|不用改对象|不用改物体|不用改目标|不要变东西|不要变对象|不要变物体|不要变目标|不要换东西|不要换对象|不要换物体|不要换目标|不要改东西|不要改对象|不要改物体|不要改目标|别变东西|别变对象|别变物体|别变目标|别换东西|别换对象|别换物体|别换目标|别改东西|别改对象|别改物体|别改目标|就是|就用|还是|还用|不变|不换|不改|不用换|不要变|不要换|保持不变|对|就对了|是对|没错|照旧|选对", 156);
            internal static readonly LiteralGuard UndoHalt = new LiteralGuard("^(?:[,! ]*)?(?:(?:(?:cancel (?:that|it)|stop| (?:the )?[.! ]+stop)[,.!;… ]+(?:no[, ]*)?)?(?:(?:undo|retract|withdraw|scratch|cancel) (?:that |the |my )?(?:stop|cancellation|pause|abort)|(?:do not|don't) cancel (?:(?:this|that|the|our|my) (?:last |original |previous |prior |earlier |current |same | )?(?:request|order|plan|move|operation|command|instruction|idea)(?: i (?:just )?(?:gave|made|sent))?|it|that))[,.!;… ]+(?:please )?(?:(?:go (?:for it|ahead)|do (?:it|that)|proceed|let's do (?:it|that)|(?:carry out|continue with|follow|execute) (?:(?:this|that|the|our|my) (?:last |original |previous |prior |earlier |current |same | )?(?:request|order|plan|move|operation|command|instruction|idea)(?: i (?:just )?(?:gave|made|sent))?|it|that))| (?:it|that|(?:the )?)(?: now| after all| instead| please)?)|(?:(?:(?:刚才那条|前一条|上一条)?(?:撤销|取消|停[止下]?)[了吧]?|[把给]?[]{2}[.! ]+停[止下]?)[,.!;… ]+(?:(?:哎|等一?等|不对|等等|慢着)[,.! ]*)?)?(?:(?:撤销|取消|停下|停止)(?:这句话?|这个|那句)?(?:收回|撤回|作废)|(?:收回|撤回|撤销|取消)(?:刚才的?|那句|刚刚的?|这个|那条|那个)?(?:停[字下止]?|取消|撤销|暂停)(?:命令|请求|指令)?|(?:别|不要|不用|不必)(?:撤销|取消)(?:刚才|刚刚|前面|上次|刚|刚说|之前)?(?:那[一个条句]|上一?[条个句]|[前上]面(?:提|说)的?|才说的|才的|提的|的|原[先来](?:的)?)(?:命令|任务|指令|要求|安排|计划|动作|请求)?)[,.!;… ]+(?:照旧|还[是按]|继续|改成|现在|请|重新)(?:[把给让帮]?[]{2}|[把给让]?[他她它]?[他她它]?|照办|执行|做)(?:吧|啊|了)?)[.!~ ]*$", 20, "cancel |retract |scratch |undo |withdraw |停下作废|停下这个作废|停下这句作废|停下这句话作废|停下那句作废|停止作废|停止这个作废|停止这句作废|停止这句话作废|停止那句作废|取消|撤回|撤销|收回", 157);
            internal static readonly LiteralGuard SwitchFrom = new LiteralGuard("^(?:[ ,!]*)?(?:把|将)?(?:换成|改成|换到|换为|换作|改作)(?:吧|啦|呀|啊|好了)?[.!?]*$|^(?:please )?(?:replace|swap|switch|change) (?:the )? (?:with|to|for) (?:the )?[.!]*$", 20, "\u0001change |\u0001please change |\u0001please replace |\u0001please swap |\u0001please switch |\u0001replace |\u0001swap |\u0001switch |换为|换作|换到|换成|改作|改成", 158);
            internal static readonly LiteralGuard Refuse = new LiteralGuard("(?:instead of|rather than|别选|而不[是要])\\s*(?:(?:a|an|the) )?(?:吧|了|呀)?[.!?, ]*$", 20, "instead of|rather than|别选|而不是|而不要", 173);
            internal static readonly LiteralGuard Replacement = new LiteralGuard("(?:不[用要管]?|别|甭|算了|不要|忘掉|等[一等])[^.?!,;]{0,12}[,;] *(?:等[等下会][, ]*)?(?:[, ]*)?(?:快|再|还是|赶紧|给|帮|改|换|就|先|.{0,4}|来|我想|直接|让|把|去|).{0,18}[]|(?:hang on|forget that|scratch that|wait|rather|actually)[,!.? ]+(?:|please |go with|[, ]+)|(?:[,;] *)(?:|.{0,5}).{0,5}(?:才好|才对|才行)", 20, "actually|forget that|hang on|rather|scratch that|wait|不|别|忘掉|才好|才对|才行|甭|等一|等等|算了", 170);
            internal static readonly LiteralGuard Directed = new LiteralGuard("^(?:[,! ]*)?(?:你(?:能|可以|能不能|能否)(?:[帮给]我)?(?:|)(?:这[个件]|这首歌|一次|一下|一点)?[吗么]|(?:能不能|能否|可以|想|能|要不|不如|麻烦|请|帮我|让|给|先|再){1,3}(?:给|让|把)?[^,!?;.]{0,9}(?:一下|下|[呀啊吧嘛了])?(?:吗|么|行不行|可以吗|好不好)|(?:不如|要不)让[它他她]|[它他她]再(?:一次|行吗|行不行|可以吗|好不好)|(?:的)?时候.{0,4}(?:点|些)(?:[哦呀啊哈])?(?:[,!].*)?|(?:please |just |could you |can you )?(?:send|bring|give|put|take|run|cast|add|use|set|make|turn|call|start|play|do) (?:a |the |some |one )? (?:on |in |over |to |from |through |at |for |by |across )?(?:the )?(?: so (?:we|i) can .*)?)[!.?]*$", 20, "add |bring |call |cast |do |give |make |play |put |run |send |set |start |take |turn |use |不如让他|不如让她|不如让它|他再一次|他再行吗|你可以|你能|她再一次|她再行吗|它再一次|它再行吗|要不让他|要不让她|要不让它|一下么|一下可以吗|一下吗|一下好不好|一下行不行|下么|下可以吗|下吗|下好不好|下行不行|么|了么|了可以吗|了吗|了好不好|了行不行|可以吗|吗|吧么|吧可以吗|吧吗|吧好不好|吧行不行|呀么|呀可以吗|呀吗|呀好不好|呀行不行|啊么|啊可以吗|啊吗|啊好不好|啊行不行|嘛么|嘛可以吗|嘛吗|嘛好不好|嘛行不行|好不好|行不行|时候|的时候", 168);
            internal static readonly LiteralGuard PlainCue = new LiteralGuard("(?:^|[,;.!?] *)(?:[,! ]*)?(?:[请把给替帮先你再快去]*这[段次下个][了吧]?|(?:keep|stay) [a-z]+ (?:and|then) .{0,20}|?(?:成[么吗]|行不行|行吗|行不|可以吗|好不好|好吗|可好|一下|吧|呀|哈))[.!?, …]*$", 20, "keep |stay |这下|这个|这次|这段|一下|可以吗|可好|吧|呀|哈|好不好|好吗|成么|成吗|行不|行吗", 162);
            internal static readonly LiteralGuard Afterthought = new LiteralGuard("(?:never (?:seen|heard|knew)|i wish |\\b(?:smell|tastes?|what a|wow|finally|so many|looks?|sounds?|pretty|how come|must be|wild|nice|beautiful|love)\\b|[好真]像|看上去|感觉|真[是好可带美]|[好挺][听看]|好漂亮|居然)", 20, "\u0002beautiful\u0003|\u0002finally\u0003|\u0002how come\u0003|\u0002look\u0003|\u0002looks\u0003|\u0002love\u0003|\u0002must be\u0003|\u0002nice\u0003|\u0002pretty\u0003|\u0002smell\u0003|\u0002so many\u0003|\u0002sound|\u0002taste|\u0002what a\u0003|\u0002wild\u0003|\u0002wow\u0003|i wish |never |好像|好听|好漂亮|好看|居然|感觉|挺听|挺看|看上去|真像|真可|真好|真带|真是|真美", 144);
            internal static readonly LiteralGuard Location = new LiteralGuard("(?:^|[.!?,] *)(?: |please  |let's |can you  |just  |give me |i'd (?:like|love)|have .{0,18}|show me|send .{0,12}|bring .{0,16}|从[左右]|最[左右]|[就把给用选]?[我你](?:的)?[左眼右]|[请给要来让帮想能].{0,6}.{0,6}|[你我]看[着向]|那边|旁边)|(?:crosshairs?|exactly where|where i'm looking|nearest me|closest to me|nearest you|closest to you|furthest from|准星|光标|视线)", 20, "bring |closest to me|closest to you|crosshair|exactly where|furthest from|give me |have |i'd like|i'd love|let's |nearest me|nearest you|send |show me|where i'm looking|从右|从左|你右|你左|你的右|你的左|你的眼|你看向|你看着|你眼|光标|准星|帮|想|我右|我左|我的右|我的左|我的眼|我看向|我看着|我眼|最右|最左|来|给|能|要|视线|让|请| |旁边|那边", 167, "AgBQAEwAAAAhAGoALABqAC4AagA/AGoAYgCkAGMAqABlALAAZgC0AGcAuABoALwAaQDAAGoAxABsAMgAbgDMAHAA0ABzANQAdwDaAM5O3gBgT+QASVHwAMZR9AAxXPgALl7+APNg/gARYuQAimL4AABnAgFlZ/4AKHX4ANl+CAH9gP4AgYn+AMaJEAGpi/4A94v+AAmQ+AAA4BQBAeAYARgAAAAhAGoALABqAC4AagA/AGoAYwAeAWUAsABmALQAbgDMAHcA2gBJUfAAxlH0AMaJEAE4AAAAIABqAGIApABjACQBZwC4AGgAvABpAMAAagDEAGwAyABwANAAcwDUAM5O3gBgT+QAMVz4AC5e/gDzYP4AEWLkAIpi+AAAZwIBZWf+ACh1+ADZfggB/YD+AIGJ/gCpi/4A94v+AAmQ+AAA4BQBAeAYAQIAAAByACgBBgAAAGEALAFsADABcgA0AQIAAAB4ADgBAgAAAHUAPAECAAAAaQBAAQIAAABhAEQBAgAAACcASAECAAAAdQBMAQIAAABlAFABAgAAAGUAVAECAAAAbABYAQQAAABlAFwBaABgAQIAAABoAGQBBAAAAPNT///mXf//CgAAAPNT///mXf//hHZoAQt3cAE8d///AgAAAAdo//8CAAAAH2b//wQAAABgT3YBEWJ2AQIA/gAB4IABBAAAAPNT///mXf//BgD+AGBPdgERYnYBAeCAAQIAAAC/fv//AgAAACAA//8EAAAAwWWEAaOQiAEEAAAAbAAwAXIANAECAAAAYQAsAQIAAABpAIwBAgAAAG4AkAECAAAAbwCUAQIAAABvAJgBAgAAAGEAnAECAAAAcgCgAQIAAAB2AKQBAgAAAHYAqAECAAAAZACsAQIAAABzALABAgAAAHQAtAECAAAAYQC4AQIAAABlALwBAgAAAG4AwAECAAAAbwDEAQIAAABlAMgBBgAAAPNT///mXf//PHf//wQAAAARVP//QHf//wgAAADzU///5l3//4R2aAE8d///AgCAAQDg//8CAAAAuY///wIAAAC5j///AgAAAG4AzAECAAAAIADQAQIAAABzANQBAgAAAHMA2AECAAAAYwDcAQIAAAB0AOABAgAAAGUA5AECAAAAZQDoAQIAAAAgAOwBAgAAAHQA8AECAAAAJwD0AQIAAAByAPgBAgAAAGEA/AECAAAAZAAAAgIAAAB3AAQCAgAAAHIACAICAAAAZwAMAgIAAAB5ABACAgAAAGUAFAICAAAAcwAYAgIAAAB0ABwCAgAAAGgAIAICAAAAIAAkAgIAAAAgACgCAgAAAGwALAICAAAAIAAyAgIAAABzADYCAgAAAGUAOgICAAAAcwA+AgIAAAAgAEICAgAAACAARgICAAAAZQBKAgIAAAAgAE4CAgAAAG8AUgICAAAAcwBWAgIAAABoAFoCAgAAAGwAXgICAAAAZQBiAgIAAABtAGYCAgAoAgDg//8EAAAAaQBqAm8AbgICAAAAAOByAgIAAAAgAP//AgAAAHMAdgICAAAAZQB6AgIAQgIA4P//AgAAAG0AfgICAAAAIACCAgIATgIA4P//AgAAAHUAhgICAAAAdACKAgIAAABhAI4CAgAAAHkAkgICAAAAcwCWAgIAAABlAJoCAgAAAGsAngICAAAAdgCiAgIAAAAgAP//AgAAAHQApgICAAAAIACqAgIAAABlAP//AgAAAGkArgICAAAAIACyAgIAAAAgALYCAgAAAGkAugICAAAAIAC+AgIAAAB0AMICAgAAACAA//8CAAAAZQD//wIAAABlAP//AgAAACAAxgICAAAAAODMAgIAAAAnANACAgAAAADg1AICAAAAdADYAgIAAAByAP//AgAAAHcA3AICAAAAIADgAgQAAABtAOQCeQDoAgIAAAAgAP//AgAAAG0A7AICAAAAIAD//wIAAABvAPACAgAAAGgA9AICAAAAZgD4AgIAAABlAP//AgAAAG8A/AICAAAAIAAAAwIAAAAgAAQDAgAAAGUACgMCAAAAcgAOAwIAAAB1AP//AgAAAGwAEgMEAAAAbQAWA3kAGgMCAAAAcgAeAwIAAABvACIDAgAAAG8AJgMCAAAAZQD//wIAAABvACoDAgAAAGUA//8CAAAAbQD//wIAAABvAC4DAgAAAHUA//8CAAAAawAyAwIAAABpADYDAgAAAG4AOgMCAAAAZwD//w==");
            internal static readonly LiteralGuard Quote = new LiteralGuard("[\"“”‘’《》「」『』]|(?:^| )'(?:[^']+)'(?:[ .!?]|$)|转述|[这那]句话|台词|口令|原话|原文|字幕|字面|意思是|(?:he|she|they|you|i) (?:told|asked|said|wrote)|(?:they|she|he) (?:say|want)s? |[她他]说|我说过|他说的|有人让|我听说", 20, "\"|'|he asked|he said|he say|he told|he want|he wrote|i asked|i said|i told|i wrote|they asked|they said|they say|they told|they want|they wrote|you asked|you said|you told|you wrote|‘|’|“|”|《|》|「|」|『|』|他说|原文|原话|口令|台词|她说|字幕|字面|意思是|我听说|我说过|有人让|转述|这句话|那句话", 132, "AgBAADwAAAAgAHwAIgD//ycAgABoAIIAaQCGAHMAigB0AI4AeQCSABgg//8ZIP//HCD//x0g//8KMP//CzD//www//8NMP//DjD//w8w///WTpYAn1OaAONToADwU6QAeVmoAFdbrAAPYbIAEWK2AAlnvABsj8AA2Y/EAKOQxAA6AAAAIAB8ACIA//9oAIIAaQCGAHMAigB0AI4AeQCSABgg//8ZIP//HCD//x0g//8KMP//CzD//www//8NMP//DjD//w8w///WTpYAn1OaAONToADwU6QAeVmoAFdbrAAPYbIAEWK2AAlnvABsj8AA2Y/EAKOQxAACAAAAJwCAAAAAyAACAAAAZQDMAAIAAAAgANAAAgAAAGgA2gACAAAAaADeAAIAAABvAOIAAgAAAPSL//8EAAAAh2X//92L//8CAAAA5E7//wIAAADNi///AgAAAPSL//8EAAAAVV7//2KX//8CAAAAHWDmAAQAAAAsVOoA9IvuAAIAAAC6TvIAAgAAAPCP//8CAAAA5VP2AAIAyAAnAPoAAgAAACAABAEIAAAAYQAOAXMAEgF0ABYBdwAaAQIAAABlAMwAAgAAAGUAHgECAAAAdQCGAAIAAAAvZv//AgAAAPSL//8CAAAAx4///wIAAACpi///AgAAAN2L//8JAAAAIAD//yEA//8uAP//PwD//wgAAABhAA4BcwAiAXQAFgF3ACYBAgAAAHMALAECAAAAYQAwAQIAAABvADQBAgAAAHIAOAECAAAAeQDMAAIAAABhADwBBAAAAGEAQgFyADgBAgAAAGsARgECAAAAaQBKAQIAAABsAE4BAgAAAG8AUgEEAAAAaQBKAXkAVgECAAAAbgBcAQIAAABlAGABAgAAAGQA//8CAAAAZAD//wIAAAB0AGQBBAAAACAA//9zAGgBAgAAAHQAVgECAAAAZAD//wIAAABlAP//AgAAACAA//8=");
            internal static readonly LiteralGuard StopRequest = new LiteralGuard("(?:^|[ ,!.?])(?:call (?:that|this|the|it)(?: (?:one|||request|command|order|plan|move|action)){0,2} off|take (?:that|this|the|my|it)(?: (?:one|||request|command|order|plan|move|action)){0,2} back|(?:take back|retract|void|withdraw|revoke|undo|cancel|disregard|forget|drop|scratch) (?:my|that|this|the|our|your|it|that last)(?: (?:one|||last|previous|earlier|request|command|order|move|plan|idea|action|bit|part)){0,4}|(?:belay|forget) that|abort mission|stop what you're doing)(?: please| for now| now| would you| ok| okay| yeah| actually| thanks)?[?!. ~]*$|(?:刚刚|刚才|上[条句个]|那[个条句]|刚那[句条]|前[面一])[^.!?,]{0,12}(?:收回|撤[回销掉]|取消|作废|算我没说|不[作算]数|当我没说|别[当照做执行]|不用[了做]|别[弄做]了)[呀啊哦啦吧哈.?!… ]*$", 20, " back|abort mission|belay that|call it|call that|call the|call this|cancel |disregard |drop |forget |retract |revoke |scratch |stop what you're doing|undo |void |withdraw |上个|上句|上条|刚刚|刚才|前一|前面|那个|那句|那条", 136);
            internal static readonly LiteralGuard NegatedStop = new LiteralGuard("(?:no|not|don't|wouldn't|didn't|never|won't|can't|avoid|without|instead of) (?:[a-z]+ ){0,3}(?:cancel|forget|stop|take|retract|revoke|withdraw|drop|scratch|call|undo|disregard)|(?:别|不用|甭|不要|不能|没让|没有|不是)[^.!?;,]{0,6}(?:取[消回]|撤|停|收回|作废)", 20, "call|cancel|disregard|drop|forget|retract|revoke|scratch|stop|take|undo|withdraw|作废|停|取回|取消|撤|收回", 138);
            internal static readonly LiteralGuard Recall = new LiteralGuard("(?:^|[,;.?!] *)(?:i wish (?:it|they|he|she|that|this) (?:would|could) (?:just )?stop [a-z]+ing|never (?:seen|been|had|thought|heard|knew|tried)|i(?:'ve| have)? never (?:seen|heard|tried)|i remember|wait[, ]+there(?:'s| is| are| were| was))|(?:以前|从来|之前|好久).{0,8}(?:没[有见听看试想]|不[知懂])|但愿.{0,9}(?:停|结束|别再)", 20, "i remember|i wish |never |there are|there is|there was|there were|there's|之前|从来|以前|但愿|好久", 143);
            internal static readonly LiteralGuard Report = new LiteralGuard("好[像似].{0,12}(?:刚||).{0,9}(?:[吗吧?]|对不对)|(?:[].{0,14})?(?:[]那[会时]|[]这[段下次]|[]这一[段次下]|[](?:有点|有些|看着|听着|还是挺|还挺|居然|怎么|好像|真|一直|总是|老是|难[道怪])|[完了]就|刚就|[]的时候我|起来[挺真好]|[得的]有点)|(?:刚才|原来|之前|昨天).{0,14}.{0,14}(?:吗|对吧|是吧|好像|咋回事)|(?:^|[ ,])(?:feels? like|sounds? like|looks? like|on (?:the |my )?last|during (?:the |my )?last|meant to|supposed to|last time|whenever|every time|does the |did the |why (?:does|did|is)|what happens|i saw|i heard|ever notice|i love|i hate)\\b|.{0,12}\\b(?:looks?|sounds?|appears?|feels?|gets?|seems?|came|was|were|keeps?|always|used to|has been|makes?)\\b", 20, "\u0002always\u0003|\u0002appear|\u0002came\u0003|\u0002feel\u0003|\u0002feels\u0003|\u0002get\u0003|\u0002gets\u0003|\u0002has been\u0003|\u0002keep|\u0002look\u0003|\u0002looks\u0003|\u0002make|\u0002seem\u0003|\u0002seems\u0003|\u0002sound|\u0002used to\u0003|\u0002was\u0003|\u0002were\u0003|did the |does the |during |ever notice\u0003|every time\u0003|feel like\u0003|feels like\u0003|i hate\u0003|i heard\u0003|i love\u0003|i saw\u0003|last time\u0003|look like\u0003|looks like\u0003|meant to\u0003|on last\u0003|on my last\u0003|on the last\u0003|sound like\u0003|sounds like\u0003|supposed to\u0003|what happens\u0003|whenever\u0003|why did\u0003|why does\u0003|why is\u0003|一直|之前|刚才|刚就|原来|听着|好似|好像|居然|怎么|总是|昨天|有些|有点|看着|真|老是|还挺|还是挺|难怪|难道|了就|完就|的时候我|起来好|起来挺|这一下|这一次|这一段|这下|这次|这段|那会|那时|的时候我|这一下|这一次|这一段|这下|这次|这段|那会|那时", 149);
            internal static readonly LiteralGuard Instruction = new LiteralGuard("\\b(?:please|pls|kindly|could (?:you|we|i)|can (?:you|we|i)|would (?:you|ya)|would you mind|do me a favor|mind if|i(?:'d| would) (?:love|like)|i (?:need|want|could use)|let's|go ahead|how about|go with|instead|turn it|pick the|give me|i'm after|i mean|let me|(?:have|make|get) (?:the|it|him|her))\\b|麻烦|给我|帮我|请|劳驾|替我|我想|要不|不如|想让|再|来[点个]|行不行|可不可以|能不能|能[让给在]|[我咱]们[把去]|[来就]吧|[再给把让]|就[它她他]|[你能]|先[给把来]|[]一下|可以吗|好[吗不好]|[嘛呗呀哈吧]|[,!?.].{0,6}(?:给|把|让)?", 20, "\u0002can i\u0003|\u0002can we\u0003|\u0002can you\u0003|\u0002could |\u0002do me a favor\u0003|\u0002get |\u0002give me\u0003|\u0002go ahead\u0003|\u0002go with\u0003|\u0002have |\u0002how about\u0003|\u0002i could use\u0003|\u0002i mean\u0003|\u0002i need\u0003|\u0002i want\u0003|\u0002i would l|\u0002i'd l|\u0002i'm after\u0003|\u0002instead\u0003|\u0002kindly\u0003|\u0002let me\u0003|\u0002let's\u0003|\u0002make |\u0002mind if\u0003|\u0002pick the\u0003|\u0002please\u0003|\u0002pls\u0003|\u0002turn it\u0003|\u0002would y|不如|你|先来|先|再|再|劳驾|可不可以|可以吗|咱们去|好不|好吗|好好|就他|就吧|就她|就它|帮我|我们去|我想|把|替我|来个|来吧|来点|给|能不能|能在|能|行不行|要不|让|请|麻烦|一下|吧|呀|呗|哈|嘛|一下", 150, "AgACAE4AAAAhAFIALABSAC4AUgA/AFIAYwBaAGQAYABnAGQAaABsAGkAcgBrAHoAbAB+AG0AggBwAIgAdACOAHcAkgANTpYAYE+aAEhRngCNUagAs1KuAO9TsgCxVLgAfVm8ADFcxAAuXs4A82DSABFi1gCKYtwA/2bgAGVn5ADZfuwA/YDyAEyI/gCBiQIBqYvcAPeL//+7ngYBAOAKAQHgGAEGAFIAimIcAdl+HAGpixwBBAAAAGEAIgFvACYBAgAAAG8AKgEGAAAAZQAuAWkAMgFvADYBBAAAAGEAOgFvAD4BBgAAACAAQgEnAEwBbgBSAQIAAABpAFYBAgAAAGUAWgEEAAAAYQBeAWkAYgEEAAAAaQBmAWwAagECAAAAdQBwAQIAAABvAHQBAgAAAIJZ//8CAAAAAOD//wgAAACKYv//ZWf//9l+//8A4P//BAAAAADg//8B4P//AgAAAH6a//8EAAAADU54AeVOfAECAAAA7E6AAQYAAAANTv//F1T//31Z//8IAAAA1k7//ydU//95Wf//g1v//wIAAAARYv//AgAAAKmL//8EAAAA7E6AAfNg//8CAAAAAeD//wIAAAARYv//BgAAACpO//8nVP//uXD//wQAAAARYv//AeD//woAAAANToYBKFf//9l+//+pi///AOD//wIAAAANTooBAgAAAA1O//8CAAAA5nD//wwAAAAATo4BJ1T//0BU//9XVP//yFT//xtW//8CAAAAAE6OAQQAAAAA4P//AeCSAQIAAABuAJYBAgAAAHUAmgECAAAAIACeAQIAAAB0AKIBAgAAAHYApgECAAAAIACqAQIAAAB2ALABAgAAAHcAtAEIAAAAYwC4AW0AvAFuAMABdwDEAQQAAABkAMoBbQDOAQIAAABzANIBAgAAAG4A1gECAAAAdADaAQIAAABrAOABAgAAAG4A5AECAAAAYwDoAQQAAABlAOwBcwD//wIAAAByAPABAgAAAHUA9AECAAAA71P4AQIAAAAXVP//BAAAALtT//+KYv//AgAAAP2A//8CAAAATIj//wIAAAALTv//AgAAAADg//8CAAAAIAD8AQIAAABsAAQCAgAAAG0ACAICAAAAIAAMAgIAAABlABQCBAAAAGEAGAJ3ABwCAgAAAGUAogECAAAAIAAgAgIAAABvACQCAgAAAGUAKAICAAAAZQAsAgQAAABhADACbwA0AgIAAAAgADgCAgAAACAAPAICAAAAdABAAgIAAABkAEQCBAAAACAASAInAEwCAgAAAGUAogECAAAAZABQAgIAAABrAFQCAgAAAGEAWAICAAAAbgBcAgIAAABsAGACAgAAAOVO//8GAAAAaQD//3cAZAJ5AGgCAgAAAGQAbAICAAAAZQBwAgYAAABoAHQCaQB6AnQAfgICAAAAIACCAgIAAABoAIYCAgAAAGkAigICAAAAYQCOAgIAAAB1AJICAgAAAGEAlgICAAAAZQCaAgIAAABuAJ4CAgAAAHUAogICAAAAbACmAgIAAABhAKwCAgAAAGUAsAICAAAAbAC0AgIAAABtALgCAgAAAHMA//8CAAAAIAC8AgIAAAAgAMACAgAAAHMAxAICAAAAIADIAgIAAABkAMwCAgAAAGUA//8CAAAAbwDQAgIAAAAgANQCAgAAACAA3AIEAAAAZQDgAmkA5AICAAAAdAD//wIAAABoAOgCAgAAAG0A7AICAAAAZQDwAgIAAAB0APQCAgAAAGIA+AICAAAAbAD8AgIAAABuAP//AgAAAGQA//8CAAAAdAD//wIAAABsAAADBAAAAGkABANvAAgDAgAAAGYADAMCAAAAYQAQAwIAAAB5AP//AgAAAGUA//8CAAAAaQAUAwIAAAB0ABgDAgAAAGUA//8CAAAAaQAcAwIAAAAgACADAgAAAHUA//8GAAAAaQD//3cAJAN5ACgDAgAAAGEALAMCAAAAcgD//wIAAABtAP//AgAAAGUA//8CAAAAZQD//wIAAABhADADAgAAAGgA//8CAAAAbwA0AwIAAABkADgDAgAAAGQAygECAAAAawA8AwIAAAB2AEADAgAAAHQARAMCAAAAZAD//wIAAABmAP//AgAAAGgASAMCAAAAdAD//wIAAAB5AEwDAgAAAGUA//8CAAAAbwBSAwIAAAAgAFYDAgAAAGQA//8CAAAAdQBaAwIAAAAgAF4DAgAAAGUA//8CAAAAZQD//wIAAABlAGIDAgAAAGUA//8EAAAAYQD//28AZgMCAAAAdQD//wIAAABmAGoDAgAAAHQA//8CAAAAdQBuAwIAAAByAP//AgAAAHUA//8CAAAAYQByAwIAAABzAHYDAgAAAHYAegMCAAAAZQD//wIAAABvAH4DAgAAAHIA//8=");
            internal static readonly LiteralGuard StrongOrder = new LiteralGuard("(?:^|[,.!?;] *)?[, ]*(?: (?:the |my |that |this |a )?|(?:have|make|let) (?:the )? |(?:send|give|put|get|bring|turn|do|add|make|run|try|use|play|take|start|go|throw|show|do|have) .{0,18}[]|(?:help me|please|can you|could you|would you|i(?:'d| would) like) [^.!?]{0,36}[]|[请给把帮让先去快想再能来替劳麻烦直接就]?[把给我让先帮去赶紧马上再来快请想能]{1,7}[^,!?;]{0,7}[]|[]{2}(?:嘛|一下|一下子|下|吧|呗|哈|哦|呀|起来|一下吧|时.{0,3}点)|我想|.{0,4}.{0,5}[吧嘛哈])", 20, "add |bring |can you |could you |do |get |give |go |have |help me |i would like |i'd like |let the  |let  |make |play |please |put |run |send |show |start |take |throw |try |turn |use |would you |上|下|先|再|去|吧|呀|呗|哈|哦|嘛|帮|快|想|我|把|时|来|紧|给|能|让|请|赶|马| a | my | that | the | this | ", 151);
            internal static readonly LiteralGuard Pointer = new LiteralGuard("\\b(?:other|instead|rather|again|still|same|swap|switch|replace|go with|after all|actually|please|pick|make that|that's|it's|do that|try that|try it|yeah|yep|just|deal|this time|how about|meant|now|rather than|correct|too)\\b|[吧呗啦呀哈嘛]|改|换|再|我想|这[件次个把]|轮到|就[他她它]|还是|放[在到]|别的|麻烦|要不|不如|另|这样|照旧|行不行|就好|好[的啊]|后面|才对|才好", 20, "\u0002actually\u0003|\u0002after all\u0003|\u0002again\u0003|\u0002correct\u0003|\u0002deal\u0003|\u0002do that\u0003|\u0002go with\u0003|\u0002how about\u0003|\u0002instead\u0003|\u0002it's\u0003|\u0002just\u0003|\u0002make that\u0003|\u0002meant\u0003|\u0002now\u0003|\u0002other\u0003|\u0002pick\u0003|\u0002please\u0003|\u0002rather\u0003|\u0002rather than\u0003|\u0002replace\u0003|\u0002same\u0003|\u0002still\u0003|\u0002swap\u0003|\u0002switch\u0003|\u0002that's\u0003|\u0002this time\u0003|\u0002too\u0003|\u0002try it\u0003|\u0002try that\u0003|\u0002yeah\u0003|\u0002yep\u0003|不如|再|别的|另|后面|吧|呀|呗|哈|啦|嘛|好啊|好的|就他|就她|就好|就它|我想|才好|才对|换|改|放到|放在|放|照旧|行不行|要不|轮到|还是|这个|这件|这把|这样|这次|麻烦", 145);
            internal static readonly LiteralGuard Background = new LiteralGuard("\\b(?:if (?!that(?:'s| is) (?:ok|okay|fine|alright|all right|possible))|unless|when (?!you (?:get|have) a (?:sec|second|chance|moment))|whenever|as soon as|once (?!more)|provided|assuming|suppose|until|tomorrow|later|next time|in case|what if|rather than|wondering|should (?:i|we)|did|could we maybe|depending|why|what does|tell me|think about|was it|about to|am i|who|whose|where(?! i'm looking)|would it|whether|on my own|myself|my turn|i can|i'm going to|i'll do)\\b|如果|要是|才[能会]|万一|假[设如]|等[我你到]|[再想]想|下次|待会|回头|以后|[之然以]后再|明天|之前|除非|的话|要不要|[谁啥哪]|为什|怎么|我自己|我来|不用你|我[去会能在]|帮我问|告诉我|[能可]不[能可]先不|还没想", 20, "\u0002about to\u0003|\u0002am i\u0003|\u0002as soon as\u0003|\u0002assuming\u0003|\u0002could we maybe\u0003|\u0002depending\u0003|\u0002did\u0003|\u0002i can\u0003|\u0002i'll do\u0003|\u0002i'm going to\u0003|\u0002if |\u0002in case\u0003|\u0002later\u0003|\u0002my turn\u0003|\u0002myself\u0003|\u0002next time\u0003|\u0002on my own\u0003|\u0002once |\u0002provided\u0003|\u0002rather than\u0003|\u0002should |\u0002suppose\u0003|\u0002tell me\u0003|\u0002think about\u0003|\u0002tomorrow\u0003|\u0002unless\u0003|\u0002until\u0003|\u0002was it\u0003|\u0002what does\u0003|\u0002what if\u0003|\u0002when |\u0002whenever\u0003|\u0002where\u0003|\u0002whether\u0003|\u0002who\u0003|\u0002whose\u0003|\u0002why\u0003|\u0002wondering\u0003|\u0002would it\u0003|万一|下次|不用你|为什|之前|之后再|以后|假如|假设|再想|可不可先不|可不能先不|告诉我|哪|啥|回头|如果|帮我问|待会|怎么|想想|我会|我去|我在|我来|我能|我自己|才会|才能|明天|然后再|的话|等你|等到|等我|能不可先不|能不能先不|要不要|要是|谁|还没想|除非", 160, "AgACAFYAAABhAFoAYwBiAGQAZgBpAGwAbAB2AG0AegBuAH4AbwCCAHAAhgByAIoAcwCOAHQAlAB1AJwAdwCgAAdOqAALTqwADU6wADpOtABLTrgA5U6+AEdQwgCNUcgA71PMAEpU0ADqVP//ZVX//95W1ACCWdgALl7cAIVf4AAOYOQA82DIABFi6ABNYvYADmb8ADZxAAGEdgQBSXsIAf2AzACBiRABAYz//9iPFgFklhoBBgAAAGIAHgFtACIBcwAmAQIAAABvACwBBAAAAGUAMAFpADQBCAAAACAAOAEnADwBZgBCAW4ARgECAAAAYQBKAQIAAAB5AE4BAgAAAGUAVAECAAAAbgBYAQIAAAByAF4BAgAAAGEAYgEEAAAAaABmAXUAagEGAAAAZQBuAWgAcgFvAHYBAgAAAG4AegEGAAAAYQCAAWgAhAFvAI4BAgAAAABO//8CAAAAIWv//wIAAAAodZQBAgAAAMBO//8EAAAATVL//w5UmAECAAAADlT//wQAAACCWf//vov//wIAAADzYP//AgAAAA1OnAECAAAAyYuiAQIAAAA0Wf//AgAAAJxn//8CAAAAEWKmAQIAAAAaT///AgAAAEhO//8MAAAAGk///7tT//8oV///ZWf///2A///qgaoBBAAAABpP///9gP//AgAAAClZ//8CAAAADlSYAQIAAADdi///BgAAAGBP//8wUv//EWL//wQAAAANTq4BL2b//wIAAAChbLIBAgAAAF6X//8CAAAAbwC2AQIAAAAgALoBBAAAACAAvgFzAMIBAgAAAHUAxgECAAAAcADKAQIAAABkAP//AgAAAGMAzgEEAAAAbADSAW0A1gECAAAAIAD//wIAAAAgANoBAgAAAHQA3gEEAAAAIADiAXMA5gECAAAAeADqAQQAAAAgAO4BYwDyAQIAAABvAPYBAgAAAHQA+gECAAAAbwD+AQIAAABwAAICAgAAAGwABgICAAAAaQAKAgIAAABtAA4CBAAAAGwAEgJ0ABYCAgAAAHMAGgIIAAAAYQAeAmUAIgJvAP//eQD//wQAAABuACoCdQAuAgIAAABgT///AgAAAI1R//8EAAAA71MyAv2AMgICAAAAEWL//wIAAADulf//AgAAAPFd//8CAAAAgYn//wIAAADzYP//AgAAAHUANgICAAAAaQD//wIAAABzADoCAgAAAHUAPgICAAAAbABCAgIAAABlAEYCAgAAAGEASgICAAAAbABOAgIAAAAgAFICAgAAAGMAVgICAAAAZQBaAgIAAAB0AF4CAgAAAGUAYgICAAAAdABmAgIAAABtAGoCAgAAAGUAbgICAAAAdgByAgIAAABoAHYCAgAAAHUAegICAAAAcAB+AgIAAABsAIICAgAAAG4AhgICAAAAbwCKAgIAAABlAI4CAgAAAGkAkgICAAAAIACWAgIAAAB0AJoCBgAAAG4AngJyAKQCdACoAgIAAABkAKwCAgAAAGwAsAICAAAASFG0AgIAAAB0ALgCAgAAAG8AvAICAAAAbQDAAgIAAABkAMQCAgAAAG4AyAICAAAAbgD//wIAAAAgAMwCAgAAAGcA0AICAAAAYQDUAgIAAAByAP//AgAAAHUA2AICAAAAbADcAgIAAAAgAOACAgAAAHkA5AICAAAAIAD//wIAAABpAOgCAgAAAGUA7AICAAAAbADwAgIAAABvAPQCAgAAACAA+AICAAAAawD8AgIAAAByAAADAgAAAHMABAMCAAAAbAD//wIAAABpAAgDAgAAACAADAMEAAAAIAD//2UAEgMCAAAAZQD//wIAAABoABYDAgAAAGUAGgMCAAAAZAAeAwIAAAANTv//AgAAACAAIgMCAAAAbwAmAwIAAABpACoDAgAAACAALgMCAAAAZAAyAwIAAABkADYDAgAAAG8AOgMCAAAAcwA+AwIAAAByAEIDAgAAAGYA//8CAAAAdABGAwIAAAAgAEoDAgAAAGQATgMCAAAAcgBSAwIAAABkAFYDAgAAAHMAWgMCAAAAbQBeAwIAAAAgAGIDAgAAAHIAZgMCAAAAcwD//wIAAAB0AP//BAAAAGQAagNpAG4DAgAAAHYAcgMCAAAAZQB2AwIAAAByAHoDAgAAACAAfgMCAAAAdACCAwIAAABuAIYDAgAAAG4AigMCAAAAdwCOAwIAAABpAJIDAgAAAG8A//8CAAAAaQCWAwIAAABlAP//AgAAAG4A//8CAAAAaQCaAwIAAABvAJ4DAgAAAGUAogMCAAAAIACmAwIAAAAgAKoDAgAAAGUA//8CAAAAZQD//wIAAABhALADAgAAAG8AtAMCAAAAbwC4AwIAAABmAP//AgAAAGUAvAMCAAAAcgD//wIAAABpAMADAgAAAGkAxAMCAAAAbwD//wIAAAAgAMgDAgAAAGcA//8CAAAAZQDMAwIAAABuANADAgAAAG4A1AMCAAAAbQDYAwIAAAB3ANwDAgAAAGQA//8CAAAAdADgAwQAAABpAP//dwDkAwIAAABiAOgDAgAAAHcA//8CAAAAZQDsAwIAAAByAP//AgAAAG4A8AMCAAAAdAD//wIAAABhAPQDAgAAACAA+AMCAAAAZwD//wIAAABnAPwDAgAAAGUA//8CAAAAbgD//wIAAABoAAAEAgAAAGUA//8CAAAAbwAEBAIAAABzAP//AgAAAGcA//8CAAAAcwD//wIAAABtAAgEAgAAACAADAQCAAAAYQAQBAIAAAB1ABQEAgAAAGEAGAQCAAAAdAAcBAIAAABuAP//AgAAAHQA//8CAAAAeQAgBAIAAABvAP//AgAAAGIAJAQCAAAAZQD//w==");
            internal static readonly LiteralGuard EndsStop = new LiteralGuard("(?:don't|do not|no more|not now|never mind|nevermind|hands off|no thanks|nope|leave it|let it be|skip it|drop it|forget it|hold(?: on| up| off)?|wait|pause|stop|scratch that|cancel(?: it| that)?|ignore (?:that|it)|forget (?:it|that)|i'll do it|i got it|nothing|on second thought|not yet|or|instead of|just kidding|only joking|kidding|sorry|maybe)[.?!,~ …]*$|(?:不[要用对动做了弄]|(?<!行)不行|别[再去动做弄]|先别|别了|不用了|等下|等会|算[啦了]|取消|撤销|停[下住]|我来|保持[原不]|[算免]了吧|回头再说|想想|先放着|开玩笑|没决定|改成|还是|或者|换个|先缓缓)[.?!,~ …]*$", 20, "cancel|do not|don't|drop it|hands off|hold|i got it|i'll do it|instead of|kidding|leave it|let it be|maybe|never mind|nevermind|no thanks|nope|not now|not yet|nothing|on second thought|only joking|or|pause|scratch that|skip it|stop|wait|不了|不做|不动|不对|不弄|不用|不行|不要|保持不|保持原|停下|停住|先别|先放着|先缓缓|免了吧|别了|别做|别再|别动|别去|别弄|取消|回头再说|开玩笑|想想|我来|或者|换个|撤销|改成|没决定|等下|等会|算了|算啦|还是", 161, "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");
            internal static readonly LiteralGuard Negation = new LiteralGuard("(?:\\b(?:don't|not|can't|won't|without|rather than|never|no|cancel|scratch|ignore|leave|stop|wait|avoid|hold|hang on|forget|skip|neither|nope|no longer|nothing|but|instead of|except)\\b|别|甭|不要|不能|没[有要让]|不[给想用要是做去许再准]|\\b(?:decline|abort|withdraw)\\b|取消|撤|去掉|停|等等|算[啦了]|不管)", 20, "\u0002abort\u0003|\u0002avoid\u0003|\u0002but\u0003|\u0002can't\u0003|\u0002cancel\u0003|\u0002decline\u0003|\u0002don't\u0003|\u0002except\u0003|\u0002forget\u0003|\u0002hang on\u0003|\u0002hold\u0003|\u0002ignore\u0003|\u0002instead of\u0003|\u0002leave\u0003|\u0002neither\u0003|\u0002never\u0003|\u0002no\u0003|\u0002no longer\u0003|\u0002nope\u0003|\u0002not\u0003|\u0002nothing\u0003|\u0002rather than\u0003|\u0002scratch\u0003|\u0002skip\u0003|\u0002stop\u0003|\u0002wait\u0003|\u0002withdraw\u0003|\u0002without\u0003|\u0002won't\u0003|不|停|别|去掉|取消|撤|没有|没要|没让|甭|等等|算了|算啦", 154);
            internal static readonly LiteralGuard Resume = new LiteralGuard("(?:^|[,.;!?] *)(?:(?:no|nah|whoops|okay|ok|sorry|wait|actually|hang on|never mind|forget that|stop|scratch that)[ ,.!?]+)+(?:let's |just |now )?(?:|try |please |can you |go |make |[a-z]+ the )|(?:[,.;?!] *|[但就后])(?:[, ]*)?(?:还是|改|换|再|赶紧|快|直接|给|帮|把|让|我想|就|先|请|试试).{0,10}[]|(?:算[了啦]|[你我]说错[了啦]?)[, ]*(?:还是|改|换|给|帮|来|放|).{0,8}[]|(?:i|we) (?:don't|do not) think .{0,55}[.!?,] *(?:just |let's )?(?:try||go with|pick)\\b|skip .{1,30} (?:and|just|then) .{0,12}", 20, "actually|forget that|hang on|i don't think |nah|never mind|no|ok|scratch that|skip |sorry|stop|wait|we don't think |whoops|你说错|先|再|就|帮|快|我想|我说错|把|换|改|直接|算了|算啦|给|让|试试|请|赶紧|还是", 171);
            internal static readonly LiteralGuard Parameter = new LiteralGuard("(?:[,.!?] *)(?:nothing (?:crazy|special|fancy|else)|leave (?:the |its |her |his )?[a-z]+ (?:empty|alone|as they are|untouched)|don't (?:rush|worry|mind)|not too [a-z]+)|(?:别的|其[他它]).{0,5}(?:等|不管|先放)|[不没]太.{0,2}(?:听|看)|没(?:怎么)?[看听][清到见]", 20, "don't |leave |not too |nothing |不太|其他|其它|别的|没听到|没听清|没听见|没太|没怎么听到|没怎么听清|没怎么听见|没怎么看到|没怎么看清|没怎么看见|没看到|没看清|没看见", 172);
            internal static readonly LiteralGuard Previous = new LiteralGuard("\\b(?:same (?:one|thing|deal|as|[a-z]+ (?:but )?(?:on|for|at))|the other|that other|i meant|instead|use (?:that|this)|again|this time|go with|change to|also|too|pick|now|just|can (?:he|she|it)|there|that one|for (?:him|her|it)|on (?:it|the)|still|it's the|i'm after)\\b|照旧|这[次个件回]|[那这]边|还是|要不|不如|原[来样]|给它|给[她他]|[他她它]再|就[它他她]|[他她它]|再|[吧嘛呗]|改[到成]|换[到成]?|[来放到在]|一样|同样|也是|就|轮到|能给|上[面下]|[说讲][不没]清", 20, "\u0002again\u0003|\u0002also\u0003|\u0002can he\u0003|\u0002can it\u0003|\u0002can she\u0003|\u0002change to\u0003|\u0002for her\u0003|\u0002for him\u0003|\u0002for it\u0003|\u0002go with\u0003|\u0002i meant\u0003|\u0002i'm after\u0003|\u0002instead\u0003|\u0002it's the\u0003|\u0002just\u0003|\u0002now\u0003|\u0002on it\u0003|\u0002on the\u0003|\u0002pick\u0003|\u0002same |\u0002still\u0003|\u0002that one\u0003|\u0002that other\u0003|\u0002the other\u0003|\u0002there\u0003|\u0002this time\u0003|\u0002too\u0003|\u0002use th|一样|上下|上面|不如|也是|他再|他|再|到|原来|原样|同样|在|她再|她|它再|它|就他|就她|就它|就|换|改到|改成|放|来|照旧|给他|给她|给它|能给|要不|讲不清|讲没清|说不清|说没清|轮到|还是|这个|这件|这回|这次|这边|那边|吧|呗|嘛", 175);
            internal static readonly LiteralGuard Other = new LiteralGuard("(?:\\b(?:the|that|this|an) other |另(?:外)?(?:一[个件把只张条份个段])?|换一个|另一个|另外那[个件把只张条份])", 20, "\u0002an other |\u0002that other |\u0002the other |\u0002this other |另一个|另一件|另一份|另一只|另一张|另一把|另一条|另一段|另外一个|另外一件|另外一份|另外一只|另外一张|另外一把|另外一条|另外一段|另外那|另外|另|换一个", 159);
            internal static readonly LiteralGuard Same = new LiteralGuard("(?:原[样来]|照[旧常]|不要[改换]|别[改换]|same (?:one|object|item|target|as)|as before|keep (?:it|that)|leave .{0,12} as it is)", 20, " as it is|as before|keep it|keep that|same as|same item|same object|same one|same target|不要换|不要改|别换|别改|原来|原样|照常|照旧");
            internal static readonly LiteralGuard Correction = new LiteralGuard("(?:\\b(?:instead|rather|actually|nah|but|meant|make that|scratch|no|hang on|instead of|sorry|replace|switch|change|other|on second thought)\\b|先别|别|不[要用]?|还[是行]|不管|换|改|等[一等]|转念|算[啦了]|说错|后[面来]|才[好对]|来着|[了吧],.{0,9})", 20, "\u0002actually\u0003|\u0002but\u0003|\u0002change\u0003|\u0002hang on\u0003|\u0002instead\u0003|\u0002instead of\u0003|\u0002make that\u0003|\u0002meant\u0003|\u0002nah\u0003|\u0002no\u0003|\u0002on second thought\u0003|\u0002other\u0003|\u0002rather\u0003|\u0002replace\u0003|\u0002scratch\u0003|\u0002sorry\u0003|\u0002switch\u0003|不用|不管|不要|不|了,|先别|别|后来|后面|吧,|才好|才对|换|改|来着|等一|等等|算了|算啦|说错|转念|还是|还行", 176);
            internal static readonly LiteralGuard PreferFirst = new LiteralGuard("\\b(?:instead of|rather than|not|skip|leave|ignore) (?:the |a |that |an )?[]|[，, ](?:不[要用是]|别)[]", 20, "\u0002ignore |\u0002instead of |\u0002leave |\u0002not |\u0002rather than |\u0002skip | 不是| 不用| 不要| 别|,不是|,不用|,不要|,别|，不是|，不用|，不要|，别");
            internal static readonly LiteralGuard OtherSide = new LiteralGuard("(?:改成|换成|换到|换个|选|用|要|pick |choose |change .{0,10}to |instead |make (?:it|that) (?:the )?).{0,8}[\\.,!?].{0,10}", 20, "change |choose |instead |make it |make that |pick |换个|换到|换成|改成|用|要|选", 153);
            internal static readonly LiteralGuard OpenChoice = new LiteralGuard("(?:\\b(?:or|between|at random|either|any|both|two|decide|unsure|maybe later|which|whichever|if not|one of|something else|over there|that thing|anything)\\b|[哪几]|或者|随[便机]|其他|两个|两[个件只]|其中|二选一|都[行可要]|再[想说]|还没|不确定|不知|不清楚)", 20, "\u0002any\u0003|\u0002anything\u0003|\u0002at random\u0003|\u0002between\u0003|\u0002both\u0003|\u0002decide\u0003|\u0002either\u0003|\u0002if not\u0003|\u0002maybe later\u0003|\u0002one of\u0003|\u0002or\u0003|\u0002over there\u0003|\u0002something else\u0003|\u0002that thing\u0003|\u0002two\u0003|\u0002unsure\u0003|\u0002which\u0003|\u0002whichever\u0003|不清楚|不知|不确定|两个|两件|两只|二选一|其中|其他|再想|再说|几|哪|或者|还没|都可|都行|都要|随便|随机", 147);
            internal static readonly LiteralGuard Tentative = new LiteralGuard("(?:what about|what if|how about|can we|could (?:i|we|you)|would you|let's|let me|please|i want|i'd like|over there|that thing|能给|能不能|要不|能否|行不行|把那|请|帮忙|就那个|那个.{0,4}行吗)", 20, "can we|could |how about|i want|i'd like|let me|let's|over there|please|that thing|what about|what if|would you|帮忙|把那|能不能|能否|能给|行不行|要不|请|那个", 169);
            internal static readonly LiteralGuard Decided = new LiteralGuard("(?:[.?!,;] *(?:nah|i know|actually|pick|make that|let's|go with|just|no|on second thought)|[,.?!;] *(?:好了|就|还是|选|不对|改|我知道|决定|换成))", 20, "actually|go with|just|let's|make that|nah|no|on second thought|pick|不对|决定|好了|就|我知道|换成|改|还是|选", 152);
            internal static readonly LiteralGuard Point0 = new LiteralGuard("(?:\\b(?:very |far )?left(?:most| side| end)?\\b|(?:最|从)?左[头手边侧起])", 20, "\u0002far left|\u0002left|\u0002very left|左侧|左头|左手|左起|左边");
            internal static readonly LiteralGuard Point1 = new LiteralGuard("(?:\\b(?:very |far )?right(?:most| side| end)?\\b(?! (?:now|where|there|under|by|here|in|at|then|next))|(?:最|从)?右[头手边侧起])", 20, "\u0002far right|\u0002right|\u0002very right|右侧|右头|右手|右起|右边");
            internal static readonly LiteralGuard Point2 = new LiteralGuard("(?:\\b(?:near(?:est)?|closest) (?:to )?you\\b|(?:离你|你身边).{0,4}近)", 20, "\u0002closest |\u0002near |\u0002nearest |你身边|离你");
            internal static readonly LiteralGuard Point3 = new LiteralGuard("(?:\\b(?:furthest|farthest) (?:from )?you\\b|离你.{0,3}远)", 20, "\u0002farthest |\u0002furthest |离你");
            internal static readonly LiteralGuard Point4 = new LiteralGuard("(?:\\b(?:near(?:est)?|closest) (?:to )?me\\b|(?:离我|我身边).{0,4}近)", 20, "\u0002closest |\u0002near |\u0002nearest |我身边|离我");
            internal static readonly LiteralGuard Point5 = new LiteralGuard("(?:\\b(?:furthest|farthest) (?:from )?me\\b|离我.{0,3}远)", 20, "\u0002farthest |\u0002furthest |离我");
            internal static readonly LiteralGuard Point6 = new LiteralGuard("(?:\\b(?:where i'm looking|in my sights|i'm looking at|my crosshairs?|my cursor|i'm pointing at)\\b|(?:我的?)?(?:视线|准星|光标|指[着向]的|正在看的))", 20, "\u0002i'm looking at\u0003|\u0002i'm pointing at\u0003|\u0002in my sights\u0003|\u0002my crosshair|\u0002my cursor\u0003|\u0002where i'm looking\u0003|光标|准星|指向的|指着的|正在看的|视线");
            static readonly LiteralGuard[] Features = { Polite, Imperative, Closing, Inquiry, Observation, Past, CommentTail, Attributed, Future, Negative, Stop, Edit, Anaphora, Underspecified, Addressed, PauseDetail, Place, Conditional, Renewal, CommandBody };
            static readonly LiteralGuard[] Axes = { Point0, Point1, Point2, Point3, Point4, Point5, Point6 };

            internal static double[] Scores(string line, int phase, bool shared)
            {
                var encoded = new StringBuilder(line, line.Length+Features.Length+1).Append('\ue0ff');
                for (int i=0; i<Features.Length; ++i)
                    if (Features[i].IsMatch(line)) encoded.Append((char)(0xe100+i));
                return CommitmentHead.Shared.Scores(encoded.ToString(),phase,shared);
            }

            internal static int Direction(string line)
            {
                int result = -1;
                for (int i=0; i<Axes.Length; ++i)
                {
                    if (!Axes[i].IsMatch(line)) continue;
                    if (result != -1) return -1;
                    result = i;
                }
                return result;
            }

            // A common category can be listed for both objects in one locale
            // but only for one of them in another. Never expand a permission.
            internal static bool PartialName(Span hit, TurnContext frame)
            {
                string token = hit.Alias;
                if (hit.Ids.Count != 1 || token.Length < 2 || token[0] < 0x3400 || token[0] > 0x9fff)
                    return false;
                string id = hit.Ids.First();
                foreach (var item in frame.Items)
                {
                    if (item.Id == id || !item.LiteralNames.Any(a=>a.Length>token.Length &&
                        a.EndsWith(token,StringComparison.Ordinal))) continue;
                    foreach (var selected in frame.Items)
                    {
                        if (selected.Id != id || !selected.LiteralNames.Any(a=>a.Length>token.Length &&
                            a.EndsWith(token,StringComparison.Ordinal))) continue;
                        foreach (var name in item.LiteralNames)
                            if (name.Length > 1 && name[0]>='a' && name[0]<='z' &&
                                selected.LiteralNames.Contains(name)) return true;
                    }
                }
                return false;
            }
        }

        // A mention, rejected target or disallowed action cannot be selected
        // by the repair itself. Validate every new pair against the same frame.
        bool PriorAlias(Match match,string prior)
        {
            if (!match.Success || prior == "") return false;
            string part = match.Groups[1].Value;
            if (part == "" && match.Groups.Count > 2) part = match.Groups[2].Value;
            if (part == "") return false;
            bool known = false;
            foreach (var word in vocabulary)
            {
                if (word.role != Verb || !word.alias.Contains(part)) continue;
                if (word.key != prior) return false;
                known = true;
            }
            return known;
        }

        Result ClarifiedEdit(Result prior, Utterance u, string text, TurnContext frame,
                             long tick, string offered, string subject)
        {
            int n = u.Names.Count, v = u.Actions.Count;
            if (v > 2 || n > 2 || prior.Route == "preview" || prior.Route == "stale" ||
                prior.Reason == "timeout" || prior.Reason == "scope_not_verified" ||
                prior.Reason == "missing_selection" || prior.Reason == "alias_collision" ||
                prior.Reason == "requires_event" || prior.Reason == "withdrawn_request" ||
                prior.Reason == "invalid") return null;
            string line = u.Line;
            if (n == 0 && v == 0 && prior.Route == "clarify" && Request.PassiveAside.IsMatch(line))
                return Hold("unrelated","none");
            if (u.Actions.Any(a => a.Ids.Count != 1)) return null;
            bool draft = offered != "" && subject != "";
            if (n == 0 && v <= 1 && (offered != "" || v > 0))
            {
                bool gaze = Request.PlayerGaze.IsMatch(line);
                if (gaze || (v == 1 && Request.AxisCare.IsMatch(line)))
                {
                    int axis = gaze ? 6 : Request.Direction(line);
                    var select = v == 0 ? offered : u.Actions[0].Ids.First();
                    if (axis < 0 || select == "" || (offered != "" && offered != select) ||
                        glossary.Missing(text,frame)) return null;
                    var match = live.Ask(Queries[axis],frame,tick,select);
                    if (match.Route == "preview" && match.Verb == select && match.Reason == Reasons[axis])
                        return new Result(match,Reasons[axis]);
                    live.Invalidate();
                    return null;
                }
            }
            if (n == 1 && v == 1 && u.Collision && u.Names[0].Ids.Count > 1 &&
                (Request.CourtesyChoice.IsMatch(line) || Request.Care.IsMatch(line)))
                return Hold("which_object");
            if (n > 0 && (u.Names[n-1].Ids.Count != 1 || Request.PartialName(u.Names[n-1],frame)))
                return null;
            var target = n == 0 ? subject : u.Names[n-1].Ids.First();
            var op = v == 0 ? offered : u.Actions[v-1].Ids.First();
            if (target == "" || op == "") return null;
            bool proven = false;
            if (n == 2 && !u.Names[0].Ids.Contains(target))
            {
                bool old = draft && u.Names[0].Ids.Contains(subject);
                if (v == 0) proven = (old && Request.LeaveSubject.IsMatch(line)) ||
                                      (!u.Collision && Request.SelfRepair.IsMatch(line));
                if (v == 1 && old) proven = Request.ChangeBoth.IsMatch(line);
                if (v == 2 && !u.Collision && u.Verbs.Count == 1)
                    proven = Request.DirectCorrection.IsMatch(line);
            }
            else if (n == 1 && !u.Collision)
            {
                if (v == 0 && draft && target != subject)
                    proven = Request.NewObject.IsMatch(line);
                if (v == 1)
                {
                    proven = (offered == "" || op == offered) &&
                             (Request.Care.IsMatch(line) || Request.Explicit.IsMatch(line));
                    if (!proven && draft && target != subject && op != offered)
                        proven = Request.ReplaceJob.IsMatch(line);
                    if (!proven && offered != "" && op != offered && (!draft || target == subject))
                        proven = PriorAlias(Request.NamedFragment.Match(line),offered);
                }
            }
            else if (n == 0 && draft)
            {
                if (v == 2 && u.Verbs.Count == 2)
                {
                    if (u.Actions[0].Ids.Contains(offered)) proven = Request.Instead.IsMatch(line);
                    else if (op == offered && Request.KeepFirst.IsMatch(line))
                    {
                        op = u.Actions[0].Ids.First();
                        proven = true;
                    }
                }
                else if (v == 1 && op != offered)
                    proven = Request.Dismiss.IsMatch(line) || PriorAlias(Request.PriorFragment.Match(line),offered);
            }
            if (!proven) return null;
            var replacement = BindEditPair(op,target,"scoped_edit",text,frame,tick);
            return replacement.Route == "preview" ? replacement : null;
        }

        static int SpokenIndex(Match match, int fromEnd)
        {
            for (int i = match.Groups.Count - 1; i > 0; i--)
            {
                if (!match.Groups[i].Success) continue;
                if (fromEnd-- > 0) continue;
                string value = match.Groups[i].Value;
                return value.StartsWith("后",StringComparison.Ordinal) ||
                       value.StartsWith("第二",StringComparison.Ordinal) ||
                       value.Contains("second") || value.Contains("latter") ? 1 : 0;
            }
            return -1;
        }

        static readonly LiteralGuard SpatialAxis = new LiteralGuard("((?<![a-z0-9_])(?:(?:(?:f[au]rthest )?(?:on|to) (?:the|your) (?:far )?)?left(?:most)?)(?![a-z0-9_])|(?:最|靠|最靠)?左(?:手边|边|面|侧|头|端)?)|((?<![a-z0-9_])(?:(?:(?:f[au]rthest )?(?:on|to) (?:the|your) (?:far )?)right(?:most)?|rightmost|right(?! (?:now|away|where|when|then|here|there|back|before|after|down|up|through|across|off)\\b))(?![a-z0-9_])|(?:最|靠|最靠)?右(?:手边|边|面|侧|头|端)?)|((?<![a-z0-9_])(?:(?:near(?:er|est)|clos(?:er|est))(?! (?:to )?me)(?: (?:to )?you)?)(?![a-z0-9_])|(?:(?:(?:离|距离?)你|你身边)|离得)?(?:最|更|比较)?近(?:处|一?些|一?点儿?)?)|((?<![a-z0-9_])(?:(?:f[au]rth(?:er|est)|(?:more|most) distant)(?! (?:away )?from me)(?: away)?(?: from you)?)(?![a-z0-9_])|(?:(?:(?:离|距离?)你|你身边)|离得)?(?:最|更|比较)?远(?:处|一?些|一?点儿?)?)|((?<![a-z0-9_])(?:(?:near(?:er|est)|clos(?:er|est)) (?:to )?me)(?![a-z0-9_])|(?:(?:离|距离?)我|我身边)(?:最|更|比较)?近(?:处|一?些|一?点儿?)?)|((?<![a-z0-9_])(?:(?:f[au]rth(?:er|est)|(?:more|most) distant)(?: away)? from me)(?![a-z0-9_])|(?:(?:离|距离?)我|我身边)(?:最|更|比较)?远(?:处|一?些|一?点儿?)?)", 20, "\u0002close|\u0002farthe|\u0002furthe|\u0002left|\u0002more distant|\u0002most distant|\u0002neare|\u0002on the |\u0002on your |\u0002right\u0003|\u0002rightmost\u0003|\u0002to the |\u0002to your |右|左|近|远");
        static readonly LiteralGuard SpatialEnglish = new LiteralGuard("^(?:,? )?(?:(?:(?:i'd say|i'll take|i choose|i'll go with|go with|let's (?:do|take|pick)|pick|choose) )?(?:please )?(?: )?(?:(?:the|that|this) (?: | (?:that(?:'s| is) |which is )?)|whichever (?:'s| is)? |the  (?:one )?of (?:the|these|those) (?:two )?|(?:of|among) (?:the|these|those) (?:two )?, (?:(?:i'd say|i'll take|i choose|i'll go with|go with|let's (?:do|take|pick)|pick|choose) )?(?: )?the  one)(?:,? (?:please|thanks|thank you|yeah))?(?:, )?[.!]?|(?:can|could|would|will) you (?:please )? (?:(?:the|that|this) (?: | (?:that(?:'s| is) |which is )?)|whichever (?:'s| is)? |the  (?:one )?of (?:the|these|those) (?:two )?|(?:of|among) (?:the|these|those) (?:two )?, (?:(?:i'd say|i'll take|i choose|i'll go with|go with|let's (?:do|take|pick)|pick|choose) )?(?: )?the  one)(?:,? (?:please|thanks|thank you|yeah))?(?:, )?[.!?]?| (?:(?:the|that|this) (?: | (?:that(?:'s| is) |which is )?)|whichever (?:'s| is)? |the  (?:one )?of (?:the|these|those) (?:two )?|(?:of|among) (?:the|these|those) (?:two )?, (?:(?:i'd say|i'll take|i choose|i'll go with|go with|let's (?:do|take|pick)|pick|choose) )?(?: )?the  one), (?:can|could|would|will) you\\??)$", 20, ", can you|, could you|, will you|, would you|among the |among these |among those |can you |could you |of the |of these |of those |that  that is |that  that's |that  which is |that  |that  |the  that is |the  that's |the  which is |the  |the  |this  that is |this  that's |this  which is |this  |this  |whichever |will you |would you ");
        static readonly LiteralGuard SpatialChinese = new LiteralGuard("^(?:,? *)?(?:(?:那就|就|先)?(?:我选|选择?|挑|要|用|来)?)(?:请你?|麻烦你?)?(?:能不能|可以|能)?(?:帮我|替我|给我)?(?:[给帮把将对]?(?:的?(?:[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份])?|[那这]?(?:两|2)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份]?(?:(?:里|中|里面|当中|之中),?|,)(?:就|请|选|挑|要|你)?(?:的(?:[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份])?|[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份]))(?:,?(?:能|可以)?(?:给我|帮我|替我|请你)?(?:一下|下|些|来|去)?)?|(?:一下|下)?(?:的?(?:[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份])?|[那这]?(?:两|2)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份]?(?:(?:里|中|里面|当中|之中),?|,)(?:就|请|选|挑|要|你)?(?:的(?:[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份])?|[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份])))(?:就行|就好|吧|啦|啊)?(?:, *(?:|谢谢|谢了))?(?:[.!]?|(?:好不好|行不行|可以吗|好吗|吗)\\??)$", 20, "");
        static readonly LiteralGuard SpatialPlural = new LiteralGuard("(?:of|among) (?:the|these|those) (?:two )?([a-z][a-z-]{1,29}s)(?![a-z0-9_-])", 20, "among the |among these |among those |of the |of these |of those ");
        static readonly LiteralGuard SpatialStem = new LiteralGuard("(?:(?:ss|sh|ch|[xz])es|([^aeiou])ies)$", 20, "ches\u0003|ies\u0003|shes\u0003|sses\u0003|xes\u0003|zes\u0003");
        static readonly LiteralGuard SpatialPair = new LiteralGuard("(?:\\btwo |(?:两|2)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份]?)", 20, "\u0002two |2|两");
        static readonly LiteralGuard SpatialDegree = new LiteralGuard("(?:most|est|最|far (?:left|right))", 20, "est|far left|far right|most|最");
        static readonly LiteralGuard SpatialPartitive = new LiteralGuard("(?:of|among) (?:the|these|those) (?:two )?", 20, "among the |among these |among those |of the |of these |of those ");
        static readonly LiteralGuard SpatialReport = new LiteralGuard("^(?:,? )?(?:the|that|this) (?: left|  (?:looks?|seems?|appears?|is) (?:to be )?)[.!]?$|^(?:,? *)?的?(?:[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份])?(?:是|像)[一-鿿]{1,12}吗\\??$", 20, "吗\u0003|吗?\u0003| left|  appear |  appears |  is |  look |  looks |  seem |  seems ");
        static readonly LiteralGuard SpatialListener = new LiteralGuard("^(?:那就|就|请)?(?:选择?|挑|要)的?(?:[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份])?, *(?!(?:谢了|谢谢你?|谢啦|拜托了?|辛苦了?|麻烦了?|就好|好了|就行|快点|快些|没错|对了|就这个|就那个)[.!]?$)[一-鿿]{2,4}[.!]?$", 20, "\u0001就挑|\u0001就要|\u0001就选择|\u0001就选|\u0001挑|\u0001要|\u0001请挑|\u0001请要|\u0001请选择|\u0001请选|\u0001选择|\u0001选|\u0001那就挑|\u0001那就要|\u0001那就选择|\u0001那就选");
        static readonly LiteralGuard SpatialConflict = new LiteralGuard("  |  (?:(?:or|and) )?|(?:的|[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份])?,?", 20, "  and |  or |  |,||  ");
        static readonly LiteralGuard SpatialLocated = new LiteralGuard(" | |的?(?:[那这]一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份])?", 20, "");
        static readonly LiteralGuard SpatialInflected = new LiteralGuard("(?:[a-z]{3,}(?:ed|ing)|[a-z]{2,}[^s]s)$", 20, "ed\u0003|ing\u0003|s\u0003");

        // The scene, never the glossary, names the objects. Two viable stems
        // or an off-screen reading are not evidence for either interpretation.
        Span SpatialStemOf(string word, TurnContext frame)
        {
            string root = word.Substring(0,word.Length-1);
            var suffix = SpatialStem.Match(word);
            var stems = new List<string> { root };
            if (suffix.Success)
                stems.Add(suffix.Groups[1].Success ? word.Substring(0,word.Length-3)+"y" :
                          word.Substring(0,word.Length-2));
            Span noun = null;
            foreach (string stem in stems)
            {
                if (glossary.Missing(stem,frame)) return null;
                var literal = Mark(stem,frame);
                if (literal.Line == stem) continue;
                if (literal.Names.Count != 1 || literal.Names[0].Alias != stem || noun != null)
                    return null;
                noun = literal.Names[0];
            }
            return noun;
        }

        Result SpatialChoice(Result answer, Utterance u, string text, TurnContext frame,
                             long tick, string offered)
        {
            int n = u.Names.Count, v = u.Actions.Count;
            if (v > 1 || n > 1 || (v == 0 && offered == "") ||
                (v == 1 && u.Actions[0].Ids.Count != 1)) return null;
            string line = u.Line, plural = "";
            if (n == 0)
            {
                if (!line.Contains("of ") && !line.Contains("among ")) return null;
                var group = SpatialPlural.Match(line);
                if (!group.Success) return null;
                var word = group.Groups[1];
                plural = word.Value;
                line = line.Substring(0,word.Index) + Item + line.Substring(word.Index+word.Length);
            }

            var bearing = SpatialAxis.Match(line);
            if (!bearing.Success) return null;
            string masked = line.Substring(0,bearing.Index) + '\ue0ff' +
                            line.Substring(bearing.Index+bearing.Length);
            if (v == 0 && SpatialListener.IsMatch(masked)) return Hold("listener_unknown");
            var second = SpatialAxis.Match(masked);
            if (second.Success)
            {
                string both = masked.Substring(0,second.Index) + '\ue0ff' +
                              masked.Substring(second.Index+second.Length);
                if (v == 0 && SpatialReport.IsMatch(both)) return Hold("description","none");
                return SpatialConflict.IsMatch(both) ? Hold("conflicting") : null;
            }
            int axis = 0;
            while (axis < 6 && !bearing.Groups[axis+1].Success) ++axis;
            if (axis == 6) return Hold("which_object");
            bool superlative = SpatialDegree.IsMatch(bearing.Value);
            bool singleton = n == 1 && u.Names[0].Ids.Count == 1;
            if (singleton && axis < 2 && !superlative && answer.Route == "preview" &&
                SpatialLocated.IsMatch(masked) && (!frame.Horizontal.TryGetValue(answer.TargetId,out float x) ||
                    (axis == 0 ? x >= 0 : x <= 0))) return Hold("which_object");
            if (v == 0 && (SpatialReport.IsMatch(line) || SpatialReport.IsMatch(masked)))
                return Hold("description","none");
            string shape = v == 0 && masked.EndsWith("?",StringComparison.Ordinal) ?
                masked.Substring(0,masked.Length-1) : masked;
            if (!SpatialChinese.IsMatch(shape) && !SpatialEnglish.IsMatch(shape)) return null;
            if (v == 0 && (line.Contains("?") || line.Contains("吗") || line.Contains("好不好") ||
                line.Contains("行不行") || line.Contains("能") || line.Contains("可以")))
                return Hold("question","none");
            string op = v == 0 ? offered : u.Actions[0].Ids.First();
            if (offered != "" && op != offered || !HasVerb(op)) return Hold("which_action");
            if (glossary.Missing(text,frame)) return Hold("missing_selection");

            // A reference to a pair needs both members. Do not promote a lone
            // survivor, strip an unknown category or rank only usable objects.
            var noun = n == 0 ? SpatialStemOf(plural,frame) : u.Names[0];
            if (noun == null) return Hold("missing_selection");
            bool pair = SpatialPair.IsMatch(masked);
            if (singleton && !pair && !SpatialPartitive.IsMatch(masked) && (superlative || axis < 2))
                return answer;
            if (noun.Ids.Count < 2 || noun.Ids.Count > 2 && (pair || !superlative))
                return Hold("which_object");
            if (answer.Route == "preview" && n == 1 && answer.Reason == Reasons[axis] &&
                answer.Verb == op && noun.Ids.Contains(answer.TargetId)) return answer;
            if (answer.Route != "preview" && (v == 1 && SpatialInflected.IsMatch(u.Actions[0].Alias) ||
                answer.Reason != "pending_choice" && answer.Reason != "weak_axis" &&
                answer.Reason != "missing_reference" && answer.Reason != "intent_disagreement" &&
                answer.Reason != "no_target" && answer.Reason != "multiple_candidates" &&
                answer.Reason != "unresolved_modifier"))
                return answer;

            string query = Queries[axis].Replace("one",noun.Alias);
            var fresh = live.Ask(query,frame,tick,op);
            if (fresh.Route != "preview" || fresh.Verb != op || fresh.Reason != Reasons[axis] ||
                !noun.Ids.Contains(fresh.TargetId))
                return Hold("which_object");
            return Review(new Result(fresh,Reasons[axis]),u,"");
        }


        static readonly LiteralGuard ClassGroup = new LiteralGuard("(?<![a-z0-9_-])(?:out of|of|among|between|from) (?:the|these|those) (?:(two|three|four|five|six|[2-6]) )?(|(?!(?:two|three|four|five|six|[0-9]|ones) )[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2}s)(?=$|[, .!?])", 20, "\u0002among th|\u0002between th|\u0002from th|\u0002of th|\u0002out of th");
        static readonly LiteralGuard ClassPick = new LiteralGuard("^(?:(?:,? )?, (?:(?:i choose|i'll take|i'd say|i'll go with|let's (?:do|take|pick)|go with|go for|take|pick|choose|use) )?(?:please )?(?: (?:on |for |to |of |at |from )?)?(?:(?:the|that|this) )?(?:(?: one)?|one (?:that(?:'s| is) )?)(?: with )?|(?:,? )?(?:(?:i choose|i'll take|i'd say|i'll go with|let's (?:do|take|pick)|go with|go for|take|pick|choose|use) )?(?:(?:can|could|would|will) you )?(?:please )?(?: (?:on |for |to |of |at |from )?)?(?:(?:the|that|this) )?(?:(?: one)?|one (?:that(?:'s| is) )?) (?: with )?)(?:,? (?:please|thanks|thank you|yeah|for me))?(?:, )?[.!]?$", 20, "\u0001 , |\u0001, , |\u0001, | one | ");
        static readonly LiteralGuard ClassZhIntro = new LiteralGuard("^(?:,? *)?(?:那就|就|先)?(?:请你?|帮我|给我|把)?(?:)?[那这]?([两二三四五六2-6])[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格]?(|[㐀-鿿]{1,8}?)(?:(?:里头|里面|里|中|当中|之中),?|,)", 20, ",|中|里");
        static readonly LiteralGuard ClassZhSet = new LiteralGuard("^(?:,? *)?(?:那就|就|先)?(?:请你?|帮我|给我|把)?(?:)?[那这]?([两二三四五六2-6])[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格]?(|[㐀-鿿]{1,8}?)(?:(?:里头|里面|里|中|当中|之中),?|,)(?:就|选|挑|要|请|帮我|你|先)?(?:)?手?的?(?:(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格])?(?:,?(?:帮我|给我|帮忙|先|请你?)?(?:一下|下)?)?(?:吧|呗|啦)?(?:,(?:|谢谢|没错|谢啦|就它|辛苦啦?|(?:更|比较)?好[认找拿记看辨]))?[.!]?$", 20, "");
        static readonly Regex ClassReference = new Regex("(?<![a-z0-9_-])(?:(?:the |this |that |whichever )(?:(?:very )? ((?:|[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2}))|((?:|[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2}))(?:'s| (?:that(?:'s| is)|which is|is))? (?:(?:all the way |way )(?:over )?)?)|(?: ()|()(?:'s| (?:that(?:'s| is)|which is|is))? (?:(?:all the way |way )(?:over )?)?))(?=$|[, .!?])|手?的?(?:(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格])?()|手?的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格]((?!的)[㐀-鿿]{1,8}?)(?=$|[,.!?的吧啦呗]||就好|就行|给我|帮我)|的((?![这那一])[㐀-鿿]{1,6})(?=,(?:请|劳驾|试着|帮|给|麻烦))|()里?手?的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格]",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard ClassDeictic = new LiteralGuard("(?:([你我])(?:跟前|面前|手边|身旁|这边|身边))?的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格](?=,(?:请|劳驾|试着|帮|给|麻烦))", 20, "");
        static readonly LiteralGuard ClassSideAnswer = new LiteralGuard("^(?:,? )?(?:the|this|that)  (?:|[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2})(?:,? (?:please|thanks|thank you|yeah|for me))?(?:, )?[.!]?$", 20, "\u0001that  |\u0001the  |\u0001this  |\u0001 that  |\u0001 the  |\u0001 this  |\u0001, that  |\u0001, the  |\u0001, this  ");
        static readonly Regex ClassOrdinal = new Regex("(?<![a-z0-9_-])(?:the )?(first|second|third|fourth|fifth|sixth|[1-6](?:st|nd|rd|th)) ((?:|[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2})) from (?:the )?(?=$|[,.! ])|从手?(?:往[㐀-鿿]数|数)?第([一二三四五六1-6])[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格]?(|[㐀-鿿]{1,8}?)(?=$|[,.!的]||给我|帮我)",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard ClassOrder = new LiteralGuard("^(?:(?:,? )?(?:(?:i choose|i'll take|i'd say|i'll go with|let's (?:do|take|pick)|go with|go for|take|pick|choose|use) )?(?:(?:can|could|would|will) you )?(?:please )?(?: (?:on |for |to |of |at |from )?)?(?: with )?(?:,? (?:please|thanks|thank you|yeah|for me))?(?:, )?|(?:,? *)?(?:请你?|麻烦你?|帮我|给我|劳驾|替我|就|先|挑|选择?|要|那就|把|给|将|让|来个|来|个|给我来个){0,4}(?:(?:一下|下)?)?(?:,?(?:请你?|麻烦你?|帮我|给我|劳驾|替我|就|先|挑|选择?|要|那就|把|给|将|让|来个|来|个|给我来个){0,3}(?:一下|下|版)?)?(?:就好|就行|吧|啦|呗)?(?:,(?:|谢谢|辛苦啦?|谢啦|多谢))?)[.!]?$", 20, "");
        static readonly LiteralGuard ClassAddress = new LiteralGuard(", *(?!(?:please|thanks|okay|now|again|once|twice|today|yeah|谢谢|辛苦啦?|没错|对了|好啦|对|谢啦)[.!]?$)(?:[a-z'-]{2,18}|[㐀-鿿]{2,4})[.!]?$", 20, ",");
        static readonly Regex ClassGeneric = new Regex("^(?:one(?: [a-z]+){0,2}|thing|item|object|spot|unit|piece|part|bit|[㐀-鿿])$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard ClassLexical = new LiteralGuard("^(?:(?:,? )?(?:please )?(?:[a-z][a-z'-]{0,18} ){1,6}(?: [a-z][a-z'-]{0,18}){0,4}(?:,? (?:please|thanks|thank you|yeah|for me))?(?:, )?|(?:,? *)?[㐀-鿿]{0,10},?[㐀-鿿]{1,14}(?:,)?)[.!]?$", 20, " |");
        static readonly LiteralGuard ClassQualified = new LiteralGuard("^(?:,? *)?(?:请你?|帮我|给我|就|选|挑|要|把|给|){0,3}([㐀-鿿]{1,6})的(?:,?(?:帮我|给我)?(?:一下|下)?)?(?:吧|呗|就好|就行)?(?:,(?:|谢谢|[㐀-鿿]{1,6}是[㐀-鿿]{1,6}的))?[.!]?$", 20, "的");
        static readonly LiteralGuard ClassMarked = new LiteralGuard("^(?:,? )?(?:([a-z-]{2,16} [a-z-]{2,16}), )?(?:please )?(?: )?(?:the |that )? with (?:the )?([a-z-]{2,16}) ([a-z-]{2,16})(?:,? (?:please|thanks|thank you|yeah|for me))?(?:, )?[.!]?$", 20, " with ");
        static readonly LiteralGuard ClassOther = new LiteralGuard("^(?:(?:,? )?(?:(?:actually|sorry|no), )?(?:(?:the )?other ()|wrong ([a-z][a-z-]{0,20}))(?:, )?(?:[,.] (?:my bad|my mistake|please|(?:the )?(?:|([a-z][a-z-]{0,20}) one)))?|(?:,? *)?(?:我说的是|换成|换|改成|要|就|选)?另(?:一?[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格])?(?:才对|吧)?(?:,(?:(?:戴|带|有)?(?:(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格])?|(?:冒|发|泛|闪|带|有)([㐀-鿿]{1,4})的(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格]))?)[.!]?$", 20, "other |wrong |另");
        static readonly LiteralGuard ClassRevision = new LiteralGuard("^(?:,? *)?(?:先|要|就|选|挑)?([㐀-鿿]{1,4})的(?:(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格])?(|[㐀-鿿]{1,6})[,.!…]+(?:哎呀?|啊|哦|呃|唉|欸)?(?:呸|不对|说错了|错了|弄反了|选错了|改成|换成|改为|应该是)[,.!…]*(?:是|要|就|选|改成|换成)?([㐀-鿿]{1,4})的(?:(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格])?(|[㐀-鿿]{1,6}?)(?:才对|就好|吧|就行)?[.!]?$", 20, "的");
        static readonly LiteralGuard ClassUndecided = new LiteralGuard("^(?:actually,? )?(?:just )?one of (?:the|these|those) (?:two )?[a-z][a-z-]{0,20}(?: [a-z][a-z-]{0,20}){0,2}s(?: instead)?(?:[, .] ?(?:just one|please))?[.!]?$", 20, "\u0001actually just one of th|\u0001actually one of th|\u0001actually, just one of th|\u0001actually, one of th|\u0001just one of th|\u0001one of th");

        // Only a live name may nominate a member. A shorter expression must
        // occur at a word boundary in several aliases, not inside a label or ID.
        static bool ClassEdge(string alias, string word)
        {
            int offset = alias.Length - word.Length;
            if (offset <= 0) return false;
            bool ascii = Word(word[0]);
            return alias.EndsWith(word,StringComparison.Ordinal) && (!ascii || alias[offset-1]==' ') ||
                   alias.StartsWith(word,StringComparison.Ordinal) && (!ascii || alias[word.Length]==' ');
        }

        HashSet<string> ClassMembers(string word, bool plural, TurnContext frame)
        {
            var forms = new List<string> { word };
            if (plural && word.Length > 2 && word.EndsWith("s",StringComparison.Ordinal))
            {
                forms.Add(word.Substring(0,word.Length-1));
                var suffix = SpatialStem.Match(word);
                if (suffix.Success)
                    forms.Add(suffix.Groups[1].Success ? word.Substring(0,word.Length-3)+"y" :
                              word.Substring(0,word.Length-2));
            }
            HashSet<string> peers = null;
            foreach (string form in forms)
            {
                if (glossary.Missing(form,frame)) return null;
                var exact = new HashSet<string>(StringComparer.Ordinal);
                var edge = new HashSet<string>(StringComparer.Ordinal);
                foreach (var item in frame.Items)
                {
                    foreach (string name in item.LiteralNames)
                    {
                        if (name == form) { exact.Add(item.Id); break; }
                        if (ClassEdge(name,form)) edge.Add(item.Id);
                    }
                }
                var ids = exact.Count > 0 ? exact : edge;
                if (ids.Count == 0) continue;
                if (peers != null && !peers.SetEquals(ids)) return null;
                peers = ids;
            }
            return peers ?? new HashSet<string>(StringComparer.Ordinal);
        }

        // A general scene description can occur in only a few labels. A
        // lone suffix is insufficient to narrow an existing global extreme.
        static bool ClassWitness(string word, HashSet<string> peers, TurnContext frame)
        {
            if (peers.Count == frame.Items.Count) return true;
            HashSet<string> common = null;
            foreach (var item in frame.Items)
            {
                if (!peers.Contains(item.Id)) continue;
                if (common == null)
                {
                    if (item.LiteralNames.Contains(word)) return true;
                    if (peers.Count < 2) return false;
                    common = new HashSet<string>(item.LiteralNames.Where(n=>ClassEdge(n,word)),StringComparer.Ordinal);
                }
                else common.IntersectWith(item.LiteralNames);
                if (common.Count == 0) return false;
            }
            return common != null;
        }

        static int ClassNumber(string token)
        {
            switch (token)
            {
                case "一": case "1": case "first": case "1st": return 1;
                case "二": case "两": case "2": case "two": case "second": case "2nd": return 2;
                case "三": case "3": case "three": case "third": case "3rd": return 3;
                case "四": case "4": case "four": case "fourth": case "4th": return 4;
                case "五": case "5": case "five": case "fifth": case "5th": return 5;
                case "六": case "6": case "six": case "sixth": case "6th": return 6;
                default: return 0;
            }
        }

        // Rank before checking permissions. Do not remove inaccessible peers,
        // use item order to break ties, or silently substitute another origin.
        static string ClassRank(HashSet<string> peers, int axis, int rank, TurnContext frame)
        {
            if (rank < 1 || rank > peers.Count) return "";
            const double tolerance = .001f;
            // Widen both the host samples and the binary32 threshold before
            // subtracting. Avoid sorting or allocating a list for the nearest.
            double best = double.PositiveInfinity, second = best;
            string selected = "";
            var order = rank == 1 ? null : new List<(double cost, string id)>(peers.Count);
            foreach (var item in frame.Items)
            {
                if (!peers.Contains(item.Id)) continue;
                float value = item.Distance;
                if (axis < 2 && !frame.Horizontal.TryGetValue(item.Id,out value) ||
                    axis >= 4 && !frame.PlayerDistances.TryGetValue(item.Id,out value)) return "";
                if (float.IsNaN(value) || float.IsInfinity(value)) return "";
                double cost = (axis & 1) == 0 ? value : -value;
                if (order != null) order.Add((cost, item.Id));
                else if (cost < best) { second = best; best = cost; selected = item.Id; }
                else if (cost < second) second = cost;
            }
            if (order == null) return second - best > tolerance ? selected : "";
            if (rank > order.Count) return "";
            order.Sort((a,b) => a.cost.CompareTo(b.cost));
            var choice = order[rank-1];
            if (rank > 1 && choice.cost-order[rank-2].cost <= tolerance ||
                rank < order.Count && order[rank].cost-choice.cost <= tolerance) return "";
            return choice.id;
        }

        Result ClassBind(Result answer, Utterance u, string text, TurnContext frame, long tick,
                         string subject, string op, string id, string why)
        {
            if (id == "" || !HasVerb(op) || glossary.Missing(text,frame)) return Hold("missing_selection");
            if (answer.Route == "preview" && answer.Verb == op && answer.TargetId == id) return answer;
            return Review(BindEditPair(op,id,why,text,frame,tick),u,subject);
        }

        Result ClassQualifiedChoice(Result answer, Utterance u, string text, TurnContext frame,
                                    long tick, string offered)
        {
            var name = u.Names[0];
            string line = u.Line, full = "", marked = "", doubled = "", style = "", variation = "";
            if (line.Contains("的"+Item))
            {
                var q = ClassQualified.Match(line);
                if (!q.Success) return null;
                full = q.Groups[1].Value + name.Alias;
                if (q.Groups[1].Length > 1) style = full.Substring(1);
            }
            else if (line.Contains(Item+" with "))
            {
                var q = ClassMarked.Match(line);
                if (!q.Success) return null;
                string prefix = q.Groups[2].Value, modifier = q.Groups[3].Value;
                if (q.Groups[1].Success && q.Groups[1].Value != prefix+" "+modifier)
                    return Hold("conflicting");
                full = prefix+" "+name.Alias;
                string tail = name.Alias.Substring(name.Alias.LastIndexOf(' ')+1);
                marked = prefix+"-"+modifier+(modifier.EndsWith("e",StringComparison.Ordinal) ? "d " : "ed ")+tail;
                doubled = prefix+"-"+modifier+modifier[modifier.Length-1]+"ed "+tail;
                style = marked.Substring(prefix.Length);
                variation = doubled.Substring(prefix.Length);
            }
            else return null;
            if (glossary.Missing(full,frame) || marked != "" &&
                (glossary.Missing(marked,frame) || glossary.Missing(doubled,frame)))
                return Hold("missing_selection");
            string selected = "";
            foreach (var item in frame.Items)
            {
                if (!name.Ids.Contains(item.Id) || !item.LiteralNames.Contains(full) ||
                    marked != "" && !item.LiteralNames.Contains(marked) && !item.LiteralNames.Contains(doubled)) continue;
                if (selected != "") return Hold("ambiguous_identity");
                selected = item.Id;
            }
            // "with ..." can describe the tool rather than a marking. Veto
            // an unknown modifier only when a live sibling exhibits its form.
            if (selected == "")
            {
                if (style != "" && frame.Items.Any(i=>name.Ids.Contains(i.Id) && i.LiteralNames.Any(n=>
                    n.Length > style.Length && n.EndsWith(style,StringComparison.Ordinal) ||
                    variation != "" && n.EndsWith(variation,StringComparison.Ordinal))))
                    return Hold("unresolved_modifier");
                return null;
            }
            string op = u.Actions.Count == 0 ? offered : u.Actions[0].Ids.First();
            if (op == "" || offered != "" && op != offered) return Hold("which_action");
            return ClassBind(answer,u,text,frame,tick,"",op,selected,"qualified_name");
        }

        Result ClassOtherChoice(Result answer, Utterance u, string text, TurnContext frame,
                                long tick, string offered, string subject)
        {
            if (u.Actions.Count != 0 || offered == "" || u.Names.Count > 2) return null;
            string line = u.Line;
            if (line.Contains("one of ") && ClassUndecided.IsMatch(line)) return Hold("which_object");
            if (!line.Contains("other ") && !line.Contains("wrong ") && !line.Contains("另")) return null;
            var change = ClassOther.Match(line);
            if (!change.Success) return null;
            string alias = change.Groups[2].Value;
            if (alias != "" && !change.Groups[3].Success) return null;
            if (alias == "" && u.Names.Count > 0) alias = u.Names[0].Alias;
            if (alias == "" || subject == "") return Hold("wrong_antecedent");
            var peers = ClassMembers(alias,false,frame);
            if (peers == null || peers.Count != 2 || !peers.Contains(subject)) return Hold("which_object");
            string id = peers.First(t=>t!=subject);
            if (u.Names.Count > 1 && (u.Names[1].Ids.Count != 1 || !u.Names[1].Ids.Contains(id)))
                return Hold("conflicting");
            if (change.Groups[3].Success)
            {
                string full = change.Groups[3].Value+" "+alias;
                if (glossary.Missing(full,frame) || !frame.Items.Any(i=>i.Id==id && i.LiteralNames.Contains(full)))
                    return Hold("missing_selection");
            }
            if (change.Groups[4].Success)
            {
                // A descriptive echo may corroborate the *other* member. It
                // cannot introduce a third name or disambiguate a larger set.
                string detail = change.Groups[4].Value;
                int hints = 0;
                foreach (var item in frame.Items)
                    foreach (var term in item.LiteralNames.Distinct(StringComparer.Ordinal))
                        if (term.Contains(detail))
                        {
                            if (item.Id != id) return Hold("conflicting");
                            ++hints;
                        }
                if (hints < 2) return Hold("unresolved_modifier");
            }
            return ClassBind(answer,u,text,frame,tick,subject,offered,id,"other_in_pair");
        }

        Result ClassRevisionChoice(Result answer, Utterance u, string text, TurnContext frame,
                                   long tick, string offered, string subject)
        {
            var change = ClassRevision.Match(u.Line);
            if (!change.Success) return null;
            string first = change.Groups[2].Value, next = change.Groups[4].Value;
            if (first == Item.ToString() && next == Item.ToString() && u.Names.Count == 2)
            {
                first = u.Names[0].Alias;
                next = u.Names[1].Alias;
            }
            if (first != next || first == Item.ToString()) return null;
            string before = change.Groups[1].Value+first, after = change.Groups[3].Value+next;
            if (glossary.Missing(before,frame) || glossary.Missing(after,frame)) return Hold("missing_selection");
            string previous = "", selected = "";
            foreach (var item in frame.Items)
            {
                if (item.LiteralNames.Contains(before))
                {
                    if (previous != "") return Hold("which_object");
                    previous = item.Id;
                }
                if (item.LiteralNames.Contains(after))
                {
                    if (selected != "") return Hold("which_object");
                    selected = item.Id;
                }
            }
            if (previous == "" || selected == "" || previous == selected) return Hold("which_object");
            return ClassBind(answer,u,text,frame,tick,subject,offered,selected,"qualified_name");
        }

        static bool ClassBearing(string s) =>
            s.Contains("左") || s.Contains("右") || s.Contains("近") || s.Contains("远") ||
            s.Contains("left") || s.Contains("right") || s.Contains("near") || s.Contains("clos") ||
            s.Contains("farth") || s.Contains("furth") || s.Contains("distant");

        Result ClassChoice(Result answer, Utterance u, string text, TurnContext frame,
                           long tick, string offered, string subject)
        {
            if (answer.Route != "preview" && answer.Route != "clarify" && answer.Route != "none" ||
                u.Actions.Count > 2 || u.Verbs.Count > 1 || u.Names.Count > 2) return null;
            string line = u.Line;
            if (answer.Route != "none" && offered != "" && u.Actions.Count == 0 &&
                line.IndexOf('的') >= 0 && line.IndexOf('的') != line.LastIndexOf('的'))
            {
                var corrected = ClassRevisionChoice(answer,u,text,frame,tick,offered,subject);
                if (corrected != null) return corrected;
            }
            if (subject != "" || line.Contains("other ") || line.Contains("另一"))
            {
                var other = ClassOtherChoice(answer,u,text,frame,tick,offered,subject);
                if (other != null) return other;
            }
            if (u.Names.Count > 1 || u.Actions.Count == 2 && u.Verbs.Count != 1) return null;
            bool lexical = offered == "" && u.Actions.Count == 0;
            bool bare = answer.Route == "none" && answer.Reason == "background" &&
                offered != "" && u.Actions.Count == 0 && u.Names.Count == 0 && subject == "";
            if (!bare && answer.Route == "none" && (!lexical || answer.Reason != "no_action" &&
                answer.Reason != "conversation")) return null;
            if (!ClassBearing(line))
                return !lexical && u.Names.Count == 1 && u.Actions.Count < 2 &&
                    answer.Reason != "unavailable" && subject == "" ?
                    ClassQualifiedChoice(answer,u,text,frame,tick,offered) : null;
            var bearing = SpatialAxis.Match(line);
            if (!bearing.Success || bearing.NextMatch().Success) return null;
            int axis=0;
            while (axis<6 && !bearing.Groups[axis+1].Success) ++axis;
            if (axis>=6) return null;

            string masked = line.Remove(bearing.Index,bearing.Length).Insert(bearing.Index,"\ue0ff");
            if (bare && (axis >= 2 || !ClassSideAnswer.IsMatch(masked))) return null;
            string word="", projected="";
            bool plural=false, limited=false, pointer=false;
            int required=0, rank=1;
            if (masked.Contains("of ") || masked.Contains("among ") || masked.Contains("between ") ||
                masked.Contains("from the "))
            {
                var group = ClassGroup.Match(masked);
                if (group.Success)
                {
                    string shape = masked.Remove(group.Index,group.Length).Insert(group.Index,"\ue100");
                    if (!ClassPick.IsMatch(shape))
                        return answer.Route=="preview" && group.Groups[2].Value != Item.ToString() ?
                            Hold("which_object") : null;
                    limited = true;
                    word = group.Groups[2].Value;
                    required = ClassNumber(group.Groups[1].Value);
                    plural = word != Item.ToString();
                }
            }
            if (!limited && (masked.Contains("里") || masked.Contains("中") || masked.Contains("两")))
            {
                var group = ClassZhSet.Match(masked);
                if (group.Success)
                {
                    limited = true;
                    word = group.Groups[2].Value;
                    required = ClassNumber(group.Groups[1].Value);
                }
                else if (ClassZhIntro.IsMatch(masked)) return Hold("which_object");
            }
            if (!limited)
            {
                if (answer.Reason == "unavailable") return null;
                bool numbered = axis<2 && (masked.Contains(" from ") || masked.Contains("第"));
                if (lexical && !numbered && (masked.IndexOf('那')>=0 || masked.IndexOf('这')>=0)) masked=Pred13Boundary(masked);
                Match reference = (numbered ? ClassOrdinal : ClassReference).Match(masked);
                if (!reference.Success && lexical && axis >= 2 && SpatialDegree.IsMatch(bearing.Value))
                {
                    reference = ClassDeictic.Match(masked);
                    pointer = reference.Success;
                }
                if (!reference.Success) return null;
                // "The N left" is a past event. "The N is closer" is a report.
                if (!numbered && reference.Value.EndsWith("\ue0ff",StringComparison.Ordinal) &&
                    (bearing.Value == "left" || bearing.Value == "right" ||
                     !reference.Value.StartsWith("whichever ",StringComparison.Ordinal) &&
                     (reference.Value.EndsWith(" is \ue0ff",StringComparison.Ordinal) ||
                      reference.Value.EndsWith("'s \ue0ff",StringComparison.Ordinal)))) return null;
                if (pointer)
                {
                    if (reference.Groups[1].Value == "我") axis = 4 + (axis & 1);
                }
                else
                {
                    int field=1;
                    while (field<reference.Groups.Count && !reference.Groups[field].Success) ++field;
                    if (field == reference.Groups.Count) return null;
                    if (numbered) rank = ClassNumber(reference.Groups[field++].Value);
                    word = reference.Groups[field].Value;
                    if (word.EndsWith(" is",StringComparison.Ordinal)) word=word.Substring(0,word.Length-3);
                }
                projected = masked.Remove(reference.Index,reference.Length).Insert(reference.Index,Item.ToString());
                if (lexical ? !ClassLexical.IsMatch(projected) : !ClassOrder.IsMatch(projected))
                {
                    if (word != "" && ClassAddress.IsMatch(projected))
                    {
                        if (word == Item.ToString()) return projected.Contains(Item+", ") &&
                            u.Names.Count == 1 && u.Names[0].Ids.Count > 1 ? Hold("listener_unknown") : null;
                        var addressed = ClassMembers(word,false,frame);
                        if (addressed != null && addressed.Count > 1 && ClassWitness(word,addressed,frame))
                            return Hold("listener_unknown");
                    }
                    return null;
                }
                if (word == "one" || word == "ones" || word == "it") return null;
            }
            bool literal = word == Item.ToString();
            if (u.Names.Count != (literal ? 1 : 0)) return Hold("conflicting");
            if (literal) word = u.Names[0].Alias;
            if (lexical && (limited || Request.Witness.IsMatch(line) || Request.Translate.IsMatch(line) ||
                Request.Negation.IsMatch(line) || Request.Report.IsMatch(line))) return null;
            string op = lexical ? LexemeVerb(projected) : u.Actions.Count == 0 ? offered : u.Verbs.First();
            if (op == "") return null;
            if (offered != "" && op != offered || u.Actions.Count > 0 && SpatialInflected.IsMatch(u.Actions[0].Alias))
                return answer.Route == "preview" && limited ? Hold("which_action") : null;
            var peers = literal ? u.Names[0].Ids : pointer ?
                new HashSet<string>(frame.Items.Select(t=>t.Id),StringComparer.Ordinal) : ClassMembers(word,plural,frame);
            if (peers == null) return Hold("missing_selection");
            bool extreme = SpatialDegree.IsMatch(bearing.Value) || masked.Contains("all the way") ||
                masked.Contains("way over") || masked.Contains("very last");
            if (!limited && literal && peers.Count == 1) return null;
            if (!limited && !literal && !pointer)
            {
                // A registered compound beginning with this term is evidence
                // against extending a missing group to unrelated scene items.
                if (peers.Count < 2 && (glossary.ClassPrefix(word) ||
                    word.Contains("-") && word.Contains(" ") && glossary.ClassPrefix(word.Substring(0,word.IndexOf(' ')))))
                    return Hold("missing_selection");
                if (peers.Count == 0 && (extreme || word.Contains(" ") || ClassGeneric.IsMatch(word))) return null;
                if (peers.Count > 0 && extreme && !ClassWitness(word,peers,frame)) return null;
            }
            if (peers.Count < 2 || required != 0 && peers.Count != required ||
                peers.Count > 2 && rank == 1 && !extreme && !masked.Contains(" from ") && !masked.Contains("第"))
                return Hold("which_object");
            string id = ClassRank(peers,axis,rank,frame);
            return ClassBind(answer,u,text,frame,tick,subject,op,id,Reasons[axis]);
        }


        Result OrderedTurn(Utterance u, string text, TurnContext frame, long tick, string offered, string subject)
        {
            int n = u.Names.Count, v = u.Actions.Count;
            string line = u.Line;
            if (line.Length > 144 || line.IndexOf('\0') >= 0 || line.Any(c => c >= 0xe0ff && c <= 0xe1ff))
                return null;
            bool quoted = line.IndexOfAny(Request.QuoteStarts) >= 0;
            if (!quoted && n == 1)
            {
                if (Request.Effort.IsMatch(line)) return Hold("task_cost","none");
                if (v > 0 && Request.Ownership.IsMatch(line)) return Hold("personal_plan","none");
                if (v == 1 && Request.Capability.IsMatch(line)) return Hold("capability","none");
                if (v == 0 && offered != "" && Request.DeliberatePick.IsMatch(line))
                {
                    var target = u.Names[0];
                    if (target.Ids.Count != 1 || Request.PartialName(target,frame)) return Hold("which_object");
                    return BindEditPair(offered,target.Ids.First(),"expressed_choice",text,frame,tick);
                }
            }
            if (!quoted && Request.ExitOrder.IsMatch(line))
                return Hold("withdrawn_order","cancel");
            if (!quoted && text.Contains(" a miss") && Request.RevMiss.IsMatch(text))
                return Hold("withdrawn_order","cancel");
            if (!quoted && n == 1 && v == 2 && u.Verbs.Count == 1 && Request.RevReverse.IsMatch(line))
                return Hold("withdrawn_order","cancel");
            if (!quoted && n == 1 && v == 1 && (line.Contains("信号") || line.Contains("signal"))
                && Request.RevOnSignal.IsMatch(line)) return Hold("requires_event");
            // Only full, affirmative requests survive. A paused question has
            // no subject, and a withdrawn predicate cannot supply a new verb.
            if (!quoted && n == 0 && v == 1 && Request.RevRethink.IsMatch(line))
            {
                if (Request.RevControl.IsMatch(u.Actions[0].Alias)) return Hold("withdrawn_order","cancel");
                if (subject == "" || offered == "") return Hold("which_object");
                if (u.Collision || u.Verbs.Count != 1 || u.Verbs.Contains(offered))
                    return Hold("which_action");
                return BindEditPair(u.Verbs.First(),subject,"revised_verb",text,frame,tick);
            }
            if (!quoted && n > 0 && v > 0 &&
                (n == 2 || line.Contains("别") || line.Contains("不要") || line.Contains("等") ||
                 line.Contains("会") || line.Contains("马上") || line.Contains(" ")) &&
                (n == 1 && (v == 1 && Request.RevOutcome.IsMatch(line) ||
                            v == 2 && Request.RevDegree.IsMatch(line) ||
                            v == 3 && Request.RevChange.IsMatch(line)) ||
                 n == 2 && v == 1 && Request.RevSetAside.IsMatch(line)))
            {
                if (u.Actions.Any(a => Request.RevControl.IsMatch(a.Alias)) ||
                    u.Names.Any(a => Request.RevControl.IsMatch(a.Alias))) return Hold("withdrawn_order","cancel");
                var named = u.Names[0];
                if (named.Ids.Count != 1 || Request.PartialName(named,frame)) return Hold("which_object");
                string target = named.Ids.First();
                if (n == 2 && (offered == "" || subject == "" || !u.Names[1].Ids.Contains(subject)
                    || u.Names[1].Ids.Contains(target))) return Hold("which_object");
                if (u.Actions.Any(a => a.Ids.Count != 1)) return Hold("which_action");
                string nextVerb = u.Actions[v-1].Ids.First();
                if (v == 2 && !u.Actions[0].Ids.Contains(nextVerb)) return Hold("which_action");
                if (v == 3 && (u.Actions[1].Ids.Contains(nextVerb) ||
                    !u.Actions[1].Ids.Contains(u.Actions[0].Ids.First())))
                    return Hold("withdrawn_order","cancel");
                if (offered != "" && subject == "" && nextVerb != offered) return Hold("which_action");
                return BindEditPair(nextVerb,target,v == 3 ? "revised_verb" : "limited_instruction",text,frame,tick);
            }
            if (!quoted && v == 0 && line.StartsWith("等",StringComparison.Ordinal)
                && (Request.FutureAside.IsMatch(line) || Request.SoonReport.IsMatch(line))) return Hold("future_remark","none");
            if (!quoted && ((v == 1 && n == 1 && Request.Commentary.IsMatch(line))
                    || (v == 0 && n == 1 && Request.LocatedNote.IsMatch(line))
                    || (line.Contains("《") && Request.Titled.IsMatch(line))))
                return Hold("about_the_action","none");
            if (!quoted && offered != "" && subject != "")
            {
                if (v != 0 && n == 0 && Request.DisputedSubject.IsMatch(line))
                    return Hold("rejected_subject");
                if (n == 2 && v == 0 && Request.KeepVerb.IsMatch(line))
                {
                    var chosenName = u.Names[1];
                    if (chosenName.Ids.Count != 1 || u.Names[0].Ids.Overlaps(chosenName.Ids) &&
                        !Request.ComparePeer.IsMatch(line) ||
                        Request.RetainNamed.IsMatch(line) && !chosenName.Ids.Contains(subject))
                        return Hold("inconsistent_choice");
                }
            }
            if (!quoted && n == 2 && v == 0 && Request.FactCompare.IsMatch(line))
                return Hold("comparison","none");
            // A directional request is resolved by the live scene, never by
            // the insertion order of the glossary or by a remembered index.
            if (!quoted && (n == 0 || n == 1 && u.Names[0].Ids.Count > 1) &&
                (v == 0 && offered != "" || v == 1 && u.Actions[0].Ids.Count == 1))
            {
                int side = Request.FirstLeft.IsMatch(line) ? 0 : Request.FirstRight.IsMatch(line) ? 1 : -1;
                if (side >= 0)
                {
                    string operation = v == 0 ? offered : u.Actions[0].Ids.First();
                    if (subject == "" && offered != "" && operation != offered) return Hold("which_action");
                    if (glossary.Missing(text,frame)) return Hold("missing_selection");
                    var query = n == 0 ? Queries[side] : Queries[side].Replace("one",u.Names[0].Alias);
                    var sideChoice = live.Ask(query,frame,tick,operation);
                    if (sideChoice.Route == "preview" && sideChoice.Verb == operation &&
                        sideChoice.Reason == Reasons[side] && (n == 0 || u.Names[0].Ids.Contains(sideChoice.TargetId)))
                        return Review(new Result(sideChoice,Reasons[side]),u,subject);
                    live.Invalidate();
                    return Hold("which_object");
                }
            }
            if (!quoted && offered != "")
            {
                if (n == 1 && v == 0 && (Request.SoonReason.IsMatch(line)
                    || Request.ExcludeOthers.IsMatch(line) || Request.RushReason.IsMatch(line)
                    || subject != "" && Request.PointedBefore.IsMatch(line)))
                {
                    var names = u.Names[0];
                    if (names.Ids.Count != 1 || Request.PartialName(names,frame)) return Hold("which_object");
                    return BindEditPair(offered,names.Ids.First(),"immediate_choice",text,frame,tick);
                }
                // A rejected old clause can never donate an action to the new selection.
                if (n == 2 && (v == 0 && Request.RevisedObject.IsMatch(line)
                    || v == 1 && Request.ChangedOperation.IsMatch(line)
                    || v == 2 && Request.RevisedPair.IsMatch(line)))
                {
                    var next = u.Names[0];
                    var old = u.Names[1];
                    if (subject == "" || next.Ids.Count != 1 || Request.PartialName(next,frame)
                        || !old.Ids.Contains(subject) || old.Ids.Overlaps(next.Ids)
                        && !(v == 2 && old.Ids.Count == 1 && next.Ids.Contains(subject)))
                        return Hold(v == 0 ? "which_object" : "which_action");
                    if (v > 0 && u.Actions[0].Ids.Count != 1 || v == 2 &&
                        (u.Verbs.Count != 2 || u.Actions[1].Ids.Count != 1 || !u.Actions[1].Ids.Contains(offered)))
                        return Hold("which_action");
                    var op = v == 0 ? offered : u.Actions[0].Ids.First();
                    return BindEditPair(op,next.Ids.First(),"revised_choice",text,frame,tick);
                }
                if (n == 0 && v == 2 && Request.RevisedVerb.IsMatch(line))
                {
                    if (subject == "" || u.Verbs.Count != 2 || u.Actions[0].Ids.Count != 1
                        || u.Actions[1].Ids.Count != 1 || !u.Actions[1].Ids.Contains(offered))
                        return Hold("which_action");
                    return BindEditPair(u.Actions[0].Ids.First(),subject,"revised_verb",text,frame,tick);
                }
            }
            if (n == 0 && !quoted && (v != 1 || subject == "" || offered == "")) return null;
            if (line.Contains("《\ue001》")) line = line.Replace("《\ue001》","\ue001");

            // A person can choose between two *spoken* actions. A mark on a
            // private list conveys no observable ordering, even with a draft.
            if (n >= 1 && v >= 1 && Request.PrivateOrder.IsMatch(line))
                return Hold("unseen_reference");
            if (n >= 1 && v >= 1 && Request.HistoricalOnly.IsMatch(line))
                return Hold("past_question","none");
            if (quoted && Request.QuotedWithdrawal.IsMatch(line))
                return Hold("withdrawn_request","cancel");
            if (n > 2 || v > 2 || u.Actions.Any(a => a.Ids.Count != 1)) return null;
            if (n == 0)
            {
                if (v != 1 || subject == "" || offered == "" || quoted || !Request.KeepObject.IsMatch(line)) return null;
                return BindEditPair(u.Actions[0].Ids.First(),subject,"same_subject",text,frame,tick);
            }
            int targetIndex = n-1, actionIndex = v-1;
            string chosen = "", reason = "";
            if (quoted)
            {
                if (v == 2 && n == 1 && offered != "" && subject != "" &&
                    !u.Collision && u.Verbs.Count == 1 && u.Verbs.Contains(offered) &&
                    u.Targets.Contains(subject) && Request.Reaffirm.IsMatch(line))
                    return BindEditPair(offered,subject,"reaffirmed_live",text,frame,tick);
                if (v == 0 || !Request.OutsideOrder.IsMatch(line)) return null;
                reason = "fresh_order";
            }
            else if (n == 2 && v != 0)
            {
                var choice = Request.SpokenIndex.Match(line);
                if (choice.Success)
                {
                    targetIndex = SpokenIndex(choice,0);
                    if (targetIndex < 0) return Hold("which_object");
                    actionIndex = v == 1 ? 0 : targetIndex;
                    reason = "spoken_choice";
                }
                else if (v == 1 && (choice = Request.OpposedIndex.Match(line)).Success)
                {
                    targetIndex = SpokenIndex(choice,0);
                    if (targetIndex < 0 || SpokenIndex(choice,1) != 1-targetIndex) return Hold("conflicting_choice");
                    reason = "spoken_choice";
                }
            }

            if (reason == "" && !quoted && Request.Complement.IsMatch(line))
            {
                // Excluding X makes "the other" unique only in an observed pair.
                if (n == 2 && u.Names[0].Ids.Count != 1) return Hold("which_object");
                string excluded = n == 2 ? u.Names[0].Ids.First() : subject;
                var alias = u.Names[targetIndex].Ids;
                if (excluded == "" || alias.Count != 2 || !alias.Contains(excluded))
                    return Hold("which_object");
                chosen = alias.First(a => a != excluded);
                reason = "explicit_other";
            }
            if (reason == "" && !quoted && offered != "" && subject != "")
            {
                if (v == 1 && n == 1 && u.Names[0].Ids.Contains(subject) &&
                    Request.KeepObject.IsMatch(line))
                {
                    chosen = subject;
                    reason = "same_subject";
                }
                if (v == 0 && n == 2 && u.Names[1].Ids.Count == 1 && u.Names[1].Ids.Contains(subject) &&
                    Request.KeepVerb.IsMatch(line)) reason = "same_action";
            }
            if (reason == "" && !quoted && !u.Collision)
            {
                if (v == 2)
                {
                    if (Request.ChooseLast.IsMatch(line)) reason = "new_clause";
                    else if (Request.ChooseFirst.IsMatch(line))
                    {
                        targetIndex = actionIndex = 0;
                        reason = "limited_instruction";
                    }
                    if (reason != "" && u.Verbs.Count == 1 && u.Targets.Count == 1)
                        return Hold("conflicting_choice");
                }
                if (v == 1 && n == 1)
                {
                    if (Request.Sole.IsMatch(line)) reason = "explicit_instruction";
                    else if (Request.ObservationOrder.IsMatch(line)) reason = "fresh_order";
                }
                if (v == 2 && Request.ObservationOrder.IsMatch(line)) reason = "fresh_order";
                if (v == 1 && n == 2 && u.Targets.Count == 1 && Request.Echo.IsMatch(line))
                    reason = "explicit_instruction";
                if (v == 0 && offered != "" && subject != "" && Request.KeepVerb.IsMatch(line))
                    reason = "same_action";
            }
            if (reason == "") return null;
            if (chosen == "")
            {
                var name = u.Names[targetIndex];
                if (name.Ids.Count != 1 || Request.PartialName(name,frame)) return Hold("which_object");
                chosen = name.Ids.First();
            }
            string verb = v == 0 ? offered : u.Actions[actionIndex].Ids.First();
            if (verb == "" || (offered != "" && subject == "" && verb != offered)) return Hold("which_action");
            return BindEditPair(verb,chosen,reason,text,frame,tick);
        }

        Result FocusTurn(Result input, Utterance u, string text, TurnContext frame,
                         long tick, string offered, string subject)
        {
            var answer = InterpretTurn(input,u,text,frame,tick,offered,subject);
            string line = u.Line;
            if (glossary==null || answer.Route=="stale" || answer.Reason=="timeout" ||
                text.Length>160 || line.Length>96 || line.IndexOf('\0')>=0 ||
                line.Any(c=>c>=0xe0ff && c<=0xe1ff)) return answer;
            var category = ClassChoice(answer,u,text,frame,tick,offered,subject);
            if (category != null) return category;
            if (answer.Route != "cancel" && offered != "" && u.Names.Count == 1 &&
                u.Actions.Count == 0 && Request.SelectReport.IsMatch(line) && !Request.SelectClaim.IsMatch(line))
                return answer.Route == "preview" || (!u.Collision && (answer.Reason == "no_target" || answer.Reason == "still_deciding" || answer.Reason == "missing_reference")) ? Hold("description","none") : answer;
            if ((Request.Witness.IsMatch(line) || u.Actions.Count == 1 && Request.Nominal.IsMatch(line) && !Pred13NominalAsk(answer,u,frame,offered,subject))
                && !Request.Reclaim.IsMatch(line))
                return answer.Route == "preview" ? Hold("attributed_request","none") : answer;
            if (Request.Translate.IsMatch(line))
                return answer.Route=="preview" ? Hold("quoted_instruction","none") : answer;
            if (subject == "" && (answer.Route == "preview" || answer.Route == "clarify"))
            {
                var spatial = SpatialChoice(answer,u,text,frame,tick,offered);
                if (spatial != null) return spatial;
            }
            if (answer.Route != "preview")
            {
                var resolved = ClarifiedEdit(answer,u,text,frame,tick,offered,subject);
                if (resolved != null) return resolved;
            }
            if (Request.Quote.IsMatch(line,u.Scan)) return answer;

            int phase = subject!="" ? 2 : offered!="" ? 1 : 0;
            int v = u.Actions.Count, n = u.Names.Count;
            bool preview = answer.Route=="preview", cancelled = answer.Route=="cancel";
            if (n==1 && v==0 && Request.LeaveAlone.IsMatch(line,u.Scan))
                return cancelled ? answer : Hold("leave_untouched","cancel");
            if (Request.WrongListener.IsMatch(line,u.Scan))
                return preview ? Hold("listener_unknown") : answer;
            if (Request.AskingPermission.IsMatch(line,u.Scan) && !Request.Service.IsMatch(CommandLanguage.Normalize(text)))
                return preview ? Hold("speaker_request","none") : answer;
            if (!cancelled && (Request.StopRequest.IsMatch(line,u.Scan) || Request.EntireOrder.IsMatch(line,u.Scan)) &&
                !Request.NegatedStop.IsMatch(line,u.Scan))
                return Hold("withdrawn_request","cancel");
            // Productive syntax can still be a schedule, permission or a description.
            if (preview || Request.Recoverable.Contains(answer.Reason))
            {
                if (Request.Permission.IsMatch(line,u.Scan) || Request.Deferred.IsMatch(line,u.Scan))
                    return preview ? Hold("requires_event") : answer;
                if (Request.SelfAction.IsMatch(line,u.Scan) || Request.MentionOnly.IsMatch(line,u.Scan))
                    return preview ? Hold("not_addressed","none") : answer;
            }
            if (v+n==0 && !preview && (Request.Recall.IsMatch(line,u.Scan) ||
                !cancelled && answer.Route=="clarify" && Request.Afterthought.IsMatch(line,u.Scan) &&
                !Request.Pointer.IsMatch(line,u.Scan) && !Request.Place.IsMatch(line,u.Scan) &&
                !Request.OpenChoice.IsMatch(line,u.Scan)) &&
                !Act.ClearStop.IsMatch(line,u.Scan) && !Request.StopRequest.IsMatch(line,u.Scan))
                return Hold("recollection","none");
            if ((v>2 || n>2) && !preview || v+n>5) return answer;
            if (v>0 && answer.Route=="clarify" && Request.Report.IsMatch(line,u.Scan) &&
                Request.Afterthought.IsMatch(line,u.Scan) && !Request.Instruction.IsMatch(line,u.Scan) &&
                !Request.StrongOrder.IsMatch(line,u.Scan) && !Request.Decided.IsMatch(line,u.Scan))
            {
                var c = Request.Scores(line,phase,u.Collision);
                if (c[2] > c[0] && c[2] > c[1]) return Hold("observed_event","none");
            }

            if (u.Collision && n==2 && u.Names[0].Ids.Count>1 &&
                Request.OtherSide.IsMatch(line,u.Scan) && Request.Direction(line)<0 &&
                !cancelled && !Request.Negation.IsMatch(line,u.Scan))
                return Hold("unclear_replacement");
            if (n==1 && !u.Collision && !cancelled &&
                Request.PartialName(u.Names[0],frame) && Request.Direction(line)<0)
                return Hold("shared_short_name");

            // A reference to the same category can retain this session's
            // subject. It cannot select another member of that category.
            if (!preview && phase==2 && offered!="" && v<=1 &&
                ((v==0 && Request.Affirm.IsMatch(line,u.Scan)) || Request.SameSubject.IsMatch(line,u.Scan)) &&
                u.Names.All(a=>a.Ids.Contains(subject)) && u.Actions.All(a=>a.Ids.Count==1))
            {
                var current = BindEditPair(v==0 ? offered : u.Actions[0].Ids.First(),subject,
                                           "confirmed_subject",text,frame,tick);
                return current.Route=="preview" ? current : answer;
            }
            if (!preview && (phase==2 || (v>0 && n>0)) && !u.Collision &&
                u.Verbs.Count==Math.Min(v,1) && u.Targets.Count==Math.Min(n,1) && Request.UndoHalt.IsMatch(line,u.Scan))
            {
                string action = v==0 ? offered : u.Verbs.First();
                string target = n==0 ? subject : u.Targets.First();
                if (action!="" && target!="" && (phase!=1 || action==offered))
                {
                    var renewed = BindEditPair(action,target,"renewed_order",text,frame,tick);
                    return renewed.Route=="preview" ? renewed : answer;
                }
            }
            if (!preview && !cancelled && phase==2 && n==2 && v==0 && !u.Collision &&
                answer.Reason=="selection_disagreement" && u.Names[0].Ids.Contains(subject) &&
                Request.SwitchFrom.IsMatch(line,u.Scan))
                return BindEditPair(offered,u.Names[1].Ids.First(),"explicit_exchange",text,frame,tick);
            if (!preview && !cancelled && phase==2 && n==1 && v==0 && u.Collision &&
                answer.Reason=="intent_disagreement" && u.Names[0].Ids.Count==2 &&
                u.Names[0].Ids.Contains(subject) && Request.Other.IsMatch(line,u.Scan) &&
                !Request.Negation.IsMatch(line,u.Scan) && !Request.Background.IsMatch(line,u.Scan) &&
                !Request.EndsStop.IsMatch(line,u.Scan))
                return Review(BindEditPair(offered,u.Names[0].Ids.First(x=>x!=subject),
                    "other_in_pair",text,frame,tick),u,subject);
            if (preview)
            {
                if (v+n==0 || Request.Instruction.IsMatch(line,u.Scan) || Request.PlainCue.IsMatch(line,u.Scan) ||
                    (v==0 && phase>0 && !Request.Past.IsMatch(line,u.Scan)) ||
                    answer.Reason=="reaffirmed" || answer.Reason=="other_in_pair" ||
                    !Request.Report.IsMatch(line,u.Scan) && !Request.Observation.IsMatch(line,u.Scan) &&
                    !Request.Past.IsMatch(line,u.Scan) && !Request.Inquiry.IsMatch(line,u.Scan)) return answer;
                var c = Request.Scores(line,phase,u.Collision);
                if (c[2]>c[0]+.45 && !Request.StrongOrder.IsMatch(line,u.Scan) ||
                    v>0 && Request.Report.IsMatch(line,u.Scan) && !Request.StrongOrder.IsMatch(line,u.Scan) &&
                    c[2]>c[0]-3.0 && c[2]>c[1] && !Request.Closing.IsMatch(line,u.Scan))
                    return Hold("comment_on_action","none");
                return answer;
            }

            bool pinpoint = Request.Location.IsMatch(line,u.Scan) && Request.Direction(line)>=0;
            bool fixedOrder = Request.Directed.IsMatch(line,u.Scan);
            if (Request.Recoverable.Contains(answer.Reason) && !Request.Background.IsMatch(line,u.Scan) &&
                answer.Route=="none" && v>0 && n==0 && phase!=2 &&
                Request.OpenChoice.IsMatch(line,u.Scan) && !Request.Decided.IsMatch(line,u.Scan) &&
                Request.Tentative.IsMatch(line,u.Scan) && !Request.Report.IsMatch(line,u.Scan))
                return Hold("which_object");
            if (!Request.Recoverable.Contains(answer.Reason) || Request.Background.IsMatch(line,u.Scan) ||
                answer.Reason=="unseen_landmark" && !pinpoint ||
                answer.Reason=="question" && !pinpoint && !fixedOrder ||
                Request.EndsStop.IsMatch(line,u.Scan) || Focus.Quoted.IsMatch(line,u.Scan) ||
                Request.StopRequest.IsMatch(line,u.Scan)) return answer;
            bool repair = Request.Replacement.IsMatch(line,u.Scan);
            bool resume = repair || Request.Resume.IsMatch(line,u.Scan);
            bool detail = Request.Parameter.IsMatch(line,u.Scan);
            bool negative = Request.Negation.IsMatch(line,u.Scan);
            bool first = v==2 && n==1 && Request.Refuse.IsMatch(line,u.Scan) && (Request.Instruction.IsMatch(line,u.Scan) || phase==1 && u.Actions[1].Ids.Contains(offered));
            if ((negative || cancelled) && !(resume || detail || first || !cancelled && !Request.Negative.IsMatch(line,u.Scan) && Request.Previous.IsMatch(line,u.Scan))) return answer;
            if (Request.OpenChoice.IsMatch(line,u.Scan) && !Request.Decided.IsMatch(line,u.Scan))
                return answer;

            bool direct = fixedOrder || Request.Instruction.IsMatch(line,u.Scan) || Request.StrongOrder.IsMatch(line,u.Scan);
            bool carry = phase>0 && (Request.Pointer.IsMatch(line,u.Scan) || Request.Previous.IsMatch(line,u.Scan) ||
                                     Request.Decided.IsMatch(line,u.Scan) && n>0);
            bool changed = first || repair || Request.Correction.IsMatch(line,u.Scan);
            int axis = n==0 || u.Collision ? Request.Direction(line) : -1;
            if (!(direct || carry || resume || changed || axis>=0 || Request.Closing.IsMatch(line,u.Scan))) return answer;
            if (v+n==0 && (axis<0 || offered=="")) return answer;
            if (v==0 && offered=="" || n==0 && axis<0 && subject=="") return answer;
            if (u.Collision && (n!=1 || axis<0) || u.Actions.Any(a=>a.Ids.Count!=1)) return answer;
            var scores = Request.Scores(line,phase,u.Collision);
            double delta = scores[0] - Math.Max(scores[1],Math.Max(scores[2],scores[3]));
            bool fresh = fixedOrder && !negative && !cancelled && !Request.Report.IsMatch(line,u.Scan);
            if (!fresh && delta < (repair || detail || resume && (direct || carry) ? .1 :
                            direct && !negative && !cancelled ? .35 : 1.1)) return answer;
            if ((cancelled || negative) && !(direct || changed || carry || detail) && axis<0) return answer;
            string op = offered, id = subject;
            if (u.Verbs.Count==1) op = u.Verbs.First();
            else if (v==2 && changed && (first || Math.Abs(scores[4])>.65))
            {
                if (!first && scores[4]<0) return answer;
                op = u.Actions[first?0:1].Ids.First();
            }
            else if (v!=0) return answer;
            if (op=="" || phase==1 && op!=offered && !changed && !resume) return answer;

            if (axis>=0 && (u.Collision || n==0))
            {
                if ((negative || cancelled) && !detail || glossary.Missing(text,frame)) return answer;
                string query = n==0 ? Queries[axis] : Queries[axis].Replace("one",u.Names[0].Alias);
                var picked = live.Ask(query,frame,tick,op);
                if (picked.Route=="preview" && picked.Verb==op && picked.Reason==Reasons[axis] &&
                    (n==0 || u.Names[0].Ids.Contains(picked.TargetId)))
                    return Review(new Result(picked,Reasons[axis]),u,subject);
                live.Invalidate();
                return answer;
            }
            if (u.Targets.Count==1) id = u.Targets.First();
            else if (n==2 && changed && scores[5]>.7) id = u.Names[1].Ids.First();
            else if (n!=0) return answer;
            if (id=="" || (v==0 || n==0) && !carry && !direct) return answer;
            if (phase==2 && v>0 && n==0 && !Request.Previous.IsMatch(line,u.Scan) &&
                !Request.Anaphora.IsMatch(line,u.Scan)) return answer;
            if (n==2 && u.Targets.Count==2 && !changed) return answer;
            var recovered = BindEditPair(op,id,"context_request",text,frame,tick);
            if (recovered.Route=="preview") recovered = Review(recovered,u,subject);
            return recovered.Route=="preview" ? recovered : answer;
        }
    }
}
