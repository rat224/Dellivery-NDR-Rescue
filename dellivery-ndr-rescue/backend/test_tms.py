import asyncio

from app.config import settings
from app.integrations.tms_client import TMSClient


async def main():
    if not settings.tms_api_key:
        raise RuntimeError("Set TMS_API_KEY in .env first")

    tms = TMSClient(settings.tms_base_url, settings.tms_api_key)
    try:
        print("1. Testing NDR API...")
        result = await tms.get_ndr(status="open", page=1, per_page=5)
        print("Response keys:", list(result.keys()))

        print("\n2. Testing pagination...")
        events = await tms.get_all_ndr(status="open", per_page=50)
        print("Total NDR events:", len(events))

        if events:
            print("First event fields:", list(events[0].keys()))
            awb = events[0].get("awb")
            if awb:
                print("\n3. Testing shipment lookup...")
                shipment = await tms.get_shipment(awb)
                print("Shipment fields:", list(shipment.keys()))
        print("\nTMS integration test completed.")
    finally:
        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
