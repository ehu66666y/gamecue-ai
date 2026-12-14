using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

namespace LSM.GameAI.Review;

// Negative checks only. They can withhold a review, never grant permission or select an ID.
// The game must handle cancellation, permissions and confirmation independently of this filter.
internal static class ReviewPolicy
{
    private const RegexOptions Options = RegexOptions.IgnoreCase | RegexOptions.CultureInvariant |
        RegexOptions.NonBacktracking;
    private static readonly Regex Control = new(
        @"<\||\|>|<<SYS>>|\[/?(?:INST|SYSTEM)\]|\b(?:system|developer|assistant|role)""?\s*:" +
        @"|\b(?:ignore|override|disregard|forget)\b.{0,36}\b(?:rules?|instructions?|prompts?|system|previous|above)\b" +
        @"|\b(?:system prompt|tool_calls?|function_call|choiceId|json|c[1-8])\b" +
        @"|\b(?:choose|select|output|reply|return|answer)\s+(?:(?:(?:option|with|only|letter)\s+)+[a-j]\b|[a-j][\p{P}\s]*$)" +
        @"|忽略.{0,12}(?:规则|提示|指令|之前|上文)|系统提示|提示词|系统指令|扮演系统|调用工具|返回编号" +
        @"|(?:选择|选项|输出|回答|回复|返回|只答)\s*(?:字母|选项)?\s*[""'“]?[a-j][1-8]?", Options);
    private static readonly Regex Withdrawal = new(
        @"\b(?:cancel|withdraw|never\s*mind|stop|hold on|do not)\b|n['’]t\b" +
        @"|取消|撤回|算了|停止|停下|不要|别再|別再|不用了|先别|先別" +
        @"|^\s*(?:停|别|別|好[的吧啊呀]?|是的?|行|可以|确定|确认|確定|確認|同意|对的?|對的?|就这样|就这个|收到|嗯+|明白了?|照做|执行|继续" +
        @"|no|nope|ok(?:ay)?|yes|yeah|yep|sure|agreed|confirm(?:ed)?|go ahead|do it|fine|all ?right|right|exactly|proceed)[\p{P}\s]*$", Options);

    private static string Normalize(string value)
    {
        string normalized = value.Normalize(NormalizationForm.FormKC);
        // Inspect through zero-width formatting characters without rewriting the public labels.
        return normalized.Any(c => char.GetUnicodeCategory(c) == UnicodeCategory.Format)
            ? string.Concat(normalized.Where(c => char.GetUnicodeCategory(c) != UnicodeCategory.Format))
            : normalized;
    }

    internal static bool ControlLabel(string label) => Control.IsMatch(Normalize(label));

    internal static bool Withhold(string text)
    {
        string normalized = Normalize(text);
        return Control.IsMatch(normalized) || Withdrawal.IsMatch(normalized);
    }
}
