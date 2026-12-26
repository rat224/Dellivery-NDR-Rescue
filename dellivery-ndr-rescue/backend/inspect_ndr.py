import asyncio
from app.config import settings
from app.integrations.tms_client import TMSClient


async def main():
    tms = TMSClient(
        settings.tms_base_url,
        settings.tms_api_key
    )

    try:
        result = await tms.get_ndr(
            status="open",
            page=1,
            per_page=1
        )

        event = result["data"][0]

        print("NDR ID:", event.get("ndr_id"))
        print("AWB:", event.get("awb"))
        print("Brand:", event.get("brand"))
        print("Failure reason:", event.get("reason_code"))
        print("Courier remark:", event.get("courier_remark"))
        print("Payment mode:", event.get("payment_mode"))
        print("Attempt:", event.get("attempt_no"))

        print("\nCustomer fields:",
              list(event.get("customer", {}).keys()))

        print("Address fields:",
              list(event.get("address", {}).keys()))

    finally:
        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())