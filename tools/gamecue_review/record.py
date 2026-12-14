"""Check synthetic prompts offline or record a single pass on an explicitly configured local review broker."""
from collections import deque
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time

# Isolated execution must not import a similarly named module beside a user's panel.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import qualify  # noqa: E402

HOST = "127.0.0.1"
TOKEN_NAME = "GAMECUE_REVIEW_TOKEN"


def require(ok):
    if not ok:
        raise ValueError("Invalid recording")


def prepare(prompt, rotate):
    options = sorted(prompt["choices"], key=lambda c: c["id"])
    if rotate:
        require(len(options) >= 2)
        options = options[1:] + options[:1]
    remap = {f"c{i}": old["id"] for i, old in enumerate(options, 1)}
    choices = [dict(old, id=key) for key, old in zip(remap, options, strict=True)]
    # Only these three fields can cross the broker boundary. In particular,
    # world, family, reference answers and local catalog identities never do.
    return dict(text=prompt["text"], lang=prompt["lang"], choices=choices), remap


def encode(message):
    return json.dumps(message, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf8")


def call(port, token, message, limit_ms):
    link = http.client.HTTPConnection(HOST, port, timeout=limit_ms / 1000 + 1)
    try:
        link.request("POST", "/v1/review", message,
                     {"Content-Type": "application/json", "Authorization": "Bearer " + token})
        response = link.getresponse()
        require(response.status == 200 and response.getheader("Cache-Control") == "no-store")
        require(response.getheader("Content-Encoding") is None)
        media = response.getheader("Content-Type", "").strip().lower()
        require(re.fullmatch(r'application/json(?:\s*;\s*charset\s*=\s*(?:utf-8|"utf-8"))?', media))
        require(response.getheader("Access-Control-Allow-Origin") is None)
        raw = response.read(513)
        require(0 < len(raw) <= 512)
        return qualify.strict_loads(raw.decode("utf8"))
    finally:
        link.close()


def observe(options, token, prompt):
    body, remap = prepare(prompt, options.rotate)
    identity = secrets.token_hex(16)
    # Fresh, opaque envelope IDs. Request order and dataset IDs stay local.
    message = encode(dict(body, id=identity, revision=1, deadlineMs=options.deadline_ms))
    started = time.monotonic_ns()
    reply = call(options.port, token, message, options.deadline_ms)
    us = max(1, (time.monotonic_ns() - started) // 1000)
    require(type(reply) is dict and reply.pop("id", None) == identity)
    require(type(reply.get("revision")) is int and reply.pop("revision") == 1)
    require(reply.get("source") in ("local", options.expect))
    if "choiceId" in reply:
        selected = reply["choiceId"]
        require(type(selected) is str and selected in remap)
        reply["choiceId"] = remap[selected]
    record = {"arm": options.arm, "id": prompt["id"], "promptSha256": qualify.prompt_digest(prompt),
              "rotated": options.rotate, "us": us, "http": None, "result": reply}
    qualify.validate_observation(record, prompt)
    # A late proposal may be useful for a latency study but is no longer a
    # response the requesting application could use before its deadline.
    if us > options.deadline_ms * 1000:
        record["result"] = dict(source="local", decision="abstain", reason="timeout")
    return qualify.validate_observation(record, prompt)


def validate(prompts, options, token=None):
    qualify.validate_arm(options.arm)
    require(1 <= len(prompts) <= 10000 and 1 <= options.deadline_ms <= 10000)
    require(1 <= options.per_minute <= 60)
    if token is not None:
        require(re.fullmatch(r"[a-f0-9]{64}", token) and len(set(token)) >= 8)
        require(token not in options.arm)
    for p in prompts.values():
        message, _ = prepare(p, options.rotate)
        data = encode(message)
        require(len(data) <= 8192)
        if token is not None:
            require(token.encode("ascii") not in data)


def run(options):
    prompts = qualify.read_prompts(options.prompts)
    if options.allow_calls is None:
        validate(prompts, options)
        print(json.dumps({"mode": "offline", "prompts": len(prompts), "calls": 0, "rotated": options.rotate}))
        return 0

    require(options.allow_calls == len(prompts) and options.out is not None and options.expect
            and options.port is not None and 1 <= options.port <= 65535)
    require(not str(options.out).replace("\\", "/").startswith("//"))
    if os.name == "nt":
        require(":" not in str(options.out)[len(options.out.drive):])
    token = os.environ.get(TOKEN_NAME, "")
    validate(prompts, options, token)
    # Reserve an entirely new file before the first HTTP request. A failed
    # session leaves an incomplete capture which the scorer refuses.
    previous = deque()
    with options.out.open("xb") as file:
        for prompt in prompts.values():
            if len(previous) >= options.per_minute:
                wait = 60.05 - (time.monotonic() - previous.popleft())
                if wait > 0:
                    time.sleep(wait)
            record = observe(options, token, prompt)
            previous.append(time.monotonic())
            file.write(encode(record) + b"\n")
            file.flush()
    print(json.dumps({"mode": "recorded", "calls": len(prompts), "rotated": options.rotate}))
    return 0


def main():
    parser = qualify.Parser(prog="record.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("prompts", type=Path, help="Synthetic, reviewed public inputs only. No answer key.")
    parser.add_argument("--arm", required=True, help="Short public name for this configuration")
    parser.add_argument("--rotate", action="store_true",
                        help="Rotate positions one place, keep ranks and restore public choice IDs after the call")
    parser.add_argument("--deadline-ms", type=int, default=4000)
    parser.add_argument("--per-minute", type=int, default=6, help="1..60. Match your broker's available quota.")
    parser.add_argument("--port", type=int, help="Trusted 127.0.0.1 broker port. No URL or automatic discovery.")
    parser.add_argument("--expect", choices=("gguf", "lan", "remote"),
                        help="Check successful reply source. Inspect the broker before authorizing any calls.")
    parser.add_argument("--out", type=Path, help="New JSONL file. Never overwritten.")
    parser.add_argument("--allow-calls", type=int,
                        help="Enable a live evaluation. Must equal the exact number of prompts. Charges may apply.")
    try:
        return run(parser.parse_args())
    except (ValueError, OSError, http.client.HTTPException, RecursionError):
        print("Recording stopped. Check the input, destination, call count, trusted broker and capability. "
              "Partial files are not eligible for scoring.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
