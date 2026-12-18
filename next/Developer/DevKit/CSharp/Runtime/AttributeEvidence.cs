using System;
using System.Collections.Generic;
using System.Text;

namespace LSM.GameAI
{
    /// <summary>
    /// Optional evidence for an admitted review. Keep recognized observations and relations.
    /// Unknown words carry no evidence. A vote belongs to the strict SceneReference family.
    /// </summary>
    public static class AttributeEvidence
    {
        // Hard veto (!) survives any host alias. A standalone unsupported relation (?)
        // cannot be read as an attribute of the anchor. Neither flag infers intent.
        static readonly string[] Terms =
        {
            "!|cancel|abort|halt|freeze|undo|stop|wait|hold on|hang on|pause|never|nevermind|forget|ignore|disregard|skip|withdraw|leave|drop that|scratch it|scratch that request|changed my mind|kidding|joking|only joking|don't|don't want|dont|do not|doesn't|shouldn't|wouldn't|wasn't|can't|cannot|won't|didn't|isn't|aren't|couldn't|mustn't|nothing|nothing else|won't be|against|refuse|reject|without|avoid|other than|except|missing|neither|none|no longer|no thanks|if|pass on|hold off|give up|put it back|keep it|not anymore|no need|nah|nope|quit|unselect|cancelled|canceled",
            "!|why|when|where|who|whether|whose|is there|are there|how many|i wonder|heard|said|says|told|asked|quoted|last time|someone|what if|suppose|imagine|pretend|maybe|not sure|i forget|possibly|can't remember|either|or|both|all of|each|every|anything|whatever|some other|another|whichever|any of|one of|pick any|multiple",
            "?|above all|apart from|away from|closest|nearest|furthest|farthest|near|nearer|next row|further|farther|besides|first|second|third|fourth|fifth|sixth|seventh|eighth|last one|other side|behind|in front|outside|opposite of",
            "!|取消|作废|撤回|撤销|收回|别|停|算了|算啦|算吧|等等|等一下|等会|先别|先不|取消了|撤掉|勿|休想|禁止|并非|没想好|没决定|不必|不用|不想|不需要|不要|不许|不能|不行|不对劲|不再|没让|没有|没说|没想|放弃|作罢|打住|开玩笑|反悔|当我没说|当没说过|免了|开个玩笑|不确定|不知道|忘了",
            "!|他问|她问|说过|他说|她说|都说|据说|听说|提到|原来|昨天|上次|以前|如果|假如|假设|为什么|谁|多少|什么|是不是|有没有|或|二选一|还是|全部|一起|两个|随便|随意|任意|任选|哪个都行|都可以|其中一|都要|远一点|近一点|更近|更远|最近|最远|后面|前面|对面|之外|除了|第|不可以",
            "nw|upper left|top left|north west|northwest|upper left hand|top left hand|top lefthand|左上|左上方|左上角|最左上角|西北|西北角",
            "ne|upper right|top right|north east|northeast|upper right hand|top right hand|top righthand|右上|右上方|右上角|最右上角|东北|东北角",
            "sw|lower left|bottom left|south west|southwest|lower left hand|bottom left hand|bottom lefthand|左下|左下方|左下角|最左下角|西南|西南角",
            "se|lower right|bottom right|south east|southeast|lower right hand|bottom right hand|bottom righthand|右下|右下方|右下角|最右下角|东南|东南角",
            "mid|dead center|middle one|right in the middle|dead centre|正中央|正中心|正中间|正中",
            "-|bring over|hand over|pass over|take over|bring it over|take it over|hand it over|over there|over here|over to",
            "not|not|不是",
            "but|but|而是|是",
            "actually|actually|scratch that|i mean|i meant|make that|correction|sorry i mean|不对|我是说|改成|换成|改为|说错了",
            "instead of|instead of|rather than",
            "no|no",
            "left of|left of|to the left of|on the left of|on the left side of",
            "right of|right of|to the right of|on the right of|on the right side of",
            "above|above|over|on top of",
            "below|below|under|beneath|underneath",
            "next to|next to|adjacent to|beside|alongside|right next to|by the side of",
            "diagonal to|diagonal to|diagonal from|diagonally opposite|diagonally across from|diagonally from",
            "between|between",
            "左|左|左边|左侧|左面|左方|以左",
            "右|右|右边|右侧|右面|右方|以右",
            "上面|上方|上面|上边|上头",
            "下面|下方|下面|下边|下头",
            "旁边|旁边|旁|紧挨着|相邻|紧邻|边上|隔壁|隔壁的",
            "对角|对角|斜对角|对角线|斜对面",
            "之间|之间|中间",
            "leftmost|leftmost|left most|far left|furthest left|farthest left|on the far left|最左边|最左侧|最左|最靠左|左端",
            "rightmost|rightmost|right most|far right|furthest right|farthest right|on the far right|最右边|最右侧|最右|最靠右|右端",
            "topmost|topmost|uppermost|very top|top row|at the top|最上面|最上方|最上边|最上|最顶上|最顶端|顶排",
            "bottommost|bottommost|lowermost|very bottom|bottom row|at the bottom|最下面|最下方|最下边|最下|最底下|最底端|底排",
            "directly|directly|immediately|one cell|one step|一格",
            "and|and|和|与|跟",
            "在|在|位于|夹在|处在",
            "?|不|没|甭|莫|勿用|left|right|farther away|back row|next door|closest to",
        };
        static readonly Dictionary<string, string> Roles = Lexicon();

