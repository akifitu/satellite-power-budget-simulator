"""Regression tests for the satellite power budget simulator project."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import unittest

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from power_budget_simulator.cli import run
from power_budget_simulator.data import load_dataset
from power_budget_simulator.simulate import simulate_dataset


DATA_DIR = ROOT / "data"


class PowerBudgetTests(unittest.TestCase):
    def test_clean_dataset_passes_and_payload_intensive_has_worst_soc(self) -> None:
        result = simulate_dataset(load_dataset(DATA_DIR))
        self.assertEqual(result.errors, [])
        self.assertEqual(result.summary["failing_count"], 0)
        self.assertEqual(result.summary["worst_scenario_id"], "payload_intensive")

    def test_invalid_segment_duration_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            sandbox = Path(temp_dir) / "data"
            shutil.copytree(DATA_DIR, sandbox)
            scenarios_path = sandbox / "scenarios.json"
            scenarios = json.loads(scenarios_path.read_text(encoding="utf-8"))
            scenarios[0]["sunlight_segments"][0]["duration_min"] = 9
            scenarios_path.write_text(json.dumps(scenarios, indent=2) + "\n", encoding="utf-8")

            result = simulate_dataset(load_dataset(sandbox))
            self.assertTrue(any("durations must sum" in message for message in result.errors))

    def test_cli_exports_reports(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            export_dir = Path(temp_dir) / "reports"
            exit_code = run(["simulate", "--data-dir", str(DATA_DIR), "--export-dir", str(export_dir)])
            self.assertEqual(exit_code, 0)
            self.assertTrue((export_dir / "power-budget-summary.md").exists())
            self.assertTrue((export_dir / "scenario-summary.csv").exists())
            self.assertTrue((export_dir / "timeline.csv").exists())
            self.assertTrue((export_dir / "low-margin-events.csv").exists())
            self.assertTrue((export_dir / "power-budget-dashboard.html").exists())


if __name__ == "__main__":
    unittest.main()

