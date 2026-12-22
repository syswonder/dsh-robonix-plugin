"""Local, per-user MuJoCo + Vulkan Filament worker. One JSON request per CLI invocation."""

import base64
import fcntl
import io
import json
import math
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from collections import deque

ROOT = Path.home() / ".local/state/robonix-dsh"
if os.environ.get("ROBONIX_SIM_TEST") == "1":
    ROOT = ROOT / "test"
SOCKET = str(ROOT / "simulation.sock")


def indoor():
    walls = [(0, -3, 8, 0.1), (0, 3, 8, 0.1), (-4, 0, 0.1, 6), (4, 0, 0.1, 6)]
    boxes = [(-2, 1, 1, 1.6), (2, -1, 1, 1.6), (1, 2, 0.8, 0.7)]
    xml = """<mujoco><option timestep=".005"/><asset>
    <texture name="floor" type="2d" builtin="checker" width="128" height="128"
      rgb1=".44 .49 .54" rgb2=".52 .57 .61"/>
    <material name="tiles" texture="floor" texrepeat="8 6"/></asset>
    <worldbody><light pos="0 0 4" dir="0 0 -1"/>
    <geom type="plane" size="4 3 .1" material="tiles"/>"""
    for x, y, w, h in walls + boxes:
        z, color = (
            (1, ".68 .77 .85") if (x, y, w, h) in walls else (0.45, ".85 .42 .17")
        )
        xml += f'<geom type="box" pos="{x} {y} {z}" size="{w / 2} {h / 2} {z}" rgba="{color} 1"/>'
    xml += """<body name="base_link" pos="0 0 .16">
    <joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 1 0"/>
    <joint type="hinge" axis="0 0 1"/>
    <geom type="cylinder" size=".21 .09" rgba=".1 .5 .9 1"/>
    <camera name="head_camera" pos=".14 0 .39" xyaxes="0 -1 0 .18 0 1" fovy="68"/>"""
    for y in (0.21, -0.21):
        xml += f"""<body pos="0 {y} -.05"><joint type="hinge" axis="0 1 0"/>
          <geom type="cylinder" size=".11 .03" euler="90 0 0" rgba=".12 .12 .15 1"/></body>"""
    model = mj.MjModel.from_xml_string(xml + "</body></worldbody></mujoco>")
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    return model, data, boxes


def obstacles(model, data):
    # World-space projections of physical furniture and walls, excluding TIAGo.
    root = model.body_rootid[model.body("base_link").id]
    boxes = set()
    for i in range(model.ngeom):
        if model.body_rootid[model.geom_bodyid[i]] == root:
            continue
        if not (model.geom_contype[i] or model.geom_conaffinity[i]):
            continue
        rot = data.geom_xmat[i].reshape(3, 3)
        x, y, z = data.geom_xpos[i] + rot @ model.geom_aabb[i, :3]
        w, h, k = abs(rot) @ model.geom_aabb[i, 3:]
        if (
            z + k > 0.08
            and z - k < 1.25
            and x + w > -3.5
            and x - w < 9.5
            and y + h > -2
            and y - h < 6.4
        ):
            boxes.add(tuple(round(float(v), 3) for v in (x, y, w * 2, h * 2)))
    return sorted(boxes)


