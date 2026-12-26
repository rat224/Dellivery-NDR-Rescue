
import hashlib
import json

from sqlalchemy.orm import Session

from app.config import settings
from app.integrations.tms_client import (
    TMSClient,
    validate_reattempt_date,
)
from app.services.operation_journal import (
    reserve_operation,
    update_operation_status,
)


class TMSExecutionError(Exception):
    pass


def canonical_hash(payload: dict) -> str:
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def build_payload(action: str, data: dict) -> tuple[str, dict]:

    if action == "reattempt":
        date = data["date"]
        slot = data["slot"]

        validate_reattempt_date(date)

        if slot not in ("morning", "afternoon", "evening"):
            raise ValueError("Invalid delivery slot")

        return "reattempt", {
            "date": date,
            "slot": slot,
            "note": data.get("note", ""),
        }

    if action == "prepaid":
        return "payment-mode", {"mode": "prepaid"}

    if action == "rto":
        reason = data.get("reason")

        if not reason:
            raise ValueError("RTO reason is required")

        return "rto", {"reason": reason}

    if action == "opt_out":
        return "opt-out", {}

    raise ValueError(
        "Unsupported action. Address updates require "
        "pincode serviceability validation first."
    )


async def execute_confirmed_operation(
    db: Session,
    tms: TMSClient,
    *,
    awb: str,
    action: str,
    data: dict,
    confirmed: bool,
    conversation_id: str | None = None,
) -> dict:
    """
    Execute a confirmed TMS operation safely.

    Dry-run mode never sends an HTTP request.
    Real writes require explicit configuration.
    """

    if not confirmed:
        raise ValueError("Customer confirmation is required.")

    if not awb or not awb.strip():
        raise ValueError("AWB is required.")

    if conversation_id is not None and not conversation_id.strip():
        raise ValueError("Conversation ID cannot be empty.")

    endpoint_action, payload = build_payload(action, data)

    # SAFETY CHECK 1: Dry-run mode.
    # Return a simulation without creating a journal entry
    # or sending any request to the TMS.
    if settings.tms_dry_run:
        return {
            "executed": False,
            "simulated": True,
            "status": "dry_run",
            "reason": "TMS dry-run mode is enabled.",
            "action": action,
            "endpoint_action": endpoint_action,
            "payload": payload,
        }

    # SAFETY CHECK 2: Real writes require explicit permission.
    if not settings.tms_write_enabled:
        raise TMSExecutionError(
            "TMS writes are disabled. No external request was sent."
        )

    idempotency_key = TMSClient.idempotency_key(
        awb,
        endpoint_action,
        payload,
    )

    request_hash = canonical_hash(payload)

    # Persist the operation before calling the external TMS.
    operation, created = reserve_operation(
        db,
        idempotency_key=idempotency_key,
        awb=awb,
        action=action,
        request_hash=request_hash,
        conversation_id=conversation_id,
        endpoint_action=endpoint_action,
        request_payload=payload,
    )

    if not created:
        return {
            "executed": False,
            "reason": "operation_already_exists",
            "operation_id": operation.id,
            "status": operation.status,
        }

    try:
        response = await tms.request(
            "POST",
            f"/v1/shipments/{awb}/{endpoint_action}",
            payload=payload,
            idempotency_key=idempotency_key,
        )

    except Exception as exc:
        update_operation_status(
            db,
            operation_id=operation.id,
            new_status="unknown",
            error_code=type(exc).__name__,
        )

        raise TMSExecutionError(
            "TMS outcome is uncertain. Reconcile before retrying."
        ) from exc

    update_operation_status(
        db,
        operation_id=operation.id,
        new_status="succeeded",
    )

    return {
        "executed": True,
        "simulated": False,
        "operation_id": operation.id,
        "status": "succeeded",
        "response": response,
    }
