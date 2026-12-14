"""Repeat a held preview after cancellation, user takeover, TTL, replacement and callback reentry."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from capture import ART,check,prepare,run,unity_commands

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--editor",type=Path)
p.add_argument("--engine",type=Path)
p.add_argument("--binary",type=Path,default=ART/"speech.bin")
opts=p.parse_args()
hosts=["dotnet"]+(["godot"] if opts.engine else [])+(["unity"] if opts.editor else [])
ART.mkdir(parents=True,exist_ok=True)
with TemporaryDirectory(dir=ART) as tmp:
    jobs=prepare(Path(tmp),opts.engine,opts.editor,opts.binary,b"{}",hosts,["pair"])
    for (kind,_),(folder,cmd,_) in jobs.items():
        if kind=="godot":
            (folder/"main.gd").write_bytes((HERE/"receipts.gd").read_bytes())
        else:
            (folder/"TransferReplay.cs").write_bytes((HERE/"Receipts.cs").read_bytes())
            if kind=="unity":
                compiler,_=unity_commands(opts.editor)
                run([*compiler,"-target:exe","-r:LSM.GameAI.dll","-r:Routing.dll","-out:transfer.exe","TransferReplay.cs"],folder)
            else:
                run(["dotnet","build","transfer.csproj","-c","Release","--no-restore"],folder)
        # 5 corrupted copies + 3 x (14 x 6 transitions + 4 intervening requests).
        text=run(cmd,folder,"RECEIPTS 269 15 9 3")
        check("SCRIPT ERROR" not in text, "script failure")
        print(kind, "269 checks, 15 starts, 9 effects, 3 acknowledged")
