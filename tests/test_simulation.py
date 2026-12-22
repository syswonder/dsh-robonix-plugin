"""Run with SIM_PYTHON pointing to the EOW Filament environment."""

import base64
import json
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
        start = call("start", scene=None if scene == "library" else scene, simPython=str(PYTHON))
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
        self.assertEqual(jpeg[offset:offset + 4], b"\x02\x1c\x03\xc0")
        self.assertFalse(call("resume")["paused"])
        reset = call("reset")
        self.assertLess(abs(reset["x"]), 0.01)
        self.assertIn("image", call("frame"))
        self.assertFalse(call("stop")["running"])

    def test_indoor(self):
        self.exercise("indoor")

    @unittest.skipUnless(
        (PYTHON.parent.parent.parent / "examples/ros2/library.json").exists(),
        "EOW checkout required",
    )
    def test_library(self):
        self.exercise("library")


if __name__ == "__main__":
    unittest.main()
