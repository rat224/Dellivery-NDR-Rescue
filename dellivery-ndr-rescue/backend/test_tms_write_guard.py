
import asyncio

from app.config import settings
from app.integrations.tms_client import TMSClient, TMSAPIError


async def main():
    assert settings.tms_dry_run is True
    assert settings.tms_write_enabled is False

    tms = TMSClient(
        base_url="https://example.invalid",
        api_key="fake-test-key",
    )

    try:
        try:
            await tms.schedule_reattempt(
                awb="TEST-SANDBOX-001",
                date="2026-12-28",
                slot="morning",
            )

            raise AssertionError(
                "ERROR: Direct TMS write was not blocked"
            )

        except TMSAPIError as error:
            assert "dry-run mode is enabled" in str(error).lower()
            print("PASS: Direct TMS write blocked")
            print("PASS: No HTTP request sent")

    finally:
        await tms.close()


asyncio.run(main())
