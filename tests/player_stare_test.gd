extends "res://tests/test_case.gd"

const MONSTER_SCENE := preload("res://scenes/enemies/monster.tscn")
const STEP := 1.0 / 60.0

var _monster: Monster
var _player: Node3D
var _stare: PlayerStare


func before_each() -> void:
	var root := (Engine.get_main_loop() as SceneTree).root
	_monster = MONSTER_SCENE.instantiate() as Monster
	root.add_child(_monster)
	_player = Node3D.new()
	root.add_child(_player)
	_player.add_to_group("players")
	_player.position = Vector3(2.0, 1.6, -3.0)
	_stare = _monster.get_node("Model/Rig/Skeleton3D/PlayerStare") as PlayerStare
	_stare._random.seed = 1


func after_each() -> void:
	_player.free()
	_monster.free()


func test_stares_last_one_to_three_seconds_every_five_to_fifteen() -> void:
	_monster.visible_player = _player
	var waits: Array[float] = []
	var durations: Array[float] = []
	var time := 0.0
	var was_staring := false
	while durations.size() < 40:
		_step()
		if _stare.is_staring() != was_staring:
			(durations if was_staring else waits).append(time)
			was_staring = not was_staring
			time = 0.0
		time += STEP
		if was_staring and time > 0.1:
			assert_equal(_stare.flicker._get_offsets(), Vector3.ZERO)

	_assert_random_between(waits, 5.0, 15.0)
	_assert_random_between(durations, 1.0, 3.0)
	_stare.flicker._advance(0.2)
	assert_true(_stare.flicker._get_offsets() != Vector3.ZERO, "Should flick again.")


func test_head_faces_the_player_while_staring() -> void:
	_monster.rotation.y = 0.5
	_monster.visible_player = _player
	_stare._wait_left = 0.0
	for index in 30:
		_step()
		_stare._apply(_stare._weight)

	var skeleton := _stare.get_skeleton()
	var bone := skeleton.find_bone("head")
	var pose := skeleton.global_transform * skeleton.get_bone_global_pose(bone)
	var rest := skeleton.get_bone_global_rest(bone).basis
	var facing := pose.basis * rest.inverse() * Vector3.FORWARD
	var eyes := pose.origin + PlayerStare.EYE_OFFSET
	assert_true(facing.angle_to(_player.global_position - eyes) < deg_to_rad(2.0))


func test_stares_only_at_a_player_in_view() -> void:
	_player.position = Vector3(3.0, 0.0, -1.0)  # Near, but outside the vision cone.
	_monster._physics_process(0.0)
	for index in 60 * 30:
		_step()
		assert_true(not _stare.is_staring())

	_player.position = Vector3(0.5, 0.0, -3.0)
	_monster._physics_process(0.0)
	for index in 60 * 4:
		_step()
	assert_true(not _stare.is_staring(), "Should wait after spotting the player.")
	for index in 60 * 11 + 2:
		_step()
		if _stare.is_staring():
			return
	assert_true(false, "Should stare within 15 seconds of spotting the player.")


func test_body_animation_freezes_during_the_stare() -> void:
	var animation_player := _monster.animation_player
	_monster.visible_player = _player
	animation_player.advance(2.0)
	_stare._wait_left = 0.0
	_step()
	assert_true(_stare.is_staring())
	assert_true(not animation_player.is_playing(), "Should freeze.")

	while _stare.is_staring():
		_step()
	assert_true(animation_player.is_playing(), "Should move again.")
	assert_equal(animation_player.current_animation, "idle")
	assert_true(animation_player.current_animation_position >= 1.9, "Should not start over.")


func test_losing_sight_restarts_the_countdown() -> void:
	_monster.visible_player = _player
	_stare._wait_left = 0.5
	_step()
	_monster.visible_player = null
	_step()
	assert_true(_stare._wait_left >= _stare.min_interval)


func _assert_random_between(times: Array[float], shortest: float, longest: float) -> void:
	assert_true(times.min() >= shortest - 2.0 * STEP, "Too short: %s" % times.min())
	assert_true(times.max() <= longest + 2.0 * STEP, "Too long: %s" % times.max())
	assert_true(times.max() - times.min() > (longest - shortest) * 0.6, "Should be random.")


func _step() -> void:
	_stare.flicker._advance(STEP)
	_stare._advance(STEP)
