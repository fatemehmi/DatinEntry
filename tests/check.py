import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from settlement import settle


class SettlementCases(unittest.TestCase):
    def test_reference_results(self):
        for case in sorted((ROOT / "tests" / "cases").iterdir()):
            with self.subTest(case=case.name):
                feed = json.loads((case / "feed.json").read_text(encoding="utf-8"))
                expected = json.loads((case / "expected.json").read_text(encoding="utf-8"))
                self.assertEqual(settle(feed), expected)
                feed["txs"].reverse()
                self.assertEqual(settle(feed), expected)


if __name__ == "__main__":
    unittest.main()
