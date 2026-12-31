extends "res://tests/wing_test_case.gd"

const NORTH_WING_SCENE := preload("res://scenes/levels/north_wing.tscn")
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


func before_each() -> void:
	load_wings([NORTH_WING_SCENE])


func test_every_hall_has_a_mesh_and_world_collision() -> void:
	assert_halls_are_solid(_wings[0], HALLS)


func test_main_loop_is_open_from_start_corridor_to_exit_doors() -> void:
	assert_path_is_clear(_at_knee_height(MAIN_LOOP))


func test_service_bypass_is_open_only_below_the_duct() -> void:
	assert_path_is_clear(_at_knee_height(SERVICE_BYPASS))
	assert_true(
		is_blocked(Vector3(-15.0, 1.5, -17.65), Vector3(-19.5, 1.5, -17.65)),
		"The duct should stop a standing player."
	)


func test_realtime_lamps_can_be_switched_back_to_the_bake() -> void:
	var lamps := _wings[0].get_node("ServiceRealtimeLamps") as RealtimeLamps
	var hall := lamps.get_node(lamps.hall_path) as MeshInstance3D
	lamps.enabled = true
	assert_true(lamps.visible)
	assert_equal(hall.material_override, lamps.relit_material)
	lamps.enabled = false
	assert_true(not lamps.visible)
	assert_true(hall.material_override == null)


func _at_knee_height(points: Array[Vector2]) -> Array[Vector3]:
	var path: Array[Vector3] = []
	for point in points:
		path.append(Vector3(point.x, 0.4, point.y))
	return path
