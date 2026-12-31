class_name IdleFlicker
extends SkeletonModifier3D
## Makes the head and upper body flick from side to side on top of the playing animation.
##
## Each flick snaps to the other side and holds there until the next one. Its frequency and
## strength are random, so the motion never settles into a rhythm or repeats.

const TORSO_BONES: Array[StringName] = [&"spine", &"ribs", &"chest"]
const NECK_BONE := &"neck"
const HEAD_BONE := &"head"
const ARM_BONES: Array[StringName] = [&"upper_arm.L", &"upper_arm.R"]
## Part of the head's movement that comes from the neck.
const NECK_SHARE := 0.4

@export_group("Frequency")
## Slowest flicking, in full left-right swings per second.
@export_range(0.5, 15.0, 0.1, "suffix:Hz") var min_frequency: float = 5.0
## Fastest flicking, in full left-right swings per second.
@export_range(0.5, 15.0, 0.1, "suffix:Hz") var max_frequency: float = 10.0
## Time taken to snap to the other side. Longer times look like smooth shaking.
@export_range(0.0, 0.1, 0.005, "suffix:s") var snap_time: float = 0.035

@export_group("Amplitude")
## Farthest the upper body leans to each side.
@export_range(0.0, 20.0, 0.5, "suffix:°") var torso_lean_degrees: float = 5.0
## Farthest the head tilts to each side, on top of the upper body's lean.
@export_range(0.0, 45.0, 0.5, "suffix:°") var head_tilt_degrees: float = 14.0
## Farthest the head turns to each side.
@export_range(0.0, 45.0, 0.5, "suffix:°") var head_turn_degrees: float = 12.0
## Weakest flick, as a fraction of the amplitudes above.
@export_range(0.0, 1.0, 0.05) var min_strength: float = 0.35

var _random := RandomNumberGenerator.new()
var _side: float = 1.0
var _elapsed: float = 0.0
var _duration: float = 0.0
# Offsets as (torso lean, head tilt, head turn), in degrees.
var _from := Vector3.ZERO
var _to := Vector3.ZERO


func _process_modification_with_delta(delta: float) -> void:
	_advance(delta)
	_apply(_get_offsets())


## Settles back to the plain animation for a while, then starts flicking again.
func pause(duration: float) -> void:
	_from = _get_offsets()
	_to = Vector3.ZERO
	_elapsed = 0.0
	_duration = duration


func _advance(delta: float) -> void:
	_elapsed += delta
	while _elapsed >= _duration:
		_elapsed -= _duration
		_start_flick()


func _start_flick() -> void:
	_side = -_side
	# A full swing is two flicks: one to each side.
	_duration = 0.5 / _random.randf_range(min_frequency, max_frequency)
	_from = _to
	_to = _side * Vector3(
		torso_lean_degrees * _random.randf_range(min_strength, 1.0),
		head_tilt_degrees * _random.randf_range(min_strength, 1.0),
		head_turn_degrees * _random.randf_range(min_strength, 1.0)
	)


func _get_offsets() -> Vector3:
	var snap := minf(snap_time, _duration)
	if _elapsed >= snap:
		return _to
	return _from.lerp(_to, smoothstep(0.0, snap, _elapsed))


func _apply(offsets: Vector3) -> void:
	var skeleton := get_skeleton()
	if skeleton == null:
		return

	# The arms are carried by the shoulders but keep hanging instead of whipping around.
	var arm_rotations: Array[Quaternion] = []
	for arm in ARM_BONES:
		arm_rotations.append(_get_global_rotation(skeleton, skeleton.find_bone(arm)))

	var lean := Quaternion(Vector3.BACK, deg_to_rad(offsets.x) / TORSO_BONES.size())
	for bone in TORSO_BONES:
		_rotate_bone(skeleton, bone, lean)

	var tilt := deg_to_rad(offsets.y)
	var turn := deg_to_rad(offsets.z)
	_rotate_bone(skeleton, NECK_BONE, _get_head_rotation(tilt, turn, NECK_SHARE))
	_rotate_bone(skeleton, HEAD_BONE, _get_head_rotation(tilt, turn, 1.0 - NECK_SHARE))

	for index in ARM_BONES.size():
		var arm := skeleton.find_bone(ARM_BONES[index])
		var parent_rotation := _get_global_rotation(skeleton, skeleton.get_bone_parent(arm))
		skeleton.set_bone_pose_rotation(arm, parent_rotation.inverse() * arm_rotations[index])


func _get_head_rotation(tilt: float, turn: float, share: float) -> Quaternion:
	return Quaternion(Vector3.BACK, tilt * share) * Quaternion(Vector3.UP, turn * share)


## Rotates a bone and everything below it around the skeleton's axes.
func _rotate_bone(skeleton: Skeleton3D, bone_name: StringName, rotation_offset: Quaternion) -> void:
	var bone := skeleton.find_bone(bone_name)
	var parent_rotation := _get_global_rotation(skeleton, skeleton.get_bone_parent(bone))
	skeleton.set_bone_pose_rotation(
		bone,
		parent_rotation.inverse() * rotation_offset * parent_rotation
		* skeleton.get_bone_pose_rotation(bone)
	)


func _get_global_rotation(skeleton: Skeleton3D, bone: int) -> Quaternion:
	return skeleton.get_bone_global_pose(bone).basis.get_rotation_quaternion()
