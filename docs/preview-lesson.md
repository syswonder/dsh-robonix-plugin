> Archived workflow. The dedicated lesson tool has been removed. Use the [current quick start](quickstart.md).

# Legacy preview lesson

This example uses a separate Atlas and a preview adapter. It does not run the deployment used in the [development workflow](quickstart.md).

## How the agent uses Robonix

In **Stargazer**, TIAGo has to get from a plaza to an upstairs lounge. The agent writes a lift policy. The policy must wait when the lift is moving, even if the door sensor says it is open.

| Step | What happens on the host |
| --- | --- |
| Discover | `robonix_docs` reads the bundled guide. `robonix_project` lists packages and deployment manifests. |
| Implement | `robonix_lesson` creates a skill package with the CLI and supplies the [contract](../examples/stargazer/capabilities/skill/stargazer/next_action.v1.toml), provider and tests. The agent writes the missing Python function. |
| Verify | `robonix_project` validates the [package manifest](../examples/stargazer/package_manifest.yaml), builds the bindings and runs four tests. |
| Run | `robonix_sim` starts the [scene](../examples/twilight/scene.json). The lesson launches a private Atlas, discovers the provider, initializes and activates it, then calls its MCP tool with live lift readings. |
| Observe | The [simulation adapter](../examples/stargazer/scripts/run_preview.py) applies each returned action to the simulator using [scene waypoints](../examples/stargazer/scripts/waypoints.json). The panel shows camera, pose and recent operations. |

The skill decides **what action to take**. The adapter handles movement and lift commands. For robot deployments, `robonix_runtime` manages an existing deployment manifest. The [ROS 2 library example](bridge.md) covers the separate connection to Robonix primitives and services.

### 1. Build Stargazer from scratch

Open a new conversation and send this prompt.

> Use only the Robonix plugin. Read the scene tutorial with robonix_docs. Create the Stargazer scaffold with robonix_lesson and write the missing decision function. Have TIAGo enter the club from the street and take the lift to the second-floor lounge. Validate, build and test skills/stargazer with robonix_project. Start twilight at 18:26 with the lights on, run lesson.run and report the actions and final height.

The scaffold supplies the interface, provider, tests and route driver. The agent writes `next_action(stage, floor, moving, door)` in `skills/stargazer/stargazer/logic.py`. The function decides when to call, enter and leave the lift. The driver supplies the waypoints and reads the simulated lift sensors.

![Mac desktop showing the decision trace with the street scene reset to its starting position](https://github.com/syswonder/dsh-robonix-plugin/releases/download/v0.1.1/tiago-desktop.png)

*DeepSeek Harness on macOS after the run. The scene has been reset to the starting position.*

### 2. Check the result

On our Mac run, four tests passed. TIAGo finished at **3.402 m** above the ground after the following decisions.

```text
approach → call → enter → ride → exit → done
```

Reset the scene to repeat `lesson.run`. Use a fresh directory to regenerate the skill. To test registration and decision logic without a GPU, follow the [seven-case MCP check](atlas.md).

### 3. Run the same package on Go2

Continue in the same chat.

> Keep the built Stargazer package, policy, manifest and waypoints unchanged. Stop our TIAGo simulation. Call robonix_sim with action="sim.start", scene="twilight", robot="go2", time="18:26" and lamps=true. Check the robot and initial height with sim.status. Run lesson.run without rebuilding. Compare the trace, final location and change in height with TIAGo.

If the app still reports TIAGo after upgrading, quit and reopen DeepSeek Harness to reload the tool definitions. Check the robot before starting the skill.

![Go2 at the starting point beside the comparison report](https://github.com/syswonder/dsh-robonix-plugin/releases/download/v0.1.1/go2-desktop.png)

[Recorded run](reuse.txt) · TIAGo finished at 3.402 m and Go2 at 3.720 m. Both reached the upstairs lounge with the same six decisions.

The skill sees the same lift state on both runs. The simulator translates velocity commands into wheel motion or a walking gait. Compare the **change in height** because Go2 starts with its body about 31 cm above ground. The [reuse test](../tests/reuse.py) checks the source fingerprint, decisions, floor, lounge position and 3.4 m ascent on one Linux host.

From the plugin checkout on the host, point the test at the project created in step 3. Use the same Robonix environment and stop your preview first.

```sh
export SIM_PYTHON=/path/to/simulator/.venv/bin/python
export RBNX="$(command -v rbnx)"
python3 tests/reuse.py /path/to/project
```
