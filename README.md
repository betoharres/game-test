# First Person Foundation

A small Godot 4.x 3D project with a reusable first-person controller and a playable test level.

## Run

Open this folder in Godot and press `F6` or `F5`. The project uses the compatibility renderer so it also runs on systems without Vulkan support.

The project starts in offline mode by default. Experimental multiplayer uses direct ENet connections over UDP and supports one host plus three clients:

```bash
# Host on the default UDP port 7000.
godot --path . -- --host

# Join a host. Localhost is useful for testing multiple instances.
godot --path . -- --join=127.0.0.1

# Override the port on both the host and its clients.
godot --path . -- --host --port=7001
godot --path . -- --join=127.0.0.1 --port=7001
```

There is no connection UI, matchmaking, reconnection, NAT traversal, or production security. Internet hosts must manually forward the selected UDP port.

See [Experimental Multiplayer Tutorial](MULTIPLAYER.md) for LAN and internet connection instructions.

## Controls

- `W`, `A`, `S`, `D`: move
- `Shift`: sprint for up to about four seconds; stamina starts regenerating 2.5 seconds after sprinting stops
- Hold `Ctrl`: crouch
- Hold `Q` / `E`: lean left / right
- `Space`: jump, or let go of a ladder
- Ladders: walk into one to climb; move in any other direction to climb down
- Mouse: look
- Hold right click: zoom the camera by 60% over 0.7 seconds
- `Escape`: release the mouse
- Left click: capture the mouse again

## Structure

- `project.godot`: project settings and input actions
- `scenes/levels/main.tscn`: starting level, multiplayer session, and HUD
- `scenes/levels/north_wing.tscn`: hall variations that loop from the start corridor to the exit doors
- `scenes/levels/lower_wing.tscn`: areas under the bathroom hatch, looping from the doors hall to the lobby
- `scenes/props/balloon.tscn`: floating balloon that drifts when a player touches it
- `scripts/world/ladder.gd`: climbable zone placed in front of a ladder mesh
- `backrooms-vr/halls/`: one light-baked glTF per hall; `source/` holds the Blender file and scripts
- `scenes/effects/retro_screen_effect.tscn`: reusable full-screen retro post-process
- `scenes/player/player.tscn`: reusable player node tree
- `scenes/enemies/monster.tscn`: stationary enemy that sways in place and detects players
- `characters/monster/`: the monster's model; `source/` holds the Blender file and the scripts that build it
- `scripts/player/first_person_controller.gd`: movement and camera controller

Player tuning values are exported on the root of `player.tscn`. The camera includes a three-meter `InteractionRay` ready for interaction logic.

The HUD's hearing-signature meter shows how far the local player's movement can alert enemies. Crouching, walking, and sprinting use separate exported sound radii. Nodes that enemies are allowed to hear belong to the `detectable_sound_emitters` Godot group and expose a `current_sound_radius`; ambient and decorative audio are intentionally not in this group.

The map includes a monster that sways in place, modelled and animated after `references/monster/monster.mp4`. It has a 12-meter vision cone and three states: relaxed; suspicious when it sees a player in the farthest third of its cone or hears one beyond five meters; and attacking when visual detection is nearer or audible movement is within five meters. World geometry blocks its vision. The states do not change its behavior yet; turn on `show_vision_cone` on the `Monster` node to see the cone tinted green, yellow, or red.

On top of that sway, `scripts/enemies/idle_flicker.gd` makes the head and upper body flick from side to side, 5 to 10 times per second at random. Its frequency, snap time, and amplitudes are exported on the `IdleFlicker` node under the monster's skeleton in `monster.tscn`.

Experimental: while a player is in the monster's vision cone, the monster freezes every 5 to 15 seconds at random and stares at them for 1 to 3 seconds, moving only its head to follow them. Losing sight of the player restarts the countdown. This is the `PlayerStare` node (`scripts/enemies/player_stare.gd`) next to `IdleFlicker`; turn off its `active` property or delete it to remove the behavior.

To change the monster, edit `body.py` (shape, colors, skin weights) or `idle.py` (poses measured from the video) in `characters/monster/source/`, then rebuild and bake it:

```bash
blender -b --python characters/monster/source/build_monster.py
```

## North Wing

The start corridor continues east into a loop of connected halls that re-enters the original level through its north exit doors:

