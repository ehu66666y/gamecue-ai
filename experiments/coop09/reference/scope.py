"""Build a separate, optional public-noun check. Keeps all previously measured readers intact."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from textwrap import indent

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"intent"))
import materialize as earlier
from materialize import capture, check, digest, encode, once, read, emit


def materialize(dest):
    earlier.materialize(dest)
    for f in ("SpeechGlossary.cs", "speech_glossary.gd"):
        (dest/f).write_bytes((HERE/f).read_text("utf8").encode())
    signals = read(dest/"signals.json")
    cues = read(HERE/"cues.json")
    check(not set(cues).intersection(signals), "duplicate cue")
    (dest/"signals.json").write_bytes(encode({**signals,**cues}))
    original = emit.HERE
    try:
        emit.HERE = dest
        for name, text in emit.generate().items():
            (dest/name).write_bytes(text.encode())
    finally:
        emit.HERE = original
    for cs in (True,False):
        f = dest/("SpeechReader.cs" if cs else "speech_reader.gd")
        source = f.read_text("utf8")
        add = (HERE/("filter.cs.inc" if cs else "filter.gd.inc")).read_text("utf8")
        if cs:
            source = once(source, "        public Result Ask(", indent(add,"        ")+"\n        Result Inspect(")
            anchor = '            if (first.Route == "preview")\n'
            guard = """            // A weak direction cannot disambiguate a shared name.
            if (n > 0 && u.Targets.Count == 0 && u.Collision && !S.Spatial.IsMatch(line) && !S.PublicAxis.IsMatch(line))
            {
                if (first.Route == "preview" && u.Names.Any(x =>
                    context.Items.Count(it => x.Ids.Contains(it.Id) && it.Verbs.Contains(first.Verb)) > 1))
                    return Hold("shared_name");
                if (first.Route == "none" && (prior != "" || a > 0) && !report &&
                    !S.NoOrder.IsMatch(line) && !S.StateOnly.IsMatch(line) && score[3] < score[1]+2)
                    return Hold("ambiguous_reference");
            }
"""
        else:
            declarations,code = add.split("func set_glossary",1)
            source = once(source,"var _live :=",declarations+"var _live :=")
            source = once(source,"func ask(","func set_glossary"+code+"\n\nfunc _inspect(")
            anchor = '\tif first.route == "preview":\n'
            guard = """\t# A weak direction cannot disambiguate a shared name.
\tif n > 0 and u.targets.is_empty() and u.collision and not _head.has("Spatial",line) and not _head.has("PublicAxis",line):
\t\tif first.route == "preview":
\t\t\tfor noun: Dictionary in u.names:
\t\t\t\tvar eligible := 0
\t\t\t\tfor item: Dictionary in frame.items:
\t\t\t\t\tif noun.ids.has(item.id) and first.verb in item.verbs:
\t\t\t\t\t\teligible += 1
\t\t\t\tif eligible > 1:
\t\t\t\t\treturn _hold("shared_name")
\t\tif first.route == "none" and (prior != "" or a > 0) and not report and \\
\t\t\t\tnot _head.has("NoOrder",line) and not _head.has("StateOnly",line) and score[3] < score[1]+2:
\t\t\treturn _hold("ambiguous_reference")
"""
        f.write_bytes(once(source,anchor,guard+anchor).encode())


def driver(host, model):
    old = BASE_DRIVER(host,model)
    check(model, "public noun driver requires typed reader")
    if host == "godot":
        return once(old, "\t\tvar frame := {",
            """\t\tif world.has("public_nouns"):
\t\t\tvar book := Commands.Glossary.new()
\t\t\tif not book.load_nouns(world.public_nouns):
\t\t\t\tpush_error("Invalid public vocabulary")
\t\t\t\tquit(2)
\t\t\t\treturn
\t\t\tsession.set_glossary(book)
\t\tvar frame := {""")
    old = once(old,"        public Item[] items", "        public string[] public_nouns { get; set; }\n        public Item[] items")
    return once(old,"world.addresses, 300);", """world.addresses, 300);
            if (world.public_nouns != null)
                Commands.SetGlossary(new SpeechGlossary(world.public_nouns));""")


BASE_DRIVER = capture.driver


@contextmanager
def variant(dest):
    materialize(dest)
    previous = capture.HERE, capture.driver
    try:
        capture.HERE, capture.driver = dest,driver
        yield dest
    finally:
        capture.HERE, capture.driver = previous


def fingerprints():
    base = earlier.fingerprints()
    check(sha256(encode(base)).hexdigest() == read(earlier.HERE/"holdout/lock.json")["sourceDigest"], "I drift")
    for f in ("scope.py","observe.py","SpeechGlossary.cs","speech_glossary.gd","filter.cs.inc","filter.gd.inc","cues.json"):
        base["reference/"+f] = sha256((HERE/f).read_text("utf8").encode()).hexdigest()
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)/"generated"
        materialize(dest)
        base.update({"reference/generated/"+p.name:digest(p) for p in dest.iterdir()})
    return base
