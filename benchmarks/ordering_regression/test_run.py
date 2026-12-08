from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "validation" / "within_order_benchmark_2026-11-30" / "baseline"
RUNNER = Path(__file__).with_name("run.py")


class WorkerTest(unittest.TestCase):
    def test_frozen_source_smoke_measures_public_png_export(self):
        with tempfile.TemporaryDirectory() as path:
            output = Path(path) / "smoke"
            result = subprocess.run(
                [sys.executable, str(RUNNER), "preflight", "--cases", "bounds-99", "--output", str(output)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            row = json.loads((output / "preflight.jsonl").read_text())
            self.assertEqual(Path(row["package_file"]), BASE / "tilesig" / "__init__.py")
            self.assertEqual(row["status"], "ok")
            self.assertEqual(row["shape"], [99, 99])
            self.assertEqual(row["format"], "png")
            self.assertEqual(len(row["output_sha256"]), 64)
            self.assertEqual(row["resolved_raster_reducer"], "False")
            self.assertGreater(row["output_bytes"], 0)
            self.assertGreater(row["prepare_s"], 0)
            self.assertGreater(row["layout_s"], 0)
            self.assertGreater(row["export_s"], 0)
            self.assertGreater(row["reuse_s"], 0)
            self.assertGreaterEqual(row["peak_rss_mib"], row["rss_after_input_mib"])
            self.assertAlmostEqual(
                row["total_s"], row["prepare_s"] + row["layout_s"] + row["export_s"], places=6
            )


if __name__ == "__main__":
    unittest.main()
