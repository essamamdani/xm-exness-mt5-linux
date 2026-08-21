import unittest
from pathlib import Path


SOURCE = (Path(__file__).parents[1] / "mql5" / "AccountBridge.mq5").read_text()


class Mql5ContractTests(unittest.TestCase):
    def test_mt5_range_api_signatures_are_correct(self):
        self.assertIn(
            "CopyTicksRange(symbol, ticks, COPY_TICKS_ALL,\n"
            "                                  (ulong)from_value, (ulong)to_value)",
            SOURCE,
        )
        self.assertIn(
            "CopyRates(symbol, tf, (datetime)from_value, (datetime)to_value, rates)",
            SOURCE,
        )
        self.assertNotIn("CopyRatesRange", SOURCE)

    def test_data_export_runs_after_trade_commands_and_never_on_tick(self):
        self.assertIn(
            "void OnTimer() { WriteAll(); ProcessCommands(); ProcessDataRequests(); }",
            SOURCE,
        )
        self.assertIn("void OnTick()  { WriteAll(); }", SOURCE)

    def test_result_is_published_by_close_then_same_folder_move(self):
        self.assertIn("FileFlush(h);\n   FileClose(h);", SOURCE)
        self.assertIn(
            "FileMove(tmp_name, FILE_COMMON, final_name, FILE_COMMON|FILE_REWRITE)",
            SOURCE,
        )

    def test_ea_enforces_initial_probe_caps(self):
        self.assertIn("#define MAX_TICK_WINDOW_MSC 60000", SOURCE)
        self.assertIn("#define MAX_RATE_WINDOW_SEC 86400", SOURCE)


if __name__ == "__main__":
    unittest.main()
