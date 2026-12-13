"""Read tensor types, never infer precision from a file name or requantize packed weights."""
from pathlib import Path
import re
import struct
import subprocess


def source_is_float(path):
    length = path.stat().st_size
    with path.open("rb") as stream:
        def number(fmt):
            return struct.unpack("<" + fmt, stream.read(struct.calcsize("<" + fmt)))[0]

        def skip(size):
            if size > length - stream.tell():
                raise ValueError("Invalid GGUF length")
            stream.seek(size, 1)

        def skip_field(kind, count=1):
            sizes = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
            if kind == 8 and count <= 2000000:
                for _ in range(count):
                    skip(number("Q"))
            elif kind in sizes:
                skip(count * sizes[kind])
            else:
                raise ValueError("Unsupported metadata type")

        if stream.read(4) != b"GGUF" or number("I") not in (2, 3):
            raise ValueError("Expected little-endian GGUF v2/v3.")
        tensors, fields = number("Q"), number("Q")
        if not 1 <= tensors <= 1000000 or fields > 100000:
            raise ValueError("Invalid GGUF counts.")
        for _ in range(fields):
            skip(number("Q"))
            kind = number("I")
            if kind == 9:
                skip_field(number("I"), number("Q"))
            else:
                skip_field(kind)
        for _ in range(tensors):
            skip(number("Q"))
            skip(8 * number("I"))
            if number("I") not in (0, 1, 30):  # F32 / F16 / BF16
                return False
            skip(8)
        return True


def candidates(source, quantizer, work, threads):
    floating = source_is_float(source)
    if not floating or quantizer is None:
        yield ("original-float" if floating else "prequantized"), source, []
        return
    for precision in ("Q8_0", "Q4_K_M"):
        target = work / (precision + ".gguf")
        result = subprocess.run([quantizer, source, target, precision, str(threads)],
                                cwd=work, capture_output=True, timeout=1800,
                                encoding="utf-8", errors="replace")
        log = result.stdout + result.stderr
        if result.returncode or not target.is_file() or source_is_float(target):
            raise RuntimeError(f"Quantization failed ({precision}) {log[-480:]}")
        warnings = re.findall(r"\d+ of \d+ tensor\(s\) required fallback quantization", log)
        yield precision, target, warnings
