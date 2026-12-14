// A known noun does not turn a question into an instruction. No override
// for a previous rejection, invalid turn, explicit stop or a host veto.
if (Said(S.Stop) || (Said(S.Retract) && !several &&
    score[2] > score[0] && score[7] > score[5] &&
    score[2] > score[3] && score[7] > score[8])) return Hold("withdrawn","cancel");
if (Said(S.DoubleNo)) return Hold("both_rejected","none");
if ((a > 0 || n > 0) && Said(S.NotChosen) && !Said(S.NonDirective) &&
    !(several && Said(S.Resume))) return Hold("alternatives");
if (n == 0 && (a > 0 || first.Route == "preview" || prior != "" && Said(S.Spatial)) &&
    Said(S.UnknownLandmark)) return Hold("unseen_landmark");
if (((prior != "" && n == 0 && a == 0) || several) && Said(S.Indecision)) return Hold("not_sure");
if (Said(S.Query) && !Said(S.Courtesy) && !(several && Said(S.Resume)) &&
    !(a == 1 && p > 2 && c > 1 && Said(S.RequestFocus) && !Said(S.Hypothetical)))
    return Hold("information","none");
if (Said(S.Refusal) || Said(S.NonDirective))
    return first.Route == "preview" ? Hold("mention","none") : original;
if (n > 0 && Said(S.LookElsewhere)) return Hold("outside");

// Reread only unambiguous choices. Even with two positive votes it is the
// host that has to issue a fresh, target-specific receipt.
if (!u.Collision && u.Verbs.Count <= 1 && !dangling &&
    first.Reason != "unavailable" && first.Reason != "verb_collision" &&
    first.Reason != "ambiguous" && first.Reason != "unresolved_order" &&
    first.Reason != "missing_axis" && first.Reason != "undecided")
{
    string active = a == 0 ? prior : u.Verbs.First();
    Result SelectAlias(Span member, string detail)
    {
        var issue = live.Ask(member.Alias,context,tick,active);
        if (issue.Route != "preview" || issue.Verb != active ||
            !member.Ids.SetEquals(new[] { issue.TargetId })) return Hold("unconfirmed");
        return new Result(issue,detail);
    }
    if (active != "" && (prior == "" || active == prior))
    {
        if (prior != "" && a == 0 && n == 2 && several && p > 1 && c > 1)
        {
            if (Said(S.Retrospect) || Said(S.Reserved)) return SelectAlias(u.Names[0],"assignment");
            if (Said(S.ReplaceOffer)) return SelectAlias(u.Names[1],"replacement");
        }
        if (n == 1 && a == 0 && prior != "" && Said(S.Choice) && Said(S.StrongChoice) &&
            !Said(S.OfferVeto) && !Said(S.Tripwire) &&
            !S.MissingTail.IsMatch(line.Substring(itemAt+1)) && p > -0.7 && c > -1.4 &&
            score[2] < score[0]-1 && score[7] < score[5]-1)
            return SelectAlias(u.Names[0],"selection");
        if (n == 1 && a == 1 && first.Route != "preview" && Said(S.Courtesy) &&
            !Said(S.Reject) && !Said(S.Tripwire) && !Said(S.Correction) && !report &&
            !Qualified(u.Names[0]) && p > 0.3 && c > 0.3)
            return SelectAlias(u.Names[0],"request");
    }
}
