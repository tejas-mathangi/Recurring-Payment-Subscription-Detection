"""Rule-based subscription labels and confidence scoring."""

from src.recurrence_detector import RecurringPattern

KNOWN_SUBSCRIPTION_MERCHANTS = (
    "netflix",
    "spotify",
    "hulu",
    "disney",
    "adobe",
    "amazon prime",
    "apple music",
    "youtube premium",
)


def is_known_subscription_merchant(vendor_name: str) -> bool:
    return any(merchant in vendor_name.casefold() for merchant in KNOWN_SUBSCRIPTION_MERCHANTS)


def classify_pattern(pattern: RecurringPattern) -> tuple[str, float]:
    """Return a conservative classification and a confidence score in [0, 1]."""
    occurrence_score = (
        0.55
        if pattern.number_of_occurrences == 2
        else 0.8
        if pattern.number_of_occurrences == 3
        else 1.0
    )
    merchant_score = 1.0 if is_known_subscription_merchant(pattern.vendor_name) else 0.5
    confidence = (
        0.35 * occurrence_score
        + 0.30 * pattern.interval_consistency
        + 0.25 * pattern.amount_consistency
        + 0.10 * merchant_score
    )
    confidence = round(max(0.0, min(1.0, confidence)), 2)

    if (
        is_known_subscription_merchant(pattern.vendor_name)
        and confidence >= 0.65
        and pattern.amount_consistency >= 0.25
    ):
        classification = "subscription"
    elif confidence >= 0.60 and pattern.amount_consistency >= 0.25:
        classification = "recurring_payment"
    else:
        classification = "uncertain"
    return classification, confidence
