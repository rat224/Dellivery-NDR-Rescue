
import asyncio
from app.db import SessionLocal
from app.services.tms_executor import execute_confirmed_operation


class FakeTMS:
    async def request(self, *args, **kwargs):
        raise AssertionError("Real TMS request must NOT be called")


async def main():
    db = SessionLocal()

    try:
        result = await execute_confirmed_operation(
            db,
            FakeTMS(),
            awb="TEST-SANDBOX-001",
            action="reattempt",
            data={
                "date": "2026-12-28",
                "slot": "morning",
                "note": "Dry-run test",
            },
            confirmed=True,
            conversation_id="dry-run-test",
        )

        print(result)

    finally:
        db.close()


asyncio.run(main())
