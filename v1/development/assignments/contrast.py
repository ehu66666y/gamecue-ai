"""Data common to both scenes. No answer fields are part of a probe input."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Pair:
    name: str
    want: str
    request: tuple[str, str]
    foil: tuple[str, str] | None = None  # if omitted, remove only the prior turn
    prior: str = ""
    cancel: bool = False


def world(sid, source, generation):
    actor, addresses = source.ACTOR
    items = [dict(id=target, label=label, names=names, tags=[], verbs=list(source.VERBS),
                  generation=generation+i, horizontal=(-1, 1)[i], distance=3,
                  player_distance=3, alignment=0.75)
             for i, (target, label, names) in enumerate(source.ITEMS)]
    nouns = {alias for item in items for alias in [item["label"], *item["names"]]}
    return dict(id=sid, actor=actor, addresses=addresses, verbs=source.VERBS, items=items,
                public_nouns=sorted(nouns))
