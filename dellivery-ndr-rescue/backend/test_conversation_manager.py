
import pytest

from app.services.conversation_manager import (
    ConversationManager,
    ConversationState,
)


@pytest.fixture
def manager():
    return ConversationManager()


@pytest.fixture
def pending_state():
    return ConversationState(
        conversation_id="test-conversation-001",
        awb="TEST-AWB-001",
        pending_action="reattempt",
        pending_slots={
            "day_offset": 1,
            "slot": "afternoon",
        },
    )


def test_simple_confirmation(manager):
    assert manager.is_confirmation("yes")


def test_natural_language_confirmation(manager):
    assert manager.is_confirmation(
        "Yes, please reschedule my delivery."
    )


def test_confirmation_with_ambiguous_change(manager):
    assert not manager.is_confirmation(
        "Yes, but change the date."
    )


def test_rejection(manager):
    assert manager.is_rejection("No, cancel it.")


def test_confirmation_preserves_pending_action(
    manager,
    pending_state,
):
    result = manager._process_state(
        state=pending_state,
        message="Yes, please reschedule my delivery.",
    )

    assert result["status"] == "confirmed"
    assert result["execute_action"] == "reattempt"
    assert result["slots"]["day_offset"] == 1

    # Pending confirmation must remain until TMS succeeds.
    assert pending_state.pending_action == "reattempt"
    assert pending_state.pending_slots == {
        "day_offset": 1,
        "slot": "afternoon",
    }


def test_rejection_clears_pending_action(
    manager,
    pending_state,
):
    result = manager._process_state(
        state=pending_state,
        message="No, cancel it.",
    )

    assert result["status"] == "rejected"
    assert result["execute_action"] is None
    assert pending_state.pending_action is None
    assert pending_state.pending_slots == {}


def test_ambiguous_reply_keeps_confirmation_pending(
    manager,
    pending_state,
):
    result = manager._process_state(
        state=pending_state,
        message="Yes, but change the date.",
    )

    assert result["status"] == "awaiting_confirmation"
    assert result["execute_action"] is None
    assert pending_state.pending_action == "reattempt"


def test_opt_out_clears_pending_action(
    manager,
    pending_state,
):
    result = manager._process_state(
        state=pending_state,
        message="STOP",
    )

    assert result["status"] == "opted_out"
    assert result["execute_action"] == "opt_out"
    assert pending_state.opted_out is True
    assert pending_state.pending_action is None
