"""Compile managed reader accelerators from the kit's fixed, audited sources."""
from __future__ import annotations

from hashlib import sha256
from importlib import util
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
RULES = {
    "FinalIntent": "Indirect Veto Barrier Replace Interrupt Partial Deferred".split(),
    "Decision": ["TerminalVeto"],
}
WITNESSES = {
    "FinalIntent": ["Detached"],
    "SpeechSignals": ["ChatUncertain"],
    "ClauseContrast": ["Spaced"],
}
STARTS = {
    "SpeechSignals": """Boundary ChatRewrite ChatScopeHint PhraseNegated PhraseRequest ClauseLostTail MixedStop
        Explicit ClauseDenied RoleRequest ChatUnfinished ClauseReplace""".split(),
    "Decision": """DirectedCue RewriteChange FrameCue RebaseCue AmendCue VoiceParticle_end""".split(),
    "Commitment": ["Instruction"],
    "FinalIntent": ["Pivot"],
    "MentionBinding": ["Correction", "RightCorrection"],
    "ClauseFocus": ["Unfinished"],
}
GUARD = re.compile(r'\breadonly LiteralGuard (\w+)\s*=\s*new LiteralGuard\(("(?:[^"\\]|\\.)*"),[^\n]+?\);$', re.M)


def snippet(name):
    return (HERE / (name + ".cs.inc")).read_text("utf8").rstrip()


def _filters(files, cs, replace):
    spec = util.spec_from_file_location("managed_screen", HERE / "dfa.py")
    compiler = util.module_from_spec(spec)
    spec.loader.exec_module(compiler)
    if compiler.ast is None:
        return
    key = cs + "LiteralGuard.cs"
    replace(files, key, "LiteralGuard(string pattern, int milliseconds, string terms)\n        {",
            "LiteralGuard(string pattern, int milliseconds, string terms, string filter = null)\n"
            "        {\n            if (filter != null) screen = ScreenTable(filter);")
    replace(files, key, """        internal bool IsMatch(string line) => Possible(line) && (program == null || Allows(line)) && expression.IsMatch(line);
        internal Match Match(string line) => Possible(line) && (program == null || Allows(line)) ? expression.Match(line) :
            System.Text.RegularExpressions.Match.Empty;""", snippet("Screen"))
    replace(files, cs + "LineScan.cs", "int index, string packed = null)\n            : this(pattern, milliseconds, terms)",
            "int index, string packed = null, string filter = null)\n            : this(pattern, milliseconds, terms, filter)")
    for file in sorted(RULES.keys() | STARTS.keys() | WITNESSES.keys()):
        selected = RULES.get(file, []) + STARTS.get(file, []) + WITNESSES.get(file, [])
        key = cs + file + ".cs"
        guards = [m for m in GUARD.finditer(files[key].decode()) if m[1] in selected]
        if sorted(m[1] for m in guards) != sorted(selected):
            raise ValueError("Expected unique fixed predicates in " + file)
        for match in guards:
            pattern = json.loads(match[2])
            try:
                if match[1] == "Boundary":
                    proof = compiler.tail(pattern)
                elif match[1] in WITNESSES.get(file, []):
                    proof = compiler.witness(pattern)
                elif match[1] in RULES.get(file, []):
                    proof = compiler.packed(pattern)
                else:
                    proof = compiler.prefix(pattern)
            except compiler.Unsupported:
                continue
            replace(files, key, match[0], match[0][:-2] + ', filter: "' + proof + '");')


def _models(files, cs, replace):
    for name in ("SegmentHead", "CommitmentHead", "ExplanationHead", "SpeechActHead", "MentionHead"):
        key = cs + name + ".cs"
        source = files[key].decode()
        old = source[source.index("        static bool Word("):]
        if sha256(old.encode()).hexdigest() != "b77ecbd96dc368049bed6580ba468f7a7235788ab659c059afb1e92e31e5fd76":
            raise ValueError("Reader feature calculation changed: " + name)
        replace(files, key, """        const long Block = 1L << 36;
        readonly Dictionary<string,int> lexicon;
        readonly Dictionary<long,int> offsets;""", "        readonly SpeechFeatures features;")
        replace(files, key, "                lexicon = new Dictionary", "                var lexicon = new Dictionary")
        replace(files, key, "                offsets = new Dictionary", "                var offsets = new Dictionary")
        replace(files, key, "                    reader.BaseStream.Position+=6;\n                }",
                "                    reader.BaseStream.Position+=6;\n                }\n"
                "                features = new SpeechFeatures(lexicon, offsets, bytes, scale);")
        shared = "\n" + snippet("Features") + "\n" if name == "SegmentHead" else ""
        replace(files, key, old, """        internal double[] Scores(string text, int phase, bool shared) =>
            features.Scores(text, phase, shared);
    }
""" + shared + "}\n")



