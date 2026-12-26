
from dataclasses import dataclass, field
from typing import Any
from datetime import datetime
from zoneinfo import ZoneInfo
import re

from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.services.policy import validate_proposed_action


IST = ZoneInfo("Asia/Kolkata")


@dataclass
class ConversationState:
    conversation_id: str
    awb: str
    pending_action: str | None = None
    pending_slots: dict[str, Any] = field(default_factory=dict)
    opted_out: bool = False
    closed: bool = False
    reminder_count: int = 0
    history: list[dict[str, str]] = field(default_factory=list)


def normalize_message(message: str) -> str:
    text = message.lower().strip()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def detect_delivery_slot(message: str) -> str | None:
    text = normalize_message(message)

    if re.search(r"\b(morning|early morning)\b", text):
        return "morning"

    if re.search(r"\b(afternoon|noon)\b", text):
        return "afternoon"

    if re.search(r"\b(evening)\b", text):
        return "evening"

    return None


def detect_customer_intent(
    message: str,
) -> tuple[str | None, dict[str, Any]]:
    """Detect simple future-delivery requests."""

    text = normalize_message(message)
    today = datetime.now(IST).date()

    day_offset = None

    if re.search(r"\bday after tomorrow\b", text):
        day_offset = 2

    elif re.search(r"\b(tomorrow|next day)\b", text):
        day_offset = 1

    else:
        weekdays = {
            "monday": 0,
            "tuesday": 1,
            "wednesday": 2,
            "thursday": 3,
            "friday": 4,
            "saturday": 5,
            "sunday": 6,
        }

        for weekday, weekday_number in weekdays.items():
            if re.search(rf"\b{weekday}\b", text):
                day_offset = (
                    weekday_number - today.weekday()
                ) % 7

                if day_offset == 0:
                    day_offset = 7

                break

    if day_offset is None:
        future_patterns = [
            r"\bnot available today\b",
            r"\bcome tomorrow\b",
            r"\bdeliver\b.*\b(tomorrow|next day)\b",
            r"\b(tomorrow|next day)\b.*\b(deliver|delivery)\b",
            r"\bplease deliver tomorrow\b",
            r"\bdeliver it tomorrow\b",
        ]

        if any(re.search(pattern, text) for pattern in future_patterns):
            day_offset = 1

    # Current policy allows requests only within three days.
    if day_offset is None or not 0 <= day_offset <= 3:
        return None, {}

    return "reattempt", {
        "day_offset": day_offset,
        "slot": detect_delivery_slot(text),
    }


