import hashlib
import uuid

from sqlalchemy import delete

from app.db import SessionLocal
from app.models.operation import TMSOperation
from app.services.operation_journal import (
    IdempotencyConflict,
    InvalidOperationTransition,
    reserve_operation,
    update_operation_status,
)


def run_tests():
    db = SessionLocal()
    key = f"test-{uuid.uuid4().hex}"
    awb = f"TEST-{uuid.uuid4().hex[:12]}"
    request_hash = hashlib.sha256(
        b"test-reattempt-request"
    ).hexdigest()

    try:
        print("TEST 1: Reserve a new operation")

        operation, created = reserve_operation(
            db,
            idempotency_key=key,
            awb=awb,
            action="reattempt",
            request_hash=request_hash,
        )

        assert created is True
        assert operation.status == "pending"
        print("PASS: Operation reserved")

        print("TEST 2: Duplicate reservation")

        duplicate, created = reserve_operation(
            db,
            idempotency_key=key,
            awb=awb,
            action="reattempt",
            request_hash=request_hash,
        )

        assert created is False
        assert duplicate.id == operation.id
        print("PASS: Duplicate was not reserved again")

        print("TEST 3: Different request with same key")

        try:
            reserve_operation(
                db,
                idempotency_key=key,
                awb=awb,
                action="address_update",
                request_hash=request_hash,
            )
            raise AssertionError("Expected IdempotencyConflict")

        except IdempotencyConflict:
            print("PASS: Conflicting request rejected")

        print("TEST 4: Mark operation successful")

        updated = update_operation_status(
            db,
            operation_id=operation.id,
            new_status="succeeded",
            tms_http_status=200,
        )

        assert updated.status == "succeeded"
        assert updated.tms_http_status == 200
        assert updated.completed_at is not None
        print("PASS: Operation marked successful")

        print("TEST 5: Prevent terminal operation from changing")

        try:
            update_operation_status(
                db,
                operation_id=operation.id,
                new_status="pending",
            )
            raise AssertionError("Expected InvalidOperationTransition")

        except InvalidOperationTransition:
            print("PASS: Terminal operation cannot be reset")

        print("\nALL OPERATION JOURNAL TESTS PASSED")

    finally:
        db.execute(
            delete(TMSOperation).where(
                TMSOperation.idempotency_key == key
            )
        )
        db.commit()
        db.close()


if __name__ == "__main__":
    run_tests()
