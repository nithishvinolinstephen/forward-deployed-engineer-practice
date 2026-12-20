"""The storekeeper: reads and writes the JSON file. Never decides anything."""

import json
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "invoices.json"


def load_invoices() -> list[dict]:
    if not DATA_FILE.exists():
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_invoices(invoices: list[dict]) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(invoices, f, indent=2)
