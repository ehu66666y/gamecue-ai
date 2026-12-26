"""Compact boolean cue lists for Godot's PCRE2 interpreter.

The reader only tests whether a hint exists. It never consumes a match,
its start offset or any captures. Keep the authoritative patterns in the
grammar. Only a run of complete literal alternatives can be regrouped.
"""
import re


PLAIN = re.compile(r"[a-z' 㐀-鿿、]+")


def words(terms):
    """Factor a nonempty disjunction of literals, including one-character cues."""
    if not terms or any(not PLAIN.fullmatch(t) for t in terms):
        raise ValueError("Expected nonempty literal alternatives")
    if len(terms) < 4:
        return "|".join(terms)
    tails = {}
    for term in terms:
        tails.setdefault(term[0], []).append(term[1:])
    singles = "".join(ch for ch, group in tails.items() if "" in group)
    parts = [f"[{singles}]"] if singles else []
    for ch, group in tails.items():
        # When 'x' alone is a hit, 'xy' cannot change a boolean search.
        if "" not in group:
            parts.append(ch + (group[0] if len(group) == 1 else "(?:" + words(group) + ")"))
    return "(?=[" + "".join(tails) + "])(?:" + "|".join(parts) + ")"


def compile_boolean(probe):
    return "|".join([*probe.expressions, words(probe.literals)])
