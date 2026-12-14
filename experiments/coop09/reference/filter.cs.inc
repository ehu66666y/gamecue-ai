SpeechGlossary glossary;
/// <summary>Changing vocabulary always retires the current receipt. Null disables the extra check.</summary>
public void SetGlossary(SpeechGlossary book)
{
    Invalidate();
    glossary = book;
}

public Result Ask(string input, TurnContext context, long tick, string offeredVerb = "")
{
    var shown = Inspect(input, context, tick, offeredVerb);
    if (shown.Route != "preview" && shown.Route != "none" && shown.Route != "clarify" ||
        shown.Reason == "invalid" || shown.Reason == "timeout" || shown.Reason == "alias_collision" ||
        String.IsNullOrWhiteSpace(input) || input.Length > 256) return shown;
    try
    {
        var folded = Normalize(input);
        if (S.EndTurn.IsMatch(folded) && !S.NoOrder.IsMatch(folded) &&
            (shown.Route != "preview" || S.Terminal.IsMatch(folded)))
            return Current = Hold("interruption","cancel");
        if (shown.Route != "preview") return shown;
        if (S.StateOnly.IsMatch(folded) && !S.ExplicitAsk.IsMatch(folded))
            return Current = Hold("state","none");
        if (glossary != null && glossary.Missing(input,context))
            return Current = Hold("check_reference");
        return shown;
    }
    catch (RegexMatchTimeoutException) { return Current = Hold("timeout"); }
}
