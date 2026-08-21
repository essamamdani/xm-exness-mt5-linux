import os
import tempfile
import unittest
from pathlib import Path

test_data_dir = Path(tempfile.mkdtemp())
os.environ["DATA_DIR"] = str(test_data_dir)

from app import config

config.DATA_DIR = test_data_dir
config.ACCOUNTS_DIR = test_data_dir / "accounts"
config.DB_PATH = test_data_dir / "accounts.db"

from fastapi.testclient import TestClient

from app import main


class FakeManager:
    def __init__(self):
        self.market_requests = []
        self.market_result = None
        self.market_exception = None

    def get_account(self, acc_id):
        return {"id": acc_id, "symbol": "XAUUSDc"}

    def get_account_data(self, acc_id):
        return {
            "XAUUSDc": {"symbol": "XAUUSDc", "bid": 4063.1, "ask": 4063.3},
            "bars_1m": {
                "symbol": "XAUUSDc",
                "bars": [{"Date": "2026.06.29 01:00:00", "Open": 1, "High": 2, "Low": 1, "Close": 2, "Volume": 3}],
            },
        }

    def request_market_data(self, acc_id, payload):
        self.market_requests.append((acc_id, payload))
        if self.market_exception is not None:
            raise self.market_exception
        if self.market_result is not None:
            return self.market_result
        collection = "ticks" if payload["kind"] == "ticks" else "rates"
        return {
            "ok": True,
            "kind": payload["kind"],
            "count": 0,
            collection: [],
        }


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.old_manager = main.manager
        main.manager = FakeManager()
        self.client = TestClient(main.app)

    def tearDown(self):
        main.manager = self.old_manager

    def test_price_keeps_broker_symbol_case(self):
        res = self.client.get("/api/accounts/1/price")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["symbol"], "XAUUSDc")

    def test_price_accepts_wrong_case_without_breaking_symbol(self):
        res = self.client.get("/api/accounts/1/price?symbol=XAUUSDC")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["symbol"], "XAUUSDc")

    def test_bars_timeframe_route_uses_account_symbol(self):
        res = self.client.get("/api/accounts/1/bars/1m?count=1")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["symbol"], "XAUUSDc")

    def test_tick_range_passes_utc_epoch_milliseconds(self):
        res = self.client.get(
            "/api/accounts/1/ticks/XAUUSDc"
            "?from=2026-08-21T10:00:00Z&to=2026-08-21T10:00:01Z"
        )
        self.assertEqual(res.status_code, 200)
        _, payload = main.manager.market_requests[-1]
        self.assertEqual(payload["from"], 1787306400000)
        self.assertEqual(payload["to"], 1787306401000)

    def test_tick_range_rejects_naive_time(self):
        res = self.client.get(
            "/api/accounts/1/ticks/XAUUSDc"
            "?from=2026-08-21T10:00:00&to=2026-08-21T10:00:01"
        )
        self.assertEqual(res.status_code, 422)

    def test_tick_range_rejects_window_over_cap(self):
        res = self.client.get(
            "/api/accounts/1/ticks/XAUUSDc"
            "?from=2026-08-21T10:00:00Z&to=2026-08-21T10:01:01Z"
        )
        self.assertEqual(res.status_code, 422)

    def test_tick_range_rejects_reversed_window(self):
        res = self.client.get(
            "/api/accounts/1/ticks/XAUUSDc"
            "?from=2026-08-21T10:00:01Z&to=2026-08-21T10:00:00Z"
        )
        self.assertEqual(res.status_code, 422)

    def test_rate_range_passes_epoch_seconds(self):
        res = self.client.get(
            "/api/accounts/1/rates/XAUUSDc/1m"
            "?from=2026-08-21T10:00:00Z&to=2026-08-21T10:05:00Z"
        )
        self.assertEqual(res.status_code, 200)
        _, payload = main.manager.market_requests[-1]
        self.assertEqual(payload["from"], 1787306400)
        self.assertEqual(payload["to"], 1787306700)
        self.assertEqual(payload["timeframe"], "1m")

    def test_rate_range_rejects_unknown_timeframe(self):
        res = self.client.get(
            "/api/accounts/1/rates/XAUUSDc/2m"
            "?from=2026-08-21T10:00:00Z&to=2026-08-21T10:05:00Z"
        )
        self.assertEqual(res.status_code, 422)

    def test_mt5_copy_failure_is_502_with_error_code(self):
        main.manager.market_result = {
            "ok": False,
            "message": "CopyTicksRange failed",
            "error_code": 4401,
        }
        res = self.client.get(
            "/api/accounts/1/ticks/XAUUSDc"
            "?from=2026-08-21T10:00:00Z&to=2026-08-21T10:00:01Z"
        )
        self.assertEqual(res.status_code, 502)
        self.assertEqual(res.json()["detail"]["error_code"], 4401)

    def test_busy_data_channel_is_409(self):
        main.manager.market_exception = main.DataRequestBusy("data request busy")
        res = self.client.get(
            "/api/accounts/1/ticks/XAUUSDc"
            "?from=2026-08-21T10:00:00Z&to=2026-08-21T10:00:01Z"
        )
        self.assertEqual(res.status_code, 409)

    def test_data_channel_timeout_is_504(self):
        main.manager.market_exception = main.DataRequestTimeout("timeout")
        res = self.client.get(
            "/api/accounts/1/ticks/XAUUSDc"
            "?from=2026-08-21T10:00:00Z&to=2026-08-21T10:00:01Z"
        )
        self.assertEqual(res.status_code, 504)


if __name__ == "__main__":
    unittest.main()
