"""Verify the short replacement workflow with an isolated, pinned CPU worker.

The adapter below exists for this test only. Its ephemeral socket receives
three synthetic requests from the released C# LocalStory code. The worker
chooses the action. No file, scene text or save is supplied by the user.
"""
from contextlib import contextmanager
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import queue
import socketserver
import subprocess
import sys
import tempfile
import threading

MODEL = "qwen2.5-0.5b-q4_k_m"
PIN = "5762f14f6b56dea77043cc6dc40983cd87a1bbf78a5993b0fec6aae5b9096ef2"
WORKER_MANIFEST = "1af40e8dd133bccdc8ac70c4604a5f67f63d109129d072499fa59939a0c8f8b7"
BEATS = ("welcome","new_clue","explain")
INSTRUCTIONS_SHA256 = "775d0e8adf2aa667bc7b61736bc13f3678e5bb0e2cd972f6973b3cce4d42b699"


def require(value, why):
    if not value:
        raise ValueError(why)


@contextmanager
def launch(worker):
    require(sha256((worker/"manifest.json").read_bytes()).hexdigest()==WORKER_MANIFEST,"manifest")
    files=json.loads((worker/"manifest.json").read_bytes())["assets"]
    require({x.name for x in (worker/"assets").iterdir()}==set(files),"allowlisted assets")
    for name,digest in [("StoryWorker.exe",PIN),*(("assets/"+k,v) for k,v in files.items())]:
        with (worker/name).open("rb") as src:
            h=sha256()
            for block in iter(lambda:src.read(2**20),b""):
                h.update(block)
            require(h.hexdigest()==digest,name)
    q=queue.Queue(maxsize=8)
    env = {k:os.environ[k] for k in ("SystemRoot","WINDIR","TEMP","TMP","PROCESSOR_ARCHITECTURE")
           if k in os.environ}
    with subprocess.Popen([worker/"StoryWorker.exe",str(os.getpid())],cwd=worker,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,
                          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
        def receive():
            for line in proc.stdout:
                q.put(line.decode("ascii").strip(),timeout=2)
        task=threading.Thread(target=receive,daemon=True)
        task.start()
        try:
            require(q.get(timeout=18)=="ready","load")
            def ask(job,system,prompt):
                count=len(json.loads(prompt)["choices"])
                line=f"{job}\t{count}\t3000\t{system}\t{prompt}\n"
                proc.stdin.write(line.encode("ascii"))
                proc.stdin.flush()
                response=q.get(timeout=5)
                serial,text=response.split("\t",1)
                require(serial==str(job) and text in ['{"choice":'+str(i)+'}' for i in range(count+1)],"identity")
                return text
            yield ask
        finally:
            if proc.poll() is None:
                try:
                    proc.stdin.write(b"stop\n")
                    proc.stdin.flush()
                    proc.wait(timeout=5)
                except (OSError,subprocess.TimeoutExpired):
                    proc.kill()
                    proc.wait(timeout=5)
            task.join(timeout=3)
        require(proc.returncode==0 and not task.is_alive(),"worker cleanup")


class Probe(socketserver.StreamRequestHandler):
    timeout=4
    def handle(self):
        index=len(self.server.results)
        require(index<len(BEATS),"extra request")
        require(self.rfile.readline(120)==b"POST /v1/chat/completions HTTP/1.1\r\n","path")
        headers={}
        for _ in range(8):
            line=self.rfile.readline(320)
            if line==b"\r\n":break
            k,v=line.decode("ascii").strip().split(":",1)
            require(k not in headers,"duplicate")
            headers[k]=v.strip()
        n=int(headers.pop("Content-Length"))
        require(0<n<8192 and headers=={"Host":"127.0.0.1:"+str(self.server.server_address[1]),
            "Content-Type":"application/json","Accept":"application/json","Connection":"close"},"headers")
        body=json.loads(self.rfile.read(n))
        sysmsg,query=body.pop("messages")
        require(body==dict(model=MODEL,stream=False,n=1,temperature=0,max_tokens=24),"model")
        require(set(sysmsg)==set(query)=={"role","content"} and
                sysmsg["role"]=="system" and query["role"]=="user","prompt")
        content=query["content"]
        catalog=["index_raise","small_nod"] if index==2 else ["index_raise"]
        expected=dict(v=1,traits=["expressive"],choices=catalog,recent=[],
                      habits=[dict(id=g,count=0,weight=0) for g in [*catalog,"none"]],
                      scene="shop",plot="lost_property" if index else "first_visit",
                      beat=BEATS[index],tone=("calm","excited","emphatic")[index])
        require(content==json.dumps(expected,separators=(",",":")) and
                sha256(sysmsg["content"].encode("ascii")).hexdigest()==INSTRUCTIONS_SHA256,"fixed cues")
        raw=self.server.answer(index+1,sysmsg["content"],content)
        choice=json.loads(raw)["choice"]
        self.server.results.append((["still"]+catalog)[choice])
        msg=dict(role="assistant",content=raw)
        buf=json.dumps(dict(model=MODEL,choices=[dict(index=0,finish_reason="stop",message=msg)])).encode()
        self.wfile.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "+
                          str(len(buf)).encode()+b"\r\nConnection: close\r\n\r\n"+buf)


