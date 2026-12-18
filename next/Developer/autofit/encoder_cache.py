"""Append-only records in a private SQLite cache, plus immutable, hash-named exports."""
from __future__ import annotations

from contextlib import closing, contextmanager
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sqlite3
import struct
import tempfile

if __package__:
    from . import encoder_host as host
else:
    import encoder_host as host


DATABASE = "encoder-v1.sqlite3"


@contextmanager
def transaction(root):
    root.mkdir(parents=True, exist_ok=True)
    path = host.plain_path(root / DATABASE)
    with closing(sqlite3.connect(path, timeout=30)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA synchronous=FULL")
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS cache (kind TEXT, key TEXT, data BLOB NOT NULL, "
                       "seal TEXT NOT NULL, PRIMARY KEY(kind, key)) WITHOUT ROWID")
            yield Cache(db)


def _seal(kind, key, data):
    # Bind the address as well as the value. Swapping two intact same-width rows must fail.
    return sha256(host.canonical([kind, key]) + data).hexdigest()


class Cache:
    def __init__(self, db):
        self.db = db

    def get(self, kind, key):
        row = self.db.execute("SELECT data, seal FROM cache WHERE kind=? AND key=?",
                              (kind, key)).fetchone()
        if row is None:
            return None
        data, seal = row
        if not isinstance(data, bytes) or _seal(kind, key, data) != seal:
            raise ValueError("cache-integrity")
        return data

    def put(self, kind, key, data):
        self.db.execute("INSERT INTO cache VALUES (?, ?, ?, ?)",
                        (kind, key, data, _seal(kind, key, data)))

    def read(self, kind, key):
        data = self.get(kind, key)
        return None if data is None else json.loads(data)

    def write(self, kind, key, value):
        self.put(kind, key, host.canonical(value))


def _shape(shape, options):
    for key, limit in (("dimension", host.WIDTH_LIMIT), ("pooling", 3)):
        value = shape[key]
        if type(value) is not int or not 1 <= value <= limit or value != options.get(key, value):
            raise ValueError(key + "-mismatch")


def _validate(row, width):
    if (len(row) != width or
            not math.isclose(math.fsum(v * v for v in row), 1.0, rel_tol=1e-10)):
        raise ValueError("vector-integrity")


class Vectors:
    """The feature space includes the full model, adapter, preprocessing and observed shape."""
    def __init__(self, cache, backend, source, digest, options, threads):
        self.cache, self.backend, self.source = cache, backend, source
        self.digest, self.options, self.threads = digest, options, threads
        self.base = host.fingerprint([digest, backend.identity, options["prefix"], threads, "l2-f64-v1"])
        self.shape = cache.read("shape", self.base)
        self.encoded = self.hits = 0
        if self.shape is not None:
            self._bind(self.shape)

    def _bind(self, shape):
        _shape(shape, self.options)
        self.shape = shape
        self.space = host.fingerprint([self.base, shape])
        self.codec = struct.Struct("<%dd" % shape["dimension"])

    def fetch(self, texts):
        features, missing = {}, []
        for text in dict.fromkeys(texts):
            data = None
            if self.shape:
                data = self.cache.get("vector", host.fingerprint([self.space, text]))
            if data is None:
                missing.append(text)
                continue
            if len(data) != self.codec.size:
                raise ValueError("vector-integrity")
            features[text] = self.codec.unpack(data)
            _validate(features[text], self.shape["dimension"])
            self.hits += 1
        if missing:
            inputs = [self.options["prefix"] + text for text in missing]
            shape, rows = self.backend.encode(self.source, self.digest, inputs, self.threads)
            if self.shape is None:
                self._bind(shape)
                self.cache.write("shape", self.base, shape)
            elif shape != self.shape:
                raise ValueError("encoder-shape-changed")
            for text, row in zip(missing, rows, strict=True):
                _validate(row, self.shape["dimension"])
                features[text] = row
                self.cache.put("vector", host.fingerprint([self.space, text]), self.codec.pack(*row))
                self.encoded += 1
        return features


def publish(root, seal, data):
    """Publish complete files only. Never overwrite a present but invalid profile."""
    directory = host.plain_path(root / "artifacts")
    directory.mkdir(exist_ok=True)
    target = host.plain_path(directory / (seal + ".json"))
    created = False
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as stream:
            tmp = Path(stream.name)
        try:
            with tmp.open("wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                if os.name == "nt":
                    tmp.rename(target)  # Windows rename fails when a destination already exists.
                else:
                    os.link(tmp, target)
                created = True
            except FileExistsError:
                pass
        finally:
            tmp.unlink(missing_ok=True)
    if host.digest(target) != seal:
        raise ValueError("artifact-integrity")
    return target.relative_to(root).as_posix(), created
