[英文首页](README.md)

# 在深度求索桌面端开发机器人技能

在对话中编写技能，在右侧面板观察机器人执行动作。编译和仿真均在远程主机运行。

![跨楼层技能开发实拍](assets/teaser.png)

## 快速开始

从[发布页](https://github.com/syswonder/dsh-robonix-plugin/releases)下载插件压缩包，在保存目录执行以下命令。

```sh
DSH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
"$DSH" plugin --profile desktop add "$PWD/dsh-robonix-plugin-0.1.0.tgz"
```

重启应用，从左栏打开 Robonix。在远程主机准备好[命令行工具](docs/runtime.md)、[仿真环境](docs/simulation.md)和空项目目录。在「设置」填写主机别名、项目路径、命令行程序、运行目录和仿真解释器路径。使用已核验主机密钥的免密连接。保存后，仅为可信项目开启智能体写入权限。

## 开发观星夜乘梯技能

新建会话，发送下面的要求。

> 只用插件工具，先查阅场景教程，创建观星夜技能骨架，编写乘梯决策函数。让机器人从街边进入大厅，等电梯停稳开门后进梯，到二楼再出梯。构建并测试技能包，在傍晚六点二十六分亮灯的场景运行，报告动作顺序和最终高度。

插件提供接口、测试和路线。智能体编写决策函数，根据任务阶段、楼层、轿厢运动状态和门状态选择动作。

![街边出发](assets/stage.png)

本次运行通过四项测试。机器人从街边出发，呼梯、进梯、乘梯、出梯，到达二楼休息区，高度约 3.402 米。预览直接调用构建后的技能处理函数。若要再次执行，先重置场景。重新生成技能需另选空目录。

![二楼到达记录](assets/arrival.png)
