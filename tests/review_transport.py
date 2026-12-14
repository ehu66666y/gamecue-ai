"""Exercise the trusted-host clients with the disabled local broker and a synthetic IPv4 fixture."""
import argparse
from collections import Counter
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".artifacts/review-transport"
HOST = "127.0.0.1"
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PROBE = ROOT / "tests/GameAI.Review.Transport.Tests"
BROKER = ROOT / "src/LSM.GameAI.Review"
CHOICES = [{"id": "c2", "label": "窗边 🔎", "kind": "inspect", "rank": 1},
           {"id": "c1", "label": 'Bring "umbrella" \\', "kind": "bring", "rank": 2}]

# The fixture owns both the expected answers and the malformed response variants.
# Each runtime receives the same list. Invalid data must never result in a preview.
CASES = {
    "preview": "preview|c2|remote|ok",
    "boundary": "preview|c2|remote|ok",
    "chunks": "preview|c1|gguf|ok",
    "clarify": "clarify||lan|ok",
    "model-pass": "abstain||remote|ok",
    "replay": "abstain||local|replay",
    "disabled": "abstain||local|disabled",
    "limit": "abstain||local|limit",
    **{name: "abstain||local|invalid" for name in (
        "wrong-id", "wrong-revision", "missing-id", "unknown-choice", "missing-choice", "extra-action",
        "actor-hash", "duplicate", "escaped-key", "non-integer", "quoted", "leading-zero", "bad-source",
        "local-preview", "local-ok", "provider-error", "confirm", "clarify-id", "null-choice", "tail",
        "trailing-comma", "bad-utf8", "nul", "wrong-type", "missing-type", "double-type", "encoding",
        "wrong-charset", "extra-parameter", "big", "big-chunks")},
    "redirect-post": "abstain||local|unavailable",
    "redirect-get": "abstain||local|unavailable",
    "error": "abstain||local|unavailable",
}


