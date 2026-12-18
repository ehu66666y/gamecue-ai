"""Identify data by content. No imports or execution from a model directory."""
from __future__ import annotations
import hashlib
import math
from pathlib import Path
import re
import stat
import struct

MAX_MODELS = 24
MAX_GGUF = 64 * 1024**3
FIXED = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
# ggml block size and physical byte count for basic formats. New/incompatible
# formats must never be guessed from a suffix or sent to the bundled quantizer.
BLOCK = {0:(1,4), 1:(1,2), 2:(32,18), 3:(32,20), 6:(32,22), 7:(32,24),
         8:(32,34), 9:(32,40), 10:(256,84), 11:(256,110), 12:(256,144),
         13:(256,176), 14:(256,210), 15:(256,292),
         24:(1,1), 25:(1,2), 26:(1,4), 27:(1,8), 28:(1,8), 30:(1,2)}
FLOAT = {0, 1, 30}


class Incompatible(ValueError):
    """Stable, non-sensitive reason to keep the previous installation."""


def verify(ok, code):
    if not ok:
        raise Incompatible(code)


def regular(path, directory=False):
    info = path.lstat()
    test = stat.S_ISDIR if directory else stat.S_ISREG
    verify(test(info.st_mode) and not (getattr(info, "st_file_attributes", 0) &
           getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024)), "unexpected_link_or_device")
    return info.st_size


def digest(path):
    regular(path)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def small(data):
    verify(len(data) >= 40 and fingerprint(data[:-32]) == data[-32:].hex(), "bad_model_checksum")
    if data[:4] == b"GCG1":
        verify(len(data) == 141 and data[4:8] == bytes([6,8,5,64]) and 128 not in data[8:-32],
               "invalid_gesture")
        return {"role":"motion", "format":"GCG1", "precision":"int8"}
    verify(data[:4] == b"GC09", "unsupported_format")
    a,b,count = struct.unpack_from("<iii", data, 4)
    verify(a > 0 and b > 0 and 1 <= count <= 65536 and 48 + 14 * count == len(data),
           "invalid_speech")
    prior = -(1 << 31)
    for (key,) in struct.iter_unpack("<i10x", data[16:-32]):
        verify(key > prior, "invalid_speech_order")
        prior = key
    return {"role":"reader", "format":"GC09", "precision":"int8"}


