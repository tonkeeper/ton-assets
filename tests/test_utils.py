import base64
import unittest

from utlis import crc16, normalize_address


class NormalizeAddressTests(unittest.TestCase):
    def test_raw_and_friendly_addresses_round_trip(self):
        raw = "-1:" + "ab" * 32
        friendly = normalize_address(raw, to_raw=False)

        self.assertEqual(normalize_address(friendly, to_raw=True), raw)
        self.assertEqual(normalize_address(raw.upper(), True), raw)

    def test_testnet_friendly_address_and_signed_workchain(self):
        payload = bytes([0x91, 0xFF]) + bytes(range(32))
        friendly_bytes = payload + bytes(crc16(payload))
        friendly = base64.urlsafe_b64encode(friendly_bytes).decode("ascii")

        self.assertEqual(
            normalize_address(friendly, to_raw=True),
            "-1:" + bytes(range(32)).hex(),
        )

    def test_invalid_friendly_checksum_is_rejected(self):
        friendly = normalize_address("0:" + "12" * 32, to_raw=False)
        payload = bytearray(base64.urlsafe_b64decode(friendly))
        payload[-1] ^= 1
        invalid = base64.urlsafe_b64encode(payload).decode("ascii")

        with self.assertRaisesRegex(ValueError, "checksum"):
            normalize_address(invalid, to_raw=True)

    def test_invalid_tags_and_raw_payloads_are_rejected(self):
        payload = bytes([0x21, 0]) + bytes(32)
        friendly = base64.urlsafe_b64encode(payload + bytes(crc16(payload))).decode("ascii")
        with self.assertRaisesRegex(ValueError, "tag"):
            normalize_address(friendly, to_raw=True)

        with self.assertRaisesRegex(ValueError, "raw address"):
            normalize_address("0:1234", to_raw=True)

    def test_workchain_outside_friendly_range_cannot_be_encoded(self):
        with self.assertRaisesRegex(ValueError, "cannot be encoded"):
            normalize_address("128:" + "00" * 32, to_raw=False)


if __name__ == "__main__":
    unittest.main()
