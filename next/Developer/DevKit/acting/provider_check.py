"""Exercise the opt-in model switch in Lantern Lane. Local synthetic fixture only."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check import stage


def sample(folder,engine):
    beats,errors = [],[]
    class Fixture(BaseHTTPRequestHandler):
        def log_message(self,*_):
            pass

        def do_POST(self):
            try:
                self.connection.settimeout(2)
                length = int(self.headers["Content-Length"])
                assert 0<length<16000 and self.path=="/v1/chat/completions"
                req = json.loads(self.rfile.read(length))
                assert req["model"]=="test/fixture" and req["stream"] is False
                data = json.loads(req["messages"][1]["content"])
                assert data["choices"]==["index_raise"] and data["scene"]=="shop"
                assert "actor" not in data and "save" not in data and "line" not in data
                beat = data["beat"]
                if beat=="new_clue":
                    assert data["recent"][0]["beat"]=="welcome" and data["recent"][0]["id"]=="none"
                beats.append(beat)
                choice = {"welcome":0,"new_clue":1,"listen":9,"explain":1}[beat]
                if beat=="explain":
                    time.sleep(.70)
                body = json.dumps({"model":req["model"],"choices":[{"index":0,"finish_reason":"stop",
                    "message":{"role":"assistant","content":json.dumps({"choice":choice})}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type","application/json")
                self.send_header("Content-Length",str(len(body)))
                self.send_header("Connection","close")
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
                if beats[-1:]!=["explain"]:
                    errors.append("unexpected cancellation")
            except Exception as exc:
                errors.append(type(exc).__name__+" "+str(exc))

    stage(folder)
    shutil.copyfile(HERE/"tests/provider_audit.gd",folder/"provider_audit.gd")
    env = dict(os.environ)
    for name in ("APPDATA","LOCALAPPDATA","HOME","USERPROFILE","TEMP","TMP","TMPDIR",
                 "XDG_CACHE_HOME","XDG_DATA_HOME","XDG_CONFIG_HOME"):
        env[name] = str(folder)
    with ThreadingHTTPServer(("127.0.0.1",0),Fixture) as service:
        listener = Thread(target=service.serve_forever,daemon=True)
        listener.start()
        try:
            p = subprocess.run([engine,"--headless","--audio-driver","Dummy","--path",folder,"--log-file",folder/"log.txt",
                                "--script","res://provider_audit.gd","--",str(service.server_port)],cwd=folder,
                               stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,timeout=35)
        finally:
            service.shutdown()
            listener.join(3)
    text = p.stdout.decode("utf8","replace")
    verdict = re.findall(r"ADAPTER_OK (\d+)",text)
    if p.returncode or "ERROR:" in text or errors or len(verdict)!=1 or beats!=["welcome","new_clue","listen","explain"]:
        raise RuntimeError(str((errors,beats))+"\n"+text[-1500:])
    return {"model":"synthetic IPv4 loopback fixture","engine":text.splitlines()[0],"checks":int(verdict[0]),
            "requests":beats,"mode":"headless","outcomes":["still","lifting","invalid","cancelled"]}


if __name__=="__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--engine",type=Path,required=True)
    cmd.add_argument("--out",type=Path)
    cmd.add_argument("--scratch",type=Path)
    args = cmd.parse_args()
    with TemporaryDirectory(prefix="local-cue-",dir=args.scratch) as tmp:
        result = sample(Path(tmp).resolve(strict=True),args.engine.resolve(strict=True))
    print(result)
    if args.out:
        with args.out.open("xb") as f:
            f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
