# Connect Robonix 1.2 to Any AI Coding Agent

Robonix ships a **unified developer engine** that works identically across **DeepSeek Harness (DSH)**, **Claude Code**, **OpenAI Codex**, **Google Antigravity**, **Qoder**, **Trae**, and **Cursor** — targeting either a **physical robot** (over SSH / LAN / Tailscale) or a **local simulator**.

---

## Architecture

```
DSH Desktop (Visual IDE Panel + Tools)  ──┐
Claude Code / Codex / Antigravity       ──┼──▶ robonix-mcp (stdio MCP) + robonix-dev Skill
Qoder / Trae / Cursor                   ──┘         │
                                                    ▼
                              Local / WSL2 / SSH Worker (zero shell interpolation)
                                                    │
                         ┌──────────────────────────┴──────────────────────────┐
                         ▼                                                     ▼
            Real Robot (Jetson / PC)                                 Dev Machine / Simulator
      Atlas <robot-ip>:50051 + Scribe Logs                       rbnx validate / build / test / sim
```

## One-Command Setup (`robonix-agent`)

Clone the toolchain once (Node.js 22+ required):

```sh
git clone https://github.com/syswonder/dsh-robonix-plugin.git
cd dsh-robonix-plugin
```

Then run `robonix-agent setup <agent>` with your target options:
- **Local Linux dev machine**: `--mode local --project ~/robonix --atlas localhost:50051`
- **Physical robot over SSH (e.g., Jetson Orin)**: `--mode ssh --host jetson-orin --project ~/robonix --atlas 192.168.1.50:50051`
- **Allow agent builds/tests/starts**: add `--write` (omit for read-only diagnostics on production hardware!)
- **Preview without writing files**: add `--dry-run`

### 1. DeepSeek Harness (DSH — Official Visual IDE)

```sh
node bin/robonix-agent.js setup dsh
```
Installs the built desktop plugin into DSH Desktop (`--profile desktop`) with the **Develop / Robot / Sim / Target** visual workbench plus all 9 native tools and the `robonix-dev` skill.

### 2. Claude Code

```sh
node bin/robonix-agent.js setup claude --workspace /path/to/robonix --mode local --project /path/to/robonix
```
- Writes `.mcp.json` in your workspace with the `robonix` stdio MCP server.
- Installs `~/.claude/skills/robonix-dev/SKILL.md` and `~/.agents/skills/robonix-dev/SKILL.md`.

### 3. OpenAI Codex

```sh
node bin/robonix-agent.js setup codex --mode ssh --host work_pc --project ~/robonix --atlas 192.168.1.50:50051
```
- Adds `[mcp_servers.robonix]` to `~/.codex/config.toml`.
- Installs `~/.agents/skills/robonix-dev/SKILL.md`.

### 4. Google Antigravity

```sh
node bin/robonix-agent.js setup antigravity --mode ssh --host work_pc --project ~/robonix --atlas 192.168.1.50:50051
```
- Registers `robonix` in `~/.gemini/antigravity/mcp_config.json`.
- Installs `~/.agents/skills/robonix-dev/SKILL.md`.

### 5. Qoder

```sh
node bin/robonix-agent.js setup qoder --workspace /path/to/robonix --mode local --project /path/to/robonix
```
- Writes `.qoder/mcp.json` and `.qoder/rules/robonix.md`, plus `~/.agents/skills/robonix-dev/SKILL.md`.

### 6. Trae

```sh
node bin/robonix-agent.js setup trae --workspace /path/to/robonix --mode local --project /path/to/robonix
```
- Writes `.trae/mcp.json` and `.trae/rules/robonix.md`, plus `~/.agents/skills/robonix-dev/SKILL.md`.

### 7. Cursor

```sh
node bin/robonix-agent.js setup cursor --workspace /path/to/robonix --mode local --project /path/to/robonix
```
- Writes `.cursor/mcp.json` and `.cursor/rules/robonix.mdc`.

---

## Example Prompts Once Connected

Try asking your daily agent:
- *"Probe the robot host (`env.probe`) and run `robot.doctor` to check whether Docker, ROS 2, and Atlas are healthy."*
- *"Inspect the live robot at `192.168.1.50:50051` (`robot.inspect` & `robot.tools`), check why `my_skill` isn't showing up in Pilot, and pull its `warn`/`error` Scribe logs."*
- *"Scaffold a new skill `skills/desk_tidy` with `project.new`, implement the Python provider using `connect_channel()`, run `project.validate`, `project.build`, and `project.test`, then hot-attach it to `192.168.1.50:50051` via `project.start`."*

## Shared Configuration Between DSH and MCP Agents

If you omit `ROBONIX_*` environment variables in your MCP config, `robonix-mcp` automatically reads `~/.config/robonix-dsh/connection.json` — so switching your active robot target in the **DSH Target tab** (or via `node bin/robonix-agent.js target --host ... --atlas ...`) immediately switches all your MCP-connected coding agents too!