1. `HallThreshold`: extension of the start corridor
2. `HallPillars`: wide hall broken up by columns and dead lamps
3. `HallCurve`: quarter-circle bend with no view of the far end
4. `HallDoors`: hotel-style corridor with wood wainscot and shut doors
5. `HallArches`: row of arches
6. `HallBaffles`: staggered partitions with blind corners and one low wall
7. `HallSunken`: ramps down into a taller trough and back up
8. `HallLobby`: vestibule behind the exit doors
9. `HallService`: dark, narrow bypass between the doors and baffles halls; crouch to pass under the duct

## Lower Wing

One door in `HallDoors` stands open. It leads into a bathroom with a hatch in the floor, and from there through areas modelled after the images in `references/`, in their numbered order:

| Area | Reference | What it is |
| --- | --- | --- |
| `LowerBathroom` | `bathroom/` | bathroom with a ladder going down a floor hatch |
| `LowerStairwell` | `bathroom/` | narrow wooden staircase |
| `LowerLadder` | `1.jpg` | tall hall; climb to the hole in the wall and crouch through |
| `LowerBedroom` | `2.jpg` | attic bedroom |
| `LowerStop` | `3.jpg` | dark room with a reversed stop sign |
| `LowerMural` | `4.jpg` | long corridor painted with hills and sky |
| `LowerClouds` | `5.jpg` | sitting room with cloud wallpaper |
| `LowerBalloons` | `6.jpg` | hallway of floating balloons |
| `LowerDip` | `7.jpg` | floor drops away behind a warning sign; a ramp also leads down |
| `LowerSky` | `8.jpg` | sky room; the stairs end at a black doorway into `HallLobby` |

The route can be walked in both directions.

## Editing Halls

Each hall is a separate glTF whose collision is generated on import from its `-colonly` mesh. To change one, edit `build_halls.py` (north wing) or `lower_wing.py` in `backrooms-vr/halls/source/`, run `build_halls.py` inside Blender, save the `NorthWing` scene as `halls.blend` (or edit that file directly), then bake and export:

```bash
blender -b backrooms-vr/halls/source/halls.blend --python backrooms-vr/halls/source/bake_halls.py
```

Use `-- --samples 128 --size 1024` for a quick preview, and `--only lower_dip lower_sky` to bake selected halls. Halls light their neighbours, so rebake those too after moving walls or lamps. If a hall's bounds change, copy its printed `ORIGIN` into the wing's scene.

### Real-Time Lamps (Experimental)

Two bulbs in `HallService`, near the monster, are Godot lights instead of baked ones, so they cast moving shadows. Turn off `enabled` on `ServiceRealtimeLamps` in `north_wing.tscn` to compare with the full bake. `relight_hall.py` bakes a hall without the direct light of chosen lamps:

```bash
blender -b backrooms-vr/halls/source/halls.blend --python backrooms-vr/halls/source/relight_hall.py -- hall_service hall_service_light.002 hall_service_light.003
```

Their bounced light stays baked, but dims with them. Rerun it after rebaking the hall.

### Faulty Lamps

`LevelLamps` in `main.tscn` makes 12 baked ceiling lamps flicker at random and leaves three areas almost dark, each with one lamp that sputters on now and then: `HallCurve`, `HallBaffles`, and the southern hall of the original level. Turn off `enabled` to compare with the full bake, or change `dark_level` to make the dark halls lighter. It only runs in the game, not in the editor.

The textures are not changed. Instead, `lamp_shares.py` bakes how much of each surface's light comes from the chosen lamps, which are listed at its top. Rerun it after changing that list or rebaking halls; it took about 45 minutes:

```bash
blender -b backrooms-vr/halls/source/halls.blend --python backrooms-vr/halls/source/lamp_shares.py
```

`FlickerLamp` (`scripts/world/flicker_lamp.gd`) decides when each lamp flickers. Any of them within `lamp_flicker_distance` of the monster also flickers while it stares at a player.

`hall_kit.py` holds the shared geometry builder and materials; `patterns.py` paints the wallpapers, murals and sky.

## Tests

The project includes a dependency-free GDScript test runner. Run it from the repository root:

```bash
godot --headless --path . --script res://tests/test_runner.gd
```

Add test files directly under `tests/` with names ending in `_test.gd`. Extend `res://tests/test_case.gd` and define zero-argument methods beginning with `test_`. The base test case provides `before_each` and `after_each` hooks plus assertions for booleans, equality, and null values.
