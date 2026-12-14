extends RefCounted
## The host pairs today's permitted offers with their public appearance and grid cell.
## Positions describe this sample shelf. A moving scene supplies the fresh cells instead.
const Ref := preload("res://addons/gamecue_ai/scene_reference.gd")


static func propose(current: Dictionary, brass_disk: Dictionary, glass_ring: Dictionary,
		glass_disk: Dictionary) -> Dictionary:
	var brass := ["brass", "黄铜"]
	var glass := ["glass", "玻璃"]
	var disk := ["disk", "disc", "圆片"]
	var ring := ["ring", "环"]
	var rows := [
		Ref.publish(current, brass_disk, [brass, disk], 0, 1),
		Ref.publish(current, glass_ring, [glass, ring], 0, 0),
		Ref.publish(current, glass_disk, [glass, disk], 1, 1),
	]
	if rows.any(func(row): return row.is_empty()):
		return {}
	rows.sort_custom(func(a, b): return a.rank < b.rank)
	return Ref.vote(current, rows, ["sample", "样本"], ["inspect", "检查"])
