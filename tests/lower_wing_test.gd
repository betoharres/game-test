extends "res://tests/wing_test_case.gd"

const NORTH_WING_SCENE := preload("res://scenes/levels/north_wing.tscn")
const LOWER_WING_SCENE := preload("res://scenes/levels/lower_wing.tscn")
const HALLS: Array[String] = [
	"LowerBathroom",
	"LowerStairwell",
	"LowerLadder",
	"LowerBedroom",
	"LowerStop",
	"LowerMural",
	"LowerClouds",
	"LowerBalloons",
	"LowerDip",
	"LowerSky",
]
# Knee-height walking line from the doors hall to the lobby.
const ROUTE: Array[Vector3] = [
	Vector3(13.4, 0.4, -8.12), Vector3(13.4, 0.4, -11.6), Vector3(13.5, -2.1, -11.7),
	Vector3(13.5, -2.1, -12.2), Vector3(13.5, -4.2, -15.7), Vector3(11.5, -4.2, -15.87),
	Vector3(3.8, -4.2, -19.62), Vector3(3.8, -1.3, -19.62), Vector3(-0.9, -1.3, -19.62),
	Vector3(-1.45, -1.3, -20.9), Vector3(-1.45, -1.3, -23.5), Vector3(-3.3, -1.3, -28.0),
	Vector3(-3.3, -1.3, -32.0), Vector3(-7.0, -1.3, -33.4), Vector3(-28.15, -1.3, -33.4),
	Vector3(-28.15, -1.3, -31.45), Vector3(-32.5, -1.3, -31.45), Vector3(-32.5, -1.3, -24.85),
	Vector3(-34.6, -1.3, -24.85), Vector3(-40.6, -1.3, -28.6), Vector3(-40.6, -1.3, -32.8),
	Vector3(-46.0, -1.3, -32.8), Vector3(-46.0, -4.2, -24.8), Vector3(-45.7, -4.2, -22.0),
	Vector3(-42.6, -4.2, -15.6), Vector3(-42.6, -4.2, -13.8), Vector3(-50.3, 0.4, -13.8),
	Vector3(-50.9, 0.4, -13.8), Vector3(-50.9, 0.4, -10.0),
]
const UPPER_FLOOR := -1.78


func before_each() -> void:
	load_wings([LOWER_WING_SCENE, NORTH_WING_SCENE])


func test_every_area_has_a_mesh_and_world_collision() -> void:
	assert_halls_are_solid(_wings[0], HALLS)


func test_route_is_open_from_the_bathroom_door_to_the_lobby() -> void:
	assert_path_is_clear(ROUTE)


func test_crawl_tunnel_stops_a_standing_player() -> void:
	var head_height := UPPER_FLOOR + 1.5
	assert_true(is_blocked(Vector3(4.0, head_height, -19.62), Vector3(-1.0, head_height, -19.62)))


func test_ladders_reach_the_floors_they_lead_to() -> void:
	var hatch := _wings[0].get_node("HatchLadder") as Ladder
	var wall := _wings[0].get_node("WallLadder") as Ladder
	assert_true(is_equal_approx(hatch.global_position.y + hatch.height, -0.12))
	assert_true(is_equal_approx(wall.global_position.y + wall.height, UPPER_FLOOR))


func test_balloons_react_to_players_without_blocking_them() -> void:
	var player_mask := 1
	for balloon: Balloon in _wings[0].get_node("Balloons").get_children():
		assert_equal(balloon.collision_layer & player_mask, 0)
		assert_true(balloon.get_collision_mask_value(2))
