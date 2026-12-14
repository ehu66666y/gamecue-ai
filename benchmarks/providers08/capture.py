"""Optional Windows CPU replay. Only the pinned local files and three ephemeral loopback links."""
import argparse
from contextlib import contextmanager, ExitStack
from hashlib import sha256, file_digest
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import permutations
import json
import os
from pathlib import Path
import queue
import re
import runpy
import secrets
import socket
import subprocess
import tempfile
import threading
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOST = "127.0.0.1"
ALIAS = "gamecue-probe"
LIBRARY = re.compile(r"(?:llama-server\.exe|(?:ggml(?:-base|-cpu-[\w-]+)?|llama(?:-common|-server-impl)?|libomp|mtmd)\.dll)")
ARMS = ("direct", "uncached", "cached")
ORDERS = tuple(permutations(ARMS))
ROUTE = "/v1/chat/completions"
BROKER = ROOT / "tests/GameAI.Review.Tests/published_host.py"


def need(ok, text):
    if not ok:
        raise ValueError(text)


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def elapsed(since):
    return (time.perf_counter_ns() - since) // 1000


def free_port():
    with socket.socket() as listener:
        listener.bind((HOST, 0))
        return listener.getsockname()[1]


def quit_process(child):
    if child.poll() is None:
        child.terminate()
    try:
        child.communicate(timeout=8)
    except subprocess.TimeoutExpired:
        child.kill()
        child.communicate(timeout=8)


