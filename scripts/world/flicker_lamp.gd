class_name FlickerLamp
extends Node3D
## Decides how bright a faulty lamp is from moment to moment. Lights below this node follow it.

signal level_changed(level: float)

enum Mode {
	## Only flickers when told to.
	STEADY,
	## On, with random bursts of flickering and short blackouts.
	FLICKERING,
	## Off, sputtering on now and then.
	FAILING,
}

const GROUP := &"flicker_lamps"

@export var mode := Mode.STEADY
@export_group("Timing")
## Shortest time between two bursts of flickering.
@export_range(0.0, 60.0, 0.1, "suffix:s") var min_rest: float = 2.0
## Longest time between two bursts of flickering.
@export_range(0.0, 60.0, 0.1, "suffix:s") var max_rest: float = 9.0
@export_range(0.0, 10.0, 0.1, "suffix:s") var min_burst: float = 0.3
@export_range(0.0, 10.0, 0.1, "suffix:s") var max_burst: float = 1.6
## How often a flickering lamp goes dark for a while after a burst.
@export_range(0.0, 1.0, 0.05) var blackout_chance: float = 0.25

## Brightness, from 0 when off to 1 when fully on.
var level: float = 1.0
var _random := RandomNumberGenerator.new()
var _bursting := false
var _phase_left: float = 0.0
var _step_left: float = 0.0
var _resting_level: float = 1.0
var _light_energies: Dictionary[Light3D, float] = {}


func _ready() -> void:
	add_to_group(GROUP)
	for child in get_children():
		var light := child as Light3D
		if light != null:
			_light_energies[light] = light.light_energy
	_start_rest()


func _process(delta: float) -> void:
	_advance(delta)


## Makes the lamp flicker right now, whatever its mode.
func flicker_for(seconds: float) -> void:
	_bursting = true
	_phase_left = seconds
	_step_left = 0.0


func is_flickering() -> bool:
	return _bursting


func _advance(delta: float) -> void:
	if mode == Mode.STEADY and not _bursting:
		return
	_phase_left -= delta
	if _phase_left <= 0.0:
		if _bursting:
			_start_rest()
		else:
			flicker_for(_random.randf_range(min_burst, max_burst))
	if not _bursting:
		return
	_step_left -= delta
	if _step_left <= 0.0:
		_step_left = _random.randf_range(0.03, 0.13)
		var is_on := _random.randf() < 0.5
		_set_level(_random.randf_range(0.6, 1.0) if is_on else _random.randf_range(0.0, 0.2))


func _start_rest() -> void:
	_bursting = false
	_phase_left = _random.randf_range(min_rest, max_rest)
	_resting_level = 0.0 if mode == Mode.FAILING else 1.0
	if mode == Mode.FLICKERING and is_node_ready() and _random.randf() < blackout_chance:
		_resting_level = 0.0
		_phase_left = _random.randf_range(0.4, 2.0)
	_set_level(_resting_level)


func _set_level(value: float) -> void:
	if value == level:
		return
	level = value
	for light in _light_energies:
		light.light_energy = _light_energies[light] * level
	level_changed.emit(level)
