# dsh-robonix-plugin

A DeepSeek Harness plugin for developing [Robonix](https://github.com/syswonder/robonix) projects. Ask DSH to inspect a contract, create a package or diagnose a failed deployment. Keep the simulator, manual controls and logs open beside the conversation.

[Quick Start](#quick-start) · [Host setup](docs/quickstart.md) · [Roadmap](#roadmap) · [Chinese guide](README.zh.md)

![DeepSeek Harness and the Robonix development panel](https://github.com/syswonder/dsh-robonix-plugin/releases/download/v0.1.1/teaser.png)

## What you can do today

| Work on | What DSH can do | What you can check |
| --- | --- | --- |
| Primitives | Scaffold a device interface and generate bindings | Inspect [sensor and motion contracts](kit/primitive/capabilities) |
| Services | Create, build and test a package against a contract | Compare [navigation and map providers](kit/navigation/provider.py) with the requested interface |
| Skills | Write an MCP provider, job and tests in an isolated project directory | Run one build on two simulated robots and compare results |
| Deployments | Inspect Git state, packages, manifests and logs, start or stop a managed process | Inspect the selected host and [deployment](docs/runtime.md) before making changes |
| Client and simulation | Inspect the [Client](docs/client.md) system and manage saved scenes | Use voice or text through the Client, fly the camera or drive manually in the preview |

## Quick Start

Use the **main branch** for the development tools. The published archive contains the earlier preview workflow. [Install from source and choose a development environment](docs/quickstart.md). In **Robonix → Settings**, select **Local** for the DSH server itself, **WSL2** for a Linux distribution on Windows, or **SSH** for a remote machine. Open **Manage → Project** to inspect your checkout. Enable **Allow agent writes** only for trusted work.

Start with the configured project.

> Inspect this project with robonix_project. List its packages, contracts and deployment manifests. Explain which services depend on which primitives. Do not build or start anything.

For the optional one-way guide, use a checkout of this repository as the project. The [template](kit/workspace.json) and its Python scripts live in that checkout. The installed plugin contains no example packages. See [workspace templates](docs/workspaces.md) to bring your own.

> Use robonix_dev to create first_guide from template kit. Read GUIDE.md with dev.read and inspect the targets. Write a Python skill that takes a visitor from the street to the upstairs lounge. Test that it never boards a moving lift. Build it, run TIAGo and report the measured final position and Executor plan ID.

Open **Manage → Workspaces**, select your workspace and inspect **Workspace files**. Select the Go2 target and click **Run** to check reuse. Turn off agent writes when finished. Only the desktop conversation needs a model. The test deployment uses a local offline configuration.

## Example workflow

| In the conversation | On the Linux host |
| --- | --- |
| Read the [contract guide](kit/GUIDE.md) | Discover the navigation, pose and lift APIs and the scene coordinates. |
| Create a workspace | Install a [two-floor scene](kit/scene.json), two Soma descriptions and a skill interface. No solution code is supplied. |
| Write and test | DSH writes the provider, order policy, job and tests. The plugin generates bindings, builds three Robonix packages and runs Python tests. |
| Run and compare | Boot [TIAGo](kit/robonix_manifest.yaml) or [Go2](kit/robonix_manifest.go2.yaml). Compare the skill digest, Executor result and independently sampled movement. |

The Executor calls the skill over MCP. The skill discovers [navigation and lift services](kit/navigation/provider.py) through Atlas. Services drive [sensor, velocity and elevator primitives](kit/primitive/provider.py) over gRPC. The lightweight controller follows clear waypoints and maps scans using simulator poses. It does not implement SLAM or global replanning. [ROS 2 integration](docs/bridge.md) is separate.

## Campus supply run

Six orders compete for seven units of carrying capacity. The robot must choose a load, visit two rooms upstairs and return to pickup. In a fresh workspace on a prepared Linux host, DSH wrote the [packing policy](docs/dispatch/skill/policy.py), [MCP provider](docs/dispatch/skill/provider.py), [job](docs/dispatch/job.json) and [22 tests](docs/dispatch/skill/test_skill.py) from a macOS desktop conversation with code review and feedback.

TIAGo initially stopped near a planter. We moved the second stop from x = 3.0 m to 3.5 m and kept obstacle checks enabled. DSH rebuilt once and ran both manifests with the same skill. Both runs selected three orders with total priority 18, deferred three and returned to pickup. Handoffs remain pending. The simulation checks arrival without sensing loading or receipt.

| Robot | Executor time | Sampled route | Result |
| --- | ---: | --- | --- |
| TIAGo | 76.37 s | [384 samples](docs/dispatch/tiago.trace.json) | [Passed](docs/dispatch/tiago.json) |
| Go2 | 86.54 s | [435 samples](docs/dispatch/go2.trace.json) | [Passed](docs/dispatch/go2.json) |

Check the saved runs locally with Python. The [verifier](docs/dispatch/check.py) compares skill digests, tries all 64 order subsets and checks the lift crossings and stops against the recorded positions.

```sh
python3 -B -m unittest discover -s docs/dispatch/skill
python3 -B docs/dispatch/check.py
```

## Desktop preview

| TIAGo | Go2 |
| --- | --- |
| ![TIAGo in the desktop conversation](https://github.com/syswonder/dsh-robonix-plugin/releases/download/v0.1.1/tiago-desktop.png) | ![Go2 in the desktop conversation](https://github.com/syswonder/dsh-robonix-plugin/releases/download/v0.1.1/go2-desktop.png) |

These screenshots show the [earlier preview lesson](docs/preview-lesson.md) with the scene reset. **Simulation** gives you interactive camera and driving controls. **Manage** lists the configured project’s packages and deployments. Open **Workspaces** only when working with an isolated project template.

## Create and control a scene

The panel follows the desktop language. Existing conversations keep their original text. In a new English desktop session, try this request.

> Use robonix_scene to list my scenes. Save a new room called evening with a potted plant, lights on and a start time of 18:26. Leave existing scenes unchanged.

Select a robot discovered on your host. Open **Scene library** to review the [scene JSON](knowledge/simulation.md), run it or delete a saved scene. Save edits under a fresh name. The agent can list, read and save scenes.

- Click or drag on the map to set a goal. Focus the viewport and use WASD to drive and Space to stop.
- In Fly mode, drag to look around, use WASD to move and Q/E to descend or ascend.
- Choose Place robot, set the heading in degrees and click the ground-floor map. The equivalent tool call uses `sim.place` with x and y in metres and yaw in radians. Reset returns to the starting pose.

## Work on Robonix or robonix-client

Open the source checkout in DSH. The plugin supplies [coding and contribution guidance](knowledge/contributing.md) through `robonix_contribute`. DSH uses its workspace tools to edit, build and debug. Try this request with a reproducible issue attached.

> Use robonix_contribute for robonix-client. Read this checkout’s contribution rules. Reproduce the reconnect failure, add a failing test, fix it and rerun the relevant checks. Show the diff and prepare a pull request draft. Stop before publishing.

Use `plan` for repository conventions, `validate` for build and test commands and `pr` for a draft and missing evidence. The tool never executes commands or publishes changes. Verify the current upstream base and review the changes before asking DSH to submit anything.

## Roadmap

- Compare source builds of the runtime and client with installed versions directly in the panel.
- Debug with a physical robot. Compare Soma descriptions and Atlas contracts, then trace a request through Executor, services and hardware primitives. Start with read-only diagnostics and require explicit operator control for motion.

## Development

Run `npm run build` after editing `ui/`, then `npm test`. Set `SIM_PYTHON` to include GPU tests. Run `npm pack` to create the installable archive.

[MulanPSL-2.0](LICENSE) · [Robonix artwork](https://github.com/syswonder/robonix/tree/dev/docs/static/img) · DeepSeek Harness icon from the macOS app. Product marks belong to their respective owners.