class Header:
    def __init__(self, stream, size):
        self.stream = stream
        self.size = size
        self.limit = min(size, 128 * 1024**2)
        self.strings = 0

    def take(self, n):
        verify(0 <= n <= self.limit - self.stream.tell(), "truncated_or_large_header")
        raw = self.stream.read(n)
        verify(len(raw) == n, "truncated_header")
        return raw

    def skip(self, n):
        verify(0 <= n <= self.limit - self.stream.tell(), "truncated_or_large_header")
        self.stream.seek(n, 1)

    def number(self, kind):
        code = "<" + FIXED[kind]
        return struct.unpack(code, self.take(struct.calcsize(code)))[0]

    def text(self, limit):
        n = self.number(10)
        verify(n <= limit, "oversize_metadata")
        try:
            return self.take(n).decode("utf8")
        except UnicodeError:
            raise Incompatible("invalid_metadata") from None

    def value(self, kind, key):
        if kind in FIXED:
            return self.number(kind)
        if kind == 8:
            if key in ("general.architecture", "general.type"):
                return self.text(96)
            self.skip(self.number(10))
        elif kind == 9:
            sub = self.number(4)
            n = self.number(10)
            verify(n <= 4_000_000 and (sub in FIXED or sub == 8), "invalid_gguf_array")
            if sub == 8:
                self.strings += n
                verify(self.strings <= 2_000_000, "metadata_limit")
                for _ in range(n):
                    self.skip(self.number(10))
            else:
                self.skip(n * struct.calcsize("<" + FIXED[sub]))
        else:
            raise Incompatible("invalid_metadata_type")
        return None

    def read(self):
        verify(self.take(4) == b"GGUF", "not_gguf")
        version = self.number(4)
        verify(version in (2,3), "unsupported_gguf_version")
        tensors, fields = self.number(10), self.number(10)
        verify(0 < tensors <= 100000 and 0 < fields <= 50000, "invalid_gguf_counts")
        meta = {}
        for _ in range(fields):
            key = self.text(1024)
            verify(key not in meta and key and "\x00" not in key, "duplicate_or_empty_key")
            meta[key] = self.value(self.number(4), key)
        arch = meta.get("general.architecture")
        verify(type(arch) is str and re.fullmatch(r"[a-z0-9._-]{1,63}", arch), "missing_architecture")
        verify(meta.get("general.type","model") == "model", "adapter_needs_base")
        for field, expected in (("split.count",1),("split.no",0),("split.tensors.count",tensors)):
            verify(field not in meta or type(meta[field]) is int and meta[field]==expected, "split_gguf")
        align = meta.get("general.alignment",32)
        verify(type(align) is int and 8 <= align <= 4096 and not align & (align - 1), "invalid_alignment")
        types, names, spans = set(), set(), []
        for _ in range(tensors):
            name = self.text(255)
            verify(name and "\x00" not in name and name not in names, "invalid_tensor_name")
            names.add(name)
            ndim = self.number(4)
            verify(1 <= ndim <= 4, "invalid_dimensions")
            shape = [self.number(10) for _ in range(ndim)]
            verify(all(0 < n < (1<<32) for n in shape), "invalid_extent")
            kind, offset = self.number(4), self.number(10)
            verify(kind in BLOCK, "unsupported_tensor_encoding")
            block, unit = BLOCK[kind]
            verify(shape[0] % block == 0 and offset % align == 0, "invalid_tensor_alignment")
            spans.append((offset, offset + math.prod(shape)//block * unit))
            types.add(kind)
        start = (self.stream.tell() + align - 1) // align * align
        end = 0
        for left,right in sorted(spans):
            verify(left >= end and start + right <= self.size, "overlap_or_truncated_tensor")
            end = right
        pooling = meta.get(arch+".pooling_type")
        dimension = meta.get(arch+".embedding_length")
        verify(arch+".pooling_type" not in meta or type(pooling) is int and pooling in (0,1,2,3,4), "invalid_pooling")
        verify(type(dimension) is int and 0 < dimension <= 131072, "invalid_embedding_width")
        if pooling in (1,2,3) or arch in ("bert","nomic-bert","nomic-bert-moe","modern-bert"):
            verify(pooling != 4, "ranking_needs_adapter")
            role = "encoder"
        elif pooling == 4:
            raise Incompatible("ranking_needs_adapter")
        else:
            role = "story"
        return {"role":role, "format":"GGUF", "architecture":arch, "version":version,
                "dimension":dimension, "pooling":pooling, "types":sorted(types),
                "precision":"float" if types <= FLOAT else "prequantized"}


def inspect(path):
    path = Path(path)
    size = regular(path)
    verify(0 < size <= MAX_GGUF, "model_size_limit")
    with path.open("rb") as stream:
        magic = stream.read(4)
        stream.seek(0)
        if magic == b"GGUF":
            record = Header(stream, size).read()
        elif magic in (b"GCG1", b"GC09"):
            verify(size <= 48 + 65536 * 14, "invalid_model_size")
            record = small(stream.read(size))
        else:
            raise Incompatible("unsupported_format")
    return {**record, "bytes":size, "sha256":digest(path)}


def inventory(folder):
    regular(folder, directory=True)
    files = []
    for path in folder.iterdir():
        if path.name in (".gitkeep",".DS_Store","Thumbs.db","desktop.ini"):
            continue
        verify(len(files) < MAX_MODELS, "too_many_inputs")
        files.append(path)
    verify(files,"empty_inbox")
    return sorted(files, key=lambda p:p.name)
