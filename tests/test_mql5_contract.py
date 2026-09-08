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

    def test_closed_deals_carry_the_brokers_own_close_reason(self):
        """A close with no reason cannot be audited: a hand-closed winner then looks
        exactly like one the strategy's own target took."""
        self.assertIn("HistoryDealGetInteger(ticket, DEAL_REASON)", SOURCE)
        self.assertIn('\\"reason\\":', SOURCE)
        for reason in ("DEAL_REASON_CLIENT", "DEAL_REASON_MOBILE", "DEAL_REASON_WEB",
                       "DEAL_REASON_EXPERT", "DEAL_REASON_SL", "DEAL_REASON_TP",
                       "DEAL_REASON_SO"):
            self.assertIn(reason, SOURCE, reason)

    def test_ea_enforces_initial_probe_caps(self):
        self.assertIn("#define MAX_TICK_WINDOW_MSC 60000", SOURCE)
        self.assertIn("#define MAX_RATE_WINDOW_SEC 86400", SOURCE)


if __name__ == "__main__":
    unittest.main()
