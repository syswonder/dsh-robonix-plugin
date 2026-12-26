# Robonix Developer Environment & Universal AI Agent Toolchain (`dsh-robonix-plugin`)

[中文说明](./README.zh.md) · [Multi-Agent Setup Guide (Codex / Claude Code / Antigravity / Qoder / Trae)](./docs/agents.md) · [Tutorial](./docs/quickstart.md)

Official IDE-grade development environment for **Robonix 1.2** in **DeepSeek Harness (DSH)**, plus a zero-dependency **MCP server (`robonix-mcp`)** and **Agent Skill (`robonix-dev`)** that connect **Codex, Claude Code, Antigravity, Qoder, Trae, and Cursor** to both **real physical robots** and **simulators**.

---

## Why This Exists

Developing robotics software shouldn't require juggling 6 terminals, manually typing `rbnx` paths over SSH, or being locked into a single simulator.

With `dsh-robonix-plugin` v0.2:
- **Real Robots + Simulators, One Workflow**: Connect via **Local**, **WSL2**, or **SSH** to a physical robot (Jetson Orin, industrial PC, x86 onboard computer) or a dev workstation, and point directly at any live **Atlas** (`localhost:50051` or `<robot-ip>:50051`).
- **Zero-Friction Onboarding**: One-click **Auto-detect** (`env.probe`) discovers `rbnx`, `~/.robonix/config.yaml`, ROS 2 distros, git checkouts, and Atlas reachability. Save multiple **Target Profiles** (e.g., `Lab Robot`, `Work PC Sim`, `Local Dev`) and switch in one click.
- **Hot-Attach Skills to a Live Robot**: Scaffold (`rbnx package-new`), `validate`, `codegen`, `build`, `test` (`unittest` + `pytest`), and `start` a single skill or service directly against a running robot's Atlas (`ROBONIX_ATLAS`) without rebooting the robot.
- **Live Atlas & Scribe Debugger**: Inspect active/failed providers (`rbnx inspect`), Pilot-visible MCP tools (`rbnx tools`), capability contracts (`rbnx contracts`), live `CAPABILITY.md` (`rbnx describe`), active channels (`rbnx channels`), structured Scribe logs (`rbnx logs --list-tags` / `-t` / `-l`), and host health (`rbnx doctor --json`).
- **Works with Your Daily AI Coding Agent**: The exact same engine powers the **DSH Desktop visual IDE panel** AND a standard stdio **MCP server (`robonix-mcp`)** + **one-command installer (`robonix-agent`)** for **Codex, Claude Code, Antigravity, Qoder, Trae, and Cursor**.

---

## Quick Start 1 — DeepSeek Harness Desktop (Official IDE Plugin)

Requires **Node.js 22+** and **DeepSeek Harness Desktop `0.3.0-rc.4+`** (`0.3.0-rc.5` verified).

```sh
git clone https://github.com/syswonder/dsh-robonix-plugin.git
cd dsh-robonix-plugin
node bin/robonix-agent.js setup dsh
```

Restart DeepSeek Harness Desktop and open **Robonix** from the sidebar or right-pane **+** menu:

| Tab | What You Do |
| --- | --- |
| **Develop** | Browse grouped `skills/`, `services/`, `primitives/` packages; run `Validate` / `Codegen` / `Build` / `Test` / `Start` (hot-attached to `ROBONIX_ATLAS`) / `Stop` / `Logs`; build & boot `robonix_manifest.yaml`; scaffold new packages. |
| **Robot** | Connect to any physical robot or simulator Atlas (`<robot-ip>:50051`). Inspect **Providers** (`ACTIVE`/`ERROR` + `Describe`), **MCP Tools** & **Channels**, **Contracts**, filtered **Scribe Logs**, and send tasks via **`rbnx ask`** or **Robonix Client**. |
| **Sim** | Optional MuJoCo / EmbodiedOSWorld interactive camera viewport, 2D goal map, WASD / Fly / Place controls, and Scene Library. |
| **Target** | Switch saved **Target Profiles**, choose Local / SSH / WSL2, click **Auto-detect** (`env.probe`), set your live **Atlas endpoint**, and toggle **Allow agent writes**. |

---

## Quick Start 2 — Codex, Claude Code, Antigravity, Qoder, Trae, Cursor

Configure your daily AI coding agent in **one command** with `robonix-agent`:

