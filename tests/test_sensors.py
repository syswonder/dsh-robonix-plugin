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
    model = mujoco.MjModel.from_xml_string(xml + "</body></worldbody></mujoco>")
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data, boxes


class FixtureWorld(sim.World):
    def __init__(self):
        self.paused=False
        self.manual=None
        self.route=[]
        self.scene=self.robot='fixture'
        self.lift=self.sim=None
        self.level=0.
        self.model,self.data,self.boxes=indoor()
        self.bounds=[-4,-3,4,3]
        self.base=self.data.body('base_link')
        self.start=self.data.time
        self.goal=[0,0]
        self.size=(0,0)
        self.cameras=[]
        self.fast=True
        self.grid()

    def drive(self,v,w):
        yaw=self.pose()[2]
        for _ in range(4):
            self.data.qvel[:] = [
                v * math.cos(yaw),
                v * math.sin(yaw),
                w,
                (v - 0.21 * w) / 0.11,
                (v + 0.21 * w) / 0.11,
            ]
            mujoco.mj_step(self.model, self.data)

@unittest.skipUnless(mujoco, "requires MuJoCo")
class SensorTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sim, "mj", mujoco, create=True))
        self.enterContext(patch.object(sim.World, "init_renderer", lambda world: None))
        self.world = FixtureWorld()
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
