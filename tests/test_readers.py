import csv
import json
import tempfile
import unittest
from pathlib import Path

from to_review.readers import (
    get_blacklist_addresses,
    get_known_assets_addresses,
    get_skip_addresses,
)
from utlis import normalize_address


class ReaderTests(unittest.TestCase):
    def test_known_assets_and_csv_lists_are_normalized_and_blank_rows_ignored(self):
        raw = "0:" + "44" * 32
        friendly = normalize_address(raw, to_raw=False)
        with tempfile.TemporaryDirectory() as temporary_dir:
            root = Path(temporary_dir) / "repo"
            review = root / "to_review"
            root.mkdir()
            review.mkdir()
            (root / "accounts.json").write_text(
                json.dumps([{"address": raw}]),
                encoding="utf-8",
            )
            (root / "not-a-list.json").write_text("{}", encoding="utf-8")

            blacklist = review / "blacklist.csv"
            with blacklist.open("w", encoding="utf-8", newline="") as output:
                writer = csv.writer(output)
                writer.writerow([friendly])
                writer.writerow([])
                writer.writerow([""])
            skip_list = review / "skip_list.csv"
            skip_list.write_text(raw + "\n\n", encoding="utf-8")

            known = get_known_assets_addresses(root)
            blacklisted = get_blacklist_addresses(blacklist)
            skipped = get_skip_addresses(skip_list)

        self.assertEqual(known, {friendly})
        self.assertEqual(blacklisted, {friendly})
        self.assertEqual(skipped, {friendly})


if __name__ == "__main__":
    unittest.main()
