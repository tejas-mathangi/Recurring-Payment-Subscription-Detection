# Recurring Payment & Subscription Detector

A small Python command-line application that finds likely recurring outgoing
payments in a bank transaction CSV. It uses simple cadence/amount rules and
does not use a database, web framework, or machine learning.

## Requirements

- Python 3.9+
- Packages in `requirements.txt` (`pandas`)

Install the dependency:

```bash
python -m pip install -r requirements.txt
```

## Input format

The CSV must include `transaction_date`, `description`, `amount`, and
`transaction_type` columns. Dates should be parseable by pandas, and
`transaction_type` should identify outgoing payments as `debit` and incoming
payments as `credit`. The amount may be signed; the detector uses its absolute
value for debits.

A sample is available at `data/sample_transactions.csv`.

## Run

From the project root:

```bash
python -m src.main
```

By default, the application reads the sample CSV and writes
`output/detected_subscriptions.json`. Supply other paths with:

```bash
python -m src.main --input path/to/transactions.csv --output path/to/results.json
```

The JSON is an array of detected patterns. The command also prints a readable
summary. Invalid rows and ignored credits/refunds are skipped with warnings.

## Detection rules

- Merchant descriptions are trimmed, whitespace-normalized, and grouped
  without regard to capitalization.
- Credits, refund/reversal/chargeback descriptions, invalid rows, and rows
  without a merchant name are excluded.
- Consecutive transaction dates are matched to weekly, monthly, quarterly, or
  yearly intervals with a small tolerance. A candidate needs at least one
  matching interval and at least 60% of its intervals must match.
- Confidence combines occurrence count, interval consistency, amount
  consistency, and a small signal for known subscription merchant names.
- Known merchants can support a `subscription` label. Other well-supported
  patterns are labeled `recurring_payment`; weaker matches are `uncertain`.

## Tests

Run the unit tests from the project root:

```bash
python -m unittest discover -s tests -v
```
