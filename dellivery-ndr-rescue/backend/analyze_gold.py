
import json
from pathlib import Path
from collections import Counter, defaultdict

DATASET = Path(
    "data/dellivery_pack_v1.1/sample_conversations.jsonl"
)


def main():

    action_counts = Counter()
    reason_counts = Counter()
    language_counts = Counter()
    action_examples = defaultdict(list)
    empty_turns = 0
    total = 0

    with DATASET.open(encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            record = json.loads(line)
            total += 1

            gold = record.get("gold") or {}
            action = gold.get("action", "UNKNOWN")

            action_counts[action] += 1
            reason_counts[record.get("reason_code")] += 1
            language_counts[record.get("language")] += 1

            turns = record.get("customer_turns") or []

            if not turns:
                empty_turns += 1

            if len(action_examples[action]) < 2:
                action_examples[action].append({
                    "conversation_id": record.get("conversation_id"),
                    "reason": record.get("reason_code"),
                    "language": record.get("language"),
                    "turn_count": len(turns),
                    "gold_fields": list(gold.keys()),
                })

    print("\n===== EVALUATION DATASET ANALYSIS =====")
    print("Total conversations:", total)
    print("No customer turns:", empty_turns)

    print("\n===== EXPECTED ACTIONS =====")

    for action, count in action_counts.most_common():
        print(f"{action}: {count}")

    print("\n===== FAILURE REASONS =====")

    for reason, count in reason_counts.most_common():
        print(f"{reason}: {count}")

    print("\n===== LANGUAGES =====")

    for language, count in language_counts.most_common():
        print(f"{language}: {count}")

    print("\n===== ACTION FIELD STRUCTURES =====")

    for action, examples in action_examples.items():

        print(f"\nACTION: {action}")

        for example in examples:
            print(example)


if __name__ == "__main__":
    main()