# Robonix Plugin for DeepSeek Harness (`syswonder/dsh-robonix-plugin`)

[中文说明](./README.zh.md) · [Tutorial](./docs/quickstart.md)

Robonix development workbench plugin for **DeepSeek Harness Desktop (DSH)** — supporting **real physical robots**, live **Atlas / Scribe** debugging, package development, and built-in **MuJoCo + Google Filament GPU real-time simulation** powered by [EmbodiedOSWorld](https://github.com/enkerewpo/EmbodiedOSWorld) with open asset/environment specs and ready-to-use primitives & services (navigation, mapping, segmentation, planning).

> Using **Codex, Claude Code, Antigravity, Qoder, Trae, or Cursor** instead? Use our dedicated MCP & Agent Skills repository **[`syswonder/robonix-agent-kit`](https://github.com/syswonder/robonix-agent-kit)** (it shares `~/.config/robonix-dsh/connection.json` seamlessly with DSH).

---

## Highlights (v0.2.0)

- **Real Robots + Simulators, One Workbench**: Connect via **Local**, **WSL2**, or **SSH** to a physical robot (Jetson Orin, industrial PC, onboard computer) or dev workstation, and point directly at any live **Atlas** (`localhost:50051` or `<robot-ip>:50051`).
- **Zero-Friction Setup & Saved Profiles**: One-click **Auto-detect** (`env.probe`) finds `rbnx`, `~/.robonix/config.yaml`, ROS 2 distros, checkouts, and Atlas reachability. Save multiple **Target Profiles** (e.g., `Lab Robot`, `Work PC Sim`, `Local Dev`) and switch in one click.
- **Hot-Attach Skills to a Live Robot**: Grouped `skills/` / `services/` / `primitives/` package workbench with `Validate`, `Codegen`, `Build`, `Test` (`unittest` + `pytest`), and `Start` targeting `ROBONIX_ATLAS` so new skills register directly onto a running robot without rebooting it.
- **Live Atlas & Scribe Debugger**: Inspect active/failed providers (`rbnx inspect`), live `CAPABILITY.md` (`rbnx describe`), Pilot-visible MCP tools (`rbnx tools`), contracts (`rbnx contracts`), active channels (`rbnx channels`), filtered Scribe logs (`rbnx logs`), and host health (`rbnx doctor --json`).

---

## Install into DeepSeek Harness (CLI & Desktop)

Requires **Node.js 22+** and **DeepSeek Harness (`dsh` CLI or Desktop `0.3.0-rc.4+`)**.

```sh
git clone https://github.com/syswonder/dsh-robonix-plugin.git
cd dsh-robonix-plugin
npm run build
dest=$(mktemp -d "$HOME/robonix-plugin-XXXXXXXX")
archive=$(npm pack --silent --pack-destination "$dest")

# Standard dsh CLI (registers all 6 Robonix agent tools in terminal dsh)
dsh plugin add "$dest/$archive"

# DeepSeek Harness Desktop (adds the visual sidebar workbench + agent tools)
dsh plugin --profile desktop add "$dest/$archive"
# Or with the bundled macOS app binary:
# "/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh" plugin --profile desktop add "$dest/$archive"
```

Restart DeepSeek Harness Desktop and open **Robonix** from the sidebar or right-pane **+** menu:

| Tab | What You Do |
| --- | --- |
| **Develop** | Grouped `skills/` / `services/` / `primitives/` workbench (`Validate` / `Codegen` / `Build` / `Test` / `Start` hot-attached to `ROBONIX_ATLAS` / `Stop` / `Logs`), stack deployment (`rbnx boot`), and new package scaffolding. |
| **Robot** | Live Atlas inspector (`<robot-ip>:50051`): **Providers** (`ACTIVE`/`ERROR` + `Describe`), **Tools & Channels**, **Contracts**, **Scribe Logs**, and **Task** (`rbnx ask` + Robonix Client). |
| **Sim** | Optional interactive MuJoCo / EmbodiedOSWorld viewport, 2D goal map, WASD / Fly / Place controls, and Scene Library. |
| **Target** | Saved **Target Profiles**, Local / SSH / WSL2 mode, **Auto-detect** (`env.probe`), Atlas endpoint, and **Allow agent writes** switch. |

---

## Safety Model

- **Read-only by default**: Diagnostics (`env.probe`, `robot.doctor`, `robot.inspect`, `robot.tools`, `robot.contracts`, `robot.describe`, `robot.channels`, `robot.logs`, `project.list`, `project.validate`, `client.system`) work safely out of the box.
- **Explicit write gate**: Builds, package/stack launches, edits, and `robot.ask` require enabling **Allow agent writes** in the **Target** tab.
- **Zero shell interpolation**: Constant Python workers + base64 JSON over stdin.

## Test

```sh
npm test
```

## License

MulanPSL-2.0.