def check(kit,worker,root):
    executable=[sys.executable,"-I","-B","-S"]
    result={"format":"gamecue-swap-check-v1","worker":PIN,"workerManifest":WORKER_MANIFEST}
    def test(name,role,*args,success=True):
        path=root/(name+".json")
        p=subprocess.run([*executable,kit/"check_swap.py",role,*args,"--out",path],
                         stdin=subprocess.DEVNULL,cwd=root,timeout=150)
        data=json.loads(path.read_bytes())
        require(p.returncode==int(not success) and data["passed"] is success and
                data["engineRun"] is False and data["role"]==role and data["host"]=="dotnet",name)
        return data

    for role in ("motion","reader","story"):
        result[role]=test(role,role)
    require(result["reader"]["episodes"]==420 and result["reader"]["checks"]["exact"]==420,
            "bundled reader development cases")
    require(result["story"]["inference"] is False and result["story"]["checks"]["passed"]==74,
            "fixture coverage")
    baseline=result["motion"]
    require(baseline["origin"]=="embedded" and baseline["sameAsEmbedded"] and baseline["changedSamples"]==0
            and baseline["samples"]==5632 and baseline["curveSha256"]==baseline["embeddedCurveSha256"],
            "motion baseline")
    custom=root/"fresh.bytes"
    # Train just this test's extra 141-byte example once, outside the timed checks.
    subprocess.run([*executable,kit/"gesture/authoring/train.py",kit/"gesture/data/keyframes.csv","--out",custom],
                   check=True,cwd=root,timeout=45)
    result["custom"]=test("custom","motion","--weights",custom)
    supplied=result["custom"]
    require(supplied["origin"]=="provided" and not supplied["sameAsEmbedded"] and
            supplied["sha256"]==sha256(custom.read_bytes()).hexdigest()!=baseline["sha256"] and
            supplied["embeddedSha256"]==baseline["sha256"] and
            supplied["embeddedCurveSha256"]==baseline["curveSha256"]!=supplied["curveSha256"] and
            supplied["samples"]==baseline["samples"] and 0<supplied["changedSamples"]<=supplied["samples"],
            "custom profile must produce a different curve on matched inputs")
    damaged=root/"corrupt.bytes"
    buf=bytearray(custom.read_bytes())
    buf[12]^=1
    damaged.write_bytes(buf)
    result["corrupt"]=test("corrupt","motion","--weights",damaged,success=False)
    require(result["corrupt"]["origin"]=="provided" and
            result["corrupt"]["error"]=="Invalid GCG1 profile or checksum","corrupt profile")
    with launch(worker) as answer, socketserver.TCPServer(("127.0.0.1",0),Probe) as server:
        server.results=[]
        server.answer=answer
        task=threading.Thread(target=server.serve_forever,args=(0.025,),daemon=True)
        task.start()
        try:
            actual=test("local","story","--model",MODEL,"--port",str(server.server_address[1]))
            require(len(server.results)==3 and [r["choice"]for r in actual["decisions"]]==server.results,"end to end")
            require([r["beat"] for r in actual["decisions"]]==list(BEATS) and
                    actual["allStill"]==all(x=="still" for x in server.results) and
                    actual["qualityScored"] is False and actual["modelWeightsVerified"] is False,
                    "story protocol only")
            actual.pop("port")
            actual["origin"]="in-process test-only loopback adapter -> pinned StoryWorker, CPU"
            result["local"]=actual
        finally:
            server.shutdown()
            task.join(timeout=5)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("kit","worker","out"):
        parser.add_argument("--"+arg,required=True,type=Path)
    a=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="swap-test-") as work:
        result=check(a.kit.resolve(),a.worker.resolve(),Path(work))
    with a.out.open("x",encoding="utf8",newline="\n") as out:
        out.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