@contextmanager
def backend(folder, model, reuse):
    # The key never appears in the exported results, argv or diagnostic messages.
    key = secrets.token_hex(32)
    auth = folder / ("cached.key" if reuse else "uncached.key")
    auth.write_text(key + "\n", encoding="ascii")
    port = free_port()
    args = [folder / "llama-server.exe", "-m", model, "--alias", ALIAS, "--offline",
            "--host", HOST, "--port", str(port), "--api-key-file", auth, "--no-webui",
            "--no-webui-mcp-proxy", "--log-disable", "--no-slots", "--no-mmproj",
            "--threads", "2", "--threads-batch", "2", "--parallel", "1", "--fit", "off",
            "--ctx-size", "2048", "--seed", "271", "--temp", "0", "--cache-ram", "0",
            "--cache-prompt" if reuse else "--no-cache-prompt"]
    env = {k: v for k, v in os.environ.items() if k.upper() in {"WINDIR", "SYSTEMROOT", "PROGRAMFILES"}}
    env.update(PATH=str(folder) + ";" + env["SYSTEMROOT"] + r"\System32", USERPROFILE=str(folder),
               TMP=str(folder), TEMP=str(folder), HOME=str(folder), HF_HUB_OFFLINE="1")
    start = time.perf_counter_ns()
    child = subprocess.Popen(args, env=env, cwd=folder, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        while True:
            need(child.poll() is None and elapsed(start) < 45_000_000, "Local llama-server failed to start")
            conn = HTTPConnection(HOST, port, timeout=1)
            try:
                conn.request("GET", "/health")
                reply = conn.getresponse()
                if reply.status == 200 and json.loads(reply.read(2048)).get("status") == "ok":
                    break
            except OSError:
                pass
            finally:
                conn.close()
            time.sleep(0.05)
        boot = elapsed(start)
        conn = HTTPConnection(HOST, port, timeout=2)
        try:
            conn.request("GET", "/v1/models")
            need(conn.getresponse().status == 401, "Upstream must require an ephemeral key")
        finally:
            conn.close()
        need(child.poll() is None, "Upstream exited")
        yield port, key, boot
    finally:
        quit_process(child)


class Observation(BaseHTTPRequestHandler):
    """Measure just the predeclared, per-turn synthetic request. Do not transform its response."""

    def log_message(self, *_):
        pass

    def do_POST(self):
        guard = self.server
        link = None
        try:
            need(self.path == guard.path and not self.headers.get("Authorization"), "Unexpected headers")
            size = int(self.headers["Content-Length"])
            need(0 < size <= 16384, "Body size")
            raw = self.rfile.read(size)
            obj = json.loads(raw)
            system, user = obj["messages"]
            expected = guard.expected
            need(expected and system == {"role": "system", "content": guard.instructions}
                 and user["role"] == "user" and set(user) == {"role", "content"}
                 and json.loads(user["content"]) == expected, "Unexpected model input")
            need(set(obj) == {"messages", "model", "max_completion_tokens", "response_format", "stream"}
                 and obj["model"] == ALIAS and obj["stream"] is False and obj["max_completion_tokens"] == 256
                 and obj["response_format"] == guard.schema, "Unexpected schema")
            with guard.lock:
                need(guard.expected is expected, "One request per window")
                guard.expected = None
            link = HTTPConnection(HOST, guard.upstream[0], timeout=11)
            started = time.perf_counter_ns()
            link.request("POST", ROUTE, raw, {"Content-Type": "application/json",
                                           "Authorization": "Bearer " + guard.upstream[1]})
            response = link.getresponse()
            body = response.read(16385)
            took = elapsed(started)
            need(len(body) <= 16384, "Excess upstream response")
            # Read counters only. Never retain prompts, instructions, generated prose or tokens.
            parsed = json.loads(body)
            timings = parsed.get("timings", {})
            usage = parsed.get("usage", {})
            cached = usage.get("prompt_tokens_details", {}).get("cached_tokens")
            note = {"status": response.status, "us": took, "cache": timings.get("cache_n", cached),
                    "prompt": usage.get("prompt_tokens"), "completion": usage.get("completion_tokens"),
                    "prompt_evaluated": timings.get("prompt_n"), "input": sha256(raw).hexdigest()}
            guard.notes.put(note)
            if guard.probe:
                print("Probe envelope", sorted(parsed), "timing fields", sorted(timings),
                      "choices", sorted(parsed["choices"][0]) if "choices" in parsed else "n/a",
                      "message", sorted(parsed["choices"][0]["message"]) if "choices" in parsed else "n/a")
            self.send_response(response.status)
            self.send_header("Content-Type", response.getheader("Content-Type", "application/json"))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (KeyError, TypeError, ValueError, OSError):
            guard.error.set()
            self.close_connection = True
        finally:
            if link:
                link.close()


@contextmanager
def observe(upstream, probe):
    with ThreadingHTTPServer((HOST, 0), Observation) as server:
        server.path = "/" + secrets.token_hex(12) + ROUTE
        server.upstream, server.expected, server.probe = upstream, None, probe
        server.error, server.lock, server.notes = threading.Event(), threading.Lock(), queue.Queue()
        server.instructions = (ROOT / "src/LSM.GameAI.Review/reviewer.txt").read_text("utf8")
        server.schema = {
            "type": "json_schema",
            "json_schema": {"name": "gamecue_review", "strict": True, "schema": {
                "type": "object", "additionalProperties": False, "required": ["decision", "choiceId"],
                "properties": {"decision": {"type": "string", "enum": ["preview", "clarify", "abstain"]},
                               "choiceId": {"type": ["string", "null"], "enum": ["c1", "c2", "c3", None]}}}}}
        worker = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join(timeout=1)


@contextmanager
def host(dll, helpers, native, model, observation):
    port, token = free_port(), secrets.token_hex(32)
    config = {"TOKEN": token, "PORT": str(port), "ENABLED": "1", "MAX_CALLS": "64",
              "CONCURRENCY": "1", "PER_MINUTE": "60", "BUDGET_MS": "10000"}
    if observation is None:
        config.update(PROVIDER="local", NATIVE_DIR=str(native), GGUF=str(model),
                      GGUF_SHA256=helpers["QWEN"], THREADS="2")
    else:
        config.update(PROVIDER="lan", MODEL=ALIAS, FORMAT="json_schema",
                      ENDPOINT=f"http://{HOST}:{observation.server_port}{observation.path}")
    start = time.perf_counter_ns()
    proc = helpers["launch"](dll, config)
    try:
        ready = queue.Queue()
        threading.Thread(target=lambda: ready.put(proc.stdout.readline()), daemon=True).start()
        provider = "Gguf" if observation is None else "Lan"
        expected = f"GameCue review | {HOST}:{port} | {provider} | bearer required".encode()
        need(ready.get(timeout=30).strip() == expected and proc.poll() is None, "Review host startup failed")
        yield port, token, elapsed(start)
    finally:
        quit_process(proc)


def trial(row, arm, host_info, observation, helpers):
    details = {k: row[k] for k in ("lang", "text", "choices")}
    if observation is not None:
        observation.expected = details
    request = dict(details, revision=row["id"], id=secrets.token_hex(16), deadlineMs=10000)
    start = time.perf_counter_ns()
    result = helpers["post"](host_info[0], host_info[1], request)
    wall = elapsed(start)
    need(result.pop("id") == request["id"] and result.pop("revision") == row["id"], "Mismatched result")
    note = None
    if observation:
        need(not observation.error.is_set() and observation.notes.qsize() <= 1, "Gateway measurement failed")
        if not observation.notes.empty():
            note = observation.notes.get()
        need((observation.expected is None) == (note is not None), "Upstream call still in flight")
        observation.expected = None
    return {"id": row["id"], "arm": arm, "us": wall, "result": result, "http": note}


def probe_turns():
    labels = ["Inspect the green scarf", "Inspect the red scarf", "Inspect the blue scarf"]
    choices = [dict(id=f"c{i}", kind="inspect", label=s, rank=i) for i, s in enumerate(labels, 1)]
    return [dict(id=i, text=text, lang="en", choices=choices) for i, text in enumerate(
        ("Inspect the red scarf.", "Inspect the blue scarf."), 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vendor", type=Path, required=True, help="Existing CPU archive from native/sources.json")
    parser.add_argument("--assets", type=Path, required=True, help="Verified extracted Assets of the x64 Unity kit")
    parser.add_argument("--broker", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--probe", action="store_true", help="Use two public wiring checks, without the test panel")
    mode.add_argument("--record", type=Path, help="A new local directory for this recording")
    args = parser.parse_args()
    need(os.name == "nt", "This optional run is for Windows x64 only")
    dll = (args.broker / "LSM.GameAI.Review.dll").resolve(strict=True)
    assets = args.assets.resolve(strict=True)
    native = assets / "Plugins/x86_64"
    model = assets / "StreamingAssets/gamecue/generate.gguf"
    helpers = runpy.run_path(str(BROKER))
    vendor = args.vendor.resolve(strict=True)
    known = json.loads((ROOT / "native/sources.json").read_text("utf8"))
    need(digest(model) == helpers["QWEN"] and digest(vendor) == known["llama-cpu.zip"]["sha256"],
         "Only the pinned Windows CPU build and the approved 0.5B model are supported")
    if args.probe:
        turns = probe_turns()
    else:
        plan = json.loads((HERE / "plan.json").read_text("utf8"))
        for k, expected in plan["inputs"].items():
            if k not in ("benchmarks/providers08/answers.jsonl", "benchmarks/providers08/judge.jsonl"):
                need(digest(ROOT / k) == expected, "Changed input " + k)
        turns = [json.loads(row) for row in (HERE / "prompts.jsonl").read_text("utf8").splitlines()]
        need(len(turns) == 64, "Expected 64 synthetic prompts")
        args.record.mkdir(parents=True, exist_ok=False)

    startup = {"model": digest(model), "vendor": digest(vendor), "broker": digest(dll), "arms": {}}
    (ROOT / ".artifacts").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / ".artifacts") as name, ExitStack() as resources:
        folder = Path(name)
        with zipfile.ZipFile(vendor) as bundle:
            for entry in bundle.namelist():
                if LIBRARY.fullmatch(entry):
                    with (folder / entry).open("xb") as target:
                        target.write(bundle.read(entry))
        probes = {"direct": None}
        brokers = {}
        for arm in ARMS:
            boot = 0
            if arm != "direct":
                srv = resources.enter_context(backend(folder, model, arm == "cached"))
                boot = srv[2]
                probes[arm] = resources.enter_context(observe(srv, args.probe))
            brokers[arm] = resources.enter_context(host(dll, helpers, native, model, probes[arm]))
            startup["arms"][arm] = {"upstreamUs": boot, "brokerUs": brokers[arm][2]}
        if not args.probe:
            (args.record / "startup.json").write_text(json.dumps(startup, indent=2) + "\n", encoding="ascii",
                                                      newline="\n")
        starts = []
        for i, row in enumerate(turns):
            if i >= 60:
                # Do not include scheduling to respect the per-minute ceiling in request latency.
                time.sleep(max(0.0, 60.5 - (time.monotonic() - starts[i - 60])))
            for arm in ORDERS[i % len(ORDERS)]:
                record = trial(row, arm, brokers[arm], probes[arm], helpers)
                if args.probe:
                    print(record)
                else:
                    with (args.record / "observations.jsonl").open("a", encoding="ascii", newline="\n") as target:
                        target.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")
            starts.append(time.monotonic())
            if not args.probe and (i + 1) % 8 == 0:
                print(i + 1, "of", len(turns), "turns recorded", flush=True)


if __name__ == "__main__":
    main()
