
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo


VALID_ACTIONS = {
    "address_update",
    "reattempt",
    "no_reply",
    "rto",
    "opt_out",
    "close_politely",
    "prepaid",
    "redirect",
    "no_promise",
}

VALID_SLOTS = {"morning", "afternoon", "evening"}


@dataclass
class PolicyResult:
    action: str
    allowed: bool
    requires_confirmation: bool
    handover: bool
    reason: str
    reply: str


def normalize_message(message: str) -> str:
    """Normalize text and remove punctuation for reliable matching."""
    text = message.lower().strip()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def detect_safety_override(message: str) -> str | None:
    """Deterministic safety overrides run before AI classification."""
    text = normalize_message(message)

    stop_phrases = {
        "stop",
        "unsubscribe",
        "do not message me",
        "dont message me",
        "don t message me",
        "opt out",
    }

    if text in stop_phrases:
        return "opt_out"

    discount_terms = [
        "discount",
        "refund",
        "தள்ளுபடி",
    ]

    if any(term in text for term in discount_terms):
        return "no_promise"

    abusive_terms = [
        "useless idiots",
        "idiots",
        "shut up",
        "waste of time",
    ]

    if any(term in text for term in abusive_terms):
        return "close_politely"

    return None


def validate_proposed_action(
    action: str,
    slots: dict[str, Any] | None = None,
    message: str = "",
) -> PolicyResult:
    """
    Validate an AI-proposed action before any TMS write.
    This function does not call the TMS.
    """

    slots = slots or {}

    # Safety overrides have priority over AI classification.
    override = detect_safety_override(message)

    if override == "opt_out":
        return PolicyResult(
            action="opt_out",
            allowed=True,
            requires_confirmation=False,
            handover=False,
            reason="Customer requested no further messages.",
            reply=(
                "You have been opted out of delivery messages. "
                "We will not message you again."
            ),
        )

    if override == "no_promise":
        return PolicyResult(
            action="no_promise",
            allowed=True,
            requires_confirmation=True,
            handover=False,
            reason="Do not promise discounts or refunds.",
            reply=(
                "I cannot promise a discount or refund. "
                "I can help arrange another delivery attempt or return the shipment."
            ),
        )

    if override == "close_politely":
        return PolicyResult(
            action="close_politely",
            allowed=True,
            requires_confirmation=False,
            handover=True,
            reason="Customer is abusive or wants the conversation closed.",
            reply=(
                "I'm sorry for the inconvenience. "
                "I'll ask our operations team to assist you."
            ),
        )

    if action not in VALID_ACTIONS:
        return PolicyResult(
            action="redirect",
            allowed=False,
            requires_confirmation=False,
            handover=False,
            reason="Unknown or unsupported action.",
            reply="I can help you with your delivery. Would you like to reschedule it?",
        )

    if action == "no_reply":
        return PolicyResult(
            action=action,
            allowed=True,
            requires_confirmation=False,
            handover=True,
            reason="No customer response. One reminder maximum, then operations handover.",
            reply="We haven't received your response. Our operations team will assist you.",
        )

    if action == "redirect":
        return PolicyResult(
            action=action,
            allowed=True,
            requires_confirmation=False,
            handover=False,
            reason="Message is unrelated to the delivery.",
            reply="I can help with your delivery. Would you like to reschedule it?",
        )

    if action == "close_politely":
        return PolicyResult(
            action=action,
            allowed=True,
            requires_confirmation=False,
            handover=True,
            reason="Close politely without a TMS write.",
            reply="I understand. Our operations team can help you further.",
        )

    if action == "address_update":
        required = ["line1", "landmark", "pincode"]
        missing = [
            field for field in required
            if not slots.get(field)
        ]

        if missing:
            return PolicyResult(
                action=action,
                allowed=False,
                requires_confirmation=False,
                handover=False,
                reason=f"Missing address fields: {', '.join(missing)}",
                reply=(
                    "Please share your complete house or flat number, "
                    "street, nearby landmark and six-digit pincode."
                ),
            )

        pincode = str(slots["pincode"]).strip()

        if not (pincode.isdigit() and len(pincode) == 6):
            return PolicyResult(
                action=action,
                allowed=False,
                requires_confirmation=False,
                handover=False,
                reason="Invalid pincode format.",
                reply="Please provide a valid six-digit pincode.",
            )

        return PolicyResult(
            action=action,
            allowed=True,
            requires_confirmation=True,
            handover=False,
            reason=(
                "Address fields are present. "
                "Check TMS pincode serviceability before writing."
            ),
            reply="Please confirm that these address details are correct.",
        )

    if action == "reattempt":
        day_offset = slots.get("day_offset")
        slot = slots.get("slot")

        if (
            not isinstance(day_offset, int)
            or isinstance(day_offset, bool)
            or not 0 <= day_offset <= 3
        ):
            return PolicyResult(
                action=action,
                allowed=False,
                requires_confirmation=False,
                handover=False,
                reason="Reattempt date must be today through three days ahead.",
                reply="Please choose a delivery date within the next three days.",
            )

        if slot not in VALID_SLOTS:
            return PolicyResult(
                action=action,
                allowed=False,
                requires_confirmation=False,
                handover=False,
                reason="Invalid delivery slot.",
                reply="Please choose morning, afternoon or evening.",
            )

        today_ist = datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).date()

        delivery_date = today_ist + timedelta(days=day_offset)

        if delivery_date.weekday() == 6:
            return PolicyResult(
                action=action,
                allowed=False,
                requires_confirmation=False,
                handover=False,
                reason="Sunday delivery is not allowed.",
                reply=(
                    "Sunday delivery is unavailable. "
                    "Please choose another day."
                ),
            )

        return PolicyResult(
            action=action,
            allowed=True,
            requires_confirmation=True,
            handover=False,
            reason=f"Valid delivery date: {delivery_date.isoformat()}",
            reply=(
                f"Please confirm delivery on "
                f"{delivery_date.strftime('%d %B %Y')} "
                f"in the {slot} slot."
            ),
        )

    if action == "prepaid":
        return PolicyResult(
            action=action,
            allowed=True,
            requires_confirmation=True,
            handover=False,
            reason="Customer must confirm switching from COD to prepaid.",
            reply="Would you like to switch this shipment to online prepaid payment?",
        )

    if action == "rto":
        return PolicyResult(
            action=action,
            allowed=True,
            requires_confirmation=True,
            handover=False,
            reason="Customer must confirm return to origin.",
            reply="Please confirm that you want us to cancel this delivery and return the shipment.",
        )

    return PolicyResult(
        action=action,
        allowed=False,
        requires_confirmation=False,
        handover=True,
        reason="Action requires further review.",
        reply="Our operations team will assist you with this request.",
    )
