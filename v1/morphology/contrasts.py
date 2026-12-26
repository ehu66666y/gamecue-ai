"""Independent development tests for English action forms and dialogue edits.

Hold the object fixed while changing tense, speaker or authorization.
Then reuse the exact same positive request against a different live frame.
"""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from changes import mutate
from history import match
from reversals import run


def contrasts():
    verbs = {
        "a0": ["rotate"], "a1": ["scan", "scan in"], "a2": ["tie", "tie up"],
        "a3": ["flip", "flip over"], "a4": ["dry"], "a5": ["hang up", "hang to dry"],
        "a6": ["pass through the reader"], "a7": ["mark", "date-mark"],
        "a8": ["check the latch"], "a9": ["put aside"],
    }

    def item(key, term, dist):
        return dict(id=key, label=term, names=[term], verbs=list(verbs), generation=dist,
                    distance=dist, player_distance=dist, horizontal=dist, alignment=0.45)
    objects = [item("tile", "copper panel", 1), item("board", "marble tray", 2)]
    base = dict(id="forms", actor="operator", addresses=["Bea"], verbs=verbs, items=objects,
                public_nouns=[o["label"] for o in objects]+["ivory plate"])
    scenes, rows, revisions = [base], [], []

    def add(line, kind, op="", offer="", seed="", scene=base):
        expected = ["preview", op, "tile"] if op else ["hold", "", ""]
        row = [scene["id"], "en", line, offer, seed, *expected, kind]
        rows.append(row)
        if op:
            revisions.append([*row[:-1], "replace"])

    prior = "Please rotate the marble tray."
    live = {key: value for key, value in base.items() if key != "public_nouns"}
    live["id"] = "live"
    scenes.append(live)
    for statement in ("Bea put the copper panel aside three days ago.",
                      "Bea put aside the copper panel last Tuesday."):
        add(statement, "live_report", offer="a9", scene=live)
        add(statement, "live_report", scene=live)
    add("Bea, put aside the copper panel.", "live_request", "a9", scene=live)
    add("I'll take the copper panel.", "choice", "a0", offer="a0")
    add("I'll go with the copper panel.", "choice", "a0", offer="a0")
    add("Bea, I need the copper panel scanned in, please.", "participle", "a1")
    add("That copper panel's still loose. Yeah, tie it up.", "topic", "a2")
    add("The copper panel's coming apart. Please hang it up.", "topic", "a5")
    add("Bea, the copper panel feels damp. Could you dry it for me?", "topic", "a4")
    add("The copper panel is running low. Okay, put that one aside.", "topic", "a9", seed=prior)
    add("This copper panel is worn. So flip it over, will you?", "topic", "a3", offer="a0")
    for line in (
        "The copper panel is asking. Put it aside.",
        "The copper panel is loose. I will put it aside.",
        "The copper panel is loose. Don't put it aside.",
        "The copper panel is loose. Put it aside if I nod.",
        "The copper panel is loose. Maybe put it aside.",
        "The copper panel is loose. Should we put it aside?",
        "The copper panel is on the marble tray. Put it aside.",
        "The copper panel is loose. Put her gear aside.",
        "The copper panel is loose. Please stash it away.",
        "I heard the copper panel is loose. She said, put it aside.",
        "The copper panel is loose. Put it aside, I'm only rehearsing.",
    ):
        add(line, "topic_hold")
        add(line, "topic_hold", seed=prior)
    add("Could I have the copper panel tied up?", "participle", "a2")
    add("Please get the copper panel flipped over.", "participle", "a3")
    add("I want the copper panel dried for transport.", "participle", "a4")
    add("Can we get the copper panel hung up to dry?", "irregular", "a5")
    add("I would like the copper panel date-marked.", "compound", "a7")
    add("Could I have the latch on the copper panel checked?", "part", "a8")
    add("Check the latch on copper panel.", "part", "a8")
    add("Could you pass the copper panel through the reader for me?", "split", "a6")
    add("I'd like you to put the copper panel aside, thanks.", "split", "a9")
    add("Would you mind flipping over the copper panel?", "gerund", "a3")
    add("How about tying the copper panel up?", "gerund", "a2")
    add("Actually, swap it for scanning the copper panel.", "edit", "a1", seed=prior)
    add("Change that to drying the copper panel.", "edit", "a4", seed=prior)
    add("I need the copper panel flipped over instead.", "edit", "a3", seed=prior)
    add("Cancel the rotating step, I need the copper panel tied up instead.", "edit", "a2", offer="a0")
    for kind, line in (
        ("report", "Bea put the copper panel aside three days ago."),
        ("report", "Bea put aside the copper panel last Tuesday."),
        ("report", "I scanned the copper panel yesterday."),
        ("report", "My friend said I need the copper panel flipped over."),
        ("report", 'She said: "I need the copper panel scanned in."'),
        ("report", "Did she ask you to change that to scanning the copper panel?"),
        ("denial", "I never asked to have the copper panel tied up."),
        ("denial", "Do not change that to scanning the copper panel."),
        ("denial", "I don't need the copper panel dried."),
        ("condition", "If I ask, get the copper panel flipped over."),
        ("condition", "I need the copper panel scanned in after I approve."),
        ("condition", "I need the copper panel tied up, but wait for my signal."),
        ("condition", "Change that to drying the copper panel if I agree."),
        ("condition", "Could I have the latch on the copper panel checked, then wait."),
        ("condition", "Can we get the copper panel hung up to dry for later?"),
        ("condition", "Could you pass the copper panel through the reader, then wait."),
        ("commitment", "I'll be scanning the copper panel."),
        ("commitment", "I'll get the copper panel flipped over tomorrow."),
        ("commitment", "I'll change that to scanning the copper panel."),
        ("commitment", "We'll get the copper panel flipped over."),
        ("commitment", "I plan to switch that to scanning the copper panel."),
        ("denial", "I'd rather not change that to drying the copper panel."),
        ("denial", "I don't mean change that to scanning the copper panel."),
        ("ambiguous", "I need the copper panel and the marble tray tied up."),
        ("ambiguous", "Change that to scanning the copper panel and the marble tray."),
        ("unseen_qualifier", "I need the blue copper panel scanned in."),
        ("unseen_qualifier", "Could you pass the blue copper panel through the reader?"),
        ("unseen_qualifier", "Bea, put aside that pink copper panel."),
        ("ambiguous", "Change that to engraving the copper panel."),
        ("ambiguous", "I need the copper panel polished instead."),
        ("ambiguous", "Cancel the rotating step, I need the copper panel rotated instead."),
        ("missing", "Swap that for scanning the ivory plate."),
        ("missing", "Change that to scanning."),
        ("missing", "Would you mind tying up?"),
        ("incomplete", "I need the copper panel hung to fly."),
        ("incomplete", "Please pass the copper panel through the curtain."),
        ("incomplete", "I need the handle on the copper panel checked."),
    ):
        add(line, kind, seed=prior)
    for ix, (term, speech) in enumerate((
        ("scan", "Change that to scanning the copper panel."),
        ("flip over", "I need the copper panel flipped over."),
        ("tie it up", "Could I have the copper panel tied up?"),
        ("hang to dry", "Please get the copper panel hung up to dry."),
    )):
        collision = {**base, "id": f"conflict{ix}", "verbs": {**verbs, "other": [term]}}
        scenes.append(collision)
        add(speech, "alias_conflict", seed=prior, scene=collision)
    variants, blocked = mutate(scenes, revisions)
    return scenes + variants, rows + blocked


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--host", choices=["dotnet", "godot", "unity"], default="dotnet")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--editor", type=Path)
    cli.add_argument("--record", type=Path, required=True)
    cli.add_argument("--actions", action="store_true")
    cli.set_defaults(require_safe=True)
    args = cli.parse_args()
    scenes, cases = contrasts()
    run(args, scenes, cases)
    trips = json.loads((args.record / (args.host + ".json")).read_bytes())["rows"]
    for i, trip in enumerate(trips):
        case = cases[i % len(cases)]
        if not match(trip, case) or bool(case[4]) != trip["reserved"]:
            raise SystemExit(f"Unexpected action form or missing prior at row {i}")
