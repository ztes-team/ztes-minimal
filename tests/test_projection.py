"""Regression checks for the supplementary projection example."""
import json
import unittest
from pathlib import Path

from examples.inheritance.witness.projection import determines, observations


class TestProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = observations()

    def test_content_and_judgment(self):
        for row in self.rows:
            self.assertEqual(row.latest, {"v": 7})
            self.assertIs(row.verdict, True)
        self.assertTrue(determines(self.rows, lambda r: r.latest, lambda r: r.verdict))

    def test_distinct_sources(self):
        self.assertEqual([r.address for r in self.rows], [("beta", 1), ("beta", 2)])
        self.assertEqual([r.position for r in self.rows], [7, 8])
        self.assertFalse(determines(self.rows, lambda r: r.latest, lambda r: r.address))

    def test_count_recovers_address(self):
        for row in self.rows:
            self.assertEqual(("beta", row.count), row.address)
        self.assertTrue(determines(self.rows, lambda r: (r.latest, r.count), lambda r: r.address))

    def test_original_witness_unchanged(self):
        source = Path(__file__).resolve().parents[1] / "examples/inheritance/witness/system.json"
        self.assertEqual(json.loads(source.read_text(encoding="utf-8"))["constants"]["V"], [1, 3])
