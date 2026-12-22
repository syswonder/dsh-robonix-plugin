# Runtime and package actions

Run the plugin on a trusted Linux development host with Python 3.9+, procfs,
and an installed Robonix CLI. The plugin reads a single JSON object from stdin
and emits one JSON object. Check `ok` and `error` for success. `output` includes
the last 32 KiB of merged CLI output. For runtime actions, `running` and `pid`
describe the owned boot process. A running process may still be starting its
components. Check the logs for readiness and individual package failures.

## Local Atlas smoke test

From the checkout, use an unused loopback port (the example uses 59743).
The example launches Atlas only. It requires the matching system binaries
and a configured Robonix source tree. Verify that `rbnx version` works first.

```sh
demo=$(mktemp -d)
cp examples/atlas/robonix_manifest.yaml "$demo/"
printf '{"project":"%s"}\n' "$demo" > "$demo/request.json"
python3 remote/runtime.py runtime.start < "$demo/request.json"
sleep 3
python3 remote/runtime.py runtime.status < "$demo/request.json"
python3 remote/runtime.py runtime.logs < "$demo/request.json"
python3 remote/runtime.py runtime.stop < "$demo/request.json"
```

Use a dedicated manifest directory and independent ports for each deployment.
Keep the project, manifest, CLI and environment unchanged until shutdown.
The CLI owns `rbnx-boot/state.json` beside the manifest. The plugin serializes
runtime operations via `rbnx-boot/.dsh/lock` and records the PID and Linux
process start ticks there alongside the boot log. Stop calls `rbnx shutdown`
only after comparing the live identity with the CLI's state. Foreign or stale
state blocks start and stop. Inspect it manually before proceeding. Do not
run competing boot commands in the same directory. Keep generated state
private and out of version control.

## Configuration and commands

All paths belong to the remote host. Set `project` to an absolute directory
or use a leading `~/`. Optional `rbnx` defaults to the executable on PATH.
For an explicit path, use an absolute path or `~/` ending in `/rbnx`. The plugin
prepends its directory to PATH. Optional `robonix_home` sets ROBONIX_HOME
for an installation with its own CLI configuration and codegen toolchain.
Optional `manifest` defaults to `robonix_manifest.yaml` relative to the project.
Set `package` to a relative package directory when using a deployment root.

| Action | Behavior |
| --- | --- |
| project.list | Scan the project and report Git branch, short revision and dirty state. No CLI required. |
| runtime.build | Build the selected deployment with `rbnx build -f MANIFEST --no-update-check`, regardless of package selection. |
| project.start | Start an explicit package with `rbnx start -p PACKAGE` using default CLI settings. |
| project.status | Check the owned package launcher PID and start time. |
| project.logs | Tail combined output from the latest package launch. |
| project.stop | Send SIGTERM to the owned package process group and wait up to five seconds for the launcher. |
| runtime.start | Detached `rbnx boot -f MANIFEST --no-update-check -v` |
| runtime.status | Check ownership and process liveness |
| runtime.logs | Tail this launch's combined boot log |
| runtime.stop | `rbnx shutdown -f MANIFEST` |
| project.new | `rbnx package-new NAME -t KIND` under the project. Supply `name` and optional `kind` (service, primitive, skill). |
| project.validate | `rbnx validate PACKAGE` |
| project.codegen | `rbnx codegen -p PACKAGE` |
| project.build | `rbnx build -p PACKAGE --no-update-check`. Without a package or root package manifest, build the deployment with `-f MANIFEST`. |
| project.test | Validate the package then run `python3 -m unittest discover -s tests` inside it. Missing or empty suites fail. |

`project.list` returns relative deployment files in `manifests` (robonix_manifest
including dotted variants, yaml or yml) and directories containing
`package_manifest.yaml` in `packages`. The root package is `.`. Discovery skips
links, hidden entries, common build directories and environments. It limits
scanning to 50,000 entries, 12 directory levels and 256 results per list.
`truncated` indicates a limit was reached. Missing Git data uses empty strings
for `branch` and `revision` and null for `dirty`. Git status ignores submodules.

Standalone package actions require an explicit `package`. They use a separate
session with state under the package's `rbnx-boot/.dsh-package/`. They do not
manage providers started by boot. Start required dependencies separately.
Status tracks the launcher only. Processes that detach or ignore termination
may survive shutdown. Inspect the logs before restarting a failed launcher.

Only use trusted configuration, packages, and manifests. Builds, tests, and
boot hooks execute project code with the remote user's privileges. No shell
command string is accepted by the plugin. This is not a sandbox.

The tested CLI revision 9796350b has no test subcommand. On the tested source
tree, codegen rejected a primitive `session_token` contract field. This also
failed the default package scaffold's build script, which invokes codegen.
Both actions report the CLI failure. Check that the source contracts and
codegen binary are compatible before relying on generated artifacts.

## Author and test a service contract

[The temperature example](../examples/temperature/) declares a unary gRPC
service. Its contract TOML references a ROS-style `Convert.srv` whose input
and output are named Celsius and Fahrenheit messages. The service reads
the generated request and returns a generated response. It listens on an
ephemeral loopback port for direct tests, without registering with Atlas.

Use Python with `grpcio` and `grpcio-tools` installed and put `rbnx` and
`robonix-codegen` on PATH. From the checkout, run the following commands.

```sh
for action in project.validate project.codegen project.build project.test; do
  python3 remote/runtime.py "$action" <<'JSON'
{"project":"~/Code/robonix-dsh/examples/temperature","codegen_scope":"package"}
JSON
done
```

Adjust `project` to the absolute checkout location. With `codegen_scope`
set to `package`, the codegen action runs `robonix-codegen --lang proto` on
the package's own `capabilities/lib` and contract TOMLs, writing to
`rbnx-build/package-proto/`. Only self-contained interfaces work in this
mode. The default `global` mode still runs `rbnx codegen -p`, including
global contracts and Python stub generation.

The scope only affects the codegen action. Build always executes the package
manifest's build hook. This sample's hook repeats local schema generation
and compiles the bindings with `grpc_tools.protoc`, so it can build directly
from a clean checkout. Run the build before testing. The tests issue real
loopback RPCs for three temperatures and check rejection of a missing input.
