"""Compare installed Godot boundary routing with unsplit, unfiltered PCRE2 rules."""
from argparse import ArgumentParser
import json
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import history
import reader
from regression import tools

DRIVER = r'''extends SceneTree

const Reader := preload("res://addons/gamecue_reader/speech_reader.gd")

func _init() -> void:
	var head := Reader.Head.new()
	if not head.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")):
		quit(2)
		return
	var agent := Reader.new(head)
	var words: Array = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	var counts := {}
	for i in words.size():
		var text := Reader.Language._normalize(words[i])
		var scan := {}
		agent._surface_tests(text,scan)
		var expected := agent._oracle(text,{})
		var evaluated := agent._v1_boundary(text,scan)
		var conservative := agent._v1_boundary(text,{})
		if expected != evaluated or expected != conservative:
			print("diff: ",i," ",expected," / ",evaluated," / ",conservative)
			quit(3)
			return
		if not agent._answer_covered(text, scan):
			print("answer filter missed a match ",i)
			quit(5)
			return
		if not agent._same_hints(text):
			print("hint mismatch ",i)
			quit(4)
			return
		# A later incomplete pass must forget every earlier witness.
		if i == 0:
			agent._surface_tests(text + "🙃",scan)
			if scan.has("_answer_line"):
				quit(6)
				return
		counts[expected] = counts.get(expected,0) + 1
	print("PCRE_CHECK ",words.size()," ",counts)
	quit()
'''


def hints():
    grammar = reader.component("intent/grammar")
    for module in ("roles", "stance", "grammar", "outcomes"):
        for key, pattern in reader.component("pragmatics/" + module).patterns(grammar).items():
            if isinstance(pattern, grammar.Presence):
                yield key, pattern


def corpus(full):
    seen = set()
    for _, _, turns in history.known():
        for row in turns:
            seen.update([row[2],row[4]])
    for tag in ("4ab", "4cd"):
        for panel in "AB":
            source = ROOT / "evidence" / tag / "study" / panel / "open"
            for name in ("masked", "follow"):
                for row in history.read(source / (name+".json")):
                    seen.add(row[2])
                    if name == "follow":
                        seen.add(row[4])
    if full:
        import alternatives, paired, rejections, rejection_audit, reversals, interruptions, changes
        for _, rows in (alternatives.contrasts(), paired.contrasts(), rejections.contrasts(),
                        rejection_audit.contrasts(), reversals.contrasts(),
                        interruptions.contrasts(), changes.mutate(*reversals.contrasts())):
            for row in rows:
                seen.update([row[2],row[4]])
    location = str(ROOT / "development/relay")
    if location not in sys.path:
        sys.path.insert(0, location)
    import previous_cases, replacement_cases, scope_cases
    for fixture in (previous_cases, replacement_cases, scope_cases):
        sample, _ = fixture.freeze()
        for row in sample["rows"]:
            seen.update((row["inputs"][2], row["inputs"][4]))
    for start in ("", "I said ", "Open it, ", "Stop — ", "🧭 ", "我说，", "放这儿，", "先别动。"):
        for finish in ("stop", "not yet", "wait", "never mind", "until I say so", "no, I meant",
                       "别动", "等我回来再弄", "这只是台词", "不对，改成", "我自己来", "以后再说"):
            for suffix in ("", "!", "……", "。", " " * 12, " please", "再说", "🌧"):
                seen.add(start+finish+suffix)
    for _, pattern in hints():
        for cue in pattern.literals:
            seen.update((cue, cue + "?", "🧭 " + cue, "甲" + cue + "x", cue[:-1]))
    return sorted(seen-{""})


def run(kit, engine, full=False):
    terms = corpus(full)
    with tools(kit.resolve(strict=True)) as (_, files, _), TemporaryDirectory(prefix="boundary-reader-") as folder:
        root = Path(folder)
        for name, content in files.items():
            if not name.startswith("Godot/"):
                continue
            path = root / name[6:]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        (root/"project.godot").write_text("config_version=5\n",encoding="utf8")
        (root/"observations.gd").write_bytes((ROOT/"throughput/observation_checks.gd").read_bytes())
        run_probe(root, engine, "observations", "OBSERVATION_CHECKS ", " failed=0")
        book = root / "addons/gamecue_reader/speech_reader.gd"
        original = reader.text("final_intent.gd.inc").split("static func _v1_sealed",1)[0]
        original = original[original.index("func _v1_boundary"):].replace("func _v1_boundary","func _oracle")
        rules = reader.component("reader/boundaries").rules()
        rules["veto"] = reader.component("reader/scope").PATTERNS["veto"]
        source = book.read_text(encoding="utf8")
        with book.open("a",encoding="utf8",newline="\n") as output:
            for key, expression in rules.items():
                output.write(f"\nstatic var _reference_{key} := RegEx.create_from_string({json.dumps(expression,ensure_ascii=False)})")
                original = original.replace("_v1_"+key+".", "_reference_"+key+".")
            output.write("\n\n"+original)
            checks = []
            for key, probe in hints():
                expr = json.dumps(probe.pattern(), ensure_ascii=False)
                output.write(f"\nstatic var _plain_{key} := RegEx.create_from_string({expr})")
                checks.append(f"(_plain_{key}.search(text) == null) == (_cl_{key}.search(text) == null)")
            output.write("\n\nfunc _same_hints(text: String) -> bool:\n\treturn " + " and ".join(checks) + "\n")
            # Compare each emitted eligibility bit with PCRE on the very
            # same string. No output equivalence shortcut for rare branches.
            guards = re.findall(r"\((_\w+)\.search\(folded\) if \(answer_bits & (\d+)\)", source)
            output.write('\nfunc _answer_covered(text: String, scan: Dictionary) -> bool:\n')
            if guards:
                output.write('\tif scan.get("_answer_line") != text:\n\t\treturn scan.get("_answer_line") == null\n')
                for key, flag in sorted(set(guards)):
                    output.write(f'\tif (scan._answer_bits & {flag}) == 0 and {key}.search(text) != null:\n\t\treturn false\n')
            output.write('\treturn true\n')
        (root/"oracle.gd").write_text(DRIVER,encoding="utf8")
        (root/"cases.json").write_text(json.dumps(terms,ensure_ascii=False),encoding="utf8")
        run_probe(root, engine, "oracle", f"PCRE_CHECK {len(terms)} ")


def run_probe(root, engine, name, *markers):
    command = [engine.resolve(strict=True), "--headless", "--path", root, "--log-file", root/(name+".log"),
               "--script", f"res://{name}.gd"]
    process = subprocess.run(command, cwd=root, timeout=180, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = process.stdout.decode("utf8", "replace")
    if process.returncode or "ERROR:" in log or not all(marker in log for marker in markers):
        raise RuntimeError(log[:1600])
    print(log.strip().splitlines()[-1])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--developer",required=True,type=Path)
    parser.add_argument("--engine",required=True,type=Path)
    parser.add_argument("--full",action="store_true")
    args = parser.parse_args()
    run(args.developer, args.engine, args.full)
