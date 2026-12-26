
import json
from pathlib import Path

path = Path(
    "data/dellivery_pack_v1.1/sample_conversations.jsonl"
)

print("===== SAMPLE CONVERSATION SCHEMA =====")

with open(path, encoding="utf-8") as file:

    for index, line in enumerate(file):

        if index >= 3:
            break

        record = json.loads(line)

        print(f"\nCONVERSATION {index + 1}")

        print("ID:", record.get("conversation_id"))
        print("Reason:", record.get("reason_code"))
        print("Language:", record.get("language"))
        print("City:", record.get("city"))
        print("Brand:", record.get("brand"))

        print("\nCustomer turns type:")
        print(type(record.get("customer_turns")).__name__)

        print("Customer turns:")
        print(json.dumps(
            record.get("customer_turns"),
            ensure_ascii=False,
            indent=2
        ))

        print("\nGold expected outcome:")
        print(json.dumps(
            record.get("gold"),
            ensure_ascii=False,
            indent=2
        ))

        print("\n" + "=" * 50)