def _aliases(files, cs, replace):
    key = cs + "ScopedTurns.cs"
    anchor = "        readonly Dictionary<string, ObservedItem> byId;"
    replace(files, key, anchor, anchor + """

        CommandLanguage.Forms visibleForms;
        internal CommandLanguage.Forms VisibleForms
        {
            get
            {
                var current = Volatile.Read(ref visibleForms);
                if (current != null) return current;
                var built = CommandLanguage.Forms.Visible(Items);
                return Interlocked.CompareExchange(ref visibleForms, built, null) ?? built;
            }
        }""")
    key = cs + "SpeechGlossary.cs"
    if b"internal static string Fold(string s) => CommandLanguage.Normalize(s);" not in files[key]:
        raise ValueError("Literal and public name normalization differ")
    replace(files, key, "HashSet<string> visible = null;", "CommandLanguage.Forms visible = null;")
    replace(files, key, """                    visible = new HashSet<string>(StringComparer.Ordinal);
                    foreach (var item in frame.Items)
                    {
                        foreach (var term in item.PublicNames) visible.Add(term);
                    }""", "                    visible = frame.VisibleForms;")
    key = cs + "CommandLanguage.cs"
    anchor = '            foreach (string name in addresses ?? Array.Empty<string>()) Register(name, Address, "");'
    replace(files, key, anchor, anchor + "\n            declaredForms = new Forms(vocabulary);")
    source = files[key].decode()
    old = source[source.index("        // C# masks ulong shift"):source.index(
        "        static (string, string, string, string) End(")]
    if sha256(old.encode()).hexdigest() != "997f80d255af9465453e45c16d100e16899fd7b4a564da11312ce4d2229d84b9":
        raise ValueError("Host alias rules changed")
    replace(files, key, old, snippet("Forms") + """

        readonly Forms declaredForms;

        static void Mark(string text, Span[] hits, Forms forms)
        {
            var cursor = forms.Search(text);
            while (cursor.MoveNext())
            {
                int start = cursor.Start;
                var entry = cursor.Match;
                string alias = entry.Term;
                var hit = hits[start];
                if (hit == null || hit.Width < alias.Length)
                    hits[start] = hit = new Span { Kind = entry.Kind, Width = alias.Length, Term = alias };
                if (hit.Width != alias.Length) continue;
                if (hit.Kind != entry.Kind) hit.Kind = '\\0';
                hit.Keys.Add(entry.Id);
            }
        }

""")
    replace(files, key, """            ulong pairs = InitialPairs(text);
            foreach (var entry in vocabulary)
                if (CandidatePair(pairs, entry.Alias)) Mark(text, hits, entry.Alias, entry.Kind, entry.Id);
            foreach (var item in context.Items)
            {
                foreach (string term in item.LiteralNames)
                    if (CandidatePair(pairs, term)) Mark(text, hits, term, Noun, item.Id);
            }""", """            Mark(text, hits, declaredForms);
            Mark(text, hits, context.VisibleForms);""")

    key = cs + "SpeechReader.cs"
    anchor = '            foreach (var word in addresses ?? Array.Empty<string>()) vocabulary.Add((Address, Normalize(word), ""));'
    replace(files, key, anchor, anchor + "\n            declaredForms = new CommandLanguage.Forms(vocabulary);")
    replace(files, key, "        readonly LiveCommands live;", "        readonly LiveCommands live;\n"
            "        readonly CommandLanguage.Forms declaredForms;")
    source = files[key].decode()
    start = source.index("            void Tag(char role, string alias, string key)")
    end = source.index("            var line = new StringBuilder(text.Length);", start)
    if sha256(source[start:end].encode()).hexdigest() != "5ed22a415350c97a1c5f9f6d7018dd842ac91ac5ebbfc93e84bd644f4c29d059":
        raise ValueError("Reader alias rules changed")
    replace(files, key, source[start:end], """            void Tag(CommandLanguage.Forms forms)
            {
                var cursor = forms.Search(text);
                while (cursor.MoveNext())
                {
                    var entry = cursor.Match;
                    int i = cursor.Start;
                    var hit = hits[i];
                    if (hit == null || hit.Alias.Length < entry.Term.Length)
                        hits[i] = hit = new Span { Role = entry.Kind, Alias = entry.Term };
                    if (hit.Alias.Length != entry.Term.Length) continue;
                    if (entry.Kind != hit.Role) hit.Role = '\\0';
                    hit.Ids.Add(entry.Id);
                }
            }
            Tag(declaredForms);
            Tag(context.VisibleForms);
""")



def install(files, cs, gd, replace):
    """Leave the manifests and other host to the outer builder."""
    _filters(files, cs, replace)
    _models(files, cs, replace)
    _aliases(files, cs, replace)
