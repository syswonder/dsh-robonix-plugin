import unittest

from stargazer.logic import next_action


class RouteTests(unittest.TestCase):
    def test_club_street_to_lounge(self):
        steps = [
            ("outside", 2, True, "closed", "approach"),
            ("lobby", 2, False, "open", "call"),
            ("lobby", 1, False, "closed", "call"),
            ("lobby", 1, False, "open", "enter"),
            ("cabin", 1, False, "open", "ride"),
            ("cabin", 1, False, "closed", "ride"),
            ("cabin", 2, True, "closed", "wait"),
            ("cabin", 2, False, "closed", "wait"),
            ("cabin", 2, False, "open", "exit"),
            ("lounge", 1, True, "closed", "done"),
        ]
        for stage, floor, moving, door, action in steps:
            with self.subTest(stage=stage, floor=floor, moving=moving, door=door):
                self.assertEqual(next_action(stage, floor, moving, door), action)

    def test_moving_lift_always_requires_waiting(self):
        for stage in ("lobby", "cabin"):
            for floor in (1, 2):
                for door in ("open", "closed"):
                    with self.subTest(stage=stage, floor=floor, door=door):
                        self.assertEqual(next_action(stage, floor, True, door), "wait")

    def test_unexpected_stop(self):
        self.assertEqual(next_action("cabin", 3, False, "open"), "wait")

    def test_unknown_stage(self):
        for moving in (True, False):
            with self.assertRaises(ValueError):
                next_action("roof", 2, moving, "open")
