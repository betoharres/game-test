@tool
class_name Balloon
extends RigidBody3D
## Hangs motionless in the air until a player brushes against it.

@export var color := Color(0.03, 0.3, 0.045):
	set(value):
		color = value
		if is_node_ready():
			_apply_color()


func _ready() -> void:
	_apply_color()


func _apply_color() -> void:
	for mesh: MeshInstance3D in [$Skin, $Knot]:
		mesh.set_instance_shader_parameter("color", color)
