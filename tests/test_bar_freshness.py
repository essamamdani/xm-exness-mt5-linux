import datetime as dt
import unittest

from app import market_data


class BarFreshnessTests(unittest.TestCase):
    def test_mt5_and_iso_stamps_both_parse(self):
        now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
        recent = now - dt.timedelta(minutes=2)
        for stamp in (recent.strftime("%Y.%m.%d %H:%M:%S"),
                      recent.strftime("%Y-%m-%dT%H:%M:%S")):
            age = market_data.bar_age_seconds({"Date": stamp})
            self.assertIsNotNone(age, stamp)
            self.assertLess(abs(age - 120), 5, stamp)

    def test_a_stalled_feed_reads_as_hours_not_minutes(self):
        old = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=5)
        age = market_data.bar_age_seconds({"Date": old.strftime("%Y.%m.%d %H:%M:%S")})
        self.assertGreater(age, 4 * 3600)

    def test_unparseable_or_missing_stamps_return_none_rather_than_lying(self):
        self.assertIsNone(market_data.bar_age_seconds({}))
        self.assertIsNone(market_data.bar_age_seconds({"Date": "not a date"}))
        self.assertIsNone(market_data.bar_timestamp({"Open": 1}))

    def test_alternate_timestamp_keys_are_honoured(self):
        self.assertEqual(market_data.bar_timestamp({"time": "2026.09.07 18:27:00"}),
                         "2026.09.07 18:27:00")

    def test_spot_metals_never_map_to_futures_tickers(self):
        for symbol in ("XAUUSD", "GOLD", "XAGUSD", "SILVER"):
            ticker = market_data._normalize_symbol(symbol)
            self.assertTrue(ticker.endswith("=X"), f"{symbol} -> {ticker}")
            self.assertFalse(ticker.endswith("=F"), f"{symbol} -> {ticker} is a futures contract")


if __name__ == "__main__":
    unittest.main()
