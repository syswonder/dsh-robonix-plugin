"""Run with SIM_PYTHON pointing to the EOW Filament environment."""

import base64
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "remote/simulation.py"
PYTHON = Path(os.getenv("SIM_PYTHON", "")).expanduser()


def call(action, **args):
    raw = subprocess.check_output(
        [sys.executable, str(SCRIPT), "sim." + action],
        input=json.dumps(args),
        text=True,
        env=dict(os.environ, ROBONIX_SIM_TEST="1"),
        timeout=55,
    )
    return json.loads(raw)


@unittest.skipUnless(PYTHON.is_file(), "set SIM_PYTHON to a MuJoCo interpreter")
class SimulationTest(unittest.TestCase):
    def exercise(self, scene):
        self.assertFalse(call("status")["running"])
        self.addCleanup(call, "stop")
        start = call("start", sceneName=scene, sceneSpec={"schema":"scene.v1","ground":"paving","blocks":[]},
                     robot=scene, simPython=str(PYTHON))
        self.assertTrue(start["ok"], start)
        self.assertEqual(start["scene"], scene)
        self.assertEqual(start["renderer"], "filament")
        self.assertEqual(start["backend"], "vulkan")
        self.assertIn("NVIDIA", start["device"])
        self.assertTrue(start["gpuUUID"].startswith("GPU-"))
        self.assertFalse(call("goal", x=100, y=0)["ok"])
        self.assertEqual(call("goal", x=1, y=0)["goal"], [1, 0])
        time.sleep(0.65)
        paused = call("pause")
        self.assertGreater(paused["x"], 0.12)
        frame = call("frame")
        self.assertEqual(frame["time"], paused["time"])
        jpeg = base64.b64decode(frame["image"], validate=True)
        self.assertTrue(jpeg.startswith(b"\xff\xd8"))
        # Baseline JPEG frame header stores height and width in big endian.
        offset = jpeg.index(b"\xff\xc0") + 5
        self.assertEqual(jpeg[offset:offset + 4], b"\x04\x38\x07\x80")
        self.assertFalse(call("resume")["paused"])
        reset = call("reset")
        self.assertLess(abs(reset["x"]), 0.01)
        self.assertIn("image", call("frame"))
        self.assertFalse(call("stop")["running"])

    def test_twilight_route(self):
        self.assertFalse(call("status")["running"])
        self.addCleanup(call, "stop")
        example = SCRIPT.parents[1] / "examples/twilight"
        scene = json.loads((example / "scene.json").read_text())
        state = call("start", simPython=str(PYTHON), robot="tiago", scene="custom", sceneSpec=scene)
        self.assertTrue(state["ok"], state)
        self.assertEqual(state["light"]["phase"], "twilight")
        self.assertIn("image", call("frame"))
        for step in json.loads((example / "route.json").read_text()):
            state = call("goal", **step)
            deadline = time.monotonic() + 40
            while True:
                self.assertTrue(state["ok"], state)
                if "goal" in step:
                    if math.dist((state["x"], state["y"]), step["goal"]) < 0.05:
                        break
                elif state["lift"] == dict(floor=step["liftFloor"], moving=False, door="open"):
                    break
                self.assertLess(time.monotonic(), deadline, step)
                time.sleep(0.1)
                state = call("status")
        self.assertAlmostEqual(state["z"], 3.4, delta=0.03)
        self.assertIn("image", call("frame"))

    def test_controls(self):
        self.assertFalse(call("status")["running"])
        scene = json.loads((SCRIPT.parents[1]/"examples/twilight/scene.json").read_text())
        start = call("start", scene="custom", sceneSpec=scene, fast=True, robot="go2", simPython=str(PYTHON))
        self.assertTrue(start["ok"],start)
        self.addCleanup(call, "stop")
        self.assertEqual(start["robot"],"go2")
        self.assertFalse(call("start",scene="indoor")["ok"])
        self.assertFalse(call("place",x=300,y=0,yaw=0)["ok"])
        self.assertTrue(call("pause")["ok"])
        self.assertTrue(call("place",x=.5,y=0,yaw=.1)["ok"])
        first = call("frame")
        self.assertEqual((first["width"], first["height"]), (1280, 720))
        self.assertEqual(len(first["viewPose"]), 5)
        fly = call("frame",fly=[-2,-1,1,.4,0])
        self.assertNotEqual(first["image"],fly["image"])
        self.assertAlmostEqual(fly["x"],.5,places=2)
        self.assertAlmostEqual(fly["yaw"],.1,places=2)
        self.assertTrue(call("resume")["ok"])
        for _ in range(24):
            self.assertTrue(call("frame",drive=[.35,0])["ok"])
        time.sleep(1)
        stopped = call("status")
        self.assertGreater(stopped["x"],.54)
        time.sleep(.6)
        self.assertLess(abs(call("status")["x"]-stopped["x"]),.06)
        self.assertLess(abs(call("reset")["x"]),.1)

    def test_mobile(self):
        self.exercise("tiago")

    def test_catalog(self):
        result=call("catalog",simPython=str(PYTHON))
        self.assertIn("tiago",result["robots"])
        self.assertIn("go2",result["robots"])


if __name__ == "__main__":
    unittest.main()
