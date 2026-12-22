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

ROOT = Path(__file__).resolve().parent / ".world"
HEADLESS = os.environ.get("EOS_HEADLESS") == "1"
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


def custom_scene(spec):
    # EOW also accepts Python block paths. Restrict input before calling EOW.
    if not isinstance(spec, dict) or spec.keys() - {"schema", "ground", "room", "light", "blocks", "camera"}:
        raise ValueError("Expected inline scene.v1 room or ground")
    allowed = {"building", "road", "plant", "sofa", "coffee_table", "side_table",
               "desk", "book", "counter", "cup", "mug", "open_shelf", "workstation",
               "tree", "bench", "cafe", "apartments", "street_lamp", "hedge",
               "garden_table", "planter_box", "vending_machine", "armchair"}
    blocks = spec.get("blocks")
    if not isinstance(blocks, list) or len(blocks) > 64:
        raise ValueError("Expected up to 64 built-in blocks")
    for item in blocks:
        if not isinstance(item, dict) or item.get("block") not in allowed:
            raise ValueError("Only approved built-in blocks are allowed")
        if "options" in item and item["block"] != "building":
            raise ValueError("Only building supports options in custom scenes")
    if len(json.dumps(spec, allow_nan=False)) > 32768:
        raise ValueError("Scene too large")
    from embodiedosworld.scenes.files import read
    return read(spec)


def obstacles(model, data, bounds, level=0., custom=False, base="base_link"):
    # World-space projections of physical furniture and walls, excluding the robot.
    root = model.body_rootid[model.body(base).id]
    boxes = set()
    for i in range(model.ngeom):
        if model.body_rootid[model.geom_bodyid[i]] == root:
            continue
        if not (model.geom_contype[i] or model.geom_conaffinity[i]):
            continue
        body = model.body(model.geom_bodyid[i]).name
        if custom and (":leaf_" in body or "_door_" in body):
            continue  # Sliding doors are dynamic, not static walls.
        rot = data.geom_xmat[i].reshape(3, 3)
        x, y, z = data.geom_xpos[i] + rot @ model.geom_aabb[i, :3]
        w, h, k = abs(rot) @ model.geom_aabb[i, 3:]
        if (
            z + k > level + 0.08
            and z - k < level + 1.25
            and x + w > bounds[0]
            and x - w < bounds[2]
            and y + h > bounds[1]
            and y - h < bounds[3]
        ):
            boxes.add(tuple(round(float(v), 3) for v in (x, y, w * 2, h * 2)))
    return sorted(boxes)


