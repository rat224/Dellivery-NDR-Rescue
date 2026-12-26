
import asyncio
from collections import Counter

from app.config import settings
from app.integrations.tms_client import TMSClient


async def main():

    tms = TMSClient(
        settings.tms_base_url,
        settings.tms_api_key,
    )

    try:
        events = await tms.get_all_ndr(
            status="open",
            per_page=50,
        )

        reasons = Counter()
        languages = Counter()
        payments = Counter()
        brands = Counter()

        for event in events:

            reasons[event.get("reason_code", "UNKNOWN")] += 1

            customer = event.get("customer") or {}

            languages[
                customer.get("preferred_language", "UNKNOWN")
            ] += 1

            payments[
                event.get("payment_mode", "UNKNOWN")
            ] += 1

            brands[event.get("brand", "UNKNOWN")] += 1

        print("\n===== NDR ANALYSIS =====")
        print("Total events:", len(events))

        print("\nFailure reasons:")
        for name, count in reasons.most_common():
            print(f"{name}: {count}")

        print("\nCustomer languages:")
        for name, count in languages.most_common():
            print(f"{name}: {count}")

        print("\nPayment modes:")
        for name, count in payments.most_common():
            print(f"{name}: {count}")

        print("\nTop 10 brands:")
        for name, count in brands.most_common(10):
            print(f"{name}: {count}")

    finally:
        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
