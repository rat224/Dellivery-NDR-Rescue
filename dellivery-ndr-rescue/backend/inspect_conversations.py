
from pathlib import Path
import json
import csv

ROOT = Path("data/dellivery_pack_v1.1")

def inspect():

    if not ROOT.exists():
        print("Dataset folder not found:", ROOT.resolve())
        return

    print("\n===== DELLIVERY PILOT DATASET =====")

    files = list(ROOT.rglob("*"))

    for path in files:

        if not path.is_file():
            continue

        print(f"\nFILE: {path.relative_to(ROOT)}")
        print("SIZE:", path.stat().st_size, "bytes")

        suffix = path.suffix.lower()

        try:

            if suffix == ".json":

                data = json.loads(
                    path.read_text(encoding="utf-8")
                )

                print("TYPE:", type(data).__name__)

                if isinstance(data, list):
                    print("RECORD COUNT:", len(data))

                    if data and isinstance(data[0], dict):
                        print("FIELDS:", list(data[0].keys()))

                elif isinstance(data, dict):
                    print("FIELDS:", list(data.keys()))

            elif suffix == ".jsonl":

                with open(path, encoding="utf-8") as f:
                    records = [
                        json.loads(line)
                        for line in f if line.strip()
                    ]

                print("RECORD COUNT:", len(records))

                if records and isinstance(records[0], dict):
                    print("FIELDS:", list(records[0].keys()))

            elif suffix == ".csv":

                with open(
                    path,
                    encoding="utf-8-sig",
                    newline=""
                ) as f:

                    reader = csv.DictReader(f)
                    rows = list(reader)

                    print("RECORD COUNT:", len(rows))
                    print("FIELDS:", reader.fieldnames)

            elif suffix in [".txt", ".md"]:

                content = path.read_text(
                    encoding="utf-8",
                    errors="replace"
                )

                print("CHARACTERS:", len(content))
                print("PREVIEW:", content[:200])

            else:
                print("FORMAT:", suffix or "No extension")

        except Exception as error:
            print("INSPECTION ERROR:", str(error))


if __name__ == "__main__":
    inspect()
