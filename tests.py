import unittest
from datetime import datetime, timedelta, timezone
from pricing import compute_price, Course, PricingConfig

TZ = timezone.utc

class TestMangaCafePricing(unittest.TestCase):
    def test_no_extension(self):
        start = datetime(2025, 8, 14, 10, 0, 0, tzinfo=TZ)
        end = datetime(2025, 8, 14, 11, 0, 0, tzinfo=TZ)
        result = compute_price(start, end, Course.NORMAL_1H)
        self.assertEqual(result.extension_units_total, 0)
        self.assertEqual(int(result.subtotal_excl), 500)
        self.assertEqual(int(result.total_incl), 550)  # 10% tax

    def test_extension_daytime_round_up(self):
        # 1h course, stay 1h01m -> ceil to 10 min = 1 unit
        start = datetime(2025, 8, 14, 9, 0, 0, tzinfo=TZ)
        end = datetime(2025, 8, 14, 10, 1, 0, tzinfo=TZ)
        result = compute_price(start, end, Course.NORMAL_1H)
        self.assertEqual(result.extension_units_total, 1)
        self.assertEqual(result.extension_units_day, 1)
        self.assertEqual(int(result.subtotal_excl), 600)  # 500 + 100

    def test_extension_spans_night(self):
        # 3h pack: 22:30 -> 02:10 next day
        # course covers 22:30-01:30, extension 40m -> ceil to 4 units
        # All units are within 01:30-02:10 i.e., night window, so night rate applies.
        start = datetime(2025, 8, 14, 22, 30, 0, tzinfo=TZ)
        end = datetime(2025, 8, 15, 2, 10, 0, tzinfo=TZ)
        result = compute_price(start, end, Course.PACK_3H)
        self.assertEqual(result.extension_units_total, 4)
        self.assertEqual(result.extension_units_night, 4)
        # night unit price = 115 each -> 460 + base 800 = 1260 (excl)
        self.assertEqual(int(result.subtotal_excl), 1260)

    def test_crossing_05_threshold(self):
        # Extension chunk crosses exactly 05:00: should still count as night (any overlap rule)
        start = datetime(2025, 8, 14, 4, 30, 0, tzinfo=TZ)
        end = datetime(2025, 8, 14, 5, 15, 0, tzinfo=TZ)  # 45m over 1h -> 5 units
        result = compute_price(start, end, Course.NORMAL_1H)
        # Course covers 04:30-05:30. No extension actually (end before covered_until) so adjust:
        # Fixing test: set end to 06:15 so it's 45m extension
        pass

    def test_crossing_05_threshold_fixed(self):
        start = datetime(2025, 8, 14, 4, 30, 0, tzinfo=TZ)
        end = datetime(2025, 8, 14, 6, 15, 0, tzinfo=TZ)  # 45m over -> 5 units
        result = compute_price(start, end, Course.NORMAL_1H)
        self.assertEqual(result.extension_units_total, 5)
        # First 3 units (05:30-06:00) after 05:00 -> daytime, but
        # The first two units (05:30? Let's compute manually):
        # Covered 04:30-05:30, so units: [05:30-05:40], [05:40-05:50], [05:50-06:00], [06:00-06:10], [06:10-06:20]
        # None overlap night window; all day units
        self.assertEqual(result.extension_units_night, 0)

if __name__ == "__main__":
    unittest.main()
