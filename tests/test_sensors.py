"""CPU-only MuJoCo checks. Run from the repository with python -m unittest tests.test_sensors."""
import math
import os
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from remote import simulation as sim

try:
    import mujoco
except ImportError:
    mujoco = None


@unittest.skipUnless(mujoco, "requires MuJoCo")
class SensorTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sim, "mj", mujoco, create=True))
        self.enterContext(patch.object(sim.World, "init_renderer", lambda world: None))
        self.world = sim.World({"scene": "indoor"})
        self.world.renderer = SimpleNamespace(api="test")
        self.world.device = "test"

    def test_scan(self):
        w = self.world
        w.place(.5, 0, math.pi / 2)
        w.model.geom_group[:] = 3
        scan = w.scan()
        self.assertEqual(len(scan), 180)
        for distance, expected in zip(scan[::45], (2.95, 4.45, 2.95, 3.45)):
            self.assertAlmostEqual(distance, expected)
        self.assertTrue((w.model.geom_group == 3).all())
        # Cast through both wheels and the chassis, with all walls hidden.
        w.base.xpos[2] = .11 - .15
        w.model.geom_rgba[w.model.geom_bodyid == 0, 3] = 0
        self.assertEqual(w.scan(), [8.] * 180)

    def test_watchdog(self):
        with patch.object(sim.time, "monotonic", return_value=0) as clock:
            self.world.steer([.25, .2])
            self.world.tick()
            self.assertGreater(self.world.pose()[0], 0)
            clock.return_value = .31
            self.world.tick()
            self.assertIsNone(self.world.manual)
            self.assertAlmostEqual(self.world.data.qvel[0], 0)

    def test_socket(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(sim, "SOCKET", folder + "/test.sock"))
        self.enterContext(patch.dict(os.environ, CUDA_VISIBLE_DEVICES=""))
        self.enterContext(patch.object(sim, "World", return_value=self.world))
        worker = threading.Thread(target=sim.serve, args=({},), daemon=True)
        worker.start()
        try:
            for _ in range(100):
                if sim.rpc("sim.status", {}):
                    break
                time.sleep(.01)
            reply = sim.rpc("sim.sense", {})
            self.assertEqual(len(reply["scan"]), 180)
            self.assertNotIn("image", reply)
            self.assertNotIn("scan", sim.rpc("sim.status", {}))
            for drive in ([0], [True, 0], [0, "1"], [.41, 0], [0, -2], [math.nan, 0]):
                self.assertFalse(sim.rpc("sim.twist", {"drive": drive})["ok"])
            command = {"drive": [.2, .3]}
            self.assertFalse(sim.rpc("sim.sense", command)["ok"])
            self.assertTrue(sim.rpc("sim.twist", command)["ok"])
            self.assertEqual(self.world.manual[:2], (.2, .3))
            sim.rpc("sim.pause", {})
            self.assertFalse(sim.rpc("sim.twist", command)["ok"])
            for action in ("sim.sense", "sim.twist"):
                with self.assertRaises(ValueError):
                    sim.main(action, {})
        finally:
            sim.rpc("sim.stop", {})
            worker.join(2)
