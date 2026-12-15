using System;
using System.Linq;
using System.Text.RegularExpressions;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        static class BearingForms
        {
            static Regex Form(string pattern) =>
                new Regex(pattern, RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
            internal static readonly Regex English = Form("\\A(?:,? )?(?:(?:(?:can|could|would|will) you )?(?:please )?(?: me)? |(?:go with|make it|i'll take|i'll go with) )?(?:(?=[aftw])(?:((?:(?:(?:the|that|this) (?:(?=[iot])(?:one|item|thing|object|)) )?(?:way|all the way|furthest|farthest) (?:over )?(?:to|on|at) the left(?: side)?|the (?:one|) (?:on|to) my (?:very )?far left)|(?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:very )?(?:last|end) (?:(?=[iopt])(?:one|item|thing|piece|object|)) (?:over )?on the left|(?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:(?=[iopt])(?:one|item|thing|piece|object|))|whoever|whatever|whichever)(?:(?=[ '])(?:'s| is| that's| that is| which is))? (?:(?:all the way|way|f[au]rthest) )?(?:over )?(?:on|to|at) the (?:very )?(?:extreme|far|outer) left(?: side)?|(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:very )?leftmost (?:(?=[iopt])(?:one|item|thing|piece|object|))))|((?:(?:(?:the|that|this) (?:(?=[iot])(?:one|item|thing|object|)) )?(?:way|all the way|furthest|farthest) (?:over )?(?:to|on|at) the right(?: side)?|the (?:one|) (?:on|to) my (?:very )?far right)|(?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:very )?(?:last|end) (?:(?=[iopt])(?:one|item|thing|piece|object|)) (?:over )?on the right|(?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:(?=[iopt])(?:one|item|thing|piece|object|))|whoever|whatever|whichever)(?:(?=[ '])(?:'s| is| that's| that is| which is))? (?:(?:all the way|way|f[au]rthest) )?(?:over )?(?:on|to|at) the (?:very )?(?:extreme|far|outer) right(?: side)?|(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:very )?rightmost (?:(?=[iopt])(?:one|item|thing|piece|object|))))|((?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:(?=[iopt])(?:one|item|thing|piece|object|))|whoever|whatever|whichever)(?:(?=[ '])(?:'s| is| that's| that is| which is))? (?:(?:standing|sitting|lying) )?(?:(?:closest to|nearest(?: to)?) you|(?:right|just|directly) (?:by|beside|next to) you))|((?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:(?=[iopt])(?:one|item|thing|piece|object|))|whoever|whatever|whichever)(?:(?=[ '])(?:'s| is| that's| that is| which is))? (?:(?:standing|sitting|lying) )?f[au]rthest (?:away )?from you)|((?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:(?=[iopt])(?:one|item|thing|piece|object|))|whoever|whatever|whichever)(?:(?=[ '])(?:'s| is| that's| that is| which is))? (?:(?:standing|sitting|lying) )?(?:(?:closest to|nearest(?: to)?) me|(?:right|just|directly) (?:by|beside|next to) me))|((?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:(?=[iopt])(?:one|item|thing|piece|object|))|whoever|whatever|whichever)(?:(?=[ '])(?:'s| is| that's| that is| which is))? (?:(?:standing|sitting|lying) )?f[au]rthest (?:away )?from me)|((?:(?:whichever|the|that|this) (?:(?=[iost])(?:one|object|thing|item|spot)) (?:my|the) (?:crosshairs?|cursor|pointer|reticle) (?:is|are) (?:on|over|pointing at)|(?:the|this|that) (?:(?=[iost])(?:one|spot|thing|object|item)) (?:that )?i(?:'m| am) (?:looking|staring|pointing) (?:straight |directly |right )?at(?: right now)?)|(?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:(?=[iopt])(?:one|item|thing|piece|object|))|whoever|whatever|whichever) (?:that |which )?i(?:'m| am) (?:currently |now |still )?(?:staring|looking|gazing|aiming) (?:(?=[drs])(?:directly |right |straight |squarely |dead ))?at(?: dead on)?(?: right now| now| at the moment)?|(?:(?:(?=[tw])(?:the|this|that|whichever|whatever)) (?:(?=[iopt])(?:one|item|thing|piece|object|))|whoever|whatever|whichever)(?:(?=[ '])(?:'s| is| that's| that is| which is))? (?:right |directly )?(?:in|under|beneath) (?:my|the) (?:crosshairs?|sights))))(?:,? (?:give (?:it|that|this) (?:a|an|another|a quick) | (?:it|that|this)))?(?:,? (?:(?=[ciptw])(?:please|thanks|thank you||(?:can|could|would|will) you|if you can)))?(?:[.!] i(?:'ll| will) (?:(?:shut|close|cover) (?:both )?my eyes|look away)(?: now| for a second)?)?[.?!]?\\z");
            internal static readonly Regex Chinese = Form("\\A(?:,?)?(?:(?=[就挑换改要选顺])(?:就|就是|换成|改成|选|挑|要|顺着))?(?:(?=[可能请麻])(?:请|麻烦你?|能不能|可以|能))?(?:帮我|给我|替我)?(?:把|将|(?:一下|下)?)?(?:(?:这|那)?(?:两|2)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]?(?:(?=[中之当里])(?:里|中|里面|当中|之间)))?(?:(?=[与从右和左我挨最离距跟靠])(?:((?:(?:最)?左(?:边|侧|手边)?(?:上)?最(?:靠|贴)?(?:边|外)(?:(?=[上头缘边面])(?:上|头|面|缘|边))?|(?:最)?靠左(?:边|侧)(?:上)?(?:最)?(?:外面|头|尽头|到底))(?:的)?(?:那一?|这一?)?[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]??|(?:最(?:靠|偏)?左(?:(?=[侧头手端边面])(?:边|手边|面|侧|端|头))?|靠左到头|左边尽头)(?:的?(?:(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样])?|的?(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]|的)|(?:从)?左(?:边)?(?:起|数)(?:头一|第一|第1)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]?)|((?:(?:最)?右(?:边|侧|手边)?(?:上)?最(?:靠|贴)?(?:边|外)(?:(?=[上头缘边面])(?:上|头|面|缘|边))?|(?:最)?靠右(?:边|侧)(?:上)?(?:最)?(?:外面|头|尽头|到底))(?:的)?(?:那一?|这一?)?[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]??|(?:最(?:靠|偏)?右(?:(?=[侧头手端边面])(?:边|手边|面|侧|端|头))?|靠右到头|右边尽头)(?:的?(?:(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样])?|的?(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]|的)|(?:从)?右(?:边)?(?:起|数)(?:头一|第一|第1)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]?)|((?:(?:离|距离?|挨着?)你(?:最|更)?近|(?:跟|和|与)你(?:的)?距离最短)(?:的?(?:(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样])?|的?(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]|的))|((?:(?:离|距离?|挨着?)你(?:最|更)?远|(?:跟|和|与)你(?:的)?距离最长)(?:的?(?:(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样])?|的?(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]|的))|((?:(?:离|距离?|挨着?)我(?:最|更)?近|(?:跟|和|与)我(?:的)?距离最短)(?:的?(?:(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样])?|的?(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]|的))|((?:(?:离|距离?|挨着?)我(?:最|更)?远|(?:跟|和|与)我(?:的)?距离最长)(?:的?(?:(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样])?|的?(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]|的))|(我(?:这会儿|现在|眼下|此刻)?(?:的)?(?:(?:眼睛|目光|视线)?(?:正在|正|一直)?(?:盯|看|瞄|注视)着|(?:目光|视线|准星)(?:正在|正)?(?:对着|对准|瞄着|指着))的(?:(?:[这那]一?|一)[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样]?|)?)))(?:,?(?:请|麻烦你?|直接|先)?(?:帮我|给我|替我)?(?:(?=[一下起过])(?:过去|过来|一下|起来|下))?)?(?:就行|就好|就可以)?[吗吧啦啊呀呢哦]?(?:[,?.!](?:(?=[位其别地我方角谢])(?:|谢谢|谢啦|别(?:丢|掉|漏)(?:了|啦|啊|哦)?|(?:别的|其他的|其它的)(?:我|我们)?(?:都|也|全|还)?(?:有了?|要用|留着)|(?:位置|方向|角度|地方)(?:已经|现在|刚好)?(?:对了|正好|合适了?)|我(?:猜|估计|看)(?:还|应该|也|大概)?(?:(?=[不只大得最有])(?:不到|不满|最多|大约|只有|得有|有))?[零一二两三四五六七八九十百千万0-9]{1,7}(?:(?=[克公分千厘斤毫秒米])(?:公斤|千克|克|斤|米|厘米|毫米|秒|分钟)))))?[.?!]?\\z");
            internal static readonly Regex Unbound = Form("(?<![a-z])(?:(?=[atw])(?:the|this|that(?! (?:(?=[cdhmsw])(?:can|could|will|would|should|may|might|has|had|did|does)) )|a|an|whichever|whatever)) (?!(?:very )?(?:(?=[ceflmnors])(?:first|last|end|other|same|only|single|next|closest|nearest|f[au]rthest|(?:(?:far|extreme|outer) )?(?:left|right)(?:most)?|middle|cent(?:er|re))) (?:(?=[iopt])(?:one|thing|piece|item|object|))(?![a-z]))(?:(?!(?:(?=[afiot])(?:the|a|an|that|this|on|in|of|at|to|for|is|one)) )[a-z][a-z-]{1,22} ){1,3}(?:(?=[iopt])(?:one|thing|piece|item|object|))(?![a-z])|(?:(?=[右对左盯看瞄视近远])(?:[左右](?:(?=[侧头手端边])(?:边|手边|头|侧|端))?|[远近]|[看盯瞄视]着|对着|对准))的?[这那]一?[个件块张只本枚颗袋箱盏把位台辆条份瓶杯套支根片幅扇朵双对架盘样][一-鿿]{1,6}的(?:|[,.!?]|\\z)");
        }

        Result Bearing(Result prior, Utterance u, string text, TurnContext frame, long tick,
            string offered, bool edit)
        {
            // Never invalidate a live suggestion to speculate on another one.
            int a = u.Actions.Count, n = u.Names.Count;
            if (glossary == null || text.Length > 160 || n > 1 || n == 1 && u.Names[0].Ids.Count < 2 ||
                a == 0 && offered == "" || a > 2 || u.Verbs.Count > 1) return prior;
            string line = u.Line;
            if (prior.Route == "preview")
            {
                switch (prior.Reason)
                {
                    case "left": case "right": case "gaze": case "alignment":
                    case "player_near": case "player_far": case "actor_near": case "actor_far":
                    case "viewpoint": case "explicit_axis": case "axis":
                        if (BearingForms.Unbound.IsMatch(line)) return Hold("unresolved_modifier");
                        break;
                }
                return prior;
            }
            if (prior.Route == "cancel" && (prior.Reason != "withdrawn" || !line.Contains("别")))
                return prior;
            bool english = line.IndexOf(' ') >= 0;
            if (english)
            {
                if (a > 1 || line.IndexOf('?') >= 0 && (a == 0 ||
                    !line.Contains(" you ") && !line.Contains(" you?") && !line.Contains("please?"))) return prior;
                // A registered past-tense form can mask a report as an imperative.
                if (a != 0)
                {
                    string form = u.Actions[0].Alias;
                    if (form.Length > 4 && form.EndsWith("ed",StringComparison.Ordinal) ||
                        form.Length > 5 && form.EndsWith("ing",StringComparison.Ordinal) ||
                        form.EndsWith("s",StringComparison.Ordinal) && !form.EndsWith("ss",StringComparison.Ordinal))
                        return prior;
                }
            }
            else
            {
                if (line.IndexOf('?') >= 0 && (a == 0 || !line.Contains("吗?"))) return prior;
                if (line.Contains("别\ue000") != (a == 2) ||
                    a == 2 && u.Actions[0].Alias != u.Actions[1].Alias) return prior;
                if (n == 1 && (line.Contains("\ue001里") || line.Contains("\ue001中") ||
                    line.Contains("\ue001当中") || line.Contains("\ue001之间")) && u.Names[0].Ids.Count != 2)
                    return prior;
            }
            if (edit && a == 0 && !(line.StartsWith("就",StringComparison.Ordinal) ||
                line.Contains("改成") || line.Contains("换成") || line.Contains("go with ") || line.Contains("make it ")))
                return prior;
            Match m = (english ? BearingForms.English : BearingForms.Chinese).Match(line);
            if (!m.Success) return prior;
            string op = a == 0 ? offered : u.Verbs.First();
            if (offered != "" && offered != op || !HasVerb(op) || glossary.Missing(text,frame)) return prior;

            // The host resolves the entire category and validates eligibility,
            // ties, the gaze threshold and the current observation revision.
            int axis = 0;
            while (axis < Queries.Length && !m.Groups[axis+1].Success) ++axis;
            if (axis == Queries.Length) return prior;
            string query = n == 0 ? Queries[axis] : Queries[axis].Replace("one",u.Names[0].Alias);
            var fresh = live.Ask(query,frame,tick,op);
            if (fresh.Route != "preview") return prior;
            if (fresh.Verb != op || fresh.Reason != Reasons[axis] ||
                n == 1 && !u.Names[0].Ids.Contains(fresh.TargetId))
            {
                live.Invalidate();
                return prior;
            }
            return new Result(fresh,"viewpoint");
        }
    }
}
