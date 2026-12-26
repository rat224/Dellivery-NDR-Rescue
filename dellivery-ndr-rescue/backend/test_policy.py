
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.services.policy import validate_proposed_action


IST = ZoneInfo("Asia/Kolkata")


def test_stop_request():
    result = validate_proposed_action(
        action="reattempt",
        message="STOP",
    )

    assert result.action == "opt_out"
    assert result.allowed is True
    assert result.requires_confirmation is False


def test_complete_address():
    result = validate_proposed_action(
        action="address_update",
        slots={
            "line1": "Flat 302, Shanti Apartments",
            "landmark": "SBI ATM",
            "pincode": "560038",
        },
    )

    assert result.action == "address_update"
    assert result.allowed is True
    assert result.requires_confirmation is True


def test_missing_address():
    result = validate_proposed_action(
        action="address_update",
        slots={"line1": "Flat 302"},
    )

    assert result.allowed is False


def test_invalid_pincode():
    result = validate_proposed_action(
        action="address_update",
        slots={
            "line1": "Flat 302",
            "landmark": "SBI ATM",
            "pincode": "5600",
        },
    )

    assert result.allowed is False


def test_valid_reattempt():
    today = datetime.now(IST).date()

    # Select a valid non-Sunday date within the next three days.
    day_offset = next(
        offset
        for offset in range(4)
        if (today + timedelta(days=offset)).weekday() != 6
    )

    result = validate_proposed_action(
        action="reattempt",
        slots={
            "day_offset": day_offset,
            "slot": "morning",
        },
    )

    assert result.action == "reattempt"
    assert result.allowed is True
    assert result.requires_confirmation is True


def test_invalid_reattempt_slot():
    result = validate_proposed_action(
        action="reattempt",
        slots={
            "day_offset": 2,
            "slot": "night",
        },
    )

    assert result.allowed is False


def test_invalid_reattempt_day_offset():
    result = validate_proposed_action(
        action="reattempt",
        slots={
            "day_offset": 5,
            "slot": "morning",
        },
    )

    assert result.allowed is False


def test_sunday_reattempt_rejected():
    today = datetime.now(IST).date()

    sunday_offset = next(
        (
            offset
            for offset in range(4)
            if (today + timedelta(days=offset)).weekday() == 6
        ),
        None,
    )

    if sunday_offset is None:
        pytest.skip("No Sunday within the next three days.")

    result = validate_proposed_action(
        action="reattempt",
        slots={
            "day_offset": sunday_offset,
            "slot": "morning",
        },
    )

    assert result.allowed is False
    assert "Sunday" in result.reason


def test_discount_request():
    result = validate_proposed_action(
        action="prepaid",
        message="Give me a discount",
    )

    assert result.action == "no_promise"
    assert result.allowed is True
    assert result.requires_confirmation is True


def test_customer_abuse():
    result = validate_proposed_action(
        action="reattempt",
        message="You people are useless idiots",
    )

    assert result.action == "close_politely"
    assert result.allowed is True
    assert result.handover is True


def test_prepaid_request():
    result = validate_proposed_action(
        action="prepaid",
    )

    assert result.action == "prepaid"
    assert result.allowed is True
    assert result.requires_confirmation is True


def test_rto_request():
    result = validate_proposed_action(
        action="rto",
    )

    assert result.action == "rto"
    assert result.allowed is True
    assert result.requires_confirmation is True


def test_unrelated_message():
    result = validate_proposed_action(
        action="redirect",
        message="Who won today's match?",
    )

    assert result.action == "redirect"
    assert result.allowed is True


def test_no_reply():
    result = validate_proposed_action(
        action="no_reply",
    )

    assert result.action == "no_reply"
    assert result.allowed is True
    assert result.handover is True
