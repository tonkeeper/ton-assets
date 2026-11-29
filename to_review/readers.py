"""Read known, blacklisted, and skipped TON addresses for the review parser."""

import csv
import json
import logging
from pathlib import Path
from utlis import normalize_address

ROOT_DIR = Path(__file__).resolve().parent.parent
TO_REVIEW_DIR = Path(__file__).resolve().parent


def get_known_assets_addresses(root_dir: Path = ROOT_DIR) -> set[str]:
    """Read addresses from the generated root JSON files in canonical form."""
    root_dir = Path(root_dir)
    addresses = set()
    for file in sorted(root_dir.glob("*.json"), key=lambda item: item.name.lower()):
        with file.open("r", encoding="utf-8") as source:
            data = json.load(source)
        if not isinstance(data, list):
            logging.warning("%s: expected a JSON list; ignoring it", file)
            continue

        for index, item in enumerate(data):
            if not isinstance(item, dict) or not item.get("address"):
                continue
            try:
                addresses.add(normalize_address(item["address"], to_raw=False))
            except (TypeError, ValueError) as exc:
                logging.warning("%s[%d]: ignoring invalid address: %s", file, index, exc)
    return addresses


def _read_address_csv(file: Path) -> set[str]:
    file = Path(file)
    addresses = set()
    if not file.exists():
        return addresses

    with file.open("r", encoding="utf-8", newline="") as source:
        for row_number, row in enumerate(csv.reader(source), start=1):
            if not row or not row[0].strip():
                continue
            try:
                addresses.add(normalize_address(row[0], to_raw=False))
            except (TypeError, ValueError) as exc:
                logging.warning("%s:%d: ignoring invalid address: %s", file, row_number, exc)
    return addresses


def get_blacklist_addresses(file: Path = TO_REVIEW_DIR / "blacklist.csv") -> set[str]:
    return _read_address_csv(file)


def get_skip_addresses(file: Path = TO_REVIEW_DIR / "skip_list.csv") -> set[str]:
    return _read_address_csv(file)
