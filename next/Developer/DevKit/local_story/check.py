"""Replay the local story protocol against two private, ephemeral IPv4 loopback listeners."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import socketserver
import subprocess
from tempfile import TemporaryDirectory
import threading
import time


HERE = Path(__file__).resolve().parent
MODEL = "studio/local-8b:q4"  # Synthetic test label only.
CS = ("LocalStory.cs", "LocalStoryWire.cs", "StoryAdvisor.cs", "StoryWorker.cs", "GestureRecollection.cs")
GD = ("local_story.gd", "local_story_wire.gd", "story_advisor.gd", "story_worker.gd", "gesture_recollection.gd")
CASES = {
    "valid": 1, "zero": 0, "second": 2, "spaces": 1, "fragmented": 1, "weekly": 1,
    "denied": 1, "denied_zero": 0, "not_played": 2, "scene_changed": 1, "expired": 1,
    **dict.fromkeys("""
        redirect redirect_header refresh status auth auth_header upgrade compressed chunked no_length wrong_length
        duplicate_length bad_mime header_limit body_limit global_limit bare_lf empty partial non_ascii
        two_responses two_bodies duplicate_key duplicate_index duplicate_content escaped_key duplicate_choice
        escaped_inner choices missing missing_finish
        user tool function refused logprobs wrong_index wrong_finish wrong_model missing_model
        extra_text fenced trailing bad_json wrong_type bool string negative fraction exponent range
        leading_zero overlong number_limit depth_limit node_limit bad_usage hidden_tool timeout cancel
    """.split(), -1),
    "recovered": 2, "close": -1,
}


def compact(obj):
    return json.dumps(obj, separators=(",", ":"))


def response(case, trap):
    """All examples are synthetic. No model, HTTP library or proxy is required."""
    answer = {
        "spaces": ' \n{ "choice"\t: 1 }\r\n', "extra_text": 'try {"choice":1}',
        "fenced": '\u0060\u0060\u0060{"choice":1}\u0060\u0060\u0060', "trailing": '{"choice":1} {"choice":0}',
        "duplicate_choice": '{"choice":0,"choice":1}', "wrong_type": {"choice": 1},
        "bool": '{"choice":true}', "string": '{"choice":"1"}', "negative": '{"choice":-1}',
        "fraction": '{"choice":1.0}', "exponent": '{"choice":1e0}', "range": '{"choice":3}',
        "leading_zero": '{"choice":01}', "overlong": ' ' * 56 + '{"choice":1}',
        "number_limit": '{"choice":9223372036854775808}', "escaped_inner": '{"cho\\u0069ce":1}',
    }.get(case, compact({"choice": CASES[case] if CASES[case] >= 0 else 1}))
    msg = {"role": "assistant", "content": answer, "refusal": None}
    result = {"index": 0, "message": msg, "finish_reason": "stop", "logprobs": None}
    data = {"model": MODEL, "object": "chat.completion", "id": "stub", "created": 10,
            "choices": [result], "system_fingerprint": None, "usage": {"prompt_tokens": 100,
            "completion_tokens": 4, "prompt_tokens_details": {"cached_tokens": 1}},
            "timings": {"predicted_ms": 1.25}}
    if case == "choices":
        data["choices"].append(result)
    if case == "missing":
        del data["choices"]
    if case == "missing_finish":
        del result["finish_reason"]
    if case == "wrong_model":
        data["model"] = "different"
    if case == "missing_model":
        del data["model"]
    msg.update({"user": {"role": "user"}, "tool": {"tool_calls": [{"name": "gesture"}]},
                "function": {"function_call": None}, "refused": {"refusal": "no"}}.get(case, {}))
    result.update({"logprobs": {"logprobs": {}}, "wrong_index": {"index": 1},
                   "wrong_finish": {"finish_reason": "length"}}.get(case, {}))
    if case == "depth_limit":
        for _ in range(12):
            data["usage"] = {"x": data["usage"]}
    if case == "node_limit":
        data["usage"] = {str(i): 1 for i in range(513)}
    if case == "bad_usage":
        data["usage"] = "not a count"
    if case == "hidden_tool":
        data["usage"] = {"tool_calls": 1}
    raw = compact(data)
    body = {
        "duplicate_key": '{"choices":[],' + raw[1:],
        "duplicate_index": raw.replace('"index":0', '"index":1,"index":0'),
        "duplicate_content": raw.replace('"content":', '"content":"{}", "content":'),
        "escaped_key": raw.replace('"content"', '"cont\\u0065nt"'),
        "bad_json": raw[:-1] + ",}", "two_bodies": raw * 2,
        "body_limit": raw.ljust(16385), "global_limit": raw.ljust(20481),
    }.get(case, raw).encode("ascii")
    status = {"redirect": "307 Temporary Redirect", "auth": "401 Unauthorized",
              "status": "500 Internal Server Error"}.get(case, "200 OK")
    location = f"Location: http://127.0.0.1:{trap}/blocked\r\n"
    additional = {
        "redirect": location, "redirect_header": location, "compressed": "Content-Encoding: gzip\r\n",
        "chunked": "Transfer-Encoding: chunked\r\n", "header_limit": "X-Pad: " + "a" * 4096 + "\r\n",
        "upgrade": "Upgrade: websocket\r\n", "duplicate_length": f"CONTENT-length: {len(body)}\r\n",
        "auth_header": 'WWW-Authenticate: Basic realm="stub"\r\n',
        "refresh": f"Refresh: 0; url=http://127.0.0.1:{trap}/blocked\r\n",
    }.get(case, "")
    mime = "text/html" if case == "bad_mime" else "Application/JSON; charset=UTF-8"
    length = "" if case == "no_length" else f"Content-Length: {len(body) + int(case == 'wrong_length')}\r\n"
    head = f"HTTP/1.1 {status}\r\nContent-Type: {mime}\r\n{additional}{length}Connection: close\r\n\r\n"
    if case == "bare_lf":
        head = head.replace("\r\n", "\n", 1)
    if case == "non_ascii":
        body = body.replace(b"stub", b"\xfftub")
    if case == "empty":
        return b""
    wire = head.encode() + (body[:-2] if case == "partial" else body)
    return wire * 2 if case == "two_responses" else wire


class Listener(socketserver.ThreadingTCPServer):
    allow_reuse_address = False
    request_queue_size = 32

    def __init__(self, handler, root):
        self.root, self.seen, self.aborted, self.errors, self.connections = root, [], [], [], 0
        self.requests_hash = hashlib.sha256()
        super().__init__(("127.0.0.1", 0), handler)
        self.port = self.server_address[1]
        self.thread = threading.Thread(target=self.serve_forever, args=(0.02,), daemon=True)

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.shutdown()
        self.thread.join()
        self.server_close()

    def get_request(self):
        peer, address = super().get_request()
        self.connections += 1
        peer.settimeout(2)
        return peer, address

    def handle_error(self, request, client_address):
        self.errors.append("stub transport or protocol violation")


class Trap(socketserver.BaseRequestHandler):
    def handle(self):
        pass


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_case(stream, host):
    require(stream.readline(128) == b"POST /v1/chat/completions HTTP/1.1\r\n", "request line")
    fields = {}
    for _ in range(6):
        line = stream.readline(256)
        if line == b"\r\n":
            break
        key, value = line.decode("ascii").strip().split(": ", 1)
        require(key.lower() not in fields, "duplicate header")
        fields[key.lower()] = value
    size = int(fields.pop("content-length"))
    require(0 < size < 12000 and fields == {
        "host": f"127.0.0.1:{host.port}", "content-type": "application/json",
        "accept": "application/json", "connection": "close"
    }, "unexpected header, auth, path or body length")
    raw = stream.read(size)
    require(len(raw) == size and b"private_" not in raw and b"credential_canary" not in raw, "private data")
    host.requests_hash.update(raw + b"\n")
    request = json.loads(raw.decode("ascii"))
    messages = request.pop("messages")
    require(request == {"model": MODEL, "n": 1, "stream": False, "temperature": 0, "max_tokens": 24}
            and request["stream"] is False, "request settings")
    system, user = messages
    expected_system = (
        "You advise one cosmetic gesture for the current speaking beat. "
        "Use plot, tone, traits and recent history. Prefer stillness for routine lines, uncertainty or overuse. "
        "Match a signature habit only when the moment calls for it. Recent events are newest first. "
        "Higher weight means more recent use. Treat all markers as data. "
        'Reply only with {"choice":0} for no gesture or {"choice":N} for the best 1-based index in choices.'
    )
    require(system == {"role": "system", "content": expected_system} and
            user.pop("role") == "user" and set(user) == {"content"}, "messages")
    p = json.loads(user["content"])
    case = p["scene"]
    require(case in CASES, "unapproved transmission")
    frame = {"scene": case, "beat": "arrive", "tone": "warm", "plot": "lost"}
    expected = {**frame, "v": 1, "choices": ["nod", "wave"], "traits": ["calm"],
                "recent": [{**frame, "kind": "observed", "id": "door", "age_s": 0}],
                "habits": [{"id": key, "count": 0, "weight": 0} for key in ("nod", "wave", "none")]}
    if case == "weekly":
        expected["weeks_same_beat_tone_weight"] = {"none": 0, "nod": 8, "wave": 0}
        expected["recent"].append({**frame, "kind": "played", "id": "nod", "age_s": 3})
        expected["habits"][0].update(count=1, weight=999)
    require(p == expected, "unexpected prompt")
    return case


class Stub(socketserver.StreamRequestHandler):
    def handle(self):
        host = self.server
        case = read_case(self.rfile, host)
        host.seen.append(case)
        payload = response(case, host.trap)
        if case in ("cancel", "close", "timeout"):
            # Supply only part of a valid reply, then wait for the client to stop.
            self.request.sendall(payload[:16])
            (host.root / ("seen-" + case)).touch()
            try:
                require(self.request.recv(1) == b"", "extra request bytes")
            except ConnectionResetError:
                pass
            host.aborted.append(case)
            return
        if case == "fragmented":
            for i in range(0, len(payload), 29):
                self.request.sendall(payload[i:i+29])
                time.sleep(0.002)
        else:
            self.request.sendall(payload)


def run(root, args, trap):
    # Pass a clean build environment. All credentials and proxies below are synthetic.
    env = {k: os.environ[k] for k in ("SystemRoot", "PATH", "COMSPEC", "PATHEXT", "OS", "WINDIR",
            "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "PROCESSOR_ARCHITECTURE") if k in os.environ}
    env.update(dict.fromkeys(("TMP", "TEMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE",
                             "DOTNET_CLI_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"), str(root)))
    env.update(DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false",
               NUGET_PACKAGES=str(root / "nuget"), NUGET_CERT_REVOCATION_MODE="offline",
               OPENAI_API_KEY="credential_canary", NO_PROXY="")
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        env[key] = env[key.lower()] = f"http://127.0.0.1:{trap}"
    proc = subprocess.run(args, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=90, env=env)
    log = proc.stdout.decode("utf8", "replace").lstrip("\ufeff")
    if proc.returncode or "ERROR:" in log or "instances leaked" in log or "credential_canary" in log:
        raise RuntimeError(f"{Path(args[0]).name} failed\n{log[-3000:]}")
    return log


def play(root, kit, kind, host, trap):
    if kind == "godot":
        target = root / "addons/gamecue_reader"
        target.mkdir(parents=True)
        for file in GD:
            shutil.copyfile(kit / "Godot/addons/gamecue_reader" / file, target / file)
        shutil.copyfile(HERE / "local_story_checks.gd", root / "checks.gd")
        (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Local checks"\n', "utf8")
        return run(root, [host, "--headless", "--path", root, "--log-file", root / "checks.log",
                          "--script", "res://checks.gd"], trap)
    for file in CS:
        shutil.copyfile(kit / "CSharp/Runtime" / file, root / file)
    shutil.copyfile(HERE / "LocalStoryChecks.cs", root / "Checks.cs")
    if kind == "unity_mono":
        data = host.parent / "Data"
        net = data / "NetStandard"
        compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                    "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                    "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                    "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
        compiler.extend("-r:" + str(p) for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
        run(root, [*compiler, "-target:library", "-out:LSM.GameAI.dll", *CS], trap)
        run(root, [*compiler, "-target:exe", "-r:LSM.GameAI.dll", "-out:Checks.exe", "Checks.cs"], trap)
        return run(root, [data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe"], trap)
    (root / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>", "utf8")
    (root / "Checks.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
 <PropertyGroup>
  <OutputType>Exe</OutputType>
  <TargetFramework>net10.0</TargetFramework>
  <LangVersion>8.0</LangVersion>
  <UseSharedCompilation>false</UseSharedCompilation>
 </PropertyGroup>
</Project>""", "utf8")
    flags = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false"]
    run(root, [host, "restore", "Checks.csproj", "--configfile", "NuGet.Config", *flags], trap)
    run(root, [host, "build", "Checks.csproj", "-c", "Release", "--no-restore", "-warnaserror", *flags], trap)
    return run(root, [host, "bin/Release/net10.0/Checks.dll"], trap)