        static Dictionary<string, string> Lexicon()
        {
            var table = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (string line in Terms)
            {
                string[] parts = line.Split('|');
                for (int i = 1; i < parts.Length; i++) table[Key(parts[i])] = parts[0];
            }
            return table;
        }

        // No culture-dependent folding or substring matches inside Latin words.
        static List<string> Split(string value, int limit)
        {
            if (string.IsNullOrEmpty(value) || value.Length > limit) return null;
            var result = new List<string>();
            var word = new StringBuilder();
            for (int i = 0; i <= value.Length; i++)
            {
                char c = i == value.Length ? ' ' : value[i];
                if (c >= 'A' && c <= 'Z') c = (char)(c + 32);
                if (c >= 'a' && c <= 'z' || c >= '0' && c <= '9') { word.Append(c); continue; }
                if ((c == '\'' || c == '’') && word.Length > 0 && i + 1 < value.Length &&
                    (value[i + 1] >= 'a' && value[i + 1] <= 'z' || value[i + 1] >= 'A' && value[i + 1] <= 'Z'))
                    continue;
                if (word.Length > 0) { result.Add(word.ToString()); word.Clear(); }
                if (" -　‐‑".IndexOf(c) >= 0) continue;
                if (c >= '\u3400' && c <= '\u4dbf' || c >= '\u4e00' && c <= '\u9fff') result.Add(c.ToString());
                else if (",，.。?!？！:：;；…—、".IndexOf(c) >= 0) result.Add(",");
                else return null;
            }
            return result;
        }

        static string Key(string value)
        {
            var words = Split(value, 128);
            if (words == null || words.Count < 1 || words.Count > 32 || words.Contains(",")) return null;
            return string.Join(" ", words);
        }

        static bool Ignore(string[] list, HashSet<string> ignored)
        {
            if (list == null || list.Length > 16) return false;
            foreach (string value in list)
            {
                string key = Key(value);
                if (key == null) return false;
                ignored.Add(key);
            }
            return true;
        }

        static string Label(int mask) => "v" + mask.ToString(System.Globalization.CultureInfo.InvariantCulture);

        // A corner is the intersection of two visible extrema. Never choose
        // the nearest occupied cell when the literal cell is empty.
        static int Grid(string role, SceneCandidate[] rows)
        {
            int left = int.MaxValue, top = int.MaxValue, right = int.MinValue, bottom = int.MinValue;
            for (int i = 0; i < rows.Length; i++)
            {
                var row = rows[i];
                if (!row.X.HasValue) return -1;
                for (int j = 0; j < i; j++) if (row.X == rows[j].X && row.Y == rows[j].Y) return -2;
                left = Math.Min(left, row.X.Value);
                right = Math.Max(right, row.X.Value);
                top = Math.Min(top, row.Y.Value);
                bottom = Math.Max(bottom, row.Y.Value);
            }
            if (role != "mid" && (left == right || top == bottom)) return 0;
            int x2 = role == "mid" ? left + right : role[1] == 'w' ? 2 * left : 2 * right;
            int y2 = role == "mid" ? top + bottom : role[0] == 'n' ? 2 * top : 2 * bottom;
            for (int i = 0; i < rows.Length; i++)
                if (rows[i].X * 2 == x2 && rows[i].Y * 2 == y2) return 1 << i;
            return 0;
        }

        static bool Relative(string role)
        {
            switch (role)
            {
                case "left of": case "right of": case "above": case "below": case "next to":
                case "diagonal to": case "between": case "左": case "右": case "上面":
                case "下面": case "旁边": case "对角": case "之间": return true;
                default: return false;
            }
        }

