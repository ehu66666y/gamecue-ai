extends SceneTree

const Probe := preload("tide_probe.gd")
var failed := false


func _check(value: bool) -> void:
	if not value:
		failed = true
		push_error("TideProbe invariant failed")


func _guards() -> void:
	var bytes := FileAccess.get_file_as_bytes("res://learned.bin")
	for name in DirAccess.get_files_at("res://"):
		if name.begins_with("reject") and name.ends_with(".bin"):
			_check(not Probe.new(1, 1, FileAccess.get_file_as_bytes("res://" + name)).is_ready())
	_check(not Probe.new(0, 1, bytes).is_ready() and not Probe.new(1, 257, bytes).is_ready())
	_check(not Probe.new(1, 1, null).is_ready())
	var sample := Probe.new(7, 2, bytes)
	var start := PackedInt32Array([1024, 0, 1024, 0, 1024, 0, 1024, 0])
	var observed := PackedInt32Array([724, 724, 724, 724, -724, 724, -724, 724])
	var first := sample.begin(10, 3, start)
	var result := sample.observe(first, 11, 11, 3, observed)
	_check(sample.current(result, 11, 3) and result.response == "look" \
			and result.direction == 2 and result.deviation == 996)
	sample.close()
	var probe := Probe.new(1, 1, bytes)
	var foreign := Probe.new(1, 1, bytes)
	bytes.fill(0)
	var x := PackedInt32Array([1024, 0, 1024, 0])
	var zero := PackedInt32Array([0, 0, 0, 0])
	_check(probe.begin(0, 1, null).is_empty() and probe.begin(1, 1, zero).is_empty())
	_check(probe.begin(2, 1, x + x).is_empty() and probe.begin(3, 3, x).is_empty())
	_check(probe.begin(4, 1, PackedInt32Array([4097, 0, 0, 0])).is_empty())
	var t := probe.begin(5, 1, x)
	_check(not t.is_empty() and probe.observe(t, 6, 8, 1, x).is_empty())
	_check(probe.observe(t, 6, 6, 1, x).is_empty())
	t = probe.begin(9, 1, x)
	_check(probe.observe(t, 9, 10, 1, x).is_empty() and probe.observe(t, 10, 10, 1, x).is_empty())
	t = probe.begin(11, 1, x)
	_check(probe.observe(t, 12, 12, 1, x + x).is_empty() and probe.observe(t, 12, 12, 1, x).is_empty())
	t = probe.begin(13, 1, x)
	_check(probe.revoke(t) and probe.observe(t, 14, 14, 1, x).is_empty())
	var old := probe.begin(15, 1, x)
	t = probe.begin(16, 1, x)
	_check(probe.observe(old, 16, 16, 1, x).is_empty())
	_check(probe.observe(foreign.begin(16, 1, x), 17, 17, 1, x).is_empty())
	var hint := probe.observe(t, 17, 17, 1, x)
	_check(probe.current(hint, 17, 1) and not probe.current(hint, 17, 0) and not probe.current(hint, 17, 1))
	t = probe.begin(18, 1, x)
	hint = probe.observe(t, 19, 19, 1, x)
	_check(probe.current(hint, 20, 1) and not probe.current(hint, 21, 1) and not probe.current(hint, 19, 1))
	t = probe.begin(22, 1, x)
	_check(probe.observe(t, 23, 23, 1, PackedInt32Array([-4097, 0, 0, 0])).is_empty())
	t = probe.begin(24, 1, x)
	probe.close()
	_check(not probe.is_ready() and probe.begin(25, 1, x).is_empty() and probe.observe(t, 25, 25, 1, x).is_empty())
	foreign.close()


func _readings(field: String) -> PackedInt32Array:
	var result := PackedInt32Array()
	if field != "-":
		for part in field.split(","):
			result.append(part.to_int())
	return result


func _initialize() -> void:
	_guards()
	var rows := 0
	for name in ["learned", "persist", "ridge", "paired"]:
		var probe := Probe.new(17, 3, FileAccess.get_file_as_bytes("res://" + name + ".bin"))
		_check(probe.is_ready())
		var file := FileAccess.open("res://" + name + ".tsv", FileAccess.READ)
		while file.get_position() < file.get_length():
			var fields := file.get_line().split("\t")
			var source := fields[0].to_int()
			var target := fields[2].to_int()
			var ticket := probe.begin(rows, source, _readings(fields[1]))
			_check(ticket.is_empty() == (source == 0))
			var actual := "none/no_source/0/-1"
			if not ticket.is_empty():
				var h := probe.observe(ticket, rows + 1, rows + 1, target, _readings(fields[3]))
				_check(probe.current(h, rows + 1, target))
				actual = "%s/%s/%d/%d" % [h.response, h.reason, h.direction, h.deviation]
			if actual != fields[4]:
				push_error("row %d: expected %s, got %s" % [rows, fields[4], actual])
				quit(1)
				return
			rows += 1
		file.close()
		probe.close()
	if not failed:
		print("TIDE_OK ", rows)
	quit(1 if failed else 0)
