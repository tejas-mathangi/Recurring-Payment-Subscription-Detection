import tempfile
import unittest
import warnings
from pathlib import Path

import pandas as pd

from src.classifier import classify_pattern
from src.preprocessing import load_transactions
from src.recurrence_detector import detect_recurring_patterns


class PreprocessingTests(unittest.TestCase):
    def test_keeps_only_valid_outgoing_transactions_and_normalizes_vendor(self):
        source = """transaction_date,description,amount,transaction_type
2026-01-01,  STREAMING   SERVICE ,12.50,debit
2026-02-01,Streaming Service,-12.50,debit
2026-03-01,Streaming Service,12.50,credit
invalid,Store,,
2026-05-01,Store Refund,4.00,debit
"""
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "transactions.csv"
            csv_path.write_text(source, encoding="utf-8")
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                transactions = load_transactions(csv_path)

        self.assertEqual(len(transactions), 2)
        self.assertEqual(transactions["vendor_name"].tolist(), ["streaming service"] * 2)
        self.assertEqual(transactions["amount"].tolist(), [12.5, 12.5])


class RecurrenceTests(unittest.TestCase):
    def test_finds_monthly_subscription_and_uses_known_merchant_as_evidence(self):
        transactions = pd.DataFrame(
            {
                "vendor_name": ["netflix"] * 4,
                "transaction_date": pd.to_datetime(
                    ["2026-01-05", "2026-02-05", "2026-03-05", "2026-04-05"]
                ),
                "amount": [15.49] * 4,
            }
        )

        patterns = detect_recurring_patterns(transactions)
        self.assertEqual(len(patterns), 1)
        self.assertEqual(patterns[0].billing_cycle, "monthly")
        self.assertEqual(patterns[0].number_of_occurrences, 4)
        self.assertEqual(patterns[0].next_expected_payment_date.date().isoformat(), "2026-05-05")
        self.assertEqual(classify_pattern(patterns[0])[0], "subscription")

    def test_does_not_detect_one_off_or_irregular_payments(self):
        transactions = pd.DataFrame(
            {
                "vendor_name": ["one-off", "irregular", "irregular"],
                "transaction_date": pd.to_datetime(
                    ["2026-01-01", "2026-01-01", "2026-02-18"]
                ),
                "amount": [5.0, 8.0, 8.0],
            }
        )

        self.assertEqual(detect_recurring_patterns(transactions), [])

    def test_ignores_an_unmatched_charge_when_reporting_a_pattern(self):
        transactions = pd.DataFrame(
            {
                "vendor_name": ["local club"] * 4,
                "transaction_date": pd.to_datetime(
                    ["2026-01-01", "2026-02-01", "2026-03-01", "2026-06-01"]
                ),
                "amount": [20.0, 20.0, 20.0, 90.0],
            }
        )

        pattern = detect_recurring_patterns(transactions)[0]
        self.assertEqual(pattern.number_of_occurrences, 3)
        self.assertEqual(pattern.average_amount, 20.0)
        self.assertEqual(pattern.last_payment_date.date().isoformat(), "2026-03-01")

    def test_confidence_stays_within_zero_and_one(self):
        transactions = pd.DataFrame(
            {
                "vendor_name": ["local club"] * 3,
                "transaction_date": pd.to_datetime(
                    ["2026-01-01", "2026-02-01", "2026-03-01"]
                ),
                "amount": [20.0, 20.0, 45.0],
            }
        )
        patterns = detect_recurring_patterns(transactions)

        classification, confidence = classify_pattern(patterns[0])
        self.assertEqual(classification, "uncertain")
        self.assertGreaterEqual(confidence, 0.0)
        self.assertLessEqual(confidence, 1.0)


if __name__ == "__main__":
    unittest.main()
