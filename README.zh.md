# Robonix DeepSeek Harness 插件（`syswonder/dsh-robonix-plugin`）

[English](./README.md) · [上手教程](./docs/quickstart.md)

面向 **Robonix** 的 **DeepSeek Harness Desktop (DSH)** 插件：在一个清爽的侧栏工作台中统一完成**技能/服务/原语开发**、**真机与仿真 Atlas/Scribe 实时排障**以及内置由 [EmbodiedOSWorld](https://github.com/enkerewpo/EmbodiedOSWorld) 驱动的 **MuJoCo + Google Filament GPU 实时渲染**仿真环境、开放资产与环境库，以及导航、建图、分割等开箱即用的基础原语服务与可视化 Skill 开发。

> 如果你日常使用 **Codex、Claude Code、Antigravity、Qoder、Trae 或 Cursor**，请使用我们独立维护的通用 MCP 与 Agent Skills 工具链仓库 **[`syswonder/robonix-agent-kit`](https://github.com/syswonder/robonix-agent-kit)**（与本插件共享 `~/.config/robonix-dsh/connection.json` 目标配置）。

---

## 核心特性（v0.2.0）

- **真机与仿真一体化**：支持 **本机（Local）**、**WSL2**、**SSH 远程主机/真机**，直接连接任意运行中的 **Atlas（`<robot-ip>:50051`）**。
- **零门槛自动检测与多目标配置集**：一键 **自动检测（`env.probe`）** 发现 `rbnx`、`~/.robonix`、ROS 2、仓库路径和 Atlas 连通性；支持保存多个目标配置集一键切换。
- **单包热接入真机 Atlas**：按 `skills/`、`services/`、`primitives/` 分组管理功能包，一键 `校验 / 生成代码 / 构建 / 测试（自动适配 unittest 与 pytest）/ 启动 / 停止 / 日志`，启动时通过 `ROBONIX_ATLAS` 直接热挂载到运行中的真机 Atlas。
- **Atlas 与 Scribe 全链路排障**：内置 `rbnx doctor`、`rbnx inspect`、`rbnx describe`、`rbnx tools`、`rbnx contracts`、`rbnx channels`、按 Tag/Level 过滤的 `rbnx logs` 以及 `rbnx ask` / Robonix Client 下发。

---

## 安装到 DeepSeek Harness（CLI 与桌面端）

环境要求：**Node.js 22+** 与 **DeepSeek Harness Desktop `0.3.0-rc.4+`**（已在 `0.3.0-rc.5` 实测通过）。

```sh
git clone https://github.com/syswonder/dsh-robonix-plugin.git
cd dsh-robonix-plugin
npm run build
dest=$(mktemp -d "$HOME/robonix-plugin-XXXXXXXX")
archive=$(npm pack --silent --pack-destination "$dest")
# 终端版 dsh CLI（启用全部 6 组 Robonix Agent 工具）
dsh plugin add "$dest/$archive"

# DeepSeek Harness Desktop 桌面端（启用可视化侧栏与 Agent 工具）
dsh plugin --profile desktop add "$dest/$archive"
# 若桌面端自带独立 dsh 二进制，可改用：
# "/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh" plugin --profile desktop add "$dest/$archive"
```

重启 DeepSeek Harness Desktop，在右侧边栏打开 **Robonix** 面板即可使用（开发 / 机器人 / 仿真 / 连接 四个页签）。

## 运行测试

```sh
npm test
```

## 开源协议

MulanPSL-2.0.
