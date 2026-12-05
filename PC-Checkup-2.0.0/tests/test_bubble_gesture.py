import unittest

from pc_diagnostics.gestures import is_deliberate_double_click


class BubbleGestureTests(unittest.TestCase):
    def test_single_click_does_not_open(self):
        self.assertFalse(is_deliberate_double_click(None, 1.0, None, (100, 100)))

    def test_double_click_opens(self):
        self.assertTrue(is_deliberate_double_click(1.0, 1.2, (100, 100), (104, 102)))

    def test_drag_distance_does_not_count_as_double_click(self):
        self.assertFalse(is_deliberate_double_click(1.0, 1.2, (100, 100), (140, 125)))

    def test_slow_second_click_does_not_open(self):
        self.assertFalse(is_deliberate_double_click(1.0, 1.6, (100, 100), (100, 100)))


if __name__ == "__main__":
    unittest.main()
