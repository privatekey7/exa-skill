"""Остаток месячных $10 по ключам для `exa.py status`."""

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import exa


def row(ts: str, key: str | None, cost: float | None, tag: str | None = None) -> str:
    return json.dumps({"ts": ts, "cmd": "search", "key": key, "cost": cost, "tag": tag})


class MonthSpend(unittest.TestCase):
    def spend(self, lines: list[str], today: date) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "usage.jsonl"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return exa.month_spend(path, today)

    def test_sums_only_current_month_per_key(self):
        lines = [
            row("2026-11-30T23:59:59", "6", 5.0),
            row("2026-12-01T00:00:01", "6", 0.007),
            row("2026-12-16T08:00:00", "6", 0.001),
            row("2026-12-16T08:01:00", "7", 0.1),
        ]
        result = self.spend(lines, date(2026, 12, 16))
        self.assertAlmostEqual(result["6"], 0.008)
        self.assertAlmostEqual(result["7"], 0.1)

    def test_counts_status_checks_too(self):
        # Проверки status тоже тратят кредиты, хоть отчёт эксперимента их и пропускает.
        lines = [row("2026-12-16T08:00:00", "6", 0.005, tag="status")]
        self.assertEqual(self.spend(lines, date(2026, 12, 16)), {"6": 0.005})

    def test_skips_broken_lines_and_calls_without_cost_or_key(self):
        lines = ["{битая строка", row("2026-12-02T10:00:00", None, 0.5),
                 row("2026-12-02T10:00:00", "6", None), row("2026-12-02T10:00:00", "6", 0.25)]
        self.assertEqual(self.spend(lines, date(2026, 12, 16)), {"6": 0.25})

    def test_missing_journal_gives_empty(self):
        self.assertEqual(exa.month_spend(Path("нет-такого-файла.jsonl"), date(2026, 12, 16)), {})


class BalanceText(unittest.TestCase):
    def test_monthly_grant_minus_spend(self):
        self.assertEqual(exa.balance_text(200, 2.12), "$7.88")

    def test_unused_key_has_full_grant(self):
        self.assertEqual(exa.balance_text(200, 0.0), "$10.00")

    def test_no_credits_answer_means_zero(self):
        self.assertEqual(exa.balance_text(402, 1.0), "$0.00")

    def test_without_journal_balance_is_unknown(self):
        self.assertEqual(exa.balance_text(200, None), "?")

    def test_grant_spent_but_key_works_on_bonus(self):
        self.assertEqual(exa.balance_text(200, 12.5), "$0.00 + бонус")


class NextReset(unittest.TestCase):
    def test_first_day_of_next_month(self):
        self.assertEqual(exa.next_reset(date(2026, 12, 16)), date(2027, 1, 1))
        self.assertEqual(exa.next_reset(date(2026, 11, 1)), date(2026, 12, 1))


if __name__ == "__main__":
    unittest.main()
