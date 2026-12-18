using System;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        /// <summary>Only a current, confirmed preview can be settled. No raw line is retained.</summary>
        public Result Ask(string input, TurnContext context, long tick, string offeredVerb = "") =>
            Answer(input,context,tick,offeredVerb,"");

        // The regex budget is a wall-clock limit. If the platform suspends
        // a match, retire the ticket. Only an explicit, standalone imperative
        // can still be recognized, never a new action or a replacement.
        static bool ImmediateStop(string text)
        {
            if (string.IsNullOrWhiteSpace(text) || text.Length>256) return false;
            int end=0;
            while (end<text.Length && ".!。！;；\n".IndexOf(text[end])<0) ++end;
            string command=text.Substring(0,end).Trim().ToLowerInvariant();
            if (command.StartsWith("please ",StringComparison.Ordinal))
                command=command.Substring(7).TrimStart();
            if (command.StartsWith("请",StringComparison.Ordinal))
                command=command.Substring(1).TrimStart();
            switch (command)
            {
                case "stop": case "stop now": case "stop there": case "stop right there":
                case "stop it": case "hold it": case "hold it there": case "hold on":
                case "wait": case "wait a second": case "never mind": case "nevermind":
                case "cancel": case "cancel that": case "cancel it": case "cancel everything":
                case "abort": case "call it off": case "disregard that": case "stand down":
                case "停": case "停下": case "停下来": case "马上停下": case "停手":
                case "等等": case "等一下": case "等一等": case "先停一下": case "先别动":
                case "算了": case "不做了": case "撤回": case "撤销": case "全部撤销":
                case "取消": case "取消操作": case "全部取消": case "取消刚才的操作":
                    return true;
                default: return false;
            }
        }

        Result ExpireRead(string text)
        {
            // Keep the timeout visible in telemetry, including on a stop.
            return Current=Hold("timeout",ImmediateStop(text) ? "cancel" : "clarify");
        }

        internal Result Answer(string input, TurnContext context, long tick, string offeredVerb, string subject)
        {
            if (input != null && glossary != null && !string.IsNullOrEmpty(offeredVerb) && subject == "" &&
                input.Length <= 34 && (input.Contains("别的都") || input.Contains("我自己来")))
            {
                try { input = ScopeRemainder(input); }
                catch (RegexMatchTimeoutException) { return ExpireRead(input); }
            }
            var shown = ReadLine(input, context, tick, offeredVerb, out Utterance parsed, out string foldedRequest);
            if (shown.Reason=="timeout") return ExpireRead(input);
            var response=HearResult(input,context,tick,offeredVerb,subject,parsed,foldedRequest,shown);
            if (response.Reason=="timeout") return ExpireRead(input);
            if (glossary==null) return response;
            string s=parsed?.Line ?? foldedRequest ?? "";
            try
            {
                if ((response.Route=="none" || response.Route=="clarify" || response.Route=="cancel" || response.Route=="preview") &&
                    parsed!=null && s.Length<=112)
                {
                    var update=ResponseContext(response,parsed,foldedRequest??Normalize(input),context,tick,offeredVerb,subject);
                    if (update!=null) response=Current=update;
                }
                if (subject=="" && parsed!=null && response.Route!="preview" && parsed.Names.Count>0 && s.Length<=96)
                {
                    var grounded=SlotTurn(response,parsed,foldedRequest??Normalize(input),context,tick,offeredVerb);
                    if (grounded!=null) response=Current=grounded;
                }
                if (subject!="" && offeredVerb!="" && parsed!=null && s.Length<=112 &&
                    (parsed.Actions.Count>=2 || ReviseCue.IsMatch(s)))
                {
                    var reviseUpdate=ReviseTurn(response,parsed,foldedRequest??Normalize(input),context,tick,offeredVerb,subject);
                    if (reviseUpdate!=null) response=Current=reviseUpdate;
                }
                if (parsed!=null && parsed.Names.Count>0 && s.Length<=112 && AmendCue.IsMatch(s))
                {
                    var change=AmendTurn(response,parsed,foldedRequest??Normalize(input),context,tick,offeredVerb,subject);
                    if (change!=null) response=Current=change;
                }
                if (subject=="" && parsed!=null && parsed.Names.Count==0 && s.Length<=100 &&
                    (response.Route=="none" || response.Route=="clarify"))
                {
                    var relative=RelativeTurn(response,parsed,foldedRequest??Normalize(input),context,tick,offeredVerb);
                    if (relative!=null) response=Current=relative;
                }
                if (subject=="" && parsed!=null && parsed.Names.Count==1 && s.Length<=100 &&
                    (response.Route!="preview" || parsed.Actions.Count>=1 && s.IndexOf(' ')>=0))
                {
                    var arg=ArgumentTurn(response,parsed,foldedRequest??Normalize(input),context,tick,offeredVerb);
                    if (arg!=null) response=Current=arg;
                }
                if (subject=="" && parsed!=null && s.Length<=112 && Guard15Cue.IsMatch(s))
                {
                    var guard15=Guard15Authority(response,parsed,foldedRequest??Normalize(input),context,tick,offeredVerb);
                    if (guard15!=null) response=Current=guard15;
                }
                // A final stop may have short-circuited the initial mark pass.
                if (parsed==null && shown.Route=="cancel" && response.Route=="preview")
                {
                    string withdrawal=foldedRequest??Normalize(input);
                    if (RebaseEndStop.IsMatch(withdrawal) && !RebaseReported.IsMatch(withdrawal) &&
                        !S.ChatQuote.IsMatch(withdrawal) && !AccountQuotation.IsMatch(withdrawal))
                        return Current=Hold("group_withdrawal","cancel");
                }
                if (parsed!=null && s.Length<=112 && (offeredVerb!="" || parsed.Names.Count>0) &&
                    RebaseCue.IsMatch(s))
                {
                    var replacement=RebaseTurn(response,parsed,foldedRequest??Normalize(input),context,tick,offeredVerb,subject);
                    if (replacement!=null) response=Current=replacement;
                }
                if (response.Route=="clarify" && (response.Reason=="unspecified" || response.Reason=="pending_choice")
                    && ReviewPersonal.IsMatch(s) && !ReviewQuestion.IsMatch(s))
                    return Current=Hold("personal_aside","none");
                if (response.Route=="preview" && parsed!=null && parsed.Names.Count==1 && s.Length<=72 &&
                    (s.IndexOf('了')>=0 || s.IndexOf('过')>=0 || s.IndexOf('着')>=0) &&
                    SuitableAccount(parsed,foldedRequest??Normalize(input)))
                    return Current=Hold("observation","none");
                if (response.Route=="clarify" && response.Reason!="timeout" && response.Reason!="invalid" &&
                    response.Reason!="stale" && parsed!=null && parsed.Names.Count==1 && s.Length<=72 &&
                    (s.IndexOf('了')>=0 || s.IndexOf('过')>=0 || s.IndexOf('着')>=0) &&
                    SuitableAccount(parsed,foldedRequest??Normalize(input)))
                    return Current=Hold("observation","none");
                if (response.Route!="preview" && parsed!=null && s.Length>=4 && s.Length<=112 &&
                    (response.Route=="none" ? (offeredVerb!="" && subject=="" ||
                        parsed.Names.Count==1 && parsed.Actions.Count==0) :
                        offeredVerb!="" && parsed.Names.Count==0 &&
                        (response.Route=="clarify" || response.Reason=="interruption")))
                {
                    var suitable=SuitableTurn(response,parsed,foldedRequest??Normalize(input),offeredVerb,subject);
                    if (suitable!=null)
                    {
                        if (suitable.Route=="preview" && FrameCue.IsMatch(s))
                            suitable=CurrentSpeech(suitable,parsed,foldedRequest??Normalize(input),context,tick) ?? suitable;
                        return Current=suitable;
                    }
                }
                if (parsed==null && response.Route=="none" && response.Reason=="observed" &&
                    s.Length>=12 && s.Length<=192 && FrameNow.IsMatch(s) && FrameCue.IsMatch(s))
                {
                    var cited=Mark(s,context);
                    var renewed=CurrentSpeech(response,cited,s,context,tick);
                    if (renewed!=null) return Current=renewed;
                }
                if (parsed!=null && s.Length>=5 && s.Length<=160 &&
                    (response.Route=="preview" || parsed.Actions.Count>0 && parsed.Names.Count>0) &&
                    FrameCue.IsMatch(s))
                {
                    var disposition=CurrentSpeech(response,parsed,foldedRequest??Normalize(input),context,tick);
                    if (disposition!=null) return Current=disposition;
                }
                if (parsed!=null && s.Length>=4 && s.Length<=112 &&
                    parsed.Names.Count<=2 && parsed.Actions.Count<=2 &&
                    (parsed.Names.Count!=1 || parsed.Actions.Count==0 || parsed.Names[0].Ids.Count!=1 ||
                     IncompleteMarked.IsMatch(s)))
                {
                    var pendingScope=IncompleteScope(response,parsed,input,offeredVerb,subject);
                    if (pendingScope!=null) return Current=pendingScope;
                }
                if (response.Route!="preview") return response;
                if (s=="") s=Normalize(input);
                if (s.Length>=3)
                {
                    if (s.Length<=112 && (s.IndexOf('都')>=0 || s.Contains("them") || s.Contains("both") ||
                        s.Contains("either") || s.Contains("俩") || s.Contains("两")) && SlotAllStop.IsMatch(s))
                        return Current=Hold("group_withdrawal","cancel");
                    if (subject=="" && s.Length<=112 && parsed!=null && parsed.Names.Count==1 &&
                        (s.IndexOf(' ')>=0 ? (SlotPersonal.IsMatch(s) && !SlotService.IsMatch(foldedRequest??Normalize(input))) || SlotOver.IsMatch(s) : SlotEnquiry.IsMatch(s)))
                        return Current=Hold("permission_or_delay","none");
                    if (ReviewRelation.IsMatch(s)) return Current=Hold("other_participant");
                    if ((ReviewCite.IsMatch(s) || ReviewDoubt.IsMatch(s)) &&
                        !ReviewRecommit.IsMatch(s) && !RevisionReadBack.IsMatch(s))
                        return Current=Hold("reported_or_uncertain","none");
                    if ((s.IndexOf(',')>=0 && ReviewListener.IsMatch(s) && !ListenerHere(s)) ||
                        (s.IndexOf(' ')>=0 && ReviewConflict.IsMatch(s)))
                        return Current=Hold("unclear_participant");
                }
            }
            catch (RegexMatchTimeoutException) { return ExpireRead(input); }
            return response;
        }

        // An ambiguous command can arrive here without a marked utterance.
        // Check that preliminary name against the actual listener table.
        bool ListenerHere(string line)
        {
            string prefix=line.Substring(0,line.IndexOf(','));
            foreach (var row in vocabulary)
                if (row.role==Address && row.alias==prefix) return true;
            return false;
        }

        static readonly Regex Guard15Cue = new Regex("order|request|command|instruction|until |till |等|慢着|且慢|刚|已经|方才|之前|昨[天晚]|上次|早就|错了|[与跟和]|nothing to do|irrelevant|mistake|accident|in error|about to say|going to say|gonna say|nearly said|almost said|wrong |keep |leave |(?:i|we|he|she|they) (?:may|might|could) |(?:[我他她咱]们?)(?:可能|也许|或许|没准儿?|说不定|大概)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Two = new Regex("^(?:(?:|sorry|my mistake|oops|oh|hey|actually|哎呀?|抱歉|不好意思)[,!.] ?){0,2}([^,;.!?…—:]{1,64}?)(?: ?[,;.!…—:]{1,4} ?(?:but |但(?:是)?)?| but )([^,;.!?…—:]{1,72}?)(?:,? (?:thanks|please|)|,?(?:谢谢|拜托了|))?([.!?]?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Revoke = new Regex("^(?:(?:|sorry|my mistake|oops|oh|hey|actually|哎呀?|抱歉|不好意思)[,!.] ?){0,2}(?:please )?(?:strike|scratch|scrap|withdraw|retract|rescind|cancel|void|nix|drop) (?:(?:the|my|that|this) )?(?: (?:order|request|command|instruction)|[a-z-]{2,18}(?:tion|ing|ment) (?:order|request|command|instruction)|(?:order|request|command|instruction) to  (?:the |this |that )?)(?: ?[,;.!…—:]{1,4} ?(?:(?:the|our|my|that|this|their|your) [a-z-]{2,18}|it|we|they|)(?:'s|'re| is| are| was| were)(?: (?!not\\b|please\\b|instead\\b|but\\b|and\\b)[a-z'-]{1,15}){1,6})?(?:,? (?:thanks|please|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Pause = new Regex("^(?:please )?(?:hang on|hold (?:it|up|on)|wait(?: a (?:moment|sec|second|minute))?|not yet|one moment)$|^(?:先)?(?:等等|等一?下|等会儿?|慢着|且慢|等一等|稍等(?:一?下)?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Until = new Regex("^(?:(?:please )?(?:don't|do not) (?: (?:(?:it|anything|anyone|anybody|any of them|one|them|either|either one|both|this|that)|(?:the |this |that )?)|do anything) (?:until|till) (?:(?:i|we|you|they|he|she|it)(?:'ve|'s|'m|'re|'d)?|(?:the |my |our )?(?:|[a-z-]{2,14}))(?: (?!instead\\b|or\\b|and\\b|but\\b|please\\b)(?:[a-z'-]{1,16}||)){1,8}|(?:在)?等?[我你他她]们?[㐀-鿿]{1,8}之?前(?:先)?(?:别|不要|不用|甭)(?:[把给将]?|)|等[我你他她]们?[㐀-鿿]{1,8}再(?:[把给将]?|))$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15AfterPause = new Regex("^(?:(?:|sorry|my mistake|oops|oh|hey|actually|哎呀?|抱歉|不好意思)[,!.] ?){0,2}(?:先)?(?:等等|等一?下|等会儿?|慢着|且慢|等一等|稍等(?:一?下)?) ?[,;.!…—:]{1,4} ?(?:先)?(?:别|不要|不用|甭)(?:[把给将]?|) ?[,;.!…—:]{1,4} ?等我[㐀-鿿]{1,6}[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Report = new Regex("^(?:(?:|[小老阿][㐀-鿿]{1,2}|[我他她咱]们?|同事|队友|伙伴|同学|有人)(?:刚刚?|刚才|已经|方才|之前|昨天|昨晚|上次|早就)(?:已经|才|还|又|就)?|(?:刚刚?|刚才|已经|方才|之前|昨天|昨晚|上次|早就)(?:已经|才|还|又|就)?(?:|[小老阿][㐀-鿿]{1,2}|[我他她咱]们?|同事|队友|伙伴|同学|有人))(?:给|替|帮|把|为|将|对)?(?:过了?|了)[㐀-鿿]{0,5}(?: ?[,;.!…—:]{1,4} ?(?:(?:下[来去]|出[来去]?|走了|掉了|了|到|得|完|成)[㐀-鿿0-9]{1,14}|(?:结果|后来|最后|当时|还好|居然|竟然)[㐀-鿿0-9]{1,14}))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15QuotedSlip = new Regex("^(?:(?:please )?(?:repeat|quote|say|read|recite|translate|echo)(?: after me| this| these words)?|(?:he|she|they|it|the note|the sign) (?:said|says|read|reads)|复述|重复|转述|[他她你]说) ?[,;.!…—:]{1,4} ?(?:(?:|sorry|my mistake|oops|oh|hey|actually|哎呀?|抱歉|不好意思)[,!.] ?){0,2}(?:i (?:(?:was (?:about|going) to say|was gonna say|(?:almost|nearly) said) (?:the |this |that )?|(?:pointed (?:at|to)|clicked on|selected|tapped|picked|chose|said|named) (?:the |this |that )? (?:by (?:mistake|accident)|in error)|(?:accidentally|mistakenly) (?:pointed (?:at|to)|clicked on|selected|tapped|picked|chose|said|named) (?:the |this |that )?)|(?:我(?:刚才|刚刚)?|刚才我?|刚刚我?)(?:点|选|指|拿|按|说)错了)(?=[ ,;.!?…—:]|$)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Slip = new Regex("^(?:i (?:(?:was (?:about|going) to say|was gonna say|(?:almost|nearly) said) (?:the |this |that )?|(?:pointed (?:at|to)|clicked on|selected|tapped|picked|chose|said|named) (?:the |this |that )? (?:by (?:mistake|accident)|in error)|(?:accidentally|mistakenly) (?:pointed (?:at|to)|clicked on|selected|tapped|picked|chose|said|named) (?:the |this |that )?)|(?:我(?:刚才|刚刚)?|刚才我?|刚刚我?)(?:点|选|指|拿|按|说)错了)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Abandoned = new Regex("^(?:(?:|sorry|my mistake|oops|oh|hey|actually|哎呀?|抱歉|不好意思)[,!.] ?){0,2}(?:i (?:(?:was (?:about|going) to say|was gonna say|(?:almost|nearly) said) (?:the |this |that )?|(?:pointed (?:at|to)|clicked on|selected|tapped|picked|chose|said|named) (?:the |this |that )? (?:by (?:mistake|accident)|in error)|(?:accidentally|mistakenly) (?:pointed (?:at|to)|clicked on|selected|tapped|picked|chose|said|named) (?:the |this |that )?)|(?:我(?:刚才|刚刚)?|刚才我?|刚刚我?)(?:点|选|指|拿|按|说)错了)(?=[ ,;.!?…—:]|$)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Aside = new Regex("^(?:(?:这(?:事|个)?|那件事)?[跟与和](?:毫?无关(?:系)?|没(?:有)?(?:什么|任何|半点)?关系|一点关系[也都]没有|不相干)|(?:it has |that has )?nothing to do with (?:the |this |that )?|(?:the |this |that )? (?:is irrelevant|has nothing to do with (?:it|this|that)))$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Speculation = new Regex("^(?:(?:i|we|he|she|they) (?:may|might|could) (?:just |not |still |also |even )? (?:the |my |your |our |this |that )?(?: (?:myself|ourselves|themselves|himself|herself|later|tomorrow|next|afterwards|too))?|(?:[我他她咱]们?)(?:可能|也许|或许|没准儿?|说不定|大概)(?:还?会|想|要|打算)?(?:先|再|自己)?(?:[把给将]?|)(?:一下|下|呢|吧)?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Isolated = new Regex("(?:^|[.!?;…] ?)(?:(?:i|we|he|she|they) (?:may|might|could) (?:just |not |still |also |even )? (?:the |my |your |our |this |that )?(?: (?:myself|ourselves|themselves|himself|herself|later|tomorrow|next|afterwards|too))?|(?:[我他她咱]们?)(?:可能|也许|或许|没准儿?|说不定|大概)(?:还?会|想|要|打算)?(?:先|再|自己)?(?:[把给将]?|)(?:一下|下|呢|吧)?)(?:[.!?;…]|$)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Alternate = new Regex("^(?:(?:the |this |that )? instead|(?:换成?|改成?|换为|改为|还是)(?:吧|就好|就行)?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Choice = new Regex("^(?:(?:i (?:mean|meant|need|want|choose)|i'd like|make it|go with|let(?:'s| us) (?:go(?: with| for)?|choose|pick|do|take)) (?:the |this |that )?(?: instead)?|(?:我?(?:说|指|要|选|要选)的是|(?:我)?(?:选|要|选择)|改成|换成|就选)(?:吧|就好|就行)?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Order = new Regex("^(?:(?:let(?:'s| us) )?(?:please |just )? (?:the |this |that )?(?: instead| for me)?|(?:还是|换成|改成)?(?:请你?|替我|帮我|给我|麻烦你?)?(?:[把给将]?|)(?:一下|下|吧|就好)?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Polite = new Regex("^(?:(?:could|would|will|can) you (?:please  (?:the |this |that )?(?: instead)?| (?:the |this |that )? instead)|(?:能|可以|能不能|能否)(?:请你?|麻烦你?|帮我|替我)(?:[把给将]?|)(?:一下|下)?(?:吗|么)?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15It = new Regex("^(?:please |just )? it(?: instead| for me)?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Passive = new Regex("^(?:i want|i need|i'd like|i would like) (?:the |this |that )? ([a-z]{2,22}ed(?: (?:up|down|off|on|out|over|back))?)(?: instead)?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Group = new Regex("^(?:(?:|sorry|my mistake|oops|oh|hey|actually|哎呀?|抱歉|不好意思)[,!.] ?){0,2}(?:please |just )? (?:the |this |that )? ?[,;.!…—:]{1,4} ?(?:(?:sorry|no|wait|actually|oops) ?[,;.!…—:]{1,4} ?)?(?:i mean(?:t)? (?:the |this |that )?|(?:i mean(?:t)? )?(?:please |just )? (?:the |this |that )?) ?[,;.!…—:]{1,4} ?wrong (?:,? (?:thanks|please|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15State = new Regex("^(?:please )?(?:keep|leave) (?:the |this |that )? (?:as (?:it is|is)|where it is|running|online|on|open|going)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex Guard15Nominal = new Regex("^(?:what i|all i|the only thing i) (?:need|want) is an? ([a-z]{4,22}ion)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        // Restore verbs only while testing a non-command clause. A noun stays
        // opaque, including any verb-like substring inside its proper name.
        static string Guard15Words(string clause, Utterance u, int offset)
        {
            if (clause.IndexOf(Verb)<0) return clause;
            for (int i=u.Actions.Count-1; i>=0; --i)
            {
                var action=u.Actions[i];
                int p=action.Position-offset;
                if (p>=0 && p<clause.Length && clause[p]==Verb)
                    clause=clause.Substring(0,p)+action.Alias+clause.Substring(p+1);
            }
            return clause;
        }

        // A productive nominalization is evidence only if exactly one
        // registered whole predicate owns all compatible spellings.
        string Guard15NominalOwner(string noun)
        {
            var ids=new HashSet<string>(StringComparer.Ordinal);
            PhraseVote(ids,"e"+noun);
            if (noun.EndsWith("tion",StringComparison.Ordinal))
            {
                string stem=noun.Substring(0,noun.Length-3);
                PhraseVote(ids,"e"+stem);
                PhraseVote(ids,"e"+stem+"e");
            }
            return ids.Count==1 ? ids.First() : "";
        }

        static string Guard15Action(Span action)
        {
            return action.Ids.Count==1 && !SpatialInflected.IsMatch(action.Alias) &&
                !PhraseRules.Hazard.IsMatch(action.Alias) ? action.Ids.First() : "";
        }

        Result Guard15Authority(Result shown, Utterance u, string text, TurnContext frame,
            long tick, string offered)
        {
            bool proposed=shown.Route=="preview";
            string s=u.Line;
            int n=u.Names.Count, v=u.Actions.Count;
            if (text.Length>160 || n>3 || v>3 || s.IndexOf('\0')>=0 ||
                (!proposed && shown.Route!="none" && shown.Route!="clarify" && shown.Route!="cancel") ||
                shown.Reason=="timeout" || shown.Reason=="invalid" || shown.Reason=="quoted_turn" ||
                shown.Reason=="continuation" || shown.Reason=="alias_collision" || shown.Reason=="stale" ||
                shown.Reason=="listener_unknown" || shown.Reason=="missing_selection") return null;
            Result Unproved() => proposed ? Hold("unconfirmed_scope") : null;
            if (proposed && Guard15QuotedSlip.IsMatch(s)) return Hold("reported_correction","none");
            if (S.ChatQuote.IsMatch(text) || AccountQuotation.IsMatch(text)) return null;
            if (n==1 && v>0 && v<=2 && u.Verbs.Count==1 && Guard15Report.IsMatch(s))
                return proposed || shown.Route=="clarify" ? Hold("completed_event","none") : null;
            var two=Guard15Two.Match(s);
            bool question=two.Success && two.Groups[3].Value=="?";
            string left=two.Groups[1].Value, right=two.Groups[2].Value;
            string opening=two.Success ? Guard15Words(left,u,two.Groups[1].Index) : "";
            // A global pause doesn't require a unique named object.
            if (!question && shown.Route!="cancel" &&
                (Guard15Revoke.IsMatch(s) || Guard15AfterPause.IsMatch(s) ||
                 (two.Success && Guard15Pause.IsMatch(opening) && Guard15Until.IsMatch(right))))
                return Hold("direct_withdrawal","cancel");
            if (n==0) return null;

            int pick=-1;
            string op="";
            if (n==3 && (v==1 || v==2) && Guard15Group.IsMatch(s))
            {
                // An afterthought may refer to the class common to both
                // objects. It cannot introduce a third selected object.
                var shared=u.Names[2].Ids;
                if (!shared.Contains(RepairTarget(u.Names[0],frame)) ||
                    !shared.Contains(RepairTarget(u.Names[1],frame)) ||
                    shared.Count<2 || Guard15Action(u.Actions[0])=="") return Unproved();
                pick=1;
                op=Guard15Action(u.Actions[v-1]);
            }
            else if (!two.Success)
            {
                if (proposed && Guard15Isolated.IsMatch(s)) return Hold("speaker_intention","none");
                return proposed && u.Names[0].Ids.Contains(shown.TargetId) && Guard15Abandoned.IsMatch(s)
                    ? Hold("abandoned_mention","none") : null;
            }
            else if (n==1 && (Guard15State.IsMatch(opening) ||
                (Guard15Speculation.IsMatch(left) && Guard15It.IsMatch(right))))
            {
                // Preserving an existing state gives no authority to carry
                // out an offered change. Require a separate explicit need.
                if (question || u.Collision) return Unproved();
                if (v>0 && Guard15It.IsMatch(right)) op=Guard15Action(u.Actions[v-1]);
                else
                {
                    var nominal=Guard15Nominal.Match(Guard15Words(right,u,two.Groups[2].Index));
                    if (!nominal.Success) return v==0 && proposed && shown.Verb==offered ? Unproved() : null;
                    op=Guard15NominalOwner(nominal.Groups[1].Value);
                }
                pick=0;
            }
            else
            {
                bool slip=Guard15Slip.IsMatch(opening);
                // A possible future act by the speaker can neither supply
                // the verb missing from a choice nor select its own object.
                bool front=slip || Guard15Aside.IsMatch(opening) || Guard15Speculation.IsMatch(left) ||
                    (n==2 && Guard15State.IsMatch(opening) && Guard15Order.IsMatch(right));
                if (!front && !Guard15Speculation.IsMatch(right) &&
                    !Guard15Aside.IsMatch(Guard15Words(right,u,two.Groups[2].Index))) return null;
                if (n!=2 || u.Collision) return Unproved();
                pick=front ? 1 : 0;
                var answer=two.Groups[front ? 2 : 1];
                bool polite=Guard15Polite.IsMatch(answer.Value);
                if (question && !(front && polite)) return Unproved();
                if (Guard15Choice.IsMatch(answer.Value) || Guard15Alternate.IsMatch(answer.Value)) op=offered;
                else if (polite || Guard15Order.IsMatch(answer.Value))
                {
                    int pos=answer.Index+answer.Value.IndexOf(Verb);
                    foreach (var action in u.Actions)
                        if (action.Position==pos) op=Guard15Action(action);
                }
                else if (slip)
                {
                    var m=Guard15Passive.Match(answer.Value);
                    if (m.Success)
                    {
                        var form=PhraseRules.Passive.Match("get "+Item+" "+m.Groups[1].Value);
                        if (form.Success) op=PhraseInflect(form);
                    }
                }
            }
            if (op=="" || !HasVerb(op) || offered!="" && !HasVerb(offered) ||
                shown.Route=="cancel" && (n!=1 || shown.Reason!="withdrawn" || !Guard15State.IsMatch(opening)))
                return Unproved();
            string id=RepairTarget(u.Names[pick],frame);
            if (id=="" || ToneStop.IsMatch(u.Names[pick].Alias)) return Unproved();
            if (n>1)
            {
                string other=RepairTarget(u.Names[1-pick],frame);
                if (other=="" || other==id) return Unproved();
            }
            if (proposed && shown.Verb==op && shown.TargetId==id && !glossary.Missing(text,frame)) return null;
            // Recheck the complete original wording and the current frame.
            // The normal command reader must issue the exact pair itself.
            return BindEditPair(op,id,"current_clause",text,frame,tick);
        }

        static readonly Regex IncompleteMarked = new Regex("[让叫“\"'「『]|请我| to |另|别的|other |different |没",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteSpeaker = new Regex("[让叫“\"'「『]|请我| to ",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteExclusion = new Regex("另|别的|other |different ",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteDifferent = new Regex("^(?:(?:(?:|oh|hey|no|wait|sorry|oops|nope|actually|my mistake|hang on)[,.!] ){0,2}(?:(?:i (?:mean|meant|was thinking of|want|wanted)|make it|switch to|go with|let's use) |(?:(?:(?:could|would|can|will) you|would you mind) )?(?:please |just )?(?:do|handle|take|pick|choose|use|try|go with|go for|switch to|make it|) )?(?:(?:the|that|this|some) other|another|a different) (?:|one)(?: instead| for me)?|(?:(?:|哦|哎|啊|嗯|抱歉|不好意思|不对|哎呀), ?)?(?:(?:帮我|给我|替我|帮忙|麻烦你?|请你?|劳驾|拜托你?))?(?:(?:换|换成|改用|改成|更换|换用|换作)|用|挑|选|)?(?:另(?:外)?一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种段枝页幅颗柄串艘架盏面道层盒处]|别的)?(?:)?(?:吧|呗|了)?)[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteKeep = new Regex("^(?:(?:(?:|哦|哎|啊|嗯|抱歉|不好意思|不对|哎呀), ?)?(?:先|暂时|现在先|暂且|目前先|就先)?(?:维持|保持|保留|留着)(?:它的|现在的|目前的)?(?:原样|原状|现状|现在这样|现在的样子|不变)(?:吧|就好|就行|先)?(?:[,;.!] ?(?:(?:[我他她你咱]们?|有人|大家|别人)(?:待会儿?|等(?:下|一下|会儿?)|一会儿?|回头|之后|稍后|晚点儿?|过会儿?|有需要|到时候|明天)|(?:待会儿?|等(?:下|一下|会儿?)|一会儿?|回头|之后|稍后|晚点儿?|过会儿?|有需要|到时候|明天)我(?:们)?)(?:再|会再|来)?(?:跟你说|叫你|喊你|找你|通知你|告诉你|说|决定|联系你|给你信号|跟你讲)(?:一声|一下|吧)?)?|(?:(?:|well|oh(?: hey)?|hey|wow|huh|look|actually),? )?(?:please )?(?:keep|leave) (?:it|that|this|everything|things) (?:as (?:it is|is|they are)|the way (?:it is|they are)|unchanged|alone)(?: for now)?(?:[,;.!] (?:i|we)(?:'ll| will) (?:tell you|let you know|call you|ask you|give you a signal)(?: later| again| when (?:i'm|we're) ready)?)?)[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteReported = new Regex("^(?:(?:(?:(?:|well|oh(?: hey)?|hey|wow|huh|look|actually),? )?(?:(?:i|we|you|he|she|they|it)|(?:(?:the|that|this|our|my|your|their) (?:|[a-z][a-z-]{1,18})|)|(?:the|our|my) [a-z-]{1,16} [a-z-]{1,16}|someone|somebody|) (?:just |once |only |actually )?(?:said|says|wrote|reads|read|asked|whispered|shouted|called out|yelled|announced|told (?:me|you|us)|kept saying|was saying)|(?:(?:|哦|哎|啊|嗯|抱歉|不好意思|不对|哎呀), ?)?(?:(?:[我他她你咱]们?|有人|大家|别人)|||[㐀-鿿]{1,5}(?:上|里|中))(?:刚才|刚刚|以前|当时|曾经|之前|还|又|曾)?(?:说|喊|写|写着|写的|说的|念|念着|嚷|叫|问|提到|说过|喊过|讲过|讲)(?:了|是|的是|一句|了句)?)[:,]? ?(?:\"[^\"]{1,84}\"|“[^”]{1,84}”|「[^」]{1,84}」|『[^』]{1,84}』|'[^']{1,84}')|(?:\"[^\"]{1,84}\"|“[^”]{1,84}”|「[^」]{1,84}」|『[^』]{1,84}』|'[^']{1,84}')[,，]? ?(?:(?:(?:i|we|you|he|she|they|it)|(?:(?:the|that|this|our|my|your|their) (?:|[a-z][a-z-]{1,18})|)|(?:the|our|my) [a-z-]{1,16} [a-z-]{1,16}|someone|somebody|) (?:just |once |only |actually )?(?:said|says|wrote|reads|read|asked|whispered|shouted|called out|yelled|announced|told (?:me|you|us)|kept saying|was saying)|(?:(?:[我他她你咱]们?|有人|大家|别人)|||[㐀-鿿]{1,5}(?:上|里|中))(?:刚才|刚刚|以前|当时|曾经|之前|还|又|曾)?(?:说|喊|写|写着|写的|说的|念|念着|嚷|叫|问|提到|说过|喊过|讲过|讲)(?:了|是|的是|一句|了句)?)|(?:(?:|well|oh(?: hey)?|hey|wow|huh|look|actually),? )?(?!(?:i|we) )(?:(?:i|we|you|he|she|they|it)|(?:(?:the|that|this|our|my|your|their) (?:|[a-z][a-z-]{1,18})|)|(?:the|our|my) [a-z-]{1,16} [a-z-]{1,16}|someone|somebody|) (?:just |once |only |actually )?(?:said|says|wrote|reads|read|asked|whispered|shouted|called out|yelled|announced|told (?:me|you|us)|kept saying|was saying) (?:not )?to (?:please )? (?:(?:the|that|this|our|my|your|their) )?(?: (?:up|in|on|off|out|back|over|away|down|around|through)| (?:yesterday|earlier(?: today)?|before|once|just now|already|last (?:night|time|week|year|month)|(?:that|this) (?:morning|afternoon|evening|time)|(?:an?|one|two|three) [a-z]{2,10} ago))?|(?:(?:|哦|哎|啊|嗯|抱歉|不好意思|不对|哎呀), ?)?(?![我咱])(?:(?:[我他她你咱]们?|有人|大家|别人)|||[㐀-鿿]{1,5}(?:上|里|中))(?:刚才|刚刚|以前|当时|曾经|之前|还|又|曾)?(?:说|喊|写|写着|写的|说的|念|念着|嚷|叫|问|提到|说过|喊过|讲过|讲)(?:了|是|的是|一句|了句)?(?:让我|让你|叫我|请我|叫你|让我去|让大伙儿)(?:先|再|别|不要)?(?:[把给将]?|)(?:一下|过)?)[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteEvent = new Regex("^(?:(?:|well|oh(?: hey)?|hey|wow|huh|look|actually),? )?(?:(?:(?:the|that|this|our|my|your|their) |) (?:just |already |suddenly |even |never |once |also )?(?:[a-z][a-z-]{1,16}ed|lit|went|fell|rose|broke|came|ran|stuck|froze|blew|shook|slid|flew|sank|swung|spun|bent|rang|tore|grew|burnt|got|lost|took|gave|woke|shone|made|left|saw|sent|found|told|chose|became)(?: (?:up|in|on|off|out|back|over|away|down|around|through))?(?: (?:(?:yesterday|earlier(?: today)?|before|once|just now|already|last (?:night|time|week|year|month)|(?:that|this) (?:morning|afternoon|evening|time)|(?:an?|one|two|three) [a-z]{2,10} ago)|(?:in|on|at|during|after|before|for|by|from|near|under|behind|inside|outside) (?:the|that|this|our|my|your|their) (?:[a-z-]{2,14} )?(?:|[a-z][a-z-]{1,18})|once|twice|again|too (?:soon|late|early)|(?:an?|one|two|three) [a-z-]{2,12} (?:late|early|ago)|(?:late|early|suddenly|unexpectedly))){0,2}|(?:nobody|no one|none of (?:us|them|you))(?:'s| (?:has|had|have))? (?:ever |yet |even |already )?(?:[a-z][a-z-]{1,16}ed|lit|went|fell|rose|broke|came|ran|stuck|froze|blew|shook|slid|flew|sank|swung|spun|bent|rang|tore|grew|burnt|got|lost|took|gave|woke|shone|made|left|saw|sent|found|told|chose|became)(?: (?:up|in|on|off|out|back|over|away|down|around|through))? (?:(?:the|that|this|our|my|your|their) )?(?: (?:(?:since|before|when) (?:(?:(?:the|that|this|our|my|your|their) (?:|[a-z][a-z-]{1,18})|)|(?:i|we|you|he|she|they|it)) (?:(?:[a-z][a-z-]{1,16}ed|lit|went|fell|rose|broke|came|ran|stuck|froze|blew|shook|slid|flew|sank|swung|spun|bent|rang|tore|grew|burnt|got|lost|took|gave|woke|shone|made|left|saw|sent|found|told|chose|became)|was|were)(?: (?:(?:up|in|on|off|out|back|over|away|down|around|through)|under|here|there|ready|gone|late|early|new|closed))?|(?:(?:yesterday|earlier(?: today)?|before|once|just now|already|last (?:night|time|week|year|month)|(?:that|this) (?:morning|afternoon|evening|time)|(?:an?|one|two|three) [a-z]{2,10} ago)|(?:in|on|at|during|after|before|for|by|from|near|under|behind|inside|outside) (?:the|that|this|our|my|your|their) (?:[a-z-]{2,14} )?(?:|[a-z][a-z-]{1,18})|once|twice|again|too (?:soon|late|early)|(?:an?|one|two|three) [a-z-]{2,12} (?:late|early|ago)|(?:late|early|suddenly|unexpectedly))|yet))?|(?:(?:(?:the|that|this|our|my|your|their) (?:|[a-z][a-z-]{1,18})|)|it|that|this)(?:'s| is| was| looks| seems) (?:much |a bit |even |far )?(?:[a-z-]{2,14}er|(?:more|less) [a-z-]{2,16}) than (?:(?:i|we|you|he|she|they|it) (?:am|are|is|was|were|do|does|did|thought|expected|remember)|me|us|him|her|them|(?:(?:the|that|this|our|my|your|their) (?:|[a-z][a-z-]{1,18})|)))[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteAside = new Regex("^(?:(?:|well|oh(?: hey)?|hey|wow|huh|look|actually),? )?(?:(?:(?:it(?:'s| is| was)|(?:sure|certainly|really) is) (?:getting |so |really |quite |too )?(?!(?:one|it|this|that|you|me|ours|mine|yours|here|there|not|never|off|on) )[a-z-]{2,16} (?:in (?:here|there)|out (?:here|there)|outside|inside|upstairs|downstairs|here|there|today|(?:behind|under|over|near|inside|outside|by|in|around|on) (?:the|that|this|our|my|your|their) (?:|[a-z][a-z-]{1,18}))(?: (?:in (?:here|there)|out (?:here|there)|outside|inside|upstairs|downstairs|here|there|today|(?:behind|under|over|near|inside|outside|by|in|around|on) (?:the|that|this|our|my|your|their) (?:|[a-z][a-z-]{1,18})))?)|(?:i(?:'m| am) (?:going to|about to|gonna)|we(?:'re| are) (?:going to|about to|gonna)) [a-z-]{2,16}(?: any (?:second|moment))?, (?:i|we) can (?:already |really |just )?(?:feel|hear|see|tell|sense|smell|taste) (?:it|that)(?: coming| now)?)[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteHistory = new Regex("^(?:(?:|哦|哎|啊|嗯|抱歉|不好意思|不对|哎呀), ?)?(?:(?:本来|原来|原本|向来|一直|平时|通常|经常|天生|自己|一开始|正常|刚才|以前)(?:都|也|就|就是)?[㐀-鿿0-9]{1,10}, ?(?:[我他她你咱]们?|有人|大家|别人)(?:也|根本|还|又|压根儿?|之前|可|并)?没(?:有)?(?:把|将|给|再|去|动手|手动|开|做|用|弄|拿|按|帮忙|特意)?(?:?|)(?:过|过了|呢)?|(?:(?:当时|那时(?:候)?|那天|那会儿?|原先|以前|之前|早先|刚刚?|刚才|方才|上次|昨天|昨晚|早上)[㐀-鿿]{2,12}(?:时|的时候)?, ?[㐀-鿿]{1,6}(?:正好|恰好|已经|突然|忽然|刚好|刚刚|就|也|又|还|都)[㐀-鿿]{1,8}了)|(?:[我他她你咱]们?|有人|大家|别人)(?:也|根本|还|又|压根儿?|之前|可|并)?没(?:有)?(?:把|将|给|再|去|动手|手动|开|做|用|弄|拿|按|帮忙|特意)?(?:?|)(?:过|过了|呢)?)[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteIntervention = new Regex("请|拜托|麻烦|帮我|给我|替我|劳驾|现在|马上|立刻|接着|还是|别|不要|不许|不用|不必|不准|没让|没叫|没说|没请|没要|没打算|先不|算了|取消|撤[回销]|作废|停[下了]|改成|换成|今天|这次|这回|这就|就[它他她]",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteSelfLast = new Regex("^(?:(?:|oh|hey|no|wait|sorry|oops|nope|actually|my mistake|hang on)[,.!] ){0,2}(?:(?:(?:(?:could|would|can|will) you|would you mind) )?(?:please |just )?(?:do|handle|take|pick|choose|use|try|go with|go for|switch to|make it|) |i (?:mean|meant|want|need) |let's (?:do|take|use|try) )(?:(?:the|that|this|our|my|your|their) )?(?: instead| this time| for me)?(?:,? please)?(?:[,;?!.] |[ ](?:but|and) )(?:and |but )?(?:i|we)(?:'ll| can| will| could|'m going to|'re going to) (?:just |easily )?(?:do|take|take care of|handle|look after|deal with|sort out|cover|manage|) (?:(?:the|that|this|our|my|your|their) )?(?: myself| ourselves| here| on my own| on our own)?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteSelfFirst = new Regex("^(?:(?:|oh|hey|no|wait|sorry|oops|nope|actually|my mistake|hang on)[,.!] ){0,2}(?:i|we)(?:'ll| can| will| could|'m going to|'re going to) (?:just |easily )?(?:do|take|take care of|handle|look after|deal with|sort out|cover|manage|) (?:(?:the|that|this|our|my|your|their) )?(?: myself| ourselves| here| on my own| on our own)?(?:[,;?!.] |[ ](?:but|and) )(?:and |but )?(?:(?:(?:(?:could|would|can|will) you|would you mind) )?(?:please |just )?(?:do|handle|take|pick|choose|use|try|go with|go for|switch to|make it|) |i (?:mean|meant|want|need) |let's (?:do|take|use|try) )(?:(?:the|that|this|our|my|your|their) )?(?: instead| this time| for me)?(?:,? please)?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteChoice = new Regex("^(?:(?:|oh|hey|no|wait|sorry|oops|nope|actually|my mistake|hang on)[,.!] ){0,2}(?:(?:(?:i (?:mean|meant|was thinking of|want|wanted)|make it|switch to|go with|let's use) |(?:(?:(?:could|would|can|will) you|would you mind) )?(?:please |just )?(?:do|handle|take|pick|choose|use|try|go with|go for|switch to|make it|) )(?:the|that|this) (?:other )?(?:|[a-z][a-z-]{1,18}) (?:(?:(?:that|which|who) )?(?:(?:i|we|you|he|she|they|it) )?(?:(?:was|were) (?:just )?[a-z-]{2,16}ing|(?:just |already )?(?:[a-z][a-z-]{1,16}ed|lit|went|fell|rose|broke|came|ran|stuck|froze|blew|shook|slid|flew|sank|swung|spun|bent|rang|tore|grew|burnt|got|lost|took|gave|woke|shone|made|left|saw|sent|found|told|chose|became)|)(?: (?:(?:up|in|on|off|out|back|over|away|down|around|through)|at|to|about|for|with|from))?(?: (?:yesterday|earlier(?: today)?|before|once|just now|already|last (?:night|time|week|year|month)|(?:that|this) (?:morning|afternoon|evening|time)|(?:an?|one|two|three) [a-z]{2,10} ago))?)(?: instead| for me)?|(?:the|that|this) (?:other )?(?:|[a-z][a-z-]{1,18}) (?:(?:(?:(?:that|which|who) )?(?:(?:i|we|you|he|she|they|it) )?(?:(?:was|were) (?:just )?[a-z-]{2,16}ing|(?:just |already )?(?:[a-z][a-z-]{1,16}ed|lit|went|fell|rose|broke|came|ran|stuck|froze|blew|shook|slid|flew|sank|swung|spun|bent|rang|tore|grew|burnt|got|lost|took|gave|woke|shone|made|left|saw|sent|found|told|chose|became)|)(?: (?:(?:up|in|on|off|out|back|over|away|down|around|through)|at|to|about|for|with|from))?(?: (?:yesterday|earlier(?: today)?|before|once|just now|already|last (?:night|time|week|year|month)|(?:that|this) (?:morning|afternoon|evening|time)|(?:an?|one|two|three) [a-z]{2,10} ago))?)|(?:with|in|on|inside|under|beside|near|behind|by|from|wearing|next to) (?:(?:(?:the|that|this|our|my|your|their)|a|an|his|her) )?(?:[a-z][a-z-]{1,15} ){0,3}(?:|[a-z][a-z-]{1,18}))[,.] (?:(?:do|can|could|would|did) )?you (?:remember|recall|know|see) which (?:one|it (?:is|was)|i mean))[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteLocated = new Regex("^(?:(?:|oh|hey|no|wait|sorry|oops|nope|actually|my mistake|hang on)[,.!] ){0,2}(?:(?:i (?:mean|meant|was thinking of|want|wanted)|make it|switch to|go with|let's use) |(?:(?:(?:could|would|can|will) you|would you mind) )?(?:please |just )?(?:do|handle|take|pick|choose|use|try|go with|go for|switch to|make it|) )(?:the|that|this) (?:other )?(?:|[a-z][a-z-]{1,18}) (?:with|in|on|inside|under|beside|near|behind|by|from|wearing|next to) (?:(?:(?:the|that|this|our|my|your|their)|a|an|his|her) )?(?:[a-z][a-z-]{1,15} ){0,3}(?:|[a-z][a-z-]{1,18})(?: instead| for me)?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteUnseen = new Regex("^(?:(?:|oh|hey|no|wait|sorry|oops|nope|actually|my mistake|hang on)[,.!] ){0,2}(?:(?:i (?:mean|meant|was thinking of|want|wanted)|make it|switch to|go with|let's use) |(?:(?:(?:could|would|can|will) you|would you mind) )?(?:please |just )?(?:do|handle|take|pick|choose|use|try|go with|go for|switch to|make it|) )(?:(?:the|that|this|some) other|another|a different) (?!one(?: |$|[.?!]))[a-z-]{2,18}(?: instead| for me)?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteRelative = new Regex("^(?:(?:|哦|哎|啊|嗯|抱歉|不好意思|不对|哎呀), ?)?(?:(?:(?:我想选|我想要|我要|选|我选|就选|就要|就按|就挑|就|用|换成|改成|麻烦用|帮我选|还是)|我(?:想|要|想要|刚才|说|指)[㐀-鿿]{0,4}的是)(?:(?:[我他她你咱]们?|有人|大家|别人))?(?:当时|那时(?:候)?|那天|那会儿?|原先|以前|之前|早先|刚刚?|刚才|方才|上次|昨天|昨晚|早上)[㐀-鿿]{1,14}的(?:[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种段枝页幅颗柄串艘架盏面道层盒处]|来|那个来)(?:吧|呗|就好|啊|了)?(?:, ?(?:我|我们)?(?:都|又|刚才|也|实在)?(?:没|没能|没法|没来得及|无法|没太|没怎么)(?:看清|听清|记清|瞧清|看见|听见|瞧见|看到|认出|弄清|记住|看懂|听懂)(?:楚)?[㐀-鿿]{0,8}(?:啥|什么|谁|哪[㐀-鿿]{0,3}|哪个|哪儿|哪里)(?:了|呢)?)?|(?:就|要|找|就是|用)[㐀-鿿]{1,8}的(?:那儿|那里|那个地方|这儿|这里)(?:, ?(?:等下|等等|等一下|慢着|等会儿?))?(?:, ?[㐀-鿿]{1,8}(?:没了|不见了|消失了|找不到了))?, ?(?:刚才|刚刚|原来)?(?:在|是|跑到|到|去哪)?(?:哪儿|哪里|哪边|哪块|哪去了)(?:了|来着|呢)?|(?:我想|给我|帮我|麻烦|先)?(?:换|换成|改用|改成|更换|换用|换作)[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种段枝页幅颗柄串艘架盏面道层盒处][㐀-鿿]{1,7}的(?:(?:([㐀-鿿])一?\\1|试一下|就行|就好|吧|呗))?)[.?!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteReplace = new Regex("^(?:(?:|哦|哎|啊|嗯|抱歉|不好意思|不对|哎呀), ?)?(?:再|帮我|麻烦|先)?(?:换|换成|改用|改成|更换|换用|换作)(?:另|另外)?一([个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种段枝页幅颗柄串艘架盏面道层盒处])(?:|[㐀-鿿]|([㐀-鿿])一?\\2|试一下|来用)?(?:吧|呗|就好)?, ?(?:别|不要|不用|甭|不)(?:再)?(?:用|选|挑|上|动|拿|碰|)[这那]一?\\1(?:了|啦|吧)?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompletePronoun = new Regex("^(?:(?:(?:|哦|哎|啊|嗯|抱歉|不好意思|不对|哎呀), ?)?(?:你|您)?(?:能不能|可不可以|能否|能|可以|方便|可否|麻烦你?|请你?)(?:(?:帮我|给我|替我|帮忙|麻烦你?|请你?|劳驾|拜托你?))?(?:[把将给]?[它他她]|[它他她])(?:一下|下)?(?:给[我咱]们?[㐀-鿿]{1,3})?(?:吗|么|不|行吗|好吗|行不行|吧)?|(?:(?:|well|oh(?: hey)?|hey|wow|huh|look|actually),? )?(?:(?:can|could|will|would) you (?:please )?|please ) (?:it|that|this)(?: for me| please)?)[.?!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex IncompleteGap = new Regex("^(?:(?:|哦|哎|啊|嗯|抱歉|不好意思|不对|哎呀), ?)?(?:(?:(?:[我他她你咱]们?|有人|大家|别人))?(?:当时|那时(?:候)?|那天|那会儿?|原先|以前|之前|早先|刚刚?|刚才|方才|上次|昨天|昨晚|早上)[㐀-鿿]{1,14}的[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种段枝页幅颗柄串艘架盏面道层盒处],? ?(?:帮我|给我|替我|帮忙|麻烦你?|请你?|劳驾|拜托你?)|(?:帮我|给我|替我|帮忙|麻烦你?|请你?|劳驾|拜托你?)(?:给|替|把|为|将|向|帮)(?![它他她])[㐀-鿿]{1,7}?)([㐀-鿿]{1,4}?)(?:一下|一点|一些|[一几两]?[个遍次处道张根把点块层枚条杯口瓶片份圈滴件])([㐀-鿿]{1,6}?)(?:吧|呗|啊|呀|哦|好吗|行吗)?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        // An aspect particle may separate the two halves of a registered
        // predicate. The noun before the split is unknown, so this can
        // establish a request for clarification only.
        bool IncompletePredicate(string line)
        {
            var m=IncompleteGap.Match(line);
            if (!m.Success) return false;
            string head=m.Groups[1].Value, tail=m.Groups[2].Value;
            for (int start=0; start<head.Length; ++start)
                if (PhraseKey("q"+head.Substring(start)+tail)!="") return true;
            return false;
        }

        // No command is issued here. Hold invalidates the current receipt
        // and these reasons cannot renew the old subject or an offered verb.
        Result IncompleteScope(Result shown, Utterance u, string input, string offered, string subject)
        {
            string s=u.Line;
            int n=u.Names.Count, v=u.Actions.Count;
            bool proposed=shown.Route=="preview", stop=shown.Route=="cancel", silent=shown.Route=="none";
            if (!proposed && !stop && !silent && shown.Route!="clarify" ||
                input==null || offered==null || s.IndexOf('\0')>=0 ||
                input.Length>160 && Normalize(input).Length>160) return null;
            switch (shown.Reason)
            {
                case "timeout": case "invalid": case "stale": case "unconfigured":
                case "quoted_turn": case "continuation": case "alias_collision":
                case "listener_unknown": case "missing_selection": return null;
            }
            bool context=offered!="", latin=s.IndexOf(' ')>=0;
            if (n==0 && !stop && (s.Contains("持") || s.Contains("留") ||
                s.Contains("keep ") || s.Contains("leave ")) && IncompleteKeep.IsMatch(s))
                return Hold("preserve_state","cancel");
            if (!silent && IncompleteSpeaker.IsMatch(s) &&
                IncompleteReported.IsMatch(s)) return Hold("attributed_words","none");
            if (n==2)
            {
                if (!proposed || !latin || !(s.Contains(" i") || s.Contains(" we") ||
                    s.StartsWith("i",StringComparison.Ordinal) || s.StartsWith("we",StringComparison.Ordinal))) return null;
                int claim=IncompleteSelfLast.IsMatch(s) ? 0 : IncompleteSelfFirst.IsMatch(s) ? 1 : -1;
                if (claim<0) return null;
                var ids=u.Names[claim].Ids;
                return ids.Count==1 && ids.Contains(shown.TargetId) ? null : Hold("need_distinction");
            }
            if (!silent)
            {
                if (latin && v==0 && (n!=0 || s.Contains(" than ")) && IncompleteEvent.IsMatch(s))
                    return Hold("completed_event","none");
                if (latin && n==0 && v==0 && context && IncompleteAside.IsMatch(s))
                    return Hold("personal_aside","none");
                if ((s.Contains("没") || s.Contains("了")) && IncompleteHistory.IsMatch(s) &&
                    !IncompleteIntervention.IsMatch(s)) return Hold("completed_event","none");
            }
            // A request for a different item is incompatible with reusing
            // the prior subject, even when that is the only named match.
            if (subject!="" && (silent || proposed && subject==shown.TargetId) &&
                IncompleteExclusion.IsMatch(s) && IncompleteDifferent.IsMatch(s))
                return Hold("need_distinction");
            if (!silent && !proposed && !stop || n==1 && u.Names[0].Ids.Count==1) return null;
            if (context && n==0 && (s.Contains("换") || s.Contains("改")) && IncompleteReplace.IsMatch(s))
                return Hold("need_distinction");
            if (context && (s.Contains("那") || s.Contains("这") || s.Contains("的来")) &&
                IncompleteRelative.IsMatch(s))
                return Hold("need_distinction");
            if (stop) return null;
            // A locative may already be grounded by the host's actual
            // viewpoint. A remembered event has no such spatial witness.
            if (latin && (context || v>0) && (IncompleteChoice.IsMatch(s) ||
                !proposed && IncompleteLocated.IsMatch(s) ||
                n==0 && subject!="" && IncompleteUnseen.IsMatch(s))) return Hold("need_distinction");
            if (n==0 && subject=="" && v==1 && IncompletePronoun.IsMatch(s))
                return Hold("need_distinction");
            if (n==0 && v==0 && (s.Contains("麻烦") || s.Contains("帮") || s.Contains("我") ||
                s.Contains("请") || s.Contains("劳驾") || s.Contains("拜托")) && IncompletePredicate(s))
                return Hold("need_distinction");
            return null;
        }

        Result HearResult(string input, TurnContext context, long tick, string offeredVerb, string subject,
            Utterance parsed, string foldedRequest, Result shown)
        {
            if (glossary!=null && input!=null && input.Length<=120 && input.IndexOf(' ')>=0 &&
                (shown.Route=="preview" || shown.Route=="clarify" || shown.Route=="none") &&
                shown.Reason!="invalid" && shown.Reason!="timeout" && shown.Reason!="quoted_turn" &&
                shown.Reason!="continuation" && shown.Reason!="unconfigured")
            {
                try
                {
                    string normalized=(foldedRequest ??= Normalize(input));
                    if (VoiceParticle_end.IsMatch(normalized))
                    {
                        var joined=SplitAction(normalized,context,tick,offeredVerb,subject);
                        if (joined!=null) return Current=joined;
                    }
                }
                catch (RegexMatchTimeoutException) { return Current=Hold("timeout"); }
            }
            if (shown.Reason=="alias_collision" && shown.Route=="clarify" && glossary!=null)
            {
                try { return Current=Homonym((foldedRequest ??= Normalize(input)),context,tick,offeredVerb) ?? shown; }
                catch (RegexMatchTimeoutException) { return Current=Hold("timeout"); }
            }
            if (input != null && input.Length >= 8 && input.Length <= 160 &&
                (shown.Route == "clarify" || shown.Route == "none" || shown.Route == "preview" || shown.Route == "cancel") &&
                shown.Reason != "invalid" && shown.Reason != "timeout" &&
                (input.IndexOf("cancel",StringComparison.OrdinalIgnoreCase) >= 0 ||
                 input.IndexOf("stop",StringComparison.OrdinalIgnoreCase) >= 0 ||
                 input.IndexOf("drop",StringComparison.OrdinalIgnoreCase) >= 0 ||
                 input.IndexOf("call off",StringComparison.OrdinalIgnoreCase) >= 0 ||
                 input.Contains("取消") || input.Contains("作废") || input.Contains("撤销") ||
                 input.Contains("停下") || input.Contains("撤回")))
            {
                try
                {
                    if (Request.FinalWithdrawal.IsMatch((foldedRequest ??= Normalize(input))))
                        return Current = Hold("last_sentence","cancel");
                }
                catch (RegexMatchTimeoutException) { return Current = Hold("timeout"); }
            }
            if ((shown.Route != "preview" && shown.Route != "clarify" && shown.Route != "none" && shown.Route != "cancel") ||
                shown.Reason == "invalid" || shown.Reason == "timeout" || shown.Reason == "alias_collision" ||
                shown.Reason == "continuation" || shown.Reason == "quoted_turn" ||
                string.IsNullOrWhiteSpace(input) || input.Length > 256 || context == null || offeredVerb == null)
                return shown;
            try
            {
                var text = (foldedRequest ??= Normalize(input));
                var scopeRoute = ScopeIntent(text,parsed,offeredVerb);
                if (scopeRoute != null) return Current = scopeRoute;
                var veto=LastClause(text);
                if (shown.Route!="cancel" && veto!=null && veto.Reason=="reported_tail" && glossary!=null && input.Length<=64)
                {
                    if (parsed==null) parsed=Mark(text,context);
                    if (parsed.Actions.Count==1 && parsed.Verbs.Count==1 && !parsed.Collision && DirectExtent.IsMatch(parsed.Line))
                        veto=DeicticChoice(veto,parsed,text,context,tick,offeredVerb,subject) ?? veto;
                }
                if (veto!=null) return Current = veto;
                if (glossary != null && input.Length <= 160 && DeicticCandidate(text) && DeicticForms.Hint.IsMatch(text))
                {
                    if (parsed == null) parsed = Mark(text,context);
                    var spatial = DeicticChoice(shown,parsed,text,context,tick,offeredVerb,subject);
                    if (spatial != null) return Current = spatial;
                }
                if (shown.Reason == "unavailable")
                {
                    if (subject != "" || glossary == null || input.Length > 160 ||
                        !ClassBearing(text) || text.Any(c=>c>=0xe0ff && c<=0xe1ff)) return shown;
                    if (parsed == null) parsed = Mark(text,context);
                    if (parsed.Line.Length > 96 || parsed.Line.IndexOf('\0') >= 0) return shown;
                    return Current = ClassChoice(shown,parsed,text,context,tick,offeredVerb,"") ?? shown;
                }
                if (shown.Route=="cancel" && shown.Reason=="withdrawn" && input.Length<=64 &&
                    CommandLanguage.IsLiteralStop(text)) return shown;
                if (glossary != null && input.Length <= 160 && text.Length >= 5)
                {
                    if (parsed == null) parsed = Mark(text,context);
                    var ordered = OrderedTurn(parsed,text,context,tick,offeredVerb,subject);
                    if (ordered != null) return Current = Reconcile(ordered,parsed,text,context,tick,offeredVerb,subject);
                }
                if (subject != "" && offeredVerb != "" && glossary != null && input.Length <= 160 &&
                    !S.ChatQuote.IsMatch(text))
                {
                    if (glossary.Missing(text,context)) return shown.Route == "preview" ?
                        Current = Hold("missing_selection") : shown;
                    if (parsed == null) parsed = Mark(text,context);
                    var linked = ContinueTurn(parsed,context,tick,offeredVerb,subject);
                    if (linked != null) return Current = Reconcile(FocusTurn(Resolve(linked,parsed,text,context,tick,offeredVerb,subject),parsed,text,context,tick,offeredVerb,subject),parsed,text,context,tick,offeredVerb,subject);
                }
                if (parsed == null) parsed = Mark(text,context);
                var first = Revisit(shown,text,parsed,context,tick,offeredVerb) ?? shown;
                if (S.ChatQuote.IsMatch(text))
                {
                    var delivered=OutsideQuote(Review(first,parsed,subject),parsed,text,context,tick,offeredVerb,subject);
                    if (glossary!=null && parsed.Names.Count==2 && parsed.Actions.Count==2)
                    {
                        var spoken=SpeechAccount(delivered,parsed,text,context,tick,offeredVerb,subject);
                        if (spoken!=null) return Current=spoken;
                    }
                    if (glossary!=null && (VoiceCounter.IsMatch(parsed.Line) || VoiceReportedStop.IsMatch(parsed.Line) || VoiceAssignment.IsMatch(parsed.Line)))
                        return Current=WhoActs(delivered,parsed,text,context,tick) ?? delivered;
                    return Current=delivered;
                }
                var reply = Reassess(first,parsed,text,context,tick,offeredVerb,subject);
                return Current = Reconcile(FocusTurn(Resolve(reply,parsed,text,context,tick,offeredVerb,subject),parsed,text,context,tick,offeredVerb,subject),parsed,text,context,tick,offeredVerb,subject);
            }
            catch (RegexMatchTimeoutException) { return Current = Hold("timeout"); }
        }

        static readonly Regex ToneRemainder = new Regex("^([㐀-鿿]{3,24}[,，])(?:(?:其他的|其余的|剩下的|别的)我自己来|别的(都[㐀-鿿]{2,3}))([。.！!]?)$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex ToneBarrier = new Regex("不|撤|算|停|取消|作废|等|缓|甭|勿|禁|免|别(?!的)|先前|刚才|说|问|听|叫|让|吗|呢|么|谁|哪|什么|还是|或者|可能|好像|如果|要是|假如|过去|曾经|改成|换成|暂时|一下再|不用|回头|之后|有空|自己(?!来[。.！!]?$)",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard ToneRetraction = new LiteralGuard("^(?:(?:[,!.;… ]{1,4})?(?:(?:oh|hey|oops|whoa|nope|well|actually|sorry|no)[,!.;… ]{1,4}){0,2}(?:(?:i|we) (?:just |already )?(?:said|meant|told you to)[,: ]{1,3})?(?:(?:hold (?:it|up|on)|hang on|wait(?: a (?:moment|minute|sec|second))?)[,!.;… ]{1,4})?(?:please )?(?:nix|scrap|scratch|retract|withdraw|rescind) (?:that|it|this|(?:my |the )?(?:last )?(?:request|order|instruction))(?:,? (?:please|thanks|for now|yet|after all))?(?:, )?(?:[.!;] (?!please |instead |actually |let's |i mean |make |try |go |do |can you |could you )[^.!?;:]{1,64})?|[^.!?;:“”「」\"]{1,80}[.!;] ?(?:[,!.;… ]{1,4})?(?:please )?(?:nix|scrap|scratch|retract|withdraw|rescind) (?:that|it|this|(?:my |the )?(?:last )?(?:request|order|instruction))(?:,? (?:please|thanks|for now|yet|after all))?(?:, )?|(?:[,!.;… ]{1,4})?(?:(?:oh|hey|oops|whoa|nope|well|actually|sorry|no)[,!.;… ]{1,4}){0,2}(?:hold (?:it|up|on)|hang on|wait(?: a (?:moment|minute|sec|second))?)[,!.;… ]{1,4}(?:please )?no (?:more )?(?!(?:problem|worries|rush|doubt|kidding|wonder|pressure|hurry|joke)(?:[ ,.!]|$))(?:|[a-z][a-z'-]{1,18})(?:,? (?:please|thanks|for now|yet|after all))?(?:, )?(?:[.!;] (?!please |instead |actually |let's |i mean |make |try |go |do |can you |could you )[^.!?;:]{1,64})?|(?:[,!.;… ]{1,4})?(?:我(?:都|刚才|刚刚)?说[, ]?)?(?:哎|喂|啊)?(?:(?:等等|等一?下|等会儿?|等一?等|慢着|且慢|打住|停一下)){1,2}[,!.;… ]{1,4}(?:(?!先给|先把|帮我|给我|换成|改成|还是|要不)[^!?;.,:…“”「」\"]{1,24}[,!.;… ]{1,4})?(?:你)?(?:先|暂时|都)?(?:别|不要|甭|不用)(?!的|人|忘|急|担心|紧张|怕|太|那么|这么)(?:|[㐀-鿿]{1,4})[了啦啊呀吧]?(?:,)?|[^.!?;:“”「」\"]{1,80}[.!;] ?(?:[,!.;… ]{1,4})?(?:哎|喂|啊)?(?:(?:等等|等一?下|等会儿?|等一?等|慢着|且慢|打住|停一下)){1,2}[,!.;… ]{1,4}(?:(?!先给|先把|帮我|给我|换成|改成|还是|要不)[^!?;.,:…“”「」\"]{1,24}[,!.;… ]{1,4})?(?:你)?(?:先|暂时|都)?(?:别|不要|甭|不用)(?!的|人|忘|急|担心|紧张|怕|太|那么|这么)(?:|[㐀-鿿]{1,4})[了啦啊呀吧]?(?:,)?)[.!…]{0,3}$", 20, "hang on|hold it|hold on|hold up|nix |rescind |retract |scrap |scratch |wait|withdraw |且慢|停一下|慢着|打住|等一下|等一等|等下|等会|等等");
        static readonly Regex ToneControlAlias = new Regex("^(?:(?:nix|scrap|scratch|retract|withdraw|rescind)(?: it| that| this)?|(?:hold (?:it|up|on)|hang on|wait(?: a (?:moment|minute|sec|second))?)|(?:等等|等一?下|等会儿?|等一?等|慢着|且慢|打住|停一下))[.!…]{0,3}$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex ToneReported = new Regex("^(?:(?:(?:he|she|they|someone||(?!(?:we|you) )[a-z][a-z'-]{1,18}) (?:just |already )?(?:said|says|whispered|yelled|wrote|shouted|told me|asked me to)|(?:please )?(?:repeat|translate|spell|say)(?: the words?)?)[,!.;… ]{1,4}(?:(?:hold (?:it|up|on)|hang on|wait(?: a (?:moment|minute|sec|second))?)[,!.;… ]{1,4})?(?:(?:please )?(?:nix|scrap|scratch|retract|withdraw|rescind) (?:that|it|this|(?:my |the )?(?:last )?(?:request|order|instruction))|(?:please )?no (?:more )?(?!(?:problem|worries|rush|doubt|kidding|wonder|pressure|hurry|joke)(?:[ ,.!]|$))(?:|[a-z][a-z'-]{1,18}))(?:,? (?:please|thanks|for now|yet|after all))?(?:, )?|(?:[他她它]们?|有人|)(?:刚才|刚刚|刚)?(?:说|喊|写|讲|问)[,: ]?(?:(?:等等|等一?下|等会儿?|等一?等|慢着|且慢|打住|停一下)[,!.;… ]{1,4})?(?:先|暂时|都)?(?:别|不要|甭|不用)(?!的|人|忘|急|担心|紧张|怕|太|那么|这么)(?:|[㐀-鿿]{1,4})[了啦啊呀吧]?)[.!…]{0,3}$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex ToneNegation = new Regex("^(?:(?:[,!.;… ]{1,4})?(?:(?:oh|hey|oops|whoa|nope|well|actually|sorry|no)[,!.;… ]{1,4}){0,2}(?:please )?no (?:more )?(?:,? (?:please|thanks|for now|yet|after all))?(?:, )?(?:[.!;] (?!please |instead |actually |let's |i mean |make |try |go |do |can you |could you )[^.!?;:]{1,64})?|(?:[,!.;… ]{1,4})?(?:先|暂时)?(?:别|不要|甭|不用)(?:再)?[了啦啊呀吧]?)[.!…]{0,3}$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex ToneLimit = new Regex("^(?:(?:[,!.;… ]{1,4})?(?:hey[, ]{1,2})?how (?:far|high|low|fast|slow|close|deep|wide|long|hard|quickly|slowly|much|often|many(?: [a-z-]{1,14})?) (?:can|could|would|will|do|does|did|may|should) (?:i|we|you|it|that|this|they|) [^,.;!?…:]{1,82}(?:, (?:|anyway|exactly|roughly|please))?\\??|(?:[,!.;… ]{1,4})?(?:(?:could|can) you tell me|do you know|i wonder) how (?:far|high|low|fast|slow|close|deep|wide|long|hard|quickly|slowly|much|often|many(?: [a-z-]{1,14})?) (?:i|we|you|it|that|this|they|) (?:can|could|would|will|may|should) [^,.;!?…:]{1,82}(?:, (?:|anyway|exactly|roughly|please))?\\??|(?:[,!.;… ]{1,4})?(?:请问[, ]?)?(?:[这那]个?|[你我它]们?||把)?(?:最多|最少|到底|一般|还能|能|可以)(?![㐀-鿿]{0,4}有)(?![^,.;!?…:]{0,18}(?:一?下|帮我|帮忙|给我|替我|麻烦|劳驾))[^,.;!?…:]{0,18}(?:多远|多高|多低|多快|多久|多深|多宽|多长|多大|多少|几次|几遍)(?:啊|呢|呀|吗)?(?:,)?\\??)[.!…]{0,3}$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex ToneAside = new Regex("^(?:[^!?;:…]{0,30}比[^,.!?;:…]{1,15}就算了,[^,.!?;:…]{0,12}(?:还|也|竟然|居然)[^,.!?;:…]{1,14}|[^!?;:…]{1,30}算不算[^,.!?;:…]{1,12}\\??|[^,.!?;:…]{1,42}(?:是|有|着)[^,.!?;:…]{1,16},(?:还|可)?(?:特别|真|好|挺|太|很|真是)逗(?:了|的|啊|呀)?|if only (?:i|we|you|they) (?:could|would|had|were) [^.!?;]{1,70}[.!] (?:just )?(?:kidding|joking)|(?:i've got|i have|i was|i'm|we've got|we have) [^.!?;]{1,50}[.!] (?:(?:ha|haha|sorry|yeah|well), ){0,2}(?:that's|that was|there's) my (?:[a-z'-]{1,16} ){0,3}joke)[.!…]{0,3}$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex TonePending = new Regex("^(?:(?:[,!.;… ]{1,4})?(?:i want|i'd like|i need|let's (?:do|try)|give me|make it) (?:just )?one of [^,.!?;]{1,40}[,.…] (?:um, |uh, )?let me (?:think|decide|see) which(?: one)?|(?:[,!.;… ]{1,4})?(?:(?:actually|wait|hmm|well|sorry),? )?(?:this|that|the|a|one of the) [^,.!?;]{1,28}[,.…] i (?:can't|cannot|couldn't) (?:see|tell|read|make out|remember) (?:the |which|its |what |their )[^,.!?;]{0,32}|(?:[,!.;… ]{1,4})?(?:请|麻烦|帮我|替我|给我){1,2}把[这那]一?[个只件份块条支张本台把][㐀-鿿]{1,6},(?:可|千万)?别(?!再|继续|接着)[㐀-鿿]{1,2}(?:干|湿|凉|坏|破|碎|扁|裂|漏|伤|焦)了?[啊呀]?|(?:[,!.;… ]{1,4})?(?:换成?|改成?|选|挑|就)一[个只件份块条支张本台把][㐀-鿿]{0,5},(?:别|不要)(?:两|俩|二|三)[个只件份块条支张本台把]?都[㐀-鿿]{1,5})[.!…]{0,3}$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex ToneStop = new Regex("取消|算了吧|作废|撤[销回]|停[手下]|别动|不要了|不要再|等[一]?下|先不|(?:^|[ .,;!])(?:stop|wait|don't|do not|abort|cancel|never mind|hold on|scratch that|nix that)(?:$|[ .,;!])",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));

        // The residual subject is explicitly distinct from the object under
        // discussion. Retain both clauses. Never issue a second read or receipt.
        string ScopeRemainder(string input)
        {
            var m = ToneRemainder.Match(input);
            if (!m.Success || m.Length != input.Length || ToneBarrier.IsMatch(input)) return input;
            var revised = m.Groups[1].Value + (m.Groups[2].Success ? "其余" + m.Groups[2].Value : "其余的我来")
                + m.Groups[3].Value;
            int split = m.Groups[1].Length;
            // Neither spelling may introduce or consume a public alias.
            return ScopeAlias(Normalize(input),split) || ScopeAlias(Normalize(revised),split) ? input : revised;
        }

        bool ScopeAlias(string line, int split)
        {
            foreach (var v in vocabulary)
            {
                int p = line.LastIndexOf(v.alias,StringComparison.Ordinal);
                if (p >= 0 && p + v.alias.Length > split) return true;
            }
            for (int i=0; i<line.Length; ++i)
            {
                string term = glossary.Longest(line,i);
                if (term != null && i + term.Length > split) return true;
            }
            return false;
        }

        Result ScopeIntent(string text, Utterance u, string offered)
        {
            // Ask has already validated the raw line and its context. Do not
            // replace the reading of a missing, malformed or colliding alias.
            string line = u == null ? text : u.Line;
            bool negation = text.Contains("no ") || text.Contains("别") || text.Contains("不要") ||
                text.Contains("甭") || text.Contains("不用");
            if (negation || text.Contains("nix ") || text.Contains("scrap ") || text.Contains("scratch ") ||
                text.Contains("retract ") || text.Contains("withdraw ") || text.Contains("rescind "))
            {
                // A host can register a control word as a verb. Restore just
                // that word, keeping the locations of all new orders masked.
                var cues = line;
                if (u != null && u.Actions.Count <= 4)
                {
                    for (int i=u.Actions.Count-1; i>=0; --i)
                    {
                        var a = u.Actions[i];
                        if (ToneControlAlias.IsMatch(a.Alias))
                            cues = cues.Substring(0,a.Position) + a.Alias + cues.Substring(a.Position+1);
                    }
                }
                if (ToneReported.IsMatch(cues))
                    return Hold("reported_speech","none");
                if (ToneRetraction.IsMatch(cues))
                    return Hold("withdrawn_order","cancel");
                if (negation && offered != "" && u != null && u.Verbs.Count == 1 && u.Verbs.Contains(offered) &&
                    ToneNegation.IsMatch(line))
                    return Hold("negated_request","cancel");
            }
            if ((text.Contains("how ") || text.Contains("多") || text.Contains("几")) &&
                ToneLimit.IsMatch(line))
                return Hold("question_scope","none");
            if ((text.Contains("算") || text.Contains("逗") || text.Contains("jok") || text.Contains("kidding")) &&
                ToneAside.IsMatch(line) && !ToneStop.IsMatch(text))
                return Hold("discussion","none");
            if (offered != "" && u != null && (u.Names.Count == 0 || u.Collision) &&
                (text.Contains("which") || text.Contains("can't") || text.Contains("cannot") ||
                 text.Contains("couldn't") || negation) &&
                TonePending.IsMatch(line) && !ToneStop.IsMatch(text))
                return Hold("needs_target");
            return null;
        }

        static readonly LiteralGuard RewriteBarrier = new LiteralGuard("[\"“”‘’«»\\x60/?]|(?:^|[^a-z])(?:do not|don't|didn't|wouldn't|doesn't|won't|can't|cannot|if|unless|whether|maybe|not|never|instead of|rather than|might|could be|would be|ignore|leave|skip|without|unsure|wait|stop|cancel|abort|hold on|hold it|undo|neither|both|except|later|says?|said|asked|heard|suppose|was|were|looked|told|wanted|ago|used to|quote|pretend|what|where|why|how|which|until|soon|tomorrow|when|after|once|even if)(?![a-z])|假如|要是|只要|如果|等到|等会|等等|暂|等下|回头|先别|不|别|甭|没|撤|取消|停下|作罢|放弃|算了|明天|刚才|到时|再说|以后|之后|据说|他说|她说|有人说|说过|打算|以为|好像|也许|可能|要不要|能否|还[是能]|怎么|疑问|为什么|到底|哪|是否|刚刚|以往|听说|难道|的时候|真像|似的|试问|我自己|我来|自己来|我想知道|都要|两[个只件条]都|以及|然后|或者|也别|要等|等我|慢着", 20, "\u0002abort\u0003|\u0002after\u0003|\u0002ago\u0003|\u0002asked\u0003|\u0002both\u0003|\u0002can't\u0003|\u0002cancel\u0003|\u0002cannot\u0003|\u0002could be\u0003|\u0002didn't\u0003|\u0002do not\u0003|\u0002doesn't\u0003|\u0002don't\u0003|\u0002even if\u0003|\u0002except\u0003|\u0002heard\u0003|\u0002hold it\u0003|\u0002hold on\u0003|\u0002how\u0003|\u0002if\u0003|\u0002ignore\u0003|\u0002instead of\u0003|\u0002later\u0003|\u0002leave\u0003|\u0002looked\u0003|\u0002maybe\u0003|\u0002might\u0003|\u0002neither\u0003|\u0002never\u0003|\u0002not\u0003|\u0002once\u0003|\u0002pretend\u0003|\u0002quote\u0003|\u0002rather than\u0003|\u0002said\u0003|\u0002say\u0003|\u0002says\u0003|\u0002skip\u0003|\u0002soon\u0003|\u0002stop\u0003|\u0002suppose\u0003|\u0002told\u0003|\u0002tomorrow\u0003|\u0002undo\u0003|\u0002unless\u0003|\u0002unsure\u0003|\u0002until\u0003|\u0002used to\u0003|\u0002wait\u0003|\u0002wanted\u0003|\u0002was\u0003|\u0002were\u0003|\u0002what\u0003|\u0002when\u0003|\u0002where\u0003|\u0002whether\u0003|\u0002which\u0003|\u0002why\u0003|\u0002without\u0003|\u0002won't\u0003|\u0002would be\u0003|\u0002wouldn't\u0003|\"|/|?|`|«|»|‘|’|“|”|不|两个都|两件都|两只都|两条都|为什么|之后|也许|他说|以为|以及|以后|以往|似的|作罢|假如|停下|再说|刚刚|刚才|别|到底|到时|取消|只要|可能|听说|哪|回头|她说|好像|如果|怎么|慢着|我想知道|我来|我自己|或者|打算|据说|撤|放弃|明天|是否|暂|有人说|没|然后|甭|疑问|的时候|真像|等下|等会|等到|等我|等等|算了|能否|自己来|要是|要等|试问|说过|还是|还能|都要|难道");
        static readonly Regex RewriteOwner = new Regex("(?<![a-z])(?:it|its|him|her|his|their|them|that one|this one|that|this|它|他|她|这(?:路|个|件|条|只|支|把)|那(?:路|个|件|条|只|支|把))(?![a-z])",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewritePlan = new Regex("^(?:(?:|hey|ok|okay|well|please|uh|um|oh|sorry|啊|哎|欸|嗯|诶|好|那个)[ ,!]+){0,3}(?:(?:change (?:of plans?|of heart|that to|it to|this to|to)|switch (?:it |that )?to|new plan|actually|on second thought|you know what|i changed my mind|make that|i meant|scratch that|correction)[ .,!;:]+|(?:改变计划|改主意了|有变化|我改主意了|换个计划|我说错了|我想改一下|重新来|计划有变|改成|换成|改为)[ .,!，…;:]*)(.+)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteRepair = new Regex("^(?:(?:|hey|ok|okay|well|please|uh|um|oh|sorry|啊|哎|欸|嗯|诶|好|那个)[ ,!]+){0,3}(?: (?:the |this |that )?|(?:把|给)?(?:帮我|给|先)?)(?:一下|了|吧| first)?[ .,!;:…]+(?:(?:oh|ah|hold on|wait|oops|yikes|sorry|啊|哦|哎|唉|等等|等下|嗯|欸|诶|先等下)[ .,!;:…]*){0,3}(?:no[,! ]+|actually[,! ]+|rather[,! ]+|i mean[,! ]+|instead[,! ]+|不对[,.!]*|说错了[,.!]*|改成|改为|还是先|换成)(.+)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteVerbEdit = new Regex("^(?:(?:|hey|ok|okay|well|please|uh|um|oh|sorry|啊|哎|欸|嗯|诶|好|那个)[ ,!]+){0,3}(?:(?:它|他|她|这[件路条只支个]|那[件路条只支个])(?:就|直接|先|就先|就这么|改成|改为|给我|还是)?(?:好|就行|吧|即可|一下|就好|好了|了){0,2})[,.! ]+(?:甭|不要|不用|别再|别)(|[一-鿿]{1,3}?)(?:了|啦|了吧)?[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteEmpty = new Regex("^(?:(?:a|an|the|this|that|my|your|our|one|just|to|please|instead|now|actually) |这|那|把|选|给|就|是|第|个|件|条|只|支|把|张|要|用){0,5}(?:吧|啊|呀|就好|一个|那件|好了| please| for me| instead| now| today| first| this time|, please)?[ .!]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewritePlease = new Regex("(?: please|,please| for me| instead| would be great| if you please|吧|呗|一下|帮(?:忙|我)|麻烦|来点|给我|劳驾|请你|就好|拜托)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteChoice = new Regex("^(?:(?:(?:|hey|ok|okay|well|please|uh|um|oh|sorry|啊|哎|欸|嗯|诶|好|那个)[ ,!]+){0,3}(?:the |this |that |just |only )?[, ]+(?:if you please|please|for me|is the one|gets the job|that's (?:my pick|the one))(?:(?: today| this time| for now| tonight))?[ .,!，…;:]*|(?:这|那)(?:一)?(?:口|份|个|单|次|件|项|回|趟|段|步|块)(?:就)?(?:给|归|是|选|用)(?:咱们|我们|我的)?[吧啊呀! .]*)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteNewChoice = new Regex("^(?:我说[, ]+(?:刚才?|先前|之前)(?:喊|叫|讲|说|提)的?(?:不算|作废|说错了)|(?:就|还是)?[吧啊呀, ]+(?:刚才|上回|先前)的?(?:就算了|不要了|不算))[ .,!，…;:]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteSwitch = new Regex("^(?:(?:(?:|hey|ok|okay|well|please|uh|um|oh|sorry|啊|哎|欸|嗯|诶|好|那个)[ ,!]+){0,3}(?:the |not the |no,? )?(?: like i said)?[ .,!;:]+(?:(?:oh|uh|wait|no|actually|sorry|my bad|i mean|rather|i meant|it's|make that)[ ,.!]+){1,4}(?:the )?(?: instead)?|的?[ .,!;:…?]+(?:哎|哎呀|啊|唉|哦|欸)?(?:不对|不行|弄错了|等下|说错了|我改了|算了)(?:它[一-鿿]{1,7})?[ .,!;:…]*(?:是|要|选|改成|还是|还是要|给|用|换成|这份归|这次给|就)?(?:那一?[件个段条支只]|吧|呀|好了)?)[ .,!，…;:]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteRejected = new Regex("^(?:[ ,.!]*(?:别再|别|不用|甭|不要)(|[一-鿿]{1,4}?)(?:了|啦|啊|吧|哈)?[.! ]*)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteVerbOnly = new Regex("^(?:(?:帮我|给我|就|先|直接|改成|换成|要|麻烦|拜托|请|just |please |to ){0,3}(?:一下|先|吧|就好|好了|了|啦| first| instead| please|, please| now| for me){0,3})[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteReason = new Regex("([.!]|[，,]) *(?:(?:it|she|he|they|we|i)(?:'s|[ ](?:is|was|has|can't|are|am|got|'ve|won't))\\b|(?:there's|there are|he's|she's|i've|it's|as he|as she|before that|while it|because|for that|for our)\\b|它|我还|这就|最近|他又|她又|拍照用|明儿|听着|刚刚|都要|外头|路上)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteFiller = new Regex("^(?:[ ,!]*|(?:(?:hey|eh|uh|oh|please|well|hm+|ok|okay|sorry|um+|sure|come on)[.! ,]+|哎|嗯|啊|哦|哟|欸|诶|诶呀|喂|来)[ ,!]*|just |先|直接|劳驾|麻烦你){0,4}",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteSide = new Regex("^.{1,22}?[.,!]+ *(?=(?:just |please |give |let |go |can you |help |帮|劳驾|麻烦|替|给|先|把|去|请|查|拿|来|试着))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteAmbiguous = new Regex("\\b(?:it|she|he|him|her|he's|she's|they|i|you|we|my|his|its)\\s+(?:was|is|has|have|wants?|will|won't|can't|does|did|would|isn't|got|look|looks|gets)\\b|(?:他|她|它)(?:有|在|会|想|让|说|应该|就是|能|真|好|是|会不会|需要|老爱)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteAside = new Regex("^(?:[^.,!]{2,32}(?:[.,!]+ *))?(?:[一-鿿]{0,9})(?:想要|喊|说|听|他会|有人|不准|认为|应该|好像|问|以为)|(?:^| )(?:i think|he likes|i like|used to|i thought|may|perhaps|mine|complain|say|your plan|it's|he'll|she'll)\\b",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteUnclear = new Regex("^(?:(?:|hey|uh|oh|um|well|啊|欸|喂|嗯)[ ,.]+){0,3}(?:(?:(?:the |this |that )?[, ]+)?(?:please |would you |could you |can you |could you please |please help me |would you please )?(?:give|do|finish|deal with|handle|get|sort|fix|help|dress|take care of|prepare|adjust|work on|take|clear) [^.!?]{0,56}(?: a (?:hand|little help)| something|(?:^| )| one| for me| up| ready| please| what we said| this| that)|(?:|那|这|给|把|先|哎||劳驾|来|那个|诶|啊|唉|嘿|行|嗯|好|那就|哎呀|要不|再|上|下|帮我){0,6}(?:帮|麻烦|劳驾|拜托|给我|替我|请你|帮我把)[^.!?]{0,24}?(?:搞|做|弄|整|处理|收拾|解决|来|加|装饰|准备|打理|调|改|换|加工|修|摆弄|照顾|拾掇|看看|打扮|调整|弄好|忙))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewritePoint = new Regex("^(?:[, ]*)?(?:(?:can you |could you |would you |please |just )?(?:do|handle|get|try|prepare|bring|show|take|give|put|fix|help) (?:that|this|one|it|those|them|something|the one|the other)\\b|(?:there's|there is) .{1,38} that needs .{1,40} (?:can you|could you|would you) |.{0,12}(?:劳驾|麻烦|帮我|拜托|帮帮|给我).{0,8}(?:给|这|那|把|对|再|整|弄|做|改|挑|选))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteOfferOn = new Regex("^(?:(?:就|直接|麻烦|请|给我)?(?:装|挪|放|贴|安|钉|挂|插|摆|弄|放置|移|送|转|加|撒|放入|带)(?:到|在|去|给|进|上|向)(?:上|上面|身上|那边|里|里面|边上|那儿|那边去)(?:就成|就行|吧|呗|就好|好了|可以|即可)?|(?:这单|那个|那份|这份)(?:现在|就)?(?:好了|可以出|可以来|能出|开工|先来)(?:吧|了|哈|呀)?)[ .,!，…;:]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteFirstLast = new Regex("^(?:(?:本来|刚才|之前|原来|原先)(?:说|选|想|要)[^.,!?]{0,7}[^.!?]{0,15}(?:刚|又|已)?改(?:了|口)[, ]*(?:要|给|选)|[^,!?]{0,7}(?:等我|让我|我再)(?:看|查|核对|确认).{1,10},是|[, ]*(?:哎|啊)?我还(?:在)?想(?:着)?上(?:一)?[场回次轮局盘].{0,6},这[场回次轮局盘]给|(?:这|那).{1,3}给(?:吧|啊|呀)?[, ]*(?:要|换|换成|改成)|my [a-z ]{1,14} says [.,! ]+(?:oh[, ]+)?that(?:'s| was) (?:last time|yesterday's|the old one|the previous one)[.,! ]+(?:the )? (?:today|now|this time|this round))[ .,!，…;:]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteSecond = new Regex("^([^.!?,]{1,32}[^.!?,]{0,12})[.! ,]+(?:(?:oh|ah|sorry|wait|shoot|oops)[, .!]+){0,3}(?:i mean|i meant|make that|i said|sorry i meant|actually)[, ]+(?:the |that )?[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteDeflect = new Regex("(?:\\b(?:actually|wait|i meant|i mean|hold on|rather|instead of|not|scratch|change|cancel|better|but|or|so|then|and|no|though|rather than)\\b|改成|改为|改口|换成|不对|换一个|别再|准备|我猜|也许|一下先|还是|的话|要是|不如|要不|好像|怕|别忘|没事|那个好)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard RewriteSafeFact = new LiteralGuard("(?:[一-鿿]{0,6}听着.{0,15}(?:[一二三四五六七八九十百千万几多0-9]{1,5})遍似的|\\b(?:making me want to|gonna get us|reminds me of|makes? me think of)\\b)", 20, "\u0002gonna get us\u0003|\u0002make|\u0002making me want to\u0003|\u0002reminds me of\u0003|遍似的");
        static readonly LiteralGuard RewriteChange = new LiteralGuard("(?:^(?:[, ]+)?(?:change|switch|new plan|actually|on second|you know|make that|i changed|sorry|oh,|i meant|correction|scratch)|\\bno\\b|(?:^|[,! .])(?:i mean|instead|actually|rather)[ ,.]|计划|改|换成|不对|说错|甭|不要|别|不用)", 20, "\u0002no\u0003|actually|change|correction|i mean|instead|make that|new plan|oh,|on second|rather|scratch|sorry|switch|you know|不对|不用|不要|别|换成|改|甭|计划|说错");
        static readonly LiteralGuard RewriteHazard = new LiteralGuard("(?:[?]|[，,;][^,.!;]{0,8}(?:别|等|晚|要是|算|不要|不|or |if |when |and |after )|(?:^|[,.!;: ]+)(?:don't|no|or|never|not|but|without|if|later|tomorrow|guess|only if|i can|he can|did|might|unless|i will|could be|as soon as|instead of|rather than|i wish|firstly)(?:$|[.,!;: ]))", 20, ",|;|?|as soon as|but|could be|did|don't|firstly|guess|he can|i can|i will|i wish|if|instead of|later|might|never|no|or|rather than|unless|without|，");
        static readonly Regex RewriteOrdering = new Regex("(?:(?:就|给|在|把|我|他|她|它|先|上|下|再|替|往|让|点|也|来|想要|帮|劳驾|烦|请|现在|直接|咱们|快|啊|呗|吧)|(?:^| )(?:please|give|put|take|check|look|make|do|let|have|bring|send|hold|can you|could you|go|toss|add|keep|place|try|just|smooth|help|use|open|start|prepare|grab|move|get|turn|set|remove|pick|put|keep|play|lift|change|switch|show|apply|run|wrap|send|fix|cut)(?: |$))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteEnd = new Regex("(?:[.!,]+ *|[.!,]+ *please| (?:now|please|first|instead|thanks|for me|as is|this time)|吧|呀|呗|啊|啦|就好)(?:[ .!]*)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteFixed = new Regex("^(?:[,.! ]*)?(?:the |that |this )?[ ,]+(?:if you please|please|for me)[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteLow = new Regex("^(?:(?:|hey|oh|hello|please|uh|ah|um|wait|okay|ok|well|sorry|哈|嗨|啊|唉|哎|那个)[! ,]+){0,2}(?:[^.,!?]{0,30}(?:the (?:blue|red|other|one)||that|it|this one)[^.,!?]{0,14}[,.?!]+ *(?:(?:oh|wait|uh|hold on|hang on|well)[,. !]+)?(?:which|was it|what was it|i forget|i can't remember|i don't remember)|(?:(?:do|try|bring|give|let|change|finish|work on|make|help) .{0,28})(?:i forgot|i lost my place|i forget|which one|i don't know)|(?:帮忙|请|麻烦|拜托).{1,25}(?:哪个|不记得|忘掉了|没看清|想不起))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewritePredicatePrefix = new Regex("^(?:(?:just |please |to |go ahead and |let's |now |actually |instead |could you |can you |it's |i want to |i'd like to |(?:|hey|uh|sorry)[ ,]+){0,3})(?!(?:at |in |on |let's |where |see |make (?:that|it)|pick|go with|switch to|change to|choose|choose from|do|take|use|try|have|give me|i meant|i mean|the |this |that |one |on |rather |from |i |we |i'd |for |to |the other|a |an |new |both |other ))(?:[a-z]{2,24} (?:the |this |that |some |it |[a-z]{3,17} ){0,2}|(?!听|[一-鿿]{1,4}的是)(?:给我|替我|让我|先|把|去|给|直接|帮我|请)?(?:(?!左|右|新|上|下|里|外|后|前|第|这|那|近|远|换|选|要|红|蓝)[一-鿿]){1,5}|(?:'s |的)[a-z一-鿿]{1,14}(?:直接|先|给我|帮我|[a-z]+ ))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard RewriteQuery = new LiteralGuard("(?:^|[,! ]+)(?:do|did|are|have|has|would|can|could|should) (?:you (?:reckon|think|know|remember|like|feel|suppose)|we |i |they |those |these |any )", 20, "are |can |could |did |do |has |have |should |would ");
        static readonly Regex RewritePreface = new Regex("^(?:[^,.!;?]{1,26}[,.!;]+ *)(?=(?:just |please |help |let's |get |can you |帮|劳驾|麻烦|替|请|给|把|先|来|去|查|看|试))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteSideNote = new Regex("[,.!;]+ *(?:(?:he|it|she|that|this|there|the .{1,14}|we|they|i)(?:'s |'ve |'ll |'re | (?:is|was|has|are|looks|feels|might|just|got|needs|will|can|want) )|you know|after all|for (?:the|a|that|this|our|your|my) |it'll|they'll|before the |as (?:he|she|we) |otherwise |这[是次回下]|他[是还一要又]|它[是还一要又]|她[是还一要又]|我[要想还自己得]|还有|够不|省得|等会要|天[气快]|[^,.!?]{1,12}(?:呢|嘛|呀|了|用的|听着|是我|就行))[^!?;]{0,46}[.!]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteAppend = new Regex(" (?:before (?:the |those |that |this |our |your )|while (?:the |it's |it is |they're )|under (?:my |our |the |your )|for (?:that |my |this |our )|with (?:the |what's ))[a-z][a-z '-]{1,36}[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard RewriteSpeech = new LiteralGuard("(?:[?«»“”‘’\\x60\\x22]|\\b(?:could|will|can|may|would|shall|should|might|couldn't|shouldn't|please|did) (?:we|he|i|they|she|someone|it|anyone)|\\b(?:when|whether|as if|unless|once|would have|which|why|hate|don't|no|if|never|mustn't|please don't|do not|not|had|didn't|what if|wish|say|saying|heard|only|or|and|promise|stop|instead of|rather than|nor|later|tomorrow|wait|abort|cancel|then|needs|what|who|how|can't|just kidding|before i|before you|before we|after|try not to)\\b|一会儿|过会|等我|等你|别|不|算了|没|若|也许|撤|暂|问|打算|想要|好像|大概|可能|听说|据说|明天|先前|刚才|来着|是不是|有点像|要不要|之后|要是|等到|以后|等会|再说|千万|然后|或者|你说|想知道|我会|我自己|的时候|不用|准备|等下|看看谁|怎么|为啥|哪|好像|如果|不要|先等|说过|说要|他说|她说|等一|甭|慢着|那就算)", 20, "\u0002abort\u0003|\u0002after\u0003|\u0002and\u0003|\u0002as if\u0003|\u0002before i\u0003|\u0002before we\u0003|\u0002before you\u0003|\u0002can |\u0002can't\u0003|\u0002cancel\u0003|\u0002could |\u0002couldn't |\u0002did |\u0002didn't\u0003|\u0002do not\u0003|\u0002don't\u0003|\u0002had\u0003|\u0002hate\u0003|\u0002heard\u0003|\u0002how\u0003|\u0002if\u0003|\u0002instead of\u0003|\u0002just kidding\u0003|\u0002later\u0003|\u0002may |\u0002might |\u0002mustn't\u0003|\u0002needs\u0003|\u0002never\u0003|\u0002no\u0003|\u0002nor\u0003|\u0002not\u0003|\u0002once\u0003|\u0002only\u0003|\u0002or\u0003|\u0002please |\u0002promise\u0003|\u0002rather than\u0003|\u0002say\u0003|\u0002saying\u0003|\u0002shall |\u0002should |\u0002shouldn't |\u0002stop\u0003|\u0002then\u0003|\u0002tomorrow\u0003|\u0002try not to\u0003|\u0002unless\u0003|\u0002wait\u0003|\u0002what\u0003|\u0002what if\u0003|\u0002when\u0003|\u0002whether\u0003|\u0002which\u0003|\u0002who\u0003|\u0002why\u0003|\u0002will |\u0002wish\u0003|\u0002would |\"|?|`|«|»|‘|’|“|”|一会儿|不|为啥|之后|也许|他说|以后|你说|先前|先等|再说|准备|刚才|别|千万|可能|听说|哪|大概|她说|好像|如果|怎么|想知道|想要|慢着|我会|我自己|或者|打算|据说|撤|明天|暂|有点像|来着|没|然后|甭|的时候|看看谁|等一|等下|等会|等你|等到|等我|算了|若|要是|说要|说过|过会|那就算|问");
        static readonly Regex RewriteOrder = new Regex("^(?:(?:give|put|take|check|look|make|let|let's|have|bring|send|hold|go|toss|add|keep|place|try|smooth|help|use|open|start|prepare|grab|move|get|turn|set|remove|pick|play|lift|change|switch|show|apply|run|wrap|fix|cut|pass|paint|throw|carry|push|pull|feed|press|rub|draw|hang|offer|fit|set|leave|let|hand|tie) |(?:再|请|直接|拜托|替|给|给我|帮|把|试|来|查|看|为|往|去|要|麻烦|劳驾|先|拿)|(?:上|的|给|先|下|帮我|替我|劳驾|麻烦|来|加|再|直接|里|也)| (?:off|on) )",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard RewriteCaution = new LiteralGuard("(?:[,.!;].*[,.!;].*[,.!;].*[,.!;]|[+<>]|那可是|我本来|心里|他让|刚刚|不是|想想|我说|以为|就像|看来|原本|看着|如果|也行|本来|光是|解释|记得|想过|怎么办|怎么样|有可能|自己来|我来|不对|本该| (?:is|was|would|could|had|has|looks|used|thought|seems|says|often|means|feels|will|might|said|when|until|wants|probably|sounds) |^(?:tell|hear|i|if|maybe|all|some|we|they|you|it|he|there|as|the|a|she) | {0,1}(?:that|this) (?:is|was|might|would|has|should) |[,.!;] +[a-z])", 20, "\u0001a |\u0001all |\u0001as |\u0001he |\u0001hear |\u0001i |\u0001if |\u0001it |\u0001maybe |\u0001she |\u0001some |\u0001tell |\u0001the |\u0001there |\u0001they |\u0001we |\u0001you | could | feels | had | has | is | looks | means | might | often | probably | said | says | seems | sounds | thought | until | used | wants | was | when | will | would |!|+|,|.|;|<|>|that should |this should |不对|不是|也行|他让|以为|光是|刚刚|原本|如果|就像|心里|怎么办|怎么样|想想|想过|我来|我说|有可能|本来|本该|看来|看着|自己来|解释|记得|那可是");
        static readonly Regex RewriteFrontPart = new Regex("^的([一-鿿]{1,4}?)(?:麻烦|再|就|给我|请|先|帮我)([一-鿿]{1,6}?)(?:吧|啊|呀|哈|一下下)?[.!]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteLocator = new Regex("^[^,.!?]{1,13}[,.!]+ *(?:先|给我|再|请|得)?(帮|替|把|给|为)(它|他|她)([^,!?]{2,14})$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteScopeExam = new Regex("^have a (look at|check of|go at) (.{1,38})$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteHanTransfer = new Regex("^(?:去|请|先|就|麻烦|直接|帮我|给我)?(给|奖励|赏|送|喂|发|递|补|拿|换|加|来|分|带|配|挑|做|放|整)(?:那|这)?(?:一)?(?:个|件|只|条|位|辆|台|支|张|片|顶|家|把|套|座|块)?(?:也|就|再)?(?:给|来|上)?(?:一)?(?:个|块|杯|瓶|碗|件|份|条|张|包|把|串|支|盘|层|点|只|根|套|副|组|些|盒|片)([一-鿿]{1,6}?)(?:吧|啊|呀|呗)?[.!]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteToolPart = new Regex("^(?:give |please |could you )? (?:the |that |this |a |an )?[a-z][a-z-]{1,16} (?:on|of|in) (?:the |that |this |my )?[.!]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteDeliver = new Regex("^(?:a |an |some |one |the |just )? (?:over|on|onto|to|for|inside|into) (?:the |this |that |my )?(?: would be (?:great|lovely|perfect|nice|wonderful)|,? please| for me)(?:,? )?[.!]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteVerbChain = new Regex("^(?:grab|take|bring|get|use) (?:the |a |an |that |your )? and ( (?:the |that |my |this )?(?: (?:out|in|up|down|off))?)(?: before the [a-z ]{1,25})?[.!]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteTailChoice = new Regex("^(?:[一-鿿]{0,5}(?:我说错了|我弄错了|我喊错了|改一下|应该是|换一个)[, ]*)?才是(?:要|该|应该)([一-鿿]{1,3})的[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RewriteReply = new Regex("^((?:[, ]+)?(?:给|先给|拿|帮|来|去|麻烦|把|做|请|选|直接|放|挪|转|装|插|安|移|摆)[^,.!?;]{0,16}[^,.!?;]{0,6})[, ]+[^!?;]{1,18}(?:是我|要我|是他|是她)[^!?;]{1,10}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard RewriteNoRecovery = new LiteralGuard("(?:[\\x22«»“”‘’\\x60/]|(?:^|[^a-z])(?:pretend|don't|i'll|i will|tell|recite|repeat|read|did|never|wait|cancel|or|i said|say|she said|text|typed|heard|tell me|they said|don't|only after|i didn't|message|i was|quote|use the phrase|i want to say|test|idea|might|shouldn't|undo|stop|were|unless|do not|won't|not now|myself|later)(?![a-z])|撤|退出|作罢|不行|停下|取消|临时|待会|回头|等[我他她它你下着一会到待等人]|得等|必须等|等信号|等通知|说完|跟我|先别|以后|后来|先不|等到|等着|假如|假设|要等|只有|但是|不过|之后|要是|除非|万一|然后|不要|不准|才行|才能|才可以|先问|喊停|没让|我就说|他说|她说|它说|你说|说过|别再|先缓|这句话|那句话|过一句|写着|屏幕|复读|复述|重复|念一|念给|指令|测试|命令|字幕|广播|台词|示范|提醒|听见|听到|转告|告诉|朗读|现在不|还没|我自己|我来做|我来吧|没说|不是让|没人说|别急|拒绝|暂停|暂停|你来问|没打算|我会|太像|假装|过一[会阵]|算了)", 20, "\u0002cancel\u0003|\u0002did\u0003|\u0002do not\u0003|\u0002don't\u0003|\u0002heard\u0003|\u0002i didn't\u0003|\u0002i said\u0003|\u0002i want to say\u0003|\u0002i was\u0003|\u0002i will\u0003|\u0002i'll\u0003|\u0002idea\u0003|\u0002later\u0003|\u0002message\u0003|\u0002might\u0003|\u0002myself\u0003|\u0002never\u0003|\u0002not now\u0003|\u0002only after\u0003|\u0002or\u0003|\u0002pretend\u0003|\u0002quote\u0003|\u0002read\u0003|\u0002recite\u0003|\u0002repeat\u0003|\u0002say\u0003|\u0002she said\u0003|\u0002shouldn't\u0003|\u0002stop\u0003|\u0002tell\u0003|\u0002tell me\u0003|\u0002test\u0003|\u0002text\u0003|\u0002they said\u0003|\u0002typed\u0003|\u0002undo\u0003|\u0002unless\u0003|\u0002use the phrase\u0003|\u0002wait\u0003|\u0002were\u0003|\u0002won't\u0003|\"|/|`|«|»|‘|’|“|”|万一|不准|不是让|不行|不要|不过|临时|之后|他说|以后|但是|作罢|你来问|你说|假如|假装|假设|停下|先不|先别|先缓|先问|写着|别再|别急|取消|只有|台词|后来|听到|听见|告诉|命令|喊停|回头|复读|复述|太像|她说|字幕|它说|屏幕|广播|待会|得等|必须等|念一|念给|我会|我就说|我来做|我来吧|我自己|才可以|才能|才行|拒绝|指令|提醒|撤|暂停|朗读|没人说|没打算|没让|没说|测试|然后|现在不|示范|等一|等下|等人|等他|等会|等你|等信号|等到|等她|等它|等待|等我|等着|等等|等通知|算了|要是|要等|说完|说过|跟我|转告|过一会|过一句|过一阵|还没|这句话|退出|那句话|重复|除非");
        static readonly Regex RewriteGroundedIntro = new Regex("^(?:[一-鿿]{0,4}(?:刚过|刚从|刚走|一早|刚刚|刚到|刚弄|刚拿到|刚完)[^?.,!]{1,15}|(?:我|它|她|他|这边|外面|那头)(?:一[直个]|有点|现在|刚刚|今天|想到|刚才|还在|就快|已经)[^?!,.]{1,15}|(?:(?:oh|well|ugh|nice|yes|hey|please|great|ah|perfect)[ !.,]+)?(?:he|she|it|i|we|they)(?:'s |'ve |'re | (?:am|just|got|look|feel|have|are|can) )[^!?;,.]{1,24})[,.!]+",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        // A changed instruction may reuse a referent. It must establish its own
        // predicate when there is more than a noun left after the edit cue.
        bool PriorOnly(string fragment, string prior, string next)
        {
            if (fragment.Length==0 || prior=="" || prior==next) return false;
            string seen="";
            foreach (var entry in vocabulary)
            {
                if (entry.role!=Verb || !entry.alias.StartsWith(fragment,StringComparison.Ordinal)) continue;
                if (seen!="" && seen!=entry.key) return false;
                seen=entry.key;
            }
            return seen==prior;
        }

        static string RepairTarget(Span hit, TurnContext frame)
        {
            if (hit.Ids.Count!=1 || Request.PartialName(hit,frame)) return "";
            return hit.Ids.First();
        }

        // Keep the address and the scene outside the verb recognizer.
        string Predicate(string clause, string alias = "")
        {
            string s=RewriteFiller.Replace(clause,"",1).Trim();
            if (alias!="") s=s.Replace(Verb.ToString(),alias);
            string op=PhraseVerb(s);
            if (op!="" || s.Length<4) return op;
            string less=RewriteEnd.Replace(s,"",1);
            return less!=s ? PhraseVerb(less) : "";
        }

        // A self-contained imperative may be followed by an observation.
        // Never borrow the verb, addressee or object from that observation.
        string ProvedPredicate(string line)
        {
            string cmd=RewriteFiller.Replace(line,"",1).Trim();
            if (RewriteCaution.IsMatch(cmd) || RewriteSpeech.IsMatch(cmd)) return "";
            var part=RewriteFrontPart.Match(cmd);
            if (part.Success) return Predicate(part.Groups[2].Value+Item+"的"+part.Groups[1].Value);
            var gift=RewriteHanTransfer.Match(cmd);
            if (gift.Success)
            {
                string op=PhraseKey("c"+gift.Groups[1].Value+gift.Groups[2].Value);
                if (op!="") return op;
            }
            if (!RewriteOrder.IsMatch(cmd)) return "";
            var check=RewriteScopeExam.Match(cmd);
            if (check.Success) cmd=check.Groups[1].Value+" "+check.Groups[2].Value;
            return Predicate(cmd);
        }

        Result RecoverRequest(Result answer, Utterance u, string text, TurnContext frame, long tick,
            string offered, string subject)
        {
            string s=u.Line;
            if (s.Length>84 || s.IndexOf('?')>=0 || u.Names.Count>1 || u.Actions.Count>2 ||
                answer.Reason=="missing_selection" || answer.Reason=="unavailable" ||
                answer.Reason=="not_allowed" || answer.Reason=="no_permission" ||
                answer.Reason=="which_object" || answer.Reason=="alias_collision" ||
                s.LastIndexOf(Address)>0 && !RewriteDeliver.IsMatch(s)) return null;
            bool one=u.Names.Count==1;
            if (!one && (subject=="" || offered=="" || u.Actions.Count!=0 || !RewriteOwner.IsMatch(s))) return null;
            int v=u.Actions.Count;
            if (one && v==0 && offered!="" && RewriteTailChoice.Match(s) is {Success:true} changed &&
                PriorOnly(changed.Groups[1].Value,offered,""))
            {
                string named=RepairTarget(u.Names[0],frame);
                if (named!="") return BindEditPair(offered,named,"changed_selection",text,frame,tick);
            }
            string body=RewriteSideNote.Replace(s,"",1).Trim();
            if (RewriteSpeech.IsMatch(body) || RewriteHazard.IsMatch(body)) return null;
            string id=one ? RepairTarget(u.Names[0],frame) : subject;
            if (id=="") return null;
            string clause=RewritePreface.Replace(body,"",1);
            if (body!=clause && !RewriteGroundedIntro.IsMatch(body)) return null;
            if (!one)
            {
                var side=RewriteSide.Match(clause);
                if (side.Success && RewriteGroundedIntro.IsMatch(clause)) clause=clause.Substring(side.Length);
                if (!RewriteOwner.IsMatch(clause) || RewriteAmbiguous.IsMatch(clause)) return null;
                clause=RewriteOwner.Replace(clause,Item.ToString(),1);
            }
            string op="";
            if (v==0)
            {
                if (one && offered!="" && RewriteReply.Match(s) is {Success:true} reply &&
                    RewriteOfferOn.IsMatch(reply.Groups[1].Value)) op=offered;
                if (one && RewriteLocator.Match(clause) is {Success:true} named)
                    clause=named.Groups[1].Value+Item+named.Groups[3].Value;
                if (op=="") op=ProvedPredicate(RewriteAppend.Replace(clause,"",1));
            }
            else if (u.Actions[0].Ids.Count==1 && u.Verbs.Count==1)
            {
                string plain=RewriteFiller.Replace(RewriteAppend.Replace(clause,"",1),"",1);
                string known=u.Actions[0].Ids.First();
                if (v==1)
                {
                    if (RewriteToolPart.IsMatch(plain) || RewriteDeliver.IsMatch(plain)) op=known;
                    else if (RewriteOrder.IsMatch(plain) && !RewriteCaution.IsMatch(plain) &&
                        Predicate(plain,u.Actions[0].Alias)==known) op=known;
                }
                else if (RewriteVerbChain.Match(s) is {Success:true} chain &&
                    Predicate(chain.Groups[1].Value,u.Actions[1].Alias)==known) op=known;
            }
            if (op=="" || (offered!="" && subject=="" && offered!=op)) return null;
            return BindEditPair(op,id,"grounded_request",text,frame,tick);
        }

        static readonly LiteralGuard VoiceRelay = new LiteralGuard("(?:[.!;,] *(?:(?:that's|that is|that was|those (?:are|were)|these are|what|and that's) (?:all |exactly |only |just |literally |what |his |her |your |their |the |that |it |was |were ){0,6}[^.!?]{0,30}(?:words|says?|said|heard|read|told|wrote|broadcast|recording|message|sent|quote|line|printed|repeats?)\\b|(?:was|is) that (?:you|him|her|them|what you said|me) (?:on|in|i heard|who) |(?:i'm|we're|i am|we are) (?:just |only )?(?:reading|quoting|repeating|reciting|retelling|reporting|replaying|practicing|imitating|trying out) |(?:those|these|that|it) (?:were|are|was|is) (?:the |her |his |their |your )?(?:exact |last )?(?:words|message|lines?|command)|(?:they|he|she|you) (?:told|said|yelled|called|read|wrote|shouted|keeps? saying|used to say))|[.!;,](?:[^;.!?]{0,16})(?:原话|照着念|复读|复述|转述|广播里|引用|是台词|说的(话|来着|是)|念[的昨剧稿]|说得轻巧|我念的|就是这句|这一句|这一段|这就是|录音里|我读的|这是.*说的|我在.*听到的|告诉我的是|翻来覆去|念了一遍))|[.!;,—…]+ *(?:(?:(?:he|she|they|somebody|someone|somebody else|someone else)(?:'ll| will| can| should| is going to) (?:do|handle|take care of) (?:it|that|this)|(?:(?:it|this|that|there)(?:'s| is) )(?:(?:a |the |my |your |his |her |their |just |our |only |for |another ){0,3}(?:joke|quote|veto|test|line|example|job|call|choice|decision|turn|tomorrow|forbidden|prohibited|not allowed)))|(?:它|我|他|她|这|那|全|都|其实|现在|只是|不过){0,4}(?:(?:才|都|还|就|也|只|不过)?是(?:我|在|一|个|句|场|段|个小){0,4}(?:玩笑|台词|测试|猜想|引用|原话|假设|演示|举例|比方|瞎说的|随口说的)|(?:自己|会|要|在)?(?:开玩笑|来(?:做|干|弄|处理|操作|负责)|负责|说着玩|负责做)|(?:禁止|不许|不能|还不许|不得)(?:启动|执行|动手|操作|开动|进行|动它|乱动)))(?:了|啊|吧|的)?[ .!]*$", 20, "do it|do that|do this|handle it|handle that|handle this|he called|he keep saying|he keeps saying|he read|he said|he shouted|he told|he used to say|he wrote|he yelled|imitating |is that |it are |it is |it was |it were |it's |practicing |quoting |reading |reciting |repeating |replaying |reporting |retelling |take care of it|take care of that|take care of this|that are |that is |that was |that were |that's |there is |there's |these are |these is |these was |these were |they called|they keep saying|they keeps saying|they read|they said|they shouted|they told|they used to say|they wrote|they yelled|this is |this's |those are |those is |those was |those were |trying out |was that |what |you called|you keep saying|you keeps saying|you read|you said|you shouted|you told|you used to say|you wrote|you yelled|不得乱动|不得动它|不得动手|不得启动|不得开动|不得执行|不得操作|不得进行|不能乱动|不能动它|不能动手|不能启动|不能开动|不能执行|不能操作|不能进行|不许乱动|不许动它|不许动手|不许启动|不许开动|不许执行|不许操作|不许进行|举例|假设|原话|台词|听到的|告诉我的是|复读|复述|就是这句|广播里|引用|录音里|念了一遍|念剧|念昨|念的|念稿|我读的|来做|来处理|来干|来弄|来操作|比方|测试|演示|照着念|猜想|玩笑|瞎说的|禁止乱动|禁止动它|禁止动手|禁止启动|禁止开动|禁止执行|禁止操作|禁止进行|翻来覆去|说得轻巧|说的是|说的来着|说的话|说着玩|负责|转述|这一句|这一段|这就是|这是|随口说的");
        static readonly LiteralGuard VoiceProxy = new LiteralGuard("(?:^(?:[,! ]*)?(?:please |can you |could you |would you |just )?(?:ask|tell|remind|say to|invite|get) (?!(?:the |a |an |that |this |it |rid |me |your ||))(?:[a-z][a-z'-]{1,24}|him|us|her|them) (?:to |please |go |that |and )+(?:|[a-z-]+ (?:the )?)|^(?:[,! ]*)?(?:he|she|they|the other one|somebody|someone|it|that guy)(?:'s |'ll |'d |'re | )(?:(?:the one |who |can |could |needs to |should |will |would |has to |ought to |wants to |going to |is going to |might |already |can just |just |said [a-z]+ )+)?(?![a-z])|^(?:[,! ]*)?(?:(?:请|能不能|麻烦|帮我|去|你|再|替我){0,4}(?:叫|让|找|喊|提醒|告诉|派|安排|拜托)(?:他|她|别人|他们|她们|大家|小[一-鿿]{1,3}|阿[一-鿿]{1,3})(?:去|把|帮我|替我|来|给|先|再|直接|过来){0,3}(?:|.{0,5})|(?:我来(?:帮|替|给|把)|(?:他|她|他们|她们|别人|有人)(?:来|自己|会|得|可以|负责|马上|打算|坐.{0,6}就能|已经|等会要|一会去|该|要去))(?:亲自|自己|先|给|帮|去|替|直接|把|对|来|再|弄){0,4}(?:|[^,.!?]{0,7})))", 20, "ask |get |he |he'd |he'll |he're |he's |invite |it |it'd |it'll |it're |it's |remind |say to |somebody |somebody'd |somebody'll |somebody're |somebody's |someone |someone'd |someone'll |someone're |someone's |tell |that guy |that guy'd |that guy'll |that guy're |that guy's |they |they'd |they'll |they're |they's |他|别人|大家|她|小|我来帮|我来把|我来替|我来给|有人|阿");
        static readonly LiteralGuard VoiceTailCall = new LiteralGuard(", *(?!(?:or|if|but|and|no|a|an|ok|okay|huh|please|then|thanks|quick|asap|too|now|yeah|yep|sure|mate|sir|boss|buddy|again|next|stat|today|now|right|here|instead|first|tonight|actually|afterwards|maybe|ready|fast|right|alright|pal|friend|love|chief|captain|quickly|gently|anyway|eh|now|wait|stop|cancel|oh|go|no|sorry)\\b)[a-z]{2,20}[.!?]+ (?:i[' ]|you |we |he|she|they|there |it )", 20, " he| i | i'| it | she| there | they| we | you ");
        static readonly Regex VoiceReportedStop = new Regex("^(?:he|she|they|we|the (?:cast|crowd|radio|singer|guard|speaker|actor)) (?:yelled|said|sang|shouted|read out|called out|wrote|used to yell) (?:stop|cancel|wait|don't|hold on)[.! ,]+(?:it's|it is|that is|that was|that's) (?:a |the |just |part |only )[^!?]{2,60}[.!]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard VoiceTerminal = new LiteralGuard("(?:^|[.!;, ]+)(?:(?:you know what|actually|no|wait|forget that|oh|ok|really|everyone|both|just|now)[ .,;!]+){0,3}(?:(?:hands off|don't touch (?:it|that|either|them)|leave (?:them|both of them) alone|stay back|don't do (?:it|anything|either)|do nothing)[ .!]*$|(?:forget it|never mind|nevermind|leave it|cancel (?:it|that|both|everything)|belay that|stop)[.,!; ]+(?:[a-z']+[' ]?s (?:doing|on|not|broke)|the [a-z'-]+(?:'s| is| has)|i (?:need|think|can't|will|already)|we (?:can't|already|must)|no (?:need|time)|both (?:stay|are)|i've|we've|i'm|it's|there's)[^,;!?]{0,38}[.!]*$)|(?:^|[.,!…]+)(?:哎|喂|啊|哈|欸|呀|唉|哎呀)?(?:算了|停下|取消|作废|撤回|收回|别动|别碰|都别碰|不用了){1,3}(?:[, .!]+(?:都别碰|都别动|[^,.!?]{1,14}(?:坏了|坏掉了|没了|出错了|用完了|裂了|够了|已经在[^,.!?]{1,5}了|弄错了|不能动|不准动|不许动)))?[ .!]*$|[.!;,—…]+ *(?:(?:okay|ok|oh|actually|no|please|now|just|wait|on second thought)[,.! ]+){0,3}(?:(?:(?:cancel|stop|revoke|undo|belay|scratch|withdraw|retract|forget)(?: (?:it|that|this|everything|all|both|the|my|that last|our last|my last))?(?: (?:request|command|order|instruction|action|one))?)|(?:(?:it|that|this)(?:'s| is)|consider (?:that|it|this)) (?:cancelled|canceled|withdrawn|revoked|off)|hold off|never ?mind|forget about it|don't do that|don't go ahead)[ .!]*$|[.!;,—…]+ *(?:(?:请|刚才的?|刚刚的?|刚说的|最后|这|那|一|条|句|指令|命令|请求|操作|现在|立刻|马上|全部|统统|全都|都|给我|先|还是)[ ,]*){0,8}(?:算了|作废|撤回|撤销|撤消|收回|取消|停手|停下|中止|终止|停止|不要动|不做了|别动|当我没说)(?:(?:所有|全部|刚才的?|这|那|一|条|句|指令|命令|请求|操作|动作|任务|了|吧|哈|啊)){0,7}[ .!]*$", 20, "belay|cancel|consider it |consider that |consider this |do nothing|don't do |don't go ahead|don't touch |forget|hands off|hold off|it is |it's |leave |never mind|nevermind|retract|revoke|scratch|stay back|stop|that is |that's |this is |this's |undo|withdraw|不做了|不用了|不要动|中止|作废|停下|停手|停止|别动|别碰|取消|当我没说|撤回|撤消|撤销|收回|算了|终止");
        static readonly LiteralGuard VoiceFacts = new LiteralGuard("(?:^(?:我|他|她|你|它|他们|我们|我[一-鿿]{1,4})把[^,.!]{0,10}(?:吃|喝|丢|扔|拆|搞|卖|摔|送|放|弄|打|砸|借|拿|买|用|洗|收|藏|带|花|开|关)[一-鿿]{0,4}了[.!]*$|(?:光|一)(?:听到?|看见?|想到?)(?:它|他|她|这|那).{0,12}就.{1,9}[.!]*$|\\b(?:making me want to|gonna get us|reminds me of|makes? me think of)\\b)", 20, "\u0001他|\u0001你|\u0001她|\u0001它|\u0001我|\u0002gonna get us\u0003|\u0002make|\u0002making me want to\u0003|\u0002reminds me of\u0003|一听他|一听到他|一听到她|一听到它|一听到这|一听到那|一听她|一听它|一听这|一听那|一想他|一想到他|一想到她|一想到它|一想到这|一想到那|一想她|一想它|一想这|一想那|一看他|一看她|一看它|一看见他|一看见她|一看见它|一看见这|一看见那|一看这|一看那|光听他|光听到他|光听到她|光听到它|光听到这|光听到那|光听她|光听它|光听这|光听那|光想他|光想到他|光想到她|光想到它|光想到这|光想到那|光想她|光想它|光想这|光想那|光看他|光看她|光看它|光看见他|光看见她|光看见它|光看见这|光看见那|光看这|光看那");
        static readonly Regex VoiceDescribe = new Regex("^(?:'s | is | was | has | just | still | keeps | will | always )[^,.!?]{1,28}[.!]+ *[,! ]+(?:(?:please|just|go ahead and|come on) )?([^,.!?]{1,20}(?:him|her|it)(?: [a-z]{1,15})?(?: for me)?[.!]*)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex VoiceCounter = new Regex("^(?:(?:he|she|they|you) said  (?:the |my |your |our )?[.!]+ *(?:i'm|i am) (?:asking|telling) you to  (?:it|him|her) instead|(?:他|她|他们|你)说(?:给|让|叫|把)?[.!,]+(?:我|现在我)(?:让|叫|请)你(?:先|给|把|去){0,2}(?:他|她|它)(?:,先别[一-鿿]{1,2})?)[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex VoiceReplace = new Regex("^(?:(?:那句|那段|那个|那件事|的事)(?:先)?(?:别管|放下|跳过|算了|别理了)[.!]+[,! ]*(?:把|让|给)(?:吧|哈)?|ignore (?:what i said|the part|that bit) about (?:the )?[.!]+ *(?:,? )? (?:the )?(?:,? )?)[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex VoiceDual = new Regex("^(?:(?:(?:skip|forget|drop|never mind|cancel) (?:the |that )?[a-z][a-z '-]{1,18}[.!]+ )?(?:(?:go on|please|ok|okay|hey|look|now)[ ,.]+)?(?:[, !]+)?(?:please |just )?(?:(?: (?:the |my |our )?)|(?:give (?:the )? (?:a |one |another )?))(?: instead| for me| now|, please| please| first| right now| this time)?(?:[.!]| for me\\?|(?<=for me)\\?)?(?: (?:he|she|it|that)(?:'s | is )(?:all [a-z]{2,14}s|(?:still )?(?:shak|shiver|wobbl|trembl|wait|hungr|cry|hurt|freez|bleed|leak|burn|overheat|rattl|squeak|fall|sink|float|jam)m?ing)[.!]*)?|(?:[^.!?]{1,12}先不[^.!?]{1,7}了[,!.]改)?(?:[,!.]?)?(?:去|请|麻烦|帮我|先|替我|现在|就){0,2}(?:(?:给|帮|把|替)?|(?:给)?)(?:一下|吧|哦|呗|啊|去|先|就好|一下吧)?[.!]?(?:[,!](?:(?:它|他|她|全|都|一直|还|快|正在|在){1,3}(?:发抖|摇晃|抖|哭|掉|晃|等|摇|发烫|着火|冒烟|发冷|发热|颤抖|过热|漏水|打结|卡住|裂开|磨损|冒火|发光|受伤)(?:好久|半天|很久|一阵|了|呢|啦|啊){0,3})[.!]*)?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard VoiceDoubt = new LiteralGuard("(?:[;“”«»\\x60\\x22]|(?:^|[^a-z])(?:they|i|you|we|unless|no|not|meant|was|did|don't|own|stop|wait|said|says|never|can't|but|if|when|later|maybe|think|saying|say|owner|tell|instead of|won't|rather|report|heard|before|after|could|should|would)(?![a-z])|听说|替他|等一下|等我|等会|过会|放弃|不要|停|别|没|还不|算了|先等|先不要|会不|要不|是想|等会|好像|只有|如果|刚才|本来|其实|他说|她说|转告|我来|别|等一下|回头|下次|取消|可能|已经|说过|告诉|好想|改天|开玩笑|念|先放着|先停|不许|不准)", 20, "\"|;|`|after\u0003|before\u0003|but\u0003|can't\u0003|could\u0003|did\u0003|don't\u0003|heard\u0003|i\u0003|if\u0003|instead of\u0003|later\u0003|maybe\u0003|meant\u0003|never\u0003|no\u0003|not\u0003|own\u0003|owner\u0003|rather\u0003|report\u0003|said\u0003|say\u0003|saying\u0003|says\u0003|should\u0003|stop\u0003|tell\u0003|they\u0003|think\u0003|unless\u0003|wait\u0003|was\u0003|we\u0003|when\u0003|won't\u0003|would\u0003|you\u0003|«|»|“|”|下次|不准|不要|不许|他说|会不|停|先放着|先等|其实|刚才|别|取消|只有|可能|听说|告诉|回头|她说|好像|好想|如果|已经|开玩笑|念|我来|改天|放弃|是想|替他|本来|没|等一下|等会|等我|算了|要不|说过|转告|过会|还不");
        static readonly Regex VoiceRestated = new Regex("(?:我说的|我刚才说|我想说|我想.*说的|照原话|按原话|(?:按|照|还是|刚才想|照着).{0,10}(?:刚才|前面|上次|想|说过|说的)|(?:that's what i (?:want|need)|i want you to|i (?:mean|meant)|my turn now|your turn|i'm asking you|sorry,? make that|reading .{0,20}wrong|but i said))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard VoiceSecondActor = new LiteralGuard("^(?:(?:|well|uh|oh|please)[ ,!]+){0,2}(?:(?:let|have|ask|make|tell|help) (?:him|her|them|someone|somebody) (?:to |go |please )?|(?:let|have|ask|tell) (?!me |it |us |you |the |my |our |one )[a-z]{2,16} (?:to )?|(?:他|她|他们|她们)(?:正在|能|就|刚|自己|来|会|在|去|负责|已经|正好在|昨天)(?:[一-鿿]{0,8})(?:|.{0,5}))", 20, "ask |have |help her |help him |help somebody |help someone |help them |let |make her |make him |make somebody |make someone |make them |tell |他们会|他们刚|他们去|他们在|他们就|他们已经|他们昨天|他们来|他们正在|他们正好在|他们能|他们自己|他们负责|他会|他刚|他去|他在|他就|他已经|他昨天|他来|他正在|他正好在|他能|他自己|他负责|她们会|她们刚|她们去|她们在|她们就|她们已经|她们昨天|她们来|她们正在|她们正好在|她们能|她们自己|她们负责|她会|她刚|她去|她在|她就|她已经|她昨天|她来|她正在|她正好在|她能|她自己|她负责");
        static readonly LiteralGuard VoiceParticle_end = new LiteralGuard(" (?:off|on|up|down|out|in|back|away|over|around|apart)(?:,? (?:please|now|first|again|for me|instead))?[.!]*$", 20, " apart| around| away| back| down| in| off| on| out| over| up");
        static readonly Regex VoiceSplit = new Regex("^(?:(?:on second thought|you know what|change of plan|changed my mind|one more thing|hold on|hang on), )?(?:([a-z][a-z' -]{0,23}), )?(?:please |just )?([a-z][a-z-]{1,22}) ((?:the |my |our |your |that |this )?)([a-z0-9][a-z0-9' -]{0,47}) (off|on|up|down|out|in|back|away|over|around|apart)(?:,? (?:please|now|first|again|for me|instead))?[.!]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex VoiceElsewhere = new Regex("(?:\\b(?:the other|another|a different|some other)(?:(?: one| thing| object| item| target)\\b|(?=[,.!?; ]*(?:$|instead|please)))|(?:另外[一那这]|另[一那这]|(?:别的|其他的|其它的|剩下的|不同的)(?=[吧呀啊哦,!.?]|$)|换一(?!下)))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard VoiceBystander = new LiteralGuard("(?:^(?!(?:好|那个|哎|喂|嗯|行|得|对|别急|等下|等等|等会|拜托|谢谢|麻烦|请|再来|对了|先别|没错|可以|可以了|不好意思|其实|抱歉|等等啊|啊对|不对|不对啊|就是|喂喂|然后|好的|嗨|这次|这回|算了|现在|停一下|快点|麻烦你|辛苦了|这样吧|要不然|趁现在|我想想|下一步|接下来|改一下|慢着|换一个|要不|刚刚|之前|刚才|错了|说错了),)(?![我你他她它没换留这那先再别让给])(?!(?:[一-鿿]{1,3})[呀了吧啊着呢哈嘛呗的哦啦],)[一-鿿]{2,4},(?:趁|等我|我去|你|麻烦你|能不能请你|能请你|可不可以麻烦你)(?:[^.!?]{0,38})(?:|)|(?:|)[^.!?]{0,24}[.!]+ *[,! ]*(?:are you |you |can you hear |where are |still |hey |hello|你还|在吗|人呢|还在|听得|在不在|去哪了|掉线|怎么了|能听到)[^.!?]{0,24}\\?$)", 20, ",你|,可不可以麻烦你|,我去|,等我|,能不能请你|,能请你|,趁|,麻烦你|?\u0003");
        static readonly LiteralGuard VoiceRecalled = new LiteralGuard("(?:[.!;,]+[^,.!?]{0,14}(?:听见|听到|见过|读过|念过|记得|听过|记住|说过|刚念|在念)(?:过|的|了|是|就是|就|的就是|原来是){0,3}[这那](?:个|一|条|句|段|些|行){1,3}(?:话|台词|原话|字|指令|广播|提示|录音)?[了啊呀吧的呢.!]*$|[.!;,]+ *(?:i|we)(?:'ve| have| keep| just| still)? (?:hear(?:d|ing)?|remember|recall|read|saw) (?:that|this|those|these)(?: exact| same| old)? (?:line|words|quote|order|voice|message|phrase)[^.!?]{0,29}[.!]*$)", 20, "line|message|order|phrase|quote|voice|words|刚念|听到|听见|听过|在念|念过|见过|记住|记得|说过|读过");
        static readonly Regex VoiceAssignment = new Regex("^(?:(?:(?:i|we)(?:'ll| will| can| am going to| are going to) (?:just |go |personally |already )?(?: (?:the |my |this |that )?|(?:do|take|handle|take care of) (?:the )?)(?: myself| ourselves| here| first)?|(?:that |the |this )?['\\x22“‘] (?:the |my |our |this |that )?['\\x22”’](?: bit| thing| line| part)? (?:was|is|came from) (?:just |only |from |in |the |a |that |an ){0,4}(?:demo|tutorial|training|lesson|example|test|script|manual|guide|recording|radio|message))[.!]+ *(?:[,! ]+(?:please |you |can you |could you ){0,2} (?:the |my |that |this |our )?|you (?:please )? (?:the |my |our |this |that )?, )(?: please| for me| instead| now)?|(?:(?:我|我们)(?:会|自己|就|这边|先|负责|来|去){0,4}(?:|(?:给|帮|把|替)?)(?:就行|好了|啦|吧|了)?|(?:刚才|刚刚|前面|上面|之前)?(?:这|那|一|段|条|句|行|个){0,4}[“‘\\x22](?:|(?:给|把)?)[”’\\x22](?:是|只是|就|出自|在|个|刚才){1,3}(?:教程|例子|示范|测试|台词|演示|剧本|提示|广播|录音)(?:里|中|的|说的|而已){0,3})[.!]+[,!]*(?:请|麻烦|你|帮我|就|先){0,3}(?:|(?:把|帮|替|给)?)(?:吧|就好|就行|一下)?)[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex VoiceImmediate = new Regex("^(?:(?:actually|wait|hold on|on second thought|hey|)[,! ]+){0,2}(?:please |just |only |go ahead and ){0,2} (?:it|that|him|her|them)(?: now| for now| first| instead| now please)?[.!]+ *(?:i|we)(?:'ll| will| can) (?:do|deal with|handle|take care of|sort out) (?:the |my |our |those |his |her |their )(?!(?:job|request|same|order|command|thing|task|action|whole|rest)\\b)[a-z'-]{2,18} (?:tomorrow|later|tonight|next time|in the morning|afterwards)[.! ]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        Result SplitAction(string text, TurnContext frame, long tick, string offered, string subject)
        {
            var m = VoiceSplit.Match(text);
            if (!m.Success) return null;
            string who = m.Groups[1].Value, root = m.Groups[2].Value;
            string article = m.Groups[3].Value, noun = m.Groups[4].Value, end = m.Groups[5].Value;
            string joined = root+" "+end, objectForm = root+" it "+end;
            bool called = who=="" || who=="please" || who=="ok" || who=="okay" || who=="hey" || who=="actually" || who=="wait" || who=="sorry";
            string op="";
            bool stem=false;
            foreach (var word in vocabulary)
            {
                if (word.role==Address && who==word.alias) called=true;
                if (word.role!=Verb) continue;
                if (word.alias==root) stem=true;
                if (word.alias!=joined && word.alias!=objectForm) continue;
                if (op!="" && op!=word.key) return Hold("ambiguous_predicate");
                op=word.key;
            }
            if (!stem && op=="") return null;
            string target="";
            foreach (var item in frame.Items)
            foreach (string term in item.LiteralNames)
            {
                if (term==noun+" "+end || term==article+noun+" "+end ||
                    (who!="" && who==term)) return Hold("ambiguous_identity");
                if (term!=noun && term!=article+noun) continue;
                if (target!="" && target!=item.Id) return Hold("ambiguous_identity");
                target=item.Id;
            }
            if (target=="" && article=="" && noun=="it" && (end=="off" || end=="on"))
            {
                if (subject=="") return Hold("missing_selection");
                target=subject;
            }
            if (target=="") return null;
            if (!called || VoiceDoubt.IsMatch(text) || S.ChatQuote.IsMatch(text)) return Hold("ambiguous_speaker");
            if (op=="" && end=="around") return null;
            if (op=="" || (offered!="" && !HasVerb(offered))) return Hold("unverified_particle");
            if (glossary.Missing(text,frame)) return Hold("missing_selection");
            live.Invalidate();
            return new Result(live.Issue(frame,tick,op,target,"separated_predicate"));
        }

        // Only consider complete two-slot parses. A solitary shared word,
        // duplicate roles or a disagreement between parses cannot authorize.
        Result Homonym(string text, TurnContext frame, long tick, string offered)
        {
            if (Request.FinalWithdrawal.IsMatch(text) || VoiceTerminal.IsMatch(text)) return Hold("closing_stop","cancel");
            if (text.Length>80 || vocabulary.Count>256 || frame.Items.Count>48 ||
                VoiceDoubt.IsMatch(text) || glossary.Missing(text,frame) || S.ChatQuote.IsMatch(text)) return null;
            string marked=text;
            foreach (var a in vocabulary)
            {
                if (a.role!=Address) continue;
                int pos=text.IndexOf(a.alias,StringComparison.Ordinal);
                if (pos<0 || pos>12 || pos>0 && text[pos-1]!=' ' && text[pos-1]!=',') continue;
                int end=pos+a.alias.Length;
                if (end<text.Length && Word(text[end-1]) && Word(text[end])) continue;
                if (vocabulary.Any(v=>v.role==Verb && v.alias==a.alias) ||
                    frame.Items.Any(o=>o.LiteralNames.Contains(a.alias))) return null;
                marked=text.Substring(0,pos)+Address+text.Substring(end);
                break;
            }
            string owner="", op="";
            int alternatives=0;
            foreach (var obj in frame.Items)
            foreach (var label in obj.LiteralNames)
            {
                if (label.Length==0) continue;
                for (int at=marked.IndexOf(label,StringComparison.Ordinal); at>=0;
                    at=marked.IndexOf(label,at+1,StringComparison.Ordinal))
                {
                    if (++alternatives>24) return null;
                    string line=marked.Substring(0,at)+Item+marked.Substring(at+label.Length);
                    foreach (var verb in vocabulary)
                    {
                        if (verb.role!=Verb || verb.alias.Length==0) continue;
                        int pos=line.IndexOf(verb.alias,StringComparison.Ordinal);
                        if (pos<0) continue;
                        string check=line.Substring(0,pos)+Verb+line.Substring(pos+verb.alias.Length);
                        if (!VoiceDual.IsMatch(check)) continue;
                        if (op!="" && (op!=verb.key || owner!=obj.Id)) return null;
                        owner=obj.Id;
                        op=verb.key;
                    }
                }
            }
            if (op=="" || (offered!="" && !vocabulary.Any(v=>v.role==Verb && v.key==offered))) return null;
            var fresh=live.Issue(frame,tick,op,owner,"syntax_pair");
            return new Result(fresh);
        }

        Result WhoActs(Result shown, Utterance u, string text, TurnContext frame, long tick, string subject="")
        {
            string s=u.Line;
            if (s.Length>128 || u.Collision || s.Length<5 || s.IndexOf('\0')>=0) return null;
            if (shown.Route=="cancel" && VoiceReportedStop.IsMatch(s)) return Hold("recalled_speech","none");
            if (VoiceTerminal.IsMatch(s)) return Hold("closing_stop","cancel");
            if (u.Actions.Count==2 && u.Names.Count==2 && s.IndexOf(Address)>=0 &&
                VoiceAssignment.IsMatch(s))
            {
                var id=RepairTarget(u.Names[1],frame);
                if (id!="") return BindEditPair(u.Actions[1].Ids.First(),id,"assigned_here",text,frame,tick);
                return Hold("missing_selection");
            }
            if (subject!="" && u.Actions.Count==1 && u.Names.Count==0 &&
                s.IndexOf('.')>=0 && VoiceImmediate.IsMatch(s))
                return BindEditPair(u.Actions[0].Ids.First(),subject,"present_request",text,frame,tick);
            if (u.Actions.Count==0 && VoiceFacts.IsMatch(s) && shown.Route!="cancel") return Hold("aside","none");
            if (shown.Route=="preview")
            {
                if (subject!="" && shown.TargetId==subject && u.Names.Count==0 && VoiceElsewhere.IsMatch(s))
                    return Hold("different_referent");
                if ((s.IndexOf(',')>=0 || s.IndexOf(Address)>=0) && VoiceBystander.IsMatch(s))
                    return Hold("different_listener","none");
                if (VoiceRecalled.IsMatch(s)) return Hold("recalled_speech","none");
                if (VoiceProxy.IsMatch(s) || VoiceSecondActor.IsMatch(s) || VoiceTailCall.IsMatch(s))
                    return Hold("different_actor","none");
                if (VoiceRelay.IsMatch(s) && !VoiceRestated.IsMatch(s)) return Hold("reported_dialogue","none");
                return null;
            }
             if (u.Names.Count==1 && u.Actions.Count==0 && s.IndexOf(Address)>0 &&
                VoiceDescribe.Match(s) is {Success:true} direct)
            {
                string body=direct.Groups[1].Value;
                string id=RepairTarget(u.Names[0],frame);
                if (id!="" && !RewriteBarrier.IsMatch(body) && !RewriteSpeech.IsMatch(body))
                {
                    string op=Predicate(RewriteOwner.Replace(body,Item.ToString(),1));
                    if (op!="") return BindEditPair(op,id,"direct_address",text,frame,tick);
                }
            }
            if (u.Names.Count==1 && u.Actions.Count==2 && u.Verbs.Count==2 && VoiceCounter.IsMatch(s))
            {
                string id=RepairTarget(u.Names[0],frame);
                int neg=text.LastIndexOf("先别",StringComparison.Ordinal);
                string op=u.Actions[1].Ids.First();
                if (neg>=0 && vocabulary.Any(v=>v.role==Verb && v.key==op &&
                    v.alias.StartsWith(text.Substring(neg+2).TrimEnd('.','!',' '),StringComparison.Ordinal))) return null;
                if (id!="") return BindEditPair(op,id,"speaker_request",text,frame,tick);
            }
            if (u.Names.Count==2 && u.Actions.Count==1 && u.Targets.Count==2 && VoiceReplace.IsMatch(s))
            {
                string id=RepairTarget(u.Names[1],frame);
                if (id!="") return BindEditPair(u.Actions[0].Ids.First(),id,"direct_address",text,frame,tick);
            }
            return null;
        }

        static readonly Regex RevisionDecline = new Regex("(?:^|[.!;] +)(?:[, ]+)?(?:please +)?(?:no|skip|cancel|forget|hold off on) (?:any |more |the |all )?(|[a-z][a-z-]{1,28})(?: (?:now|please|today|for now|this time))?(?:[ ,]{1,3}(?:|please|thanks))?[.!… ]{0,3}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RevisionAttributed = new Regex("(?:\\b(?:if|unless|when|suppose|said|say|saying|says|wrote|writes|line|heard|reads|asked|told|yelled|means|meant|thought|sign|example|read|called|report|claimed|quote|question|title)\\b|[?\\\"‘’“”「」])",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard RevisionUnbound = new LiteralGuard("(?:(?:(?:跟|和|或|还有|以及|、|与|还是|,|, )|(?:这|那|有)?[两几三]..{0,1})(?:里(?:面|头)?|之中|其中|之间|当中|中)(?:随便挑|帮我选|帮我挑|有|总有|还有|只要|得选|想选)?(?:某一?|一|任意一)[一-鿿]|(?:\\bone of (?:the )? (?:or|and) (?:the )?(?=$|[ ,!.?;]))|(?:^|[,!. ]{1,3})(?:我|咱)?(?:还|都)?(?:在想|没想好|没决定|在考虑|没确定)(?:要|该)??(?:哪|谁|哪个|什么)|(?:i(?:'m| am) (?:still )?(?:deciding|thinking)|i (?:still )?haven't (?:picked|chosen)) (?:which|what|who))", 20, "\u0002one of | haven't |deciding|thinking|一|在想|在考虑|某|没决定|没想好|没确定");
        static readonly Regex RevisionWithdrawThenName = new Regex("^(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:(?:先|就)?(?:别|不用|不要|不必|别再|不|甭)|取消)(?:了|啦|吧|啊|哦|呀|哈|先|也罢)?[,!.…;: ]{1,5}(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:那就|只|直接|还是|改成|先|改为|换成)?(?:请|麻烦|帮我|给我|你|先|直接|现在|只)?(?:(?:给|帮|把|对|向|让)?(?:给我|来|上|加|用|做|弄|整|打|挂|安|进行|再)?(?:一?个|一下|点|上|次)?|(?:一下|下|好|一遍|个)?| (?:me )?(?:that |this |the )?)(?:就(?:行|好|够)(?:了)?|一下|吧|就可以了|就成|就好啦)?(?:[ ,]{1,3}(?:|please|thanks))?[.!… ]{0,3}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RevisionWithdrawThenIt = new Regex("^(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:(?:先|就)?(?:别|不用|不要|不必|别再|不|甭)|取消)(?:了|啦|吧|啊|哦|呀|哈|先|也罢)?[,!.…;: ]{1,5}(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:(?:改成|换成|那就|还是|直接|只要|改为|改用)?(?:它|它们|他|她|那(?:个|件|只|台|条|把|辆|块)|这(?:个|件|只|台|条|把|辆|块)|(?:给|把)它)(?:就|先|给我|正常|直接|只要|照常|就正常|还是|改成|重新)?|(?:改成|还是|先|直接|换成|就)?(?:它|它们|他|她|那(?:个|件|只|台|条|把|辆|块)|这(?:个|件|只|台|条|把|辆|块)|(?:给|把)它))(?:就(?:行|好|够)(?:了)?|一下|吧|就可以了|就成|就好啦)?(?:[ ,]{1,3}(?:|please|thanks))?[.!… ]{0,3}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RevisionNewVerb = new Regex("^(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:请|麻烦|帮我|给我|你|先|直接|现在|只)?(?:(?:给|帮|把|对|向|让)?(?:给我|来|上|加|用|做|弄|整|打|挂|安|进行|再)?(?:一?个|一下|点|上|次)?|(?:一下|下|好|一遍|个)?| (?:me )?(?:that |this |the )?)(?:了|啦|吧|啊|哦|呀|哈|先|也罢)?[,!.…;: ]{1,5}(?:不对|等下|啊不|不不|哎不|哦不|不|等等|说反了|我说错了|我改主意了|我是说|改口|错了|说错了|慢着|wait|sorry|actually|i mean|no)[ ,.!]{0,3}(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:(?:(?:改成|改为|换成|换作|改|还是|改一下|换一下|重新|倒是|改用|现在|直接|只要|只|(?:switch|change) (?:that |it )?to |instead |make (?:it|that) ))?)(?:(?:它|它们|他|她|那(?:个|件|只|台|条|把|辆|块)|这(?:个|件|只|台|条|把|辆|块)|(?:给|把)它)(?:正常|改成|还是|直接)?|(?:就|先|只|只要|正常|直接))?(?:一下|下|一遍| it| that one| this one| instead| it instead)?(?:就(?:行|好|够)(?:了)?|一下|吧|就可以了|就成|就好啦)?(?:[,!. ]{1,4}(?:它|这|那|东西|那个|这个)(?:是|看起来|好像|已经|好像是|有点|被)?(?:放|摆|装|排|贴|挂|放得|摆得)?(?:偏|歪|斜|歪了|反|倒|错|松|乱|旧|脏|坏|漏|湿|干|破|暗|散|破损|太大|太小)(?:了|啦|的|着|了呢)?)?(?:[ ,]{1,3}(?:|please|thanks))?[.!… ]{0,3}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RevisionChangeTask = new Regex("^(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:(?:刚(?:才)?(?:说的|那(?:个|句|条|次))|上一(?:条|句|个)|之前的|上次的|前面那(?:个|条|句))(?:先|就|都)?(?:不(?:弄|做|要|用了|管)|别做|取消|算了|撤回|作废|当我没说)(?:了|啦)?|(?:forget|drop|cancel|ignore) (?:it|that|the last (?:one|request|bit)))[,!.…;: ]{1,5}(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:改成|改为|换成|换作|改|还是|改一下|换一下|重新|倒是|改用|现在|直接|只要|只|(?:switch|change) (?:that |it )?to |instead |make (?:it|that) )[, ]{0,2}(?:请|麻烦|帮我|给我|你|先|直接|现在|只)?(?:(?:给|帮|把|对|向|让)?(?:给我|来|上|加|用|做|弄|整|打|挂|安|进行|再)?(?:一?个|一下|点|上|次)?|(?:一下|下|好|一遍|个)?| (?:me )?(?:that |this |the )?)(?:就(?:行|好|够)(?:了)?|一下|吧|就可以了|就成|就好啦)?(?:[ ,]{1,3}(?:|please|thanks))?[.!… ]{0,3}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RevisionAbbrev = new Regex("^(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:(?:先|就)?(?:别|不用|不要|不必|别再|不|甭)|取消)([一-鿿]{1,4}?)(?:了|啦|啊|吧)[,!.…;: ]{1,5}(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:改成|改为|换成|换作|改|还是|改一下|换一下|重新|倒是|改用|现在|直接|只要|只|(?:switch|change) (?:that |it )?to |instead |make (?:it|that) )(?:请|麻烦|帮我|给我|你|先|直接|现在|只)?(?:(?:给|帮|把|对|向|让)?(?:给我|来|上|加|用|做|弄|整|打|挂|安|进行|再)?(?:一?个|一下|点|上|次)?|(?:一下|下|好|一遍|个)?| (?:me )?(?:that |this |the )?)(?:就(?:行|好|够)(?:了)?|一下|吧|就可以了|就成|就好啦)?(?:[ ,]{1,3}(?:|please|thanks))?[.!… ]{0,3}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RevisionWrongClick = new Regex("^(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:我|我刚|刚才|我刚才)?(?:点|按|选|说|打|指|标|圈|看|敲|写)(?:歪|错|反|岔|偏)(?:字|目标|位置|地方|对象)?(?:了|啦)?[,!.…;: ]{1,5}(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2}(?:我|我刚才)?(?:本来|其实)?(?:想(?:说|选|点|指|标|要)|要|说|指|要说|要选|选)(?:的)?(?:是|应该是)(?:就(?:行|好|够)(?:了)?|一下|吧|就可以了|就成|就好啦)?(?:[ ,]{1,3}(?:|please|thanks))?[.!… ]{0,3}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RevisionReadBack = new Regex("^(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2} (?:the |that |this )?(?: for me| please)?[,!.…;: ]{1,5}(?:不对|等下|啊不|不不|哎不|哦不|不|等等|说反了|我说错了|我改主意了|我是说|改口|错了|说错了|慢着|wait|sorry|actually|i mean|no)[,!.…;: ]{1,5}(?:the |its |this |that )?(?:label|tag|plate|sticker|name tag|nameplate|caption) (?:says|reads|shows) (?:the )?[.!][ ]+(?:(?:|哎|诶|欸|好|嘿|哦|麻烦|请|行|hey|ok|okay|uh|please)[ ,.!]{0,3}){0,2} (?:that one|this one|it)(?: instead)?(?:[ ,]{1,3}(?:|please|thanks))?[.!… ]{0,3}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        // An unrelated predicate followed by "no [actions]" does not grant
        // authority. Only an unambiguous refusal of the current offer retires it.
        bool RefusesOffer(Utterance u,string offered)
        {
            var m=RevisionDecline.Match(u.Line);
            if (!m.Success || RevisionAttributed.IsMatch(u.Line)) return false;
            string noun=m.Groups[1].Value;
            if (noun.Length==1 && noun[0]==Verb)
                return u.Actions.Count==1 && u.Actions[0].Ids.SetEquals(new[]{offered});
            bool matches=false;
            foreach (var row in vocabulary)
            {
                if (row.role!=Verb || row.alias.Length<2 || row.alias.IndexOf(' ')>=0) continue;
                string lemma=row.alias;
                bool changed = noun.Length>lemma.Length &&
                    (noun==lemma+"s" || noun==lemma+"es" || (lemma.EndsWith("y",StringComparison.Ordinal)
                    && noun==lemma.Substring(0,lemma.Length-1)+"ies"));
                if (!changed && noun!=lemma) continue;
                if (row.key!=offered) return false;
                matches=true;
            }
            return matches;
        }

        // Read one bounded change of mind. A replacement must supply its own
        // command. Never transfer the authority of an earlier approved action.
        Result RevisionUpdate(Result shown,Utterance u,string text,TurnContext frame,long tick,string offered,string subject)
        {
            string line=u.Line;
            if (line.Length<4 || line.Length>112 || line.IndexOf('\0')>=0) return null;
            int n=u.Names.Count, v=u.Actions.Count;
            if (n>2 || v>2) return null;
            if (offered!="" && n==0 && v<=1 && line.Contains("no ") && !S.ChatQuote.IsMatch(text)
                && RefusesOffer(u,offered)) return Hold("declined_offer","cancel");
            if (n!=0 && shown.Route!="cancel" && (n==2 || u.Collision) &&
                RevisionUnbound.IsMatch(line) && !S.ChatQuote.IsMatch(text))
                return Hold("unresolved_member");
            if (u.Collision || (n==0 && (v!=2 || subject=="")) ||
                line.IndexOf(',')<0 && line.IndexOf('.')<0 && line.IndexOf('!')<0 &&
                line.IndexOf(';')<0 && line.IndexOf('…')<0) return null;
            if (S.ChatQuote.IsMatch(text) || line.Contains("?")) return null;
            string op="", id="";
            if (v==0 && n==1 && offered!="" && subject!="" && RevisionWrongClick.IsMatch(line))
            {
                op=offered;
                id=RepairTarget(u.Names[0],frame);
            }
            if (v==1 && n==1 && offered!="" && subject!="")
            {
                string next=u.Actions[0].Ids.First();
                var prefix=RevisionAbbrev.Match(line);
                if (RevisionChangeTask.IsMatch(line) || (prefix.Success && PriorOnly(prefix.Groups[1].Value,offered,next)))
                {
                    op=next;
                    id=RepairTarget(u.Names[0],frame);
                }
            }
            if (v==2)
            {
                string initial=u.Actions[0].Ids.First(), replacement=u.Actions[1].Ids.First();
                bool aligns=offered!="" && initial==offered && initial!=replacement;
                if (n==2 && initial==replacement && RevisionReadBack.IsMatch(line))
                {
                    op=replacement;
                    id=RepairTarget(u.Names[1],frame);
                }
                if (n==1 && initial!=replacement && (RevisionNewVerb.IsMatch(line) ||
                    (aligns && RevisionWithdrawThenName.IsMatch(line))))
                {
                    op=replacement;
                    id=RepairTarget(u.Names[0],frame);
                }
                if (n==0 && aligns && subject!="" && RevisionWithdrawThenIt.IsMatch(line))
                {
                    op=replacement;
                    id=subject;
                }
            }
            if (op=="" || id=="") return null;
            if (shown.Route=="preview" && (shown.Verb!=op || shown.TargetId!=id))
                return Hold("disputed_revision");
            return BindEditPair(op,id,"explicit_revision",text,frame,tick);
        }

        static readonly LiteralGuard AccountEvent = new LiteralGuard("^(?:,?)?(?:(?:)?(?:(?:我|咱|他|她|它)们?)?(?:昨[日天晚儿夜]|前[天夜晚]|前阵子|前几天|今早|刚[刚才]|方才|当时|早先|上[次回周月]|先前|之前|早就|已经|曾经|那时)[㐀-鿿]{0,12}(?:[了过][㐀-鿿]{0,12}|[㐀-鿿]{1,9}了)(?:,[了过][㐀-鿿]{1,8})?|(?:(?:昨[日天晚儿夜]|前[天夜晚]|前阵子|前几天|今早|刚[刚才]|方才|当时|早先|上[次回周月]|先前|之前|早就|已经|曾经|那时))?(?:我|咱|他|她|它)们?(?:(?:昨[日天晚儿夜]|前[天夜晚]|前阵子|前几天|今早|刚[刚才]|方才|当时|早先|上[次回周月]|先前|之前|早就|已经|曾经|那时))?(?:被(?:安排|派|要求|委托|叫)|(?:原本|本来|原先|原)(?:打算|想|计划|准备)|差点儿?|险些|听说|听见|听到|记得|看到|看见|发现|听[他她]提过)[㐀-鿿]{0,12}[㐀-鿿]{0,16}|(?:(?:|(?:我|咱|他|她|它)们?)?(?:每次|每当|每回|每逢|一旦|只要|如果|要是|假如)|一(?=))[㐀-鿿]{0,12}[㐀-鿿]{0,9},?[㐀-鿿]{0,10}(?:就|都|会|总)[㐀-鿿]{1,14})(?:,)?[.!]?$", 20, "一旦|上周|上回|上月|上次|之前|今早|假如|先前|刚刚|刚才|前几天|前夜|前天|前晚|前阵子|原先准备|原先想|原先打算|原先计划|原准备|原想|原打算|原本准备|原本想|原本打算|原本计划|原计划|发现|只要|听他提过|听到|听她提过|听见|听说|如果|差点|已经|当时|方才|早先|早就|昨儿|昨夜|昨天|昨日|昨晚|曾经|本来准备|本来想|本来打算|本来计划|每回|每当|每次|每逢|看到|看见|被叫|被委托|被安排|被派|被要求|要是|记得|那时|险些|一");
        static readonly Regex AccountState = new Regex("^(?:,?)?(?:(?:昨[日天晚儿夜]|前[天夜晚]|前阵子|前几天|今早|刚[刚才]|方才|当时|早先|上[次回周月]|先前|之前|早就|已经|曾经|那时)[㐀-鿿]{1,9}把[㐀-鿿]{1,8}了|[㐀-鿿]{1,8}了,(?:昨[日天晚儿夜]|前[天夜晚]|前阵子|前几天|今早|刚[刚才]|方才|当时|早先|上[次回周月]|先前|之前|早就|已经|曾经|那时)(?:还|也|明明)[㐀-鿿]{1,9}|[这那一][阵场股道辆只群块条团][㐀-鿿]{1,6}把[㐀-鿿]{1,5}[裂碎倒翻弯坏歪斜散断破]了|(?:又|突然|已经|刚刚)?(?:[裂散破]开|[掉滑]下来|[摔碰撞压吹扯掰打][裂碎倒翻弯坏歪斜散断破])了|被[㐀-鿿]{2,12}了|(?:|它)[㐀-鿿]{0,8}的[㐀-鿿]{1,6}(?:一直|仍然|还在|在)[㐀-鿿]{1,8}(?:着呢?|呢)|(?:|它)[㐀-鿿]{0,8}的[㐀-鿿]{1,6}(?:特别|非常|真是|挺)[㐀-鿿]{1,4}|(?:哈|啊|咦|哎)?,?我(?:差点儿?|险些)?把(?:看|认|当|听)(?:成|作|做)[㐀-鿿]{1,7}了)(?:,)?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly LiteralGuard AccountEnglish = new LiteralGuard("^(?:, )?(?:(?:(?:yesterday|earlier|last (?:night|week|time))[, ]{1,2})?(?:(?:i|we|he|she|they) (?:did|(?:was|were) (?:going|planning|asked|told|supposed) to|planned to|meant to|used to|tried to|usually|normally|often|always|saw|heard)|(?:whenever|if|every time|each time) (?:i|we|he|she|they)) [a-z' ]{0,18}[a-z' ]{1,32}(?:, (?:it|i|he|she|we|they|the) [a-z' ]{1,32})?|(?:(?:both|the two|those|these) (?:[a-z-]{1,18}s|) (?:are|were)|(?:the )?(?:'s [a-z-]{1,18})? (?:is|was|are|were)) still (?:on|in|by|under|inside|at) [a-z' -]{1,30}|(?:(?:yes|yeah|okay|ok|sure|right|all right|alright|fine), (?:but )?)?(?:the )?(?: is|'s| remains| must (?:stay|remain|be)) (?:(?:still|strictly|completely|absolutely|currently|temporarily|totally) )?(?:off[- ]limits|out of bounds|forbidden|on hold|not (?:allowed|permitted|available)))(?:, )?[.!]?$", 20, " still |always|did|each time he|each time i|each time she|each time they|each time we|every time he|every time i|every time she|every time they|every time we|forbidden|heard|if he|if i|if she|if they|if we|meant to|normally|not allowed|not available|not permitted|off limits|off-limits|often|on hold|out of bounds|planned to|saw|tried to|used to|usually|was asked to|was going to|was planning to|was supposed to|was told to|were asked to|were going to|were planning to|were supposed to|were told to|whenever he|whenever i|whenever she|whenever they|whenever we");
        static readonly Regex AccountDirective = new Regex("请|帮我|替我|麻烦|劳驾|给我|拜托|吧|呗|改成|换成|现在就|这次|还是|(?<!特)别|不要|取消|撤回|等等|先停|(?:^| )(?:please|instead|actually|now|stop|cancel|wait|never mind|you|thanks|for me)(?:$|[ .,!?])",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AccountAssent = new Regex("^(?:,)?(?:好[啊呀哇的]?|行[呀啊]?|可以|嗯[嗯哼]?|对[呀啊]?),(?:(?:正好|刚好|恰好)(?:[音声光色调]|音[色调]|声音|走时|读数|位置|方位|信号|状态|方向|重心|反应|[刻角温亮力速高]度)不[准稳顺足够亮齐匀通灵紧平][呢了]?|(?:正好|刚好|恰好)?(?:正|就)等(?:着|[这那]一[口滴点杯勺顿])呢)[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AccountPresent = new Regex("^(?:(?:i|we) (?:did|tried to|went to)  (?:it|that|one) (?:yesterday|earlier|last (?:night|week|time))[.!] (?:please  (?:the )? now|now please  (?:the )?)|(?:我|我们)(?:昨[日天晚儿夜]|前[天夜晚]|前阵子|前几天|今早|刚[刚才]|方才|当时|早先|上[次回周月]|先前|之前|早就|已经|曾经|那时)(?:过了?|了)[.!,](?:现在|这次|接下来)请你?(?:给|把|)(?:一下|吧)?)[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AccountQuotation = new Regex("[«»‹›“”‘’「」『』\\x22]",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AccountRestart = new Regex("^(?:(?:he|she|they|you) (?:said|asked|told me) to  (?:the |this |that )?[.!] (?:now please|this time please|please)  (?:the |this |that )?(?: now)?|(?:他|她|他们|她们|你)(?:说|叫我|让我|要求)(?:给|把|)[.!](?:现在|这次|接下来)(?:请你?|麻烦你?)(?:给|把|)(?:一下|吧)?)[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        Result SpeechAccount(Result shown, Utterance u, string text, TurnContext frame,
            long tick, string offered, string subject)
        {
            var s = u.Line;
            int nouns = u.Names.Count, verbs = u.Actions.Count;
            if (nouns == 2 && verbs == 2 && s.Length <= 104 && !u.Collision &&
                subject == "" && offered == "" && shown.Route == "none" &&
                (shown.Reason == "mention" || shown.Reason == "reported" || shown.Reason == "attributed_request") &&
                AccountRestart.IsMatch(s) && !AccountQuotation.IsMatch(text) && !ToneStop.IsMatch(text))
            {
                var next = RepairTarget(u.Names[1],frame);
                if (next != "") return BindEditPair(u.Actions[1].Ids.First(),next,"new_request",text,frame,tick);
            }
            if (s.Length < 4 || s.Length > 104 || nouns > 1 || verbs > 2 ||
                (nouns == 0 && offered == "") || s.IndexOf('\0') >= 0) return null;
            if (nouns == 1 && verbs == 2 && !u.Collision && subject == "" && offered == "" &&
                shown.Route == "none" && AccountPresent.IsMatch(s) && !ToneStop.IsMatch(text))
            {
                var id = RepairTarget(u.Names[0],frame);
                if (id != "") return BindEditPair(u.Actions[1].Ids.First(),id,"present_order",text,frame,tick);
            }
            // A previous object's subject is not a fresh offer. Recover an
            // explicit choice only with one whole, visible, permitted name.
            if (subject == "" && offered != "" && nouns == 1 && verbs == 0 && !u.Collision &&
                shown.Route != "preview" && (shown.Route != "cancel" || shown.Reason == "withdrawn") &&
                s.IndexOf(',') >= 0 && AccountAssent.IsMatch(s) && !ToneStop.IsMatch(text))
            {
                var id = RepairTarget(u.Names[0],frame);
                if (id != "" && frame.Items.Any(item => item.Id == id && item.Verbs.Contains(offered)))
                    return BindEditPair(offered,id,"assent_reason",text,frame,tick);
            }
            if (shown.Route != "preview" && shown.Route != "clarify") return null;
            bool report = s.IndexOf(' ') >= 0 ? AccountEnglish.IsMatch(s) :
                verbs != 0 ? AccountEvent.IsMatch(s) : AccountState.IsMatch(s);
            return report && !AccountDirective.IsMatch(s) ? Hold("speaker_report","none") : null;
        }

        static readonly Regex Pred13Split = new Regex("^(?:(?:|hey|oh|ok(?:ay)?|well|uh|um|hm+)[ ,!]{1,4}){0,2}((?:(?:the|this|that|these|those) )?(?: *[,—:…] *|\\.{2,3} ))?(?:(?:would|can|could|will) you (?:please |just )?|please |kindly )([a-z][a-z'-]{0,22}) ((?:(?:the|this|that|these|those) )?|it|them) ([a-z][a-z'-]{0,22}(?: [a-z][a-z'-]{0,22}){0,5}?)(?:,? (?:|please|for me|for us|thanks)){0,2}[.?!]?$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex Pred13Nominal = new Regex("^(?:(?:|hey|oh|ok(?:ay)?|well|uh|um|hm+)[ ,!]{1,4}){0,2}(?:please,? )?(?:(?:a|one) (?:quick |brief |gentle |light |little |good |thorough )?|some |a (?:bit|drop|touch|dab) of ) (?:(?:to|for) (?:(?:the|this|that|these|those) )?|on (?:(?:the|this|that|these|those) )?(?:'s ([a-z]{2,20}))?)(?:,? (?:|(?:please|if you can|if you (?:don't|wouldn't) mind))){0,2}[.!]?$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex Pred13Courtesy = new Regex("(?:^| )(?:please|if you can|if you (?:don't|wouldn't) mind)(?=[,.! ]|$)",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex Pred13Change = new Regex("^(?:(?:|hey|oh|ok(?:ay)?|well|uh|um|hm+)[ ,!]{1,4}){0,2}(?:please )?(?:(?:switch|change) (?:that|this|it) to|replace (?:that|this|it) with|make that) ([a-z]{2,23}ing) (it|them|its|their)(?: ([a-z][a-z'-]{0,22}(?: [a-z][a-z'-]{0,22}){0,5}?))?(?:,? (?:|please|for me|for us|thanks)){0,2}[.!]?$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex Pred13Named = new Regex("^(?=|请|麻烦|帮|给|替|把|将)(?:,? *)?(?:(?:请你?|麻烦你?|帮我|帮忙|替我|先|再){0,3}[给为替把将]?)([一-鿿]{3,14}?)(?:吧|呀|呗|啊)?[.!]?$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        static readonly Regex Pred13Counted = new Regex("^(?:,? *)?(?:(?:请你?|麻烦你?|帮我|帮忙|替我|先|再){0,3}[给为替把将]?)的?[这那]一?([一-鿿]{5,19}?)(?:吧|呀|呗|啊)?(?:, *(?:让|给)?我([听看闻尝摸瞧])\\2)?[.!]?$",
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));

        // Match a full host spelling, including its particle or complement.
        // The topicalized form has a pronoun in place of the named object.
        void Pred13Tag(Utterance u,string text)
        {
            int start,end;
            string alias,op,slot="";
            bool counted=u.Line.IndexOf('一')>=0 || u.Line.IndexOf('个')>=0;
            if (!counted)
            {
                if (u.Line.IndexOf(' ')<0) return;
                var m=Pred13Split.Match(u.Line);
                if (!m.Success || m.Groups[1].Success == m.Groups[3].Value.Contains(Item.ToString())) return;
                string head=m.Groups[2].Value, tail=m.Groups[4].Value;
                alias=head+" "+tail;
                if (!phraseIndex.ContainsKey("l"+alias)) alias=head+" it "+tail;
                string key=PhraseKey("l"+alias);
                if (key=="") return;
                op=PhraseKey("e"+key);
                start=m.Groups[2].Index;
                end=m.Groups[4].Index+tail.Length;
                slot=" "+m.Groups[3].Value;
            }
            else
            {
                var m=Pred13Named.Match(u.Line);
                if (!m.Success || Pred13Possessor(m.Groups[1].Value)) return;
                var gap=PhraseRules.HanGap.Match(m.Groups[1].Value);
                if (!gap.Success) return;
                alias=gap.Groups[1].Value+gap.Groups[3].Value;
                op=PhraseKey("q"+alias);
                if (op!=PhraseKey("c"+alias)) return;
                start=m.Groups[1].Index;
                end=start+m.Groups[1].Length;
            }
            if (op=="" || PhraseRules.Hazard.IsMatch(text) || S.ChatQuote.IsMatch(text)) return;
            var action=new Span {Position=start, Role=Verb, Alias=alias};
            action.Ids.Add(op);
            u.Actions.Add(action);
            u.Verbs.Add(op);
            u.Line=u.Line.Substring(0,start)+Verb+slot+u.Line.Substring(end);
            u.Names[0].Position=u.Line.IndexOf(Item);
        }

        bool Pred13NominalAsk(Result result, Utterance u, TurnContext frame, string offered, string subject)
        {
            if (result.Route!="preview" || u.Collision || u.Names.Count!=1 || u.Actions.Count!=1 ||
                offered!="" || subject!="" || !Pred13Courtesy.IsMatch(u.Line)) return false;
            var m=Pred13Nominal.Match(u.Line);
            if (!m.Success) return false;
            string term=u.Actions[0].Alias;
            string noun=m.Groups[1].Value;
            // A possessive may introduce another referent or person. Only
            // a complement of this same catalog predicate can be a part.
            if (noun!="" && (PhraseKey("w"+noun)!=result.Verb ||
                PhraseKey("e"+term+" "+noun)!=result.Verb)) return false;
            return term.IndexOf(' ')<0 && !PhraseRules.Hazard.IsMatch(term) &&
                PhraseKey("e"+term)==result.Verb &&
                result.TargetId==RepairTarget(u.Names[0],frame);
        }

        static bool Pred13Possessor(string body) =>
            body.IndexOf('他')>=0 || body.IndexOf('她')>=0 || body.IndexOf('它')>=0;

        Result Pred13Request(Utterance u, string text, TurnContext frame, long tick,
                             string offered, string subject)
        {
            if (!u.Collision && u.Line.Contains("ing ") && !S.ChatQuote.IsMatch(text))
            {
                var m=Pred13Change.Match(u.Line);
                if (!m.Success || PhraseRules.Hazard.IsMatch(u.Line)) return null;
                string tail=m.Groups[3].Value, pronoun=m.Groups[2].Value;
                if (tail=="" && (pronoun=="its" || pronoun=="their")) return null;
                var stem=PhraseRules.Passive.Match("mind "+m.Groups[1].Value+" "+Item+
                    (tail=="" ? "" : " "+tail));
                string verb=stem.Success ? PhraseInflect(stem) : "";
                if (verb!="" && verb!=offered)
                    return BindEditPair(verb,subject,"replaced_predicate",text,frame,tick);
            }
            return null;
        }

        // Insert a boundary before a split Han action only if exactly one cut
        // rejoins a registered verb. The original category and bearing stay
        // intact for the existing class, ranking and permission checks.
        string Pred13Boundary(string masked)
        {
            var m=Pred13Counted.Match(masked);
            if (!m.Success || PhraseRules.Hazard.IsMatch(masked)) return masked;
            string words=m.Groups[1].Value;
            if (Pred13Possessor(words)) return masked;
            int cut=-1;
            for (int i=2; i<=words.Length-3; ++i)
            {
                var gap=PhraseRules.HanGap.Match(words.Substring(i));
                if (!gap.Success || PhraseKey("q"+gap.Groups[1].Value+gap.Groups[3].Value)=="") continue;
                if (cut>=0) return masked;
                cut=m.Groups[1].Index+i;
            }
            return cut<0 ? masked : masked.Substring(0,cut)+","+words.Substring(cut-m.Groups[1].Index);
        }

        static readonly Regex ReviewRelation = new Regex("(?:(?:['’]s|s['’]) (?:[a-z-]{1,18} ){0,2}(?:[a-z-]{1,22}['’]s |(?:co-)?(?:owner|occupant|keeper|handler|user|buyer|seller|operator|passenger|driver|creator|maker|builder|designer|guard|rider|pilot|captain|carer|custodian|supervisor|manager|maintainer|author|player|wearer|partner|friend|relative|parent|child|brother|sister|companion|master|trainer|coach|assistant|client|customer|tenant|supplier|repairer|heir|fan|artist|performer|guest|visitor|person|leader|boss|agent|dealer|mechanic|mother|father|mom|dad|son|daughter|wife|husband|crew)s?(?![a-z0-9_]))|(?:the |a |an |this |that )?(?:[a-z-]{2,16} )?(?:owner|keeper|manager|buyer|user|holder|handler|guardian|sender|recipient|author|designer|maker|creator|driver|operator|person in charge) of (?:the |a |an |this |that )?|(?:the |a |an |this |that )?(?:person|one|guy|woman|man|kid|girl|boy|player|people|someone|somebody) (?:who (?:owns?|uses?|holds?|made|built|sold|bought|drives?|rides?) |(?:using|carrying|holding|wearing|driving|riding|behind|beside|next to|inside|near|in front of) )(?:the |a |an )?|(?:的)?(?:现任|当时的|原来(?:的)?|前任|原|老|新|第一任|现在的)?(?:主人|[物车货船店摊失业户]主|(?:所属|持有|所有|负责|使用|制(?:作|造)|设计|管理|保管|维护|驾驶|操作|看护|经手|拥有|代理|委托|受托|照管|照顾|收养|饲养|陪护|监护|跟随|经办|承办|维修|照料|看管)[人者]|(?:持有|所有|参与|使用|制(?:作|造)|保管|创作|设计|驾驶|骑乘|扮演|经营|拥有|负责|购买|体验|操控|操作|生产|维护|管理)者|买家|卖家|商家|主顾|顾客|客户|作者|乘客|骑手|操作者|玩家|司机|师傅|饲养员|管理员|工作人员|负责人|修理工|看守|伙伴|队友|同伴|朋友|弟弟|姐姐|哥哥|妹妹|妈妈|爸爸|家人|孩子|儿子|女儿|亲戚|爱人|搭档)|的[㐀-鿿]{1,8}的[㐀-鿿]{1,8}|(?:在|用|拿|戴|穿|骑|开|驾驶|使用|拿着|带着|戴着|穿着|骑着|开着|抱着|举着|操作|拥有|管理|保管|负责)(?:附近|旁边|边上|前面|后面|里面|上面|身边)?的(?:那|这)?(?:一?[位个名])?(?:人|家伙|孩子|玩家|朋友|乘客))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviewPersonal = new Regex("^(?:(?:hey|well|wow|look|oh|you know|by the way|anyway|),? )?(?:(?:(?:i|we) )?(?:(?:just|only) )?(?:imagined|pictured|remembered|dreamed|dreamt|thought about|was thinking about) [a-z' -]{4,56}|(?:i|we) (?:could (?:really )?go for|feel like having|could use|have been craving) (?:a |an |some )[a-z' -]{2,40}|(?:your|his|her|their|our) [a-z' -]{2,36} (?:looks?|sounds?|smells?|is|are) (?:really |so |pretty |quite )?[a-z'-]{2,15})[.!]?$|^(?:(?:哎呀|嘿|哇|哎|哇塞|对了|话说|)[,!]?){0,2}(?:(?:你|他|她|咱|我)们?[㐀-鿿]{1,26}(?:真是|真|好|挺|太|特别|非常|有点|还挺|可真|好像有点)[㐀-鿿]{1,6}|(?:我|咱)(?:刚才|刚刚|忽然|突然|好像|刚)?(?:梦见|梦到|想起|想到了|在想象|突然想吃)[㐀-鿿]{2,29})[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviewQuestion = new Regex("请|麻烦|帮|替|给我|撤|别|停|放弃|不要|不用|还是|就选|换|改|要不|选|过来|去吧|了吗|好[了啦]|就好|一下|[吗吧呗]|(?:^| )(?:please|you can|tell|can you|could you|this one|wait|stop|cancel|choose|instead|now|rather|forget|later|not|change|hold|no|never mind|that one)(?:$|[ ,.!?])",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviewRecommit = new Regex("(?:[,.;!?…—”] {0,2}(?:i(?:'m| am) (?:telling|asking) you to |(?:all )?i want you to (?:do is )?|(?:no, )?(?:on second thought, |actually, |instead, |now please ))? [a-z ]{1,30}(?: instead|after all)[.!]?|[.!?]” (?:all )?i want you to (?:do is )? (?:the |that |this )?[.!]?|[,…。.!](?:改成|那还是|这次请|现在请)(?:它|她|他|)(?:一下|吧)?[.!]?|(?:[.…]{1,4})(?:吧|就好|就行)[.!]?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviewDoubt = new Regex("^(?:[, ]{1,3})?(?:i (?:suppose|think|wonder|guess)|maybe|perhaps|not sure|probably|i(?:'m| am) not sure|what if)[ ,:]{1,4}|^(?:,?)?(?:我还没想好|我在犹豫|我在考虑|说不定|我想想|没准儿?|也许|或许|好像)[,:]?|(?:^|[.!?,;] *)(?:i (?:had|have|am having) second thoughts|(?:i|we)(?:'m|'re| am| are) (?:still )?(?:unsure|undecided|thinking)|(?:my|our|your|his|her|their) [a-z-]{2,18} (?:will|can|should|is going to) (?:do|take care of|handle) (?:that|this|it)|(?:我|咱)(?:自己|还|还在|仍在|又)?(?:犹豫(?:着)?|没想好|没决定|不确定|再想想|再考虑一下)|(?:让|还是让)(?:他|她|他们|别人)(?:自己)?来(?:做|处理)?(?:吧)?)(?: now| though| actually|呢|啊|啦|吧|了)?[ .!?,]*$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviewCite = new Regex("[«»‹›]|^(?:(?:can|would|could) you |please )?(?:repeat|echo|read|quote|say|recite)(?: that| this| it| these words| the following| after me)?(?: out loud)?[:, ]{1,4}(?:now |please | |the )|^(?:你|请|帮我|请你|给我)?(?:念|复述|照着读|读|重复|转述|跟我说)(?:一下|一遍|下|这(?:一句|句|段|行))?[,:]|(?:^|[ .,;!?])(?:(?:a|the|this|that) (?:sign|note|label|tag|warning|message|caption|card) (?:reads|says|said)|(?:could|can|did|would|should) (?:he|she|you|they|we) (?:say|ask|write|repeat|read)|(?:he|she|they|it) (?:asked|said|wrote|read|says|told me))[, :]{1,3}(?!.*[.!] (?:now |this time )?please )|(?:^|[.!?;] *)(?:end (?:of )?quote|quote|unquote|i was quoting (?:him|her|them|you)|it (?:also )?(?:says|said) (?:so )?on (?:the|this|that) [a-z-]{1,14})[ .,!?]*$|(?:原话|台词|牌子|告示|字条|纸上|屏幕|标签)(?:上|里)?(?:写着|显示|说|是)[, :]",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviewListener = new Regex("^(?:(?:小(?!心|声|幅)|老|阿)[㐀-鿿]{1,2}|[㐀-鿿]{1,3}(?:姐|哥|婶|叔|老师|队长|师傅)),(?:现在|给|帮我|麻烦|请||)|^(?!(?:please|oh|ah|aw+|wow|um|uh|hmm|hey|hello|hi|yo|well|ok|okay|alright|right|sure|yeah|yes|yep|actually|sorry|whoops|oops|wait|no|nope|nah|instead|first|then|now|so|look|listen|finally|quick|quickly|slowly|carefully|fine|alright|thanks|good|great|perfect|also|say|next|later|really|stop|hold|easy|just|closer|further|left|right|nearest|closest|farther|farthest|nearest|again|rather|correction|anyway|today|tonight|normally|gently|quietly),)[a-z][a-z'-]{1,20}, (?:the , |a (?:little|quick|small|light) |would you |could you |please | |can you )",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviewConflict = new Regex("(?:^| )'s (?:[ .,!?]|$)|^no[.!] (?:a|an|the) (?:little|quick|light|small)  ",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        static readonly Regex TemporalNarrative = new Regex("^(?:(?:,? ?)?(?:(?:(?:(?:昨[天日儿晚夜]|前[天晚夜]|前几天|前阵子|刚[刚才]|方才|先前|以前|早先|当[时年]|曾经|上[次回周月]|上个?(?:星期|月)|那时|[有那某]一?[天次回年晚]|(?:头一?|第一)[次回]|[一二两三四五几](?:年|个月|周|天)前)[㐀-鿿]{0,10}, ?(?:(?:[我咱他她]们?|我俩|大家|大伙儿?|众人|[有别旁]人|[伙同]伴|同事|队友)(?:早就|就|还|也|都|又|才|曾经|已经)?|[㐀-鿿]{1,6}(?:早就|已经)))|(?:(?:[我咱他她]们?|我俩|大家|大伙儿?|众人|[有别旁]人|[伙同]伴|同事|队友)(?:昨[天日儿晚夜]|前[天晚夜]|前几天|前阵子|刚[刚才]|方才|先前|以前|早先|当[时年]|曾经|上[次回周月]|上个?(?:星期|月)|那时|[有那某]一?[天次回年晚]|(?:头一?|第一)[次回]|[一二两三四五几](?:年|个月|周|天)前)|(?:昨[天日儿晚夜]|前[天晚夜]|前几天|前阵子|刚[刚才]|方才|先前|以前|早先|当[时年]|曾经|上[次回周月]|上个?(?:星期|月)|那时|[有那某]一?[天次回年晚]|(?:头一?|第一)[次回]|[一二两三四五几](?:年|个月|周|天)前)(?:[我咱他她]们?|我俩|大家|大伙儿?|众人|[有别旁]人|[伙同]伴|同事|队友))[㐀-鿿]{0,6})(?:(?:[给为把将对]?(?:|[他她它]们?|[这那](?:一?[个件台只份]|些))[㐀-鿿]{0,3}[了过][㐀-鿿]{0,4}|(?:过了?|了)(?:|[他她它]们?|[这那](?:一?[个件台只份]|些))[㐀-鿿]{0,5}|(?:|[他她它]们?|[这那](?:一?[个件台只份]|些))[㐀-鿿]{0,4}了)|(?:[给为把将对帮]?(?:|[他她它]们?|[这那](?:一?[个件台只份]|些))|[了过]?(?:|[他她它]们?|[这那](?:一?[个件台只份]|些)))(?:的?时候|那会儿|以后|之后|那天|时|后|了)?(?:, ?)?(?:[㐀-鿿]{0,6}(?:差一?点儿?|差些|险些|结果|弄得|居然|竟然|一下子|才发现|总会|都跟着|后来|当场)[㐀-鿿]{1,15}|[㐀-鿿]{2,12}(?:坏|断|丢|破|倒|碎|掉|歪|伤|裂)了))|是(?:[我咱他她]们?|我俩|大家|大伙儿?|众人|[有别旁]人|[伙同]伴|同事|队友)(?:昨[天日儿晚夜]|前[天晚夜]|前几天|前阵子|刚[刚才]|方才|先前|以前|早先|当[时年]|曾经|上[次回周月]|上个?(?:星期|月)|那时|[有那某]一?[天次回年晚]|(?:头一?|第一)[次回]|[一二两三四五几](?:年|个月|周|天)前)[㐀-鿿]{0,6}的|(?:(?:昨[天日儿晚夜]|前[天晚夜]|前几天|前阵子|刚[刚才]|方才|先前|以前|早先|当[时年]|曾经|上[次回周月]|上个?(?:星期|月)|那时|[有那某]一?[天次回年晚]|(?:头一?|第一)[次回]|[一二两三四五几](?:年|个月|周|天)前))?[㐀-鿿]{1,8}(?:嘱咐|告诉|吩咐|委托|叮嘱|叫|让|派)(?:我|咱)们?(?:去|来)?(?:[给为把将对帮]?(?:|[他她它]们?|[这那](?:一?[个件台只份]|些))|[了过]?(?:|[他她它]们?|[这那](?:一?[个件台只份]|些)))|(?:昨[天日儿晚夜]|前[天晚夜]|前几天|前阵子|刚[刚才]|方才|先前|以前|早先|当[时年]|曾经|上[次回周月]|上个?(?:星期|月)|那时|[有那某]一?[天次回年晚]|(?:头一?|第一)[次回]|[一二两三四五几](?:年|个月|周|天)前)[㐀-鿿]{1,8}(?:写着|上说|提到|记载)(?:要|得|应该)?(?:[给为把将对帮]?(?:|[他她它]们?|[这那](?:一?[个件台只份]|些))|[了过]?(?:|[他她它]们?|[这那](?:一?[个件台只份]|些))))(?:, ?)?|(?:, )?(?:(?:earlier(?: today)?|yesterday|last (?:night|week|month|year|time)|one (?:morning|day|evening|night)|(?:a|one|two|three|several) (?:day|week|hour|month|year)s? ago|that (?:day|night|time))[, ]{1,2}(?:i|he|she|we|they|someone|somebody|(?:my|our|the|your) [a-z-]{2,16}) (?:(?:did|had|tried to|had to|used to|almost|already) )? (?:(?:(?:the|this|that|my|your|our) )?|it|that one|this one|them)(?: (?:once|twice|again|by hand))?|(?:i|he|she|we|they|someone|somebody|(?:my|our|the|your) [a-z-]{2,16}) (?:(?:did|had|tried to|had to|used to|almost|already) )? (?:(?:(?:the|this|that|my|your|our) )?|it|that one|this one|them) (?:earlier(?: today)?|yesterday|last (?:night|week|month|year|time)|one (?:morning|day|evening|night)|(?:a|one|two|three|several) (?:day|week|hour|month|year)s? ago|that (?:day|night|time))(?: (?:after|before|during|at) [a-z -]{1,16})?|(?:(?:once|when|(?:the |that )?(?:first|last|second|only) time|(?:earlier(?: today)?|yesterday|last (?:night|week|month|year|time)|one (?:morning|day|evening|night)|(?:a|one|two|three|several) (?:day|week|hour|month|year)s? ago|that (?:day|night|time)))[,]? (?:i|he|she|we|they|someone|somebody|(?:my|our|the|your) [a-z-]{2,16})|(?:i|he|she|we|they|someone|somebody|(?:my|our|the|your) [a-z-]{2,16}) once) (?:(?:did|had|tried to|had to|used to|almost|already) )? (?:(?:(?:the|this|that|my|your|our) )?|it|that one|this one|them)(?: (?:earlier(?: today)?|yesterday|last (?:night|week|month|year|time)|one (?:morning|day|evening|night)|(?:a|one|two|three|several) (?:day|week|hour|month|year)s? ago|that (?:day|night|time)))?,?(?: and| then| and then)? (?:i|we|it|he|she|they|that|the [a-z-]{1,14}) (?:(?:almost|nearly|just|still|even|also|actually) )?(?:[a-z-]{2,16}ed|was|were|had|lost|broke|went|fell|made|ran|took|got|split|hurt|did)(?: [a-z' -]{1,25})?|(?:(?:earlier(?: today)?|yesterday|last (?:night|week|month|year|time)|one (?:morning|day|evening|night)|(?:a|one|two|three|several) (?:day|week|hour|month|year)s? ago|that (?:day|night|time))[, ]{1,2})?(?:i|he|she|we|they|someone|somebody|(?:my|our|the|your) [a-z-]{2,16}) (?:was|were) (?:asked|told|instructed|required|supposed) to  (?:(?:(?:the|this|that|my|your|our) )?|it|that one|this one|them)(?: (?:earlier(?: today)?|yesterday|last (?:night|week|month|year|time)|one (?:morning|day|evening|night)|(?:a|one|two|three|several) (?:day|week|hour|month|year)s? ago|that (?:day|night|time)))?|(?:(?:he|she|they|someone|somebody) |(?:my|our|his|her|the|your) [a-z -]{2,20} )(?:told|asked|instructed|ordered|reminded) (?:me|us|them|her|him) to  (?:(?:(?:the|this|that|my|your|our) )?|it|that one|this one|them)(?: (?:earlier(?: today)?|yesterday|last (?:night|week|month|year|time)|one (?:morning|day|evening|night)|(?:a|one|two|three|several) (?:day|week|hour|month|year)s? ago|that (?:day|night|time)))?|(?:the|that|this|my|our) [a-z -]{2,28} (?:said|says|stated|reads) to  (?:(?:(?:the|this|that|my|your|our) )?|it|that one|this one|them))(?:, )?)[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex TemporalPersonal = new Regex("^(?:, )?(?:(?:(?:that|this|the|your|my) [a-z' -]{2,22} (?:(?:fits?|suits?|matches?|flatters?|reminds?) (?:you|me|him|her|them|us)(?: [a-z -]{2,16})?|of (?:yours|mine|ours|theirs|hers) (?:is|are|was|were|looks?|feels?|sounds?) [a-z' -]{2,26}))(?:, )?[.!]?|(?:where(?:'s| is| are| did)|when (?:do|did|does|is|are)|how (?:long|far|late|old)(?:'s| is| are| did)|what time (?:is|does|do|did)|did (?:your|his|her|our|my)|(?:is|was) (?:this|that) (?:your|his|her|my|our)|how(?:'d| did| do) (?:you|he|she|they) (?:get|find|make|lose|buy|learn)|where(?:'d| did) (?:you|they|we|he|she) (?:get|find|buy|learn)|does (?:anyone|anybody) know) [a-z' -]{2,42}(?:, )?\\?)$|^(?:(?:哎|诶|哦|话说|对了|顺便问下|),? ?)?[㐀-鿿]{1,18}(?:谁|哪位|哪个人)(?:送|买|画|做|带来|留下|种|写|准备|挑|设计)的(?:啊|呀|呢)?\\?|^(?:,?)?(?:(?:那|这|你|我)[㐀-鿿]{1,10}(?:真|很|特别|挺|好|还挺)(?:适合|衬|像|配)[你我他她]们?(?:,)?[.!]?|[㐀-鿿]{1,14}(?:几点|哪儿|多远|多长时间|啥时候|什么时候|多久)[㐀-鿿]{0,10}(?:,)?\\?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex TemporalDirective = new Regex("请|帮我|替我|麻烦|劳驾|拜托|给我|吧|呗|改成|换成|说错|选错|现在|这次|这回|还是|今天就|明天|下次|不要|不必|不用|取消|撤回|撤销|别再|先停|等等|算了|要不|能不能|行不行|就行|就好|(?:^|[ ,])(?:please|instead|actually|now|this time|stop|cancel|wait|never mind|you can|can you|could you|would you|will you|for me|go ahead|after all|don't|choose|rather)(?:$|[ ,.?!])",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

static bool TemporalReport(Result shown, Utterance u, string offered)
        {
            if (shown.Route!="preview" && shown.Route!="clarify") return false;
            string s=u.Line;
            int n=u.Names.Count, v=u.Actions.Count;
            if (s.Length<4 || s.Length>112 || u.Collision || n>1 || v>1 ||
                ((n==0 || v==0) && offered=="")) return false;
            if (v==0)
            {
                if (n!=0 || shown.Route!="clarify" ||
                    (shown.Reason!="no_target" && shown.Reason!="unspecified" && shown.Reason!="pending_choice") ||
                    (s.IndexOf('?')<0 && s.IndexOf(Address)<0)) return false;
                return TemporalPersonal.IsMatch(s) && !TemporalDirective.IsMatch(s);
            }
            return TemporalNarrative.IsMatch(s) && !TemporalDirective.IsMatch(s);
        }

        static readonly Regex AmendCue = new Regex("(?:我(?:刚才|刚刚)?|刚才)?(?:说[岔反错串]|讲[反错]|弄[错混反]|搞[错混反]|记[混反错])了|(?:my (?:mistake|bad)|i (?:misspoke|got (?:it|that) wrong|mixed (?:it|that) up))|(?:先)?(?:不用|别|不必|不要|甭)|(?:please )?(?:don't|do not) |(?:(?:scratch|forget|cancel|drop|ignore|never mind) (?:it|that|the (?:last|previous) (?:one|order|request|command)))|(?:did i (?:just )?say |i (?:just )?said )|(?:(?:刚才|刚刚|之前|上|前)(?:那|一)?(?:句|条|个)(?:指令|命令|请求)?(?:算了|不用了|收回|取消|作废|撤回)|(?:撤回|取消|收回)(?:刚才|刚刚|之前|上|前)(?:那|一)?(?:句|条|个)(?:指令|命令|请求)?)|(?:先不管|先放一边|i mean|i meant)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AmendNew = new Regex("^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:(?:(?:my (?:mistake|bad)|i (?:misspoke|got (?:it|that) wrong|mixed (?:it|that) up))[,;.!…—:]{1,4} ?|(?:(?:scratch|forget|cancel|drop|ignore|never mind) (?:it|that|the (?:last|previous) (?:one|order|request|command)))(?: and |[,;.!…—:]{1,4} ?))(?:please |just |instead,? )? (?:the |that |this )?(?: instead)?|(?:(?:(?:刚才|刚刚|之前|上|前)(?:那|一)?(?:句|条|个)(?:指令|命令|请求)?(?:算了|不用了|收回|取消|作废|撤回)|(?:撤回|取消|收回)(?:刚才|刚刚|之前|上|前)(?:那|一)?(?:句|条|个)(?:指令|命令|请求)?)|(?:我(?:刚才|刚刚)?|刚才)?(?:说[岔反错串]|讲[反错]|弄[错混反]|搞[错混反]|记[混反错])了)[,;.!…—:]{1,4} ?(?:直接|还是|改成|换成|改为|先|就|只要)?(?:请你?|麻烦你?|帮我|替我|给我)?(?:(?:把|给|将)?|)(?:一下|下|就好|就行|就可以)?(?:了|吧|呗)?)(?:,? (?:|thanks|please|for me)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AmendReplace = new Regex("^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:(?:(?:please |just |instead,? )? (?:the |that |this )?[,;.!…—:]{1,4} ?(?:no|wait|actually|sorry|i mean|on second thought)[,;.!…—:]{1,4} ?(?:please )?(?:don't|do not)  it|(?:please )?(?:don't|do not)  (?:the |that |this )?)(?:, )?[,;.!…—:]{1,4} ?(?:please |just |instead,? )? it(?: (up|down|on|off|away|out|over|back))?(?: instead)?|(?:(?:直接|还是|改成|换成|改为|先|就|只要)?(?:请你?|麻烦你?|帮我|替我|给我)?(?:(?:把|给|将)?|)(?:一下|下|就好|就行|就可以)?(?:了|吧|呗)?[,;.!…—:]{1,4} ?(?:不对|啊不|等等|等一下|不不|慢着|(?:我(?:刚才|刚刚)?|刚才)?(?:说[岔反错串]|讲[反错]|弄[错混反]|搞[错混反]|记[混反错])了)[,;.!…—:]{1,4} ?(?:先)?(?:不用|别|不必|不要|甭)|(?:请)?(?:(?:先)?(?:不用|别|不必|不要|甭)(?:(?:把|给|将)?|)|(?:先)?(?:不用|别|不必|不要|甭)))了?[,;.!…—:]{1,4} ?(?:直接|还是|改成|换成|改为|先|就|只要)?(?:请你?|麻烦你?|帮我|替我|给我)?(?:(?:给|把)?它)?(?:一下|下|就好|就行|就可以)?(?:了|吧|呗)?)(?:,? (?:|thanks|please|for me)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AmendRetarget = new Regex("^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:(?:forget|skip|never mind|not) (?:the |that |this )?[,;.!…—:]{1,4} ?i mean(?:t)? (?:the |that |this )?|(?:(?:先)?(?:别管|不要|不管)了?|不是|(?:先放一边|不用了))[,;.!…—:]{1,4} ?我(?:说的|指的|选的|要的|要选的)是(?:吧)?)(?:,? (?:|thanks|please|for me)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AmendCheck = new Regex("^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:did i (?:just )?say ([a-z][a-z-]{1,17})|i (?:just )?said ([a-z][a-z-]{1,17}), didn't i)\\? (?:i mean(?:t)? (?:the |that |this )?[.!] (?:please |just |instead,? )? (?:it|that one|this one)|(?:please |just |instead,? )? (?:the |that |this )? instead)(?:,? (?:|thanks|please|for me)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AmendStem = new Regex("^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:我(?:刚才|刚刚)?|刚才)?(?:说[岔反错串]|讲[反错]|弄[错混反]|搞[错混反]|记[混反错])了[,;.!…—:]{1,4} ?(?:直接|还是|改成|换成|改为|先|就|只要)?(?:请你?|麻烦你?|帮我|替我|给我)?(?![是的那这该选挑要就给把别勿甭不停禁免莫])([一-鿿])(?:一下|下|就好|就行|就可以)?(?:了|吧|呗)?(?:,? (?:|thanks|please|for me)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AmendAspect = new Regex("^(?:好|起来|下来|上去|一下|一遍|完|掉|开|上|下|过来|过去)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AmendUnknown = new Regex("^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:my (?:mistake|bad)|i (?:misspoke|got (?:it|that) wrong|mixed (?:it|that) up))[,;.!…—:]{1,4} ?(?:please |just |instead,? )?(?!just |only |choose |select |pick )[a-z-]{2,18} (?:the|this|that) (?:,? (?:|thanks|please|for me)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AmendPolite = new Regex("^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:(?:(?:scratch|forget|cancel|drop|ignore|never mind) (?:it|that|the (?:last|previous) (?:one|order|request|command)))[,;.!…—:]{1,4} ?(?:can|could|would|will) you (?:please )? (?:the |that |this )? instead\\?|(?:先)?(?:别|不要|不用)[,;.!…—:]{1,4} ?给我(?:一下|下)?(?:有没有|是否有)[㐀-鿿]{1,8}[.!]?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex AmendDoubt = new Regex("^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:我(?:刚才|刚刚)?|刚才)?(?:说[岔反错串]|讲[反错]|弄[错混反]|搞[错混反]|记[混反错])了[,;.!…—:]{1,4} ?(?:[^.!?]{0,42}(?:吗|么|好不好|对不对|行不行|是不是|可以不)[.?]?|(?:也许|或许|可能|说不定|大概|我在想|我打算|我想过)[^.!?]{1,40}[.!]?)$|^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:my (?:mistake|bad)|i (?:misspoke|got (?:it|that) wrong|mixed (?:it|that) up))[,;.!…—:]{1,4} ?(?:maybe|perhaps|i might|i could|i should|i plan to) |^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:(?:my (?:mistake|bad)|i (?:misspoke|got (?:it|that) wrong|mixed (?:it|that) up))[,;.!…—:]{1,4} ?|did i (?:just )?say |i (?:just )?said |(?:(?:scratch|forget|cancel|drop|ignore|never mind) (?:it|that|the (?:last|previous) (?:one|order|request|command)))(?: and |[,;.!…—:]{1,4} ?)).{1,84}\\?$|^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:(?:please |just |instead,? )? (?:the |that |this )?[,;.!…—:]{1,4} ?(?:no|wait|actually|sorry|i mean|on second thought)[,;.!…—:]{1,4} ?(?:please )?(?:don't|do not)  it|(?:please )?(?:don't|do not)  (?:the |that |this )?)(?:, )?[,;.!…—:]{1,4} ?(?:please |just |instead,? )? (?:it.{0,30}\\?$|(?:her|him|us|them|you|me|those|these)(?:[ .,!?]|$))|^(?:(?:|哎呀?|哦|诶|欸|啊|sorry|hey|oops)[,!.] ?){0,2}(?:(?:直接|还是|改成|换成|改为|先|就|只要)?(?:请你?|麻烦你?|帮我|替我|给我)?(?:(?:把|给|将)?|)(?:一下|下|就好|就行|就可以)?(?:了|吧|呗)?[,;.!…—:]{1,4} ?(?:不对|啊不|等等|等一下|不不|慢着|(?:我(?:刚才|刚刚)?|刚才)?(?:说[岔反错串]|讲[反错]|弄[错混反]|搞[错混反]|记[混反错])了)[,;.!…—:]{1,4} ?(?:先)?(?:不用|别|不必|不要|甭)|(?:请)?(?:(?:先)?(?:不用|别|不必|不要|甭)(?:(?:把|给|将)?|)|(?:先)?(?:不用|别|不必|不要|甭)))了?[,;.!…—:]{1,4} ?(?:直接|还是|改成|换成|改为|先|就|只要)?(?:请你?|麻烦你?|帮我|替我|给我)?(?:[给把]?(?:[他她你我]们?|它们)|.{0,16}.{0,8}\\?$)|^(?!(?:sorry|hey|oops|please|actually|wait|ok|okay|no|now),)[a-z][a-z'-]{1,18}, (?:please )?(?:don't|do not)  (?:the |that |this )?[,;.!…—:]{1,4} ?|^(?:please )?(?:repeat|quote|recite|read)(?: after me)?[:,] (?:please )?(?:don't|do not|scratch|cancel) |^(?:阿|小|老)[一-鿿]{1,2},(?:先)?(?:不用|别|不必|不要|甭)(?:(?:把|给|将)?|)[,;.!…—:]{1,4} ?|(?:先)?(?:不用|别|不必|不要|甭)(?:|给|把)?(?:或|或者|还是|和)[,;.!…—:]{1,4} ?(?:给|把)?它|(?:please )?(?:don't|do not)  (?:the |that |this )? (?:or|and) (?:the |that |this )?[,;.!…—:]{1,4} ?(?:please |just |instead,? )? it",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

// Verb fragments are evidence only for an existing live offer. Count
        // distinct result forms, never a shared prefix or a permission filter.
        bool AmendEcho(string stem,string offered)
        {
            string suffix="";
            bool varied=false;
            foreach (var row in vocabulary)
            {
                if (row.role!=Verb || !row.alias.StartsWith(stem,StringComparison.Ordinal)) continue;
                string tail=row.alias.Substring(stem.Length);
                if (!AmendAspect.IsMatch(tail)) continue;
                if (row.key!=offered) return false;
                if (suffix!="" && suffix!=tail) varied=true;
                suffix=tail;
            }
            return varied;
        }

        bool AmendParticle(string alias,string particle,string op)
        {
            string joined=alias+" "+particle, split=alias+" it "+particle;
            bool found=false;
            foreach (var row in vocabulary)
            {
                if (row.role!=Verb || (row.alias!=joined && row.alias!=split)) continue;
                if (row.key!=op) return false;
                if (row.alias==joined) found=true;
            }
            return found;
        }

        static bool AmendContrast(string word,string name,string id,TurnContext frame)
        {
            int cut=name.IndexOf(' ');
            if (cut<=0) return false;
            string other=word+name.Substring(cut);
            return other!=name && frame.Items.Any(item=>item.Id!=id && item.LiteralNames.Contains(other));
        }

        Result AmendTurn(Result shown,Utterance u,string text,TurnContext frame,long tick,string offered,string subject)
        {
            string s=u.Line;
            bool proposed=shown.Route=="preview";
            if (!proposed && shown.Route!="none" && shown.Route!="cancel" ||
                text.Length>160 || s.IndexOf('\0')>=0 || shown.Reason=="timeout" ||
                shown.Reason=="quoted_turn" || shown.Reason=="continuation" || shown.Reason=="invalid" ||
                S.ChatQuote.IsMatch(text) || AccountQuotation.IsMatch(text)) return null;
            if (proposed && AmendDoubt.IsMatch(s))
                return !u.Collision && AmendPolite.IsMatch(s) ? null : Hold("uncertain_revision");
            int n=u.Names.Count, v=u.Actions.Count;
            if (n>2 || v>3 || u.Collision) return null;
            var named=u.Names[n-1];
            string op="", action="";
            if (n==1 && v==1)
            {
                var check=AmendCheck.Match(s);
                if (check.Success)
                {
                    string word=check.Groups[1].Value+check.Groups[2].Value;
                    if (offered=="" || !u.Actions[0].Ids.Contains(offered) || ToneStop.IsMatch(word) ||
                        !AmendContrast(word,named.Alias,named.Ids.First(),frame)) return null;
                }
                else if (!AmendNew.IsMatch(s)) return null;
                op=u.Actions[0].Ids.First();
                action=u.Actions[0].Alias;
            }
            else if (n==1 && v>=2)
            {
                var change=AmendReplace.Match(s);
                if (!change.Success) return null;
                var replacement=u.Actions[v-1];
                op=replacement.Ids.First();
                if (u.Actions[0].Ids.Contains(op) || (v==3 && !u.Actions[1].Ids.SetEquals(u.Actions[0].Ids)))
                    return proposed ? Hold("conflicting_revision") : null;
                action=replacement.Alias;
                string particle=change.Groups[1].Value;
                if (particle!="")
                {
                    if (!AmendParticle(action,particle,op)) return proposed ? Hold("ambiguous_predicate") : null;
                    action+=" "+particle;
                }
            }
            else if (n==2 && v==0 && offered!="" && AmendRetarget.IsMatch(s))
            {
                string old=RepairTarget(u.Names[0],frame);
                if (old=="" || named.Ids.Contains(old)) return proposed ? Hold("conflicting_revision") : null;
                op=offered;
            }
            else if (n==1 && v==0)
            {
                if (proposed && AmendUnknown.IsMatch(s)) return Hold("unknown_revision");
                var echo=AmendStem.Match(s);
                if (!echo.Success) return null;
                if (offered=="" || subject=="" || named.Ids.Contains(subject) ||
                    !AmendEcho(echo.Groups[1].Value,offered))
                    return proposed || (offered!="" && subject!="" && shown.Route!="cancel") ?
                        Hold("ambiguous_predicate") : null;
                op=offered;
            }
            else return null;

            string id=RepairTarget(named,frame);
            if (id=="" || !HasVerb(op) || (offered!="" && !HasVerb(offered)) ||
                glossary.Missing(text,frame) || !frame.Items.Any(i=>i.Id==id && i.Verbs.Contains(op)))
                return proposed ? Hold("unavailable_revision") : null;
            if (proposed) return shown.Verb==op && shown.TargetId==id ? null : Hold("disputed_revision");

            // A single complete imperative or an answer to a still valid offer.
            // Re-run all intent and target guards. No term can be supplied by the
            // rejected action, a quote, a prior confirmation, or a hidden name.
            string clause=named.Alias;
            if (action!="") clause=action+(action[0]>='a' && action[0]<='z' ? " the " : "")+clause;
            if (clause.Length>=text.Length || ToneStop.IsMatch(clause)) return null;
            var fresh=Ask(clause,frame,tick,action=="" ? op : "");
            if (fresh.Route=="preview" && fresh.Verb==op && fresh.TargetId==id) return fresh;
            return Hold("unconfirmed_revision",shown.Route);
        }

        static readonly Regex DirectExtent = new Regex("^(?:(?:,?)?(?:(?:请你?|帮我|替我|麻烦你?)(?:把|给|将|对)?最[左右](?:边|侧|头|端)|(?:帮我|请你?|替我|麻烦你?)?(?:给|把|对)(?:离|距|距离)(?<joint>我们俩|我俩|咱俩|咱们俩|你和我|我和你|我们两个)(?:都)?最[远近])的?(?:[这那]一?|一)[个只件张条本位块座面袋枚颗盏把台辆支朵棵箱艘幅罐架卷扇片对套根瓶杯头匹份路尊排串组株双盆栋道批列格段束](?:一下|吧|下)?[.!]?)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        static readonly Regex ResponsePossibility = new Regex("(?:(?:要是|如果|只要|假如)(?:现在|还|时间还)?来得及|来得及(?:的话|就|再|才))|(?:要是|如果|只要|假如)?(?:你|您)?(?:能|可以)?(?:拿得着|拿得到|够得着|够得到|碰得到|摸得着|看得见|找得到|到得了|赶得上|能到达|能靠近)(?:它|)?(?:的话|时|就|再|才|,)|(?:^|[ ,])(?:if|provided|provided that|as long as) (?:you |we )?(?:can |could |are able to )?(?:reach|find|see|carry|move|access|afford|touch|lift|locate)(?: |$)",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponsePlural = new Regex("^(?:(?:(?:can|will|would|could) you |please )?(?:just )? (?:them|both|all of them|those|these|those two|these two)(?: (?:instead|for me|please))?[.?!]?|(?:帮我|给我|麻烦|你能|请你?|把)?(?:(?:一下)?它们|它们(?:都|一起)?(?:一下)?)(?:吧|吗|么)?[.?!]?)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponseMention = new Regex("^(?:(?:(?:我|他|她|那人|你|我刚刚|刚才我)?(?:只是|不过|就是|就|才)?(?:提|提到|说到|提及|聊起|谈起|提起|说起|聊到)(?:了|过|了一下|了下|过了)?(?:那边的|这里的|旁边的|那个|那件|那只|那本|这边的)?(?:而已|罢了)?|(?:i|we|he|she|they) (?:only |just )?(?:mentioned|talked about|referred to|brought up) (?:the |that |this )?(?: over there| over here)?)[.!]?)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponseWait = new Regex("[,!;.…] ?(?:(?:请|你|麻烦你?|先|再|请先|你先)?(?:等我|等一下我|等我一下|等一等我|等等我|等我过来|等我到了|等我回来|等我说|等我确认|等我的信号|等等看|稍等|稍等一下|等我喊开始|等下再说|先缓缓|先缓一缓)(?:吧|哦|啊|哈|再说)?|(?:please )?(?:wait for (?:me|my (?:word|signal|go-ahead))|hold (?:it )?until i (?:say so|confirm|return)|hang on a moment))(?:,? )?[.!]?$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponseOffer = new Regex("^(?:(?:(?:|hey|okay|please|好|嗯|麻烦|行)[,!.] ?)?(?:(?:(?:the|that|this) )? (?:over (?:there|here)|right (?:there|here)|there|here)(?:,? (?:please|thanks))?|(?:that|this|the)  (?:needs|could use) one, (?:please|thanks|thank you)|(?:就|给我|要|选)?(?:那边的|这边的|那头的|这头的|就是)(?:那个|这个)?(?:吧|好了|就好|就行)?|(?:也)?(?:需要|来)一(?:个|下|份|回|次),?谢谢)(?:,? (?:thanks|please||thank you)|,?(?:谢谢|麻烦了|))?[.!]?$)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponseCourtesy = new Regex("^(?:(?:(?:|hey|okay|please|好|嗯|麻烦|行)[,!.] ?)?(?:(?:if you can|if you don't mind|when you can|when you have (?:a moment|a second)|if possible), (?:please )? (?:the |that |this )?|(?:please )? (?:the |that |this )?, (?:if you can|if you don't mind|when you can|when you have (?:a moment|a second)|if possible)|(?:方便的话|如果方便|有空的话|有空时|能腾出手的话),?(?:帮我|麻烦|请你?|替我|给我)?(?:先|赶快|赶紧|尽快)?(?:(?:把|给|将)?|)(?:一下|下|吧|好)?)(?:,? (?:thanks|please||thank you)|,?(?:谢谢|麻烦了|))?[.!]?$)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponseHurry = new Regex("^(?:(?:(?:|hey|okay|please|好|嗯|麻烦|行)[,!.] ?)?(?:(?:帮我|麻烦|请你?|替我|给我)?(?:先|赶快|赶紧|尽快)?(?:(?:把|给|将)?|)(?:一下|下|吧|好)?[,!.] ?(?:别|不要|甭|可别)(?:让|叫)(?:下一?(?:拨|批|位|组|队)(?:人|客人|顾客|同学|选手)?|其他人|别人|大家|大伙儿?|队友|客人|同伴|他们|她们|人家|后面的人)(?:在这儿?|再|等得|继续|一直|还在)?(?:等(?:着|太久|急了?|下去)?|干等(?:着)?|久等)(?:了|啦|啊|哦)?|(?:please )? (?:the |that |this )?[,!.] (?:don't|do not) (?:keep|leave) (?:the (?:others|guests|next (?:group|person))|them|everyone) waiting)(?:,? (?:thanks|please||thank you)|,?(?:谢谢|麻烦了|))?[.!]?$)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponseRepeat = new Regex("^(?:(?:(?:|hey|okay|please|好|嗯|麻烦|行)[,!.] ?)?(?:(?:can|could|would|will) you (?:please )? (?:it|that one)(?: for me)?|(?:你|您)?(?:能|能不能|可以|可不可以)(?:帮我|替我|给我)?(?:一下|下)?它(?:一下|下)?(?:吗|么|不))\\?)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponseAsk = new Regex("^(?:(?:(?:|hey|okay|please|好|嗯|麻烦|行)[,!.] ?)?(?:which (?:one|of (?:them|these|those))|(?:哪|是[指说]哪|你说哪)(?:一?个|一?件|一?只|一?把)(?:啊|呢|呀)?)\\?)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponseMistake = new Regex("^(?:(?:wrong (?:one|channel|item|object|side)|i got (?:that|it) wrong|my mistake), i mean(?:t)? (?:the |that |this )?(?:[.!] [a-z]{2,12} (?:the |that |this )? (?:up|down|off|on|back))?[.!]?)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ResponseAside = new Regex("^(?:(?:[㐀-鿿]{1,3}, ?)?(?:这|那|外面的?)?(?:风|沙子?|雨|阳光|光线|灯光|烟|灰尘)(?:大得|亮得|强得|吹得|呛得|刮得|刺得|晃得|下得)(?:我|人|大家|咱们)?(?:眼睛?|嗓子|嘴巴|头)?(?:都|快|根本)?(?:睁不开|看不清|说不出话|抬不起来|张不开|喘不过气)(?:了|啦)?[.!]?)$",RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        Result ResponseContext(Result shown, Utterance u, string text, TurnContext frame, long tick,
                               string offered, string subject)
        {
            int n=u.Names.Count, v=u.Actions.Count;
            string s=u.Line;
            if (text.Length>160 || s.IndexOf('\0')>=0 || n>2 || v>1 ||
                text.Any(c=>c>=0xe000 && c<=0xe1ff)) return null;
            if (shown.Route=="preview")
            {
                if (ResponseWait.IsMatch(s)) return Hold("awaiting_speaker","cancel");
                if (ResponsePossibility.IsMatch(s)) return Hold("condition_unverified");
                if (n==0 && v==1 && ResponsePlural.IsMatch(s)) return Hold("multiple_targets");
                if (n==1 && v==0 && ResponseMention.IsMatch(s)) return Hold("mentioned_only","none");
                return null;
            }
            if (shown.Route=="cancel")
            {
                if (shown.Reason=="clause_stop" && !ToneStop.IsMatch(text) && n==0 &&
                    (v==0 ? ResponseAside.IsMatch(s) :
                        TemporalNarrative.IsMatch(s) && !TemporalDirective.IsMatch(s)))
                    return Hold("observation","none");
                if (shown.Reason=="retracted_instruction" && n==2 && v==0 && u.Collision &&
                    offered!="" && subject!="" && !ToneStop.IsMatch(text) &&
                    u.Names[0].Ids.SetEquals(u.Names[1].Ids) && ResponseMistake.IsMatch(s))
                    return Hold("which_object");
                // A request to avoid keeping a third party waiting has no
                // second verb from the host and no revocation of the first.
                if (n!=1 || v!=1 || (shown.Reason!="withdrawal_evidence" && shown.Reason!="withdrawn") ||
                    !(ResponseHurry.IsMatch(s) || ResponseCourtesy.IsMatch(s))) return null;
            }
            else if (shown.Reason!="conversation" && shown.Reason!="question" && shown.Reason!="clause_report" && shown.Reason!="description" &&
                shown.Reason!="question_scope" && shown.Reason!="outside_scope" &&
                shown.Reason!="scope_not_verified" && shown.Reason!="statement" &&
                shown.Reason!="no_target" && shown.Reason!="no_action" &&
                shown.Reason!="unspecified" && shown.Reason!="reported_context") return null;

            if (u.Collision || n>1 || offered!="" && !HasVerb(offered) ||
                S.ChatQuote.IsMatch(text) || AccountQuotation.IsMatch(text)) return null;
            if (v==0)
            {
                if (offered=="") return null;
                if (n==0 && ResponseAsk.IsMatch(s)) return Hold("which_object");
                if (n!=1 || subject!="" || !ResponseOffer.IsMatch(s) ||
                    ToneStop.IsMatch(text)) return null;
                return BindEditPair(offered,RepairTarget(u.Names[0],frame),"active_offer",text,frame,tick);
            }
            var action=u.Actions[0];
            if (action.Ids.Count!=1 || SpatialInflected.IsMatch(action.Alias) ||
                ToneStop.IsMatch(action.Alias)) return null;
            string op=action.Ids.First();
            if (!HasVerb(op) || offered!="" && offered!=op) return null;
            if (n==0)
            {
                if (subject=="" || offered!=op || !ResponseRepeat.IsMatch(s)) return null;
                return BindEditPair(op,subject,"repeated_request",text,frame,tick);
            }
            if (!ResponseCourtesy.IsMatch(s) && !ResponseHurry.IsMatch(s)) return null;
            if (ToneStop.IsMatch(u.Names[0].Alias)) return null;
            return BindEditPair(op,RepairTarget(u.Names[0],frame),"courteous_request",text,frame,tick);
        }


        static readonly Regex SlotService = new Regex("^(?:(?:[a-z]+|)[,!] ){0,2}(?:can|could|may|should|might) i (?:get|hear|have|listen|ask|just) ",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotAllStop = new Regex("(?:^|[,;!.…] ?)(?:(?:算了|不对|等等|还是|先)[,;! ]?|(?:no|actually|wait|forget it)[,!] ){0,2}(?:(?:两[个件只头块台枚位张条组本种把根份项边者]|俩|它们|他们|她们|所有的|这俩|那俩|这两个|那两个|全部?|统统)(?:先)?都?(?:先)?(?:别再?|不要|不许|不用|不必|停止)(?:给我|再)?(?:|动|弄|做|管|碰|操作|处理)(?:它们|他俩|了)?|leave (?:them both|both of (?:those|these|them)|them all|all of them) alone|(?:do not|don't|never) (?:|touch|do|move|use|change) (?:either(?: of (?:them|those|these))?|any of them|them(?: at all)?))(?:,? (?:thanks|please|)|,?(?:|谢谢))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotPersonal = new Regex("^(?:(?:|hey|okay|so|well)[,!] ){0,2}(?:(?:can|could|may|should|might) i (?!get |hear |have |listen |ask |just )(?:|[a-z]{2,20}) (?:a |the |my |that |this )?(?:[a-z]{1,20} (?:of |for )?){0,3}\\??$|you(?:'d| would) (?:|[a-z]{2,18}) with |(?:after|once|when|if|tomorrow|later|tonight|before|as soon as) (?!all\\b)(?:[a-z']{1,14},? ){1,5}(?:please|(?:can|could|would|will) you) )",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotOver = new Regex("(?:[.,;!?] (?:(?:actually|well|sorry|wait),? )?(?:on second thoughts?|then again|thinking it over|come to think of it|(?:it|she|he|they|that|this)(?:'s| is| are|'re) (?:already (?:done|finished|ready|taken|gone)|(?:not )?(?:mine|hers|his|theirs|ours|yours)))| for (?:my|the|his|her|their|your) (?:other|previous|earlier|first) (?:order|request|command|instruction|assignment|task))[!.?… ]{0,8}$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotEnquiry = new Regex("^(?:(?:|好啊?|嗯|来|哎|哦|麻烦了?)[,!.]?){0,2}(?:(?:我(?:就|只是)?问(?:一句|一下|问)?[,;]?)(?:[一-鿿]{0,8})[一-鿿]{1,16}(?:吗|嘛|呢|么)[?!.]?|我(?:有点|比较|最|特别|更|挺|真)?(?:担心|在意|关心|挂念|想念)[.?!]?)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotUnsafe = new Regex("别|不要|先不|不想|打住|忘掉|够了|取消|撤回|暂停|改成|算了|等会|以后|下次|稍后|回头|记得|应该|要不要|请问|是谁|咋办|说说|告诉|乱动|帮我|收费|收钱",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotState = new Regex("(?<![a-z])(?:good|great|fine|ready|perfect|works?|working|normal|okay|ok|hot|better|done|sorted|new|fixed|mine|yours|hers|his|theirs|ours|else|later|safe|best|lovely|happy|nice|clear|perfectly|completed?|nearly|enough|unused|dry|wet|free|available|gone|home|finished|broken up|dead|closed)(?![a-z])",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotTrouble = new Regex("(?<![a-z])(?:falling|falling apart|coming apart|stuck|jammed|broken|cracked|damaged|giving (?:me|us) trouble|wearing out|falling off|limping|worn out|losing|[a-z]{3,12}ing (?:again|a lot|all day))(?![a-z])",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotCaution = new Regex("(?<![a-z])(?:after|again|alone|as soon|unless|until|except|if|only|but|or|and|wait|when|later|instead|rather|over there|next|before|not|leave|cancel|stop|hold|wrong|other|different|sorry|never|no|forget|without|bad idea|don|needn't|n't|joking|joke|kidding|kidded|kid|actually|maybe|perhaps|might|did|meant|ought|would|told|asked|asking|used|heard|said|says?|supposed|about|wants?|left|right|refuse|refused|late|early|by (?:myself|itself)|off limits|mine|already|should|must)(?![a-z])",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotResult = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:(?:(?:(?:do you )?(?:think|reckon) )?you (?:can|could)|(?:can|could|would|will) you|mind|would you mind|i need you to|we need you to|i'd like you to|let's|(?:it'?s )?time to|please|just) )?(?:(?:just|quickly|please) )?([a-z]{2,20}|) (?:(?:the|this|that|my|our|your) )? (?:back )?([a-z]{2,20})(?: (?:now|for me|for us|again))?(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotTransfer = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:(?:(?:(?:do you )?(?:think|reckon) )?you (?:can|could)|(?:can|could|would|will) you|mind|would you mind|i need you to|we need you to|i'd like you to|let's|(?:it'?s )?time to|please|just) )?(?:(?:just|quickly|please) )?(give|offer|bring|hand|show|serve|send|make|get|put|add|pop|set|place|fit|attach|) (?:(?:the|this|that|my|our|your) )? (?:(?:a|the|some|one|its|another|an) )?(?:(?:quick|little|small|gentle|good|short|single|thorough|fresh|proper|nice|new|last) )?((?:(?:on|in|into|to|with|out of) (?:(?:a|the|some|one|its|another|an) )?(?:(?:quick|little|small|gentle|good|short|single|thorough|fresh|proper|nice|new|last) )?)?(?:[a-z]{2,20}|))(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotNominal = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:(?:(?:(?:do you )?(?:think|reckon) )?you (?:can|could)|(?:can|could|would|will) you|mind|would you mind|i need you to|we need you to|i'd like you to|let's|(?:it'?s )?time to|please|just) )?(?:(?:just|quickly|please) )?(take|get|snap|make|do|give|put|fit|attach|add|) (?:(?:a|the|some|one|its|another|an) )?(?:(?:quick|little|small|gentle|good|short|single|thorough|fresh|proper|nice|new|last) )?([a-z]{2,20}|) (?:of|on|for|to|onto|at) (?:(?:the|this|that|my|our|your) )?(?: for (?:me|us|my|his|her|our|their)(?: [a-z]+){0,2}| before (?:it|he|she|they) [a-z]{3,15})?(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotQuantity = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:a (?:bit|little|spot|touch|dash|drop|pinch|layer|splash|couple) of|some|a little|a few|more) ([a-z]{2,20}) (?:for|on|in|to) (?:(?:the|this|that|my|our|your) )?,? (?:please|thanks|if you can)(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotDesire = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:i|we)(?:'d (?:love|like)| want| need| would (?:like|love)| could use) (?:(?:a|the|some|one|its|another|an) )?(?:(?:quick|little|small|gentle|good|short|single|thorough|fresh|proper|nice|new|last) )?([a-z]{2,20}|) (?:of|on|for|at) (?:(?:the|this|that|my|our|your) )?[.!] (?:can|could|would|will) you ([a-z]{2,20}|) (?:me |us )?(?:one|it|that)(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotMind = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:would you mind|mind|do you mind) (?:just )?([a-z]{2,21})ing (?:(?:the|this|that|my|our|your) )?(?:(?:[?.!] )((?:it|he|she|they|that|this)(?:'s| is| are|'re| has| have| needs?| looks?| feels?| sounds?| keeps?)(?: [a-z]{1,20}){1,9}))?(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotConfirm = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:(?:the|this|that|my|our|your) )? (?:could use|needs?|wants?|can use) (?:(?:a|the|some|one|its|another|an) )?(?:(?:quick|little|small|gentle|good|short|single|thorough|fresh|proper|nice|new|last) )?[.!] (?:mind doing|can you do|will you do|could you do|would you do|please do) (?:it|that|the honors)(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotPronoun = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:(?:the|this|that|my|our|your) )? (?:gets?|needs?|wants?|deserves?|could use|is out of)(?: [a-z]{1,16}){1,8}[.!] (?:please |can you |could you )? (?:her|him|it|them)(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotOfferFirst = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:(?:i|we)(?:'d| would)|you can|let's|please|can you|could you) (start|begin|go|lead|) with (?:(?:the|this|that|my|our|your) )?(?:[.!] ((?:it|he|she|they|that|this)(?:'s| is| are|'re| has| have| needs?| looks?| feels?| sounds?| keeps?)(?: [a-z]{1,20}){1,9}))?(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotOfferNoun = new Regex("^(?:(?:|hey|okay|oh|well|and|please)[,!]? ){0,2}(?:(?:all of |all |both of )?(?:(?:the|this|that|my|our|your) )?,? (?:if you(?:'ve| have) got time|when you (?:get|have) (?:a (?:moment|second|chance)|time)|if you (?:can|have time|don't mind))|(?:(?:my|our|the|this|that) )[.!] ((?:it|he|she|they|that|this)(?:'s| is| are|'re| has| have| needs?| looks?| feels?| sounds?| keeps?)(?: [a-z]{1,20}){1,9}))(?:,? (?:please|thanks|thank you|for me|for us|)){0,2}[?!.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotRegister = new Regex("^(?:(?:|好啊?|嗯|来|哎|哦|麻烦了?)[,!.]?){0,2}(?:(?:帮我|替我|给我|麻烦你?|请你?|先|赶紧|就|你|我想请你|请帮忙)){0,3}(?:(?:给|把|帮|替|为|将)?(?:(?:帮我|替我|给我|麻烦你?|请你?|先|赶紧|就|你|我想请你|请帮忙)){0,3}|)[,!;.](?:可)?别(?:再|又|给|把它|让它|让他|让她)?([一-鿿]{1,3})(坏|破|裂|掉|皱|碎|散|没|光|死|着|糊|干|湿|脏|丢|凉|冷|晕|急|疼|跑)了(?:吧|好吗|行吗|可以吗|啦|呀|啊|嘛)?(?:[, ]?(?:谢谢你?|拜托了?|麻烦了?|))?[!?.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotNegate = new Regex("不|别|再|撤|算|停|等|先|说|忘|取消|错|缓|急着|暂|下次|稍|打算|想|打住|动手|乱|真|当|开玩笑|做|干|按|去|要",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotIndirect = new Regex("^(?:(?:|好啊?|嗯|来|哎|哦|麻烦了?)[,!.]?){0,2}(?:(?:帮我|替我|给我|麻烦你?|请你?|先|赶紧|就|你|我想请你|请帮忙)){0,3}(?:去|去帮我|帮我去|请去)(?:下|一下)?(?:有没(?:有)?|是不是|是否|哪[里儿])((?:哪[里儿]|什么|啥|出|又|再|还|已经|都)?[一-鿿]{1,9})(?:吧|好吗|行吗|可以吗|啦|呀|啊|嘛)?(?:[, ]?(?:谢谢你?|拜托了?|麻烦了?|))?[!?.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotVerify = new Regex("^(?:看|查|检|瞧|确认|问|留意|调查|观察|打听|探|验|打量|找|听)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotNeed = new Regex("^(?:(?:|好啊?|嗯|来|哎|哦|麻烦了?)[,!.]?){0,2}(?:(?:帮我|替我|给我|麻烦你?|请你?|先|赶紧|就|你|我想请你|请帮忙)){0,3}(?:也|现在|可)?(?:该|应该|得|需要)([一-鿿]{2,5}|)了(?:[.!])?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotTopic = new Regex("^(?:(?:|好啊?|嗯|来|哎|哦|麻烦了?)[,!.]?){0,2}(?:(?:我|咱们)(?:还)?(?:有点|比较|最|更|特别|挺)?(?:在意|担心|关心)|(?:先说下?|说到|至于))[,;.](?:(?:帮我|替我|给我|麻烦你?|请你?|先|赶紧|就|你|我想请你|请帮忙)){0,3}([一-鿿]{1,3}?)(?:一下)?[它他她](?:吧|好吗|行吗|可以吗|啦|呀|啊|嘛)?(?:[, ]?(?:谢谢你?|拜托了?|麻烦了?|))?[!?.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotCount = new Regex("^(?:(?:|好啊?|嗯|来|哎|哦|麻烦了?)[,!.]?){0,2}(?:我|我们|给我|帮我)(?:想要|要|需要|想来|来|弄|留)(一?[把支块张条套双只台颗本片根位处杯层串道朵圈面滴点些碗撮斤勺壶口袋瓶卷])的(?:吧|好吗|行吗|可以吗|啦|呀|啊|嘛)?(?:[, ]?(?:谢谢你?|拜托了?|麻烦了?|))?[!?.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SlotIntersect = new Regex("^(?:(?:|好啊?|嗯|来|哎|哦|麻烦了?)[,!.]?){0,2}(?:(?:帮我|替我|给我|麻烦你?|请你?|先|赶紧|就|你|我想请你|请帮忙)){0,3}(?:那|这)(?:[一两]?[个枚份件把支块张条套双只台颗本片根位处杯层串道朵圈面滴点些碗撮斤勺壶口袋瓶卷])(?:吧|好吗|行吗|可以吗|啦|呀|啊|嘛)?(?:[, ]?(?:谢谢你?|拜托了?|麻烦了?|))?[!?.]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        static readonly Regex[] SlotEn = { SlotResult, SlotTransfer, SlotNominal, SlotQuantity, SlotDesire, SlotMind, SlotConfirm, SlotPronoun, SlotOfferFirst, SlotOfferNoun };
        static readonly Regex[] SlotZh = { SlotRegister, SlotIndirect, SlotNeed, SlotTopic, SlotCount, SlotIntersect };
        static readonly string[] SlotEnNames = { "result", "transfer", "nominal", "quantity", "desire", "mind", "confirm", "pronoun", "offerfirst", "offernoun" };
        static readonly string[] SlotZhNames = { "register", "indirect", "need", "topic", "count", "intersect" };

        // Fragments can only corroborate a verb that the host already offered.
        // Count its owner across all registered verbs, not just allowed targets.
        bool SlotOffered(string offered, string part, string mode)
        {
            bool found=false;
            foreach (var row in vocabulary)
            {
                if (row.role!=Verb) continue;
                bool hit=mode=="need" ? row.alias.EndsWith(part,StringComparison.Ordinal) :
                    mode=="topic" ? row.alias.StartsWith(part,StringComparison.Ordinal) :
                    row.alias.IndexOf(part,StringComparison.Ordinal)>=0;
                if (!hit) continue;
                if (row.key!=offered) return false;
                found=true;
            }
            return found;
        }

        string SlotStem(string stem)
        {
            var ids=new HashSet<string>(StringComparer.Ordinal);
            PhraseVote(ids,"e"+stem);
            PhraseVote(ids,"e"+stem+"e");
            if (stem[stem.Length-1]==stem[stem.Length-2])
                PhraseVote(ids,"e"+stem.Substring(0,stem.Length-1));
            return ids.Count==1 ? ids.First() : "";
        }

        string SlotResolve(string mode, Match m, string action, string offered, string line)
        {
            string a=m.Groups[1].Value, b=m.Groups[2].Value;
            string marker=Verb.ToString();
            if (a==marker || b==marker)
            {
                if (action=="" || action.IndexOf(' ')>=0) return "";
                if (a==marker) a=action;
                if (b==marker) b=action;
            }
            switch (mode)
            {
                case "mind":
                    return SlotCaution.IsMatch(b) ? "" : SlotStem(a);
                case "desire":
                    return PhraseKey("e"+b+" "+a);
                case "quantity":
                    string material=PhraseKey("eadd "+a);
                    return material==PhraseKey("w"+a) ? material : "";
                case "result":
                    return PhraseKey("e"+a+" "+b);
                case "transfer":
                    if (a=="pop" || a=="place" || a=="set")
                    {
                        if (!b.StartsWith("on ",StringComparison.Ordinal) && !b.StartsWith("in ",StringComparison.Ordinal)
                            && !b.StartsWith("into ",StringComparison.Ordinal)) return "";
                        string slot=PhraseWords(b);
                        string put=PhraseKey("eput "+slot);
                        return put==PhraseKey("t"+slot) ? put : "";
                    }
                    return PhraseKey("e"+a+" "+PhraseWords(b));
                case "nominal":
                    var direct=PhraseKey("e"+a+" "+b);
                    if (direct!="") return direct;
                    // A change of light verb needs two registrations by the same owner.
                    string loose=PhraseKey("e"+b);
                    return (a=="get" || a=="put" || a=="fit" || a=="attach") && line.Contains(" on ")
                        && loose==PhraseKey("eput "+b+" on") && loose==PhraseKey("w"+b) ? loose : "";
                case "offerfirst":
                    if ((a!="start" && a!="begin" && a!="go" && a!="lead") || SlotCaution.IsMatch(b) || SlotState.IsMatch(b)
                        || phraseIndex.ContainsKey("e"+a+" with")) return "";
                    return offered;
                case "offernoun":
                    if (a!="" && (!SlotTrouble.IsMatch(a) || SlotCaution.IsMatch(a) || SlotState.IsMatch(a))) return "";
                    return offered;
                case "count":
                    if (a.Length==2) a=a.Substring(1);
                    return offered!="" && SlotOffered(offered,a,mode) ? offered : "";
                case "need":
                case "topic":
                    if (offered=="" || SlotNegate.IsMatch(a)) return "";
                    return SlotOffered(offered,a,mode) ? offered : "";
                case "intersect":
                    return offered;
            }
            return "";
        }

        static readonly Regex ArgPath = new Regex("^(?:,? )?(?:(?:(?:could|can|would|will) you|please|i need you to|would you mind|let's) )?(?:(?:please|just|gently|slowly) )?([a-z]{2,16}|) (?:(?:the|that|this|my|your) )? (|up|down|back|out|off|forward|backward|backwards|around|apart|over) (?:across|through|along|against|inside|beside|outside|onto|into|past|around|over|under|within|at|by) (?:the|that|this|my|your) ()(?:,? (?:please|for me|now|thanks|))?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgPace = new Regex("^(?:,? )?(?:(?:(?:could|can|would|will) you|please|i need you to|would you mind|let's) )?(?:(?:please|just|gently|slowly) )?([a-z]{2,16}|) (?:(?:the|that|this|my|your) )? (|up|down|out|off|back|apart|over|around|in|on|backwards?)(?:,? (?:(?:nice and |very |real |really |extra )?(?:slow|slowly|quick|quickly|gently|carefully|softly|fast)|a (?:bit|little)(?: more)?|just a (?:bit|little)|all the way))(?:,? (?:please|for me|now|thanks|))?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgService = new Regex("^(?:,? )?(?:can|could|may) (?:i|we) (?:please )?(?:get|have) (?:a |an |one )? (?:off|of|from|for|on) (?:(?:the|that|this|my|your) )?(?:,? (?:please|for me|now|thanks|))?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgAttempt = new Regex("^(?:,? )?(?:(?:(?:could|can|would|will) you|please|i need you to|would you mind|let's) )?(?:(?:please|just|gently|slowly) )?try ([a-z]{2,17})ing( on| off| up| at| out)? (?:(?:the|that|this|my|your) )?(?: with (?:the |a |your |my )?(?:(?:handle|tip|end|edge|back|side|palm) of (?:your |a |the |my )?)?([a-z]{2,20}))?(?:,? (?:please|for me|now|thanks|))?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgDeny = new Regex("(?<![a-z])(?:leave|wait|hold|stop|pause|don't|skip|ignore|cancel|just|never|forwarded|forget|no|not|unless|only|instead|keep|when|delay|none|meant|then|other|later|nothing|after|before|except|if|want|help|can|may|could|will|would|should|might|did|go|said|tell|think|thought|heard|didn't|is|are)(?![a-z])|不|别|先别|不用|莫|免|不要|取消|停手|等会|等下|放弃|算了|罢了|撤回|下次|的话|如果|替换|暂缓|晚点|改天",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgHan = new Regex("^(?:,?)?(?:这个|那个|那|这)?(?:件|张|座|个|把|架|本|组|条|枚|根|颗|只|块|道|套|面|盏|扇|台|辆)?,?(?:麻烦你|劳驾你|请你|拜托你|你帮我|你帮忙|帮我|帮忙|劳烦你|你给我|给我)([㐀-鿿])(?:一个|一份|一张|一件|个|一套|一层|一幅|一下|一点|点|一遍)([㐀-鿿]{1,6})(?:吧|呀|啊|嘛|好吗|行吗|可以吗)?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgSideMark = new Regex("(?:left|right)most|(?:my|the|far|extreme|your) (?:left|right)|(?:left|right) (?:hand )?side",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgPoint = new Regex("^(?:,? )?(?:(?:(?:could|can|would|will) you|please|i need you to|would you mind|let's) )?(?:(?:please|just|gently|slowly) )?(?:(|(?!(?:dead|right|directly|the|that|this|whatever|whichever|one|thing|item|object|on|at|by|from|next|all|furthest|farthest|very|my) )[a-z]{2,16})(?: me)? (?:(?:a |an |the )?([a-z]{2,16}) of )?)?(?:(?:(?:the |that )?(?:one|thing|object|item)(?: that(?:'s| is))?|(?:whichever|whatever)(?:'s| is)) )?(?:(?:on (?:the |my )?(?:extreme |far )?|(?:furthest|farthest|all the way) (?:to|on) (?:my |the )?|(?:at |to |on )?(?:the )?(?:very )?)(left|right)(?:most| hand side| side)?(?: (?:from where i'm standing|as i face (?:it|you)|from my (?:side|angle|perspective)))?|(?:the )?(closest|nearest|farthest|furthest) (?:to|from) (me|you)|(?:by|at|right (?:at|by)|next to|down (?:by|at)) (my|your) (?:feet|boots|toes|shoes)|((?:dead |right |directly )?(?:center|centre|in the (?:center|centre|middle))(?: (?:in|of) (?:my |the )(?:view|vision|screen|crosshairs?|sights?|gaze))|under my crosshairs?|where i'm looking|in my line of sight|straight in my sights))(?: (on|in|into|to|under|behind|above) (?:the |a |my )?([a-z]{2,16}))?(?:,? (?:please|))?(?:[.!] i (?:can't|cannot|can never) reach(?: (?:it|that|past|across|round|around|over|through)(?: (?:this|the|that) [a-z]{2,16})?)?|,? between (?:the )?(?:tips|points|ends|handles|edges|tops) of (?:the |my |those |these )[a-z]{2,18})?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgLook = new Regex("^(?:,?)?(?:瞧|瞧瞧|看看|就看|看)(?:我(?:的)?(?:眼睛|视线|目光|准星|光标|镜头)?)(?:正|现在|正好)?(?:看|瞄|照|盯|对|瞅|指)(?:着|的|上|向|中|准)?(?:的)?(哪[只个件条张本台枚架组盏把座块]),?(?:你)?(?:就|请|麻烦你)?(哪[只个件条张本台枚架组盏把座块])[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgSide = new Regex("^(?:站在?|从|在)我(?:这儿|这里|这边|这个角度|这头)(?:往前|朝前)?看,?(?:我)?最(左|右)(?:手边|侧|面|边|头)(?:的)?那(?:一)?(?:个|件|条|张|本|台|枚|架|组|盏|把|座|块|只),?(?:,?)?(?:请|麻烦你|帮忙|帮我)?(?:把它|给它|为它)?(?:|([一-鿿])(?:个|一下|一点|一个|一张|点)([一-鿿]{1,6}?))(?:一下|吧|好吗|呀|啊)?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgSample = new Regex("^(?:,?)?(?:你|请|请你|麻烦你|帮我|你帮我|给我|替我|劳驾你|先)?(?:(?:拿|用|带上)(?:那|这)?(?:一)?(?:把|台|支|个)?([一-鿿]{1,5}))?(?:看|一下)?(?:那|这)?(?:一)?(?:只|把|个|台|张|件|块|条|枚|支|架|幅|本|盏|辆|根|朵|株|团|杯|盆|瓶|碗|层|套)?[,!]((?:(?:到底|现在|里头|里面|上面|表面|还|又|这回|看|看看){0,2}(?:有没有|还有没有|是否有|是不是有|有没)[一-鿿]{1,10}|(?:沿边|整圈|转一圈|绕一圈|一圈|总共|总计|一共|差不多|到底|现在|合起来|大概)?(?:多[宽长深高大厚热重远]|(?:是|有|会是)?多少|[长宽高厚]度(?:有|是)?多少|几(?:度|米|斤|克|个))(?:厘米|毫米|度|公斤|克|米|斤)?))(?:啊|呢|了|呀)?[?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgReadVerb = new Regex("^(?:闻闻|嗅嗅|量量|称称|查查|数数|测测|听听|看看|瞧瞧|验验|探探|试试温度|测一测|闻一闻|量一量|数一数|称一称|查一查|看一看|验一验|听一听)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgSampleRisk = new Regex("自己|我来|起来|取消|之后|不许|改成|改为|先别|不要|等|假如|千万|明天|以后|能否|停|撤|算了|说|要是|条件|暂停|待会|一会儿|其实|之前|不会|昨天|下次",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgExclusive = new Regex("^(?:,?)?(?:就|只)([一-鿿])(?:这|那|这一|那一)(?:条|件|个|组|支|架|只|辆|道|把|项|台|段|路|轨|层|首)(?:就好|就行|吧|嘛)?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgOne = new Regex("^(?:,? )?(?:the |that |this )([a-z]{3,16}) one(?:,? (?:if you don't mind|please|thanks|thank you|if that's okay|for me|for now|will do|for sure))[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ArgOwnerless = new Regex("^(?:different|other|only|either|right|wrong|left|first|last|previous|second|third|fourth|fifth|original|current|usual|alternate|new|next|same|former|latter|front|back|far|nearest|closest|cheaper|larger|smaller|better|bigger|old|single|remaining|chosen|unknown|hidden)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        // For a phrase interrupted by its object, the last apparent verb
        // may be a noun. Rebuild only the one predicate licensed by syntax.
        Result ArgumentTurn(Result shown, Utterance u, string text, TurnContext frame, long tick, string offered)
        {
            if (u.Collision || u.Names[0].Ids.Count!=1 || text.Length>160 || u.Actions.Count>3) return null;
            bool upgrade=shown.Route=="none" && (shown.Reason=="reported_context" || shown.Reason=="no_action" ||
                shown.Reason=="comment_on_action" || shown.Reason=="conversation" || shown.Reason=="report" || shown.Reason=="description" || shown.Reason=="factual" ||
                shown.Reason=="unrelated");
            bool path=shown.Route=="preview" && u.Actions.Count>0;
            if (!upgrade && !path && !(shown.Route=="clarify" && shown.Reason=="multiple")) return null;
            string s=u.Line;
            string op="";
            if (s.IndexOf(' ')>=0)
            {
                Match m=null;
                if (u.Actions.Count>0 && s.LastIndexOf('\ue000')>s.IndexOf('\ue001')) m=ArgPath.Match(s);
                bool adjunct=m!=null && m.Success;
                if (adjunct || upgrade && (m=ArgPace.Match(s)).Success)
                {
                    string head=m.Groups[1].Value, tail=m.Groups[2].Value;
                    int i=0;
                    if (head=="\ue000") head=u.Actions[i++].Alias;
                    if (tail=="\ue000") tail=u.Actions[i++].Alias;
                    if (ArgDeny.IsMatch(head+" "+tail)) return null;
                    op=PhraseKey("e"+head+" "+tail);
                    if (adjunct && (i+1!=u.Actions.Count || u.Actions[i].Alias.Contains(" "))) return null;
                    for (int k=0;k<i;k++)
                        if (!u.Actions[k].Ids.Contains(op)) return null;
                    if (adjunct && op=="" && path && u.Actions[i].Ids.Contains(shown.Verb))
                        return Hold("adjunct_as_verb");
                }
                else if (upgrade && u.Actions.Count==1 && ArgService.IsMatch(s))
                {
                    string role=PhraseWords(u.Actions[0].Alias);
                    op=PhraseKey("e"+role);
                    if (op=="" || !u.Actions[0].Ids.Contains(op) ||
                        !(PhraseKey("emake "+role)==op || PhraseKey("etake "+role)==op ||
                          PhraseKey("epull "+role)==op || PhraseKey("eget "+role)==op)) return null;
                }
                else if (upgrade && u.Actions.Count==0 && s.Contains("try ") && (m=ArgAttempt.Match(s)).Success)
                {
                    string stem=m.Groups[1].Value, suffix=m.Groups[2].Value;
                    if (ArgDeny.IsMatch(stem+suffix+" "+m.Groups[3].Value)) return null;
                    var ids=new HashSet<string>(StringComparer.Ordinal);
                    PhraseVote(ids,"e"+stem+suffix);
                    PhraseVote(ids,"e"+stem+"e"+suffix);
                    int last=stem.Length-1;
                    if (stem[last]==stem[last-1]) PhraseVote(ids,"e"+stem.Substring(0,last)+suffix);
                    if (ids.Count==1) op=ids.First();
                }
            }
            else if (u.Actions.Count==1 && s.IndexOf(',')>=0 && ArgReadVerb.IsMatch(u.Actions[0].Alias))
            {
                var sample=ArgSample.Match(s);
                if (!sample.Success || ArgSampleRisk.IsMatch(s)) return null;
                op=u.Actions[0].Ids.First();
            }
            else if (upgrade && offered!="" && u.Actions.Count==0 && (s.Contains("只") || s.Contains("就")))
            {
                var only=ArgExclusive.Match(s);
                if (!only.Success) return null;
                string a=only.Groups[1].Value;
                if (ArgDeny.IsMatch(a) || PhraseKey("c只"+a)!=offered ||
                    (PhraseKey("c单"+a)!=offered && PhraseKey("c单独"+a)!=offered)) return null;
                op=offered;
            }
            else if (upgrade && u.Actions.Count==0 && !ArgDeny.IsMatch(s))
            {
                var make=ArgHan.Match(s);
                if (make.Success)
                {
                    var form=make.Groups[1].Value+make.Groups[2].Value;
                    op=PhraseKey("c"+form);
                    if (op!=PhraseKey("q"+form)) return null;
                }
            }
            if (op=="" || !HasVerb(op) || offered!="" && offered!=op || path && op==shown.Verb ||
                ToneStop.IsMatch(u.Names[0].Alias) || S.ChatQuote.IsMatch(text) || AccountQuotation.IsMatch(text))
                return null;
            foreach (var act in u.Actions)
                if (act.Ids.Count!=1 || ToneStop.IsMatch(act.Alias) || ArgDeny.IsMatch(act.Alias) ||
                    AmbiguousPhrase(act.Alias)) return path ? Hold("ambiguous_argument") : null;
            return BindEditPair(op,u.Names[0].Ids.First(),"argument_frame",text,frame,tick);
        }

        // Extract only a viewpoint and an operation. Never sort by capability
        // here; the engine must see ties and unavailable objects as well.
        static readonly Regex FrameNow = new Regex("now|today|this time|seriously|for real|real |actual |现在|今天|这次|此刻|马上|这回|实际|真正",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex FrameCue = new Regex("(?:sarcas|ironi|serious|jok|kidd|funny|thing about|how (?:much|long|many)|would (?:that|it)|will (?:that|it)|多少|几(?:块钱|分钟|个小时|天|秒|小时|元)|多久|多长时间|['\\\"“”‘’「」『』]|that my |that our |that your |that he |that she |that i |label |caption |message |sign |note |poster |lyrics? |text |script |strike |scrap |retract |disregard |cancel both|take back|scratch |need to wait|have to wait|one of them|not yet|only if|only after|until |as soon as |count to )|反[话讽]|讽刺|正经|玩笑|当我没|都别|都不|全都|作废|撤销|数到|数完|数三|其中|随便|之一|才[可行能准许]|才[动做开]|再说|不用等|要等|必等|需等|喜欢|讨厌|爱吃|又不是|没提过|实际要求|真正的|[“”「」『』]",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex FrameEstimate = new Regex("(?:[,?;:] ?|^)(?:(?:will (?:it|that)|would (?:it|that)) (?:cost|take) |how (?:much|long|many) (?:would|will|does|is|could) (?:it|that|this|we|you|i) )[^.?!]{1,50}[?]?$|[,;:?](?:这|那|你|我|这样|到底|一般|通常|大概)?(?:得|能|需要|要|会|大概要|可能要|得花|要花|会花|会收|收|花|值|花费)?(?:多少(?:钱|元|块钱|费用|时间|金币|积分|精力|力气|电|电量|材料|资源|水|燃料|点数)|几(?:块钱|分钟|个小时|天|秒|小时|元)|多久|多长时间)(?:左右|才能好|啊|呢|呀|嘛|吗)?[?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex FrameCancel = new Regex("(?:^|[.!?;,] )(?:(?:actually|no|wait|on second thought|sorry|please),? )?(?:strike|scrap|retract|disregard|cancel|take back|scratch) (?:both|the two|all|the last two|all of the|all those)(?: (?:my |of those )?(?:orders|instructions|requests|commands|ideas|actions|changes|choices|suggestions|of them))?(?:,? please)?[.!]?$|(?:^|[.!?,;])(?:我说错了,?|又想了想,?|算了,?|还是|不对,?|等会儿?,?|再想想,?)?(?:(?:哪|每|任意一|整|所有|全部|这两|那两|两|一个|任何一)[个首件本条根只棵盏张座项道样把辆份边组套种片台块支盆枚盅扇方次架]?(?:也|的)?(?:全|都|一概|统统)(?:先|暂时)?(?:别|不要|不用|不许)(?:再)?(?:碰|动|管|做|选|弄|执行|处理|操作|改|碰它|动它|)(?:了|啦|吧)?|(?:这次|就|全|都)?当我(?:刚才)?没(?:提|说|问|要求)(?:过)?(?:这事|这句|了)?)[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex FrameIronic = new Regex("(?<![a-z])(?:sarcasm|sarcastic|being ironic|i(?: was| am|'m) (?:only |just )?(?:kidding|joking)|i (?:wasn't|was not|am not) serious|i(?:'m| am) not being serious)(?![a-z])|(?:只是|其实|那是|我在|开个|说的|说|开|在)(?:[个的是在]?)(?:反话|反讽|玩笑|讽刺)(?:啊|的|呀|呢|啦|吧)?",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex FrameAccount = new Regex("^(?:funny|strange|weird|odd|interesting|nice|great|a funny|the funny|one more|one) (?:little )?(?:thing|fact|story|bit|detail|memory|note) about (?:the |that |this )?(?:,|:| is | was |[.!?]?$)|^(?:it(?:'s| is| was) |that(?:'s| is| was) )?(?:the |this |that )? (?:that |which )?(?:my [a-z]{2,15}|our [a-z]{2,15}|your [a-z]{2,15}|she|he|i|they) (?:likes?|loves?|hates?|adores?|miss(?:es)?|prefers?|dislikes?|enjoys?|needs?|wants?|remembers?)(?:,? not (?:the |that |this )?)?[.!]?$|^(?:我|他|她|你|我们|他们)(?:的|家)?[一-鿿]{0,6}(?:讨厌|喜欢|爱吃|爱看|惦记|害怕|最爱|怕|想要)的(?:那[个位只件])?是,?(?:又|也|并|可|才)?不是[.!]?$|^(?:the |that |this |an? |my |your )?(?:old |new |last |original )?(?:label|sign|note|text|script|poster|caption|message|lyric|lyrics) (?:says?|reads?|said|read|went|sang|was|is)[: ,]+[^.?!;]{1,80}[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex FrameDeferred = new Regex("(?:only (?:if|after|when)|as soon as|not until|wait until|when i count to|once i count to) [^.!?]{1,66}(?:[.!?] i(?:'m| am) (?:only|still) [a-z ]{1,18})?[.!?]?$|(?:得|等|须|要|必须|要等|只有|等到|除非)[^.!?]{1,32}才(?:行|可以|能|准|允许|动手|开始|)(?:啊|呢|吧|了)?[.!]?$|(?:我|等我|你|咱们|大家)(?:倒)?数(?:到|完|三)[零一二三四五六七八九十百0-9]{0,4}(?:下|声)?(?:后|以后)?再[^.!?]{0,48}",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex FrameUnbound = new Regex("(?:把|给|从|在|选|挑|找|拿)?(?:其中(?:的)?一|随便一)[个件根本张条座盏支棵轨种只套位把辆片组台枚]?(?:给我|帮我|拿去|先|来|去)?|(?:其中(?:的)?一|随便一)[个件根本张条座盏支棵轨种只套位把辆片组台枚]| (?:just )?(?:any |either )?one of them(?![a-z])",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex FrameResume = new Regex("^(?:(?:(?:yesterday|earlier|last time|before|just then|at first|originally),? )?(?:(?:i|he|she|you|they|we|someone|grandma|grandpa|mom|mum|dad|my [a-z]{3,16})(?: used to| once| just| previously)? (?:said|say|wrote|asked|quoted|read|sang)|(?:the|that|my) (?:line|quote|lyric|caption|label|note|sign|message|joke|text|example) (?:was|read|said)):? (?:\"(?:please )? (?:(?:the|that|this|my|our) )?[.!]?\"|'(?:please )? (?:(?:the|that|this|my|our) )?[.!]?'|“(?:please )? (?:(?:the|that|this|my|our) )?[.!]?”|‘(?:please )? (?:(?:the|that|this|my|our) )?[.!]?’|「(?:please )? (?:(?:the|that|this|my|our) )?[.!]?」|『(?:please )? (?:(?:the|that|this|my|our) )?[.!]?』)|i (?:was|am)(?: only| just)? (?:joking|kidding|being sarcastic)(?: about (?:[a-z]{2,16} )?(?:(?:the|that|this|my|our) )?)?|my (?:joke|pun|quip|comment) about (?:(?:the|that|this|my|our) )? was (?:a joke|[a-z]{2,15})|(?:no need to|you (?:don't|do not) (?:have|need) to) wait (?:for (?:me|my [a-z]{2,16}|the [a-z]{2,16}))?)[.!] (?:(?:now|today|this time|right now|seriously|for real|for now),? (?:please )? (?:(?:the|that|this|my|our) )?(?: right now| now)?|(?:please )? (?:(?:the|that|this|my|our) )? (?:right )?now)(?:,? (?:please|for me|for us|thanks))?[.!]?$|^ (?:(?:the|that|this|my|our) )?[?!.] (?:just kidding|i was joking|only joking)[.!] (?:here's|here is|this is) my (?:real|actual) (?:request|order|instruction):  (?:(?:the|that|this|my|our) )?(?:,? (?:please|for me|for us|thanks))?[.!]?$|^(?:(?:[我他她你]|我们|他们|当时|当初|那句|这句|那个|上次)?(?:昨天|小时候|上回|原来|之前|刚才|最初)?(?:说的|写的|读的|念的|唱的|写着|说过|提到的|说|写|歌词|台词|原文|例子|标题|标语|标签)(?:是|过)?:?(?:\"(?:请|帮我)?(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?)[.!]?\"|'(?:请|帮我)?(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?)[.!]?'|“(?:请|帮我)?(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?)[.!]?”|‘(?:请|帮我)?(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?)[.!]?’|「(?:请|帮我)?(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?)[.!]?」|『(?:请|帮我)?(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?)[.!]?』)|(?:我)?(?:刚才|上回|之前)?(?:(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?))?(?:是|那)?(?:在|说的)?(?:开玩笑|说笑|说反话|逗你的|开个玩笑)(?:而已|的)?|(?:不必|不用|没必要|不需要|无需)(?:再)?等(?:我|我的)?[一-鿿]{0,6}了)[.!](?:(?:说正经的|认真说|说真的),?)?(?:现在|今天|这次|此刻|马上|这回),?(?:请|请你|帮我|麻烦你|帮忙)?(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?)(?:吧|一下|一下吧|啊|啦|呀|哦)?[.!]?$|^(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?)[?!.](?:开个玩笑|开玩笑的|说着玩的)[.!](?:我|我的)(?:实际|真正的)(?:要求|请求|指令|命令)是:?(?:(?:给|帮|把|替|向|对)?|(?:一下|下|个|一遍)?)(?:吧|一下|一下吧|啊|啦|呀|哦)?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        // Test for a complete, independent instruction after a recalled or
        // withdrawn fragment. Never inherit its subject or verb from history.
        Result CurrentSpeech(Result reply, Utterance u, string text, TurnContext frame, long tick)
        {
            if (reply.Reason=="invalid" || reply.Reason=="timeout" || reply.Reason=="unconfigured" ||
                reply.Reason=="alias_collision" || reply.Route=="stale") return null;
            string s=u.Line;
            if (u.Names.Count>0 && u.Names.Count<=2 && u.Actions.Count>0 && u.Actions.Count<=2 &&
                !u.Collision && text.Length<=192 && FrameNow.IsMatch(s) && FrameResume.IsMatch(s))
            {
                var action=u.Actions[u.Actions.Count-1];
                var name=u.Names[u.Names.Count-1];
                if (action.Ids.Count==1 && name.Ids.Count==1 && !ToneStop.IsMatch(action.Alias) &&
                    !ToneStop.IsMatch(name.Alias) && !AmbiguousPhrase(action.Alias))
                {
                    string op=action.Ids.First(), target=name.Ids.First();
                    if (HasVerb(op))
                    {
                        if (reply.Route=="preview" && reply.Verb==op && reply.TargetId==target)
                            return null;
                        return BindEditPair(op,target,"fresh_instruction",text,frame,tick);
                    }
                }
                return reply.Route=="preview" ? Hold("uncertain_fragment") : null;
            }
            if (reply.Route!="preview") return null;
            if (FrameCancel.IsMatch(s))
                return Hold(s.Length<=112 && SlotAllStop.IsMatch(s) ? "group_withdrawal" : "revoked_clauses","cancel");
            if (FrameDeferred.IsMatch(s)) return Hold("unverified_prerequisite");
            if (FrameEstimate.IsMatch(s) || FrameIronic.IsMatch(s) || FrameAccount.IsMatch(s))
                return Hold(ReviewCite.IsMatch(s) ? "reported_or_uncertain" : "aside","none");
            if (FrameUnbound.IsMatch(s)) return Hold("unknown_member");
            return null;
        }

        Result RelativeTurn(Result shown, Utterance u, string text, TurnContext frame, long tick, string offered)
        {
            if (u.Collision || text.Length>160 || u.Actions.Count>1) return null;
            switch (shown.Reason)
            {
                case "no_action": case "unknown_origin": case "conversation": case "weak_axis":
                case "no_target": case "veto": case "unrelated": case "unspecified":
                case "unseen_landmark": case "open_correction": break;
                default: return null;
            }
            string s=u.Line;
            string op=u.Actions.Count==1 ? u.Actions[0].Ids.FirstOrDefault() ?? "" : offered;
            int axis=-1;
            if (s.IndexOf(' ')>=0)
            {
                if (offered!="" && u.Actions.Count==0 && s.Contains(" one"))
                {
                    var one=ArgOne.Match(s);
                    if (one.Success)
                    {
                        string adj=one.Groups[1].Value;
                        if (ArgDeny.IsMatch(adj) || ArgOwnerless.IsMatch(adj) || !HasVerb(offered)) return null;
                        var peers=ClassMembers(adj,false,frame);
                        if (peers==null || peers.Count!=1) return null;
                        string id=peers.First();
                        var item=frame.Items.First(entry=>entry.Id==id);
                        var labels=item.LiteralNames.Where(v=>v.StartsWith(adj+" ",StringComparison.Ordinal))
                            .Distinct(StringComparer.Ordinal).Take(2);
                        if (labels.Count()<2) return null;
                        return BindEditPair(offered,id,"corroborated_name",text,frame,tick);
                    }
                }
                Match m=ArgPoint.Match(s);
                if (!m.Success) return null;
                string head=m.Groups[1].Value, noun=m.Groups[2].Value, prep=m.Groups[8].Value, obj=m.Groups[9].Value;
                if (noun!="" || prep!="")
                {
                    if (noun!="" && prep!="" || head=="" || u.Actions.Count>0 || ArgDeny.IsMatch(head+" "+noun+" "+obj))
                        return null;
                    string body=noun!="" ? noun : prep+" "+obj;
                    op=PhraseKey("e"+head+" "+body);
                    if (op=="" || op!=PhraseKey("t"+body)) return null;
                }
                else if (head!="\ue000" && head!="") return null;
                if (m.Groups[3].Success)
                {
                    if (!ArgSideMark.IsMatch(s)) return null;
                    axis=m.Groups[3].Value=="left" ? 0 : 1;
                }
                else if (m.Groups[4].Success)
                {
                    bool far=m.Groups[4].Value=="furthest" || m.Groups[4].Value=="farthest";
                    if (far!=s.Contains(m.Groups[4].Value+" from ")) return null;
                    axis=(m.Groups[5].Value=="me" ? 4 : 2)+(far ? 1 : 0);
                }
                else if (m.Groups[6].Success) axis=m.Groups[6].Value=="my" ? 4 : 2;
                else if (m.Groups[7].Success) axis=6;
            }
            else if (u.Actions.Count==1 && s.IndexOf('哪')>=0)
            {
                Match look=ArgLook.Match(s);
                if (!look.Success || look.Groups[1].Value!=look.Groups[2].Value) return null;
                axis=6;
            }
            else if (s.IndexOf('最')>=0)
            {
                Match side=ArgSide.Match(s);
                if (!side.Success) return null;
                axis=side.Groups[1].Value=="左" ? 0 : 1;
                if (u.Actions.Count==0)
                {
                    string key=side.Groups[2].Value+side.Groups[3].Value;
                    if (ArgDeny.IsMatch(key)) return null;
                    op=PhraseKey("c"+key);
                    if (op!=PhraseKey("q"+key)) return null;
                }
            }
            if (axis<0 || op=="" || !HasVerb(op) || offered!="" && offered!=op) return null;
            if (u.Actions.Count==1 && (u.Actions[0].Ids.Count!=1 || ToneStop.IsMatch(u.Actions[0].Alias) ||
                ArgDeny.IsMatch(u.Actions[0].Alias) || AmbiguousPhrase(u.Actions[0].Alias))) return null;
            if (glossary.Missing(text,frame) || S.ChatQuote.IsMatch(text) || AccountQuotation.IsMatch(text))
                return null;
            var current=live.Ask(Queries[axis],frame,tick,op);
            if (current.Route=="preview" && current.Verb==op && current.Reason==Reasons[axis])
                return new Result(current,Reasons[axis]);
            return Hold("unconfirmed");
        }


        Result SlotTurn(Result shown, Utterance u, string text, TurnContext frame, long tick, string offered)
        {
            if (text.Length>160 || u.Names.Count>2 || u.Actions.Count>1) return null;
            bool intersect=shown.Route=="clarify" && shown.Reason=="multiple" && offered!="" &&
                u.Names.Count==2 && u.Actions.Count==0;
            bool negative=shown.Route=="cancel" && (shown.Reason=="negated_request" || shown.Reason=="withdrawn");
            if (!intersect && (u.Names.Count!=1 || u.Collision)) return null;
            if (!negative && !intersect && (shown.Route!="none" ||
                !(shown.Reason=="no_action" || shown.Reason=="conversation" || shown.Reason=="clause_report"
                || shown.Reason=="report" || shown.Reason=="unrelated" || shown.Reason=="reported_context" || shown.Reason=="reported" || shown.Reason=="topic"
                || shown.Reason=="discussion" || shown.Reason=="question" || shown.Reason=="comment_on_action"
                || shown.Reason=="attributed_request"))) return null;
            string s=u.Line;
            bool english=s.IndexOf(' ')>=0;
            if (negative && (english || u.Actions.Count!=1 || s.IndexOf('别')<0)) return null;
            if (!english && !negative && offered=="" && u.Actions.Count==0) return null;
            if (intersect && (english || !u.Names[0].Alias.EndsWith("的",StringComparison.Ordinal))) return null;
            if (u.Names[0].Ids.Count==0 || ToneStop.IsMatch(u.Names[0].Alias) ||
                S.ChatQuote.IsMatch(text) || AccountQuotation.IsMatch(text)) return null;
            string target;
            if (intersect)
            {
                if (u.Names[1].Ids.Count==0 || ToneStop.IsMatch(u.Names[1].Alias)) return null;
                var shared=u.Names[0].Ids.Intersect(u.Names[1].Ids).ToArray();
                if (shared.Length!=1) return null;
                target=shared[0];
            }
            else target=u.Names[0].Ids.First();
            string term=u.Actions.Count==1 ? u.Actions[0].Alias : "";
            if (term!="" && (ToneStop.IsMatch(term) || AmbiguousPhrase(term))) return null;
            var patterns=english ? SlotEn : SlotZh;
            var labels=english ? SlotEnNames : SlotZhNames;
            for (int i=0;i<patterns.Length;i++)
            {
                var match=patterns[i].Match(s);
                if (!match.Success) continue;
                string mode=labels[i], op="";
                bool useDirect=mode=="confirm" || mode=="pronoun" || mode=="indirect" || mode=="register";
                if (negative && mode!="register" || intersect && mode!="intersect") return null;
                if (useDirect)
                {
                    if (term=="" || mode=="pronoun" && SlotCaution.IsMatch(s)
                        || mode=="register" && SlotNegate.IsMatch(match.Groups[1].Value)
                        || mode=="indirect" && (!SlotVerify.IsMatch(term) || SlotUnsafe.IsMatch(match.Groups[1].Value))) return null;
                    op=u.Actions[0].Ids.First();
                }
                else
                {
                    op=SlotResolve(mode,match,term,offered,s);
                    if (term!="" && mode!="offerfirst" && !u.Actions[0].Ids.Contains(op)) return null;
                }
                if (!HasVerb(op) || offered!="" && offered!=op) return null;
                return BindEditPair(op,target,"registered_phrase",text,frame,tick);
            }
            return null;
        }

        static readonly Regex ReviseCue = new Regex("[,;.!…—].| (?:and|but|in place of|rather than|instead of) |same |next|接下来|下一[个位只]|一样|同样|照旧",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseLeft = new Regex("^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:(?:(?:make (?:that|it)|switch to|change to|choose|use|do|i mean|i meant) (?:(?:the|this|that) )?(?: instead)?|(?:(?:the|this|that) )?(?: instead|, sorry)|(?:就|还是|请)?(?:换成|改成|换|改为|是|要|选|就选)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)|(?:(?:the|this|that) )?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)(?:(?:[,;.!…—]{1,3} ?| but )| (?=(?:instead of|rather than|in place of) ))(?:(?:not|rather than|instead of|in place of) (?:(?:the|this|that) )?(?: after all)?|不是(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:(?:make (?:that|it)|switch to|change to|choose|use|do|i mean|i meant) (?:(?:the|this|that) )?(?: instead)?|(?:(?:the|this|that) )?(?: instead|, sorry)|(?:就|还是|请)?(?:换成|改成|换|改为|是|要|选|就选)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)(?:(?:[,;.!…—]{1,3} ?| but )| and )(?:(?:(?:not|rather than|instead of|in place of) (?:(?:the|this|that) )?(?: after all)?|不是(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:skip|forget|never mind) (?:(?:the|this|that) )?|leave (?:(?:the|this|that) )? alone|(?:don't|do not)  (?:(?:the|this|that) )?|(?:(?:the|this|that) )? can wait|(?:先)?(?:不要|别管|别动|不用管|别给|别|不用)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)??了?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:先)?(?:放一放|放一边|不用了|算了|(?:等会儿?|待会儿?|以后|回头|晚点)再说))|(?:you (?:take|do|) (?:(?:the|this|that) )?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?你来?|你来(?:(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)??))(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?(?:(?:[,;.!…—]{1,3} ?| but )| and )(?:i(?:'ll| will)  (?:(?:the|this|that) )?(?: myself)?|我(?:自己|来|自己来)(?:给|把)?(?:(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?我(?:自己|来|自己来)))(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseRight = new Regex("^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:(?:not|rather than|instead of|in place of) (?:(?:the|this|that) )?(?: after all)?|不是(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)(?:[,;.!…—]{1,3} ?| but )(?:(?:(?:make (?:that|it)|switch to|change to|choose|use|do|i mean|i meant) (?:(?:the|this|that) )?(?: instead)?|(?:(?:the|this|that) )?(?: instead|, sorry)|(?:就|还是|请)?(?:换成|改成|换|改为|是|要|选|就选)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)|(?:(?:the|this|that) )?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)|(?:(?:(?:not|rather than|instead of|in place of) (?:(?:the|this|that) )?(?: after all)?|不是(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:skip|forget|never mind) (?:(?:the|this|that) )?|leave (?:(?:the|this|that) )? alone|(?:don't|do not)  (?:(?:the|this|that) )?|(?:(?:the|this|that) )? can wait|(?:先)?(?:不要|别管|别动|不用管|别给|别|不用)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)??了?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:先)?(?:放一放|放一边|不用了|算了|(?:等会儿?|待会儿?|以后|回头|晚点)再说))(?:[,;.!…—]{1,3} ?| but )(?:(?:make (?:that|it)|switch to|change to|choose|use|do|i mean|i meant) (?:(?:the|this|that) )?(?: instead)?|(?:(?:the|this|that) )?(?: instead|, sorry)|(?:就|还是|请)?(?:换成|改成|换|改为|是|要|选|就选)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)|(?:i(?:'ll| will)  (?:(?:the|this|that) )?(?: myself)?|我(?:自己|来|自己来)(?:给|把)?(?:(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?我(?:自己|来|自己来))(?:(?:[,;.!…—]{1,3} ?| but )| and )(?:you (?:take|do|) (?:(?:the|this|that) )?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?你来?|你来(?:(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)??))(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseAgain = new Regex("^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:same (?:thing|job|deal|treatment|action|as before)(?:,| but)? (?:only |just )?(?:on|with|for|to) (?:(?:the|this|that) )?|(?:还是一样|跟刚才一样|同样的(?:操作|事)|照旧),?(?:只(?:是|不过))?(?:换成|改成|换|改为)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)|(?:(?:(?:the|this|that) )?(?:'s| is) (?:up next|next(?: in (?:line|the queue))?|the next one)|(?:next in line|next up|the next one) is (?:(?:the|this|that) )?|(?:接下来|下一[个位只])(?:是|轮到)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)(?:[,;.!…—]{1,3} ?| but )(?:(?:make (?:it|that) )?(?:that one|this one|it|him|her) instead|(?:换成|改成|就选)它吧?))(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseBefore = new Regex("^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}((?:(?:let's |please )?(?:forget|skip|scratch|never mind|drop|cancel|ignore) (?:that|it|the (?:last|previous) (?:one|request|order|command))|算了|不了|(?:这|那|刚才|刚刚|上)(?:件事儿?|事儿?|个|一句|一条|那个|那条)(?:先)?(?:放一放|搁一搁|搁下|放一下|算了|取消|作废|撤回|不要了))|(?:skip|forget|cancel|drop) (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?|(?:(?:please )?(?:don't|do not|no need to) (?: (?:it|(?:(?:the|this|that) )?))?|no need for (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?|(?:skip|forget|cancel|drop) (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?|(?:hold off on|instead of|rather than) (?:|[a-z]{2,16}ing) it|(?:先|暂时)?(?:不用|不必|不要|别|甭|不)(?:给|把)?(?:(?:它|)?|[它])(?:了|啦)?|(?:就|先)?(?:算了|不用了))(?! and ))(?:(?:[,;.!…—]{1,3} ?| but )| and )((?:(?:please |just |go ahead and )?(?: (?:it|(?:(?:the|this|that) )?)|(?:|[a-z][a-z-]{1,16}) it (?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: instead| right (?:now|away)| straight away| for me)?(?:, please)?|(?:can|could|would|will) you (?:please |just |go ahead and )?(?: (?:it|(?:(?:the|this|that) )?)|(?:|[a-z][a-z-]{1,16}) it (?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: instead| right (?:now|away)| straight away| for me)?(?:, please)?\\?|(?:改用(?:器|机|仪|工具)|改成|换成|改为|换|改|直接|干脆|还是|就)?(?:你去|麻烦你?|请你?|帮我|替我|你)?(?:先|直接|就)?(?:(?:把|给|将)?(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?))(?:一下|下)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?))(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseAfter = new Regex("^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}((?:(?:please |just |go ahead and )?(?: (?:it|(?:(?:the|this|that) )?)|(?:|[a-z][a-z-]{1,16}) it (?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: instead| right (?:now|away)| straight away| for me)?(?:, please)?|(?:can|could|would|will) you (?:please |just |go ahead and )?(?: (?:it|(?:(?:the|this|that) )?)|(?:|[a-z][a-z-]{1,16}) it (?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: instead| right (?:now|away)| straight away| for me)?(?:, please)?\\?|(?:改用(?:器|机|仪|工具)|改成|换成|改为|换|改|直接|干脆|还是|就)?(?:你去|麻烦你?|请你?|帮我|替我|你)?(?:先|直接|就)?(?:(?:把|给|将)?(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?))(?:一下|下)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?))(?:(?:(?:[,;.!…—]{1,3} ?| but )| and )| (?=(?:rather than|instead of) ))((?:(?:(?:please )?(?:don't|do not|no need to) (?: (?:it|(?:(?:the|this|that) )?))?|no need for (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?|(?:skip|forget|cancel|drop) (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?|(?:hold off on|instead of|rather than) (?:|[a-z]{2,16}ing) it|(?:先|暂时)?(?:不用|不必|不要|别|甭|不)(?:给|把)?(?:(?:它|)?|[它])(?:了|啦)?|(?:就|先)?(?:算了|不用了))|(?:先|暂时)?(?:不用|不必|不要|别|甭|不)(?![了啦要是用必等停管急动对])[㐀-鿿](?:了|啦)))(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseRepeat = new Regex("^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}((?:(?:change|switch) (?:that|it) to (?:a |an |the )?(?:|[a-z][a-z-]{2,18})|(?:改成|换成|改为)))(?:(?:[,;.!…—]{1,3} ?| but )| and )((?:(?:please |just |go ahead and )?(?: (?:it|(?:(?:the|this|that) )?)|(?:|[a-z][a-z-]{1,16}) it (?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: instead| right (?:now|away)| straight away| for me)?(?:, please)?|(?:can|could|would|will) you (?:please |just |go ahead and )?(?: (?:it|(?:(?:the|this|that) )?)|(?:|[a-z][a-z-]{1,16}) it (?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: instead| right (?:now|away)| straight away| for me)?(?:, please)?\\?|(?:改用(?:器|机|仪|工具)|改成|换成|改为|换|改|直接|干脆|还是|就)?(?:你去|麻烦你?|请你?|帮我|替我|你)?(?:先|直接|就)?(?:(?:把|给|将)?(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?))(?:一下|下)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?))(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseSplit = new Regex("(?:^| )((?:|[a-z][a-z-]{1,16})) it ((?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: |[,.!?]|$)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseGerund = new Regex(" ([a-z]{2,16}ing)(?: it)?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseShort = new Regex("^(?:先|暂时)?(?:不用|不必|不要|别|甭|不)((?![了啦要是用必等停管急动对])[㐀-鿿])(?:了|啦)$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseFinal = new Regex("[,;.!…—] ?(?:(?:(?:这|那)(?:个|条|件|次)|这个请求)也?(?:别做|不要|不用|取消|算)了?|(?:这|那)?两[只个件头条匹台盆份杯]?都(?:别|不要|不用)(?:|动|弄|做)了?|(?:等等|等一下|慢着|先停下),?我(?:又|还是)?改主意了|(?:wait|hold on)[,.!] i(?:'ve)? changed my mind(?: again)?|(?:please )?leave (?:them )?both alone|(?:please )?(?:don't|do not) (?:|touch|do) either(?: of them)?)[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex ReviseDoubt = new Regex("^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:(?:please )?(?:don't|do not|no need to) (?: (?:it|(?:(?:the|this|that) )?))?|no need for (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?|(?:skip|forget|cancel|drop) (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?|(?:hold off on|instead of|rather than) (?:|[a-z]{2,16}ing) it|(?:先|暂时)?(?:不用|不必|不要|别|甭|不)(?:给|把)?(?:(?:它|)?|[它])(?:了|啦)?|(?:就|先)?(?:算了|不用了))|(?:(?:let's |please )?(?:forget|skip|scratch|never mind|drop|cancel|ignore) (?:that|it|the (?:last|previous) (?:one|request|order|command))|算了|不了|(?:这|那|刚才|刚刚|上)(?:件事儿?|事儿?|个|一句|一条|那个|那条)(?:先)?(?:放一放|搁一搁|搁下|放一下|算了|取消|作废|撤回|不要了)))(?:(?:[,;.!…—]{1,3} ?| but )| and )(?:(?:please |just )? (?:them|those|these|me|us|you)(?: |[.!?]|$)|(?:please |just )? (?:her|him) (?:instead|(?:up|down|in|on|off|back|out|over|away))(?: |[.!?]|$)|(?:还是|改为|换成|改成|改|直接|干脆)?(?:(?:给|把)?(?:[你您我]们?|[他她它]们|双方|两者)|(?:[你您我]们?|[他她它]们|双方|两者))(?:一下|下)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?[.!?]?$|(?:还是|改为|换成|改成|改|直接|干脆)?给[他她](?:一下|下)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?[.!?]?$|(?:换成|改成|改为)[他她](?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?[.!?]?$|(?:还是|改为|换成|改成|改|直接|干脆)?(?:[我他她]|)(?:自己|亲自)?(?:来|去)?(?:改用(?:器|机|仪|工具)|改成|换成|改为|换|改|直接|干脆|还是|就)?(?:你去|麻烦你?|请你?|帮我|替我|你)?(?:先|直接|就)?(?:(?:把|给|将)?(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?))(?:一下|下)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?(?:行吗|好吗|可以吗|好不好|行不行)?[.!?]?$|(?:perhaps|maybe|should i|could i|can i|may i|i (?:might|may|can|could|should|will)|i'll|(?:|he|she|they) (?:said to|suggested i)) (?:please |just |go ahead and )?(?: (?:it|(?:(?:the|this|that) )?)|(?:|[a-z][a-z-]{1,16}) it (?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: instead| right (?:now|away)| straight away| for me)?(?:, please)?[.!?]?$|(?:(?:我||[他她你])(?:说|觉得|打算|可能|也许|应该|想|认为)|也许|可能|或许|要不要)(?:要|会|可以|想|是)?(?:改用(?:器|机|仪|工具)|改成|换成|改为|换|改|直接|干脆|还是|就)?(?:你去|麻烦你?|请你?|帮我|替我|你)?(?:先|直接|就)?(?:(?:把|给|将)?(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?))(?:一下|下)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?[.!?]?$|(?:要不)?(?:它|[给把]?它)(?:或者?|,要不)(?:它|[给把]?它)(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?[.!?]?$|(?:either )? it(?: [a-z]{2,5})? or  it(?: |[.!?]|$)|(?:please |just |go ahead and )?(?: (?:it|(?:(?:the|this|that) )?)|(?:|[a-z][a-z-]{1,16}) it (?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: instead| right (?:now|away)| straight away| for me)?(?:, please)?\\?|(?:改用(?:器|机|仪|工具)|改成|换成|改为|换|改|直接|干脆|还是|就)?(?:你去|麻烦你?|请你?|帮我|替我|你)?(?:先|直接|就)?(?:(?:把|给|将)?(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)|(?:它|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?))(?:一下|下)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?\\?)|^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:please )?(?:don't|do not|no need to)  it(?:(?:[,;.!…—]{1,3} ?| but )| and )(?:please |just )? (?:him|her)|(?:先|暂时)?(?:不用|不必|不要|别|甭|不)(?:(?:给|把)?它|它)了?(?:(?:[,;.!…—]{1,3} ?| but )| and )(?:还是|改为|换成|改成|改|直接|干脆)?(?:把[他她]|[他她]))(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$|^(?!(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!])(?:[a-z][a-z'-]{1,15}|[小老阿][㐀-鿿]{1,2}), ?(?:(?:(?:please )?(?:don't|do not|no need to) (?: (?:it|(?:(?:the|this|that) )?))?|no need for (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?|(?:skip|forget|cancel|drop) (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?|(?:hold off on|instead of|rather than) (?:|[a-z]{2,16}ing) it|(?:先|暂时)?(?:不用|不必|不要|别|甭|不)(?:给|把)?(?:(?:它|)?|[它])(?:了|啦)?|(?:就|先)?(?:算了|不用了))|(?:(?:let's |please )?(?:forget|skip|scratch|never mind|drop|cancel|ignore) (?:that|it|the (?:last|previous) (?:one|request|order|command))|算了|不了|(?:这|那|刚才|刚刚|上)(?:件事儿?|事儿?|个|一句|一条|那个|那条)(?:先)?(?:放一放|搁一搁|搁下|放一下|算了|取消|作废|撤回|不要了)))(?:(?:[,;.!…—]{1,3} ?| but )| and )|^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:(?:make (?:that|it)|switch to|change to|choose|use|do|i mean|i meant) (?:(?:the|this|that) )?(?: instead)?|(?:(?:the|this|that) )?(?: instead|, sorry)|(?:就|还是|请)?(?:换成|改成|换|改为|是|要|选|就选)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)|(?:(?:the|this|that) )?|(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?(?:就好|就行|就够了|就可以了)?(?:吧|呗|了|啦|啊)?)(?:(?:[,;.!…—]{1,3} ?| but )| and )(?:i (?:may|might|could)  (?:(?:the|this|that) )?|我(?:可能|也许|大概)会?(?:给|把)?(?:|))|^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:please )?(?:don't|do not|no need to)  (?:(?:the|this|that) )?(?:, | and )(?:(?:the|this|that) )?|(?:先|暂时)?(?:不用|不必|不要|别|甭|不)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?,(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$|^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:please )?(?:don't|do not|no need to) (?: it)?|no need for (?:a |an |the )?(?:|[a-z]{2,16}ing)(?: it)?) and (?:please |just |go ahead and )?(?: (?:it|(?:(?:the|this|that) )?)|(?:|[a-z][a-z-]{1,16}) it (?:(?:up|down|in|on|off|back|out|over|away)|(?!a (?:little|bit|lot|while|moment)(?:[ ,.!?]|$))(?:some|a|an|the) [a-z][a-z-]{1,16}))(?: instead| right (?:now|away)| straight away| for me)?(?:, please)?(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$|^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:(?:the|this|that) )?(?:'s| is) (?:up next|next(?: in (?:line|the queue))?|the next one)|(?:next in line|next up|the next one) is (?:(?:the|this|that) )?|(?:接下来|下一[个位只])(?:是|轮到)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)(?:(?:[,;.!…—]{1,3} ?| but )(?:them instead|(?:换成|改成|就选)它们吧?|(?:(?:make (?:it|that) )?(?:that one|this one|it|him|her) instead|(?:换成|改成|就选)它吧?)\\?|(?:换成|改成|就选)它吗\\?))?(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$|^(?:(?:|sorry|actually|wait|no|hey|oh|on second thought|好|等等|等下|慢着|不对|哎|啊不)[,.!] ?){0,2}(?:(?:(?:the|this|that) )? and (?:(?:the|this|that) )? are (?:up next|next(?: in (?:line|the queue))?|the next one)|(?:接下来|下一[个位只])(?:是|轮到)(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?和(?:[那这](?:一?[只件个台辆条头盆把张本匹座杯份])?)?)(?:[,;.!…—]{1,3} ?| but )(?:(?:make (?:it|that) )?(?:that one|this one|it|him|her) instead|(?:换成|改成|就选)它吧?)(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|麻烦了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        // Use every registered sense before considering permissions. A
        // missing or contested form never inherits the last operation.
        string ReviseLookup(string a,string b="",string c="",bool compact=false,bool prefix=false)
        {
            string op="";
            foreach (var row in vocabulary)
            {
                string word=row.alias;
                if (compact) word=word.Replace(" ","").Replace("-","");
                if (prefix ? !word.StartsWith(a,StringComparison.Ordinal) : word!=a && word!=b && word!=c) continue;
                if (row.role!=Verb || op!="" && op!=row.key) return "";
                op=row.key;
            }
            return op;
        }

        // The omitted infinitive is evidence for the refusal only. The
        // affirmative predicate must have its own complete registered form.
        string ReviseRejected(string phrase)
        {
            var shortForm=ReviseShort.Match(phrase);
            if (shortForm.Success) return ReviseLookup(shortForm.Groups[1].Value,prefix:true);
            var gerund=ReviseGerund.Match(phrase);
            if (!gerund.Success) return "";
            string word=gerund.Groups[1].Value;
            string root=word.Substring(0,word.Length-3);
            int n=root.Length;
            return ReviseLookup(root,root+"e",root[n-1]==root[n-2] ? root.Substring(0,n-1) : "");
        }

        string ReviseAction(Utterance u,Group positive,Group prior,bool repeat,string offered)
        {
            string op="", accepted="", rejected="", order=positive.Value, old=prior.Value;
            foreach (var act in u.Actions)
            {
                if (act.Ids.Count!=1 || ToneStop.IsMatch(act.Alias)) return "";
                string owner=act.Ids.First();
                if (act.Position>=positive.Index && act.Position<positive.Index+positive.Length)
                {
                    if (op!="" && owner!=op) return "";
                    op=owner;
                    accepted=act.Alias;
                }
                else rejected=owner;
            }
            if (order.IndexOf(" it ",StringComparison.Ordinal)>=0)
            {
                var split=ReviseSplit.Match(order);
                if (split.Success)
                {
                    string stem=split.Groups[1].Value;
                    if (stem[0]==Verb) stem=accepted;
                    string tail=split.Groups[2].Value;
                    string simple=tail.Substring(tail.LastIndexOf(' ')+1);
                    string full=ReviseLookup(stem+" "+simple,stem+" "+tail,stem+" it "+tail);
                    if (full=="" || op!="" && op!=full) return "";
                    op=full;
                }
            }
            if (op=="") return "";
            if (repeat)
            {
                if (rejected=="") rejected=ReviseLookup(old.Substring(old.LastIndexOf(' ')+1).Replace("-",""),compact:true);
                return rejected==op ? op : "";
            }
            if (rejected=="" && (ReviseGerund.IsMatch(old) || ReviseShort.IsMatch(old)))
                return ReviseRejected(old)==offered ? op : "";
            return rejected=="" || rejected==offered ? op : "";
        }

        // A host alias can itself contain the pronoun and conceal a shorter
        // competing operation. Such an alias cannot settle a disagreement.
        bool ReviseEmbedded(Utterance u,string selected)
        {
            foreach (var hit in u.Actions)
            {
                if (!hit.Ids.Contains(selected)) continue;
                string term=hit.Alias;
                string bare=term.Length>2 && term[1]=='它' && "给把将".IndexOf(term[0])>=0 ?
                    term.Substring(2) : term.Replace(" it "," ");
                if (bare==term) continue;
                foreach (var row in vocabulary)
                    if (row.role==Verb && row.alias==bare && row.key!=selected) return true;
            }
            return false;
        }

        Result ReviseTurn(Result seen,Utterance u,string text,TurnContext frame,long tick,string offered,string subject)
        {
            string s=u.Line;
            int n=u.Names.Count, v=u.Actions.Count;
            bool proposed=seen.Route=="preview";
            if (text.Length>160 || s.Length<4 || n>2 || v>3 ||
                n==0 && v==0 && s.IndexOf(" it ",StringComparison.Ordinal)<0 ||
                !proposed && seen.Route!="cancel" && seen.Route!="clarify" && seen.Route!="none" ||
                seen.Reason=="invalid" || seen.Reason=="timeout" || seen.Reason=="continuation" ||
                seen.Reason=="quoted_turn" || s.IndexOf('\0')>=0 || S.ChatQuote.IsMatch(text) ||
                AccountQuotation.IsMatch(text)) return null;
            if ((proposed || seen.Route=="clarify") && ReviseFinal.IsMatch(s))
                return Hold("final_revision_stop","cancel");
            if (proposed && (ReviseDoubt.IsMatch(s) || n==0 && v>=2 && ReviseEmbedded(u,seen.Verb)))
                return Hold("uncertain_revision");

            string id=subject, op=offered;
            bool first=n==2 && ReviseLeft.IsMatch(s);
            if (first || n==2 && ReviseRight.IsMatch(s))
            {
                var declined=u.Names[first ? 1 : 0];
                id=RepairTarget(u.Names[first ? 0 : 1],frame);
                if (!declined.Ids.Contains(subject) || declined.Ids.Contains(id) ||
                    v>0 && (u.Verbs.Count!=1 || !u.Verbs.Contains(offered)))
                    return proposed ? Hold("disputed_subject") : null;
            }
            else if (n>0 && v==0)
            {
                if (n!=1 || !ReviseAgain.IsMatch(s)) return null;
                id=RepairTarget(u.Names[0],frame);
            }
            else
            {
                var match=ReviseBefore.Match(s);
                bool after=false, repeat=false;
                if (!match.Success)
                {
                    match=ReviseAfter.Match(s);
                    after=match.Success;
                }
                if (!match.Success)
                {
                    match=ReviseRepeat.Match(s);
                    repeat=match.Success;
                }
                if (!match.Success) return null;
                if (u.Collision) return proposed ? Hold("ambiguous_revision") : null;
                var positive=match.Groups[after ? 1 : 2];
                var negative=match.Groups[after ? 2 : 1];
                foreach (var named in u.Names)
                {
                    if (named.Position>=positive.Index && named.Position<positive.Index+positive.Length)
                        id=RepairTarget(named,frame);
                    else if (RepairTarget(named,frame)!=subject)
                        // The rejection is about a third object. Leave the
                        // independent instruction to the current-turn parser.
                        return null;
                }
                if (proposed && !repeat && v==2 && u.Verbs.Count==2 && seen.TargetId==id)
                {
                    // An explicit refusal of a different operation does not
                    // revoke an independently grounded positive request.
                    var refused=u.Actions[after ? 1 : 0];
                    if (refused.Position>=negative.Index && refused.Position<negative.Index+negative.Length &&
                        !refused.Ids.Contains(offered) && u.Actions[after ? 0 : 1].Ids.Contains(seen.Verb))
                        return null;
                }
                op=ReviseAction(u,positive,negative,repeat,offered);
            }
            if (id=="" || op=="" || id==subject && op==offered || !HasVerb(op) ||
                proposed && (seen.Verb!=op || seen.TargetId!=id))
                return proposed ? Hold("disputed_revision") : null;
            if (proposed) return null;
            // Bind against the current frame. Nothing from a prior reservation
            // is copied, and a refused binding cannot turn a stop into a choice.
            var fresh=BindEditPair(op,id,"live_revision",text,frame,tick);
            return fresh.Route=="preview" || seen.Route!="cancel" ? fresh : Hold("declined_revision","cancel");
        }

        static readonly Regex SuitableCompleted = new Regex("^(?:,? ?)?(?:(?:(?:(?:昨[天晚日夜儿]|前[天晚夜]|先前|之前|以前|当时|前几天|前阵子|早先|刚刚|刚才|上(?:次|回|周|月|个月|星期|个星期)|那天|早上|今早)(?:[我他她咱]们?|大家|别人|有人|(?:[我他她]的?)?[爸妈爷奶哥姐弟妹叔伯姑姨舅婆]{2}|(?:(?:隔壁|旁边|对面|刚才|刚来的)?[那这](?:俩|一位|两个|几位|几名|几个|群))[㐀-鿿]{1,5})|(?:[我他她咱]们?|大家|别人|有人|(?:[我他她]的?)?[爸妈爷奶哥姐弟妹叔伯姑姨舅婆]{2}|(?:(?:隔壁|旁边|对面|刚才|刚来的)?[那这](?:俩|一位|两个|几位|几名|几个|群))[㐀-鿿]{1,5})(?:昨[天晚日夜儿]|前[天晚夜]|先前|之前|以前|当时|前几天|前阵子|早先|刚刚|刚才|上(?:次|回|周|月|个月|星期|个星期)|那天|早上|今早))(?:(?:悄悄|偷偷|刚刚?|早就|刚才|已经|曾经|居然|竟然|还真|又|也))?|(?:[我他她咱]们?|大家|别人|有人|(?:[我他她]的?)?[爸妈爷奶哥姐弟妹叔伯姑姨舅婆]{2}|(?:(?:隔壁|旁边|对面|刚才|刚来的)?[那这](?:俩|一位|两个|几位|几名|几个|群))[㐀-鿿]{1,5})(?:悄悄|偷偷|刚刚?|早就|刚才|已经|曾经|居然|竟然|还真|又|也))(?:[给替为][你我他她咱]们?)?(?:过了?|了)(?:(?:[一两三四几](?:回|遍|次)|一次又一次))?(?:, ?)?[.!]?$|(?:你|您)们?(?:昨[天晚日夜儿]|前[天晚夜]|先前|之前|以前|当时|前几天|前阵子|早先|刚刚|刚才|上(?:次|回|周|月|个月|星期|个星期)|那天|早上|今早)(?:也|还|就)?(?:帮|替|给)我(?:们)?(?:|[㐀-鿿]{1,4})过(?:一回|一次|一遍)?(?:吗|么|没有|了没|吧)\\?|[你您我他她]们?的?(?!把|来|去|先|帮|替|给|快|要|请|能|在|可以)[㐀-鿿]{1,5}(?:上|下|里|外|旁|内|中)(?:头|面|边)?(?:还|又|好像|怎么|竟然)?(?:沾|挂|粘|黏|贴|洒|落|掉|夹|卡|别|系|留|插|塞|放|装)(?:了|着)一?[个块张件只颗滴点层片把条根份支串]?(?:, ?)?[.!]?$)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableIntervention = new Regex("请|拜托|劳驾|麻烦|赶紧|快点|记得|能不能|要不要|换成|改成|再来|就要|取消|撤[回消销]|收回|作废|不要|不必|不准|不用|先别|别再|算了|等一下|别动|甭",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        // The first live verb may instead be a locative or the first
        // character of a time adverb. Restore only that literal span for
        // this comparison without changing the host parse or pending frame.
        static string SuitableModifier(Utterance u,bool temporal)
        {
            string line=u.Line;
            if (u.Actions.Count==0) return line;
            var first=u.Actions[0];
            if (first.Alias.Length!=1 || "上下里外旁内中".IndexOf(first.Alias[0])<0) return line;
            int at=first.Position;
            if (at<0 || at+1>=line.Length || line[at]!=Verb) return line;
            if (temporal && (first.Alias!="上" || "次回周月个星".IndexOf(line[at+1])<0)) return line;
            return line.Substring(0,at)+first.Alias+line.Substring(at+1);
        }

        static bool SuitableAccount(Utterance u,string text)
        {
            if (text==null || text.Length>120 || u.Actions.Count>2 || u.Line.IndexOf('\0')>=0) return false;
            string line=SuitableModifier(u,false);
            return SuitableCompleted.IsMatch(line) && !SuitableIntervention.IsMatch(text) &&
                !ToneStop.IsMatch(text) && !AccountQuotation.IsMatch(text) &&
                !text.Any(c=>c>=0xe000 && c<=0xe1ff);
        }

        static readonly Regex SuitableHelp = new Regex("^(?:(?:|well|hey|oh|um|uh),? )?(?:(?:(?:(?:please )?(?:can|could|will|would) you (?:please )?|please )?(?:(?:help(?: (?:me|us))?(?: out)?|(?:give|lend) (?:me|us) a hand) with|do something (?:about|with)|take care of|deal with|sort out)|would you mind (?:(?:helping(?: (?:me|us))?|(?:giving|lending) (?:me|us) a hand) with|taking care of)|(?:i|we) (?:need|could (?:really )?use|would like) (?:a hand|(?:some |a little )?help) with|(?:can|could) (?:i|we) get (?:a hand|(?:some |a little )?help) with) (?:(?:the|that|this|my|our) )?|(?:(?:the|that|this|my|our) )?, (?:(?:(?:please )?(?:can|could|will|would) you (?:please )?|please )?(?:(?:help(?: (?:me|us))?(?: out)?|(?:give|lend) (?:me|us) a hand) with|do something (?:about|with)|take care of|deal with|sort out)|would you mind (?:(?:helping(?: (?:me|us))?|(?:giving|lending) (?:me|us) a hand) with|taking care of)|(?:i|we) (?:need|could (?:really )?use|would like) (?:a hand|(?:some |a little )?help) with|(?:can|could) (?:i|we) get (?:a hand|(?:some |a little )?help) with) (?:it|that|this))(?:,? (?:please|thanks|thank you|for me|))?[.?!]?$|^(?:(?:|啊|哎|哦|嗯|那个), ?)?(?:(?:(?:你|您)?(?:可不可以|可以|能不能|能|方便|能否|可否)?(?:(?:[帮替给][我咱]们?|帮忙)|(?:麻烦|请|劳驾|拜托)(?:你|您)?(?:[帮替给][我咱]们?|帮忙)?))(?:(?:处理|照应|照看|照顾|收拾|搞定|弄弄|管管|弄|搞|整|搭把手)(?:一下|下|一下子)?(?:[那这](?:一?[个台件样只份支条本把])?)?(?:那边|这边|那里|这里|这儿|那儿)?|[把将]?(?:[那这](?:一?[个台件样只份支条本把])?)?(?:那边|这边|那里|这里|这儿|那儿)?(?:处理|照应|照看|照顾|收拾|搞定|弄弄|管管|弄|搞|整|搭把手)(?:一下|下|一下子)?)|(?:[那这](?:一?[个台件样只份支条本把])?)?(?:那边|这边|那里|这里|这儿|那儿)?,? ?(?:(?:(?:你|您)?(?:可不可以|可以|能不能|能|方便|能否|可否)?(?:(?:[帮替给][我咱]们?|帮忙)|(?:麻烦|请|劳驾|拜托)(?:你|您)?(?:[帮替给][我咱]们?|帮忙)?))(?:处理|照应|照看|照顾|收拾|搞定|弄弄|管管|弄|搞|整|搭把手)(?:一下|下|一下子)?|(?:你|您)?(?:能|可以|能不能)?搭把手))(?:吧|呗|啊|呀|嘛|呢|吗|么|不|行吗|可以吗|行不行)?(?:,? ?(?:|谢谢|拜托了))?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableProduct = new Regex("^(?:(?:|well|hey|oh|um|uh),? )?(?:i|we)(?: need| want|'d like| would like) an? ([a-z][a-z-]{1,16}) of (?:(?:the|that|this|my|our) )?(?: for (?:my|our|the|a) [a-z-]{1,15}(?: [a-z-]{1,15}){0,2})?(?:,? (?:please|thanks|thank you|for me|))?[.?!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableNominal = new Regex("^(?:(?:|well|hey|oh|um|uh),? )?(?:(?:what(?:'s| was| is) (?:(?:its|his|her|the) name|it called)(?: again)?|what did (?:we|i|you) call it) ?[.…?!,]{1,3} )?(?:(?:please )?(?:|do|try|take|use|choose|pick) (?:(?:this|that) one(?: for me)?[,;.!] )?)?(?:the|that|this) (?:one||(?!(?:time|day|night|week|month|year|morning|evening|afternoon|moment|way|summer|winter|spring|fall|reason) )[a-z][a-z-]{1,14}) (?:(?:(?:that|which) )?(?:(?:i|we|you|they|he|she) (?:just |already |once )?(?:[a-z-]{2,14}ed|saw|chose|met|took|brought|bought|told|lent|left|gave|sent|found|made|wore|heard|got|read|taught|knew|sang|(?:was|were) (?:just |still )?[a-z-]{2,12}ing|)(?: (?:me|you|us|him|her|them))?(?: (?:up|out|off|in|about|away|over|back|at|for|with|to))?(?: (?:earlier(?: today)?|before|yesterday|last (?:time|night|week|month|year)|this (?:morning|afternoon|evening)|(?:a|one|two|three) (?:days?|weeks?|hours?) ago))?(?: (?:at|on|by|in|near) (?:the|my|your|our) [a-z-]{2,15})?)|from (?:earlier(?: today)?|before|yesterday|last (?:time|night|week|month|year)|this (?:morning|afternoon|evening)|(?:a|one|two|three) (?:days?|weeks?|hours?) ago)(?:'s [a-z-]{2,16})?)(?:[,.] (?:(?:what(?:'s| was| is) (?:(?:its|his|her|the) name|it called)(?: again)?|what did (?:we|i|you) call it)|whatever (?:it was called|its name was)|i (?:forget|forgot|can't remember|can't recall) (?:(?:its|the) name|what it's called))|[.!;] (?:please )?(?:|(?:give|make|get|bring|show|send|take|offer)) it(?: (?:a|an|some|the) [a-z-]{2,15}(?: [a-z-]{2,15})?)?)?(?:,? (?:please|thanks|thank you|for me|))?[.?!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableBroken = new Regex("^(?:(?:|well|hey|oh|um|uh),? )?(?:the|that|this) (?:one|) (?:with|for|in|on|from|by|near|under)(?: [a-z][a-z'-]{0,13}){0,5} ?(?:…{1,2}|\\.{2,3}|—) ?(?:(?:oh|um|uh),? )?(?:where(?:'s| is| did| was| are)|what (?:did|is|was)|which (?:is|was|one)|who (?:is|was))(?: [a-z][a-z'-]{0,14}){1,7}\\?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableClassifier = new Regex("^(?:(?:|啊|哎|哦|嗯|那个), ?)?(?:(?:叫(?:啥|什么)(?:名字|名儿)?|名(?:字|儿|称))来着[.?!…]{1,3})?(?:(?:(?:我要|要|就是|就|先|麻烦你?|帮我|请你?|给我|选)?(?:给|把|将|)?)(?:(?:(?:(?:[我你他她咱您]们?|咱俩|咱们俩|我们俩|大伙儿?|大家))?(?:昨[天晚日夜儿]|前[天晚夜]|先前|之前|以前|当时|前几天|前阵子|早先|刚刚|刚才|上(?:次|回|周|月|个月|星期|个星期)|那天|早上|今早))[㐀-鿿]{0,12}的[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种]|[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种](?:[我你他她咱您]们?|咱俩|咱们俩|我们俩|大伙儿?|大家)(?:昨[天晚日夜儿]|前[天晚夜]|先前|之前|以前|当时|前几天|前阵子|早先|刚刚|刚才|上(?:次|回|周|月|个月|星期|个星期)|那天|早上|今早)[㐀-鿿]{1,10}的)?(?:(?:一下|下)?)?(?:, ?(?:(?:你|您)?(?:知道|记得|清楚|还记得)(?:是)?哪一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种](?:吗|么|不)?|(?:(?:叫(?:啥|什么)(?:名字|名儿)?|名(?:字|儿|称))(?:我|我也|我给|我又|我又给|我一时)?(?:忘了|记不清了|没记住|想不起来了)|我(?:一时)?(?:记不住|记不清|没记住|想不起来|忘了)(?:[他她它]的)?(?:叫(?:啥|什么)(?:名字|名儿)?|名(?:字|儿|称))|(?:叫(?:啥|什么)(?:名字|名儿)?|名(?:字|儿|称))来着)))?|(?:就是|就|我要|是)[㐀-鿿]{1,6}的[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种], ?(?:(?:你|您)?(?:知道|记得|清楚|还记得)(?:是)?哪一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种](?:吗|么|不)?|(?:(?:叫(?:啥|什么)(?:名字|名儿)?|名(?:字|儿|称))(?:我|我也|我给|我又|我又给|我一时)?(?:忘了|记不清了|没记住|想不起来了)|我(?:一时)?(?:记不住|记不清|没记住|想不起来|忘了)(?:[他她它]的)?(?:叫(?:啥|什么)(?:名字|名儿)?|名(?:字|儿|称))|(?:叫(?:啥|什么)(?:名字|名儿)?|名(?:字|儿|称))来着)))(?:吧|呗|啊|呀|嘛|呢|吗|么|不|行吗|可以吗|行不行)?(?:,? ?(?:|谢谢|拜托了))?[.!?]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableLapse = new Regex("^(?:(?:[我你他她咱您]们?|咱俩|咱们俩|我们俩|大伙儿?|大家))?(?:昨[天晚日夜儿]|前[天晚夜]|先前|之前|以前|当时|前几天|前阵子|早先|刚刚|刚才|上(?:次|回|周|月|个月|星期|个星期)|那天|早上|今早)[㐀-鿿]{1,6}[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种][吧呀啊]?, ?(?:叫(?:啥|什么)(?:名字|名儿)?|名(?:字|儿|称))我(?:给|也|又|又给|一时)?忘了[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableLapseVeto = new Regex("[别甭取消停等不没勿莫免撤缓作废放弃禁算拒令改换错再先暂搁退删返]|打住|拉倒|住手|收手|到此|[终中]止|下[次回]|留着|待会|回头|忽略|推迟|延期|忘掉|忘[㐀-鿿, ]{1,18}忘",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitablePredicate = new Regex("^(?:(?:|well|hey|oh|um|uh),? )?(?:(?:the|that|this) (?:one||(?!(?:time|day|night|week|month|year|morning|evening|afternoon|moment|way|summer|winter|spring|fall|reason) )[a-z][a-z-]{1,14}) (?:(?:(?:that|which) )?(?:(?:i|we|you|they|he|she) (?:just |already |once )?(?:[a-z-]{2,14}ed|saw|chose|met|took|brought|bought|told|lent|left|gave|sent|found|made|wore|heard|got|read|taught|knew|sang|(?:was|were) (?:just |still )?[a-z-]{2,12}ing|)(?: (?:me|you|us|him|her|them))?(?: (?:up|out|off|in|about|away|over|back|at|for|with|to))?(?: (?:earlier(?: today)?|before|yesterday|last (?:time|night|week|month|year)|this (?:morning|afternoon|evening)|(?:a|one|two|three) (?:days?|weeks?|hours?) ago))?(?: (?:at|on|by|in|near) (?:the|my|your|our) [a-z-]{2,15})?)|from (?:earlier(?: today)?|before|yesterday|last (?:time|night|week|month|year)|this (?:morning|afternoon|evening)|(?:a|one|two|three) (?:days?|weeks?|hours?) ago)(?:'s [a-z-]{2,16})?) (?:was|were|is|are) (?:[a-z-]{2,14}ed|gone|missing|here|there|fine)|(?:that|this) one, (?:(?:i|we|you|they|he|she) (?:just |already |once )?(?:[a-z-]{2,14}ed|saw|chose|met|took|brought|bought|told|lent|left|gave|sent|found|made|wore|heard|got|read|taught|knew|sang|(?:was|were) (?:just |still )?[a-z-]{2,12}ing|)(?: (?:me|you|us|him|her|them))?(?: (?:up|out|off|in|about|away|over|back|at|for|with|to))?(?: (?:earlier(?: today)?|before|yesterday|last (?:time|night|week|month|year)|this (?:morning|afternoon|evening)|(?:a|one|two|three) (?:days?|weeks?|hours?) ago))?(?: (?:at|on|by|in|near) (?:the|my|your|our) [a-z-]{2,15})?))[.!]?$|^(?:(?:|啊|哎|哦|嗯|那个), ?)?(?:(?:(?:(?:(?:[我你他她咱您]们?|咱俩|咱们俩|我们俩|大伙儿?|大家))?(?:昨[天晚日夜儿]|前[天晚夜]|先前|之前|以前|当时|前几天|前阵子|早先|刚刚|刚才|上(?:次|回|周|月|个月|星期|个星期)|那天|早上|今早))[㐀-鿿]{0,12}的[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种]|[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种](?:[我你他她咱您]们?|咱俩|咱们俩|我们俩|大伙儿?|大家)(?:昨[天晚日夜儿]|前[天晚夜]|先前|之前|以前|当时|前几天|前阵子|早先|刚刚|刚才|上(?:次|回|周|月|个月|星期|个星期)|那天|早上|今早)[㐀-鿿]{1,10}的)(?:没问题|没事|[㐀-鿿]{0,6}(?:不见|不着|坏|丢|裂|碎|破)了)|(?:[我你他她咱您]们?|咱俩|咱们俩|我们俩|大伙儿?|大家)(?:昨[天晚日夜儿]|前[天晚夜]|先前|之前|以前|当时|前几天|前阵子|早先|刚刚|刚才|上(?:次|回|周|月|个月|星期|个星期)|那天|早上|今早)[㐀-鿿]{1,6}过[这那]一?[个件台份款支把杯只本条袋套张块盆部辆匹罐样头根座枚双箱瓶卷盘片副种])[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableHabit = new Regex("^(?:(?:|well|hey|oh|um|uh),? )?(?:(?:do|did|have) )?you (?:ever|usually|sometimes|always) (?:get|feel|felt|miss|like|wish|wonder|dream|think|worry|mind|enjoy|hate|love)(?: [a-z][a-z'-]{0,16}){1,7}(?:, )?\\?$|^(?:(?:|啊|哎|哦|嗯|那个), ?)?你(?:以前|平时|有时|有时候|偶尔|经常|从前|通常)(?:也|还)?会(?:不会)?(?:想|觉得|担心|紧张|害怕|喜欢|梦见|惦记|晕)[㐀-鿿]{0,9}(?:吗|么|不)?\\?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableReferent = new Regex("(?:^| )(?:the one|ones?|that|this|these|those|anything|which|it|them|instead|rather|now|please|change|go ahead|can you|could you)(?:$|[ ,.?!])|[这那哪它换改]|现在|帮我|麻烦|请",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex SuitableBarrier = new Regex("(?:^|[ ,.])(?:never|not|no|don't|do not|wait|cancel|stop|ignore|disregard|scratch|hold off|later|instead|rather|maybe|might|if|would have)(?:$|[ ,.?!])|别|甭|不用|不必|不要|不需要|先不|没让|没说|不想|不许|不能再|不准|免了|撤[销消回]|取消|作废|算了|收回|改成|换成|如果|要是|假如|或许|可能|也许",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));

        // A requested result must occur as the noun of a registered action.
        // This is only evidence of a missing distinction on a shared name.
        bool SuitableResult(string line)
        {
            var match=SuitableProduct.Match(line);
            if (!match.Success) return false;
            string noun=" "+match.Groups[1].Value;
            foreach (var word in vocabulary)
                if (word.role==Verb && word.alias.EndsWith(noun,StringComparison.Ordinal))
                    return true;
            return false;
        }

        Result SuitableTurn(Result shown, Utterance u, string text, string offered, string subject)
        {
            if (text==null || text.Length>160 || u.Names.Count>1 || u.Actions.Count>2 ||
                u.Line.IndexOf('\0')>=0) return null;
            string line=SuitableModifier(u,true);
            int n=u.Names.Count, v=u.Actions.Count-(line==u.Line ? 0 : 1);
            if (v>1) return null;
            string reason=null, route="clarify";
            if ((shown.Route=="none" || (shown.Route=="cancel" && shown.Reason=="interruption")) &&
                offered!="" && subject=="" && n==0 && u.Actions.Count==0 && text==line && line.Contains("忘了") &&
                SuitableLapse.IsMatch(line))
            {
                // A blocked memory lapse must not re-enter as a relative clause.
                if (SuitableLapseVeto.IsMatch(line)) return null;
                reason="need_distinction";
            }
            else if (shown.Route=="none")
            {
                switch (shown.Reason)
                {
                    case "conversation": case "factual": case "reported": case "reported_speech":
                    case "attributed": case "statement": case "description": case "no_action":
                    case "clause_report": case "question": case "question_scope":
                    case "reported_context": case "outside_scope": case "no_target": case "information": break;
                    default: return null;
                }
                if (n==1 && v==0 && SuitableHelp.IsMatch(line))
                    reason="which_action";
                else if (n==1 && v==0 && u.Names[0].Ids.Count>1 && line.Contains(" of ") &&
                    SuitableResult(line)) reason="need_distinction";
                else
                {
                    if (offered=="" || subject!="" || (n!=0 && u.Names[0].Ids.Count<2)) return null;
                    bool match=(line.Contains("那") || line.Contains("这")) ?
                        SuitableClassifier.IsMatch(line) :
                        line.Contains(" ") && (SuitableNominal.IsMatch(line) ||
                            (line.IndexOf('?')>=0 && SuitableBroken.IsMatch(line)));
                    if (!match) return null;
                    reason="need_distinction";
                }
            }
            else if (shown.Route=="clarify" && offered!="" && n==0 && v==0)
            {
                switch (shown.Reason)
                {
                    case "unspecified": case "pending_choice": case "no_target":
                    case "needs_target": case "incomplete_request": case "reference":
                    case "unresolved_modifier": case "outside_scope": break;
                    default: return null;
                }
                if (line.EndsWith("?",StringComparison.Ordinal) && SuitableHabit.IsMatch(line) &&
                    !SuitableReferent.IsMatch(line)) reason="personal_aside";
                else if (SuitablePredicate.IsMatch(line)) reason="observation";
                else return null;
                route="none";
            }
            else return null;
            if ((offered!="" && !HasVerb(offered)) ||
                SuitableBarrier.IsMatch(text) || ToneStop.IsMatch(text) || S.ChatQuote.IsMatch(text) ||
                AccountQuotation.IsMatch(text) || text.Any(c=>c>=0xe000 && c<=0xe1ff)) return null;
            // These reasons close the old topic, even on clarification.
            return Hold(reason,route);
        }

        static readonly Regex RebaseCue = new Regex("rather |sooner |prefer to |leave |stay |remain |keep |one |instead|second thought|actually|(?:no|wait|sorry|oops|mistake|misspoke|mean)[,.!…—;:]|改|换|的是|[反错岔串混]了|不对|先不|不用|不要|别|甭",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseSource = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:(?:please|just|go ahead and) )? (?:of |on )?(?:(?:the|this|that) )?(?:,? )?|(?:快点?|赶紧|麻烦你?|请你?|帮我|替我|你先)?(?:[给把将让]?(?:[那这](?:一?[个件台张只条把座辆份])?)?|(?:[那这](?:一?[个件台张只条把座辆份])?)?)(?:上|下|起|过)?[来去]?(?:一下|下|一点儿?|点儿?)?(?:就好|就行|就够了)?(?:吧|呗|啦|啊)?)(?: ?[,;.!…—:]{1,3} ?)(?:(?:no|sorry|oops|wait|no wait|i mean|my mistake|i misspoke|on second thought)(?: ?[,;.!…—:]{1,3} ?)|(?:actually,? )?(?:i'd|i would) (?:rather|sooner) (?:you |have you )|(?:哎呀?|呀|啊|哎哟)?(?:我(?:刚刚?|刚才)?)?(?:[说喊讲弄搞记叫][反错岔串混]了|不对|说反啦)(?: ?[,;.!…—:]{1,3} ?))",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseOtherActor = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:please|just|go ahead and) )? (?:of |on )?(?:(?:the|this|that) )?(?:,? )?(?: ?[,;.!…—:]{1,3} ?)(?:actually,? )?(?:i'd|i would) (?:rather|sooner) ",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseActionPattern = new Regex("^(?:(?:please|just|go ahead and) )?(|[a-z][a-z-]{1,19})((?: (?:a|an|the|some) (?:|[a-z][a-z-]{1,19})))? (of )?(it|them)(?: ((?:up|down|out|in|back|off|on|over|away)))?(?: instead| right now| for me| for us)?(?:(?: ?[,;.!…—:]{1,3} ?)(?:i|we) (?:need|want|have) to (?:check|verify|compare|see|hear|inspect) (?:the|its|our) (?!stop|cancel|delay|pause|wait|hold|end)[a-z-]{2,20})?(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseEcho = new Regex("^(?:改成?|换成?|先|还是|直接|就)?(?:[给把]?它|它?)(?:一下|下|一点儿?|点儿?)?(?:就好|就行|就够了)?(?:吧|呗|啦|啊)?(?:(?: ?[,;.!…—:]{1,3} ?)(?:改成?|换成?|先|还是|直接|就)?(?:[给把]?它|它?)(?:一下|下|一点儿?|点儿?)?(?:就好|就行|就够了)?(?:吧|呗|啦|啊)?)?(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseAnchor = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:(?:the|this|that) )? (?:can|could|should) (?:stay|remain)|(?:please )?(?:leave|keep) (?:(?:the|this|that) )?) (?:there|alone|as is|as it is|where it is|in place|untouched)(?:(?: ?[,;.!…—:]{1,3} ?)(?:(?:and|but|then) )?| (?:and|but) )(?:it's |it is |it was |(?:what )?i (?:mean|meant|want|need) (?:is )?)?(?:(?:the|that|this) )?([a-z][a-z-]{1,19}) one(?: (?:that )?i (?:mean|meant|want|wanted)| instead| after all)?(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseGroup = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:the )?other (?: ?[,;.!…—:]{1,3} ?)(?:(?:oops|sorry|i mean)(?: ?[,;.!…—:]{1,3} ?))?(?:it's |it is |it was |(?:what )?i (?:mean|meant|want|need) (?:is )?)?(?:(?:the|that|this) )?([a-z][a-z-]{1,19}) one(?: (?:that )?i (?:mean|meant|want|wanted)| instead| after all)?(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebasePrefer = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:the|that|this) )?([a-z][a-z-]{1,19}) one (?:would|will) (?:work better|be (?:better|more (?:useful|helpful|suitable|practical)))(?:,? (?:actually|instead|after all|on second thought))(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseStale = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:(?:the|this|that) )? (?:can|could|should) (?:stay|remain)|(?:please )?(?:leave|keep) (?:(?:the|this|that) )?) (?:there|alone|as is|as it is|where it is|in place|untouched)(?:(?: ?[,;.!…—:]{1,3} ?)(?:(?:and|but|then) )?| (?:and|but) )(?:(?:it's|it is|it was) |(?:what )?i (?:mean|meant|want|need) )",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseEndStop = new Regex("(?: ?[,;.!…—:]{1,3} ?)(?:(?:这|那)?(?:两[个件样条]?都|全都|都|统统)(?:先)?(?:不要|不用|不必|别|甭)(?:再)?(?:|动|弄|做|管)了?|(?:please )?(?:cancel both|leave (?:them )?both alone|(?:don't|do not) (?:|do|touch) either(?: of them)?))(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseReported = new Regex("(?:^|[ ,.!;:])(?:[a-z'-]{2,18}|) (?:asks?|asked|says?|said|wrote|suggested|told me)(?:[ ,.!;:]|$)|(?:[他她你人]|)(?:们|刚才|刚刚)?(?:说|喊|讲|写)|(?:说|喊|写着)[:，,]",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseChoose = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:on second thought|on reflection|i changed my mind)(?: ?[,;.!…—:]{1,3} ?)(?:let's |please )?(?:go (?:for|with)|choose|make (?:it|that)|use|pick) (?:(?:the|this|that) )?(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$|(?:can|could|shall) we (?:make (?:it|that)|go (?:for|with)|use|pick) (?:(?:the|this|that) )?(?: instead| in its place| instead please)\\?$)",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseLater = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:[那这](?:一?[个件台张只条把座辆份])?)?(?:先|暂时)?(?:放着|留着|搁着|别动|不用动|放一边|放在一边|算了)|(?:我)?(?:刚刚?|刚才)?(?:说|喊|叫)(?:的是)?(?:[那这](?:一?[个件台张只条把座辆份])?)?(?:来着|吗)[?])(?:(?: ?[,;.!…—:]{1,3} ?)|(?<=\\?))(?:换成?|改成?|换为|改为|(?:我)?(?:要|想要|说|指|选|找)的是|(?:这次|这回|这趟|现在|今天)(?:我|咱们?|我们)?(?:要|想|该|得)(?:选|拿|带|用|找|带走|带上)的是)(?:[那这](?:一?[个件台张只条把座辆份])?)?(?:一下|下|一点儿?|点儿?)?(?:就好|就行|就够了)?(?:吧|呗|啦|啊)?(?:(?: ?[,;.!…—:]{1,3} ?)(?:得|要|还得|还要)(?:留着|保留|藏着|收着|放着|留到最后))?(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseEarlier = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:换成?|改成?|换为|改为|(?:我)?(?:要|想要|说|指|选|找)的是|(?:这次|这回|这趟|现在|今天)(?:我|咱们?|我们)?(?:要|想|该|得)(?:选|拿|带|用|找|带走|带上)的是)(?:[那这](?:一?[个件台张只条把座辆份])?)?(?:一下|下|一点儿?|点儿?)?(?:就好|就行|就够了)?(?:吧|呗|啦|啊)?(?: ?[,;.!…—:]{1,3} ?)(?:[那这](?:一?[个件台张只条把座辆份])?)?(?:(?:那边|的话|这边)?我(?:自己|亲自)?来|(?:的(?:位置|状态|高度|样子))?(?:已经|现在)?(?:刚好|正好|刚刚好|合适|够了|没问题|不用动了))|(?:the )?same (?:move|action|thing|step|operation|treatment)(?:(?: ?[,;.!…—:]{1,3} ?)(?:(?:and|but|then) )?| (?:and|but) )(?:with|on|for|to) (?:(?:the|this|that) )? (?:instead of|rather than|in place of) (?:(?:the|this|that) )?)(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseNewPair = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:(?:(?:the|this|that) )? (?:can|could|should) (?:stay|remain)|(?:please )?(?:leave|keep) (?:(?:the|this|that) )?) (?:there|alone|as is|as it is|where it is|in place|untouched)(?:(?: ?[,;.!…—:]{1,3} ?)(?:(?:and|but|then) )?| (?:and|but) )(?:(?:please|just|go ahead and) )? (?:of |on )?(?:(?:the|this|that) )?(?: instead| for me| for us)?|(?:先|暂时)?(?:别|不必|不用|不要|甭|不)(?:再)?(?:[管动碰]?(?:(?:[那这](?:一?[个件台张只条把座辆份])?)?|那个|这个|它|(?![停等别不甭先我你他她它或再才后撤取])[㐀-鿿]{1,4})|)了?(?: ?[,;.!…—:]{1,3} ?)(?:换成?|改成?|换为|改为|改用|改试试|改试一下|改去|还是)(?:请你?|你去|帮我|替我|给我)?(?:[把给将让]?(?:[那这](?:一?[个件台张只条把座辆份])?)?|(?:[那这](?:一?[个件台张只条把座辆份])?)?)(?:一下|下|一点儿?|点儿?)?(?:就好|就行|就够了)?(?:吧|呗|啦|啊)?)(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebasePronoun = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:(?:(?:better|best) to |let's |please )?(?:leave|keep) it (?:there|in place|where it is|as is|as it is)(?:(?: ?[,;.!…—:]{1,3} ?)(?:(?:and|but|then) )?| (?:and|but) )(?:(?:please|just|go ahead and) )? it(?: ((?:up|down|out|in|back|off|on|over|away)))?(?: instead)?|(?:先|暂时)?(?:别|不必|不用|不要|甭|不)(?:再)?(?:[管动碰]?(?:(?:[那这](?:一?[个件台张只条把座辆份])?)?|那个|这个|它|(?![停等别不甭先我你他她它或再才后撤取])[㐀-鿿]{1,4})|)了?(?: ?[,;.!…—:]{1,3} ?)(?:连|和|带上)(?![停等别不甭先我你他她它或再才后撤取])[㐀-鿿]{1,4}一起(?:[给把]它|它)(?:一下|下|一点儿?|点儿?)?(?:就好|就行|就够了)?(?:吧|呗|啦|啊)?)(?:,? (?:please|thanks|thank you|)|,?(?:谢谢|拜托了|))?[.!]?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseNominal = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(?:i'd|i would) (?:sooner|rather|prefer to) have((?: (?:a|an|the|some) (?:|[a-z][a-z-]{1,19}))) of it(?: as it is| as is| right now)?(?: ?[,;.!…—:]{1,3} ?)(?:can|could|will|would) you (?:please |just )?(|[a-z][a-z-]{1,19}) one(?: instead| in its place| instead please)\\?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseGerund = new Regex("^(?:(?:|oh|hey|sorry|actually|oops|抱歉|哎呀?|不好意思)(?: ?[,;.!…—:]{1,3} ?))?(|[a-z][a-z-]{1,17}ing) it (?:will|would|should) (?:do|be enough|be fine|be better)(?: ?[,;.!…—:]{1,3} ?)(?:can|could|will|would) you (?:please |just )?do (?:that|it)(?: instead| in its place| instead please)\\?$",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Regex RebaseDanger = new Regex("(?:^|[ ,.!?…—;:])(?:cancel|stop|pause|abort|never mind|nevermind|withdraw|don't|do not|not|never|except|unless|until|maybe|perhaps|later|if|either|both|or)(?:$|[ ,.!?…—;:])|取消|撤[销回]|算了吧|停[手下]|都(?:别|不要|不用)|等等|等一下|要是|如果|也许|可能|或者",
            RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(20));
        static readonly Dictionary<string,string> RebasePast =
            new Dictionary<string,string>(StringComparer.Ordinal) { ["bent"]="bend", ["brought"]="bring", ["broke"]="break", ["built"]="build", ["bought"]="buy", ["caught"]="catch", ["chose"]="choose", ["drew"]="draw", ["drove"]="drive", ["dug"]="dig", ["fed"]="feed", ["fell"]="fall", ["flew"]="fly", ["gave"]="give", ["got"]="get", ["grew"]="grow", ["held"]="hold", ["hid"]="hide", ["hung"]="hang", ["kept"]="keep", ["left"]="leave", ["lit"]="light", ["made"]="make", ["put"]="put", ["ran"]="run", ["rode"]="ride", ["sent"]="send", ["set"]="set", ["shot"]="shoot", ["shut"]="shut", ["spoke"]="speak", ["spun"]="spin", ["stood"]="stand", ["swept"]="sweep", ["swung"]="swing", ["threw"]="throw", ["took"]="take", ["wore"]="wear", ["wound"]="wind", ["wrote"]="write" };

        // Licensing an omitted noun requires a shared head, a different
        // visible owner of the complete name and no unresolved public
        // alternatives. Never eliminate a competing sense by permissions.
        string RebaseOne(TurnContext frame,string from,string modifier,Span group)
        {
            var original=frame.Items.FirstOrDefault(it=>it.Id==from);
            if (original==null || group!=null && !group.Ids.Contains(from)) return "";
            string prefix=modifier+" ", owner="";
            ObservedItem selected=null;
            foreach (var item in frame.Items)
            {
                foreach (string name in item.PublicNames)
                {
                    if (!name.StartsWith(prefix,StringComparison.Ordinal)) continue;
                    if (owner!="" && owner!=item.Id || item.Id==from) return "";
                    owner=item.Id;
                    string head=name.Substring(prefix.Length);
                    if (head=="" || !item.PublicNames.Contains(head) || !original.PublicNames.Contains(head)) continue;
                    if (group!=null && (group.Alias!=head || !group.Ids.Contains(item.Id))) continue;
                    selected=item;
                }
            }
            return selected!=null && glossary.ConfirmsPrefix(prefix,selected.PublicNames) ? selected.Id : "";
        }

        // An inflection or a displaced complement only suggests spellings.
        // Require agreement among all exact registered readings of them.
        string RebaseForm(string word,string complement,bool of,string particle)
        {
            var stems=new HashSet<string>(StringComparer.Ordinal) { word };
            if (RebasePast.TryGetValue(word,out string stem)) stems.Add(stem);
            else if (word.Length>=5 && word.EndsWith("ing",StringComparison.Ordinal) ||
                word.Length>=4 && word.EndsWith("ed",StringComparison.Ordinal))
            {
                stem=word.Substring(0,word.Length-(word.EndsWith("ing",StringComparison.Ordinal) ? 3 : 2));
                stems.Add(stem);
                stems.Add(stem+"e");
                int last=stem.Length-1;
                if (stem[last]==stem[last-1]) stems.Add(stem.Substring(0,last));
                if (stem[last]=='i') stems.Add(stem.Substring(0,last)+"y");
            }
            var forms=new HashSet<string>(StringComparer.Ordinal);
            foreach (string root in stems)
            {
                string full=root+complement;
                if (particle!="")
                {
                    forms.Add(full+" "+particle);
                    forms.Add(full+" it "+particle);
                }
                else
                {
                    forms.Add(full);
                    if (of) forms.Add(full+" of");
                }
            }
            string op="";
            foreach (var row in vocabulary)
            {
                if (!forms.Contains(row.alias)) continue;
                if (row.role!=Verb || op!="" && op!=row.key || ToneStop.IsMatch(row.alias)) return "";
                op=row.key;
            }
            return op;
        }

        string RebaseAction(Utterance u,int start,Match correction)
        {
            if (correction.Success)
            {
                var g=correction.Groups;
                if (g[4].Value=="them")
                {
                    string noun=u.Names[0].Alias;
                    if (!noun.EndsWith("s",StringComparison.Ordinal) || noun.EndsWith("ss",StringComparison.Ordinal)) return "";
                }
                string head=g[1].Value;
                string tail=g[2].Value;
                bool marked=head[0]==Verb, nominal=tail.IndexOf(Verb)>=0;
                if (u.Actions.Count!=(marked ? 2 : 1)+(nominal ? 1 : 0)) return "";
                if (marked) head=u.Actions[1].Alias;
                if (nominal) tail=tail.Replace(Verb.ToString(),u.Actions.Last().Alias);
                string op=RebaseForm(head,tail,g[3].Success,g[5].Value);
                return u.Actions.Skip(1).All(act=>act.Ids.Contains(op)) ? op : "";
            }
            if (!RebaseEcho.IsMatch(u.Line.Substring(start))) return "";
            string repeated="";
            foreach (var act in u.Actions)
            {
                if (act.Position<start) continue;
                string op=Guard15Action(act);
                if (op=="" || repeated!="" && op!=repeated) return "";
                repeated=op;
            }
            return repeated;
        }

        // A discarded slot must not be resurrected when the new reading
        // lacks support. All successful changes get a fresh live receipt.
        Result RebaseTurn(Result shown,Utterance u,string text,TurnContext frame,long tick,
            string offered,string subject)
        {
            string line=u.Line;
            int n=u.Names.Count,v=u.Actions.Count;
            bool proposed=shown.Route=="preview";
            Result Unproved() => proposed ? Hold("unproved_change") : null;
            if (text.Length>160 || n>3 || v>3 || line.IndexOf('\0')>=0 ||
                !proposed && shown.Route!="clarify" && shown.Route!="cancel" && shown.Route!="none" ||
                shown.Reason=="timeout" || shown.Reason=="invalid" || shown.Reason=="stale" ||
                shown.Reason=="continuation" || shown.Reason=="quoted_turn" || shown.Reason=="alias_collision" ||
                S.ChatQuote.IsMatch(text) || AccountQuotation.IsMatch(text)) return null;

            if ((proposed || shown.Route=="clarify") && (n>1 || v>1 || subject!="") &&
                RebaseEndStop.IsMatch(line) && !RebaseReported.IsMatch(line)) return Hold("group_withdrawal","cancel");
            string id="", op="", obsolete="";
            Match source;
            if (n==1 && v>=1 && (source=RebaseSource.Match(line)).Success)
            {
                id=RepairTarget(u.Names[0],frame);
                obsolete=Guard15Action(u.Actions[0]);
                int start=source.Length;
                op=RebaseAction(u,start,RebaseActionPattern.Match(line.Substring(start)));
                if (obsolete=="" || op==obsolete || op=="")
                    return proposed && shown.Verb==obsolete && shown.TargetId==id ? Unproved() : null;
            }
            else if (proposed && n>0 && v>0 && u.Names[0].Ids.Contains(shown.TargetId) &&
                u.Actions[0].Ids.Contains(shown.Verb) && RebaseOtherActor.IsMatch(line))
                return Unproved();
            else if (n>0 && v>0 && RebaseNewPair.IsMatch(line))
            {
                id=RepairTarget(u.Names[n-1],frame);
                if (n>1)
                {
                    obsolete=RepairTarget(u.Names[0],frame);
                    if (obsolete=="" || obsolete==id || subject!="" && obsolete!=subject && id!=subject)
                        return Unproved();
                }
                op=Guard15Action(u.Actions[v-1]);
            }
            else if (n==0 && subject!="")
            {
                id=subject;
                var match=RebasePronoun.Match(line);
                if (match.Success)
                {
                    if (v==0) return Unproved();
                    var accepted=u.Actions[v-1];
                    op=Guard15Action(accepted);
                    if (match.Groups[1].Success && !AmendParticle(accepted.Alias,match.Groups[1].Value,op))
                        return Unproved();
                }
                else if ((match=RebaseNominal.Match(line)).Success)
                {
                    string word=match.Groups[2].Value;
                    string tail=match.Groups[1].Value;
                    if (word[0]==Verb) word=u.Actions.Last().Alias;
                    if (tail.IndexOf(Verb)>=0) tail=tail.Replace(Verb.ToString(),u.Actions[0].Alias);
                    op=RebaseForm(word,tail,true,"");
                    if (u.Actions.Any(act=>!act.Ids.Contains(op))) return Unproved();
                }
                else if ((match=RebaseGerund.Match(line)).Success)
                {
                    string word=match.Groups[1].Value;
                    op=RebaseForm(word[0]==Verb ? u.Actions[0].Alias : word,"",false,"");
                    if (v>0 && !u.Actions[0].Ids.Contains(op)) return Unproved();
                }
                else
                {
                    match=RebasePrefer.Match(line);
                    if (!match.Success) return null;
                    op=offered;
                    id=RebaseOne(frame,subject,match.Groups[1].Value,null);
                }
                if (id==subject && op==offered) return Unproved();
            }
            else if (v==0 && n>0)
            {
                op=offered;
                Match shortName;
                if (n==1 && (shortName=RebaseAnchor.Match(line)).Success)
                {
                    obsolete=RepairTarget(u.Names[0],frame);
                    if (subject!="" && subject!=obsolete) return Unproved();
                    id=RebaseOne(frame,obsolete,shortName.Groups[1].Value,null);
                }
                else if (n==1 && (shortName=RebaseGroup.Match(line)).Success)
                    id=RebaseOne(frame,subject,shortName.Groups[1].Value,u.Names[0]);
                else if (n==1 && subject!="" && RebaseChoose.IsMatch(line))
                    id=RepairTarget(u.Names[0],frame);
                else if (n>=2 && RebaseLater.IsMatch(line) || n==2 && RebaseEarlier.IsMatch(line))
                {
                    int index=RebaseLater.IsMatch(line) ? 1 : 0;
                    id=RepairTarget(u.Names[index],frame);
                    obsolete=RepairTarget(u.Names[1-index],frame);
                    if (obsolete=="" || obsolete==id || subject!="" && obsolete!=subject ||
                        n==3 && (!u.Names[2].Ids.Contains(obsolete) || u.Names[2].Ids.Contains(id)))
                        return Unproved();
                }
                else return proposed && RebaseStale.IsMatch(line) && u.Names[0].Ids.Contains(shown.TargetId) ?
                    Unproved() : null;
                if (id==subject) return Unproved();
            }
            else return null;

            if (id=="" || op=="" || !HasVerb(op) || RebaseDanger.IsMatch(text) ||
                u.Actions.Any(act=>act.Ids.Count!=1 || ToneStop.IsMatch(act.Alias)) ||
                u.Names.Any(hit=>ToneStop.IsMatch(hit.Alias)) || glossary.Missing(text,frame)) return Unproved();
            if (proposed && shown.Verb==op && shown.TargetId==id) return null;
            foreach (var item in frame.Items)
            {
                if (item.Id!=id || !item.Verbs.Contains(op)) continue;
                var fresh=live.Ask(item.Label,frame,tick,op);
                if (fresh.Reason=="timeout" || fresh.Reason=="invalid" || fresh.Route=="stale")
                    return new Result(fresh);
                if (fresh.Route=="preview" && fresh.Verb==op && fresh.TargetId==id)
                    return new Result(fresh,"rebound_request");
                return Hold("unconfirmed_change",shown.Route=="cancel" ? "cancel" : "clarify");
            }
            return Unproved();
        }

        Result Reconcile(Result shown, Utterance u, string text, TurnContext frame,
            long tick, string offered, string subject)
        {
            if (glossary==null || text.Length>160 || shown.Reason=="missing_selection" ||
                shown.Reason=="timeout" || shown.Reason=="quoted_turn" || shown.Reason=="invalid" ||
                shown.Reason=="listener_unknown" || shown.Reason=="stale") return shown;
            var amended=RevisionUpdate(shown,u,text,frame,tick,offered,subject);
            if (amended!=null) return amended;
            if (TemporalReport(shown,u,offered)) return Hold("speaker_report","none");
            var account = SpeechAccount(shown,u,text,frame,tick,offered,subject);
            if (account != null) return account;
            var attribution=WhoActs(shown,u,text,frame,tick,subject);
            if (attribution!=null) return attribution;
            if (shown.Route=="preview" && u.Actions.Count==1 && u.Names.Count==1 &&
                u.Actions[0].Alias.Contains(" it ") && AmbiguousPhrase(u.Actions[0].Alias))
                return Hold("ambiguous_predicate");
            if (shown.Reason=="no_target" && offered!="" && subject!="" && u.Actions.Count==0 && u.Names.Count==0)
            {
                var matched=Pred13Request(u,text,frame,tick,offered,subject);
                if (matched!=null) return matched;
            }
            if (shown.Route=="preview" && offered=="" && u.Actions.Count<=1 &&
                    u.Line.IndexOf(',')<0 && u.Line.IndexOf('.')<0)
                return shown;
            return NewInstruction(shown,u,text,frame,tick,offered,subject) ?? shown;
        }

        Result NewInstruction(Result shown, Utterance u, string text, TurnContext frame,
            long tick, string offered, string subject)
        {
            string s=u.Line;
            if (u.Collision || s.Length>104 || s.Length<4 || s.IndexOf('\0')>=0 ||
                S.ChatQuote.IsMatch(text) || u.Names.Count>2 || u.Actions.Count>3) return null;
            int n=u.Names.Count, v=u.Actions.Count;
            bool given=offered!="", pending=given && subject!="";
            if (RewriteNoRecovery.IsMatch(s) && !(n==1 && v>=1 && RewriteRepair.IsMatch(s))) return null;
            bool edit=RewriteChange.IsMatch(s);
            if (edit && n==0 && pending && v>=1 && v<=2 &&
                u.Actions[0].Ids.Count==1 && RewriteVerbEdit.Match(s) is { Success:true } turn)
            {
                string op=u.Actions[0].Ids.First();
                if (op!=offered && (v==2 ? u.Actions[1].Ids.Count==1 && u.Actions[1].Ids.Contains(offered) :
                    PriorOnly(turn.Groups[1].Value,offered,op)))
                    return BindEditPair(op,subject,"replaced_predicate",text,frame,tick);
                return null;
            }
            if (edit && n==1 && v>=1 && RewriteRepair.Match(s) is { Success:true } revised)
            {
                string change=revised.Groups[1].Value.Trim();
                string id=RepairTarget(u.Names[0],frame);
                string prior=u.Actions[0].Ids.Count==1 ? u.Actions[0].Ids.First() : "";
                if (id!="" && prior!="")
                {
                    if (v>1 && u.Actions[1].Ids.Count==1)
                    {
                        string op=u.Actions[1].Ids.First();
                        int comma=change.IndexOf(',');
                        if (comma>0 && op!=prior && RewriteVerbOnly.IsMatch(change.Substring(0,comma)))
                        {
                            var tail=RewriteRejected.Match(change.Substring(comma+1));
                            if (tail.Success && (v==3 ? u.Actions[2].Ids.Count==1 && u.Actions[2].Ids.Contains(prior) :
                                PriorOnly(tail.Groups[1].Value,prior,op)))
                                return BindEditPair(op,id,"replaced_predicate",text,frame,tick);
                        }
                    }
                    else if (!RewriteBarrier.IsMatch(change) && !RewriteHazard.IsMatch(change) &&
                        RewriteOwner.IsMatch(change) && !RewriteAmbiguous.IsMatch(change))
                    {
                        string op=Predicate(RewriteOwner.Replace(change,Item.ToString(),1));
                        if (op!="" && op!=prior) return BindEditPair(op,id,"repaired_action",text,frame,tick);
                    }
                }
                if (shown.Route=="preview" && shown.Verb==prior && v==1)
                    return Hold("verify_replacement");
            }
            if (edit && v==0 && n<=1 && RewritePlan.Match(s) is { Success:true } plan)
            {
                string clause=plan.Groups[1].Value.Trim();
                if (!RewriteEmpty.IsMatch(clause))
                {
                    bool attached=n==1;
                    string id=attached ? RepairTarget(u.Names[0],frame) : pending ? subject : "";
                    if (id!="" && !RewriteBarrier.IsMatch(clause) && !RewriteHazard.IsMatch(clause))
                    {
                        var why=RewriteReason.Match(clause);
                        string body=why.Success ? clause.Substring(0,why.Index) : clause;
                        if (!attached && RewriteOwner.IsMatch(body) && !RewriteAmbiguous.IsMatch(body))
                            body=RewriteOwner.Replace(body,Item.ToString(),1);
                        string op=Predicate(body);
                        if (op!="") return BindEditPair(op,id,"new_predicate",text,frame,tick);
                    }
                    if (pending && shown.Route=="preview" && shown.Verb==offered &&
                        RewritePredicatePrefix.IsMatch(clause) && !RewriteFixed.IsMatch(clause))
                        return Hold("verify_replacement");
                }
            }
            if (shown.Route=="preview") return null;
            if (n==0 && v==0 && pending && RewriteOwner.IsMatch(s) && !RewriteBarrier.IsMatch(s) &&
                !RewriteHazard.IsMatch(s) && !RewriteDeflect.IsMatch(s))
            {
                var split=RewriteSide.Match(s);
                string part=split.Success && RewriteGroundedIntro.IsMatch(s) ? s.Substring(split.Length) : s;
                if (RewriteOwner.IsMatch(part) && !RewriteAmbiguous.IsMatch(part) && RewriteOrdering.IsMatch(part))
                {
                    string op=Predicate(RewriteOwner.Replace(part,Item.ToString(),1));
                    if (op!="" && op!=offered) return BindEditPair(op,subject,"predicate_reference",text,frame,tick);
                }
            }
            if (shown.Route=="cancel") return null;
            if (n==2 && v==0)
            {
                int pick=(RewriteSwitch.IsMatch(s) || RewriteFirstLast.IsMatch(s)) ? 1 :
                    RewriteNewChoice.IsMatch(s) ? 0 : -1;
                string op=given && pick>=0 ? offered : "";
                if (op=="" && RewriteSecond.Match(RewriteSideNote.Replace(s,"",1)) is { Success:true } say &&
                    !RewriteBarrier.IsMatch(say.Groups[1].Value) && !RewriteAside.IsMatch(say.Groups[1].Value))
                {
                    pick=1;
                    op=Predicate(say.Groups[1].Value);
                }
                if (op!="" && u.Names[1-pick].Ids.Count==1)
                {
                    string id=RepairTarget(u.Names[pick],frame);
                    if (id!="" && !u.Names[1-pick].Ids.Contains(id))
                        return BindEditPair(op,id,"amended_target",text,frame,tick);
                }
            }
            if (n==1 && v==0 && given && (RewriteChoice.IsMatch(s) || RewriteOfferOn.IsMatch(s)))
            {
                string id=RepairTarget(u.Names[0],frame);
                if (id!="") return BindEditPair(offered,id,"assigned_target",text,frame,tick);
            }
            var request=RecoverRequest(shown,u,text,frame,tick,offered,subject);
            if (request!=null) return request;
            if (shown.Route=="none" && !RewriteQuery.IsMatch(s) && ((given && RewriteLow.IsMatch(s)) ||
                (given && n==0 && v==0 && RewritePoint.IsMatch(s) && !RewriteDeflect.IsMatch(s)) ||
                (n==1 && v==0 && RewriteUnclear.IsMatch(s) && !RewriteHazard.IsMatch(s.TrimEnd('?')) &&
                    !RewriteAside.IsMatch(s) && !RewriteBarrier.IsMatch(s.TrimEnd('?')))))
                return Hold("incomplete_request");
            if (shown.Route=="clarify" && v<=1 && RewriteSafeFact.IsMatch(s) &&
                !RewritePlease.IsMatch(s) && !RewriteOwner.IsMatch(s)) return Hold("comparison","none");
            return null;
        }

        static int BindSlots(string line, bool change, bool same, bool reply, bool remind)
        {
            if (change && (S.BindRejectSecond0.IsMatch(line) ||
                S.BindRejectSecond1.IsMatch(line) ||
                S.BindRejectSecond2.IsMatch(line) ||
                S.BindRejectSecond3.IsMatch(line) ||
                S.BindRejectSecond4.IsMatch(line))) return 1;
            if (change && (S.BindRejectFirst0.IsMatch(line) ||
                S.BindRejectFirst1.IsMatch(line))) return 3;
            if (change && (S.BindChange0.IsMatch(line) ||
                S.BindChange1.IsMatch(line) ||
                S.BindChange2.IsMatch(line) ||
                S.BindChange3.IsMatch(line))) return 2;
            if (same && (S.BindSameObject0.IsMatch(line) ||
                S.BindSameObject1.IsMatch(line))) return 2;
            if (remind && (S.BindReminder0.IsMatch(line) ||
                S.BindReminder1.IsMatch(line) ||
                S.BindReminder2.IsMatch(line))) return 2;
            if (reply && (S.BindReply0.IsMatch(line) ||
                S.BindReply1.IsMatch(line) ||
                S.BindReply2.IsMatch(line) ||
                S.BindReply3.IsMatch(line))) return 2;
            return 0;
        }

        Result BoundEdit(Utterance u, TurnContext frame, long tick, string prior)
        {
            int n = u.Names.Count, a = u.Actions.Count;
            if (n == 0 || n > 2 || a > 2 || (prior == "" && a == 0) ||
                (prior != "" && !HasVerb(prior)) || u.Line.Length > 160 ||
                u.Actions.Any(v => v.Ids.Count != 1)) return null;
            bool same = n == 2 && u.Names[0].Ids.Count == 1 && u.Names[0].Ids.SetEquals(u.Names[1].Ids);
            int slot = BindSlots(u.Line, n == 2 || a == 2, same, n == 1 && a == 0, n == 1 && a == 1);
            if (slot == 0 || a == 0 && n == 1 && S.ChatReplyNo.IsMatch(u.Line,u.Scan)) return null;
            var pick = u.Names[slot == 1 ? 0 : n-1];
            if (pick.Ids.Count != 1 || glossary.Missing(pick.Alias,frame)) return Hold("missing_selection");
            if (u.Names.Any(s => s.Ids.Count > 1)) return Hold("shared_name");
            bool onlyNegative = a == 1 && (slot == 1 || slot == 3) && S.ChatRejectVerb.IsMatch(u.Line,u.Scan);
            string verb = a == 0 || onlyNegative ? prior : u.Actions[slot == 1 ? 0 : a-1].Ids.First();
            if (verb == "") return Hold("missing_positive_verb");
            if (slot == 1 || slot == 3)
            {
                // Repeating the same tuple under negation withdraws it, even
                // when two different public spellings identify one object.
                var negative = a == 0 ? verb : u.Actions[slot == 1 ? a-1 : 0].Ids.First();
                if ((n == 1 || same) && negative == verb)
                    return Hold("same_assignment","cancel");
            }
            else if (S.ChatNegSuffix.IsMatch(u.Line,u.Scan) && !S.ChatFirmRevision.IsMatch(u.Line,u.Scan))
                return Hold("negated_replacement","cancel");
            return NamedChoice(pick, n == 1 && a < 2 ? "clear_reply" :
                slot == 1 ? "first_affirmed" : "last_affirmed",frame,tick,verb);
        }

        // An absent noun can be located in an abandoned clause by spelling only.
        // It has no ID. It cannot become the selected noun or supply an action.
        static readonly Dictionary<long,long> DialogueAnchors = AnchorTable(new long[]
        {
            63L, 288072046477312L,
            117L, 68720525312L,
            19981L, 71071469568L,
            20002L, 1125899906842624L,
            20018L, 549755813888L,
            20040L, 288072046477312L,
            20250L, 8796093022208L,
            20572L, 2350383104L,
            20808L, 2147483648L,
            20851L, 1024L,
            20877L, 1125902054328320L,
            20934L, 32L,
            21035L, 16579139616L,
            21453L, 549755813888L,
            21527L, 288072046477312L,
            21548L, 281474976710656L,
            21571L, 68719476736L,
            21602L, 288072046477312L,
            21643L, 8796093022208L,
            21644L, 4415226380288L,
            21710L, 2147483648L,
            21734L, 2147483648L,
            21738L, 281474976972800L,
            21999L, 175921860444160L,
            22068L, 536870912L,
            22351L, 1126037345796096L,
            22771L, 1024L,
            22823L, 137438953472L,
            22826L, 1125899906842624L,
            22909L, 176059299397632L,
            23545L, 184717953466368L,
            23567L, 137438953472L,
            23601L, 35184372088832L,
            23700L, 549755813888L,
            24324L, 67108864L,
            24456L, 137438953472L,
            24517L, 32L,
            24536L, 1125899906842624L,
            25104L, 140737488355328L,
            25110L, 4398046511104L,
            25226L, 35184372088832L,
            25361L, 35184372088832L,
            25402L, 281474976710656L,
            25442L, 35186520621056L,
            25481L, 1125899906842624L,
            25684L, 1125899906842624L,
            25764L, 67108864L,
            25913L, 2148532224L,
            25918L, 134217728L,
            26159L, 35321811042304L,
            26469L, 35184439199744L,
            28431L, 549755813888L,
            29992L, 35184376283168L,
            29997L, 469798912L,
            30422L, 1024L,
            30702L, 137438953472L,
            31561L, 68159488L,
            31639L, 8657043456L,
            32473L, 35186519572480L,
            33021L, 16777216L,
            33707L, 67112960L,
            33853L, 1125899906842624L,
            34892L, 140737488355328L,
            35201L, 35186523766816L,
            35753L, 1125899973951488L,
            35768L, 32L,
            35828L, 1125899906842624L,
            35830L, 1048576L,
            35841L, 8796093284352L,
            36149L, 281474976710656L,
            36229L, 1125899906842624L,
            36873L, 35184372088832L,
            38169L, 551904346120L,
            39134L, 1125899906842624L,
            39640L, 137438953472L,
            57344L, 598168685248512L,
            57345L, 70403103916032L,
            6357096L, 140737488355328L,
            6619250L, 2147483648L,
            6881312L, 2147483648L,
            6881382L, 4L,
            6881395L, 281474976710656L,
            6946923L, 2048L,
            7209071L, 71541194760L,
            7274600L, 140739636101120L,
            7274603L, 140737488355328L,
            7274610L, 4399120261124L,
            7667816L, 2147483648L,
            7667821L, 68719476736L,
            1309101568L, 8192L,
            1309305633L, 281474976710656L,
            1309313123L, 524288L,
            1309365982L, 137438953472L,
            1309371169L, 2199023255552L,
            1309494918L, 4259840L,
            1309495388L, 524288L,
            1309495693L, 8589934592L,
            1309495750L, 1073741824L,
            1309495976L, 4294967296L,
            1309497128L, 1024L,
            1309498361L, 1125971310673920L,
            1309499333L, 8858372096L,
            1309499429L, 134217728L,
            1309499635L, 9799991296L,
            1309500975L, 74627153920L,
            1309503798L, 1125899906842624L,
            1309504808L, 14428407808L,
            1309505509L, 2199023255552L,
            1309506455L, 67108864L,
            1309507837L, 9663678464L,
            1309510017L, 16578058240L,
            1309510584L, 9932113920L,
            1309511689L, 5368709120L,
            1309906408L, 137438953472L,
            1309958498L, 67108864L,
            1311078785L, 4096L,
            1311610356L, 2251799813685248L,
            1312445797L, 262144L,
            1313559117L, 290271069732864L,
            1313576436L, 2251799813685248L,
            1314868749L, 1073741824L,
            1314869803L, 8589938688L,
            1314873587L, 17179869184L,
            1314883969L, 17179869184L,
            1314884536L, 8192L,
            1321225800L, 8796093022208L,
            1321883945L, 281474976710656L,
            1321959117L, 1024L,
            1322475155L, 524288L,
            1322683380L, 2199023255552L,
            1323652042L, 4415226380288L,
            1323652110L, 2199023255552L,
            1327124572L, 524288L,
            1327130377L, 8796093022208L,
            1331453599L, 8791263232L,
            1331724541L, 16777216L,
            1346853250L, 2199023255552L,
            1348226571L, 8589934592L,
            1363693069L, 10067449856L,
            1363694123L, 8791326720L,
            1363699006L, 2048L,
            1363711470L, 8192L,
            1364020870L, 134283264L,
            1364025239L, 1125899906842624L,
            1366711198L, 256L,
            1368221541L, 17179869184L,
            1368227545L, 17179869184L,
            1368252416L, 2L,
            1369019673L, 536870912L,
            1376942999L, 8796093022208L,
            1377456666L, 281474976710656L,
            1377460813L, 281474976710656L,
            1378569862L, 4261888L,
            1378569914L, 281474976710656L,
            1378570637L, 9865005056L,
            1378570920L, 4294967296L,
            1378574296L, 1125899906842624L,
            1378574373L, 2048L,
            1378575390L, 4194304L,
            1378580100L, 1125899906842624L,
            1378580656L, 4294967296L,
            1378582233L, 1073741824L,
            1378607104L, 4294967296L,
            1380798792L, 8192L,
            1383032620L, 1024L,
            1401510835L, 2251799813685248L,
            1402955621L, 2533412229349376L,
            1406561672L, 8796045312L,
            1407420555L, 524288L,
            1407421423L, 550293733376L,
            1408192229L, 140737505132544L,
            1408201265L, 137438953472L,
            1408205053L, 2199023255552L,
            1410161495L, 525312L,
            1410242402L, 8796093022208L,
            1412207897L, 536870912L,
            1420906220L, 35184372088832L,
            1422415048L, 2251799813685248L,
            1422806541L, 536870912L,
            1424379405L, 536870912L,
            1424641578L, 4398046511104L,
            1430933005L, 2685403136L,
            1435145497L, 536870912L,
            1436314402L, 137438953472L,
            1457414086L, 137438953472L,
            1459513351L, 1024L,
            1459515975L, 1024L,
            1459524212L, 524288L,
            1462276057L, 137438953472L,
            1486443534L, 1024L,
            1494636887L, 524288L,
            1494896197L, 8796093022208L,
            1494899729L, 281474976710656L,
            1495947645L, 137438953472L,
            1501137908L, 2199023255552L,
            1501384261L, 137438953472L,
            1501384911L, 2539871860162560L,
            1501389043L, 137438953472L,
            1501394216L, 281474976710656L,
            1501394699L, 2533274790395904L,
            1501400373L, 137438953472L,
            1501718428L, 2199023263744L,
            1543608162L, 1024L,
            1544511427L, 1048576L,
            1575907513L, 137438953472L,
            1575914436L, 2251799813685248L,
            1576173263L, 281474976710656L,
            1580098065L, 35184372088832L,
            1584811533L, 137438953472L,
            1586793445L, 2148532224L,
            1586847399L, 1024L,
            1594117666L, 1125899906842624L,
            1594135833L, 536870912L,
            1599300113L, 67110914L,
            1599301110L, 281474976710656L,
            1599303990L, 140737488355328L,
            1601262797L, 8796093022208L,
            1601264464L, 1024L,
            1602769103L, 137438953472L,
            1602771325L, 137438953472L,
            1602787006L, 137438953472L,
            1603751558L, 1125899906842624L,
            1603752416L, 8796093022208L,
            1603764913L, 8796093022208L,
            1611550280L, 290271069732864L,
            1626562803L, 8192L,
            1629456841L, 137438953472L,
            1633843008L, 67108864L,
            1645303592L, 137438953472L,
            1645304200L, 137438953472L,
            1645304758L, 137438953472L,
            1645305877L, 1125899906842624L,
            1645307749L, 134217728L,
            1645311755L, 1099511627776L,
            1645316481L, 35184372088832L,
            1645317108L, 1048576L,
            1645635119L, 4L,
            1645641733L, 2216203124740L,
            1649108932L, 1024L,
            1649110737L, 8658094080L,
            1649236985L, 536871168L,
            1649239599L, 536870912L,
            1649626959L, 8791261184L,
            1649644825L, 536870912L,
            1651728971L, 1024L,
            1653231935L, 1024L,
            1653234512L, 1024L,
            1653236299L, 1024L,
            1655794505L, 1048576L,
            1660917017L, 536870912L,
            1661095670L, 1024L,
            1661572270L, 1024L,
            1661572377L, 603981824L,
            1664766159L, 137438953472L,
            1667386880L, 68719476736L,
            1667387952L, 536870912L,
            1667388455L, 536870912L,
            1667392016L, 619012161536L,
            1667392017L, 67108864L,
            1670551140L, 4294967296L,
            1671782987L, 67108864L,
            1671788352L, 17179869184L,
            1674601035L, 1024L,
            1674729780L, 1024L,
            1679711130L, 67108864L,
            1679725849L, 536870912L,
            1688491742L, 8724152320L,
            1688507648L, 8589934592L,
            1691176796L, 67108864L,
            1697605558L, 1024L,
            1698059998L, 67110912L,
            1698254394L, 550292684800L,
            1698259472L, 619012161536L,
            1698592576L, 8661237760L,
            1713920297L, 281612415664128L,
            1714376192L, 137438953472L,
            1714376234L, 137438953472L,
            1714376406L, 137438953472L,
            1714377706L, 137438953472L,
            1714378085L, 8796093022208L,
            1714379129L, 137438953472L,
            1714381329L, 137438953472L,
            1719816284L, 8590458880L,
            1727294307L, 550292684800L,
            1728082481L, 137438953472L,
            1728663082L, 281474976710656L,
            1728664933L, 290271069732864L,
            1728665882L, 8796093022208L,
            1728671929L, 281474976710656L,
            1734693927L, 140737555464192L,
            1734696708L, 67108864L,
            1745320830L, 1024L,
            1745327385L, 536870912L,
            1748786000L, 524288L,
            1769754122L, 1024L,
            1769754123L, 1024L,
            1780569995L, 1024L,
            1808748074L, 4398046511104L,
            1809080849L, 137438953472L,
            1822510726L, 1024L,
            1822511196L, 524288L,
            1822518485L, 1125899906842624L,
            1836540581L, 1024L,
            1862422190L, 137438953472L,
            1891210521L, 603981824L,
            1899385870L, 17179869184L,
            1902604871L, 1024L,
            1924110014L, 131072L,
            1924762731L, 131072L,
            1940486929L, 2048L,
            1966440127L, 1024L,
            1968797504L, 4299161600L,
            1993497424L, 1024L,
            1996578711L, 1125899906842624L,
            1997229618L, 536870912L,
            1997233300L, 536870912L,
            1997238031L, 536870912L,
            1997240128L, 281474976710656L,
            1997246407L, 137438953472L,
            1997247769L, 536870912L,
            1998541007L, 2533274790395904L,
            1998545139L, 2199023255552L,
            1998546479L, 137438953472L,
            2022601287L, 1024L,
            2038524770L, 4096L,
            2064739195L, 2251799813685248L,
            2068401675L, 2149580800L,
            2068401946L, 70866960384L,
            2068402016L, 8192L,
            2068402736L, 8192L,
            2068406801L, 8192L,
            2068413257L, 70869057536L,
            2073513606L, 2286950400L,
            2073515366L, 134217728L,
            2124447443L, 131072L,
            2128171488L, 8796093022208L,
            2128175633L, 35184372088832L,
            2128432774L, 2251799813685248L,
            2160874245L, 524288L,
            2160910336L, 524288L,
            2164085408L, 8796093022208L,
            2164085798L, 16777216L,
            2164088434L, 8796093022208L,
            2164089599L, 8796093022208L,
            2164089698L, 8796093022208L,
            2164090001L, 8796093022208L,
            2164094248L, 8796093022208L,
            2192658912L, 8796093022208L,
            2288215821L, 524288L,
            2306952717L, 4466767036420L,
            2306953696L, 8796093022208L,
            2306957923L, 8796093022208L,
            2306958895L, 2199023517696L,
            2306966193L, 8796093022208L,
            2311675799L, 137438953472L,
            2342819097L, 536871168L,
            2343588813L, 536870912L,
            2343591831L, 1048576L,
            2343605529L, 536870912L,
            2348045261L, 536871168L,
            2348047508L, 536870912L,
            2348048912L, 1099511627776L,
            2348054148L, 281474976710656L,
            2348060615L, 137438953472L,
            2348061977L, 536870912L,
            2348520729L, 536870912L,
            2348911604L, 262144L,
            2369027768L, 1024L,
            2372947490L, 1125899906842624L,
            2411292742L, 1024L,
            2412203654L, 281474976710656L,
            2412203802L, 134217728L,
            2412205079L, 281474976710656L,
            2413319976L, 2533274790395904L,
            2413323823L, 4486630211588L,
            2413324041L, 17179869184L,
            2413330685L, 8796093022208L,
            2413777456L, 1125899906842624L,
            2416530666L, 2199023255552L,
            2416547097L, 536870912L,
            2426621482L, 2147483648L,
            2426625073L, 140737488355328L,
            2426628897L, 281474976710656L,
            2426636364L, 140737488355328L,
            2427354033L, 524288L,
            2432519693L, 69793218560L,
            2432520747L, 4096L,
            2432525871L, 2251799813685248L,
            2432527521L, 137438953472L,
            2432534913L, 4398046511104L,
            2494649093L, 524288L,
            2494685184L, 524288L,
            2501463686L, 69256347904L,
            2508152727L, 2533274790395904L,
            2515032342L, 1024L,
            2515427857L, 8192L,
            2515441134L, 8192L,
            2525974463L, 4398046511104L,
            2526304449L, 1040L,
            2532724470L, 1024L,
            2533394817L, 8796093022208L,
            2558152639L, 17179869184L,
            3758096416L, 598168702025728L,
            137445310562L, 65536L,
            137445310583L, 64L,
            137445834852L, 8796093022208L,
            137445834854L, 2199023255552L,
            137446228070L, 4398046511104L,
            137446228082L, 2199023255552L,
            137446228084L, 35184372221968L,
            137446752370L, 1099511629824L,
            416618250341L, 1024L,
            416618250345L, 1024L,
            416618250355L, 140737488355328L,
            416618381427L, 2251799813685248L,
            416618512500L, 8192L,
            416618643488L, 2048L,
            416618643557L, 140737488355328L,
            416618971248L, 1024L,
            416619036704L, 8796093022208L,
            416619036711L, 4406637105152L,
            416619036772L, 2216203124740L,
            416619036775L, 1048576L,
            416619036779L, 67174400L,
            416619036783L, 2048L,
            416619036787L, 281474976710656L,
            416619298916L, 281474976710656L,
            416619298917L, 290271069732864L,
            416619364459L, 8704L,
            416619364462L, 281474976710656L,
            416619429927L, 281474976710912L,
            416619429989L, 1024L,
            416619429992L, 14630780932L,
            416619626597L, 1024L,
            416619626601L, 1024L,
            416619757673L, 137438953472L,
            416619757683L, 2253998837465088L,
            420913152100L, 687732686848L,
            420913152103L, 1024L,
            420913152110L, 1024L,
            420913152115L, 1024L,
            420913414244L, 1024L,
            420913414260L, 137438953472L,
            420913676398L, 1024L,
            420914069618L, 8657043456L,
            420914069620L, 6597204049920L,
            420914069624L, 1024L,
            420914266217L, 562949953421312L,
            420914266223L, 137438953472L,
            420914462825L, 1024L,
            420914462835L, 524288L,
            420914462836L, 4294975492L,
            425208119394L, 1024L,
            425208119408L, 1024L,
            425208119410L, 1024L,
            425208119411L, 1024L,
            425208381548L, 9865005056L,
            425208578149L, 1024L,
            425208774775L, 1099511627776L,
            425209036912L, 1024L,
            425209036917L, 8796093022208L,
            425209036918L, 1024L,
            425209233505L, 739246080L,
            425209430132L, 268435456L,
            429498826852L, 268435456L,
            429498826860L, 512L,
            429498826862L, 2048L,
            429498826863L, 14900527112L,
            429498826866L, 69632L,
            429498884097L, 1099511627776L,
            429503348835L, 8192L,
            429503348836L, 2251799813685248L,
            429503348838L, 140737488355328L,
            429503348844L, 1024L,
            429503348846L, 1024L,
            429503610980L, 8796093022208L,
            429503610982L, 16L,
            429504004128L, 8796093022208L,
            429504004197L, 8796093022208L,
            429504004206L, 68157440L,
            429504004207L, 1024L,
            433793794148L, 140737488355328L,
            433793794169L, 8192L,
            433798053992L, 175921860444160L,
            433798054006L, 562964114442240L,
            433798250599L, 1024L,
            433798316141L, 2533274790395904L,
            433798316142L, 281474976711680L,
            433798316148L, 1024L,
            433798512751L, 1024L,
            433798578292L, 4398046642176L,
            433798840425L, 281612415664128L,
            433798905895L, 8796093153280L,
            433798905956L, 1024L,
            433799036960L, 134217728L,
            433799037043L, 2251799814209536L,
            433799168100L, 281474976711680L,
            433799168102L, 140737488355328L,
            433799168109L, 67108864L,
            433799233635L, 1024L,
            433799233643L, 1024L,
            433799233646L, 281474976710656L,
            433799299173L, 2050L,
            433799299191L, 131072L,
            433799561315L, 5368709120L,
            438088761449L, 8192L,
            438088761455L, 134217728L,
            438093021302L, 137438953472L,
            438093348969L, 1024L,
            438093545582L, 140737488355328L,
            438094135393L, 1024L,
            438094135401L, 137438953472L,
            442383728739L, 524288L,
            442383728751L, 69325815808L,
            442387988596L, 1024L,
            442387988598L, 2251799813685248L,
            442388250656L, 536870912L,
            442388250724L, 67110912L,
            442388250740L, 562949953421312L,
            442388512886L, 67108864L,
            442388840559L, 1073743874L,
            442388906089L, 4224L,
            442388906095L, 268435456L,
            442388906100L, 281474976710656L,
            442389102693L, 140737488355328L,
            442389299301L, 8192L,
            446678696047L, 131072L,
            446682955876L, 281474976710656L,
            446682955881L, 1024L,
            446682955884L, 1024L,
            446682955891L, 2533274790395904L,
            446682955894L, 8796093022208L,
            446683218019L, 8192L,
            446683218028L, 1024L,
            446683218030L, 8813272899584L,
            446683218038L, 4398046511104L,
            446683218041L, 262144L,
            446683480180L, 2048L,
            446683873389L, 1024L,
            446683873391L, 536870912L,
            446683873392L, 1024L,
            446683873395L, 8796093022208L,
            446683873397L, 281476587325440L,
            446683873399L, 8796093022208L,
            446684266600L, 262144L,
            450973663335L, 268435456L,
            450973663339L, 137438953472L,
            450973663340L, 137438953472L,
            450973663344L, 1048576L,
            450973663346L, 1236950581248L,
            450973663348L, 2L,
            450978054248L, 8796093022208L,
            450978054255L, 1024L,
            450978054260L, 1024L,
            450978119780L, 2048L,
            450978119790L, 2199023781888L,
            450978250784L, 8796093030400L,
            450978316398L, 524288L,
            450978775137L, 524288L,
            450978775147L, 68719484928L,
            450978775158L, 1024L,
            450979102752L, 8796093022208L,
            450979102819L, 67110912L,
            450979102828L, 1024L,
            450979102830L, 290271069733888L,
            450979102834L, 1100048498688L,
            450979102836L, 550292684800L,
            450979168355L, 562950491340800L,
            450979430501L, 550292684800L,
            455273545760L, 2048L,
            459563597935L, 35184707633152L,
            459568119909L, 562949953421312L,
            459568119922L, 1024L,
            459568119923L, 137438953472L,
            459568119929L, 1024L,
            459568382064L, 1477443584L,
            463858565217L, 268435456L,
            463858565218L, 524288L,
            463862825059L, 562949953421312L,
            463862825076L, 2199023257664L,
            463863021669L, 1024L,
            463863021678L, 8804682960896L,
            463863087204L, 2199023255552L,
            463863087220L, 562949953421312L,
            463863349347L, 2048L,
            463863349348L, 1024L,
            463863545967L, 17179869184L,
            463863742563L, 1024L,
            463863742582L, 137438953472L,
            463863939177L, 140737488355328L,
            463864004719L, 4415226380288L,
            468153532519L, 67108864L,
            468153532520L, 274877906944L,
            468153532526L, 68719482880L,
            468157792359L, 1024L,
            468157792363L, 621160694016L,
            468157792368L, 1024L,
            468157792370L, 562949953422336L,
            468157792377L, 6597136883716L,
            468158054497L, 1649805377792L,
            468158054509L, 281474976710656L,
            468158054516L, 281474976710656L,
            468158316647L, 281474976710656L,
            468158709869L, 137438953472L,
            468158709874L, 268435456L,
            468158709878L, 562949953421312L,
            468159365235L, 274877906944L,
            472452759656L, 540016648L,
            472452759661L, 1024L,
            472452956268L, 275079234560L,
            472452956271L, 67109888L,
            472453021797L, 512L,
            472453021801L, 6597069766656L,
            472453021814L, 9865041922L,
            472453152869L, 1048576L,
            472453611631L, 2251799814209536L,
            472453677088L, 8589936640L,
            472453677168L, 270532608L,
            472453677170L, 1073741824L,
            472453677172L, 85835488288L,
            472453939316L, 552441217280L,
            472454004851L, 2199023255552L,
            472454135917L, 8791263232L,
            476743467106L, 4398046511104L,
            476743467113L, 201326592L,
            476743467118L, 14161123360L,
            476743467123L, 536870912L,
            476743467127L, 536871168L,
            476748054560L, 35184372088832L,
            476748251236L, 1073741824L,
            476748382305L, 140737488355328L,
            476748382313L, 2048L,
            476748382323L, 2533274790395904L,
            476748447844L, 2215708672L,
            476748578855L, 9797933088L,
            476748578915L, 8192L,
            476748578917L, 35184372088832L,
            476748578924L, 4398046519300L,
            476748578932L, 9797933088L,
            476748644384L, 4096L,
            476748644460L, 140737488355328L,
            476748644461L, 1024L,
            476748644464L, 540016640L,
            476748644466L, 1024L,
            476748710000L, 524288L,
            476748840992L, 17179877376L,
            476748841057L, 1024L,
            476748972136L, 1073741824L,
            476748972143L, 1024L,
            476749037683L, 1024L,
            476749037684L, 1024L,
            476749103205L, 1024L,
            476749168755L, 2251799813685248L,
            481038434402L, 524288L,
            481042694247L, 1024L,
            481042694258L, 1024L,
            481042694259L, 268503040L,
            481042694261L, 67108864L,
            481043218548L, 524288L,
            481043415157L, 17179869184L,
            481043611747L, 1024L,
            481043611762L, 1024L,
            481043808357L, 2048L,
            481043873908L, 1024L,
            481044004972L, 562949953421312L,
            481044004980L, 562949953421312L,
            489628368997L, 4096L,
            489628369001L, 8192L,
            489628369011L, 4L,
            489632628835L, 1024L,
            489632628839L, 1024L,
            489632890977L, 2199023256576L,
            489632890982L, 4096L,
            489632890983L, 2048L,
            489633022053L, 9866053632L,
            489633022063L, 1236950581248L,
            489633153124L, 1024L,
            489633153127L, 140737488355328L,
            489633153142L, 274877906944L,
            489633480805L, 1024L,
            489633546337L, 1024L,
            489633546356L, 2199023255552L,
            489633742949L, 550293733376L,
            493923336302L, 134219776L,
            493923336311L, 524288L,
            493927596131L, 1024L,
            493927596137L, 283673999966338L,
            493927596150L, 2048L,
            493927596151L, 281474976710656L,
            493927596153L, 281474976710656L,
            493927858215L, 16L,
            493927858276L, 281612415664128L,
            493927858286L, 562949953421312L,
            493927858292L, 562949953421312L,
            493927858295L, 1024L,
            493928054895L, 8796093022208L,
            493928120418L, 4398046511104L,
            493928120420L, 1024L,
            493928251424L, 8192L,
            493928251493L, 2199023255554L,
            493928251507L, 2251799813685248L,
            493928513635L, 1024L,
            493928513650L, 552441217024L,
            493928513653L, 140737488355328L,
            493928775785L, 2048L,
            493928775792L, 2048L,
            493928841321L, 8796093022208L,
            493928841331L, 281474976710656L,
            493928841337L, 2048L,
            493928906866L, 180319907094528L,
            498218303586L, 1024L,
            498218303589L, 4096L,
            498218303595L, 2L,
            498218303597L, 201326592L,
            498218303598L, 64L,
            498222563426L, 1024L,
            498222563431L, 1024L,
            498222563433L, 1024L,
            498222563435L, 563225570576384L,
            498222563438L, 1024L,
            498222563444L, 1024L,
            498222694497L, 1024L,
            498222825580L, 8796093022208L,
            498223480932L, 65536L,
            498223480940L, 2199023255552L,
            498223480941L, 2199023257600L,
            498223480944L, 10133963776L,
            498223480946L, 1024L,
            498223677541L, 1024L,
            498223677551L, 274877906944L,
            498223808623L, 67109888L,
            498223874145L, 2685665280L,
            502513270881L, 8796093022208L,
            502513270884L, 134217728L,
            502513270903L, 64L,
            502517923943L, 2199023255552L,
            502518382700L, 8196L,
            502518382707L, 131072L,
            502518382708L, 1024L,
            502518513762L, 1024L,
            502518644846L, 562949953421312L,
            502518775923L, 1040L,
            506812760172L, 1024L,
            506812760174L, 134217728L,
            511107465321L, 11479099400L,
            511107465324L, 1024L,
            511107465326L, 9663693568L,
            511107465328L, 536870912L,
            511107465331L, 290271069732864L,
            511107727468L, 4415226380288L,
            511107727470L, 281474976710656L,
            511107727474L, 281474976710656L,
            511107924065L, 12094627905668L,
            511107924079L, 8796093022208L,
            511107989612L, 290271069732864L,
            511108317285L, 1024L,
            511108317299L, 1024L,
            511108382830L, 281483567173632L,
            511108382837L, 290271069732864L,
            511108579425L, 1024L,
            511108579439L, 619013210112L,
            515402432611L, 16384L,
            515403677728L, 2048L,
            519693140071L, 2L,
            519693140082L, 536870912L,
            519693140087L, 68719476736L,
            519697399922L, 1024L,
            519697662064L, 140737488355328L,
            519697662067L, 140737488355328L,
            519697662068L, 65536L,
            519698382959L, 1048576L,
            519698710640L, 140737488355328L,
            523993284718L, 1024L,
            85763218379005L, 4398046511104L,
            85763902691112L, 524288L,
            85810460268661L, 1024L,
            85810948952461L, 134217728L,
            85819068670563L, 8796093022208L,
            85819089636998L, 4194304L,
            85819134403308L, 4294967296L,
            85819284610967L, 1125899906842624L,
            85819326090886L, 4194304L,
            85819328334821L, 6144L,
            85819335659142L, 8594128896L,
            85819354609472L, 134217728L,
            85819455921812L, 4L,
            85819455933428L, 4294967296L,
            85819455934425L, 70866960400L,
            85819707117190L, 65536L,
            85819707118248L, 4294967296L,
            85819707137723L, 65536L,
            85819753074771L, 6597069766656L,
            85819762039706L, 4398046650368L,
            85819815060848L, 2048L,
            85819905626509L, 8796093022208L,
            85819905630975L, 8796093022208L,
            85819905631396L, 8796093030400L,
            85820028245322L, 8796093022208L,
            85820048494214L, 4259840L,
            85820048494989L, 1073743872L,
            85820048495272L, 4294967296L,
            85820048506585L, 1073741824L,
            85820048531456L, 4294967296L,
            85820052688518L, 1024L,
            85820052698756L, 1024L,
            85820085133207L, 4398046511104L,
            85820274936193L, 13958643712L,
            85836724653702L, 2251799813685248L,
            85917837201661L, 4398046511104L,
            86012336295496L, 2199023517696L,
            86365618916864L, 131072L,
            86468409778705L, 274877906944L,
            86587854050283L, 262144L,
            86587854053647L, 8796093022208L,
            86587854054902L, 281474976710656L,
            86587854065917L, 4406636445696L,
            86669731795404L, 1024L,
            86974397239066L, 13194139533312L,
            86974463102656L, 8796093022208L,
            86974494305672L, 524288L,
            87275315552785L, 35184372088832L,
            88219937755196L, 8796093022208L,
            88357375856139L, 2097152L,
            88357376708107L, 524288L,
            88357868818054L, 524288L,
            88684404250100L, 1024L,
            89370988990086L, 65536L,
            89370988991144L, 4194304L,
            89370988999976L, 65536L,
            89370989005185L, 4096L,
            89371027721728L, 65536L,
            89371058102272L, 4294967296L,
            89371378087744L, 65536L,
            89371648292672L, 138412032L,
            89371700005796L, 8192L,
            89371747908425L, 8657043456L,
            89371753008774L, 134217728L,
            89372061044679L, 65536L,
            89372194936302L, 8192L,
            89508525010312L, 134217728L,
            89667402947482L, 8192L,
            90023890687135L, 8796093022208L,
            90187032784389L, 131072L,
            90346130536068L, 16L,
            90346130542755L, 1024L,
            90346365084177L, 4096L,
            90346625458751L, 1024L,
            90346711243651L, 4194304L,
            90346765246993L, 4096L,
            90367698766849L, 262144L,
            90367913643578L, 134217728L,
            91283234584274L, 1024L,
            91283234588811L, 1024L,
            91283386037892L, 1024L,
            91548537016875L, 4096L,
            91858214153377L, 4096L,
            91944099604015L, 256L,
            92248616226346L, 16L,
            92248616230688L, 1024L,
            92248616244724L, 1024L,
            92248802217472L, 1024L,
            92287285939725L, 16777216L,
            92550304205812L, 262144L,
            93365307723306L, 131072L,
            93365310482277L, 131072L,
            93893908455453L, 281474976710656L,
            95512979329421L, 134217728L,
            97953563971747L, 1024L,
            97969748677809L, 8796093022208L,
            97970712176118L, 8796093022208L,
            97990988355871L, 8796093022208L,
            98039452552838L, 2251799813685248L,
            98394715281789L, 4398046511104L,
            98394761547277L, 65536L,
            98394813985329L, 137438953472L,
            100645334438935L, 8796093022208L,
            100839688278179L, 1024L,
            101126314482681L, 1125899906842624L,
            101127544803491L, 1024L,
            101221204906009L, 137438953472L,
            101367596666502L, 65536L,
            101367936536136L, 140737488355328L,
            101367936542775L, 134217728L,
            101495954823446L, 1024L,
            103278093097242L, 2251799813685248L,
            103295370030472L, 524288L,
            103296090991777L, 1024L,
            103552972906457L, 1048576L,
            103845040508488L, 8796093022208L,
            103992095237679L, 550292684800L,
            103992095248393L, 536870912L,
            104811732233377L, 138412032L,
            105104337361178L, 8796093022208L,
            105614559170330L, 262144L,
            105614559175245L, 262144L,
            105614559175990L, 8796093022208L,
            105614559176759L, 8796093022208L,
            105614559186953L, 131072L,
            106598294703750L, 8192L,
            106599100282500L, 618475290624L,
            106718664943151L, 137438953472L,
            107826468841225L, 137438953472L,
            107826531426893L, 4294967296L,
            107826531437556L, 4294967296L,
            107826546840012L, 1024L,
            107826616230131L, 8192L,
            107826747831209L, 4194304L,
            107826780539892L, 69256347648L,
            107826815399556L, 1649804312576L,
            107826976481523L, 8192L,
            107826976485561L, 8192L,
            107827142354688L, 137438953472L,
            107827151195661L, 4398046511104L,
            107827165499475L, 137438953472L,
            107827333586417L, 134217728L,
            107827460929156L, 536871168L,
            107827465129927L, 137438953472L,
            107827497557911L, 281612415664128L,
            107827497571609L, 256L,
            107827502014992L, 4294967296L,
            107827502020228L, 1718523789568L,
            107827502028057L, 1099511627776L,
            107827567291553L, 8192L,
            108076121280134L, 134217728L,
            108294614897200L, 1024L,
            108848665678278L, 131072L,
            108892807319174L, 134217728L,
            109273866587690L, 536870912L,
            109274203251917L, 274877906944L,
            109441371169673L, 8796093022208L,
            109561630123877L, 274877906944L,
            110082513260166L, 2048L,
            110656994823690L, 65536L,
            111283981537249L, 8192L,
            111296796184075L, 536870912L,
            111296800055567L, 536870912L,
            111318419788731L, 4196352L,
            112108545865838L, 8192L,
            112323480621219L, 1024L,
            112353358997039L, 292470093250560L,
            112353482203407L, 8796093022208L,
            112538624283021L, 134217728L,
            112710242422285L, 134217728L,
            113289673592392L, 8796093022208L,
            113289785079080L, 8796093022208L,
            113289851196081L, 8796093022208L,
            113290174883593L, 10995116277760L,
            113290243559631L, 4398046511104L,
            114676936118435L, 1024L,
            119440474200406L, 8796093022208L,
            119441093579759L, 8192L,
            119441260976280L, 140737488355328L,
            120432379383430L, 1024L,
            123942372724358L, 134217728L,
            124478152401425L, 4L,
            125796719093775L, 524288L,
            127201213697549L, 65536L,
            127201213703010L, 274877906944L,
            128815968646440L, 8796093022208L,
            130310717922135L, 137438953472L,
            130310936158237L, 2199023255552L,
            130311056218960L, 137438953472L,
            130311868154482L, 2251937252638720L,
            130890437840395L, 1125899906842624L,
            130890437841456L, 1024L,
            130890437848581L, 131072L,
            130891501758309L, 137438953472L,
            130976529085353L, 2251799813685248L,
            130977016078216L, 137438953472L,
            131827852611593L, 131072L,
            132415378576398L, 8192L,
            132416184536651L, 8192L,
            134791369953443L, 1024L,
            135430226614389L, 1024L,
            135554771471883L, 8589934592L,
            135554789953933L, 8590000128L,
            135554789958161L, 8192L,
            135555108130304L, 134217728L,
            135555880482789L, 8192L,
            135889779784599L, 8796093022208L,
            136001671434700L, 1024L,
            140790337463855L, 4294967296L,
            140837582110743L, 8796093022208L,
            141615054557644L, 1024L,
            141825424589053L, 2199040032768L,
            141825526878605L, 8796093022208L,
            141825775981024L, 8796093022208L,
            142843598432101L, 283467843584L,
            143698215736703L, 8796093022208L,
            150269681700208L, 1024L,
            151188453290294L, 1125899906850816L,
            151188453296513L, 8192L,
            151188517441066L, 8796093022208L,
            151188517448481L, 8796093022208L,
            151188638682693L, 8796093022208L,
            151188638686225L, 8796093284352L,
            153589340007941L, 137438953472L,
            153816973282277L, 8192L,
            153821582301301L, 1024L,
            153881494244998L, 2048L,
            153881800494694L, 1024L,
            153882076700673L, 128L,
            153882088993705L, 4194304L,
            153882589744774L, 2048L,
            155260082294069L, 8796093022208L,
            158086188388749L, 65536L,
            158159185220889L, 2251799813685248L,
            158159590084109L, 2097152L,
            158159590084936L, 8192L,
            158159590095767L, 73728L,
            158159590099956L, 8192L,
            158159610404759L, 8796093022208L,
            158159698219443L, 8192L,
            158163482070541L, 68719476736L,
            158163580836695L, 137438953472L,
            158163968019981L, 134217728L,
            158369638601210L, 131072L,
            158369638603133L, 131072L,
            158369638603674L, 131072L,
            158369753746986L, 4398046511104L,
            158429790368681L, 2048L,
            158687523465231L, 524288L,
            159031065469503L, 1024L,
            159031065480193L, 137438953472L,
            159031464710169L, 137438953472L,
            159032165365380L, 16L,
            159417610635649L, 4194304L,
            159417679696552L, 4194304L,
            159418374639238L, 4194304L,
            160311360393225L, 536870912L,
            163828609999437L, 65536L,
            164898680107945L, 2048L,
            166028562749722L, 8796093022208L,
            166028562757742L, 8192L,
            246296446335817L, 256L,
            246297312912943L, 4398046511104L,
        });

        // A mask only skips impossible searches. Search the original expression on a hit.
        static long DialogueHints(string line)
        {
            long window = 0, bits = 17592227987457L;
            foreach (char unit in line)
            {
                if (Char.IsSurrogate(unit)) return -1;
                window = ((window & 0xffffffffL) << 16) | (long)(uint)unit;
                if (DialogueAnchors.TryGetValue(unit, out long a)) bits |= a;
                if (DialogueAnchors.TryGetValue(window & 0xffffffffL, out long b)) bits |= b;
                if (DialogueAnchors.TryGetValue(window, out long c)) bits |= c;
            }
            return bits;
        }


        Result Revisit(Result shown, string text, Utterance u, TurnContext frame, long tick, string offered)
        {
            bool active = shown.Route == "preview";
            bool stopped = shown.Route == "cancel";
            if (S.ChatQuote.IsMatch(text))
                return active ? Hold("quoted_turn","none") : null;

            if (u == null) u = Mark(text, frame);
            long clues = DialogueHints(u.Line);
            long surface = u.Line == text ? clues : DialogueHints(text);
            if (!stopped && ((clues & 2L) != 0 && S.ChatAfterthought.IsMatch(u.Line,u.Scan))) return Hold("postponed","cancel");
            if (((clues & 4L) != 0 && S.ChatPendingChoice.IsMatch(u.Line,u.Scan)) && !stopped) return Hold("unfinished_edit");
            if (S.ChatAttributed.IsMatch(u.Line,u.Scan) && !((clues & 128L) != 0 && S.ChatRecount.IsMatch(u.Line,u.Scan)) &&
                !((clues & 512L) != 0 && S.ChatCoordinated.IsMatch(u.Line,u.Scan)) && !stopped)
                return active || shown.Route == "clarify" ? Hold("reported_speech","none") : null;
            if (!stopped && ((surface & 67108864L) != 0 && S.ChatLast.IsMatch(text)) && !S.ChatDiscourse.IsMatch(text))
                return Hold("final_stop","cancel");
            if (!stopped && ((surface & 268435456L) != 0 && S.ChatWideStop.IsMatch(text)) && !S.ChatDiscourse.IsMatch(text))
                return Hold("declined_all","cancel");
            if (!stopped && ((clues & 8796093022208L) != 0 && S.ChatFactual.IsMatch(u.Line,u.Scan)))
                return shown.Route == "none" ? null : Hold("question_scope","none");
            string early = u.Line;
            if ((!stopped && (((clues & 2048L) != 0 && S.ChatDefer.IsMatch(early)) && !((clues & 64L) != 0 && S.ChatLateRequest.IsMatch(early)) ||
                ((clues & 65536L) != 0 && S.ChatDecline.IsMatch(early)))) && u.Names.Count < 2 && u.Actions.Count <= 1 &&
                !S.ChatDiscourse.IsMatch(early)) return Hold("deferred","cancel");
            if (u.Names.Count > 0 && !stopped && (active || u.Actions.Count > 0 || ((clues & 70368744177664L) != 0 && S.ChatOffer.IsMatch(early))) &&
                (((clues & 1024L) != 0 && S.ChatRegion.IsMatch(early)) || ((clues & 16L) != 0 && S.ChatElsewhere.IsMatch(early))) &&
                !S.ChatDiscourse.IsMatch(early))
                return Hold("outside_scope");
            if ((active || u.Actions.Count != 0) && !stopped && ((clues & 8192L) != 0 && S.ChatUncertain.IsMatch(early)) && !((clues & 256L) != 0 && S.ChatCompleteEdit.IsMatch(early)))
                return Hold("pending_decision");
            if (((clues & 262144L) != 0 && S.ChatQuestionTopic.IsMatch(early)) || ((clues & 524288L) != 0 && S.ChatIncidental.IsMatch(early)))
                return shown.Route == "none" ? null : Hold("discussion","none");
            if (((clues & 4194304L) != 0 && S.ChatUndoEnd.IsMatch(early)) && !S.ChatDiscourse.IsMatch(early))
                return stopped ? null : Hold("final_stop","cancel");
            if ((active || shown.Route == "none") && ((clues & 131072L) != 0 && S.ChatUnsure.IsMatch(early)) &&
                u.Names.Count >= 2 && (u.Actions.Count > 0 || offered != "") &&
                !S.ChatDiscourse.IsMatch(early))
                return Hold("alternatives");
            if (u.Names.Count == 1 && u.Actions.Count == 0 && ((clues & 8L) != 0 && S.ChatNameCorrection.IsMatch(early)))
                return Hold("check_amendment");
            if (u.Names.Count < 2 && u.Actions.Count < 2 && ((clues & 4096L) != 0 && S.ChatForbid.IsMatch(early)))
                return stopped ? null : Hold("declined","cancel");
            if (active && u.Names.Count < 2 && u.Actions.Count < 2 &&
                !((surface & 68719476736L) != 0 && S.ChatStillOpen.IsMatch(text)) && (!S.ChatUnfinished.IsMatch(early) || ((clues & 16384L) != 0 && S.ChatBackref.IsMatch(early))))
                return null;

            string line = u.Line;
            bool rewrite = ((clues & 536870912L) != 0 && S.ChatRewrite.IsMatch(line,u.Scan)) || ((clues & 2147483648L) != 0 && S.ChatCross.IsMatch(line,u.Scan));
            bool canRead = glossary != null;
            bool hint = ((clues & 1048576L) != 0 && S.ChatScopeHint.IsMatch(line,u.Scan));
            if (!active && canRead && (rewrite || hint) && u.Names.Count > 0 &&
                glossary.Missing(text,frame))
            {
                u = Mark(text,frame,true);
                line = u.Line;
                clues = DialogueHints(line);
            }
            int n = u.Names.Count, a = u.Actions.Count;
            if (canRead && hint)
            {
                var edit = BoundEdit(u,frame,tick,offered);
                if (edit != null) return edit;
            }
            if (((clues & 32768L) != 0 && S.ChatNegSuffix.IsMatch(line,u.Scan)) && !((clues & 1125899906842624L) != 0 && S.ChatEmpathy.IsMatch(line,u.Scan)) && !((clues & 549755813888L) != 0 && S.ChatFirmRevision.IsMatch(line,u.Scan)) &&
                !S.ChatDiscourse.IsMatch(line,u.Scan) && !((clues & 4294967296L) != 0 && S.ChatRejectTail.IsMatch(line,u.Scan)))
                return stopped ? null : Hold("declined_edit","cancel");
            if (active && (((clues & 68719476736L) != 0 && S.ChatStillOpen.IsMatch(line,u.Scan)) || S.ChatUnfinished.IsMatch(line,u.Scan) && !((clues & 16384L) != 0 && S.ChatBackref.IsMatch(line,u.Scan))))
                return Hold("unfinished_edit");
            if (active) return null;
            if (((clues & 274877906944L) != 0 && S.ChatFullHandoff.IsMatch(line,u.Scan))) return null;
            if (S.ChatDiscourse.IsMatch(line,u.Scan) && (!((clues & 1099511627776L) != 0 && S.ChatFreshEdit.IsMatch(line,u.Scan)) || ((clues & 2199023255552L) != 0 && S.ChatClosedEdit.IsMatch(line,u.Scan)))) return null;
            if (n == 0 && a == 0 && ((clues & 2251799813685248L) != 0 && S.ChatState.IsMatch(line,u.Scan)) && shown.Route == "clarify")
                return Hold("observation","none");

            string verb = a == 0 ? offered : u.Verbs.First();
            bool eligible = canRead && verb != "" && (offered == "" || offered == verb) &&
                n > 0 && n <= 3 && a <= 2 && u.Verbs.Count <= 1 && !u.Actions.Any(s => s.Ids.Count != 1) &&
                shown.Reason != "verb_collision" && shown.Reason != "missing_axis" &&
                shown.Reason != "unconfirmed" && shown.Reason != "check_pair";
            if (n == 0 && a == 0 && !stopped && offered == "" && !((clues & 268435456L) != 0 && S.ChatWideStop.IsMatch(line,u.Scan)))
                return null;
            if (eligible && n >= 2 && (rewrite || ((clues & 4294967296L) != 0 && S.ChatRejectTail.IsMatch(line,u.Scan))) &&
                !((clues & 4398046511104L) != 0 && S.ChatOpen.IsMatch(line,u.Scan)) && !((clues & 68719476736L) != 0 && S.ChatStillOpen.IsMatch(line,u.Scan)))
            {
                var change = Corrected(u,frame,tick,offered,verb);
                if (change != null) return change;
            }
            if (!stopped && n < 2 && ((clues & 134217728L) != 0 && S.ChatHold.IsMatch(line,u.Scan)) && !((clues & 68719476736L) != 0 && S.ChatStillOpen.IsMatch(line,u.Scan)) &&
                !((clues & 1125899906842624L) != 0 && S.ChatEmpathy.IsMatch(line,u.Scan)))
            {
                if (Top(head.EditScores(line,offered != ""),10,2))
                    return Hold("offer_withdrawn","cancel");
            }
            if (((clues & 2251799813685248L) != 0 && S.ChatState.IsMatch(line,u.Scan)) && a == 0 && !((clues & 8589934592L) != 0 && S.ChatWrongEnd.IsMatch(line,u.Scan)) &&
                (shown.Route == "clarify" || stopped && shown.Reason == "withdrawn"))
                return Hold("observation","none");
            if (eligible && n == 1 && !u.Collision && a >= 1 &&
                ((clues & 16777216L) != 0 && S.ChatAccept.IsMatch(line,u.Scan)) && !((clues & 8589934592L) != 0 && S.ChatWrongEnd.IsMatch(line,u.Scan)) &&
                !((clues & 134217728L) != 0 && S.ChatHold.IsMatch(line,u.Scan)) && !glossary.Missing(text,frame))
                return NamedChoice(u.Names[0],"fresh_instruction",frame,tick,verb);
            if (stopped && (shown.Reason != "withdrawn" || !((clues & 1125899906842624L) != 0 && S.ChatEmpathy.IsMatch(line,u.Scan)))) return null;
            if (shown.Route == "none" && offered != "" &&
                (n == 0 || u.Collision) && ((clues & 35184372088832L) != 0 && S.ChatClarifying.IsMatch(line,u.Scan)) && !((clues & 281474976710656L) != 0 && S.ChatDiscuss.IsMatch(line,u.Scan)))
                return Hold("needs_target");

            if (!eligible || n != 1 || u.Collision || ((clues & 8589934592L) != 0 && S.ChatWrongEnd.IsMatch(line,u.Scan)) ||
                ((clues & 68719476736L) != 0 && S.ChatStillOpen.IsMatch(line,u.Scan)) || S.PhraseQuoted.IsMatch(line,u.Scan) ||
                S.PhraseNegated.IsMatch(line,u.Scan) && !((clues & 1125899906842624L) != 0 && S.ChatEmpathy.IsMatch(line,u.Scan))) return null;
            var name = u.Names[0];
            if (a == 0)
            {
                if (stopped || ((clues & 4398046511104L) != 0 && S.ChatOpen.IsMatch(line,u.Scan))) return null;
                bool brief = ((clues & 70368744177664L) != 0 && S.ChatOffer.IsMatch(line,u.Scan));
                if (!brief && (!((clues & 140737488355328L) != 0 && S.ChatYes.IsMatch(line,u.Scan)) || ((clues & 281474976710656L) != 0 && S.ChatDiscuss.IsMatch(line,u.Scan)) || ((clues & 137438953472L) != 0 && S.ChatPraises.IsMatch(line,u.Scan)))) return null;
                var score = head.EditScores(line,true);
                if (!Top(score,10,0,brief ? 0 : 0.5)) return null;
                if (!brief && (Top(score,0,3) && Top(score,5,3) || Top(score,0,2) || Top(score,5,2))) return null;
            }
            else
            {
                if (!((clues & 562949953421312L) != 0 && S.ChatDirect.IsMatch(line,u.Scan)) || S.PhraseFinished.IsMatch(line,u.Scan) ||
                    S.PhrasePauseNow.IsMatch(line,u.Scan) || ((clues & 134217728L) != 0 && S.ChatHold.IsMatch(line,u.Scan)) || ((clues & 281474976710656L) != 0 && S.ChatDiscuss.IsMatch(line,u.Scan)) &&
                    !S.ScopeCourtesy.IsMatch(line,u.Scan) && !((clues & 1125899906842624L) != 0 && S.ChatEmpathy.IsMatch(line,u.Scan))) return null;
                var score = head.EditScores(line,offered != "");
                if (!Top(score,10,0,1.0) || (!Top(score,0,0) && !Top(score,5,0))) return null;
            }
            if (glossary.Missing(text,frame)) return Hold("check_reference");
            return NamedChoice(name,a == 0 ? "context_reply" : "request_clause",frame,tick,verb);
        }

        Result Corrected(Utterance u, TurnContext frame, long tick, string offered, string verb)
        {
            string line = u.Line;
            int n = u.Names.Count;
            bool rejected = S.ChatRejectTail.IsMatch(line,u.Scan);
            var pick = u.Names[rejected ? n-2 : n-1];
            if (pick.Ids.Count != 1 || u.Names.Any(s => s.Ids.Count > 1) ||
                glossary.Missing(pick.Alias,frame) || S.PhraseQuoted.IsMatch(line,u.Scan)) return null;
            int left = u.Names[0].Position + 1, right = u.Names[n-1].Position;
            if (left >= right) return null;
            string link = line.Substring(left,right-left);
            string tail = line.Substring(right+1);
            if (!rejected && (!S.ChatRewrite.IsMatch(link) && !S.ChatCross.IsMatch(link) &&
                !S.ChatRewrite.IsMatch(tail) || S.ChatSuffix.IsMatch(link) || S.ChatWrongEnd.IsMatch(tail) ||
                S.ChatHold.IsMatch(tail) || S.ChatLast.IsMatch(tail) || S.PhraseNegated.IsMatch(tail))) return null;
            if (n == 3 && !u.Names[1].Ids.SetEquals(pick.Ids)) return null;
            if (u.Names[rejected ? n-1 : 0].Ids.Overlaps(pick.Ids)) return null;
            // Negating the last candidate is not a repair in its favor.
            if (!rejected && (S.ChatNegativeLink.IsMatch(link) ||
                !S.ChatSwitch.IsMatch(link + Item) && !S.ChatFirmRevision.IsMatch(link))) return null;
            if (rejected && S.ChatWrongEnd.IsMatch(line.Substring(0,pick.Position+1))) return null;
            var score = head.EditScores(line,offered != "");
            if (!Top(score,10,1,1.25) || Top(score,0,3) && Top(score,5,3)) return null;
            return NamedChoice(pick,"self_correction",frame,tick,verb);
        }
    }
}
