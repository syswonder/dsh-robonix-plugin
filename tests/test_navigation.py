"""Offline closed-loop checks with an ideal velocity-controlled base."""
import json
import math
import unittest
from unittest.mock import patch

from kit.navigation import navigation


class Base:
    def __init__(self):
        self.state = dict(x=0., y=0., yaw=0., z=.4, scan=[8.] * 180, lift=None)
        self.commands = []

    def sense(self):
        return self.state

    def twist(self, v, w):
        self.commands.append((v, w))
        self.state["x"] += .05 * v * math.cos(self.state["yaw"])
        self.state["y"] += .05 * v * math.sin(self.state["yaw"])
        self.state["yaw"] += .05 * w


class NavigationTests(unittest.TestCase):
    def setUp(self):
        self.base = Base()
        self.nav = navigation.Navigator(self.base)

    @patch.object(navigation.time, "sleep", return_value=None)
    def test_trip(self, sleep):
        self.nav.navigate(4.6, 0)
        self.nav.navigate(6.6, 0)
        self.base.state.update(z=3.4, lift=dict(floor=1, moving=False, door="open"))
        self.base.commands.clear()
        result = self.nav.navigate(4., 0)
        self.assertLessEqual(result["distance"], .08)
        self.assertEqual(self.base.commands[-1], (0, 0))
        self.assertTrue(all(-.4 <= v <= 0 and abs(w) < .001 for v, w in self.base.commands))
        self.assertLess(len(self.base.commands) * .05, 10)
        self.assertEqual(set(self.nav.snapshot()["floors"]), {"0", "1"})

    @patch.object(navigation.time, "sleep", return_value=None)
    def test_turn(self, sleep):
        self.assertLessEqual(self.nav.navigate(0., 1.)["distance"], .08)
        self.assertTrue(all(abs(v) <= .4 and abs(w) <= 1 for v, w in self.base.commands))
        self.assertEqual(self.base.commands[-1], (0, 0))

    def test_blocked(self):
        for index, target in [(0, 1.), (90, -1.)]:
            self.base.state["scan"][index] = .5
            with self.assertRaisesRegex(RuntimeError, "Obstacle"):
                self.nav.navigate(target, 0.)
            self.base.state["scan"][index] = 8.
        self.assertEqual(self.base.commands, [(0, 0)] * 2)

    def test_timeout(self):
        with patch.object(navigation.time, "monotonic", side_effect=[0., 1.]):
            with self.assertRaises(TimeoutError):
                self.nav.navigate(1., 0., timeout=.5)
        self.assertEqual(self.base.commands, [(0, 0)])

    def test_invalid_measurements(self):
        self.base.state["scan"][0] = float("nan")
        with self.assertRaises(RuntimeError):
            self.nav.navigate(1., 0.)
        self.assertEqual(self.base.commands, [(0, 0)])

    def test_map(self):
        self.base.state.update(yaw=math.pi/2)
        self.base.state["scan"][0] = 1.1
        summary = json.loads(json.dumps(self.nav.observe()))
        self.assertEqual(summary["floors"]["0"]["occupied"], 1)
        self.assertTrue(self.nav._floors["0"][0][0, 5])
        self.base.state["scan"][0] = 8.
        self.assertEqual(self.nav.observe(self.base.state)["floors"]["0"]["occupied"], 0)


if __name__ == "__main__":
    unittest.main()
