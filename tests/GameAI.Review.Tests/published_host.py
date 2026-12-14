"""Check the packaged .NET process with synthetic requests over IPv4 loopback only."""

import argparse
import http.client
import json
import os
from pathlib import Path
import queue
import secrets
import socket
import subprocess
import threading

PREFIX = "GAMECUE_REVIEW_"
QWEN = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
HOST = "127.0.0.1"


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def launch(dll, settings):
    # In particular, inherit no provider credentials, proxy, ASP.NET or startup hook settings.
    keep = {"PATH", "WINDIR", "SYSTEMROOT", "PROGRAMFILES", "TEMP", "TMP", "TMPDIR", "DOTNET_ROOT",
            "USERPROFILE", "HOME", "DOTNET_CLI_HOME"}
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    env.update({PREFIX + k: v for k, v in settings.items()})
    return subprocess.Popen(["dotnet", str(dll)], cwd=dll.parent, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def rejected(dll, settings, name):
    with launch(dll, settings) as process:
        try:
            out, err = process.communicate(timeout=8)
        finally:
            if process.poll() is None:
                process.kill()
        expected = f"Invalid or missing {PREFIX}{name}.".encode()
        check(process.returncode == 2 and not out and err.strip() == expected,
              f"Unexpected startup result for invalid {name}")


def post(port, token, body, expected_status=200):
    client = http.client.HTTPConnection(HOST, port, timeout=12)
    try:
        client.request("POST", "/v1/review", json.dumps(body),
                       {"Content-Type": "application/json", "Authorization": "Bearer " + token})
        reply = client.getresponse()
        raw = reply.read(513)
        check(reply.status == expected_status and len(raw) <= 512, "Unexpected status or response size")
        check(reply.getheader("Cache-Control") == "no-store" and not reply.getheader("Access-Control-Allow-Origin"),
              "Unexpected caching or cross-origin headers")
        if expected_status == 401:
            check(not raw, "Unauthorized response disclosed a body")
            return None
        return json.loads(raw.decode("ascii"))
    finally:
        client.close()


def probe(dll, native):
    with socket.socket() as listener:
        listener.bind((HOST, 0))
        port = listener.getsockname()[1]
    token = secrets.token_hex(32)
    settings = {"TOKEN": token, "PORT": str(port)}
    if native:
        settings.update(ENABLED="1", PROVIDER="local", NATIVE_DIR=os.environ[PREFIX + "NATIVE_DIR"],
                        GGUF=os.environ[PREFIX + "GGUF"], GGUF_SHA256=QWEN, BUDGET_MS="10000")
    with launch(dll, settings) as process:
        try:
            ready = queue.Queue()
            threading.Thread(target=lambda: ready.put(process.stdout.readline()), daemon=True).start()
            line = ready.get(timeout=30)
            provider = "Gguf" if native else "Disabled"
            check(line.strip() == f"GameCue review | {HOST}:{port} | {provider} | bearer required".encode()
                  and process.poll() is None, "Expected loopback process did not start")
            identity = {"id": secrets.token_hex(16), "revision": 9}
            request = dict(identity, text="Please bring me the umbrella by the window.", lang="en",
                           deadlineMs=10000, choices=[
                               {"id": "c1", "kind": "bring", "label": "Get the umbrella by the door", "rank": 1},
                               {"id": "c2", "kind": "bring", "label": "Get the umbrella by the window", "rank": 2}])
            post(port, "wrong", request, 401)
            first = (dict(identity, decision="preview", choiceId="c2", source="gguf", reason="ok") if native
                     else dict(identity, decision="abstain", source="local", reason="disabled"))
            again = dict(identity, decision="abstain", source="local", reason="replay" if native else "disabled")
            check(post(port, token, request) == first, "Unexpected decision")
            check(post(port, token, request) == again, "Unexpected replay handling")
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                out, err = process.communicate(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
            check(token.encode() not in out + err and b"umbrella" not in out + err, "Sensitive process output")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Publish or build directory containing LSM.GameAI.Review.dll")
    parser.add_argument("--native", action="store_true", help="Also use the verified Win64 CPU SDK and Qwen 0.5B")
    args = parser.parse_args()
    dll = (args.directory / "LSM.GameAI.Review.dll").resolve(strict=True)
    rejected(dll, {}, "TOKEN")
    rejected(dll, {"TOKEN": secrets.token_hex(32), "ENABLED": "1"}, "PROVIDER")
    probe(dll, False)
    if args.native:
        probe(dll, True)
    print("Passed packaged broker startup, authentication, disabled mode" +
          (" and real local GGUF review with replay protection." if args.native else "."))


if __name__ == "__main__":
    main()
