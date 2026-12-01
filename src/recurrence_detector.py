"""Detect periodic outgoing payments for each merchant."""

from dataclasses import dataclass

import pandas as pd

CYCLE_DAYS = {
    "weekly": (7, 2),
    "monthly": (30, 4),
    "quarterly": (91, 8),
    "yearly": (365, 16),
}


@dataclass(frozen=True)
class RecurringPattern:
    vendor_name: str
    average_amount: float
    billing_cycle: str
    number_of_occurrences: int
    last_payment_date: pd.Timestamp
    next_expected_payment_date: pd.Timestamp
    interval_consistency: float
    amount_consistency: float


def _next_payment_date(last_date: pd.Timestamp, billing_cycle: str) -> pd.Timestamp:
    if billing_cycle == "weekly":
        return last_date + pd.Timedelta(days=7)
    offsets = {
        "monthly": pd.DateOffset(months=1),
        "quarterly": pd.DateOffset(months=3),
        "yearly": pd.DateOffset(years=1),
    }
    return last_date + offsets[billing_cycle]


def _amount_consistency(amounts: pd.Series) -> float:
    mean_amount = float(amounts.mean())
    if mean_amount == 0:
        return 1.0 if amounts.eq(0).all() else 0.0
    coefficient_of_variation = float(amounts.std(ddof=0)) / mean_amount
    return max(0.0, min(1.0, 1.0 - coefficient_of_variation / 0.25))


def detect_recurring_patterns(transactions: pd.DataFrame) -> list[RecurringPattern]:
    """Find each vendor's best supported weekly, monthly, quarterly, or yearly cadence."""
    patterns = []
    for vendor_name, vendor_transactions in transactions.groupby("vendor_name"):
        vendor_transactions = vendor_transactions.sort_values("transaction_date")
        if len(vendor_transactions) < 2:
            continue

        dates = pd.to_datetime(vendor_transactions["transaction_date"])
        intervals = dates.diff().dropna().dt.days
        interval_days = intervals.to_list()
        candidates = []
        for cycle, (expected_days, tolerance) in CYCLE_DAYS.items():
            matching_positions = [
                position
                for position, interval in enumerate(interval_days)
                if abs(interval - expected_days) <= tolerance
            ]
            consistency = len(matching_positions) / len(interval_days)
            if consistency >= 0.6:
                # Prefer the cadence with the most matching intervals, then the
                # smallest average distance from its expected interval.
                deviation = sum(
                    abs(interval_days[position] - expected_days)
                    for position in matching_positions
                ) / len(matching_positions)
                candidates.append(
                    (
                        len(matching_positions),
                        -deviation,
                        cycle,
                        consistency,
                        matching_positions,
                    )
                )

        if not candidates:
            continue
        _, _, cycle, interval_consistency, matching_positions = max(
            candidates, key=lambda candidate: candidate[:2]
        )
        recurring_positions = sorted(
            {
                payment_position
                for interval_position in matching_positions
                for payment_position in (interval_position, interval_position + 1)
            }
        )
        recurring_transactions = vendor_transactions.iloc[recurring_positions]
        amounts = recurring_transactions["amount"].astype(float)
        last_date = pd.Timestamp(recurring_transactions["transaction_date"].iloc[-1])
        patterns.append(
            RecurringPattern(
                vendor_name=vendor_name,
                average_amount=float(amounts.mean()),
                billing_cycle=cycle,
                number_of_occurrences=len(recurring_positions),
                last_payment_date=last_date,
                next_expected_payment_date=_next_payment_date(last_date, cycle),
                interval_consistency=interval_consistency,
                amount_consistency=_amount_consistency(amounts),
            )
        )

    return patterns
