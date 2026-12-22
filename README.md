![Robonix for DeepSeek Harness — from a task description to a running skill](assets/teaser.png)

<p align="center"><a href="#quick-start">Quick Start</a> · <a href="https://github.com/syswonder/dsh-robonix-plugin/releases">Downloads</a> · <a href="README.zh.md">Chinese guide</a></p>

## Robonix for DeepSeek Harness

Describe a behavior in chat. DeepSeek Harness can look up [Robonix](https://github.com/syswonder/robonix) contracts, create a package on your Linux host, run its tests and show the simulator beside the conversation. Your Mac needs no Rust build tree.

- **Develop in chat.** The bundled guide covers primitives, services, skills and their interfaces. Ask the agent to inspect a workspace before it changes anything.
- **Control the same workspace manually.** Pick a package or deployment, build it, start or stop it, and inspect its logs without leaving the conversation.
- **Test in a scene.** Load a street, a library or a custom scene. Adjust the lighting, switch cameras or click a destination on the map. MuJoCo runs the physics and Filament renders on the remote GPU.
- **Talk to a deployment.** Connect [Robonix Client](docs/client.md) for text and voice tasks. This connection is separate from the simulation preview.

## One package on two robots

In a single Mac conversation, TIAGo rode the lift to the upstairs lounge. We then switched to Go2 and ran the same package. The manifest, source, interface definitions and build artifacts had identical checksums before and after both trips.

| TIAGo · wheels | Go2 · legs |
| --- | --- |
| ![TIAGo in the desktop conversation](assets/tiago-desktop.png) | ![Go2 with the comparison table in the same conversation](assets/go2-desktop.png) |

The Mac screenshots pair the original conversation with each simulator reopened at the start. See the [recorded results](docs/reuse.txt) for both action sequences and final heights.

## How the agent uses Robonix

In **Stargazer**, TIAGo has to get from a plaza to an upstairs lounge. The agent writes a lift policy. The policy must wait when the lift is moving, even if the door sensor says it is open.

| Step | What happens on the host |
| --- | --- |
| Discover | `robonix_docs` reads the bundled guide. `robonix_project` lists packages and deployment manifests. |
| Implement | `robonix_lesson` creates a skill package with the CLI and supplies the [contract](examples/stargazer/capabilities/skill/stargazer/next_action.v1.toml), provider and tests. The agent writes the missing Python function. |
| Verify | `robonix_project` validates the [package manifest](examples/stargazer/package_manifest.yaml), builds the bindings and runs four tests. |
| Run | `robonix_sim` starts the [scene](examples/twilight/scene.json). The lesson launches a private Atlas, discovers the provider, initializes and activates it, then calls its MCP tool with live lift readings. |
| Observe | The [simulation adapter](examples/stargazer/scripts/run_preview.py) applies each returned action to the simulator using [scene waypoints](examples/stargazer/scripts/waypoints.json). The panel shows camera, pose and recent operations. |

The skill decides **what action to take**. The adapter handles movement and lift commands. For robot deployments, `robonix_runtime` manages an existing deployment manifest. The [ROS 2 library example](docs/bridge.md) covers the separate connection to Robonix primitives and services.

## Quick Start

### 1. Install on macOS

Download `dsh-robonix-plugin-0.1.1.tgz` from [Releases](https://github.com/syswonder/dsh-robonix-plugin/releases). Keep the archive in a permanent folder. In that folder, run the bundled CLI for DeepSeek Harness Desktop 0.3.0-rc.4.

```sh
DSH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
"$DSH" plugin --profile desktop add "$PWD/dsh-robonix-plugin-0.1.1.tgz"
```

Restart the app and select **Robonix** in the left sidebar. The simulator opens beside your conversation.

### 2. Connect a development host

On Linux, prepare [Robonix and its CLI](docs/runtime.md) and the [GPU simulation environment](docs/simulation.md). Install the [Atlas and MCP dependencies](docs/atlas.md). Check that `rbnx version` works and create an empty project directory with `mkdir -p ~/Code/stargazer-demo`.

In the third tab of the Robonix panel, enter your SSH alias, remote project directory, CLI path, Robonix home and simulation Python interpreter. Use key authentication and a verified host key. Save the connection. Enable agent writes only for a trusted workspace. Build scripts run as your SSH user.

### 3. Build Stargazer from scratch

Open a new conversation and send this prompt.

> Use only the Robonix plugin. Read the scene tutorial with robonix_docs. Create the Stargazer scaffold with robonix_lesson and write the missing decision function. Have TIAGo enter the club from the street and take the lift to the second-floor lounge. Validate, build and test skills/stargazer with robonix_project. Start twilight at 18:26 with the lights on, run lesson.run and report the actions and final height.

The scaffold supplies the interface, provider, tests and route driver. The agent writes `next_action(stage, floor, moving, door)` in `skills/stargazer/stargazer/logic.py`. The function decides when to call, enter and leave the lift. The driver supplies the waypoints and reads the simulated lift sensors.

![Mac desktop showing the decision trace with the street scene reset to its starting position](assets/tiago-desktop.png)

*DeepSeek Harness on macOS after the run. The scene has been reset to the starting position.*

### 4. Check the result

On our Mac run, four tests passed. TIAGo finished at **3.402 m** above the ground after the following decisions.

```text
approach → call → enter → ride → exit → done
```

Reset the scene to repeat `lesson.run`. Use a fresh directory to regenerate the skill. To test registration and decision logic without a GPU, follow the [seven-case MCP check](docs/atlas.md).

### 5. Run the same package on Go2

Continue in the same chat.

> Keep the built Stargazer package, policy, manifest and waypoints unchanged. Stop our TIAGo simulation. Call robonix_sim with action="sim.start", scene="twilight", robot="go2", time="18:26" and lamps=true. Check the robot and initial height with sim.status. Run lesson.run without rebuilding. Compare the trace, final location and change in height with TIAGo.

If the app still reports TIAGo after upgrading, quit and reopen DeepSeek Harness to reload the tool definitions. Check the robot before starting the skill.

![Go2 at the starting point beside the comparison report](assets/go2-desktop.png)

[Recorded run](docs/reuse.txt) · TIAGo finished at 3.402 m and Go2 at 3.720 m. Both reached the upstairs lounge with the same six decisions.

The skill sees the same lift state on both runs. The simulator translates velocity commands into wheel motion or a walking gait. Compare the **change in height** because Go2 starts with its body about 31 cm above ground. The [reuse test](tests/reuse.py) checks the source fingerprint, decisions, floor, lounge position and 3.4 m ascent on one Linux host.

From the plugin checkout on the host, point the test at the project created in step 3. Use the same Robonix environment and stop your preview first.

```sh
export SIM_PYTHON=/path/to/simulator/.venv/bin/python
export RBNX="$(command -v rbnx)"
python3 tests/reuse.py /path/to/project
```

## Create and control a scene

The panel follows the desktop language. Existing conversations keep their original text. In a new English desktop session, try this request.

> Use robonix_scene to list my scenes. Save a new room called evening with a potted plant, lights on and a start time of 18:26. Leave existing scenes unchanged.

Open **Scene library** to review the [scene JSON](knowledge/developer.md), run it or delete a saved scene. Save edits under a fresh name. The agent can list, read and save scenes.

- Click or drag on the map to set a goal. Focus the viewport and use WASD to drive and Space to stop.
- In Fly mode, drag to look around, use WASD to move and Q/E to descend or ascend.
- Choose Place robot, set the heading in degrees and click the ground-floor map. The equivalent tool call uses `sim.place` with x and y in metres and yaw in radians. Reset returns to the starting pose.

## Development

Run `npm run build` after editing `ui/`, then `npm test`. Set `SIM_PYTHON` to include GPU tests. Run `npm pack` to create the installable archive.

[MulanPSL-2.0](LICENSE) · [Robonix artwork](https://github.com/syswonder/robonix/tree/dev/docs/static/img) · DeepSeek Harness icon from the macOS app. Product marks belong to their respective owners.
