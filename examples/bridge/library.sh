#!/usr/bin/env bash
# Two foreground terminals. Deliberately never kill by port or process name.
set -euo pipefail
umask 077
if [[ ${DSH_BRIDGE_CLEAN:-} != yes ]]; then
  exec env -i HOME="$HOME" USER="$USER" PATH="/usr/local/bin:/usr/bin:/bin" DSH_BRIDGE_CLEAN=yes \
    EOW_HOME="${EOW_HOME:-$HOME/EmbodiedOSWorld}" \
    EOW_PRIMITIVES="${EOW_PRIMITIVES:-$HOME/primitive-embodiedosworld-rbnx}" \
    ROBONIX_HOME="${ROBONIX_HOME:-$HOME/.robonix}" \
    RBNX_BIN="${RBNX_BIN:-$HOME/.cargo/bin}" bash "$0" "$@"
fi
pkg="$EOW_PRIMITIVES"
deploy="$pkg/deployments/library"
export RBNX_HOME="$ROBONIX_HOME"
export PATH="$RBNX_BIN:$PATH"
export ROS_DOMAIN_ID=97 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export VLM_BASE_URL=http://127.0.0.1:9/v1 VLM_API_KEY=none VLM_MODEL=none
export EOW_COMMAND="$EOW_HOME/.venv/bin/eow"
episode="$EOW_HOME/examples/ros2/library.episode.json"
state="$HOME/.local/state/robonix-dsh/bridge"
mode=${1:-check}
case "$mode" in check|world|services) ;; *) echo 'usage: library.sh check|world|services' >&2; exit 2;; esac
cd "$deploy"
test -x "$EOW_COMMAND"
test -d "$(rbnx path robonix-api)"
rbnx --version
rbnx validate "$pkg"
docker image inspect embodiedosworld-ros2 embodiedosworld-primitives robonix-mapping robonix-nav2 >/dev/null
python3 - "$episode" "$mode" <<'PY'
import json, pathlib, socket, subprocess, sys, yaml
P = pathlib.Path
episode = json.loads(P(sys.argv[1]).read_text())
def require(ok, reason):
    if not ok:
        raise SystemExit(reason)
require((episode["robot"], episode["scene"]) == ("tiago", "library.json"), "unexpected episode")
manifest = yaml.safe_load(P("robonix_manifest.yaml").read_text())
require({s["name"] for s in manifest["service"]} == {"mapping","nav2","arm_manipulation"}, "unexpected services")
cache = P("rbnx-boot/cache")
for entry in manifest["primitive"] + manifest["service"]:
    repo = entry["url"].split("/")[-1]
    path = cache / repo / entry.get("manifest", "package_manifest.yaml")
    package = yaml.safe_load(path.read_text())
    require(package["manifestVersion"] == 1 and package["package"]["name"].startswith("robonix."), str(path))
    require((path.parent / "rbnx-build").is_dir(), f"missing build for {repo}")
print("Cached manifests:", len(manifest["primitive"]), "primitive instances,",len(manifest["service"]), "services")
names = subprocess.check_output(["docker","ps","-a","--format","{{.Names}}"], text=True).splitlines()
conflicts = [n for n in names if n.startswith("eow_primitive_") or n in ("robonix_mapping","robonix_nav2")]
if sys.argv[2] != "services" and "eow_ros2" in names:
    conflicts.append("eow_ros2")
require(not conflicts, f"reserved container names occupied: {conflicts}")
ports = [int(c["listen"].split(":")[-1]) for c in manifest["system"].values() if "listen" in c]
if sys.argv[2] != "services":
    ports.append(50061)
for port in ports:
    with socket.socket() as s:
        s.bind(("127.0.0.1",port))
PY
[[ "$mode" != check ]] || exit 0
mkdir -p "$state"
exec 9>"$state/$mode.lock"
flock -n 9
if [[ "$mode" == world ]]; then
  gpu=$(nvidia-smi --query-gpu=uuid --format=csv,noheader)
  [[ "$gpu" =~ ^GPU-[a-fA-F0-9-]+$ ]]
  busy=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader)
  [[ -z "$busy" ]] || { echo 'GPU busy' >&2; exit 1; }
  export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json
  test -r "$VK_DRIVER_FILES"
  export VK_ICD_FILENAMES="$VK_DRIVER_FILES" CUDA_VISIBLE_DEVICES="$gpu"
  export EOW_RENDERER=filament EOW_FILAMENT_API=vulkan MUJOCO_GL=egl PYOPENGL_PLATFORM=egl
  export EOW_RUNS="$state/runs"
  exec "$pkg/sim/start.sh" "$episode" head_camera
fi
if flock -n "$state/world.lock" true; then echo 'Start world first' >&2; exit 1; fi
[[ $(docker inspect -f '{{.State.Running}}' eow_ros2) == true ]]
docker exec eow_ros2 bash -c 'source /eow/ros2/install/setup.bash && timeout 20 ros2 topic echo --once /odom nav_msgs/msg/Odometry >/dev/null'
run=$(mktemp -d "$state/library.XXXXXXXX")
echo "Deployment: $run"
cp -a config soma.yaml tiago.urdf "$run/"
mkdir "$run/rbnx-boot"
cp -a --reflink=auto rbnx-boot/{cache,deployment.lock} "$run/rbnx-boot/"
sed -E "s/^  ROS_DOMAIN_ID:.*/  ROS_DOMAIN_ID: \"$ROS_DOMAIN_ID\"/" robonix_manifest.yaml > "$run/robonix_manifest.yaml"
cd "$run"
exec rbnx boot --no-update-check -f robonix_manifest.yaml
