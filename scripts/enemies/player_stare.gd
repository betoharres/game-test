class_name PlayerStare
extends SkeletonModifier3D
## Experimental: while the monster sees a player, it now and then freezes to stare at them.
##
## Turn off `active` or delete this node to go back to constant flicking. It must come after
## the IdleFlicker in the skeleton, so that the stare has the last word on the head's pose.

const NECK_BONE := &"neck"
const HEAD_BONE := &"head"
## Part of the turn towards the player that the neck makes.
const NECK_SHARE := 0.4
## Eyes, relative to the head bone, in the model's axes.
const EYE_OFFSET := Vector3(0.0, 0.08, 0.0)

@export var monster: Monster
@export var flicker: IdleFlicker
## Shortest time the flicking stops for.
@export_range(0.1, 10.0, 0.1, "suffix:s") var min_duration: float = 1.0
## Longest time the flicking stops for.
@export_range(0.1, 10.0, 0.1, "suffix:s") var max_duration: float = 3.0
## Shortest time a player has to stay in view before a stare, and between two stares.
@export_range(0.0, 60.0, 0.5, "suffix:s") var min_interval: float = 5.0
## Longest time a player has to stay in view before a stare, and between two stares.
@export_range(0.0, 60.0, 0.5, "suffix:s") var max_interval: float = 15.0
## Lamps this close flicker for as long as the stare lasts.
@export_range(0.0, 30.0, 0.5, "suffix:m") var lamp_flicker_distance: float = 6.0
## Time taken to turn towards the player, and back.
@export_range(0.01, 1.0, 0.01, "suffix:s") var turn_time: float = 0.1
## Farthest the head turns, for players who leave the monster's view during a stare.
@export_range(0.0, 120.0, 1.0, "suffix:°") var max_turn_degrees: float = 85.0
@export_range(0.0, 80.0, 1.0, "suffix:°") var max_pitch_degrees: float = 50.0

var _random := RandomNumberGenerator.new()
var _target: Node3D
var _wait_left: float = 0.0
var _stare_left: float = 0.0
var _weight: float = 0.0
# Direction of the stare as (pitch, yaw), in radians. Kept while the head turns back.
var _angles := Vector2.ZERO


func _ready() -> void:
	_start_waiting()


func _process_modification_with_delta(delta: float) -> void:
	_advance(delta)
	if _weight > 0.0:
		_apply(smoothstep(0.0, 1.0, _weight))


func is_staring() -> bool:
	return _stare_left > 0.0


func _advance(delta: float) -> void:
	if is_staring():
		_stare_left -= delta
		if not is_staring():
			monster.animation_player.play()
			_start_waiting()
	elif monster == null or not is_instance_valid(monster.visible_player):
		_start_waiting()  # The countdown runs only while a player is in view.
	else:
		_wait_left -= delta
		if _wait_left <= 0.0:
			_start_staring(monster.visible_player)

	_weight = move_toward(_weight, 1.0 if is_staring() else 0.0, delta / turn_time)
	if is_staring() and is_instance_valid(_target):
		var limit := Vector2(deg_to_rad(max_pitch_degrees), deg_to_rad(max_turn_degrees))
		_angles = _get_angles_to(_target).clamp(-limit, limit)


func _start_waiting() -> void:
	_wait_left = _random.randf_range(min_interval, max_interval)


func _start_staring(player: Node3D) -> void:
	_target = player
	_stare_left = _random.randf_range(min_duration, max_duration)
	# The body freezes; only the head moves, to keep facing the player.
	monster.animation_player.pause()
	if flicker != null:
		flicker.pause(_stare_left)
	for node in get_tree().get_nodes_in_group(FlickerLamp.GROUP):
		var lamp := node as FlickerLamp
		if lamp.global_position.distance_to(monster.global_position) <= lamp_flicker_distance:
			lamp.flicker_for(_stare_left)


func _get_angles_to(player: Node3D) -> Vector2:
	var skeleton := get_skeleton()
	var player_head := player.get_node_or_null(^"Head") as Node3D
	var point := (player if player_head == null else player_head).global_position
	var eyes := skeleton.get_bone_global_pose(skeleton.find_bone(HEAD_BONE)).origin + EYE_OFFSET
	var direction := skeleton.to_local(point) - eyes
	return Vector2(
		atan2(direction.y, Vector2(direction.x, direction.z).length()),
		atan2(-direction.x, -direction.z)
	)


func _apply(weight: float) -> void:
	_aim_bone(NECK_BONE, _angles * NECK_SHARE, weight)
	_aim_bone(HEAD_BONE, _angles, weight)


## Blends a bone from its animated pose to its rest pose turned by the given angles.
func _aim_bone(bone_name: StringName, angles: Vector2, weight: float) -> void:
	var skeleton := get_skeleton()
	var bone := skeleton.find_bone(bone_name)
	var parent := skeleton.get_bone_parent(bone)
	var parent_rotation := skeleton.get_bone_global_pose(parent).basis.get_rotation_quaternion()
	var rest := skeleton.get_bone_global_rest(bone).basis.get_rotation_quaternion()
	var aim := Quaternion(Vector3.UP, angles.y) * Quaternion(Vector3.RIGHT, angles.x)
	var pose := skeleton.get_bone_pose_rotation(bone)
	skeleton.set_bone_pose_rotation(
		bone, pose.slerp(parent_rotation.inverse() * aim * rest, weight)
	)
