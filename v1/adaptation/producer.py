"""Small deterministic overlays on the 0.9.7 kit. The source release stays immutable."""
from hashlib import sha256
import json


# The previous encoder protocol remains valid only for these two reviewed
# producers. The algorithm, fitted head bytes and on-disk formats are identical.
PREVIOUS = "296aca6194c820c3dfe047cd287b7fbd72e64bea966de3807f82eeed1492f74b"
CURRENT = "87e308f9e38f1ca672ef27950b20b594fae227ce248768ba169dfcd9f2712c9d"
PROGRAM = ("encoder.py", "encoder_cache.py", "encoder_head.py", "encoder_host.py",
           "encoder_recipe.py", "encoder_driver.gd")


def protocol(files):
    checks = {p: sha256(files["autofit/"+p]).hexdigest() for p in PROGRAM}
    return sha256(json.dumps(checks, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


# Record only actual recipe reads. A validation path is never touched here
# until the real encoder has sealed its classifier and read that file itself.
OBSERVATION = '''from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256

_observed = ContextVar("gamecue_recipe_observations", default=None)


@contextmanager
def watch():
    observed = {}
    token = _observed.set(observed)
    try:
        yield observed
    finally:
        _observed.reset(token)


def recheck(observed):
    for root, path in tuple(observed):
        read(path, root=root)


'''


NEEDED = '''def _head_key(vectors, name, task, method):
    labels = task["labels"]
    algorithm = LEGACY_HEAD if len(labels) > 2 and method == DIRECT_HEAD else method
    return host.fingerprint([algorithm, vectors.space, name, task["kind"], labels, task["train"]])


def _policy_key(head_key, lang, examples, binding, guards):
    # The historical key implies case-folded substring matching. Keep that
    # address only when all effective calibration decisions agree with it.
    terms = binding.get("haltOn", [])
    source = [head_key, lang, examples, terms, guards]
    vetoes = [bool(data.blocked(binding, guards, row["input"])) for row in examples]
    previous = [any(term.casefold() in row["input"].casefold() for term in terms + guards)
                for row in examples]
    if vetoes != previous:
        source += ["vetoes-v1", vetoes]
    return host.fingerprint(source), vetoes


def required_texts(store, vectors, tasks, method):
    """Missing development rows are irrelevant when all their consumers are cached."""
    if vectors.shape is None:
        return None
    required = set()
    for name, task in tasks.items():
        key = _head_key(vectors, name, task, method)
        if store.read("heads", key) is None:
            required.update(r["input"] for r in task["train"])
        for lang, binding in task["bindings"].items():
            rows = [r for r in task["calibration"] if r["language"] == lang]
            policy, _ = _policy_key(key, lang, rows, binding, task["block"][lang])
            if store.read("calibration", policy) is None:
                required.update(r["input"] for r in rows)
    return required


'''


def encoder(files, replace):
    if protocol(files) != PREVIOUS:
        raise ValueError("Review the upstream producer before extending the encoder")
    fit = "autofit/encoder.py"
    recipe = "autofit/encoder_recipe.py"
    cache = "autofit/encoder_cache.py"
    replace(files, recipe, "def _unique(pairs):", OBSERVATION+"def _unique(pairs):")
    replace(files, recipe, '    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)',
            '''    observed = _observed.get()
    if observed is not None:
        pin = sha256(raw).digest()
        if observed.setdefault((root, path), pin) != pin:
            raise ValueError("recipe-input-changed")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)''')
    replace(files, cache, "    def fetch(self, texts):", "    def fetch(self, texts, *, required=None):")
    replace(files, cache, "                missing.append(text)", """                if required is None or text in required:
                    missing.append(text)""")
    # When only the shape row was lost, a fresh encoder observation can
    # address existing vectors. Verify them, never overwrite them.
    replace(files, cache, '                self.cache.put("vector", host.fingerprint([self.space, text]), self.codec.pack(*row))',
            '''                key = host.fingerprint([self.space, text])
                encoded = self.codec.pack(*row)
                prior = self.cache.get("vector", key)
                if prior is None:
                    self.cache.put("vector", key, encoded)
                elif prior != encoded:
                    raise ValueError("vector-disagreement")''')
    replace(files, fit, "def _plan(store,", NEEDED+"def _plan(store,")
    replace(files, fit, '    key = host.fingerprint([head_key, lang, examples, binding.get("haltOn", []), guards])',
            '    key, vetoes = _policy_key(head_key, lang, examples, binding, guards)')
    replace(files, fit, '''        samples = [(features[r["input"]], task["labels"].index(r["expected"]),
                    data.blocked(binding, guards, r["input"])) for r in examples]''',
            '''        samples = [(features[r["input"]], task["labels"].index(r["expected"]), veto)
                   for r, veto in zip(examples, vetoes, strict=True)]''')
    replace(files, fit, '''    method = host.digest(HERE / "encoder_head.py")
    for name, task in tasks.items():''', '''    for name, task in tasks.items():''')
    replace(files, fit, '''    features = vectors.fetch(r["input"] for t in tasks.values() for part in ("train", "calibration")
                             for r in t[part])''', '''    method = host.digest(HERE / "encoder_head.py")
    required = required_texts(store, vectors, tasks, method)
    samples = (r["input"] for t in tasks.values() for part in ("train", "calibration") for r in t[part])
    features = vectors.fetch(samples, required=required)''')
    replace(files, fit, '''        algorithm = LEGACY_HEAD if len(labels) > 2 and method == DIRECT_HEAD else method
        key = host.fingerprint([algorithm, vectors.space, name, task["kind"], labels, rows])''',
            '        key = _head_key(vectors, name, task, method)')
    replace(files, fit, '''    if profile is None or not _binary(profile):
        if current == json.loads((HERE / "encoder_build.json").read_bytes())["protocol"]:
            return LEGACY_PROTOCOL''', '''    record = json.loads((HERE / "encoder_build.json").read_bytes())
    if current == record["protocol"]:
        if profile is None or not _binary(profile):
            return LEGACY_PROTOCOL
        return record["direct"]''')
    observed = protocol(files)
    if observed != CURRENT:
        raise ValueError("Review the encoder patch before reusing legacy receipts: "+observed)
    files["autofit/encoder_build.json"] = (json.dumps({"protocol": observed, "direct": PREVIOUS},
                                                    separators=(",", ":")) + "\n").encode()


ADAPT = '''def same_profile(first, second, info):
    import encoder

    def normalized(profile):
        options = encoder._options(profile)
        for field in ("dimension", "pooling"):
            if info.get(field):
                verify(options.get(field, info[field]) == info[field], "encoder_"+field+"-mismatch")
                options[field] = info[field]
        return options

    return normalized(first) == normalized(second)


def recheck_inputs(observed, profile_file, profile_key, implicit_recipe):
    import encoder
    try:
        encoder.data.recheck(observed)
        if profile_file is not None:
            current = key(load_profiles(local(profile_file))) if profile_file.exists() else None
            verify(current == profile_key and not profile_file.is_symlink(), "input_changed")
        if implicit_recipe is not None:
            verify(not implicit_recipe.exists() and not implicit_recipe.is_symlink(), "input_changed")
    except (OSError, ValueError, TypeError, KeyError, IndexError, RuntimeError, OverflowError):
        raise Incompatible("input_changed") from None


'''


def install(files, replace):
    encoder(files, replace)
    adapt = "adaptation/adapt.py"
    replace(files, adapt, "def consider(folder, report):", ADAPT + "def consider(folder, report):")
    replace(files, adapt, '''            verify(all(support.get(group)==key(prepare.PINS[group]) for group in ("native","addon"))
                   and support.get("sdkRules")== (ready.RULES_HASH if strict else None), "stale_encoder_runtime")''',
            '''            expected={group:key(prepare.PINS[group]) for group in ("native","addon")}
            notices=("Licenses/llama.cpp-LICENSE.txt","Licenses/ggml-LICENSE.txt")
            expected["notices"]=key([prepare.PINS["story"][name] for name in notices])
            if strict:
                expected["sdkRules"]=ready.RULES_HASH
            verify(expected==support, "stale_encoder_runtime")''')
    replace(files, adapt, "        preflight(groups)\n        if \"encoder\" in groups:",
            '''        preflight(groups)
        watch=nullcontext()
        implicit_recipe=profile_file=profile_key=None
        if "encoder" in groups:
            import encoder
            watch=encoder.data.watch()''')
    replace(files, adapt, "            report[\"exampleRecipe\"]=recipe==local(example)",
            '''            report["exampleRecipe"]=recipe==local(example)
            if not explicit_recipe and report["exampleRecipe"]:
                implicit_recipe=private_recipe''')
    replace(files, adapt, "            profiles=load_profiles(local(profiles))", '''            profile_file=local(profiles)
            profiles=load_profiles(profile_file)
            profile_key=key(profiles)''')
    replace(files, adapt, "            profiles=load_profiles(local(file)) if sources and file.exists() else {}",
            '''            profile_file=file if sources else None
            supplied=bool(sources and file.exists())
            profiles=load_profiles(local(file)) if supplied else {}
            profile_key=key(profiles) if supplied else None''')
    replace(files, adapt, "        with (nullcontext() if plan else exclusive(state)):",
            "        with (nullcontext() if plan else exclusive(state)), watch as observed:")
    replace(files, adapt, '''                        verify(profiles.get(pin)==profiles.get(selected[current]), "ambiguous_profile")''',
            '''                        if role=="encoder":
                            verify(same_profile(profiles.get(pin,{}), profiles.get(selected[current],{}), meta),
                                   "ambiguous_profile")''')
    replace(files, adapt, '''            if not plan:
                verify(set(groups)<=set(updated),"incomplete_build")''',
            '''            if not plan:
                if sources:
                    recheck_inputs(observed, profile_file, profile_key, implicit_recipe)
                verify(set(groups)<=set(updated),"incomplete_build")''')
