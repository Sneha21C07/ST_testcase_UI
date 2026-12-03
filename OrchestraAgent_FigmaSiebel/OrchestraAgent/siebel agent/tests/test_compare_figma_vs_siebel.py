import unittest
from pathlib import Path

import scripts.analysis.compare_figma_vs_siebel as compare_module
from scripts.analysis.compare_figma_vs_siebel import build_markdown, build_report


class CompareFigmaVsSiebelPageWideTest(unittest.TestCase):
    def test_build_report_includes_full_page_sections(self):
        root = Path(__file__).resolve().parents[1]
        figma_path = root / "output" / "sales-calculator-page-figma-full.json"
        siebel_path = root / "output" / "sales-calculator-page.json"

        report = build_report(figma_path, siebel_path)
        sections = {
            item["section"]
            for group in (report["matched"], report["unmatched"], report["missing"])
            for item in group
        }

        self.assertIn("Sales calculator", sections)
        self.assertIn("First name", sections)
        self.assertIn("Last name", sections)
        self.assertIn("Next", sections)
        self.assertGreater(len(sections), 10, "Expected page-wide comparison instead of a small hard-coded subset")

    def test_report_items_include_source_target_and_reason(self):
        root = Path(__file__).resolve().parents[1]
        figma_path = root / "output" / "sales-calculator-page-figma-full.json"
        siebel_path = root / "output" / "sales-calculator-page.json"

        report = build_report(figma_path, siebel_path)
        all_items = [
            item
            for group in (report["matched"], report["unmatched"], report["missing"])
            for item in group
        ]

        self.assertTrue(all_items)
        sample = all_items[0]
        self.assertIn("sourceValue", sample)
        self.assertIn("targetValue", sample)
        self.assertIn("reason", sample)

        markdown = build_markdown(report)
        self.assertIn("| Section | Status | Source (Figma) | Target (Siebel) | Reason |", markdown)
        self.assertIn("Sales calculator", markdown)

    def test_default_figma_source_matches_sales_calculator_full_subtree(self):
        expected = Path(__file__).resolve().parents[1] / "output" / "sales-calculator-page-figma-full.json"
        self.assertEqual(compare_module.DEFAULT_FIGMA_PATH, expected)


if __name__ == "__main__":
    unittest.main()
