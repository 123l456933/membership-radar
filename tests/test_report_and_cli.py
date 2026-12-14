"""Report rendering (Markdown / JSON) and the CLI entry point."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from membership_radar import Offer, StockStatus, render_json, render_markdown, summarize
from membership_radar.cli import main

FIXED_TIME = datetime(2026, 12, 14, 1, 38, tzinfo=timezone.utc)


def sample_summaries():
    return summarize(
        [
            Offer("NovaAI Plus", "Shop B", 16.5, StockStatus.IN_STOCK,
                  "https://example.com/b"),
            Offer("NovaAI Plus", "Shop D", 9.9, StockStatus.SOLD_OUT),
            Offer("NovaAI Plus", "Shop E", 12.0, StockStatus.UNKNOWN),
        ]
    )


class TestMarkdownReport(unittest.TestCase):
    def test_markdown_shows_in_stock_lowest_and_labels(self):
        text = render_markdown(sample_summaries(), generated_at=FIXED_TIME)
        # Headline lowest is the in-stock 16.50, not the sold-out 9.90.
        self.assertIn("¥16.50", text)
        self.assertIn("Shop B", text)
        self.assertIn("1/3", text)  # in-stock merchants / total
        self.assertIn("✅ 有货", text)
        self.assertIn("❓ 库存未核实", text)
        self.assertIn("❌ 售罄", text)
        # Sold-out row appears after the unknown row (sinks to the bottom).
        self.assertLess(text.index("库存未核实"), text.index("❌ 售罄"))


class TestJsonReport(unittest.TestCase):
    def test_json_structure(self):
        payload = json.loads(render_json(sample_summaries(), generated_at=FIXED_TIME))
        self.assertEqual(payload["generated_at"], FIXED_TIME.isoformat())
        (product,) = payload["products"]
        self.assertEqual(product["product"], "NovaAI Plus")
        self.assertEqual(product["lowest_in_stock"]["price"], 16.5)
        self.assertEqual(product["lowest_in_stock"]["merchant"], "Shop B")
        self.assertEqual(product["median_in_stock_price"], 16.5)
        self.assertEqual(product["in_stock_count"], 1)
        self.assertEqual(product["unknown_count"], 1)
        self.assertEqual(product["sold_out_count"], 1)
        self.assertEqual(product["total_count"], 3)
        self.assertEqual(
            [o["stock"] for o in product["offers"]],
            ["in_stock", "unknown", "sold_out"],
        )


class TestCli(unittest.TestCase):
    def _sample_file(self) -> Path:
        fh = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        )
        json.dump(
            [
                {
                    "product": "NovaAI Plus",
                    "merchant": "Shop B",
                    "price": 16.5,
                    "stock": "in_stock",
                }
            ],
            fh,
        )
        fh.close()
        self.addCleanup(Path(fh.name).unlink, missing_ok=True)
        return Path(fh.name)

    def test_cli_markdown_to_stdout(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--source", str(self._sample_file()), "--format", "markdown"])
        self.assertEqual(code, 0)
        self.assertIn("¥16.50", out.getvalue())

    def test_cli_json_to_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "report.json"
            code = main(
                [
                    "--source",
                    str(self._sample_file()),
                    "--format",
                    "json",
                    "--output",
                    str(target),
                ]
            )
            self.assertEqual(code, 0)
            payload = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(payload["products"][0]["lowest_in_stock"]["price"], 16.5)


if __name__ == "__main__":
    unittest.main()
