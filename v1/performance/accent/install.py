"""Install a Windows-only, explicit one-gesture projection after worker_scope."""

from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTRUCTIONS = ("Read the situation. Is this a strong moment for emphasis? "
                "The current tone of voice is the main clue. Answer only Yes or No.")


CONTEXT = ("Consider what just happened, the stakes, and the speaker's tone. "
           "Is this a moment for emphasis? Answer only Yes or No.")


def projection(filename):
    text = (HERE / filename).read_text(encoding="utf-8")
    if text.count("@INSTRUCTIONS@") != 1:
        raise ValueError("Missing accent instruction slot in " + filename)
    extra = filename.replace("projection.", "delivery.")
    return ((HERE / extra).read_text(encoding="utf-8").rstrip() + "\n\n" +
            text.replace("@INSTRUCTIONS@", INSTRUCTIONS).replace("@CONTEXT@", CONTEXT))


def install(files, cs, gd, replace):
    # Preserve the canonical policy and the caller-facing HTTP wire verbatim.
    wire, worker = cs + "LocalStoryWire.cs", cs + "StoryWorker.cs"
    anchor = "        static bool Metadata(object value, bool inner = false)"
    replace(files, wire, anchor, projection("projection.cs.inc") + "\n" + anchor)
    replace(files, worker, '        public bool Start(string directory, string expectedSha256 = "")',
            '''        public bool Start(string directory, string expectedSha256 = "") =>
            StartNative(directory, expectedSha256, false);

        /// <summary>Project a validated one-gesture ticket for the packaged Windows worker only.</summary>
        public bool StartAccent(string directory, string expectedSha256 = "") =>
            StartNative(directory, expectedSha256, true);

        /// <summary>Load the trusted offline performance hints once, before launching the local worker.</summary>
        public bool StartDirected(string directory, string expectedSha256, string table, string tableSha256)
        {
            var cues = LocalStoryWire.ReadDelivery(table, tableSha256);
            return cues != null && StartNative(directory, expectedSha256, true, cues);
        }

        bool StartNative(string directory, string expectedSha256, bool accent,
                System.Collections.Generic.Dictionary<string,int> delivery = null)''')
    replace(files, worker, "Run(directory, expectedSha256, null)", "Run(directory, expectedSha256, null, accent, delivery)")
    replace(files, worker, "void Run(string directory, string seal, Provider provider)",
            "void Run(string directory, string seal, Provider provider, bool accent = false, System.Collections.Generic.Dictionary<string,int> delivery = null)")
    replace(files, worker, "Invoke(request, provider);", "Invoke(request, provider, accent, delivery);")
    replace(files, worker, "Reply Invoke(Request request, Provider provider)",
            "Reply Invoke(Request request, Provider provider, bool accent, System.Collections.Generic.Dictionary<string,int> delivery)")
    anchor = "            int budget = (int)Math.Max(1L, request.Deadline - Now);"
    replace(files, worker, anchor, '''            string instructions = request.Instructions, prompt = request.Prompt;
            if (accent && provider == null && request.Count == 1)
            {
                prompt = LocalStoryWire.Accent(instructions, prompt, delivery);
                if (!Printable(prompt, 4096)) return request.Result("", "invalid");
                instructions = delivery != null && delivery.ContainsKey(":")
                    ? LocalStoryWire.ContextInstructions : LocalStoryWire.AccentInstructions;
                if (Stopped(request)) return request.Result("", "timeout");
            }
''' + anchor)
    replace(files, worker, "budget, request.Instructions, request.Prompt));", "budget, instructions, prompt));")

    wire, worker = gd + "local_story_wire.gd", gd + "story_worker.gd"
    anchor = "static func _metadata(value: Variant, inner := false) -> bool:"
    replace(files, wire, anchor, projection("projection.gd.inc") + "\n\n" + anchor)
    anchor = "## Start once. In a release, optionally supply a trusted SHA-256 compiled into the game."
    replace(files, worker, anchor, 'const Wire := preload("local_story_wire.gd")\n\n\n' + anchor)
    replace(files, worker, 'func start(directory := "", expected_sha256 := "") -> bool:',
            '''func start(directory := "", expected_sha256 := "") -> bool:
	return _start_native(directory, expected_sha256, false)


## Project a validated one-gesture ticket for the packaged Windows worker only.
func start_accent(directory := "", expected_sha256 := "") -> bool:
	return _start_native(directory, expected_sha256, true)


## Use a data-only delivery map compiled during authoring.
func start_directed(directory: String, expected_sha256: String, table: String, table_sha256: String) -> bool:
	var hints := Wire.read_delivery(table, table_sha256)
	return not hints.is_empty() and _start_native(directory, expected_sha256, true, hints)


func _start_native(directory: String, expected_sha256: String, accent: bool, delivery: Dictionary = {}) -> bool:''')
    replace(files, worker, "_run.bind(directory, expected_sha256, Callable())",
            "_run.bind(directory, expected_sha256, Callable(), accent, delivery)")
    replace(files, worker, "func _run(directory: String, seal: String, provider: Callable) -> void:",
            "func _run(directory: String, seal: String, provider: Callable, accent := false, delivery: Dictionary = {}) -> void:")
    replace(files, worker, '\t\tif not _stopped(request):',
            '''		var instructions := request.instructions
		var prompt := request.prompt
		var valid := true
		if accent and not directory.is_empty() and request.count == 1 and not _stopped(request):
			prompt = Wire.new().accent(instructions, prompt, delivery)
			valid = _printable(prompt, 4096)
			instructions = Wire.CONTEXT_INSTRUCTIONS if delivery.has(":") else Wire.ACCENT_INSTRUCTIONS
		if valid and not _stopped(request):''')
    replace(files, worker, "request.instructions, request.prompt]", "instructions, prompt]")

    # These two kit checks assemble minimal projects from explicit allowlists.
    stage = "DevKit/stage/check.py"
    for name in ("story_worker.gd", "StoryWorker.cs"):
        parser = "local_story_wire.gd" if name.endswith(".gd") else "LocalStoryWire.cs"
        anchor = f'runtime("stage","{name}"), TESTS'
        replace(files, stage, anchor, f'runtime("stage","{name}"), runtime("local_story","{parser}"), TESTS')
    replace(files, stage, '"StoryAdvisor.cs", "StoryWorker.cs"]',
            '"StoryAdvisor.cs", "StoryWorker.cs", "LocalStoryWire.cs"]')
    replace(files, "DevKit/cast/check.py", '"stage/runtime/story_worker.gd",',
            '"stage/runtime/story_worker.gd",\n           "local_story/runtime/local_story_wire.gd",')
    for suffix, separator in (("", ", "), (".zh-CN", "、")):
        replace(files, f"DevKit/cast/README{suffix}.md", "`story_worker.gd`",
                "`story_worker.gd`" + separator + "`local_story_wire.gd`")