class World:
    def __init__(self, request):
        self.sim = None
        self.paused = False
        self.route = []
        scene = request.get("scene") or "auto"
        if scene not in ("auto", "library", "indoor"):
            raise ValueError("scene must be auto, library or indoor")
        if scene != "indoor":
            import embodiedosworld
            from embodiedosworld.simulation import Simulation

            path = Path(embodiedosworld.__file__).resolve().parents[2] / "examples/ros2/library.json"
            self.sim = Simulation("tiago", scene=path)
            self.sim.step(1000)
            self.model, self.data = self.sim.model, self.sim.data
            self.bounds = [-3.5, -2, 9.5, 6.4]
            self.boxes = obstacles(self.model, self.data)
        else:
            self.model, self.data, self.boxes = indoor()
            self.bounds = [-4, -3, 4, 3]
        from embodiedosworld.rendering.filament import Filament

        info = subprocess.check_output(["vulkaninfo", "--summary"], text=True)
        fields = [[part.strip() for part in line.split("=", 1)] for line in info.splitlines() if "=" in line]
        uuids = ["GPU-" + value for key, value in fields if key == "deviceUUID"]
        if uuids != [os.environ["CUDA_VISIBLE_DEVICES"]]:
            raise RuntimeError(f"Vulkan GPU mismatch: {uuids}")
        self.device = dict(fields)["deviceName"]
        self.renderer = Filament(self.model, self.data, 960, 540, preset="quality")
        if self.renderer.api != "vulkan" or "NVIDIA" not in self.device:
            raise RuntimeError(f"Expected NVIDIA Vulkan, got {self.renderer.api} {self.renderer.device}")
        self.base = self.data.body("base_link")
        self.start = self.data.time
        self.goal = [0, 0]
        self.cells = {
            (i, j)
            for i in range(-20, 49)
            for j in range(-15, 33)
            if self.free(i / 5, j / 5)
        }

    def close(self):
        self.renderer = None
        if self.sim:
            self.sim.close()

    def free(self, x, y):
        a, b, c, d = self.bounds
        r = 0.38 if self.sim else 0.32
        return (
            a + r < x < c - r
            and b + r < y < d - r
            and all(
                abs(x - u) > w / 2 + r or abs(y - v) > h / 2 + r
                for u, v, w, h in self.boxes
            )
        )

    def pose(self):
        x, y = self.base.xpos[:2]
        return float(x), float(y), math.atan2(self.base.xmat[3], self.base.xmat[0])

    def plan(self, x, y):
        if not self.free(x, y):
            raise ValueError("goal outside navigable area or too close to obstacle")
        px, py, _ = self.pose()
        start = min(
            self.cells, key=lambda p: (p[0] / 5 - px) ** 2 + (p[1] / 5 - py) ** 2
        )
        queue = deque([start])
        parents = {start: None}
        while queue:
            i, j = node = queue.popleft()
            if math.hypot(i / 5 - x, j / 5 - y) < 0.24:
                route = [(x, y)]
                while parents[node] is not None:
                    route.append((node[0] / 5, node[1] / 5))
                    node = parents[node]
                self.goal = [x, y]
                self.route = route
                return
            for nxt in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if nxt in self.cells and nxt not in parents:
                    parents[nxt] = node
                    queue.append(nxt)
        raise ValueError("no route to goal")

    def tick(self):
        x, y, yaw = self.pose()
        v = w = 0
        while self.route:
            a, b = self.route[-1]
            dist = math.hypot(b - y, a - x)
            if dist < (0.105 if len(self.route) > 1 else 0.045):
                self.route.pop()
                continue
            angle = math.remainder(math.atan2(b - y, a - x) - yaw, math.tau)
            w = max(-1.0, min(1.0, 4 * angle))
            if abs(angle) < 0.35:
                v = 0.40 if len(self.route) > 1 else min(0.4, 2 * dist)
            break
        if self.sim:
            self.sim.base.set_velocity(v, w)
            self.sim.step(20)
        else:
            for _ in range(4):
                self.data.qvel[:] = [
                    v * math.cos(yaw),
                    v * math.sin(yaw),
                    w,
                    (v - 0.21 * w) / 0.11,
                    (v + 0.21 * w) / 0.11,
                ]
                mj.mj_step(self.model, self.data)

    def state(self, frame=False):
        x, y, yaw = self.pose()
        result = dict(
            ok=True,
            running=True,
            paused=self.paused,
            x=x,
            y=y,
            yaw=yaw,
            goal=self.goal,
            time=self.data.time - self.start,
            bounds=self.bounds,
            scene="library" if self.sim else "indoor",
            obstacles=self.boxes,
            renderer="filament",
            backend=self.renderer.api,
            device=self.device,
            gpuUUID=os.environ["CUDA_VISIBLE_DEVICES"],
            width=960,
            height=540,
        )
        if frame:
            pixels = self.renderer.render(self.data, "head_camera")
            out = io.BytesIO()
            Image.fromarray(pixels).save(out, "JPEG", quality=93, subsampling=0)
            result["image"] = base64.b64encode(out.getvalue()).decode()
        return result


