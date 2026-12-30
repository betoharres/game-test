extends "res://tests/test_case.gd"

const PLAYER_SCENE := preload("res://scenes/player/player.tscn")
const DELTA := 1.0 / 60.0

var _controller: FirstPersonController
var _ladder: Ladder


func before_each() -> void:
	var root := (Engine.get_main_loop() as SceneTree).root
	_ladder = Ladder.new()
	_ladder.height = 3.0
	root.add_child(_ladder)
	_controller = PLAYER_SCENE.instantiate() as FirstPersonController
	root.add_child(_controller)
	_controller.global_position = Vector3(0.0, 1.0, _ladder.hold_distance)
	_controller.enter_ladder(_ladder)


func after_each() -> void:
	_controller.free()
	_ladder.free()


func test_climbs_toward_descends_away_and_holds_without_input() -> void:
	var speed := _controller.climb_speed
	assert_true(_controller._is_climbing(Vector3.ZERO))
	assert_equal(_controller._get_climb_velocity(Vector3.FORWARD, DELTA), Vector3.UP * speed)
	assert_equal(_controller._get_climb_velocity(Vector3.BACK, DELTA), Vector3.DOWN * speed)
	assert_equal(_controller._get_climb_velocity(Vector3.RIGHT, DELTA), Vector3.DOWN * speed)
	assert_equal(_controller._get_climb_velocity(Vector3.ZERO, DELTA), Vector3.ZERO)


func test_steps_off_onto_the_upper_floor() -> void:
	_controller.global_position.y = _ladder.height + 0.03
	var velocity := _controller._get_climb_velocity(Vector3.FORWARD, DELTA)
	assert_true(velocity.z < 0.0, "Should move over the ledge.")
	assert_true(
		velocity.y * DELTA <= FirstPersonController.LADDER_TOP_CLEARANCE,
		"Should not climb past the top."
	)


func test_leaving_or_letting_go_ends_the_climb() -> void:
	_controller._has_let_go_of_ladder = true
	assert_false(_controller._is_climbing(Vector3.FORWARD))
	_controller._has_let_go_of_ladder = false
	_controller.exit_ladder(_ladder)
	assert_false(_controller._is_climbing(Vector3.FORWARD))
