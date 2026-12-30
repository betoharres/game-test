extends "res://tests/test_case.gd"
## Shared checks for level wings made of baked halls.

const BACKROOMS_MESH := preload("res://backrooms-vr/source/Backrooms_Bake.obj")

var _wings: Array[Node3D] = []
var _faces: PackedVector3Array


## Adds the wings to the tree and gathers every collision triangle, original level included.
func load_wings(scenes: Array[PackedScene]) -> void:
	_faces = PackedVector3Array()
	for scene in scenes:
		var wing := scene.instantiate() as Node3D
		(Engine.get_main_loop() as SceneTree).root.add_child(wing)
		_wings.append(wing)
		for shape_node: CollisionShape3D in wing.find_children("*", "CollisionShape3D", true, false):
			var shape := shape_node.shape as ConcavePolygonShape3D
			if shape != null:
				_faces.append_array(shape_node.global_transform * shape.get_faces())
	# main.gd builds the original level's collision from the same surfaces.
	for surface_index in BACKROOMS_MESH.get_surface_count():
		if not BACKROOMS_MESH.surface_get_name(surface_index).begins_with("Wall_"):
			continue
		var arrays := BACKROOMS_MESH.surface_get_arrays(surface_index)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for vertex_index: int in arrays[Mesh.ARRAY_INDEX]:
			_faces.append(vertices[vertex_index])


func after_each() -> void:
	for wing in _wings:
		wing.free()
	_wings.clear()


func assert_halls_are_solid(wing: Node3D, hall_names: Array[String]) -> void:
	for hall_name in hall_names:
		var hall := wing.get_node_or_null(hall_name)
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


func assert_path_is_clear(path: Array[Vector3]) -> void:
	for index in path.size() - 1:
		assert_false(
			is_blocked(path[index], path[index + 1]),
			"Path is blocked between %s and %s." % [path[index], path[index + 1]]
		)


func is_blocked(from: Vector3, to: Vector3) -> bool:
	for index in range(0, _faces.size(), 3):
		if Geometry3D.segment_intersects_triangle(
			from, to, _faces[index], _faces[index + 1], _faces[index + 2]
		) != null:
			return true
	return false