```sh
# 1. Clone once
git clone https://github.com/syswonder/dsh-robonix-plugin.git
cd dsh-robonix-plugin

# 2. Configure any agent (real robot over SSH, or omit --host for local Linux)
node bin/robonix-agent.js setup claude      --mode ssh --host <robot-or-dev-host> --project ~/robonix --atlas <robot-ip>:50051
node bin/robonix-agent.js setup codex       --mode ssh --host <robot-or-dev-host> --project ~/robonix --atlas <robot-ip>:50051
node bin/robonix-agent.js setup antigravity --mode ssh --host <robot-or-dev-host> --project ~/robonix --atlas <robot-ip>:50051
node bin/robonix-agent.js setup qoder       --mode ssh --host <robot-or-dev-host> --project ~/robonix --atlas <robot-ip>:50051
node bin/robonix-agent.js setup trae        --mode ssh --host <robot-or-dev-host> --project ~/robonix --atlas <robot-ip>:50051
node bin/robonix-agent.js setup cursor      --mode ssh --host <robot-or-dev-host> --project ~/robonix --atlas <robot-ip>:50051

# Or configure all supported agents at once (add --dry-run to preview first):
node bin/robonix-agent.js setup all --mode local --project ~/robonix --dry-run
```

Want to paste the config manually? Run `node bin/robonix-agent.js print <claude|codex|antigravity|qoder|trae|cursor>`. See **[docs/agents.md](./docs/agents.md)** for full details and safety flags.

---

## MCP & Agent Tools Reference

All 9 tools are exposed identically in **DSH** and over **MCP (`robonix-mcp`)**:

| Tool | Purpose | Default Access |
| --- | --- | --- |
| `robonix_robot` | `robot.doctor`, `robot.inspect`, `robot.caps`, `robot.tools`, `robot.contracts`, `robot.describe`, `robot.channels`, `robot.logs`, `robot.ask` | Read-only (`robot.ask` write-gated) |
| `robonix_project` | `project.list`, `project.new`, `project.validate`, `project.codegen`, `project.build`, `project.test` (`unittest`/`pytest`), `project.start` (supports `atlas`), `project.stop`, `project.status`, `project.logs` | Read/validate open; builds & runs write-gated |
| `robonix_runtime` | `connect`, `env.probe`, `runtime.build`, `runtime.start`, `runtime.stop`, `runtime.status`, `runtime.logs` | Read/probe open; boot/build write-gated |
| `robonix_client` | `client.system` read-only Atlas health via Robonix Client | Read-only |
| `robonix_sim` | Optional interactive simulation controls (`sim.catalog`, `sim.status`, `sim.start`, `sim.goal`, `sim.place`, `sim.pause`, `sim.resume`, `sim.reset`, `sim.stop`) | Status/catalog open; mutations write-gated |
| `robonix_scene` | Reusable `scene.v1` library (`scene.list`, `scene.read`, `scene.save`) | Read open; save write-gated |
| `robonix_dev` | Isolated trusted template workspaces (`dev.*`) | Read open; edits/runs write-gated |
| `robonix_docs` | Offline Robonix 1.2 architecture, contract, SDK, deployment, and debugging knowledge | Read-only |
| `robonix_contribute` | Guided upstream contribution checklist & PR drafting for `syswonder/robonix` & `robonix-client` | Read-only |

---

## Safety Model

- **Read-only by default**: Diagnostics (`env.probe`, `robot.doctor`, `robot.inspect`, `robot.tools`, `robot.contracts`, `robot.describe`, `robot.channels`, `robot.logs`, `project.list`, `project.validate`, `client.system`) work safely out of the box on physical robots and dev hosts.
- **Explicit write gate**: Builds, package/stack launches, edits, and `robot.ask` require enabling **Allow agent writes** (in the DSH Target tab, or `ROBONIX_AGENT_WRITE=1` / `--write` for MCP).
- **Zero shell interpolation**: Every remote call sends constant Python worker code and base64-encoded JSON over stdin — never interpolated shell strings.

## Development & Verification

```sh
npm test
```

Runs the desktop bundle build (`scripts/build.mjs`), all Node.js unit & MCP protocol tests (`tests/*.test.js`), and all Python worker tests (`tests/test_*.py`).

## License

MulanPSL-2.0.
