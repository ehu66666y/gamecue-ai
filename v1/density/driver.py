"""The shipped reader and dialogue probes, with extra events in a temporary test driver."""
from contextlib import contextmanager
from hashlib import sha256
from importlib import util
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from population import require

CONSUMER = {
    "run.py": "3f85280f6f12d5cef324bf381194d6ad83d5b74cf873abbd76af1b2081a4168e",
    "dialogue/follow.py": "789368f5c59484229959b210499f53671bf73989c8fbdd8ec74e7c0525707406",
    "dialogue/follow.cs.inc": "ae0c13fd0d8323d93c9c23bf0d59125611e46779088a1cda943873c329034777",
    "dialogue/follow.gd.inc": "e0d379ab2081d57f1193b7454a7bb6574969c3a4625f0c8e30ca7c03ee84138a",
    "probes/reader.cs": "f135e4a2798b7e102754b9b574e42ba198c7377a484ab17683e25e132d6b8100",
    "probes/reader.gd": "2c03e3341ff4fd4bea2a2774318e3c2b69cfd1c41857ded36c0bfa0b2175a2ce",
    "probes/NuGet.Config": "0ae55be3b469979b7cb68f10ef5e41b4a7f0e48e315e329db2e286d0aa0616e1",
    "probes/Probe.csproj": "85251c22b51ff6bfe9821b71537cb331c1f6a57c95be26944b3b85f590aa5ded"
}
CHANGES = ("hidden", "replaced", "revoked")
TOPIC = tuple("topic_" + change for change in CHANGES)
EVENTS = tuple(stage + "_" + change for stage in ("before", "after") for change in CHANGES)
EXTRA = ("before", "after", "denied", "late_deny", "lost_ack", *EVENTS)
MODES = ("passive", "all", *EXTRA, *TOPIC)


def pin(raw):
    return sha256(raw).hexdigest()


def entries(manifest):
    seen = set()
    for line in manifest.decode().splitlines():
        digest, name = line.split("  ", 1)
        parts = PurePosixPath(name).parts
        require(parts and name == "/".join(parts) and ".." not in parts and
                not name.startswith("/") and "\\" not in name and ":" not in name and
                name.casefold() not in seen, "invalid manifest path")
        seen.add(name.casefold())
        yield name, digest


def snapshot(folder):
    """Verify the Developer manifest and the exact bytes consumed by the SDK driver."""
    folder = folder.resolve(strict=True)
    outer = (folder / "SHA256SUMS.txt").read_bytes()
    files = {}
    for name, digest in entries(outer):
        path = folder / name
        require(path.resolve(strict=True) == path, "redirected kit entry " + name)
        raw = path.read_bytes()
        require(pin(raw) == digest, "changed kit entry " + name)
        if name.startswith("DevKit/"):
            files[name[7:]] = raw
    manifest = files.pop("SHA256SUMS.txt")
    nested = dict(entries(manifest))
    require({name: pin(body) for name, body in files.items()} == nested, "inconsistent nested manifest")
    require(all(nested.get(k) == digest for k, digest in CONSUMER.items()), "changed 0.9.7 test driver")
    chosen = {name: raw for name, raw in files.items() if name in CONSUMER or
              name.startswith(("Godot/addons/", "CSharp/Runtime/")) or name == "CSharp/Resources/GameCueLab.bytes"}
    return chosen, dict(developer=pin(outer), devkit=pin(manifest))


# Do not change SDK code. Affect exactly the object actually proposed by the reader,
# even if that reader made a mistake. Keep the same frame revision and all peers.
CS = """
    static TurnContext Event(TurnContext source, CommandPort.View view, string change)
    {
        if (view == null || view.Route != "preview") return source;
        var items = new List<ObservedItem>();
        var distances = new Dictionary<string,float>();
        var horizontal = new Dictionary<string,float>();
        bool found = false;
        foreach (var it in source.Items)
        {
            var copy = it;
            if (it.Id == view.TargetId)
            {
                found = true;
                if (change == "hidden") continue;
                var verbs = new List<string>(it.Verbs);
                if (change == "revoked" && (!verbs.Remove(view.Verb) || verbs.Count == 0))
                    throw new Exception("Invalid permission event");
                copy = new ObservedItem(it.Id, it.Generation + (change == "replaced" ? 1 : 0),
                    it.Label, verbs.ToArray(), new List<string>(it.Tags).ToArray(),
                    new List<string>(it.Names).ToArray(), it.Distance, it.Alignment);
            }
            items.Add(copy);
            distances.Add(it.Id,source.PlayerDistances[it.Id]);
            horizontal.Add(it.Id,source.Horizontal[it.Id]);
        }
        if (!found) throw new Exception("Missing event target");
        return new TurnContext(source.Actor,source.Revision,items.ToArray(),distances,horizontal);
    }
"""

GD = """
	func event(view: Dictionary, change: String) -> void:
		if view.get("route") != "preview":
			return
		frame = frame.duplicate(true)
		for j in range(frame.items.size()):
			var item: Dictionary = frame.items[j]
			if item.id != view.target:
				continue
			if change == "hidden":
				frame.items.remove_at(j)
			elif change == "revoked":
				if not item.verbs.has(view.verb) or item.verbs.size() < 2:
					push_error("Invalid permission event")
				item.verbs.erase(view.verb)
			elif change == "replaced":
				item.generation += 1
			return
		push_error("Missing event target")
"""


def insert(source, anchor, block):
    require(source.count(anchor) == 1, "test driver anchor changed")
    return source.replace(anchor, block + "\n" + anchor)


def probes(follow, files):
    drivers = follow.source(files)
    cs = insert(drivers["probes/reader.cs"].decode(), "    public static void Main()", CS)
    gd = insert(drivers["probes/reader.gd"].decode(), "\tfunc gate(", GD)
    for phase, view, cs_anchor, gd_anchor, depth in (
        ("topic_", "seed", 'if (mode == "retire")', 'if mode == "retire":', 2),
        ("before_", "reply", 'if (mode == "before")', 'if mode == "before":', 3),
        ("after_", "reply", 'if (mode == "after")', 'if mode == "after":', 3),
    ):
        spaces, tabs = "    " * (depth + 1), "\t" * depth
        cs = insert(cs, spaces + cs_anchor, spaces +
                    f'if (mode.StartsWith("{phase}")) frame = Event(original,{view},mode.Substring({len(phase)}));')
        gd = insert(gd, tabs + gd_anchor, tabs +
                    f'if mode.begins_with("{phase}"):\n{tabs}\tprobe.event({view}, mode.substr({len(phase)}))')
    return {"probes/reader.cs": cs.encode(), "probes/reader.gd": gd.encode()}


@contextmanager
def driver(files):
    with TemporaryDirectory(prefix="density-") as temp:
        root = Path(temp)
        for name in ("follow.py", "follow.cs.inc", "follow.gd.inc"):
            (root / name).write_bytes(files["dialogue/" + name])
        spec = util.spec_from_file_location("density_dialogue", root / "follow.py")
        follow = util.module_from_spec(spec)
        spec.loader.exec_module(follow)
        extra = probes(follow, files)
        with follow.runner({**files, **extra}, dialogue=False) as runner:
            yield follow, runner, {name: pin(raw) for name, raw in extra.items()}


def payload(follow, runner, worlds, turns, plan):
    data = follow.payload(runner, worlds, turns, ("passive",))
    for t, item in zip(data["turns"], plan, strict=True):
        require(item["mode"] in MODES, "unexpected schedule")
        t[-1] = item["mode"]
    return data
