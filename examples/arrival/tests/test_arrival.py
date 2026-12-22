import unittest

from arrival.logic import arrived


class ArrivalTests(unittest.TestCase):
    def test_inclusive_boundary(self):
        self.assertIs(arrived(-1, 6, 2, 2, 5), True)

    def test_outside_circle_inside_bounding_box(self):
        self.assertIs(arrived(1, 1, 0, 0, 1.1), False)

    def test_inside_with_fractional_metres(self):
        self.assertIs(arrived(0.2, -0.3, 0, 0, 0.4), True)

    def test_zero_tolerance(self):
        self.assertIs(arrived(2, 3, 2, 3, 0), True)
        self.assertIs(arrived(2, 3.001, 2, 3, 0), False)

    def test_negative_tolerance(self):
        with self.assertRaises(ValueError):
            arrived(0, 0, 0, 0, -0.1)
