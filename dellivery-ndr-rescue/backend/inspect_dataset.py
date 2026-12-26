import csv
import json
import sqlite3
import zipfile
from pathlib import Path

ZIP_PATH = Path("data/dellivery_pack_v1.1.zip")
OUTPUT_DIR = Path("data/extracted")


def inspect_zip():
    if not ZIP_PATH.exists():
        print(f"Dataset not found: {ZIP_PATH}")
        print("Download the pilot ZIP and save it in data/")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH) as archive:
        print("\n===== DATASET FILE INVENTORY =====")
        for item in archive.infolist():
            if not item.is_dir():
                print(f"{item.filename} | {item.file_size} bytes")
        archive.extractall(OUTPUT_DIR)

    print("\n===== CONTENT INSPECTION =====")
    for path in OUTPUT_DIR.rglob("*"):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        print(f"\nFILE: {path.relative_to(OUTPUT_DIR)}")
        try:
            if suffix == ".csv":
                with path.open(encoding="utf-8-sig", newline="") as file:
                    reader = csv.DictReader(file)
                    rows = sum(1 for _ in reader)
                    print("Rows:", rows, "Columns:", reader.fieldnames)
            elif suffix == ".json":
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    print("Records:", len(data))
                    if data and isinstance(data[0], dict):
                        print("Fields:", list(data[0].keys()))
                elif isinstance(data, dict):
                    print("Top-level keys:", list(data.keys()))
            elif suffix in {".txt", ".md"}:
                content = path.read_text(encoding="utf-8", errors="replace")
                print("Characters:", len(content), "Preview:", content[:300])
            elif suffix in {".sqlite", ".db"}:
                connection = sqlite3.connect(path)
                tables = connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
                for (table,) in tables:
                    count = connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                    print(f"Table: {table}, Rows: {count}")
                connection.close()
        except Exception as error:
            print("Inspection error:", type(error).__name__)


if __name__ == "__main__":
    inspect_zip()
