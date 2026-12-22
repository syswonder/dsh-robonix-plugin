"""Opt-in simulation regression for an existing, built DSH project on Linux."""
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
project = Path(sys.argv[1]).resolve()
pkg = project / "skills/stargazer"


def fingerprint():
    digest = hashlib.sha256()
    for pattern in ("package_manifest.yaml", "capabilities/**/*", "stargazer/*.py", "scripts/*"):
        for f in sorted(pkg.glob(pattern)):
            if f.is_file():
                digest.update(str(f.relative_to(pkg)).encode() + b"\0" + f.read_bytes())
    return digest.hexdigest()


def call(action, **args):
    script = "simulation" if action.startswith("sim.") else "runtime"
    result = json.loads(subprocess.check_output(
        [sys.executable, str(ROOT / f"remote/{script}.py"), action],
        input=json.dumps(args), text=True, timeout=600))
    if not result["ok"]:
        raise RuntimeError(result)
    return result


scene = json.loads((ROOT / "examples/twilight/scene.json").read_text())
original = fingerprint()
print("Skill source SHA256", original, flush=True)
for robot in ("tiago", "go2"):
    if call("sim.status")["running"]:
        sys.exit("An existing simulation is running")
    start = call("sim.start", simPython=os.environ["SIM_PYTHON"], scene="custom",
                 preset="twilight", sceneSpec=scene, robot=robot)
    try:
        if start["robot"] != robot or start["backend"] != "vulkan" or start["z"] > 1:
            raise RuntimeError("Unexpected initial state")
        frame = call("sim.frame", camera="observer")
        if os.getenv("FRAME_DIR"):
            (Path(os.environ["FRAME_DIR"]) / (robot+".jpg")).write_bytes(base64.b64decode(frame["image"]))
        run = call("lesson.run", project=str(project), rbnx=os.getenv("RBNX", "rbnx"),
                   robonix_home=os.getenv("ROBONIX_HOME"))
        end = call("sim.status")
        actions = [line.split()[1] for line in run["output"].splitlines()
                   if line.startswith(("outside ", "lobby ", "cabin ", "lounge "))]
        print(robot, actions, end["z"], flush=True)
        x, y = json.loads((pkg/"scripts/waypoints.json").read_text())["lounge"]
        if (end["robot"] != robot or end["lift"]["floor"] != 2 or end["lift"]["moving"]
                or abs(end["z"] - start["z"] - 3.4) > .1 or math.hypot(end["x"]-x,end["y"]-y) > .15
                or [a for a in actions if a != "wait"] != "approach call enter ride exit done".split()
                or fingerprint() != original):
            raise RuntimeError("Reuse check failed")
    finally:
        call("sim.stop")
