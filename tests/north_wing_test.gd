extends "res://tests/test_case.gd"

const NORTH_WING_SCENE := preload("res://scenes/levels/north_wing.tscn")
const BACKROOMS_MESH := preload("res://backrooms-vr/source/Backrooms_Bake.obj")
const HALLS: Array[String] = [
	"HallThreshold",
	"HallPillars",
	"HallCurve",
	"HallDoors",
	"HallArches",
	"HallBaffles",
	"HallSunken",
	"HallLobby",
	"HallService",
]
# Knee-height walking lines, as x/z. Both ends lie inside the original level.
const MAIN_LOOP: Array[Vector2] = [
	Vector2(3.0, 5.27), Vector2(15.8, 5.27), Vector2(15.8, 0.0), Vector2(25.7, 0.0),
	Vector2(25.7, -1.9), Vector2(25.0, -4.7), Vector2(22.6, -7.3), Vector2(19.5, -8.12),
	Vector2(-14.3, -8.12), Vector2(-14.3, -9.9), Vector2(-17.2, -9.9), Vector2(-17.2, -6.3),
	Vector2(-20.2, -6.3), Vector2(-20.2, -9.9), Vector2(-23.2, -9.9), Vector2(-23.2, -6.3),
	Vector2(-26.5, -6.3), Vector2(-26.5, -8.2), Vector2(-45.0, -8.2), Vector2(-45.0, -7.0),
	Vector2(-49.66, -7.0), Vector2(-49.66, 0.0),
]
const SERVICE_BYPASS: Array[Vector2] = [
	Vector2(7.1, -8.12), Vector2(7.1, -14.65), Vector2(-8.65, -14.65), Vector2(-8.65, -17.65),
	Vector2(-26.8, -17.65), Vector2(-26.8, -8.2),
]

var _wing: Node3D
var _faces: PackedVector3Array


func before_each() -> void:
	_wing = NORTH_WING_SCENE.instantiate() as Node3D
	(Engine.get_main_loop() as SceneTree).root.add_child(_wing)
	_faces = _collect_collision_faces()


func after_each() -> void:
	_wing.free()


func test_every_hall_has_a_mesh_and_world_collision() -> void:
	for hall_name in HALLS:
		var hall := _wing.get_node_or_null(hall_name)
		assert_not_null(hall, "Missing hall %s." % hall_name)
		if hall == null:
			continue
		assert_false(
			hall.find_children("*", "MeshInstance3D", true, false).is_empty(),
			"%s has no mesh." % hall_name
		)
		var bodies := hall.find_children("*", "StaticBody3D", true, false)
		assert_equal(bodies.size(), 1, "%s needs exactly one collision body." % hall_name)
		for body: StaticBody3D in bodies:
			assert_equal(body.collision_layer, 1, "%s must be on the World layer." % hall_name)


func test_main_loop_is_open_from_start_corridor_to_exit_doors() -> void:
	_assert_path_is_clear(MAIN_LOOP, 0.4)


func test_service_bypass_is_open_only_below_the_duct() -> void:
	_assert_path_is_clear(SERVICE_BYPASS, 0.4)
	assert_true(
		_is_blocked(Vector3(-15.0, 1.5, -17.65), Vector3(-19.5, 1.5, -17.65)),
		"The duct should stop a standing player."
	)


func _assert_path_is_clear(path: Array[Vector2], height: float) -> void:
	for index in path.size() - 1:
		var from := Vector3(path[index].x, height, path[index].y)
		var to := Vector3(path[index + 1].x, height, path[index + 1].y)
		assert_false(_is_blocked(from, to), "Path is blocked between %s and %s." % [from, to])


func _is_blocked(from: Vector3, to: Vector3) -> bool:
	for index in range(0, _faces.size(), 3):
		if Geometry3D.segment_intersects_triangle(
			from, to, _faces[index], _faces[index + 1], _faces[index + 2]
		) != null:
			return true
	return false


func _collect_collision_faces() -> PackedVector3Array:
	var faces := PackedVector3Array()
	for shape_node: CollisionShape3D in _wing.find_children("*", "CollisionShape3D", true, false):
		var shape := shape_node.shape as ConcavePolygonShape3D
		if shape != null:
			faces.append_array(shape_node.global_transform * shape.get_faces())
	# main.gd builds the original level's collision from the same surfaces.
	for surface_index in BACKROOMS_MESH.get_surface_count():
		if not BACKROOMS_MESH.surface_get_name(surface_index).begins_with("Wall_"):
			continue
		var arrays := BACKROOMS_MESH.surface_get_arrays(surface_index)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for vertex_index: int in arrays[Mesh.ARRAY_INDEX]:
			faces.append(vertices[vertex_index])
	return faces
