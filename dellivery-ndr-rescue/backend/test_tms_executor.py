import asyncio
import uuid

from sqlalchemy import delete

from app.db import SessionLocal
from app.models.operation import TMSOperation
from app.services.tms_executor import (
    execute_confirmed_operation,
)


class FakeTMSClient:
    def __init__(self):
        self.calls = []

    async def request(
        self,
        method,
        path,
        params=None,
        payload=None,
        idempotency_key=None,
    ):
        self.calls.append({
            "method": method,
            "path": path,
            "payload": payload,
            "idempotency_key": idempotency_key,
        })

        return {"message": "Mock success"}


async def run_tests():
    db = SessionLocal()
    tms = FakeTMSClient()

    awb = f"MOCK-{uuid.uuid4().hex[:12]}"

    try:
        print("TEST 1: Reject missing confirmation")

        try:
            await execute_confirmed_operation(
                db,
                tms,
                awb=awb,
                action="prepaid",
                data={},
                confirmed=False,
            )
            raise AssertionError("Expected confirmation error")
        except ValueError:
            pass

        assert len(tms.calls) == 0
        print("PASS: No TMS request without confirmation")

        print("TEST 2: Execute confirmed prepaid action")

        result = await execute_confirmed_operation(
            db,
            tms,
            awb=awb,
            action="prepaid",
            data={},
            confirmed=True,
        )

        assert result["executed"] is True
        assert result["status"] == "succeeded"
        assert len(tms.calls) == 1
        print("PASS: Confirmed operation executed once")

        print("TEST 3: Block duplicate operation")

        duplicate = await execute_confirmed_operation(
            db,
            tms,
            awb=awb,
            action="prepaid",
            data={},
            confirmed=True,
        )

        assert duplicate["executed"] is False
        assert duplicate["status"] == "succeeded"
        assert len(tms.calls) == 1
        print("PASS: Duplicate did not reach TMS")

        print("TEST 4: Verify persisted operation")

        operation = db.query(TMSOperation).filter_by(
            awb=awb
        ).one()

        assert operation.status == "succeeded"
        print("PASS: Operation persisted in PostgreSQL")

        print("\nALL TMS EXECUTOR TESTS PASSED")

    finally:
        db.execute(
            delete(TMSOperation).where(
                TMSOperation.awb == awb
            )
        )
        db.commit()
        db.close()


if __name__ == "__main__":
    asyncio.run(run_tests())