class World:
    def __init__(self, request):
        self.sim = None
        self.paused = False
        self.manual = None
        self.route = []
        scene = request.get("scene") or "auto"
        if scene not in ("auto", "library", "indoor", "custom"):
            raise ValueError("scene must be auto, library, custom or indoor")
        self.robot = request.get("robot") or ("indoor" if scene == "indoor" else "tiago")
        if self.robot != ("indoor" if scene == "indoor" else "tiago") and not (self.robot == "go2" and scene == "custom"):
            raise ValueError("Go2 requires twilight or a custom scene")
        self.scene = "library" if scene == "auto" else scene
        self.preset = "twilight" if scene == "custom" and request.get("preset") == "twilight" else None
        self.lift = None
        self.level = 0.
        if scene != "indoor":
            import embodiedosworld
            from embodiedosworld.simulation import Simulation

            path = Path(embodiedosworld.__file__).resolve().parents[2] / "examples/ros2/library.json"
            if scene == "custom":
                path = custom_scene(request.get("sceneSpec"))
            self.sim = Simulation(self.robot, scene=path)
            self.sim.step(1000)
            self.model, self.data = self.sim.model, self.sim.data
            self.bounds = [-3.5, -2, 9.5, 6.4]
            if scene == "custom":
                room = path.get("room", {"x": [-5, 10], "y": [-5, 8]})
                self.bounds = [room["x"][0], room["y"][0], room["x"][1], room["y"][1]]
                for name, part in self.sim.blocks.parts.items():
                    if name.endswith(":elevator"):
                        self.lift = part
                        self.car = self.data.body(name + ":car")
                        break
            self.boxes = obstacles(self.model, self.data, self.bounds, custom=scene == "custom", base=self.sim.robot.base)
        else:
            self.model, self.data, self.boxes = indoor()
            self.bounds = [-4, -3, 4, 3]
        self.fast = request.get("fast") is True
        self.size = (960, 540) if self.fast else (1280, 720)
        self.renderer = None
        self.device = "CPU"
        if HEADLESS:
            self.size = (0, 0)
        else:
            self.init_renderer()
        self.base = self.data.body(self.sim.robot.base if self.sim else "base_link")
        self.start = self.data.time
        self.goal = [0, 0]
        self.grid()

    def init_renderer(self):
        from embodiedosworld.rendering.filament import Filament

        info = subprocess.check_output(["vulkaninfo", "--summary"], text=True)
        fields = [[part.strip() for part in line.split("=", 1)] for line in info.splitlines() if "=" in line]
        uuids = ["GPU-" + value for key, value in fields if key == "deviceUUID"]
        if uuids != [os.environ["CUDA_VISIBLE_DEVICES"]]:
            raise RuntimeError(f"Vulkan GPU mismatch: {uuids}")
        self.device = dict(fields)["deviceName"]
        self.renderer = Filament(self.model, self.data, *self.size, preset="fast")
        # The live feed uses a single exposure. EOW refreshes display settings
        # on a lighting revision, so preserve this choice across updates.
        if self.sim and self.sim.light and (self.sim.light.state or {}).get("phase") == "twilight":
            exposure = 9.6 + float(self.sim.light.state["exposure"]) - 0.83

            class PreviewDisplay(dict):
                def update(self, *args, **kwargs):
                    super().update(*args, **kwargs)
                    self.update_preview()

                def update_preview(self):
                    self["metering"] = False
                    self["exposure"] = exposure

            display = PreviewDisplay(self.renderer.usd.display)
            display.update_preview()
            self.renderer.usd.display = display
        if self.renderer.api != "vulkan" or "NVIDIA" not in self.device:
            raise RuntimeError(f"Expected NVIDIA Vulkan, got {self.renderer.api} {self.renderer.device}")

    def grid(self):
        a, b, c, d = self.bounds
        self.cells = {
            (i, j)
            for i in range(math.floor(a*5), math.ceil(c*5))
            for j in range(math.floor(b*5), math.ceil(d*5))
            if self.free(i / 5, j / 5)
        }

    def close(self):
        self.renderer = None
        if self.sim:
            self.sim.close()

    def free(self, x, y):
        a, b, c, d = self.bounds
        r = 0.38 if self.scene == "library" else 0.32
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

    def scan(self):
        """Horizontal ranges in metres, forward first, CCW every 2 degrees."""
        import numpy as np

        n = 180
        x, y, yaw = self.pose()
        origin = np.array([x, y, self.base.xpos[2] + .15])
        angles = yaw + np.arange(n) * (math.tau / n)
        rays = np.column_stack((np.cos(angles), np.sin(angles), np.zeros(n)))
        ids = np.empty(n, dtype=np.int32)
        ranges = np.empty(n)
        # bodyexclude alone misses attached wheels, arms and sensors. This
        # worker is single-threaded. Restore render groups before returning.
        groups = self.model.geom_group
        saved = groups.copy()
        roots = self.model.body_rootid
        try:
            groups[:] = roots[self.model.geom_bodyid] == roots[self.base.id]
            mj.mj_multiRay(self.model, self.data, origin, rays.ravel(),
                           np.array([1, 0, 0, 0, 0, 0], dtype=np.uint8),
                           True, -1, ids, ranges, normal=None, nray=n, cutoff=8.)
        finally:
            groups[:] = saved
        return np.where((ranges >= 0) & (ranges < 8), ranges, 8.).tolist()

    def call_lift(self, floor):
        if not self.lift or type(floor) is not int or floor not in self.lift.stops:
            raise ValueError("Unknown elevator stop")
        if math.dist(self.pose()[:2], self.car.xpos[:2]) > 2.6:
            raise ValueError("Approach the lift first")
        self.lift.calls.add((floor, 0))

    def place(self, x, y, yaw):
        if not all(math.isfinite(v) for v in (x, y, yaw)):
            raise ValueError("Invalid pose")
        if self.lift and (self.lift.state["moving"] or self.base.xpos[2] > 1):
            raise ValueError("Reset to the ground floor before placing the robot")
        if not self.free(x, y):
            raise ValueError("Choose an unobstructed point inside the map")
        self.route.clear()
        self.manual = None
        self.goal = [x, y]
        if self.sim:
            self.sim.base.set_velocity(0, 0)
            self.sim.base.place(x, y, yaw)
            root = self.model.body_rootid[self.base.id]
            for i, body in enumerate(self.model.dof_bodyid):
                if self.model.body_rootid[body] == root:
                    self.data.qvel[i] = 0
        else:
            self.data.qpos[:3] = x, y, yaw
            self.data.qvel[:] = 0
        mj.mj_forward(self.model, self.data)

    def steer(self, drive):
        v, w = drive
        if not (abs(v) <= .4 and abs(w) <= 1):
            raise ValueError("Invalid velocity")
        if (v or w) and (self.paused or (self.lift and self.lift.state["moving"])):
            raise ValueError("Cannot drive while paused or riding")
        self.route.clear()
        self.goal = list(self.pose()[:2])
        self.manual = (v, w, time.monotonic() + .30) if v or w else None

    def plan(self, x, y):
        self.manual = None
        if self.lift:
            if self.lift.state["moving"]:
                raise ValueError("Wait for the elevator to stop")
            self.level = round(float(self.base.xpos[2]) / self.lift.story) * self.lift.story
            self.boxes = obstacles(self.model, self.data, self.bounds, self.level, True, self.sim.robot.base)
            self.grid()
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
        if self.manual:
            if time.monotonic() < self.manual[2] and not (self.lift and self.lift.state["moving"]):
                v, w = self.manual[:2]
            else:
                self.manual = None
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

    def state(self, frame=False, camera="auto", fly=None):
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
            scene=self.scene, robot=self.robot,
            preset=self.preset,
            z=float(self.base.xpos[2]),
            lift=self.lift.state if self.lift else None,
            light=self.sim.light.state if self.sim else None,
            obstacles=self.boxes,
            renderer="none" if HEADLESS else "filament",
            backend="cpu" if HEADLESS else self.renderer.api,
            device=self.device,
            gpuUUID=None if HEADLESS else os.environ["CUDA_VISIBLE_DEVICES"],
            width=self.size[0],
            height=self.size[1],
        )
        if frame:
            if HEADLESS:
                raise ValueError("Frames unavailable in headless mode")
            if camera == "auto":
                camera = "observer" if self.preset and x < 1.55 else "head_camera"
            if camera not in ("head_camera", "observer"):
                raise ValueError("Expected auto, observer or head_camera")
            result["camera"] = camera
            # Initialize the free view from the actual active camera.
            i = self.model.camera(camera).id
            pos, mat = self.data.cam_xpos[i], self.data.cam_xmat[i]
            if fly is None:
                result["viewPose"] = [*pos.tolist(), math.atan2(-mat[5], -mat[2]),
                                      math.asin(max(-1., min(1., -mat[8])))]
                pixels = self.renderer.render(self.data, camera)
            else:
                x, y, z, yaw, pitch = fly
                if not all(math.isfinite(t) and abs(t) <= 1000 for t in fly):
                    raise ValueError("Invalid camera pose")
                old = pos.copy(), mat.copy()
                c, s = math.cos(yaw), math.sin(yaw)
                a, b = math.cos(pitch), math.sin(pitch)
                try:
                    pos[:] = x, y, z
                    mat[:] = [s, -c*b, -c*a, -c, -s*b, -s*a, 0, a, -b]
                    pixels = self.renderer.render(self.data, camera)
                finally:
                    pos[:], mat[:] = old
            out = io.BytesIO()
            Image.fromarray(pixels).save(out, "JPEG", quality=77 if self.fast else 84, subsampling=2)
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
                    now += (20 if world.sim else 4) * world.model.opt.timestep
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
                        if action == "sim.goal" and "liftFloor" in args:
                            world.call_lift(args["liftFloor"])
                        elif action == "sim.goal":
                            x, y = args.get("goal", [args.get("x"), args.get("y")])
                            world.plan(float(x), float(y))
                        elif action == "sim.place":
                            world.place(args["x"], args["y"], args["yaw"])
                        elif action == "sim.reset":
                            old = world
                            world = World(request)
                            old.close()
                            now = time.monotonic()
                        elif action in ("sim.pause", "sim.resume"):
                            world.manual = None
                            world.paused = action == "sim.pause"
                        elif action == "sim.lift":
                            world.call_lift(args["floor"])
                        elif action == "sim.twist":
                            drive = args.get("drive") if isinstance(args, dict) else None
                            if (not isinstance(drive, list) or len(drive) != 2
                                    or set(args) != {"drive"}
                                    or any(type(v) not in (int, float) for v in drive)):
                                raise ValueError("Expected drive=[linear, angular]")
                            world.steer(drive)
                        elif action == "sim.sense":
                            if args != {}:
                                raise ValueError("sim.sense takes no arguments")
                        elif action not in ("sim.start", "sim.status", "sim.frame"):
                            raise ValueError("unknown simulation action")
                        if action == "sim.frame" and "drive" in args:
                            world.steer(args["drive"])
                        reply = world.state(action == "sim.frame", args.get("camera", "auto"), args.get("fly"))
                        if action == "sim.sense":
                            reply["scan"] = world.scan()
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
    if action in ("sim.sense", "sim.twist", "sim.lift"):
        raise ValueError("Internal simulation action")
    with (ROOT / "simulation.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if action == "sim.start" and rpc("sim.status", {}):
            raise ValueError("Stop the running scene before switching")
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
        env = dict(os.environ, OPENBLAS_NUM_THREADS="1")
        if HEADLESS:
            env.update(MUJOCO_GL="disable", CUDA_VISIBLE_DEVICES="")
        else:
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
            env.update(
                MUJOCO_GL="egl",
                PYOPENGL_PLATFORM="egl",
                LIBGL_ALWAYS_SOFTWARE="0",
                EOW_FILAMENT_API="vulkan",
                VK_DRIVER_FILES=icd,
                VK_ICD_FILENAMES=icd,
                CUDA_VISIBLE_DEVICES=devices[0],
            )
        log = ROOT / "simulation.log"
        with log.open("wb") as output:
            proc = subprocess.Popen(
                [
                    str(python),
                    "-B",
                    str(Path(__file__).resolve()),
                    "--serve",
                    json.dumps({k: args.get(k) for k in ("scene", "sceneSpec", "preset", "robot", "fast")}),
                ],
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=output,
                start_new_session=True,
                cwd=ROOT,
                env=env,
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
        if not HEADLESS:
            from PIL import Image

        serve(json.loads(sys.argv[2]))
    else:
        try:
            print(json.dumps(main(sys.argv[1], json.loads(sys.stdin.read() or "{}"))))
        except Exception as exc:
            print(json.dumps(dict(ok=False, error=str(exc))))
