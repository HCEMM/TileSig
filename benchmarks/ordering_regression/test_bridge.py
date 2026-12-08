import unittest

from bridge import order_bridge_runs


class BridgeScheduleTest(unittest.TestCase):
    def test_uses_the_same_options_and_alternates_source_order(self):
        cases = ["bounds-99x101"]
        actual = list(order_bridge_runs(cases, 2))
        self.assertEqual(actual, [
            ("bounds-99x101", "default-new", "candidate_frozen", 0),
            ("bounds-99x101", "default-new", "current_live", 0),
            ("bounds-99x101", "default-new", "current_live", 1),
            ("bounds-99x101", "default-new", "candidate_frozen", 1),
            ("bounds-99x101", "default-new", "candidate_frozen", 2),
            ("bounds-99x101", "default-new", "current_live", 2),
            ("bounds-99x101", "parity-new", "candidate_frozen", 0),
            ("bounds-99x101", "parity-new", "current_live", 0),
            ("bounds-99x101", "parity-new", "current_live", 1),
            ("bounds-99x101", "parity-new", "candidate_frozen", 1),
            ("bounds-99x101", "parity-new", "candidate_frozen", 2),
            ("bounds-99x101", "parity-new", "current_live", 2),
        ])

    def test_bridge_repeat_can_select_only_the_affected_variant(self):
        rows = list(order_bridge_runs(["manual-tall"], 5, variants=("parity-new",)))
        self.assertEqual(len(rows), 12)
        self.assertEqual({variant for _, variant, _, _ in rows}, {"parity-new"})
