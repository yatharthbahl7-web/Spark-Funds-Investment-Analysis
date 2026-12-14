from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest

from venture_screening.pipeline import ScreenConfig, run_screen


DEMO_DIR = Path(__file__).resolve().parents[1] / "data" / "demo"


class MarketScreenTests(unittest.TestCase):
    def test_demo_keeps_inclusive_bounds_and_audits_missing_rows(self):
        result = run_screen(DEMO_DIR)

        self.assertEqual(result.selected_funding_type, "venture")
        self.assertEqual(result.market_summary["country_code"].tolist(), ["USA", "GBR", "IND"])
        self.assertEqual(result.market_summary["round_count"].tolist(), [4, 3, 3])
        self.assertEqual(result.quality["rounds_without_valid_amount"], 1)
        self.assertEqual(result.quality["rounds_without_company_match"], 1)
        self.assertEqual(result.quality["shortlisted_in_range_rounds_without_sector"], 1)
        self.assertEqual(result.quality["eligible_rounds"], 10)

        leaders = result.company_leaders.set_index("company_permalink")
        aster = leaders.loc["/org/demo-aster"]
        self.assertEqual(aster["sector"], "Analytics and Finance")
        self.assertEqual(aster["round_count"], 2)
        self.assertEqual(aster["total_raised_usd"], 20_000_000)

    def test_duplicate_normalized_company_key_is_rejected(self):
        with TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir) / "data"
            copytree(DEMO_DIR, data_dir)
            with (data_dir / "companies.txt").open("a", encoding="latin-1") as companies:
                companies.write("\n/ORG/DEMO-ASTER\tDuplicate Key\tUSA\tAnalytics\n")

            with self.assertRaisesRegex(ValueError, "duplicate identifiers"):
                run_screen(data_dir)

    def test_allowlist_applies_within_global_market_pool(self):
        config = ScreenConfig(markets=("CAN",), market_pool_size=2, market_limit=1)
        result = run_screen(DEMO_DIR, config)

        self.assertTrue(result.market_summary.empty)
        self.assertTrue(result.sectors.empty)
        self.assertEqual(result.quality["eligible_rounds"], 0)


if __name__ == "__main__":
    unittest.main()
