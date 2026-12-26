"""Compile constant votes for five fixed GDScript classifiers, each with its own lexicon."""
import base64
from hashlib import sha256
from pathlib import Path
import re
import struct

DIRECTORY = Path(__file__).resolve().parent
HEADS = ("segment", "speech_act", "commitment", "explanation", "mention")
# If the reference extractor changes, use it unchanged until equivalence is rechecked.
REFERENCE = "7068725d02426d8e41db80d7c0e5a1386e8aed330033b74566fab80f84b49790"
BLOCK = 1 << 36


def inspect(source):
    """Check the model assumptions needed to separate the feature families."""
    start = source.find("func _init()")
    if start == -1 or sha256(source[start:].encode()).hexdigest() != REFERENCE:
        return None
    literal = re.search(r'^const RAW := \("([A-Za-z0-9+/=]+)"\)$', source, re.M)
    if not literal:
        return None
    raw = base64.b64decode(literal[1], validate=True)
    if len(raw) < 48 or sha256(raw[:-32]).digest() != raw[-32:]:
        raise ValueError("Inconsistent classifier bytes")
    magic, count, scale, size = struct.unpack_from("<IIII", raw)
    if magic != 0x31534347 or count > 4086 or not scale or size > 200000:
        return None
    pos = 16
    for _ in range(count):
        length, code = struct.unpack_from("<II", raw, pos)
        # Start and end words 1 and 2 and roles 20 and 21 must be unique.
        if (code & 4095) < 3 or (code >> 12) > 18:
            return None
        pos += 8 + length
    if pos + size * 14 + 32 != len(raw):
        raise ValueError("Unexpected classifier layout")
    data = {k: values for k, *values in struct.iter_unpack("<Qbbbbbb", raw[pos:-32])}
    return data if len(data) == size else None


def constants(weights):
    """Factor 648 bias vectors into 108 + 108 + 18. No dialogue enters the table."""
    def pack(features):
        votes = [0] * 6
        for key, weight in features:
            for i, value in enumerate(weights.get(key, ())):
                votes[i] += weight * value
        return tuple(a + (b << 16) for a, b in zip(votes[::2], votes[1::2], strict=True))

    for phase in range(3):
        for shape in range(18):
            for question in range(2):
                yield pack((
                    (1, 2), (BLOCK + 4097, 1), (BLOCK + 100020, 1), (BLOCK + 150020, 1),
                    (2, 2), (BLOCK + (shape % 9 + 1) * 4096 + 2, 1),
                    (BLOCK + 200000, 1), (BLOCK + 200001 + phase, 2),
                    (BLOCK + 201000 + shape, 2), (BLOCK + 202000 + shape + phase * 20, 3),
                    (BLOCK + 203000 + shape + phase * 20 + question * 60, 2),
                ))
    for shape in range(18):
        for width in range(6):
            yield pack(((BLOCK + 204000 + shape + 20 * width, 1),))
    for phase in range(3):
        for width in range(6):
            yield pack(((BLOCK + 205000 + width + phase * 8, 1),))


def optimize(source):
    weights = inspect(source)
    if weights is None:
        return source
    table = "".join(f"\tVector4i({a},{b},{c},0),\n" for a, b, c in constants(weights))
    source = source.replace("var _scale := 0", "var _scale := 0\n\nconst BASE := [\n" + table + "]", 1)
    # Disjoint namespaces. A unigram always has weight 2. The fourth
    # lane remains the original lookup offset for the wide accumulator.
    source = source.replace(
        "_offsets[key] = Vector4i(a+(b<<16),c+(d<<16),e+(f<<16),2*i)",
        "var weight: int = 2 if key < 4096 else 1\n"
        "\t\t_offsets[key] = Vector4i(weight*(a+(b<<16)),weight*(c+(d<<16)),weight*(e+(f<<16)),2*i)", 1)
    start = source.index("\t\t# At most 7 units per token")
    split = source.index("\t\t\tvar result := PackedFloat64Array()", start)
    end = source.index("\t\tvar previous := -1", split)
    result = source[split:end]
    source = source[:start] + source[end:]
    simple = (DIRECTORY / "short_scores.gd.inc").read_text(encoding="utf8")
    marker = "\tif phase >= 0 and phase <= 2 and tokens.size() <= 66:\n"
    return source.replace(marker, marker + simple + result, 1)


def install(files, gd):
    for name in HEADS:
        key = gd + name + "_head.gd"
        files[key] = optimize(files[key].decode()).encode()
