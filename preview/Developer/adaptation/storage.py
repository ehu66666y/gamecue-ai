"""Small, content-addressed builds. The last active set changes in one replace."""
from __future__ import annotations
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time

from catalog import Incompatible, digest, fingerprint, regular, verify


def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",",":"), allow_nan=False)+"\n").encode()


def key(obj):
    return fingerprint(encode(obj))


def write(path, obj):
    with path.open("xb") as stream:
        stream.write(encode(obj))
        stream.flush()
        os.fsync(stream.fileno())


def unique(pairs):
    obj = dict(pairs)
    verify(len(obj) == len(pairs), "duplicate_json_key")
    return obj


def read(path):
    verify(0 < regular(path) <= 16*1024**2, "invalid_record")
    with path.open("rb") as stream:
        return json.loads(stream.read(), object_pairs_hook=unique)


def directory(path):
    path.mkdir(parents=True, exist_ok=True)
    regular(path, directory=True)
    return path


def under(base, name):
    verify(isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", name),
           "invalid_cache_path")
    path = base
    for segment in name.split("/"):
        verify(segment not in (".",".."), "invalid_cache_path")
        path = path / segment
        if path.exists() or path.is_symlink():
            regular(path, path.is_dir())
    return path


def copy_checked(source, dest, pin):
    regular(source)
    directory(dest.parent)
    with source.open("rb") as src, dest.open("xb") as out:
        shutil.copyfileobj(src, out, 1024 * 1024)
    verify(digest(dest) == pin, "file_changed")


def collect(folder):
    # Include every file even when the platform hides known extensions.
    seen = {}
    def scan(root):
        regular(root, directory=True)
        for p in root.iterdir():
            if p.is_dir():
                scan(p)
            else:
                seen[p.relative_to(folder).as_posix()] = digest(p)
    scan(folder)
    return seen


def publish(stage, dest):
    for attempt in range(7):
        try:
            stage.rename(dest)
            return
        except OSError as error:
            if dest.exists() or getattr(error, "winerror", None) not in (5,32,33) or attempt >= 6:
                raise
            time.sleep(0.015 * (2**attempt))


@contextmanager
def exclusive(root):
    # Use an advisory OS lock. A killed process leaves no stale ownership.
    directory(root)
    lock = root / ".lock"
    if lock.exists() or lock.is_symlink():
        regular(lock)
    with lock.open("a+b") as fp:
        try:
            if os.name == "nt":
                import msvcrt
                fp.seek(0)
                msvcrt.locking(fp.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Incompatible("build_busy") from None
        yield


def active(root):
    pointer = root / "active.json"
    if not pointer.exists() and not pointer.is_symlink():
        return {}
    old = read(pointer)
    verify(isinstance(old,dict) and old.get("format") == "gamecue.local.1"
           and old.get("digest") == key(old.get("roles")) and isinstance(old["roles"], dict)
           and set(old["roles"]) <= {"encoder","story","reader","motion"}, "invalid_active")
    return old["roles"]


def activate(root, entries, delivery=None):
    stamp = key(entries)
    pointer = {"format":"gamecue.local.1","roles":entries,"digest":stamp}
    if delivery is not None:
        pointer["ready"] = delivery
    old = active(root)
    if old == entries and read(root/"active.json")==pointer:
        return stamp, False
    with tempfile.TemporaryDirectory(dir=root, prefix=".publish-") as work:
        src = Path(work) / "new.json"
        write(src, pointer)
        os.replace(src, root/"active.json")
    return stamp, True


def cached(root, family, spec, compute, dry=False):
    parent = under(root, family)
    dest = parent / key(spec)
    def check():
        regular(dest, True)
        result = read(dest/"receipt.json")
        verify(isinstance(result,dict) and result.get("spec")==spec and result.get("contents")==
               collect(dest/"files") and result.get("checksum")==key([spec,result["contents"],result["result"]]),
               "changed_cache")
        return result
    if dest.exists() or dest.is_symlink():
        return dest/"files", check(), True
    if dry:
        return None, None, False
    directory(parent)
    with tempfile.TemporaryDirectory(prefix=".building-",dir=parent) as tmp:
        staging = directory(Path(tmp)/"assembled")
        target = directory(staging/"files")
        report = compute(target,Path(tmp))
        hashes = collect(target)
        verify(bool(hashes), "empty_artifact")
        receipt = dict(spec=spec, contents=hashes, result=report, checksum=key([spec,hashes,report]))
        write(staging/"receipt.json", receipt)
        publish(staging,dest)
    return dest/"files", check(), False