def unique_object(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate request field")
    return data


def payload(name, request):
    answer = {"revision": request["revision"], "id": request["id"], "decision": "preview",
              "choiceId": "c2", "source": "remote", "reason": "ok"}
    if name in ("preview", "chunks", "clarify", "model-pass", "replay", "disabled", "limit"):
        decision, choice, source, reason = CASES[name].split("|")
        answer.update(decision=decision, source=source, reason=reason)
        if choice:
            answer["choiceId"] = choice
        else:
            del answer["choiceId"]
    mutations = {
        "wrong-id": {"id": ("1" if request["id"][0] == "0" else "0") + request["id"][1:]},
        "wrong-revision": {"revision": request["revision"] + 1},
        "unknown-choice": {"choiceId": "c3"},
        "extra-action": {"execute": True},
        "actor-hash": {"actorHash": "a" * 64},
        "bad-source": {"source": "trusted"},
        "local-preview": {"source": "local", "reason": "disabled"},
        "local-ok": {"source": "local", "decision": "abstain"},
        "provider-error": {"reason": "timeout"},
        "confirm": {"decision": "confirm"},
        "clarify-id": {"decision": "clarify"},
        "null-choice": {"decision": "abstain", "choiceId": None},
        "quoted": {"revision": str(request["revision"])},
        "non-integer": {"revision": float(request["revision"])},
    }
    answer.update(mutations.get(name, {}))
    if name == "missing-id":
        del answer["id"]
    if name in ("missing-choice", "local-ok"):
        del answer["choiceId"]
    raw = json.dumps(answer, indent=1).encode()
    return {
        "duplicate": b'{"decision":"abstain",' + raw[1:],
        "escaped-key": b'{"decisi\\u006fn":"abstain",' + raw[1:],
        "leading-zero": raw.replace(b'"revision": ', b'"revision": 0'),
        "tail": raw + b'{}',
        "trailing-comma": raw[:-1] + b',}',
        "bad-utf8": raw + b'\xff',
        "nul": raw + b'\x00',
        "boundary": raw.ljust(512),
        "big": raw.ljust(513),
        "big-chunks": raw.ljust(4096),
    }.get(name, raw)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.errors.append("unexpected GET or redirect")
        self._end(405)

    def _end(self, code):
        self.send_response(code)
        self.send_header("Connection", "close")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        try:
            self._handle()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as error:
            self.server.errors.append(type(error).__name__)
            self.close_connection = True

    def _handle(self):
        self.connection.settimeout(3)
        authority = f"{HOST}:{self.server.server_port}"
        length = int(self.headers.get("Content-Length", "-1"))
        if (self.path != "/v1/review" or self.headers.get_all("Host") != [authority] or
                self.headers.get_all("Authorization") != ["Bearer " + self.server.token] or
                self.headers.get_content_type() != "application/json" or
                any(key in self.headers for key in ("Content-Encoding", "Cookie", "Proxy-Authorization", "Origin"))
                or not 0 < length <= 32768):
            self.server.errors.append("route, headers or size")
            self._end(403)
            return
        request = json.loads(self.rfile.read(length).decode("utf-8"), object_pairs_hook=unique_object)
        revision = request["revision"]
        deadline = 250 if revision in (9000, 9001) else 3000
        if (type(revision) is not int or not re.fullmatch("[a-f0-9]{32}", request["id"]) or request != {
                "id": request["id"], "revision": revision, "text": '找一把 "雨伞" \\ 🔎', "lang": "zh-Hans",
                "choices": CHOICES, "deadlineMs": deadline} or request["id"] in self.server.ids):
            self.server.errors.append("unexpected request envelope")
            self._end(400)
            return
        self.server.ids.add(request["id"])
        self.server.calls.append(revision)
        if revision in (9000, 9001, 9002, 9004):
            if revision != 9000:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", "256")
                self.end_headers()
                self.wfile.write(b'{"id":"')
            # Verify that a timeout or withdrawal tears down the actual socket.
            try:
                if self.connection.recv(1):
                    self.server.errors.append("unexpected bytes after cancellation")
                    return
            except (ConnectionResetError, ConnectionAbortedError):
                pass
            self.server.closed.append(revision)
            self.close_connection = True
            return
        if revision != 9003 and not 1 <= revision <= len(CASES):
            self.server.errors.append("unexpected review")
            self._end(400)
            return
        name = "preview" if revision == 9003 else list(CASES)[revision - 1]
        if name.startswith("redirect-"):
            self.send_response(307 if name == "redirect-post" else 302)
            self.send_header("Location", f"http://{authority}/unexpected")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if name == "error":
            self._end(503)
            return
        raw = payload(name, request)
        self.send_response(200)
        if name != "missing-type":
            self.send_header("Content-Type", {
                "wrong-type": "text/plain",
                "wrong-charset": "application/json; charset=utf-16",
                "extra-parameter": "application/json; version=123",
                "chunks": 'application/json; charset="UTF-8"'
            }.get(name, "application/json; charset=utf-8"))
        if name == "double-type":
            self.send_header("Content-Type", "application/json")
        if name == "encoding":
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Set-Cookie", "ignored=1")
        self.send_header("Connection", "close")
        if name in ("chunks", "big-chunks"):
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for part in (raw[:37], raw[37:]):
                self.wfile.write(f"{len(part):x}\r\n".encode() + part + b"\r\n")
            self.wfile.write(b"0\r\n\r\n")
        else:
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)


def isolated_env():
    env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "LANG",
           "DOTNET_ROOT", "ProgramFiles", "ProgramFiles(x86)", "ProgramData") if key in os.environ}
    home = OUT / "home"
    home.mkdir(exist_ok=True, parents=True)
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME", "XDG_CONFIG_HOME",
                "XDG_CACHE_HOME"):
        env[key] = str(home)
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    return env


@contextmanager
def disabled_broker():
    with socket.socket(socket.AF_INET) as reservation:
        reservation.bind((HOST, 0))
        port = reservation.getsockname()[1]
    token = secrets.token_hex(32)
    env = dict(isolated_env(), GAMECUE_REVIEW_ENABLED="0", GAMECUE_REVIEW_TOKEN=token,
               GAMECUE_REVIEW_PORT=str(port))
    with subprocess.Popen(["dotnet", BROKER / "bin/Release/net10.0/LSM.GameAI.Review.dll"],
                          cwd=OUT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          creationflags=FLAGS) as child:
        try:
            ready = threading.Event()

            def read_startup():
                expected = f"GameCue review | {HOST}:{port} | Disabled | bearer required".encode()
                if child.stdout.readline().strip() == expected:
                    ready.set()

            threading.Thread(target=read_startup, daemon=True).start()
            if not ready.wait(8) or child.poll() is not None:
                raise RuntimeError("Disabled broker did not start on the reserved IPv4 port.")
            yield str(port), token
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()


