# First Robonix skill in DeepSeek Harness

Start with a one-way trip. A visitor is waiting outside an event venue. Guide them to the lounge on the second floor. Let DSH write the Python provider and tests while you check the result in **Manage**.

## Install the development build

The published archive predates this workflow. Build from the main branch on macOS with Node.js 22 or newer, npm and DeepSeek Harness Desktop 0.3.0-rc.4.

```sh
git clone https://github.com/syswonder/dsh-robonix-plugin.git
cd dsh-robonix-plugin
npm run build
dest=$(mktemp -d "$HOME/robonix-plugin-XXXXXXXX")
archive=$(npm pack --silent --pack-destination "$dest")
DSH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
"$DSH" plugin --profile desktop add "$dest/$archive"
```

Keep the archive. Restart the app. Open **Robonix** from the sidebar or the right pane's **+** menu. A fresh archive path prevents a cached package from masking local changes.

## Choose where commands run

In **Settings → Execution mode**, choose the environment where your checkout and tools live.

| Where the DSH server runs | Mode | Project folder |
| --- | --- | --- |
| On the development machine, including inside WSL2 | Local | A path visible to that server |
| On Windows with a Linux toolchain in WSL2 | WSL2 | A Linux path such as `/home/dev/robot` |
| On a different machine | SSH | A path on the remote Linux host |

**Local** uses the DSH server account. On macOS you can inspect projects and run compatible tools. Managed package and deployment processes require Linux. The simulation also needs its own dependencies and compatible graphics drivers.

**WSL2** uses the default distribution when the name is blank. Run `wsl -l -v` in PowerShell and enter the exact name of a version 2 distribution to select it. Install Bash, Python 3 and your tools inside that distribution. Use Linux paths for every tool. This mode invokes `wsl.exe` directly and needs no SSH server.

**SSH** accepts an IP address, hostname or alias. Verify the host key and configure key access first. Leave username and port blank to use your SSH configuration.

## Run the Linux example

This tutorial uses an optional project template. On Linux clone this repository with `git clone https://github.com/syswonder/dsh-robonix-plugin.git` into a new directory. Select the clone root as your project. Confirm `kit/workspace.json` exists. Review the template scripts before enabling writes. For ordinary package management select your own checkout instead. No tutorial files are installed with the plugin.

Enter the **Project folder** in the selected environment. Under **Tool paths**, set the absolute path to `rbnx`, **Robonix home** and the simulation Python executable if needed. Choose **Save and connect**. Click the environment badge to check the saved destination or reconnect. The development worker allocates its own directory under `~/.local/state/robonix-dsh/dev/`. It never needs a copy of your DSH model key.

The host must already have the following.

- Robonix 1.1.0 (tested with revision `9796350b`), `robonix-codegen` beside the CLI, installed runtime, capabilities and Python API. The Executor bindings use the matching Cargo build output. The default layout is `<parent of ROBONIX_HOME>/target/release/build/robonix-executor-*/out/robonix_contracts.proto` with one matching build.
- Python 3.10+ with grpcio, grpcio-tools and the Robonix API dependencies. A separate simulation interpreter must import MuJoCo and EmbodiedOSWorld, with scene.v1, elevator blocks, TIAGo and Go2 assets. Our test host used a development checkout based on `bd40af68` with local changes. A clean upstream checkout has not been verified.
- Free loopback ports 50091, 50094, 59743–59745, 59751 and 59761. Run only one development deployment at a time. The offline simulation uses CPU physics. No GPU or ROS 2 installation is required for this path.

Enable **Allow agent writes** only for a trusted host and session. Builds, tests and skills run as the selected environment’s user. The workspace separates files, it does not sandbox Python. Turn the switch off after the task.

## Ask DSH

In a new conversation, send the following.

> Use robonix_dev to create first_guide with template kit. Read GUIDE.md using dev.read. Inspect the workspace targets. Write a small Python skill, job.json and unittest tests. Guide a visitor from outside to the first-floor landing. Call the lift, enter when it is stopped and open, ride to floor 2 and exit to the lounge at (4, 0). Check actual positions, cancel on navigation timeout, and test a closed door. Build and run on TIAGo. Wait for the final result. Report the Executor plan ID, rise and final position. Leave other workspaces untouched.

The kit supplies contracts and infrastructure. DSH supplies the provider, job and tests. Use a fresh name on subsequent attempts. No model call is needed inside the robot deployment. The desktop conversation still uses the model you selected in DSH.

## Check the run

In **Manage → Workspaces**, select `first_guide`. Open **Workspace files** and inspect `skill/provider.py`. The provider should issue navigation goals, check status and call the elevator service. Select the TIAGo target and open **Run details**. Look for an ascent of about 3.4 m and a final position near (4, 0). Read the plan result and trace before accepting the skill's own report. **Simulation** is an independent interactive preview. The headless verification run does not stream into it.

To repeat on Go2, select the Go2 target and click **Run** or ask DSH to use the unchanged build. Compare both digests. Use **Stop** to request shutdown of the owned deployment. A failed run includes diagnostics in `dev.inspect`. Inspect `evidence/<robot>.boot`, `.run` and `.trace.json` on the host if needed. Edit with `dev.patch`, rebuild and rerun both robots after a source change.

[Back to the project](../README.md)