def serve(request):
    world = World(request)
    with socket.socket(socket.AF_UNIX) as server:
        Path(SOCKET).unlink(missing_ok=True)
        server.bind(SOCKET)
        server.listen(8)
        try:
            now = time.monotonic()
            while True:
                now = max(now, time.monotonic() - 0.2)
                while now <= time.monotonic():
                    if not world.paused:
                        world.tick()
                    now += 0.02
                server.settimeout(max(0.001, now - time.monotonic()))
                try:
                    conn, _ = server.accept()
                except socket.timeout:
                    continue
                with conn:
                    conn.settimeout(2)
                    try:
                        action, args = json.loads(conn.makefile("rb").readline(65536))
                        if action == "sim.stop":
                            conn.sendall(b'{"ok":true,"running":false}')
                            return
                        if action == "sim.goal":
                            x, y = args.get("goal", [args.get("x"), args.get("y")])
                            world.plan(float(x), float(y))
                        elif action == "sim.reset":
                            old = world
                            world = World(request)
                            old.close()
                            now = time.monotonic()
                        elif action in ("sim.pause", "sim.resume"):
                            world.paused = action == "sim.pause"
                        elif action not in ("sim.start", "sim.status", "sim.frame"):
                            raise ValueError("unknown simulation action")
                        reply = world.state(action == "sim.frame")
                    except Exception as exc:
                        reply = dict(ok=False, error=str(exc))
                    try:
                        conn.sendall(json.dumps(reply, allow_nan=False).encode())
                    except OSError:
                        pass
        finally:
            Path(SOCKET).unlink(missing_ok=True)
            world.close()


def rpc(action, args):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(45)
        try:
            client.connect(SOCKET)
        except (FileNotFoundError, ConnectionRefusedError):
            return None
        client.sendall(json.dumps([action, args]).encode() + b"\n")
        return json.load(client.makefile("rb"))


def main(action, args):
    with (ROOT / "simulation.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        reply = rpc(action, args)
        if reply is not None:
            if action == "sim.stop":
                for _ in range(100):
                    if not Path(SOCKET).exists():
                        break
                    time.sleep(0.01)
            return reply
        if action in ("sim.status", "sim.stop"):
            return dict(ok=True, running=False)
        if action != "sim.start":
            raise ValueError("simulation not running")
        python = Path(args.get("simPython") or "~/.venvs/embodiedosworld/bin/python").expanduser()
        if not python.is_absolute() or not python.is_file():
            raise ValueError("simPython must point to a Python interpreter")
        # CUDA visibility alone does not constrain Vulkan. Restrict the ICD
        # and reject multi-GPU hosts until explicit Vulkan selection exists.
        devices = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"], text=True
        ).splitlines()
        if len(devices) != 1 or not devices[0].startswith("GPU-"):
            raise RuntimeError("A single NVIDIA GPU is required")
        icd = "/usr/share/vulkan/icd.d/nvidia_icd.json"
        if not Path(icd).is_file():
            raise RuntimeError(f"Missing NVIDIA Vulkan driver manifest {icd}")
        log = ROOT / "simulation.log"
        with log.open("wb") as output:
            proc = subprocess.Popen(
                [
                    str(python),
                    "-B",
                    str(Path(__file__).resolve()),
                    "--serve",
                    json.dumps({"scene": args.get("scene")}),
                ],
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=output,
                start_new_session=True,
                cwd=ROOT,
                env=dict(
                    os.environ,
                    MUJOCO_GL="egl",
                    PYOPENGL_PLATFORM="egl",
                    LIBGL_ALWAYS_SOFTWARE="0",
                    EOW_FILAMENT_API="vulkan",
                    VK_DRIVER_FILES=icd,
                    VK_ICD_FILENAMES=icd,
                    CUDA_VISIBLE_DEVICES=devices[0],
                    OPENBLAS_NUM_THREADS="1",
                ),
            )
        for _ in range(900):
            if proc.poll() is not None:
                raise RuntimeError(log.read_text(errors="replace")[-600:])
            reply = rpc("sim.status", {})
            if reply:
                return reply
            time.sleep(0.05)
        proc.terminate()
        raise TimeoutError(f"simulation startup timed out, see {log}")


if __name__ == "__main__":
    os.umask(0o077)
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    if sys.argv[1:] and sys.argv[1] == "--serve":
        import mujoco as mj
        from PIL import Image

        serve(json.loads(sys.argv[2]))
    else:
        try:
            print(json.dumps(main(sys.argv[1], json.loads(sys.stdin.read() or "{}"))))
        except Exception as exc:
            print(json.dumps(dict(ok=False, error=str(exc))))