def exercise(label, command):
    with disabled_broker() as (port, token), ThreadingHTTPServer((HOST, 0), Handler) as server:
        server.token = secrets.token_hex(32)
        server.calls, server.closed, server.errors, server.ids = [], [], [], set()
        env = dict(isolated_env(), GAMECUE_TRANSPORT_PORT=str(server.server_port),
                   GAMECUE_TRANSPORT_TOKEN=server.token, GAMECUE_TRANSPORT_BROKER_PORT=port,
                   GAMECUE_TRANSPORT_BROKER_TOKEN=token,
                   GAMECUE_TRANSPORT_CASES=",".join(f"{k}|{v}" for k, v in CASES.items()))
        # A proxy request would carry an absolute URI. The fixture rejects and records it.
        for key in ("HTTP_PROXY", "ALL_PROXY"):
            env[key] = f"http://{HOST}:{server.server_port}"
            if os.name != "nt":
                env[key.lower()] = env[key]
        thread = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            run = subprocess.run(command, cwd=OUT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 encoding="utf-8", errors="replace", timeout=35, creationflags=FLAGS)
            if any(secret in run.stdout for secret in (token, server.token, "窗边", "雨伞")):
                raise RuntimeError(f"{label} logged a capability or request data.")
            log = run.stdout
            marker = re.search(r"GAMECUE_REVIEW_TRANSPORT checks=[1-9]\d*", log)
            if run.returncode or not marker or "ERROR:" in log or "FAIL:" in log or server.errors:
                raise RuntimeError(f"{label} failed after {len(server.calls)} calls: {server.errors}\n{log[-1800:]}")
            end = time.monotonic() + 1
            while len(server.closed) < 4 and time.monotonic() < end:
                time.sleep(0.01)
        finally:
            server.shutdown()
            thread.join(timeout=5)
        expected = [*range(1, len(CASES) + 1), *range(9000, 9005)]
        if (server.errors or Counter(server.calls) != Counter(expected) or
                sorted(server.closed) != [9000, 9001, 9002, 9004]):
            raise RuntimeError(f"{label} unexpected dispatches or leaked connection: {server.errors} {server.closed}")
        print(label, marker[0], "disabled=1", f"fixture={len(server.calls)}", "closed=4", flush=True)


def build(project):
    for args in (["restore", project, "--configfile", ROOT / "NuGet.Config"],
                 ["build", project, "--no-restore", "-c", "Release"]):
        subprocess.run(["dotnet", *args], cwd=ROOT, check=True, timeout=120, creationflags=FLAGS)


def mono_probe(editor):
    data = editor.resolve(strict=True).parent / "Data"
    net = data / "NetStandard"
    common = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
              "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
              "-define:UNITY_2022_3_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_STANDALONE_WIN",
              "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    common += ["-r:" + str(p) for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
    runtime = ROOT / "packages/com.lsm.gameai/Runtime"
    dll, exe = OUT / "LSM.GameAI.dll", OUT / "TransportSmoke.exe"
    subprocess.run([*common, "-target:library", "-out:" + str(dll), *sorted(runtime.rglob("*.cs"))],
                   cwd=OUT, check=True, timeout=60, creationflags=FLAGS)
    subprocess.run([*common, "-target:exe", "-out:" + str(exe), "-r:" + str(dll), PROBE / "Program.cs"],
                   cwd=OUT, check=True, timeout=60, creationflags=FLAGS)
    return [data / "MonoBleedingEdge/bin/mono.exe", exe]


def godot_probe(engine):
    target = OUT / "project"
    for name in ("addons/gamecue_ai/review_client.gd", "addons/gamecue_ai/review_wire.gd", "tests/review_transport.gd"):
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "godot" / name, target / name)
    (target / "project.godot").write_text(
        'config_version=5\n\n[application]\nconfig/name="GameCue review transport"\n', encoding="utf-8")
    return [engine.resolve(strict=True), "--headless", "--path", target, "--script", "res://tests/review_transport.gd"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor", type=Path, help="Also compile and run on Unity 2022.3 Mono using this Unity.exe")
    parser.add_argument("--godot", type=Path, help="Also run the native Godot 4.8 console executable")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    build(BROKER)
    build(PROBE)
    exercise(".NET", ["dotnet", PROBE / "bin/Release/net10.0/GameAI.Review.Transport.Tests.dll"])
    if args.editor:
        exercise("Unity Mono", mono_probe(args.editor))
    if args.godot:
        exercise("Godot", godot_probe(args.godot))
