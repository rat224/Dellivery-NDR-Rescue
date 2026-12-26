
from dataclasses import dataclass, field
from typing import Any
import re

from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.services.policy import validate_proposed_action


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
        """
        Clear confirmation only after the corresponding TMS operation
        has been confirmed successful.
        """

        row = db.get(Conversation, conversation_id)

        if row is None:
            return False

        if row.pending_action != expected_action:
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

        if state.pending_action:

            if self.is_confirmation(message):
                # Preserve pending action until TMS reports success.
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
                        "Please let us know if you need any other delivery assistance."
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
            slots=slots or {},
            message=message,
        )

        if result.handover:
            state.closed = True

        if not result.allowed:
            return {
                "status": "needs_information",
                "reply": result.reply,
                "execute_action": None,
                "reason": result.reason,
            }

        if result.requires_confirmation:
            state.pending_action = result.action
            state.pending_slots = (slots or {}).copy()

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
            "slots": slots or {},
        }

    def is_confirmation(self, message: str) -> bool:
        text = self.normalize_text(message)

        if re.search(r"\b(but|however|except|cancel|not|no)\b", text):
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
        text = message.lower().strip()
        text = re.sub(r"[^\w\s]", " ", text)
        return " ".join(text.split())
