"""Load and clean transaction data before recurrence analysis."""

import re
import warnings
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = {
    "transaction_date",
    "description",
    "amount",
    "transaction_type",
}
REFUND_WORDS = re.compile(
    r"\b(?:refund|reversal|chargeback|returned)\b", re.IGNORECASE
)


def normalize_merchant(description: str) -> str:
    """Normalize capitalization and whitespace for grouping merchant names."""
    return " ".join(description.strip().split()).casefold()


def load_transactions(csv_path: str | Path) -> pd.DataFrame:
    """Load a CSV, discard unusable rows, and keep outgoing debit transactions."""
    transactions = pd.read_csv(csv_path)
    missing_columns = REQUIRED_COLUMNS - set(transactions.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"CSV is missing required columns: {missing}")

    transactions = transactions.copy()
    transactions["transaction_date"] = pd.to_datetime(
        transactions["transaction_date"], errors="coerce"
    )
    transactions["amount"] = pd.to_numeric(transactions["amount"], errors="coerce")
    transactions["transaction_type"] = (
        transactions["transaction_type"].fillna("").astype(str).str.strip().str.casefold()
    )
    descriptions = transactions["description"].fillna("").astype(str).str.strip()
    transactions["vendor_name"] = descriptions.map(normalize_merchant)

    valid_rows = (
        transactions["transaction_date"].notna()
        & transactions["amount"].notna()
        & transactions["vendor_name"].ne("")
    )
    invalid_count = int((~valid_rows).sum())
    if invalid_count:
        warnings.warn(
            f"Skipped {invalid_count} transaction row(s) with missing or invalid data.",
            stacklevel=2,
        )
    transactions = transactions.loc[valid_rows].copy()

    refund_rows = descriptions.loc[transactions.index].str.contains(REFUND_WORDS, na=False)
    debit_rows = transactions["transaction_type"].eq("debit")
    excluded_count = int((~debit_rows | refund_rows).sum())
    if excluded_count:
        warnings.warn(
            f"Ignored {excluded_count} credit, refund, or non-debit transaction row(s).",
            stacklevel=2,
        )
    transactions = transactions.loc[debit_rows & ~refund_rows].copy()
    transactions["amount"] = transactions["amount"].abs()

    return transactions[
        ["transaction_date", "description", "vendor_name", "amount", "transaction_type"]
    ].sort_values(["vendor_name", "transaction_date"], ignore_index=True)
