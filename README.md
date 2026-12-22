<p align="center"><img src="assets/dsh.png" height="64" alt="DeepSeek Harness" align="middle"> &nbsp; × &nbsp; <img src="assets/wordmark.svg" height="48" alt="Robonix" align="middle"></p>
<h1 align="center">Robonix for DeepSeek Harness</h1>
<p align="center"><a href="#quick-start">Quick Start</a> · <a href="https://github.com/syswonder/dsh-robonix-plugin/releases">Downloads</a> · <a href="README.zh.md">Chinese guide</a></p>

Build a [Robonix](https://github.com/syswonder/robonix) skill in chat and watch the robot try it in the same window. The Mac runs DeepSeek Harness. A Linux host builds the package and renders the scene on its GPU.

![DeepSeek Harness on macOS with the completed skill and the simulator reset to the club entrance](assets/teaser.png)

## Quick Start

### 1. Install on macOS

Download `dsh-robonix-plugin-0.1.0.tgz` from [Releases](https://github.com/syswonder/dsh-robonix-plugin/releases). Keep the archive in a permanent folder. In that folder, run the bundled CLI for DeepSeek Harness Desktop 0.3.0-rc.4.

```sh
DSH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
"$DSH" plugin --profile desktop add "$PWD/dsh-robonix-plugin-0.1.0.tgz"
```

Restart the app and select **Robonix** in the left sidebar. The simulator opens beside your conversation.

### 2. Connect a development host

On Linux, prepare [Robonix and its CLI](docs/runtime.md) and the [EmbodiedOSWorld GPU environment](docs/simulation.md). Check that `rbnx version` works and create an empty project directory with `mkdir -p ~/Code/stargazer-demo`.

In the third tab of the Robonix panel, enter your SSH alias, remote project directory, CLI path, Robonix home and simulation Python interpreter. Use key authentication and a verified host key. Save the connection. Enable agent writes only for a trusted workspace. Build scripts run as your SSH user.

### 3. Build Stargazer from scratch

Open a new conversation and send this prompt.

> Use only the Robonix plugin. Read the scene tutorial with robonix_docs. Create the Stargazer scaffold with robonix_lesson and write the missing decision function. Have TIAGo enter the club from the street and take the lift to the second-floor lounge. Build and test skills/stargazer with robonix_project. Start twilight at 18:26 with the lights on, run lesson.run and report the actions and final height.

The scaffold supplies the interface, provider, tests and route driver. The agent writes `next_action(stage, floor, moving, door)` in `skills/stargazer/stargazer/logic.py`. The function decides when to call, enter and leave the lift. The driver supplies the waypoints and reads the simulated lift sensors.

![The first waypoint selected in the running simulation](assets/stage.png)

### 4. Check the result

On our Mac run, four tests passed. TIAGo finished at **3.402 m** above the ground after the following decisions.

```text
approach → call → enter → ride → exit → done
```

![DSH test report and the second-floor map at arrival](assets/arrival.png)

Reset the scene to repeat `lesson.run`. Use a fresh directory to regenerate the skill. The preview calls the built handler directly. It does not register with Atlas. See the [ROS 2 bridge](docs/bridge.md) for the separate library example.

## Developer tools

| Tool | Use |
| --- | --- |
| `robonix_docs` | Look up interfaces, coding conventions and runtime behavior. |
| `robonix_project` | Inspect revisions, create packages, generate interfaces, build and test. |
| `robonix_runtime` | Build a deployment, start or stop it and inspect logs. |
| `robonix_sim` | Load a scene, inspect the robot, set goals or reset the world. |
| `robonix_lesson` | Create the Stargazer package, check decisions and run the preview. |

Use the camera and map for manual control. [Text and voice tasks](docs/client.md) require a separate Robonix Client connection to a deployment.

## Development

Run `npm run build` after editing `ui/`, then `npm test`. Set `SIM_PYTHON` to include GPU tests. Run `npm pack` to create the installable archive.

[MulanPSL-2.0](LICENSE) · [Robonix artwork](https://github.com/syswonder/robonix/tree/dev/docs/static/img) · DeepSeek Harness icon from the macOS app. Product marks belong to their respective owners.
