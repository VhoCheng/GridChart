"""Synthetic sanity checks only. Run with python -m unittest -v."""

import unittest

from methods import (Match, b8_residual, contextual_time, paired_label,
                     panel_winner, stable_group)


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.rows = [Match("D", 106 + 60 * i, 0.001) for i in range(9)]

    def test_adjust_local_start(self):
        self.rows[3] = Match("D", 288, 0.01)
        self.assertEqual(contextual_time(self.rows, 3, 100), ("D", 282))
        self.assertIsNone(contextual_time(self.rows, 3, 90))

    def test_conflict_blocks_fallback(self):
        self.rows[3] = Match("D", 290, 0.01, True)
        self.assertIsNone(contextual_time(self.rows, 3, 100))
        self.rows[7:] = [None, None]  # Target and its neighbor cannot vote.
        self.assertEqual(contextual_time(self.rows, 3, 100), ("D", 284))
        self.rows[0] = None
        self.assertIsNone(contextual_time(self.rows, 3, 100))

    def test_rival_cluster(self):
        self.rows += [None] * 6
        self.rows[3:5] = [Match("X", 280, 0.01), Match("X", 340, 0.01)]
        self.assertIsNone(contextual_time(self.rows, 5, 100))


class GroupTests(unittest.TestCase):
    def test_alignment_and_visibility(self):
        a = [0, 1] * 150
        groups = {("A", "B"): a, ("C",): [1.0] * 300}
        q = [0.0] + [0.5] * 299
        self.assertEqual(stable_group(q, groups, 0.001, 10), ("A", "B"))
        q[:100] = [float("nan")] * 100  # Eight blocks, only two in first half.
        self.assertIsNone(stable_group(q, groups, 0.001, 10))

    def test_margin_and_stability(self):
        q = [0.0] * 300
        groups = {("A",): q, ("B",): [1.0] * 300}
        self.assertIsNone(stable_group([0.25] * 300, groups, 1, 30))
        groups[("B",)] = [1.0] + [0.0] * 298 + [1.0]
        self.assertIsNone(stable_group(q, groups, 1, 30))


class PanelTests(unittest.TestCase):
    def test_polynomial_and_translation(self):
        trajectory = [i ** 3 for i in range(120)]
        q, r = trajectory[::2], trajectory[1::2]
        self.assertEqual(b8_residual(q, r), [0] * 112)
        self.assertEqual(b8_residual([x + 7 for x in q], r), [7] * 112)

    def test_shape_tie(self):
        q = [0] * 60
        refs = {"A": q, "B": [5] * 60}
        self.assertEqual(panel_winner(q, refs, 1, centered=False), "A")
        self.assertIsNone(panel_winner(q, refs, 1))

    def test_joint_decision(self):
        q, other = [0] * 60, list(range(60))
        panel = (q, {"A": q, "B": other}, 1)
        self.assertEqual(paired_label(panel, panel), "A")
        self.assertIsNone(paired_label(panel, (q, {"B": q, "A": other}, 1)))


if __name__ == "__main__":
    unittest.main()