        /// <summary>Only information disclosed in this turn can identify an item.</summary>
        public static SceneReferenceResult Resolve(string phrase, SceneCandidate[] ranked,
            string[] nouns, string[] actionPrefixes = null, bool allowRelativeAnchors = false)
        {
            var words = Split(phrase, 256);
            if (words == null || words.Count == 0) return new SceneReferenceResult("invalid_text");
            if (ranked == null || ranked.Length < 2 || ranked.Length > 8)
                return new SceneReferenceResult("invalid_rows");
            var ignored = new HashSet<string>(StringComparer.Ordinal);
            if (!Ignore(nouns, ignored) || actionPrefixes != null && !Ignore(actionPrefixes, ignored))
                return new SceneReferenceResult("invalid_vocabulary");
            var masks = new Dictionary<string, int>(StringComparer.Ordinal);
            int width = 8;
            for (int i = 0; i < ranked.Length; i++)
            {
                var row = ranked[i];
                if (row == null || row.Rank != i + 1 || row.Features == null ||
                    row.X.HasValue != row.Y.HasValue || row.X < -32767 || row.X > 32767 || row.Y < -32767 || row.Y > 32767)
                    return new SceneReferenceResult("invalid_rows");
                foreach (var group in row.Features)
                foreach (string alias in group)
                {
                    string key = Key(alias);
                    if (key == null) return new SceneReferenceResult("invalid_vocabulary");
                    if (ignored.Contains(key) || Roles.ContainsKey(key)) continue;
                    masks.TryGetValue(key, out int prior);
                    masks[key] = prior | 1 << i;
                    width = Math.Max(width, key.Split(' ').Length);
                }
            }

            // One bit per permitted rank. An alias shared by two items points to
            // both. The longest match wins, independent of vocabulary order.
            var terms = new List<string>();
            var use = new HashSet<int>();
            int end = 0;
            for (int i = 0; i < words.Count; i++)
            {
                if (words[i] == ",") continue;
                bool covered = i < end;
                int best = 0;
                string role = null, key = "";
                for (int j = i; j < Math.Min(i + (covered ? 8 : width), words.Count) && words[j] != ","; j++)
                {
                    key += (i == j ? "" : " ") + words[j];
                    bool syntax = Roles.TryGetValue(key, out string candidate);
                    if (candidate == "!") return new SceneReferenceResult("conflict");
                    if (candidate == "not" || candidate == "no" || candidate == "instead of")
                    {
                        if (covered) return new SceneReferenceResult("conflict");
                    }
                    if (covered) continue;
                    if (syntax) { role = candidate; best = 0; end = j + 1; }
                    else if (role == null && masks.TryGetValue(key, out int mask)) { best = mask; end = j + 1; }
                }
                if (role == "-") continue;
                // An alias may describe a landmark near an item, not the item
                // itself. Inferring an anchor from that tag requires host consent.
                if (!allowRelativeAnchors && Relative(role)) return new SceneReferenceResult("missing_anchor");
                if (role == "nw" || role == "ne" || role == "sw" || role == "se" || role == "mid")
                {
                    best = Grid(role, ranked);
                    if (best == -1) return new SceneReferenceResult("missing_geometry");
                    if (best == -2) return new SceneReferenceResult("duplicate_cell");
                    if (best == 0) return new SceneReferenceResult("no_match");
                }
                if (best > 0) { use.Add(best); terms.Add(Label(best)); }
                else if (role == "?") return new SceneReferenceResult("incomplete");
                else if (role != null)
                {
                    if (role == "no")
                    {
                        if (i == 0 || words[i - 1] != "," || i + 1 >= words.Count || words[i + 1] != ",")
                            return new SceneReferenceResult("incomplete");
                        role = ", no ,";
                    }
                    if (role == "not" && terms.Count > 0)
                    {
                        if (words[i - 1] != ",") return new SceneReferenceResult("incomplete");
                        role = ", not";
                    }
                    if (role == "but" && words[i] == "是" && (terms.Count == 0 || terms[0] != "not")) continue;
                    if (role == "在" && terms.Count == 0) continue;
                    terms.Add(role);
                }
            }
            if (terms.Count > 64 || use.Count > 8) return new SceneReferenceResult("incomplete");
            if (terms.Count == 0) return new SceneReferenceResult("unknown_word");

            // Reuse the intersection, correction and grid semantics. All anonymous
            // tags are generated here, never interpolated from a user string.
            var compact = new SceneCandidate[ranked.Length];
            for (int i = 0; i < compact.Length; i++)
            {
                var groups = new List<string[]>();
                foreach (int mask in use)
                    if ((mask & (1 << i)) != 0) groups.Add(new[] { Label(mask) });
                compact[i] = new SceneCandidate(i + 1, groups.ToArray(), ranked[i].X, ranked[i].Y);
            }
            return SceneReference.Resolve(string.Join(" ", terms), compact, Array.Empty<string>());
        }

        /// <summary>Bind evidence to this exact request and rank ownership.</summary>
        public static ReviewVote Vote(ReviewRequest current, SceneCandidate[] ranked,
            string[] nouns, string[] actionPrefixes = null, bool allowRelativeAnchors = false)
        {
            if (current == null || ranked == null || ranked.Length != current.Choices.Count ||
                ReviewProtocol.Encode(current) == null) return null;
            foreach (var choice in current.Choices)
            {
                var item = ranked[choice.Rank - 1];
                if (item == null || item.Observation != current || item.Choice != choice) return null;
            }
            int target = Resolve(current.Text, ranked, nouns, actionPrefixes, allowRelativeAnchors).Index;
            if (target < 0) return null;
            var scores = new int[ranked.Length];
            for (int i = 0; i < scores.Length; i++)
                if (current.Choices[i].Rank == target + 1) scores[i] = 10000;
            return new ReviewVote(current, "scene_reference", scores, 10000, 10000);
        }
    }
}
