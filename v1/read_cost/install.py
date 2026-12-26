"""Derive bounded, negative-only searches from the assembled C# predicates."""
from base64 import b64encode
import json
from pathlib import Path
import struct


# Only high-cost predicates without a managed_speed screen. These are source
# symbols, never words from an input or expected decisions from a fixture.
RULES = {
    "Aspect": "Clause",
    "ClauseContrast": "Cancel",
    "ClauseFocus": "Pending Performance",
    "ClauseReading": "Reported Retract Narrated RejectCue Refusal DeclinedEdit Reconsider",
    "Decision": "RewriteNoRecovery VoiceProxy VoiceTerminal ReviewCite ReviewListener",
    "FinalIntent": "Simple Deferred",
    "PragmaticScope": "StrictPair Embedded ClearStop",
    "SpeechSignals": ("NoOrder Query Refusal PhraseQuoted PhraseFinished RoleFact RolePast "
                      "ScopeDirect ChatDiscourse TurnFinished TurnHardEnd TurnImperative"),
    "TurnResolution": "Deferred Background",
}


def _anchored(ast, nodes, end):
    if not nodes:
        return False
    op, arg = nodes[-1 if end else 0]
    if op is ast.BRANCH:
        return all(_anchored(ast, arm, end) for arm in arg[1])
    anchors = (ast.AT_END, ast.AT_END_STRING) if end else (ast.AT_BEGINNING, ast.AT_BEGINNING_STRING)
    return op is ast.AT and arg in anchors


def _states(rows):
    # Keep state zero as the dead state. Coalesce equivalent destinations
    # before computing ushort offsets, including the default transition.
    groups = [0] + [1] * len(rows)
    while True:
        states = {}
        refined = [0]
        for final, fallback, moves in rows:
            default = groups[fallback]
            edges = tuple((c, groups[t]) for c, t in moves if groups[t] != default)
            refined.append(states.setdefault((final, default, edges), len(states) + 1))
        if refined == groups:
            return states
        groups = refined


def compile_search(dfa, pattern):
    """Run a conservative automaton from one offset at a time.

    Adding an arbitrary prefix to an unanchored language can explode the
    number of reachable subsets. Restart instead. The runtime returns to
    the original regex if the combined scan would exceed linear work.
    """
    nodes = dfa._nodes(pattern)
    ast = dfa.ast

    class Search(dfa._Graph):
        def charset(self, a, b, members):
            if list(members) == [(ast.RANGE, (0x4e00, 0x9fff))]:
                # Preserve the distinction between a Han character and a
                # slot or separator. Every excluded unit lies outside the
                # range. All other units can only add possible matches.
                self.edge(a, b, map(ord, " ,.?!\ue000\ue001\ue002"))
            else:
                super().charset(a, b, members)

    graph = Search()
    root, end = graph.node(), graph.node()
    graph.build(root, end, nodes)
    states = _states(graph.compile(root, end))
    offsets, size = [0], 1
    for _, _, edges in states:
        offsets.append(size)
        size += 2 + 2 * len(edges)
    if not states or next(iter(states))[0] or size >= 65535:
        raise dfa.Unsupported
    # Modes below eight belong to the earlier managed_speed screens.
    mode = 8 | int(_anchored(ast, nodes, False)) | (int(_anchored(ast, nodes, True)) << 1)
    code = [mode]
    for final, default, edges in states:
        code.extend((2 * len(edges) + int(final), offsets[default]))
        for unit, to in edges:
            code.extend((unit, offsets[to]))
    return b64encode(struct.pack("<%dH" % len(code), *code)).decode("ascii")


def install(files, cs, gd, replace, component):
    dfa = component("managed_speed/dfa")
    if dfa.ast is None:
        return
    upstream = component("managed_speed/install")
    key = cs + "LiteralGuard.cs"
    runtime = Path(__file__).with_name("Search.cs.inc").read_text("utf8").rstrip()
    screen = upstream.snippet("Screen")
    replace(files, key, screen[screen.index("        internal bool IsMatch(string line)"):], runtime)
    for file, names in RULES.items():
        key = cs + file + ".cs"
        selected = names.split()
        hits = [m for m in upstream.GUARD.finditer(files[key].decode()) if m[1] in selected]
        if sorted(m[1] for m in hits) != sorted(selected) or any("filter: " in m[0] for m in hits):
            raise ValueError("Expected distinct, unscreened predicates in " + file)
        for hit in hits:
            try:
                data = compile_search(dfa, json.loads(hit[2]))
            except dfa.Unsupported:
                continue
            replace(files, key, hit[0], hit[0][:-2] + ', filter: "' + data + '");')
