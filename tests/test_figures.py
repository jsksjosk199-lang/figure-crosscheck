import importlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "skills/figure-crosscheck/scripts/figure_crosscheck.py"
sys.path.insert(0, str(SCRIPT.parent))
app = importlib.import_module("figure_crosscheck")


class FigureTests(unittest.TestCase):
    def test_public_example_reports_source_and_tolerance(self):
        run = subprocess.run(
            [sys.executable, str(SCRIPT), "examples/report.md", "examples/figures.json",
             "--root", "examples", "--format", "json"],
            cwd=REPO, capture_output=True, text=True, check=False,
        )
        self.assertEqual(run.returncode, 1, run.stderr)
        figures = json.loads(run.stdout)["figures"]
        self.assertEqual(figures[0]["status"], "passed")
        self.assertEqual(figures[1]["line"], 4)
        self.assertEqual(figures[1]["source"], "metrics.csv:3 (value)")
        self.assertEqual(figures[1]["delta"], "0.40700")

    def test_rounded_margin_passes_and_fenced_marker_is_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            article = Path(directory) / "test.md"
            article.write_text(
                "```markdown\n88 <!-- figure:unknown -->\n```\n1,200 <!-- figure:signups -->\n"
                "38.8% <!-- figure:margin -->\n",
                encoding="utf-8",
            )
            examples = REPO / "examples"
            result = app.compare(examples, article, examples / "figures.json")
            self.assertEqual([item["status"] for item in result], ["passed", "passed"])

    def test_invalid_display_literal_and_escape(self):
        self.assertIsNone(app.DISPLAY.search("1234,500"))
        self.assertIsNone(app.DISPLAY.search("value 10.2.3"))
        with self.assertRaises(ValueError):
            app.safe_csv(REPO, "../metrics.csv")
