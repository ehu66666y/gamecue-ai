"""Productive alternations; noun classes and verbs must be in the live vocabulary."""
def patterns(g, f):
    lead = (r"(?:(?:check that|scratch that|i came in late|i missed the (?:start|beginning|first part)|"
            r"i was late|sorry|wait|actually|hold on|no|i meant|on second thought|time to|next|now|then)"
            r"[ ,.!;]{1,4})?")
    end = r"(?: (?:instead|first|for me|this time|please|now)){0,2}" + f.EN_END
    axis = (g.START + f.PREF + f.PERFORM + r"(找|选|挑|要|拿|给|@|[\u3400-\u9fff])?(?:那个)?"
            r"(?:离|距离)(我|你)(?:这边|那边|这里|那里)?最(近|远)(?:的)?(?:那|这)?"
            + f.UNIT + r"(?:去|来|给我|帮我|先)?(@)?" + f.ADDED + f.COURTESY + f.CAUTION + f.END)
    head = g.START + r"(?:(?:i'll take|i want|i'd like|i'll have|i will take|let's do|make it|give me|i meant|just) )?"
    point = (head + g.EN_ART + r"(?:one|thing|item|piece) (?:that )?i'm (?:pointing (?:at|to)|looking at|aiming at)"
             r"(?:,? please)?(?:[.!] (?:i'm guessing|i guess|probably|i'd say|maybe|i think it's) (?:about )?"
             r"(?:one|two|three|four|five|six|seven|eight|nine|ten|[0-9]{1,5}) [a-z]{2,16})?" + f.EN_END)
    return {
        "split": g.START + lead + f.EN_PREFIX + r"([a-z]{2,16}) " + g.EN_ART + r"# "
                 r"(up|down|on|off|in|out|back|away|over|through|open|shut|awake|asleep|moving|ready|some|a|an)"
                 r"((?: (?:to|on|at|in|from|into|the|[a-z]{2,20})){0,4}?)" + end,
        "join": g.START + f.PERFORM + r"(?:在|给|往|向|朝|对)#(?:身上|上面|旁边|上|里面|里|那儿|那里)?"
                r"([\u3400-\u9fff]{1,2})(?:个|一些|一个|一点|一份|一条|一枚|一下)([\u3400-\u9fff]{1,5})"
                + f.COURTESY + "(?:" + f.ZH_REASON + ")?" + f.END,
        "direct_axis": axis,
        "op_axis": (g.START + r"(?:(?:can you |do you )?see|notice|spot) " + g.EN_ART +
                    r"([a-z]{2,22}) (?:dead |right |directly )?(?:in my (?:sights|crosshairs)|i'm (?:pointing at|aiming at|looking at))"
                    r"[?!.] " + f.EN_PREFIX + r"@ (?:it|that|that one)(?: (?:up|down|please|for me|first))?" + f.EN_END),
        "side_axis": (head + g.EN_ART + r"(?:one|thing|item|piece) (?:way |all the way |far )(?:over )?"
                      r"(?:there )?(?:on|to) (?:the )?(?:far )?(left|right)(?: side)?" + f.EN_END),
        "point_axis": point,
    }
