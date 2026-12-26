
import json
from pathlib import Path

DATASET = Path(
    "data/dellivery_pack_v1.1/sample_conversations.jsonl"
)

examples = {}

with DATASET.open(encoding="utf-8") as file:

    for line in file:
        if not line.strip():
            continue

        record = json.loads(line)
        gold = record.get("gold") or {}
        action = gold.get("action", "UNKNOWN")

        if action not in examples:
            examples[action] = record

print("\n===== COMPLETE GOLD OUTCOME SCHEMAS =====")

for action, record in examples.items():

    print("\nACTION:", action)
    print("CONVERSATION:", record["conversation_id"])
    print("REASON:", record["reason_code"])
    print("LANGUAGE:", record["language"])

    print("\nCUSTOMER TURNS:")
    for turn in record.get("customer_turns", []):
        print("-", turn)

    print("\nEXPECTED GOLD:")
    print(json.dumps(
        record["gold"],
        ensure_ascii=False,
        indent=2
    ))

    print("=" * 60)
