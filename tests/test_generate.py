"""Unit tests for the profile SVG card generator."""

from __future__ import annotations

import json
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate  # noqa: E402


class GenerateCardsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.profile = json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))
        cls.sample_days = [
            {"date": f"2026-01-{day:02d}", "contributionCount": (day % 5) * 2}
            for day in range(1, 29)
        ]
        cls.sample_user = {
            "followers": {"totalCount": 12},
            "pullRequests": {"totalCount": 3},
            "contributionsCollection": {
                "totalCommitContributions": 45,
                "contributionCalendar": {
                    "weeks": [{"contributionDays": cls.sample_days[i : i + 7]} for i in range(0, 28, 7)]
                },
            },
            "repositories": {
                "totalCount": 6,
                "nodes": [
                    {
                        "stargazerCount": 2,
                        "languages": {
                            "edges": [
                                {"size": 120000, "node": {"name": "Python"}},
                                {"size": 30000, "node": {"name": "TypeScript"}},
                                {"size": 15000, "node": {"name": "HTML"}},
                            ]
                        },
                    }
                ],
            },
        }
        cls.icons = {"python": "M12 2L2 12H22Z"}

    def test_activity_stats(self) -> None:
        days = [("2026-01-01", 2), ("2026-01-02", 5), ("2026-01-03", 0), ("2026-01-04", 3)]
        stats = generate.activity_stats(days)
        self.assertEqual(stats["total"], 10)
        self.assertEqual(stats["active"], 3)
        self.assertEqual(stats["best"], 2)
        self.assertEqual(stats["current"], 1)
        self.assertEqual(stats["peak"], 5)
        self.assertEqual(stats["peak_date"], "2026-01-02")

    def test_language_shares_sum_to_one(self) -> None:
        shares = generate.language_shares(self.sample_user["repositories"]["nodes"])
        self.assertAlmostEqual(sum(share for _, share in shares), 1.0, places=6)
        self.assertEqual(shares[0][0], "Python")

    def test_all_svgs_parse_as_valid_xml(self) -> None:
        rendered = generate.render_all(self.profile, self.sample_user, self.icons)
        svg_files = {k: v for k, v in rendered.items() if k.endswith(".svg")}
        self.assertEqual(len(svg_files), 22)
        self.assertIn("index.html", rendered)
        self.assertIn("THE ADHITYA DISPATCH", rendered["index.html"])
        for filename, svg in svg_files.items():
            root = ET.fromstring(svg)
            self.assertTrue(root.tag.endswith("svg"), msg=f"{filename} root tag is {root.tag}")
            width = float(root.attrib["width"])
            height = float(root.attrib["height"])
            self.assertGreater(width, 0)
            self.assertGreater(height, 0)

    def test_wrap_drop_cap(self) -> None:
        cap, narrow, wide = generate.wrap_drop_cap(self.profile["about"], 15, 434, 496, narrow_rows=2)
        self.assertEqual(cap, "C")
        self.assertEqual(len(narrow), 2)
        self.assertGreater(len(wide), 0)

    def test_work_card_clock_locked(self) -> None:
        svg = generate.card_work(self.profile, generate.THEMES["dark"])
        # All panel, highlight, slide, and progress-bar classes must share exact 21.00s cycle.
        self.assertIn("21.00s ease-in-out infinite", svg)
        self.assertIn("21.00s linear infinite", svg)
        self.assertIn('class="pbar0" style="animation-delay:0.00s"', svg)
        self.assertIn('class="pbarN" style="animation-delay:4.20s"', svg)
        self.assertIn('class="panelN" style="animation-delay:4.20s"', svg)

    def test_project_metrics_fit_detail_pane(self) -> None:
        pane_inner_width = generate.RIGHT - 562 - 24
        for project in self.profile["projects"]:
            est = generate.width_of(project["metric"], 10.5, mono=True)
            self.assertLessEqual(
                est,
                pane_inner_width,
                msg=f"{project['name']} metric overflows detail pane: {est:.1f} > {pane_inner_width}",
            )

    def test_zero_activity_fallback(self) -> None:
        zero_user = json.loads(json.dumps(self.sample_user))
        for week in zero_user["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for day in week["contributionDays"]:
                day["contributionCount"] = 0
        rendered = generate.render_all(self.profile, zero_user, {})
        for name, content in rendered.items():
            if name.endswith(".svg"):
                ET.fromstring(content)


if __name__ == "__main__":
    unittest.main()