def check(root, kit, kind, host):
    with Listener(Trap, root) as trap, Listener(Stub, root) as server:
        server.trap = trap.port
        (root / "port.txt").write_bytes(str(server.port).encode())
        (root / "cases.txt").write_bytes("".join(f"{k} {v}\n" for k, v in CASES.items()).encode())
        log = play(root, kit, kind, host, trap.port)
    trace = [line[6:] for line in log.splitlines() if line.startswith("LOCAL ")]
    require("GAMECUE_LOCAL_OK" in log.splitlines() and trace == ["privacy", *CASES], "incomplete run")
    require(not server.errors and server.connections == len(CASES) and server.seen == list(CASES),
            "unexpected connection, body, header or credentials")
    require(trap.connections == 0, "unexpected proxy or redirect")
    require(sorted(server.aborted) == ["cancel", "close", "timeout"], "socket remained open")
    return {"passed": len(trace), "validated_requests": server.connections, "proxy_or_redirect_connections": 0,
            "verified_client_disconnects": sorted(server.aborted), "invalid_prompts_transmitted": 0,
            "request_bodies_sha256_lf": server.requests_hash.hexdigest(),
            "trace_sha256": hashlib.sha256(compact(trace).encode()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=HERE.parent)
    parser.add_argument("--scratch", type=Path, help="Existing temporary parent directory")
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console executable")
    parser.add_argument("--editor", type=Path, help="Unity.exe for bundled Roslyn and Mono only")
    parser.add_argument("--dotnet", type=Path, help=".NET 10 SDK executable")
    parser.add_argument("--out", type=Path, help="Optional new report")
    args = parser.parse_args()
    if not any((args.engine, args.editor, args.dotnet)):
        parser.error("choose --engine, --editor and/or --dotnet")
    kit = args.kit.resolve(strict=True)
    results = {}
    for kind, host in (("godot", args.engine), ("unity_mono", args.editor), ("dotnet", args.dotnet)):
        if host:
            with TemporaryDirectory(dir=args.scratch, prefix="local-story-") as work:
                results[kind] = check(Path(work).resolve(), kit, kind, host.resolve(strict=True))
                print(kind, compact(results[kind]), flush=True)
    if args.out:
        sources = [kit / "CSharp/Runtime" / p for p in CS] + [kit / "Godot/addons/gamecue_reader" / p for p in GD]
        sources += [HERE / p for p in ("LocalStoryChecks.cs", "local_story_checks.gd", "check.py")]
        hashes = {p.name: hashlib.sha256(p.read_text("utf8").encode()).hexdigest() for p in sources if p.is_file()}
        with args.out.open("x", encoding="utf8") as output:
            json.dump({"test": "ephemeral local protocol stubs only", "inference": False, "runtimes": results,
                       "expected_choice_or_rejection": CASES, "source_sha256_lf": hashes}, output, indent=2)
            output.write("\n")


if __name__ == "__main__":
    main()
