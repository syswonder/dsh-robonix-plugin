# dsh-robonix-plugin

[English](README.md)

这是一个用于开发 Robonix 项目的 DeepSeek Harness 插件。你可以让 DSH 查看接口、创建原语、服务或技能包，构建并测试代码。右侧面板用来切换机器人、查看运行日志和手动控制仿真。

例如，开发一个跨楼层配送功能时，可以先检查底盘原语能否提供速度控制，再调试导航服务，最后编写调度多个服务的技能。已有部署还可以通过 Robonix Client 进行文字和语音交互。

## 快速开始

请从主分支安装开发版。已发布的旧安装包不含新的工作区工具。以下命令适用于已安装 Node.js、npm 和 DeepSeek Harness 的 Mac。

```sh
git clone https://github.com/syswonder/dsh-robonix-plugin.git
cd dsh-robonix-plugin
npm run build
dest=$(mktemp -d "$HOME/robonix-plugin-XXXXXXXX")
archive=$(npm pack --silent --pack-destination "$dest")
DSH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
"$DSH" plugin --profile desktop add "$dest/$archive"
```

保留安装包，重启桌面端，点击侧栏 Robonix。在设置里填写已验证的远程主机别名、项目目录、命令行程序路径、运行时主目录和仿真解释器。保存并连接。远端应预装 Robonix 工具链、执行器协议、仿真依赖和两种机器人资源，具体版本与目录见[环境要求](docs/quickstart.md)。创建工作区会配置场景、机器人描述、包和部署清单，不安装系统依赖。

仅对可信主机临时开启智能体写入。测试和技能代码以远程账户运行。新建会话，输入以下任务。

> 查阅配送开发指南，用工作区工具创建 first_guide。编写一个从街边带访客到二楼休息区的 Python 技能。检查电梯停稳、开门再进出，验证每段的实际位置。写一个电梯移动时禁止进梯的测试，构建并在 TIAGo 上执行，等结束后告诉我计划编号、上升高度和终点。

在管理页选择刚创建的工作区，展开文件查看技能源码，再点击运行 Go2。确认两次技能摘要一致。完成后关闭智能体写入。

## 开发和验证

工作区自带原语、服务、技能接口和两份部署清单。智能体编写策略、入口、任务参数和测试。执行器通过 MCP 调用技能，技能经 Atlas 发现导航、定位和电梯服务，服务通过 gRPC 调用感知、速度与电梯原语。

轻量模式按已知路点行驶，使用仿真位姿和测距数据构建分层占用图，尚未实现未知环境同步定位与建图或全局绕障。管理页显示无图形界面的实测运行结果。仿真页提供独立的交互预览。

## 创建和管理场景

插件跟随桌面语言切换。切换后，已有会话保留原文。在中文界面新建会话，试着发出下面的请求。

> 列出已保存的场景。新建一个名为「evening」的带盆栽的单层房间，使用轮式机器人 TIAGo，时间设为傍晚六点二十六分，打开照明。保留已有场景。

在「场景库」中查看配置、运行或删除场景。修改后用新名称保存。智能体可以列出、读取和保存场景。

- 点击或拖动地图设置导航目标。点击画面后用 WASD 驾驶，按空格停车。
- 自由飞行时拖动鼠标转动视角，用 WASD 移动，按 Q 或 E 下降或上升。
- 放置机器人时用角度指定朝向，再点击一楼地图。重置后机器人回到起点。

## 跨楼层配送实测

在已有工具链的远端主机上，DSH 从空白技能工作区开始，根据桌面端对话和代码审查反馈编写了[选单策略](docs/dispatch/skill/policy.py)、[技能实现](docs/dispatch/skill/provider.py)、[任务配置](docs/dispatch/job.json)和 [22 项测试](docs/dispatch/skill/test_skill.py)。

首次测试时，TIAGo 在花盆附近停下。我们保留避障检查，把第二个停靠点的横坐标从 3 米改为 3.5 米。DSH 重新构建一次，随后只切换部署清单。[TIAGo](docs/dispatch/tiago.json) 用时 76.37 秒，[Go2](docs/dispatch/go2.json) 用时 86.54 秒。两者都在容量上限 7 内从六单中选出三单，总优先级为 18，乘梯到二楼依次停靠两处，再返回一楼取货点。仿真只验证到达，三单仍待交接，未模拟装货或签收。

在仓库根目录运行 `python3 -B docs/dispatch/check.py`，可以核对技能摘要、全部 64 种选单组合、乘梯过程和停靠轨迹。

## 修改 Robonix 或 robonix-client 源码

在 DSH 中打开对应源码仓库。插件通过 `robonix_contribute` 提供[代码规范与贡献流程](knowledge/contributing.md)，由 DSH 使用工作区工具修改代码、构建和调试。附上问题复现步骤后，可以这样提问。

> 请用 robonix_contribute 查看 robonix-client 的贡献要求。复现断线后无法重连的问题，先写出会失败的测试，再修复并运行回归测试。给我看代码差异和合并请求草稿，先不要推送。

工具可以按阶段返回开发规范、构建和测试命令、草稿及缺失的验证材料。它不会执行命令或自动提交。核对目标仓库、基线和差异后，再决定是否让 DSH 提交合并请求。

## 路线图

- 在面板中直接对比源码构建的运行时、客户端与已安装版本。
- 与真机联合调试。比较仿真和真机的 Soma 描述、Atlas 注册状态与接口，从客户端追踪到执行器、服务和硬件原语。默认只读诊断，操作者明确选择目标并授权后才允许动作。
