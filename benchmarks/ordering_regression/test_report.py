import unittest

from report import summarize_pair
from run import load_cases, schedule, select_cases


def samples(total, peak):
    return [{
        "repeat": repeat, "total_s": elapsed, "peak_rss_mib": rss,
        "order": "order", "fixture_sha256": "fixture", "status": "ok",
    } for repeat, (elapsed, rss) in enumerate(zip(total, peak), start=1)]


class ReportTest(unittest.TestCase):
    def test_time_and_rss_require_both_thresholds(self):
        old = samples([0.40] * 5, [300] * 5)
        new = samples([0.46] * 5, [335] * 5)
        result = summarize_pair(old, new, "total_s")
        self.assertTrue(result["investigate"])
        self.assertAlmostEqual(result["difference"], 0.06)
        memory = summarize_pair(old, new, "peak_rss_mib")
        self.assertFalse(memory["investigate"])
        self.assertAlmostEqual(memory["ratio"], 335 / 300)

    def test_incomplete_pair_is_rejected(self):
        old = samples([0.40] * 5, [300] * 5)
        new = samples([0.46] * 4, [335] * 4)
        with self.assertRaisesRegex(ValueError, "same repeat IDs"):
            summarize_pair(old, new, "total_s")

    def test_interquartile_range_excludes_extrema(self):
        old = samples([1, 2, 3, 4, 90], [300] * 5)
        new = samples([1, 2, 3, 4, 100], [300] * 5)
        result = summarize_pair(old, new, "total_s")
        self.assertEqual((result["baseline_q1"], result["baseline_median"], result["baseline_q3"]), (2, 3, 4))
        self.assertEqual(result["difference"], 0)

    def test_schedule_reverses_the_baseline_and_candidate_order(self):
        case = load_cases()["bounds-99"]
        variants = [(repeat, variant) for _, _, variant, repeat in schedule([case], "paired", 2)]
        self.assertEqual(variants, [
            (0, "default-old"), (0, "default-new"),
            (1, "default-new"), (1, "default-old"),
            (2, "default-old"), (2, "default-new"),
        ])

    def test_candidate_preflight_uses_only_one_warmup(self):
        case = load_cases()["bounds-99"]
        self.assertEqual([(version, repeat) for _, version, _, repeat in
                          schedule([case], "candidate-preflight", 5)], [("new", 0)])

    def test_targeted_repeat_keeps_only_requested_comparisons(self):
        source = load_cases()
        selected = select_cases(source, "manual-both,numeric-wide", "within,default")
        self.assertEqual([case["comparisons"] for case in selected], [["default", "within"], ["default"]])
        self.assertIn("parity", source["manual-both"]["comparisons"])


if __name__ == "__main__":
    unittest.main()
