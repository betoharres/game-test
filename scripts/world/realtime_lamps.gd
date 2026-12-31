@tool
class_name RealtimeLamps
extends Node3D
## Experimental: swaps some of a hall's baked lamps for the Godot lights below this node.
##
## Turn off `enabled` to see the hall fully baked, as before. It also works in the editor.

## From a FlickerLamp, which sits where its light is, up to the bulb.
const BULB_OFFSET := Vector3(0.0, 0.23, 0.0)
const BULB_SIZE := Vector3(0.08, 0.05, 0.08)

@export var enabled: bool = true:
	set(value):
		enabled = value
		_apply()
## The hall's mesh.
@export_node_path("MeshInstance3D") var hall_path: NodePath
## Bake without these lamps' direct light, made by relight_hall.py. Its bounce map holds the
## first two FlickerLamps below this node, in order.
@export var relit_material: ShaderMaterial

var _lamps: Array[FlickerLamp] = []


func _ready() -> void:
	_apply()
	if Engine.is_editor_hint():
		return
	var bulbs := PackedVector3Array()
	for child in get_children():
		var lamp := child as FlickerLamp
		if lamp != null:
			_lamps.append(lamp)
			bulbs.append(lamp.global_position + BULB_OFFSET)
			lamp.level_changed.connect(_update_levels.unbind(1))
	relit_material.set_shader_parameter(&"spots", bulbs)
	relit_material.set_shader_parameter(&"spot_count", bulbs.size())
	relit_material.set_shader_parameter(&"spot_size", BULB_SIZE)
	_update_levels()


func _apply() -> void:
	if not is_node_ready():
		return
	visible = enabled
	var hall := get_node_or_null(hall_path) as MeshInstance3D
	if hall != null:
		hall.material_override = relit_material if enabled else null


## The light that bounced off the walls is baked, so it has to follow the lamps too.
func _update_levels() -> void:
	var levels := PackedFloat32Array()
	for lamp in _lamps:
		levels.append(lamp.level)
	levels.resize(LevelLamps.MAX_SPOTS)
	relit_material.set_shader_parameter(&"spot_levels", levels)
	relit_material.set_shader_parameter(&"lamp_levels", Vector3(1.0, levels[0], levels[1]))
