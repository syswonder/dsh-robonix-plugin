# GPU simulation on a Linux host

The CLI uses Python's standard library. The persistent worker requires an editable EmbodiedOSWorld checkout with Filament-enabled MuJoCo, Pillow, USD and the library assets. The default interpreter is `~/.venvs/embodiedosworld/bin/python`. Set `simPython` to another trusted absolute or home-relative interpreter path if needed. Preload assets as the remote user before starting. Startup allows 45 seconds.

Use a host with one available NVIDIA GPU, `nvidia-smi`, `vulkaninfo` (vulkan-tools) and `/usr/share/vulkan/icd.d/nvidia_icd.json`. Check GPU availability before starting. The worker restricts Vulkan to the NVIDIA driver and verifies the Vulkan device UUID matches the GPU selected through nvidia-smi. A missing GPU, driver or renderer fails startup. No software renderer is used.

```sh
echo '{}' | python3 remote/simulation.py sim.start
echo '{"x":1,"y":0}' | python3 remote/simulation.py sim.goal
echo '{}' | python3 remote/simulation.py sim.status
echo '{}' | python3 remote/simulation.py sim.stop
```

Each command reads one JSON object and emits one JSON object. Check `ok` and `error`. The default scene is the library. Both `auto` and `library` require the library to load. Set `scene` to `indoor` explicitly for the small test scene. A second start returns the existing session. Stop before changing scene or interpreter. The session survives SSH disconnects until stopped. Its Unix socket, lock and startup log live under `~/.local/state/robonix-dsh/`.

- `sim.frame` adds a base64 JPEG of the 1280 × 720 camera (Filament fast preset, JPEG quality 84, 4:2:0) to the current state.
- `sim.pause` freezes physics. `sim.resume` continues and `sim.reset` reloads the world unpaused.
- Coordinates are metres, yaw is radians and time is simulated seconds. Bounds are minimum x, minimum y, maximum x, maximum y. Each obstacle gives centre x, centre y, full width and full height.
- `sim.goal` replaces the route. A successful response accepts the destination. Monitor position to confirm arrival.

## Motion and limits

The library uses the actual TIAGo base velocity driver, head camera and library scene in EmbodiedOSWorld. It does not run episode events, scoring or ROS 2. The small indoor model sets planar and wheel joint velocities directly before MuJoCo integration. It approximates differential drive without motor torque control.

Both modes use simulator ground truth, a static 20 cm grid, four-neighbour breadth-first search and a heading controller capped at 0.4 m/s and 1 rad/s. The library map covers the lobby, café and adjacent hall using approximate axis-aligned collision boxes. Narrow passages, moving objects and contacts can block motion. There is no automatic recovery or guarantee of arrival. Rendering runs on demand in the physics loop and can slow simulated time.

Run `SIM_PYTHON=/absolute/path/to/.venv/bin/python python3 tests/test_simulation.py -v` for isolated CLI tests. The library test expects the environment inside the checkout.

## Stargazer lift route

[The scene](../examples/twilight/scene.json) starts TIAGo on an outdoor paved plaza facing the club entrance. Its automatic doors lead into a lobby with a working lift. The destination is the lounge on the second floor. The September sky and interior fixtures use the simulator's solar time and lamp controls.

Start a fresh worker with `{"scene":"custom","sceneSpec":...}`, replacing the ellipsis with the parsed scene object. A running session must be stopped before changing the scene. In the checkout, with SIM_PYTHON set to the EOW interpreter, run

```sh
python3 - <<'PY' | python3 remote/simulation.py sim.start
import json, os
from pathlib import Path
scene = json.loads(Path("examples/twilight/scene.json").read_text())
print(json.dumps(dict(scene="custom", preset="twilight", sceneSpec=scene, simPython=os.environ["SIM_PYTHON"])))
PY
```

Send each [route entry](../examples/twilight/route.json) as a separate `sim.goal`. Poll `sim.status` until within 5 cm of a navigation goal. For a lift request, wait for the requested `lift.floor`, `lift.moving == false` and `lift.door == "open"` together. Proceed promptly before the 10-second door timer expires. Verify `z` near 3.4 metres after exiting, then request `sim.frame`. Stop on a timeout or unexpected state. The controller submits a call directly to EOW's lift queue within 2.6 m of the shaft. The robot drives through physical doors and rides the moving car under MuJoCo physics. It does not manipulate buttons with an arm.

Custom input accepts inline `scene.v1` objects up to 32 KiB with a room or ground, optional `light`, and up to 64 approved built-in blocks. Only buildings accept options. The simulation validates the scene through EOW before loading. Light fields include `date`, local solar `time`, `lamps`, `sky`, `speed` and `exposure`. The outdoor planner covers x from −5 to 10 and y from −5 to 8 m. It supports the first named building elevator, refreshes floor obstacles on a new navigation goal and treats sliding doors as passages. Other layouts require route validation.

### Interactive viewing

Select Performance (960×540) or Quality (1280×720) before starting. The agent can set `fast: true` on `sim.start`. The fps label counts JPEG loads in the desktop pane, separately from physics steps. Two requests can share the same SSH connection. Pausing physics keeps the free camera available and reduces polling when idle.

- **Drive** uses WASD when the viewport has focus. Space brakes. Click the map to navigate.
- **Fly camera** starts from the current view. Drag to look, scroll to move along the view direction, use WASD to move horizontally and Q/E to descend or ascend. Hold Shift for speed. F frames the robot and Escape returns to driving mode. The map is hidden in this mode.
- **Place robot** expands the map. Set the heading in degrees before clicking a ground-floor position.
