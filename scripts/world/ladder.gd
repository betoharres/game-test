class_name Ladder
extends Area3D
## Climbable zone in front of a ladder mesh. Place the origin at the foot of the ladder, on the
## surface it leans against, with local +Z pointing at the climber.

## Meters from the origin up to the floor the ladder leads to.
@export var height: float = 3.0
## Distance the climber's center keeps from the origin plane.
@export var hold_distance: float = 0.5
@export var size := Vector2(0.7, 0.9)


func _ready() -> void:
	collision_layer = 0
	collision_mask = 2
	var box := BoxShape3D.new()
	box.size = Vector3(size.x, height, size.y)
	var shape := CollisionShape3D.new()
	shape.shape = box
	shape.position = Vector3(0.0, height * 0.5, size.y * 0.5)
	add_child(shape)
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)


func _on_body_entered(body: Node3D) -> void:
	var player := body as FirstPersonController
	if player != null:
		player.enter_ladder(self)


func _on_body_exited(body: Node3D) -> void:
	var player := body as FirstPersonController
	if player != null:
		player.exit_ladder(self)
