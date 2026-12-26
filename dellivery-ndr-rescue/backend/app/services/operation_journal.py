
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.operation import TMSOperation


class IdempotencyConflict(Exception):
    """Raised when an idempotency key is reused for another request."""


class InvalidOperationTransition(Exception):
    """Raised when an operation status transition is not allowed."""


def reserve_operation(
    db: Session,
    *,
    idempotency_key: str,
    awb: str,
    action: str,
    request_hash: str,
    conversation_id: str | None = None,
    endpoint_action: str | None = None,
    request_payload: dict | None = None,
) -> tuple[TMSOperation, bool]:
    """
    Atomically reserve an operation.

    Returns:
        (operation, created)

    created=True means this caller reserved the operation.
    created=False means the idempotency key already existed.
    """

    statement = (
        insert(TMSOperation)
        .values(
            idempotency_key=idempotency_key,
            awb=awb,
            action=action,
            request_hash=request_hash,
            conversation_id=conversation_id,
            endpoint_action=endpoint_action,
            request_payload=request_payload,
            status="pending",
        )
        .on_conflict_do_nothing(
            index_elements=[TMSOperation.idempotency_key]
        )
        .returning(TMSOperation.id)
    )

    try:
        inserted_id = db.execute(statement).scalar_one_or_none()
        db.commit()

        operation = db.execute(
            select(TMSOperation).where(
                TMSOperation.idempotency_key == idempotency_key
            )
        ).scalar_one()

    except Exception:
        db.rollback()
        raise

    # Always validate the original request identity.
    if (
        operation.awb != awb
        or operation.action != action
        or operation.request_hash != request_hash
    ):
        raise IdempotencyConflict(
            "This idempotency key belongs to a different request."
        )

    # A new conversation must not silently reuse another conversation's
    # operation. Legacy rows with NULL conversation_id remain readable.
    if (
        conversation_id is not None
        and operation.conversation_id is not None
        and operation.conversation_id != conversation_id
    ):
        raise IdempotencyConflict(
            "This operation belongs to another conversation."
        )

    # Validate the stored endpoint and payload when both sides provide them.
    if (
        endpoint_action is not None
        and operation.endpoint_action is not None
        and operation.endpoint_action != endpoint_action
    ):
        raise IdempotencyConflict("TMS endpoint does not match.")

    if (
        request_payload is not None
        and operation.request_payload is not None
        and operation.request_payload != request_payload
    ):
        raise IdempotencyConflict("Stored request payload does not match.")

    return operation, inserted_id is not None


def update_operation_status(
    db: Session,
    *,
    operation_id: int,
    new_status: str,
    tms_http_status: int | None = None,
    error_code: str | None = None,
) -> TMSOperation:
    allowed_statuses = {
        "pending",
        "succeeded",
        "failed",
        "unknown",
    }

    if new_status not in allowed_statuses:
        raise InvalidOperationTransition(
            "Unsupported operation status."
        )

    try:
        operation = db.execute(
            select(TMSOperation)
            .where(TMSOperation.id == operation_id)
            .with_for_update()
        ).scalar_one()

        if operation.status != "pending":
            raise InvalidOperationTransition(
                f"Cannot change status from {operation.status}."
            )

        operation.status = new_status
        operation.tms_http_status = tms_http_status
        operation.error_code = error_code

        if new_status in {"succeeded", "failed"}:
            operation.completed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(operation)

        return operation

    except Exception:
        db.rollback()
        raise


def get_operation_by_key(
    db: Session,
    idempotency_key: str,
) -> TMSOperation | None:
    return db.execute(
        select(TMSOperation).where(
            TMSOperation.idempotency_key == idempotency_key
        )
    ).scalar_one_or_none()


def get_operation_by_id(
    db: Session,
    operation_id: int,
) -> TMSOperation | None:
    return db.get(TMSOperation, operation_id)


def get_unresolved_operations(
    db: Session,
    limit: int = 100,
) -> list[TMSOperation]:
    if not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500.")

    return list(
        db.execute(
            select(TMSOperation)
            .where(
                TMSOperation.status.in_(["pending", "unknown"])
            )
            .order_by(TMSOperation.created_at.asc())
            .limit(limit)
        ).scalars().all()
    )
