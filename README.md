<p align="center"><img src="assets/wordmark.svg" width="208" alt="Robonix"></p>

# Robonix for DeepSeek Harness

Work with [Robonix](https://github.com/syswonder/robonix) from a DeepSeek Harness conversation. Ask the agent to inspect a project, build a package or run a simulation. Keep the camera and controls open beside the chat. The Linux host handles compilation and rendering.

[Install](#quick-start) · [Simulation](docs/simulation.md) · [Deployment](docs/runtime.md) · [Voice and tasks](docs/client.md) · [License](LICENSE)

## Quick start

Use DeepSeek Harness Desktop **0.3.0-rc.4** on macOS. Download the plugin archive from [Releases](https://github.com/syswonder/dsh-robonix-plugin/releases) or run `npm pack` in a source checkout. Save the archive in a permanent location. From that directory run

```sh
"/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh" \
  plugin --profile desktop add "$PWD/dsh-robonix-plugin-0.1.0.tgz"
```

1. Restart the app. Choose **Robonix** in the left sidebar or open **+ → Robonix** in the right pane.
2. Under **设置**, choose a trusted SSH alias with key authentication and a verified host key. Enter an existing remote project directory and the path to the remote `rbnx` executable. Select **保存并连接**.
3. Ask DSH to “Use robonix_project to list deployments and packages.” The same inventory is available under **管理**. Agent writes are off by default. Enable them only for trusted projects. Build and test scripts run as the SSH user.
4. For the library scene set the simulation interpreter to the Python environment of your [EmbodiedOSWorld](https://github.com/enkerewpo/EmbodiedOSWorld) checkout. See [GPU prerequisites](docs/simulation.md) before starting.

## Tools

| DSH tool | Manual controls | Operations |
| --- | --- | --- |
| `robonix_project` | 管理 · 功能包 | Inspect the Git revision, discover packages, scaffold a primitive, service or skill, validate, generate interfaces, build, test and manage a package process |
| `robonix_runtime` | 管理 · 机器人部署 | Build a deployment manifest, start or stop the managed process and inspect logs |
| `robonix_sim` | 仿真 | Start a scene, inspect pose, set a goal in metres, pause, resume, reset and stop |

Try the [temperature conversion service](examples/temperature) and [Atlas-only deployment](examples/atlas) in a remote clone of this repository. For the service, select package-scoped code generation in settings. The plugin operates on files already on the host. It does not synchronize local edits.

The simulator uses MuJoCo physics and Filament on Vulkan. Map clicks drive the simulator's own controller. A separate [Robonix Client](docs/client.md) connection submits text and voice tasks to a configured deployment. Starting the demo does not connect that deployment to the simulated robot.

## Development

Run `npm run build` to regenerate the desktop client from `ui/`. Run `npm test` for the Node and Python tests. GPU tests require `SIM_PYTHON`.

Licensed under [MulanPSL-2.0](LICENSE). Robonix artwork comes from the [upstream project](https://github.com/syswonder/robonix/tree/dev/docs/static/img).