class ConversationManager:

    @staticmethod
    def _to_state(row: Conversation) -> ConversationState:
        return ConversationState(
            conversation_id=row.conversation_id,
            awb=row.awb,
            pending_action=row.pending_action,
            pending_slots=row.pending_slots or {},
            opted_out=row.opted_out,
            closed=row.closed,
            reminder_count=row.reminder_count,
        )

    def start_conversation(
        self,
        db: Session,
        conversation_id: str,
        awb: str,
    ) -> ConversationState:

        existing = db.get(Conversation, conversation_id)

        if existing:
            raise ValueError("Conversation ID already exists.")

        row = Conversation(
            conversation_id=conversation_id,
            awb=awb,
            pending_slots={},
            opted_out=False,
            closed=False,
            reminder_count=0,
        )

        db.add(row)
        db.commit()
        db.refresh(row)

        return self._to_state(row)

    def get_conversation(
        self,
        db: Session,
        conversation_id: str,
    ) -> ConversationState | None:

        row = db.get(Conversation, conversation_id)

        if row is None:
            return None

        return self._to_state(row)

    def save_conversation(
        self,
        db: Session,
        state: ConversationState,
    ) -> None:

        row = db.get(Conversation, state.conversation_id)

        if row is None:
            raise ValueError("Conversation not found in database.")

        row.pending_action = state.pending_action
        row.pending_slots = state.pending_slots
        row.opted_out = state.opted_out
        row.closed = state.closed
        row.reminder_count = state.reminder_count

        db.commit()

    def clear_pending_confirmation(
        self,
        db: Session,
        conversation_id: str,
        expected_action: str,
    ) -> bool:

        row = db.get(Conversation, conversation_id)

        if row is None or row.pending_action != expected_action:
            return False

        row.pending_action = None
        row.pending_slots = {}

        db.commit()
        return True

    def process_message(
        self,
        db: Session,
        conversation_id: str,
        message: str,
        proposed_action: str | None = None,
        slots: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        state = self.get_conversation(db, conversation_id)

        if state is None:
            return {
                "status": "error",
                "reply": "Conversation not found.",
            }

        result = self._process_state(
            state=state,
            message=message,
            proposed_action=proposed_action,
            slots=slots,
        )

        self.save_conversation(db, state)

        return result

    def _process_state(
        self,
        state: ConversationState,
        message: str,
        proposed_action: str | None = None,
        slots: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        slots = dict(slots or {})

        if state.opted_out:
            return {
                "status": "opted_out",
                "reply": "",
                "execute_action": None,
            }

        if state.closed:
            return {
                "status": "closed",
                "reply": "This conversation has been closed.",
                "execute_action": None,
            }

        # Safety overrides always run first.
        safety = validate_proposed_action(
            action=proposed_action or "redirect",
            message=message,
        )

        if safety.action == "opt_out":
            state.opted_out = True
            state.pending_action = None
            state.pending_slots = {}

            return {
                "status": "opted_out",
                "reply": safety.reply,
                "execute_action": "opt_out",
                "slots": {},
            }

        # Detect intent only when no explicit action was supplied.
        detected_action, detected_slots = detect_customer_intent(message)

        if not proposed_action and detected_action:
            proposed_action = detected_action
            slots = detected_slots

        # Handle an existing reattempt request.
        if state.pending_action == "reattempt":

            if self.is_rejection(message):
                state.pending_action = None
                state.pending_slots = {}

                return {
                    "status": "rejected",
                    "reply": "No changes have been made.",
                    "execute_action": None,
                }

            # Check confirmation BEFORE date or slot validation.
            if self.is_confirmation(message):
                return {
                    "status": "confirmed",
                    "reply": "Your confirmation has been received.",
                    "execute_action": "reattempt",
                    "slots": state.pending_slots.copy(),
                }

            # Allow a new date to replace the previous date.
            if detected_action == "reattempt":
                state.pending_slots["day_offset"] = (
                    detected_slots["day_offset"]
                )

            # Collect a new or missing time slot.
            selected_slot = detect_delivery_slot(message)

            if selected_slot:
                state.pending_slots["slot"] = selected_slot

            # If the customer has not supplied new information,
            # preserve the pending confirmation.
            if detected_action != "reattempt" and not selected_slot:
                return {
                    "status": "awaiting_confirmation",
                    "reply": (
                        "Please reply yes to confirm or no to cancel "
                        "the requested change."
                    ),
                    "execute_action": None,
                }

            if "day_offset" not in state.pending_slots:
                return {
                    "status": "needs_information",
                    "reply": "Which day would you prefer for delivery?",
                    "execute_action": None,
                }

            if not state.pending_slots.get("slot"):
                return {
                    "status": "needs_information",
                    "reply": (
                        "Which delivery time would you prefer: "
                        "morning, afternoon or evening?"
                    ),
                    "execute_action": None,
                }

            validation = validate_proposed_action(
                action="reattempt",
                slots=state.pending_slots,
                message=message,
            )

            if not validation.allowed:
                return {
                    "status": "needs_information",
                    "reply": validation.reply,
                    "execute_action": None,
                    "reason": validation.reason,
                }

            return {
                "status": "awaiting_confirmation",
                "reply": validation.reply,
                "execute_action": None,
                "pending_action": "reattempt",
            }

        # Handle other pending actions.
        if state.pending_action:

            if self.is_confirmation(message):
                return {
                    "status": "confirmed",
                    "reply": "Your confirmation has been received.",
                    "execute_action": state.pending_action,
                    "slots": state.pending_slots.copy(),
                }

            if self.is_rejection(message):
                state.pending_action = None
                state.pending_slots = {}

                return {
                    "status": "rejected",
                    "reply": (
                        "No changes have been made. "
                        "Please let us know if you need other assistance."
                    ),
                    "execute_action": None,
                }

            return {
                "status": "awaiting_confirmation",
                "reply": (
                    "Please reply yes to confirm or no to cancel "
                    "the requested change."
                ),
                "execute_action": None,
            }

        if not proposed_action:
            return {
                "status": "needs_intent",
                "reply": (
                    "I can help you with your delivery. "
                    "Would you like to reschedule it?"
                ),
                "execute_action": None,
            }

        result = validate_proposed_action(
            action=proposed_action,
            slots=slots,
            message=message,
        )

        if result.handover:
            state.closed = True

        if not result.allowed:

            if proposed_action == "reattempt":
                state.pending_action = "reattempt"
                state.pending_slots = slots.copy()

            return {
                "status": "needs_information",
                "reply": result.reply,
                "execute_action": None,
                "reason": result.reason,
            }

        if result.requires_confirmation:
            state.pending_action = result.action
            state.pending_slots = slots.copy()

            return {
                "status": "awaiting_confirmation",
                "reply": result.reply,
                "execute_action": None,
                "pending_action": result.action,
            }

        return {
            "status": "completed",
            "reply": result.reply,
            "execute_action": result.action,
            "slots": slots,
        }

    def is_confirmation(self, message: str) -> bool:
        text = self.normalize_text(message)

        if re.search(
            r"\b(but|however|except|cancel|not|no)\b",
            text,
        ):
            return False

        return bool(
            re.match(
                r"^(yes|yeah|yep|sure|okay|ok|haan|ji|confirmed|confirm)\b",
                text,
            )
        ) or text in {
            "i confirm",
            "that is correct",
            "thats correct",
            "correct",
            "haan sahi hai",
            "haan bilkul",
            "ஆம்",
            "சரி",
            "ஆமாம்",
        }

    def is_rejection(self, message: str) -> bool:
        text = self.normalize_text(message)

        exact_rejections = {
            "no",
            "no thanks",
            "not correct",
            "wrong",
            "cancel",
            "cancel it",
            "no cancel",
            "no cancel it",
            "please cancel",
            "please cancel it",
            "nahi",
            "नहीं",
            "இல்லை",
        }

        if text in exact_rejections:
            return True

        rejection_patterns = [
            r"^no\b.*\b(cancel|stop)\b",
            r"^please\b.*\bcancel\b",
            r"^cancel\b",
            r"^i do not want\b",
            r"^i don't want\b",
        ]

        return any(
            re.search(pattern, text)
            for pattern in rejection_patterns
        )

    @staticmethod
    def normalize_text(message: str) -> str:
        return normalize_message(message)
