import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

import parser
from utlis import normalize_address


class FakeResponse:
    status_code = 200

    @staticmethod
    def json():
        return {"interfaces": ["nft_item"]}


class FakeSession:
    def __init__(self, response=None, exception=None):
        self.response = response or FakeResponse()
        self.exception = exception
        self.calls = []

    def get(self, url, timeout):
        self.calls.append((url, timeout))
        if self.exception:
            raise self.exception
        return self.response


class ParserTests(unittest.TestCase):
    def test_asset_type_classification(self):
        self.assertTrue(parser.is_asset_to_blacklist(["jetton_master"]))
        self.assertTrue(parser.is_asset_to_blacklist(["wallet", "nft_collection"]))
        self.assertFalse(parser.is_asset_to_blacklist(["wallet", "contract"]))
        self.assertFalse(parser.is_asset_to_blacklist(None))

    def test_tonapi_uses_timeout_and_handles_request_failure(self):
        session = FakeSession()
        self.assertEqual(parser.get_types_from_tonapi("EQtest", session), ["nft_item"])
        self.assertEqual(session.calls[0][1], (5, 20))

        failed = FakeSession(exception=requests.Timeout("offline"))
        self.assertEqual(parser.get_types_from_tonapi("EQtest", failed), [])

    def test_directory_collection_is_deterministic_deduplicated_and_does_not_chdir(self):
        nft_raw = "0:" + "11" * 32
        regular_raw = "0:" + "22" * 32
        nft_friendly = normalize_address(nft_raw, to_raw=False)
        regular_friendly = normalize_address(regular_raw, to_raw=False)

        with tempfile.TemporaryDirectory() as temporary_dir:
            assets_dir = Path(temporary_dir) / "assets"
            category_a = assets_dir / "a-category"
            category_z = assets_dir / "z-category"
            category_a.mkdir(parents=True)
            category_z.mkdir()

            metadata = {
                "metadata": {
                    "label": "Example",
                    "category": "community",
                    "website": "https://example.org",
                    "description": "Example assets",
                }
            }
            (category_a / "01.json").write_text(
                json.dumps({**metadata, "addresses": [{"address": nft_raw}]}),
                encoding="utf-8",
            )
            (category_a / "02.json").write_text(
                json.dumps({**metadata, "addresses": [{"address": regular_raw}]}),
                encoding="utf-8",
            )
            (category_z / "duplicate.json").write_text(
                json.dumps({**metadata, "addresses": [{"address": nft_friendly}]}),
                encoding="utf-8",
            )
            (category_a / "ignored.txt").write_text("not JSON", encoding="utf-8")

            current_dir = Path.cwd()
            with patch(
                "parser.get_types_from_tonapi",
                side_effect=lambda address, session=None: (
                    ["jetton_master"] if address == nft_friendly else ["wallet"]
                ),
            ) as get_types:
                assets = parser.get_assets_from_dirs(assets_dir, set(), session=object())

            self.assertEqual(Path.cwd(), current_dir)
            self.assertEqual(get_types.call_count, 2)
            self.assertEqual([item.address for item in assets["blacklist"]], [nft_friendly])
            self.assertEqual([item.address for item in assets["whitelist"]], [regular_friendly])

    def test_known_address_is_skipped_before_api_lookup(self):
        raw = "0:" + "33" * 32
        friendly = normalize_address(raw, to_raw=False)
        with tempfile.TemporaryDirectory() as temporary_dir:
            data_file = Path(temporary_dir) / "assets.json"
            data_file.write_text(
                json.dumps(
                    {
                        "metadata": {},
                        "addresses": [{"address": raw}],
                    }
                ),
                encoding="utf-8",
            )
            with patch("parser.get_types_from_tonapi") as get_types:
                result = parser.get_asset_from_json_file(data_file, {friendly})

        self.assertEqual(result, {"blacklist": [], "whitelist": []})
        get_types.assert_not_called()


if __name__ == "__main__":
    unittest.main()
