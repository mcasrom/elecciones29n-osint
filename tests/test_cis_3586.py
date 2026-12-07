from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "cis_3586_2026.json"


class CIS3586Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))

    def test_metadata_and_flags(self) -> None:
        self.assertEqual(self.data["study"], "3586")
        self.assertEqual(self.data["sample"], 8044)
        self.assertEqual(self.data["fieldwork_start"], "2026-10-30")
        self.assertEqual(self.data["fieldwork_end"], "2026-11-11")
        self.assertEqual(self.data["published"], "2026-12-03")
        self.assertEqual(self.data["scope"], "Nacional")
        self.assertFalse(self.data["used_in_frozen_average"])
        self.assertFalse(self.data["used_for_official_results"])
        self.assertFalse(self.data["microdata_available_on_page"])

    def test_vote_intention(self) -> None:
        values = {row["label"]: row["pct"] for row in self.data["vote_intention"]}
        self.assertEqual(values["PSOE"], 26.1)
        self.assertEqual(values["PP"], 15.6)
        self.assertEqual(values["VOX"], 11.4)
        self.assertAlmostEqual(sum(values.values()), 100.0, places=2)

    def test_source(self) -> None:
        self.assertIn("cis.es", self.data["source_url"])
        self.assertIn("es3586mar_A-pdf", self.data["pdf_url"])
        self.assertEqual(len(self.data["pdf_sha256"]), 64)
