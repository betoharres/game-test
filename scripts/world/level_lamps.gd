class_name LevelLamps
extends Node3D
## Makes some of the level's baked ceiling lamps flicker and leaves a few halls almost dark.
##
## Which lamps do what is baked into `shares` by backrooms-vr/halls/source/lamp_shares.py. Turn off
## `enabled` to see every lamp fully lit, as before. This works while the game runs, not in the editor.

const RELIT_SHADER := preload("res://backrooms-vr/halls/relit_hall.gdshader")
## Surfaces made of glowing lamp panels, in the halls and in the original level.
const PANEL_SURFACES: Array[String] = ["hall_lamp_panel", "Traslucent"]
const MAX_SPOTS := 16
const SPOT_REACH := 1.0

@export var enabled: bool = true:
	set(value):
		enabled = value
		if is_node_ready():
			_apply()
@export var shares: LampShares
## Light left in the dark halls, as a fraction of what their dead lamps used to give.
@export_range(0.0, 1.0, 0.01) var dark_level: float = 0.18:
	set(value):
		dark_level = value
		_mark_dirty()

## The lamps that change, in the order the shares refer to them.
var lamps: Array[FlickerLamp] = []
var _materials: Array[Dictionary] = []
var _is_dirty := true


func _ready() -> void:
	for spot in shares.failing_lamps:
		_add_lamp(spot, FlickerLamp.Mode.FAILING)
	for spot in shares.flickering_lamps:
		_add_lamp(spot, FlickerLamp.Mode.FLICKERING)
	for index in shares.meshes.size():
		_add_surface(index)
	_add_panels()
	_apply()


func _process(_delta: float) -> void:
	if _is_dirty and enabled:
		_update_levels()


func _add_lamp(spot: Vector3, mode: FlickerLamp.Mode) -> void:
	var lamp := FlickerLamp.new()
	lamp.mode = mode
	lamp.position = spot
	lamp.level_changed.connect(_mark_dirty.unbind(1))
	lamps.append(lamp)
	add_child(lamp)


func _add_surface(index: int) -> void:
	var mesh_node := get_parent().get_node_or_null(shares.meshes[index]) as MeshInstance3D
	if mesh_node == null:
		push_warning("No mesh at %s for its lamp shares." % shares.meshes[index])
		return
	var surface := 0
	if not shares.surfaces[index].is_empty():
		surface = _find_surface(mesh_node.mesh, shares.surfaces[index])
	if surface < 0 or shares.surfaces[index] in PANEL_SURFACES:
		return
	var material := _make_material(mesh_node, surface)
	material.set_shader_parameter(&"lamp_shares", shares.maps[index])
	_materials.append({
		"mesh": mesh_node, "surface": surface, "material": material,
		"green": shares.lamps[index * 2], "blue": shares.lamps[index * 2 + 1],
	})


## Lamp panels have no map of their own: each is dimmed by where it is.
func _add_panels() -> void:
	var paths: Dictionary[String, bool] = {}
	for path in shares.meshes:
		paths[path] = true
	for path in paths:
		var mesh_node := get_parent().get_node_or_null(path) as MeshInstance3D
		if mesh_node == null:
			continue
		for surface_name in PANEL_SURFACES:
			var surface := _find_surface(mesh_node.mesh, surface_name)
			if surface < 0:
				continue
			var bounds := (mesh_node.global_transform * mesh_node.get_aabb()).grow(SPOT_REACH)
			var spots := PackedVector3Array()
			var spot_lamps: Array[FlickerLamp] = []
			for lamp in lamps:
				if bounds.has_point(lamp.position):
					spots.append(lamp.position)
					spot_lamps.append(lamp)
			for spot in shares.dead_lamps:
				if bounds.has_point(spot):
					spots.append(spot)
					spot_lamps.append(null)
			if spots.is_empty():
				continue
			if spots.size() > MAX_SPOTS:
				push_error("%s has more than %d changed lamps." % [path, MAX_SPOTS])
			var material := _make_material(mesh_node, surface)
			material.set_shader_parameter(&"spots", spots)
			material.set_shader_parameter(&"spot_count", mini(spots.size(), MAX_SPOTS))
			_materials.append({
				"mesh": mesh_node, "surface": surface, "material": material,
				"spot_lamps": spot_lamps,
			})


func _make_material(mesh_node: MeshInstance3D, surface: int) -> ShaderMaterial:
	var baked := mesh_node.mesh.surface_get_material(surface) as BaseMaterial3D
	var material := ShaderMaterial.new()
	material.shader = RELIT_SHADER
	if baked != null:
		material.set_shader_parameter(&"static_light", baked.albedo_texture)
		material.set_shader_parameter(&"tint", baked.albedo_color)
	return material


func _find_surface(mesh: Mesh, surface_name: String) -> int:
	for surface in mesh.get_surface_count():
		var material := mesh.surface_get_material(surface)
		if mesh is ArrayMesh and (mesh as ArrayMesh).surface_get_name(surface) == surface_name:
			return surface
		if material != null and material.resource_name == surface_name:
			return surface
	return -1


func _apply() -> void:
	for entry in _materials:
		var mesh_node: MeshInstance3D = entry["mesh"]
		mesh_node.set_surface_override_material(
			entry["surface"], entry["material"] if enabled else null
		)
	_mark_dirty()


func _mark_dirty() -> void:
	_is_dirty = true


func _update_levels() -> void:
	_is_dirty = false
	for entry in _materials:
		var material: ShaderMaterial = entry["material"]
		if entry.has("spot_lamps"):
			var levels := PackedFloat32Array()
			for lamp: FlickerLamp in entry["spot_lamps"]:
				levels.append(0.0 if lamp == null else lamp.level)
			levels.resize(MAX_SPOTS)
			material.set_shader_parameter(&"spot_levels", levels)
		else:
			material.set_shader_parameter(&"lamp_levels", Vector3(
				dark_level, _get_level(entry["green"]), _get_level(entry["blue"])
			))


func _get_level(lamp: int) -> float:
	# The failing lamps leave the same trace of light as the dead ones around them.
	return 1.0 if lamp < 0 else maxf(lamps[lamp].level, dark_level)
