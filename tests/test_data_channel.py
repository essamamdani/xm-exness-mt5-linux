import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path

from app import config
from app.account_manager import AccountManager, DataRequestBusy, DataRequestTimeout


class DataChannelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_paths = (config.DATA_DIR, config.ACCOUNTS_DIR, config.DB_PATH)
        config.DATA_DIR = Path(self.tmp.name)
        config.ACCOUNTS_DIR = config.DATA_DIR / "accounts"
        config.DB_PATH = config.DATA_DIR / "accounts.db"
        self.manager = AccountManager()
        self.files_dir = self.manager._files_dir(1)
        self.files_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        config.DATA_DIR, config.ACCOUNTS_DIR, config.DB_PATH = self.old_paths
        self.tmp.cleanup()

    def test_atomic_request_is_never_observed_partially_written(self):
        path = self.files_dir / "data_request.txt"
        values = {f"request_id={i:04d}\nkind=ticks\nsymbol=XAUUSD" for i in range(101)}
        self.manager._atomic_write_text(path, min(values), "seed")
        failures = []
        stop = threading.Event()

        def read_flat_out():
            while not stop.is_set():
                try:
                    value = path.read_text()
                except FileNotFoundError:
                    continue
                if value not in values:
                    failures.append(value)
                    stop.set()

        reader = threading.Thread(target=read_flat_out)
        reader.start()
        for i in range(100):
            value = f"request_id={i:04d}\nkind=ticks\nsymbol=XAUUSD"
            self.manager._atomic_write_text(path, value, f"{i:04d}")
        stop.set()
        reader.join(timeout=2)

        self.assertEqual(failures, [])
        self.assertEqual(list(self.files_dir.glob("data_request.*.tmp")), [])

    def test_single_flight_lock_returns_busy(self):
        lock = self.manager._acquire_data_lock(self.files_dir, "first")
        try:
            with self.assertRaises(DataRequestBusy):
                self.manager.request_market_data(1, {"kind": "ticks"}, timeout=0.1)
        finally:
            lock.unlink(missing_ok=True)

    def test_result_is_read_once_and_channel_is_cleaned(self):
        def fake_ea():
            request_path = self.files_dir / "data_request.txt"
            deadline = time.time() + 2
            while not request_path.exists() and time.time() < deadline:
                time.sleep(0.01)
            lines = dict(line.split("=", 1) for line in request_path.read_text().splitlines())
            request_path.unlink()
            final = self.files_dir / f"data_result_{lines['request_id']}.json"
            tmp = final.with_suffix(".tmp")
            tmp.write_text(json.dumps({"ok": True, "count": 0, "ticks": []}))
            os.replace(tmp, final)

        worker = threading.Thread(target=fake_ea)
        worker.start()
        result = self.manager.request_market_data(
            1,
            {
                "kind": "ticks",
                "symbol": "XAUUSD",
                "from": 1,
                "to": 2,
                "timeframe": "",
            },
            timeout=2,
        )
        worker.join(timeout=2)

        self.assertEqual(result, {"ok": True, "count": 0, "ticks": []})
        self.assertFalse((self.files_dir / "data_request.lock").exists())
        self.assertEqual(list(self.files_dir.glob("data_result_*.json")), [])

    def test_timeout_releases_lock_and_request(self):
        with self.assertRaises(DataRequestTimeout):
            self.manager.request_market_data(
                1,
                {
                    "kind": "ticks",
                    "symbol": "XAUUSD",
                    "from": 1,
                    "to": 2,
                    "timeframe": "",
                },
                timeout=0.1,
            )
        self.assertFalse((self.files_dir / "data_request.lock").exists())
        self.assertFalse((self.files_dir / "data_request.txt").exists())

    def test_startup_removes_only_stale_data_channel_files(self):
        keep = self.files_dir / "positions.json"
        keep.write_text("[]")
        for name in (
            "data_request.txt",
            "data_request.lock",
            "data_request.old.tmp",
            "data_result_old.json",
            "data_result_old.tmp",
        ):
            (self.files_dir / name).write_text("stale")

        AccountManager()

        self.assertTrue(keep.exists())
        self.assertEqual(list(self.files_dir.glob("data_*")), [])


if __name__ == "__main__":
    unittest.main()
