"""Export the standalone, offline GameCue reader laboratory to a new directory."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
ROOT = LAB.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(LAB/"reference"))
import harden
import scope
from scope import capture, check, read
from fit import CORPORA, capsule
from replay import PORTABLE

CS = "CSharp/Runtime/"
GD = "Godot/addons/gamecue_ai/"
READER = "Godot/addons/gamecue_reader/"


def content(p):
    return p.read_text("utf8").encode()


def driver(cs):
    original = scope.driver("dotnet" if cs else "godot",True)
    if cs:
        # Both runtimes compile the same source. The historical probe defaults
        # to "unity" even under dotnet. Stamp the actual build into lab traces.
        result = harden.once(original, '        public string host { get; set; } = "unity";',
                             """#if UNITY_2022_3_OR_NEWER
        public string host { get; set; } = "unity";
#else
        public string host { get; set; } = "dotnet";
#endif""")
        result = harden.once(result, 'new FileStream("unity.json",', 'new FileStream(result.host + ".json",')
        result = harden.once(result, "public World[] worlds", "public bool prewarm { get; set; }\n        public World[] worlds")
        result = harden.once(result, "public long setupTicks", "public long warmTicks { get; set; }\n        public long setupTicks")
        return harden.once(result, "        int tick = 0;", """        if (data.prewarm)
        {
            long first = Stopwatch.GetTimestamp();
            ReaderWarmup.Run(model);
            result.warmTicks = Stopwatch.GetTimestamp() - first;
        }
        int tick = 0;""")
    result = harden.once(original, '\tvar rows := []', """\tvar warm := 0
\tif data.get("prewarm",false):
\t\tvar execute := Time.get_ticks_usec()
\t\tif not preload("res://addons/gamecue_reader/reader_warmup.gd").run(model):
\t\t\tpush_error("warmup failed")
\t\t\tquit(1)
\t\t\treturn
\t\twarm = Time.get_ticks_usec()-execute
\tvar rows := []""")
    return harden.once(result,'"setupTicks": setup_ticks','"warmTicks": warm, "setupTicks": setup_ticks')


def assemble(model):
    files = {f:content(ROOT/f) for f in ("LICENSE","NOTICE")}
    files["AUTHORS.txt"] = content(ROOT/"AUTHORS.md")
    for name in ("README.md","README.zh-CN.md","lesson.json","run.py"):
        files[name] = content(HERE/name)
    for f in sorted(capture.SDK.glob("*.cs")):
        if f.name != "CommandLanguage.cs":
            files[CS+f.name] = content(f)
    for f in PORTABLE:
        files[CS+Path(f).name] = content(LAB/f)
        counterpart = re.sub(r"(?<!^)(?=[A-Z])","_",Path(f).stem).lower()+".gd"
        gd_path = Path(f).parent/counterpart
        files[READER+"coop/"+gd_path.as_posix()] = content(LAB/gd_path)
    files[CS+"LSM.GameAI.asmdef"] = content(capture.SDK/"LSM.GameAI.asmdef")
    files[CS+"CommandLanguage.cs"] = capture.render(True).encode()
    files[GD+"command_language.gd"] = capture.render(False).encode()
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)/"input"
        scope.materialize(dest)
        for f in dest.glob("*.cs"):
            files[CS+f.name] = content(f)
        for f in dest.glob("*.gd"):
            files[READER+f.name] = content(f)
    a,b = CS+"SpeechGlossary.cs",READER+"speech_glossary.gd"
    left,right = harden.patch(files[a].decode(),files[b].decode())
    files[a],files[b] = left.encode(),right.encode()
    files["CSharp/Resources/GameCueLab.bytes"] = model
    files[READER+"speech.bin"] = model
    files[CS+"ReaderWarmup.cs"] = content(HERE/"ReaderWarmup.cs")
    files[READER+"reader_warmup.gd"] = content(HERE/"reader_warmup.gd")
    files["probes/reader.cs"] = driver(True).encode()
    files["probes/reader.gd"] = driver(False).encode()
    files["probes/NuGet.Config"] = content(ROOT/"NuGet.Config")
    files["probes/Probe.csproj"] = b"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <LangVersion>8.0</LangVersion>
    <Nullable>disable</Nullable>
    <ImplicitUsings>disable</ImplicitUsings>
  </PropertyGroup>
</Project>
"""
    for target, source in {"glossary.cs":"reference/checks/GlossaryChecks.cs",
                            "glossary.gd":"reference/checks/glossary_checks.gd",
                            "receipts.cs":"routing/checks/Receipts.cs",
                            "receipts.gd":"routing/checks/receipts.gd",
                            "spaces.cs":"kit/Spacing.cs.txt","spaces.gd":"kit/spacing.gd.txt"}.items():
        files["probes/"+target]=content(LAB/source)
    for path in list(files):
        if path.startswith("probes/") and path.endswith(".gd"):
            files[path] = files[path].replace(b"res://speech",b"res://addons/gamecue_reader/speech")
    # Ship just the GDScript dependency closure, including the two implicit live readers.
    queue = [path for path in files if path.startswith("Godot/") and path.endswith(".gd")]
    while queue:
        path = queue.pop()
        for s in re.findall(r'preload\("([^"]+\.gd)"\)', files[path].decode()):
            name = ("Godot/"+s[6:]) if s.startswith("res://") else (Path(path).parent/s).as_posix()
            if name in files:
                continue
            check(name.startswith(GD) and ".." not in name, "unknown dependency " + name)
            files[name] = content(ROOT/"godot"/name[6:])
            queue.append(name)
    for pack in ("CSharp","Godot/addons/gamecue_ai","Godot/addons/gamecue_reader"):
        for f in ("LICENSE","NOTICE"):
            files[pack+"/"+f+".txt"] = files[f]
    files["SHA256SUMS.txt"] = "".join(sha256(data).hexdigest()+"  "+name+"\n"
        for name,data in sorted(files.items())).encode()
    return files


def archive(files,output):
    with zipfile.ZipFile(output,"x") as z:
        for name,data in sorted(files.items()):
            info = zipfile.ZipInfo(name,(2026,12,15,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    with zipfile.ZipFile(output) as z:
        check(set(z.namelist())==set(files) and z.testzip() is None,"incomplete archive")
        check(all(z.read(k)==v for k,v in files.items()), "byte difference")
    print(output.name, output.stat().st_size,sha256(output.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True,help="New directory or new .zip archive")
    parser.add_argument("--binary",type=Path,help="Use a cached reference speech.bin instead of rebuilding it")
    opts = parser.parse_args()
    if opts.out.exists():
        parser.error("use a new output directory or zip path")
    if opts.binary:
        model=opts.binary.read_bytes()
    else:
        model, _ = capsule([ROOT/"benchmarks"/name for name in CORPORA])
    check(sha256(model).hexdigest()==read(capture.LOCK)["modelDigest"],"different classifier")
    files = assemble(model)
    if opts.out.suffix.lower()==".zip":
        opts.out.parent.mkdir(parents=True,exist_ok=True)
        archive(files,opts.out)
    else:
        opts.out.mkdir(parents=True)
        for name,body in files.items():
            file=opts.out/name
            file.parent.mkdir(parents=True,exist_ok=True)
            with file.open("xb") as f:
                f.write(body)
        print(len(files),"files in",opts.out)


if __name__ == "__main__":
    main()
