# Robonix 1.2 官方 AI 开发环境与通用 Agent 工具链（`dsh-robonix-plugin`）

[English](./README.md) · [多 Agent 接入指南（DSH / Codex / Claude Code / Antigravity / Qoder / Trae）](./docs/agents.md) · [上手教程](./docs/quickstart.md)

面向 **Robonix 1.2** 与开源创新激励计划的官方 IDE 级开发环境：既提供 **DeepSeek Harness (DSH)** 可视化插件面板，也内置零依赖标准 **MCP 服务（`robonix-mcp`）** 与通用 **Agent Skill（`robonix-dev`）**，让开发者直接用每天顺手的 **DSH、Codex、Claude Code、Antigravity、Qoder、Trae、Cursor** 高效开发技能、调试原语/服务与系统核心，并无缝对接**真机机器人**与**仿真环境**。

---

## 核心能力

- **真机与仿真一体化调试**：支持 **本机（Local）**、**WSL2**、**SSH 远程主机/真机**（如 Jetson Orin、工控机），直接输入任意运行中机器人的 **Atlas 地址（`<robot-ip>:50051`）** 即可实时排查。
- **零门槛自动检测与多目标配置集**：一键 **自动检测（`env.probe`）** 自动发现 `rbnx`、`~/.robonix`、ROS 2、代码仓库和 Atlas 连通性；支持保存多个 **目标环境配置集**（如“实验室真机”“开发机仿真”“本机调试”），一键切换。
- **单包热接入真机 Atlas**：按 `skills/`、`services/`、`primitives/` 分组管理功能包，一键完成 `校验`、`生成代码`、`构建`、`测试（自动适配 unittest / pytest）`，并通过 `ROBONIX_ATLAS` 将本地刚写的技能直接热挂载到运行中的真机 Atlas 进行验证，无需重启整机。
- **Atlas 与 Scribe 全链路排障**：内置 `rbnx doctor --json` 环境诊断、`rbnx inspect` 在线节点与生命周期状态、`rbnx tools`（排查 Pilot 为什么看不到工具）、`rbnx contracts` 契约查询、`rbnx describe` 查看在线节点 `CAPABILITY.md`、`rbnx channels` 活跃通道，以及按 Tag / Level 过滤的 **Scribe 结构化日志**。
- **主流 AI 编程工具全适配**：同一套底层引擎同时驱动 **DSH 桌面插件** 和标准 stdio **MCP Server**，一条命令即可接入 **Codex、Claude Code、Antigravity、Qoder、Trae、Cursor**。

---

## 快速开始 1：DeepSeek Harness Desktop 官方插件

环境要求：**Node.js 22+** 与 **DeepSeek Harness Desktop `0.3.0-rc.4+`**（已在 `0.3.0-rc.5` 实测通过）。

```sh
git clone https://github.com/syswonder/dsh-robonix-plugin.git
cd dsh-robonix-plugin
node bin/robonix-agent.js setup dsh
```

重启 DeepSeek Harness Desktop，从侧边栏或右侧面板 **+** 菜单打开 **Robonix**：

| 面板页签 | 核心用途 |
| --- | --- |
| **开发（Develop）** | 按 `skills/`、`services/`、`primitives/` 分组选择功能包，一键 `校验 / 生成代码 / 构建 / 测试 / 启动（热接入 Atlas）/ 停止 / 日志`；管理 `robonix_manifest.yaml` 整机部署与新建功能包。 |
| **机器人（Robot）** | 连接任意真机或仿真 Atlas（`<robot-ip>:50051`），查看 **在线节点（ACTIVE/ERROR + 查看说明）**、**MCP 工具与通道**、**契约**、**Scribe 结构化日志**，以及通过 **`rbnx ask`** 或 **Robonix Client** 下发验证任务。 |
| **仿真（Sim）** | 可选的 MuJoCo / EmbodiedOSWorld 实时相机预览、2D 导航地图、WASD/自由视角控制与场景库。 |
| **连接（Target）** | 管理多个 **目标环境配置集**、切换 Local/SSH/WSL2、点击 **自动检测**、配置 **Atlas 地址** 与 **允许智能体写操作** 开关。 |

---

## 快速开始 2：一键接入 Codex / Claude Code / Antigravity / Qoder / Trae / Cursor

```sh
git clone https://github.com/syswonder/dsh-robonix-plugin.git
cd dsh-robonix-plugin

# 连接到真机或远程开发机（本机 Linux 开发去掉 --host，改用 --mode local）
node bin/robonix-agent.js setup claude      --mode ssh --host <主机或真机SSH别名> --project ~/robonix --atlas <真机IP>:50051
node bin/robonix-agent.js setup codex       --mode ssh --host <主机或真机SSH别名> --project ~/robonix --atlas <真机IP>:50051
node bin/robonix-agent.js setup antigravity --mode ssh --host <主机或真机SSH别名> --project ~/robonix --atlas <真机IP>:50051
node bin/robonix-agent.js setup qoder       --mode ssh --host <主机或真机SSH别名> --project ~/robonix --atlas <真机IP>:50051
node bin/robonix-agent.js setup trae        --mode ssh --host <主机或真机SSH别名> --project ~/robonix --atlas <真机IP>:50051
node bin/robonix-agent.js setup cursor      --mode ssh --host <主机或真机SSH别名> --project ~/robonix --atlas <真机IP>:50051
```

只想预览配置不落盘？添加 `--dry-run` 或执行 `node bin/robonix-agent.js print <agent>`。详见 **[多 Agent 接入指南](./docs/agents.md)**。

---

## 安全默认策略

- **默认只读诊断**：`env.probe`、`robot.doctor`、`robot.inspect`、`robot.tools`、`robot.contracts`、`robot.describe`、`robot.channels`、`robot.logs`、`project.list`、`project.validate`、`client.system` 默认可用，不会误动真机。
- **显式写操作授权**：构建、启动/停止进程、文件修改与 `robot.ask` 默认受保护，仅在用户主动开启 **允许智能体写操作**（或 MCP 传入 `--write` / `ROBONIX_AGENT_WRITE=1`）后开放。
- **零 Shell 拼接**：所有远程调用均以固定 Python Worker + Base64 JSON 经 stdin 传递，杜绝命令注入。

## 运行测试

```sh
npm test
```

## 开源协议

MulanPSL-2.0。
