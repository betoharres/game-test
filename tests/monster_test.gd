extends "res://tests/test_case.gd"

const MONSTER_SCENE := preload("res://scenes/enemies/monster.tscn")

class SoundTarget:
	extends Node3D
	var current_sound_radius: float = 0.0

var _monster: Monster
var _target: SoundTarget


func before_each() -> void:
	_monster = MONSTER_SCENE.instantiate() as Monster
	(Engine.get_main_loop() as SceneTree).root.add_child(_monster)
	_target = SoundTarget.new()
	(Engine.get_main_loop() as SceneTree).root.add_child(_target)
	_target.add_to_group("players")
	_target.add_to_group("detectable_sound_emitters")


func after_each() -> void:
	_target.free()
	_monster.free()


func test_vision_is_relaxed_outside_the_cone_or_behind_a_wall() -> void:
	assert_equal(
		_monster._get_visual_detection_state(Vector3(10.0, 0.0, -1.0), true),
		Monster.State.RELAXED
	)
	assert_equal(
		_monster._get_visual_detection_state(Vector3(0.0, 0.0, -10.0), false),
		Monster.State.RELAXED
	)


func test_vision_is_suspicious_in_far_third_and_attacking_when_nearer() -> void:
	assert_equal(
		_monster._get_visual_detection_state(Vector3(0.0, 0.0, -10.0), true),
		Monster.State.SUSPICIOUS
	)
	assert_equal(
		_monster._get_visual_detection_state(Vector3(0.0, 0.0, -6.0), true),
		Monster.State.ATTACKING
	)


func test_hearing_uses_emitter_radius_and_five_meter_attack_distance() -> void:
	assert_equal(
		_monster._get_hearing_detection_state(7.0, 9.0),
		Monster.State.SUSPICIOUS
	)
	assert_equal(
		_monster._get_hearing_detection_state(4.0, 5.0),
		Monster.State.ATTACKING
	)
	assert_equal(
		_monster._get_hearing_detection_state(6.0, 5.0),
		Monster.State.RELAXED
	)


func test_physics_update_changes_state_and_cone_color_in_real_time() -> void:
	_target.position = Vector3(0.0, 0.0, 7.0)
	_target.current_sound_radius = 9.0
	_monster._physics_process(0.0)

	assert_equal(_monster.current_state, Monster.State.SUSPICIOUS)
	assert_equal(_get_cone_color(), Color(_monster.suspicious_color, 0.16))

	_target.position = Vector3(0.0, 0.0, 4.0)
	_monster._physics_process(0.0)

	assert_equal(_monster.current_state, Monster.State.ATTACKING)
	assert_equal(_get_cone_color(), Color(_monster.attacking_color, 0.16))


func test_visible_player_is_the_nearest_one_in_the_vision_cone() -> void:
	_target.position = Vector3(0.0, 0.0, 4.0)
	_monster._physics_process(0.0)
	assert_true(_monster.visible_player == null, "Should not see behind itself.")

	var nearer := Node3D.new()
	(Engine.get_main_loop() as SceneTree).root.add_child(nearer)
	nearer.add_to_group("players")
	_target.position = Vector3(0.0, 0.0, -6.0)
	nearer.position = Vector3(0.0, 0.0, -3.0)
	_monster._physics_process(0.0)
	assert_true(_monster.visible_player == nearer)
	nearer.free()


func test_idle_animation_plays_and_loops() -> void:
	assert_true(_monster.animation_player.is_playing())
	assert_equal(_monster.animation_player.current_animation, "idle")
	var idle := _monster.animation_player.get_animation(&"idle")
	assert_equal(idle.loop_mode, Animation.LOOP_LINEAR)
	assert_true(idle.length > 16.0, "Should cover the whole reference loop.")


func _get_cone_color() -> Color:
	var material := _monster.vision_cone.mesh.surface_get_material(0) as StandardMaterial3D
	return material.albedo_color
