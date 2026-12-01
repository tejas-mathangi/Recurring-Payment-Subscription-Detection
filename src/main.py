"""Command-line entry point for recurring payment detection."""

import argparse
import json
from pathlib import Path

from src.classifier import classify_pattern
from src.preprocessing import load_transactions
from src.recurrence_detector import detect_recurring_patterns


def analyze_transactions(input_path: str | Path) -> list[dict[str, object]]:
    transactions = load_transactions(input_path)
    patterns = detect_recurring_patterns(transactions)
    results = []
    for pattern in patterns:
        classification, confidence = classify_pattern(pattern)
        results.append(
            {
                "vendor_name": pattern.vendor_name.title(),
                "average_amount": round(pattern.average_amount, 2),
                "billing_cycle": pattern.billing_cycle,
                "number_of_occurrences": pattern.number_of_occurrences,
                "last_payment_date": pattern.last_payment_date.date().isoformat(),
                "next_expected_payment_date": (
                    pattern.next_expected_payment_date.date().isoformat()
                ),
                "classification": classification,
                "confidence_score": confidence,
            }
        )
    return sorted(results, key=lambda result: str(result["vendor_name"]))


def print_summary(results: list[dict[str, object]]) -> None:
    if not results:
        print("No recurring payments detected.")
        return

    print(f"Detected {len(results)} recurring payment(s):")
    for result in results:
        print(
            f"- {result['vendor_name'].title()}: "
            f"${result['average_amount']:.2f} {result['billing_cycle']} "
            f"({result['number_of_occurrences']} payments), "
            f"{result['classification']} "
            f"(confidence {result['confidence_score']:.2f}); "
            f"next expected {result['next_expected_payment_date']}"
        )


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Detect recurring payments and potential subscriptions in a CSV."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=project_root / "data" / "sample_transactions.csv",
        help="Path to the transaction CSV (default: data/sample_transactions.csv).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=project_root / "output" / "detected_subscriptions.json",
        help="Path for the JSON output (default: output/detected_subscriptions.json).",
    )
    args = parser.parse_args()

    results = analyze_transactions(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as output_file:
        json.dump(results, output_file, indent=2)
        output_file.write("\n")

    print_summary(results)
    print(f"\nJSON written to {args.output}")


if __name__ == "__main__":
    main()
