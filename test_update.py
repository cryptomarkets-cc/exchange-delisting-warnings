import unittest

import update as u

D = lambda asset, since=None, notice=None, ends=None: {"asset": asset, "since": since, "how": "added", "notice": notice, "tradingEnds": ends}
DATA = {"updatedAt": "2026-12-27T12:00:00.000Z", "rosters": [
    {"exchange": "Upbit", "family": "investment-warning", "nowDetails": [D("WAVES", "2026-11-10T06:00:00Z", "https://x/2", "2027-01-11T06:00:00.000Z"), D("0G", "2026-11-24T06:00:00Z", "https://x/1"), D("APE")], "exchangeMarks": {"readAt": "2026-12-27T11:15:00.000Z"}},
    {"exchange": "Binance", "family": "monitoring-tag", "nowDetails": [D("ACA"), D("BB", "2026-12-24T04:00:00Z", "https://x/3")]},
    {"exchange": "Binance", "family": "seed-tag", "nowDetails": [D("NEW", "2026-12-24T04:00:00Z", "https://x/4")]},
]}


class Update(unittest.TestCase):
    def test_rows(self):
        rows = u.rows_of(DATA)
        self.assertEqual([(r["exchange"], r["coin"], r["since"], r["last_day_of_trading"]) for r in rows],
                         [("Upbit", "0G", "2026-11-24", ""), ("Upbit", "APE", "", ""), ("Upbit", "WAVES", "2026-11-10", "2027-01-11"), ("Binance", "ACA", "", ""), ("Binance", "BB", "2026-12-24", "")])

    def test_readme(self):
        t = u.readme(u.rows_of(DATA), DATA)
        self.assertIn("2 on Binance; 3 on Upbit.", t)
        self.assertIn("| Jan 11, 2027 | WAVES | Upbit |", t)
        self.assertNotIn("NEW", t)


if __name__ == "__main__":
    unittest.main()
