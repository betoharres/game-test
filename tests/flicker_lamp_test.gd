extends "res://tests/test_case.gd"

const MAIN_SCENE := preload("res://scenes/levels/main.tscn")
const MONSTER_SCENE := preload("res://scenes/enemies/monster.tscn")
const STEP := 1.0 / 60.0

var _lamp: FlickerLamp
var _light: OmniLight3D


func before_each() -> void:
	_lamp = FlickerLamp.new()
	_light = OmniLight3D.new()
	_light.light_energy = 2.0
	_lamp.add_child(_light)
	_lamp._random.seed = 1


func after_each() -> void:
	_lamp.free()


func test_steady_lamp_flickers_only_when_told_to() -> void:
	_add_lamp(FlickerLamp.Mode.STEADY)
	assert_equal(_get_levels(20.0).size(), 1)

	_lamp.flicker_for(2.0)
	assert_true(_get_levels(1.9).size() > 5, "Should flicker.")
	_get_levels(0.2)
	assert_false(_lamp.is_flickering())
	assert_equal(_lamp.level, 1.0)
	assert_equal(_light.light_energy, 2.0)


func test_flickering_lamp_is_mostly_on_and_failing_lamp_mostly_off() -> void:
	_add_lamp(FlickerLamp.Mode.FLICKERING)
	assert_true(_get_average_level(300.0) > 0.7)
	_lamp.mode = FlickerLamp.Mode.FAILING
	_lamp._start_rest()
	assert_true(_get_average_level(300.0) < 0.3)


func test_lights_follow_the_lamp() -> void:
	_add_lamp(FlickerLamp.Mode.STEADY)
	_lamp._set_level(0.25)
	assert_equal(_light.light_energy, 0.5)


func test_level_lamps_dim_their_surfaces_and_can_be_switched_off() -> void:
	var main := MAIN_SCENE.instantiate()
	(Engine.get_main_loop() as SceneTree).root.add_child(main)
	var level_lamps := main.get_node("LevelLamps") as LevelLamps
	var shares := level_lamps.shares
	assert_equal(level_lamps.lamps.size(), shares.failing_lamps.size() + shares.flickering_lamps.size())
	for index in shares.meshes.size():
		assert_not_null(main.get_node_or_null(shares.meshes[index]), shares.meshes[index])

	var hall := main.get_node("NorthWing/HallBaffles/hall_baffles") as MeshInstance3D
	var material := hall.get_surface_override_material(0) as ShaderMaterial
	level_lamps.lamps[1]._set_level(0.5)
	level_lamps._process(0.0)
	var levels: Vector3 = material.get_shader_parameter(&"lamp_levels")
	assert_true(is_equal_approx(levels.x, level_lamps.dark_level))
	assert_true(is_equal_approx(levels.y, 0.5))

	level_lamps.enabled = false
	assert_true(hall.get_surface_override_material(0) == null)
	main.free()


func test_lamps_near_the_monster_flicker_during_its_stare() -> void:
	_add_lamp(FlickerLamp.Mode.STEADY)
	var far_lamp := FlickerLamp.new()
	var monster := MONSTER_SCENE.instantiate() as Monster
	var player := Node3D.new()
	for node: Node3D in [far_lamp, monster, player]:
		(Engine.get_main_loop() as SceneTree).root.add_child(node)
	_lamp.position = Vector3(0.0, 2.0, -4.0)
	far_lamp.position = Vector3(0.0, 2.0, -20.0)
	player.position = Vector3(0.0, 0.0, -5.0)

	var stare := monster.get_node("Model/Rig/Skeleton3D/PlayerStare") as PlayerStare
	stare._start_staring(player)
	assert_true(_lamp.is_flickering())
	assert_equal(_lamp._phase_left, stare._stare_left)
	assert_false(far_lamp.is_flickering())
	for node: Node3D in [far_lamp, monster, player]:
		node.free()


func _add_lamp(mode: FlickerLamp.Mode) -> void:
	_lamp.mode = mode
	(Engine.get_main_loop() as SceneTree).root.add_child(_lamp)


## The different levels seen over some time.
func _get_levels(seconds: float) -> Dictionary[float, bool]:
	var levels: Dictionary[float, bool] = {}
	for index in roundi(seconds / STEP):
		_lamp._advance(STEP)
		levels[_lamp.level] = true
	return levels


func _get_average_level(seconds: float) -> float:
	var total := 0.0
	var steps := roundi(seconds / STEP)
	for index in steps:
		_lamp._advance(STEP)
		total += _lamp.level
	return total / steps
