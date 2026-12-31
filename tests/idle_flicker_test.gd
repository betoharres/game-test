extends "res://tests/test_case.gd"

const MONSTER_SCENE := preload("res://scenes/enemies/monster.tscn")
const STEP := 1.0 / 480.0

var _monster: Monster
var _flicker: IdleFlicker
var _skeleton: Skeleton3D


func before_each() -> void:
	_monster = MONSTER_SCENE.instantiate() as Monster
	(Engine.get_main_loop() as SceneTree).root.add_child(_monster)
	_flicker = _monster.get_node("Model/Rig/Skeleton3D/IdleFlicker") as IdleFlicker
	_flicker._random.seed = 1
	_skeleton = _flicker.get_skeleton()


func after_each() -> void:
	_monster.free()


func test_flicks_five_to_ten_times_per_second_at_random() -> void:
	var durations: Array[float] = []
	var side := _flicker._side
	var time := 0.0
	while durations.size() < 200:
		_flicker._advance(STEP)
		time += STEP
		if _flicker._side != side:
			side = _flicker._side
			durations.append(time)
			time = 0.0
	durations.pop_front()  # The first flick starts at once.

	var shortest: float = durations.min()
	var longest: float = durations.max()
	assert_true(shortest >= 0.05 - STEP, "Should not flick faster than 10 Hz.")
	assert_true(longest <= 0.1 + STEP, "Should not flick slower than 5 Hz.")
	assert_true(longest - shortest > 0.03, "Should vary between 5 and 10 Hz.")


func test_flick_snaps_then_holds() -> void:
	_flicker._advance(0.0)
	_flicker._advance(_flicker.snap_time)
	var held := _flicker._get_offsets()
	assert_equal(held, _flicker._to)
	assert_true(absf(held.y) >= _flicker.head_tilt_degrees * _flicker.min_strength)
	assert_true(absf(held.y) <= _flicker.head_tilt_degrees)


func test_flick_moves_head_and_upper_body_to_both_sides() -> void:
	for bone_name: String in ["chest", "head"]:
		var bone := _skeleton.find_bone(bone_name)
		var rest := _skeleton.get_bone_global_pose(bone)
		var sides: Array[float] = []
		for side: float in [1.0, -1.0]:
			var before := _get_pose_rotations()
			_flicker._apply(Vector3(5.0, 14.0, 12.0) * side)
			sides.append(_skeleton.get_bone_global_pose(bone).origin.x - rest.origin.x)
			_restore_pose_rotations(before)
		assert_true(sides[0] * sides[1] < 0.0, "%s should move to both sides." % bone_name)


func test_flick_leaves_legs_planted_and_arms_hanging() -> void:
	var names: Array[String] = ["hips", "foot.L", "foot.R", "upper_arm.L", "upper_arm.R"]
	var before: Array[Basis] = []
	for bone_name in names:
		before.append(_skeleton.get_bone_global_pose(_skeleton.find_bone(bone_name)).basis)
	_flicker._apply(Vector3(5.0, 14.0, 12.0))
	for index in names.size():
		var after := _skeleton.get_bone_global_pose(_skeleton.find_bone(names[index])).basis
		assert_true(after.is_equal_approx(before[index]), "%s should not rotate." % names[index])


func _get_pose_rotations() -> Array[Quaternion]:
	var rotations: Array[Quaternion] = []
	for bone in _skeleton.get_bone_count():
		rotations.append(_skeleton.get_bone_pose_rotation(bone))
	return rotations


func _restore_pose_rotations(rotations: Array[Quaternion]) -> void:
	for bone in rotations.size():
		_skeleton.set_bone_pose_rotation(bone, rotations[bone])
