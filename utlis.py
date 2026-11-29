"""TON address normalization helpers."""

import base64
import binascii
import re


_FRIENDLY_TAGS = {0x11, 0x51}
_RAW_ADDRESS_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def normalize_address(a, to_raw):
    """Normalize a TON address to raw ``workchain:hex`` or friendly base64.

    Friendly addresses are validated (length, tag, and CRC16) before they are
    accepted. Raw addresses must contain exactly 32 bytes. Friendly output is
    always bounceable and uses the mainnet flag, matching the repository's
    existing canonical display format.
    """
    if not isinstance(a, str):
        raise ValueError("address must be a string")

    address = a.strip()
    if not address:
        raise ValueError("address must not be empty")

    if ":" in address:
        parts = address.split(":")
        if len(parts) != 2:
            raise ValueError("invalid address %s" % a)
        try:
            workchain = int(parts[0], 10)
        except ValueError as exc:
            raise ValueError("invalid workchain in address %s" % a) from exc
        if not -(2**31) <= workchain < 2**31 or not _RAW_ADDRESS_RE.fullmatch(parts[1]):
            raise ValueError("invalid raw address %s" % a)
        addr = bytes.fromhex(parts[1])
    else:
        if len(address) != 48:
            raise ValueError("invalid friendly address length %s" % a)
        try:
            raw = base64.b64decode(address, altchars=b"-_", validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("invalid friendly address %s" % a) from exc

        if len(raw) != 36:
            raise ValueError("invalid friendly address payload length %s" % a)
        if raw[0] & 0x7F not in _FRIENDLY_TAGS:
            raise ValueError("invalid friendly address tag %s" % a)
        if raw[34:36] != bytes(crc16(raw[:34])):
            raise ValueError("invalid friendly address checksum %s" % a)

        workchain = raw[1] if raw[1] < 0x80 else raw[1] - 0x100
        addr = raw[2:34]

    if to_raw:
        return "%d:%s" % (workchain, addr.hex())

    if not -128 <= workchain <= 127:
        raise ValueError("workchain %d cannot be encoded in a friendly address" % workchain)

    human = bytearray(36)
    human[0] = 0x11
    human[1] = workchain & 0xFF
    human[2:34] = addr
    human[34:] = crc16(human[:34])
    return base64.urlsafe_b64encode(human).decode("ascii")


def crc16(data):
    """Return the TON CRC16-CCITT checksum as a two-byte tuple."""
    poly = 0x1021
    reg = 0
    message = bytes(data) + bytes(2)

    for byte in message:
        mask = 0x80
        while mask > 0:
            reg <<= 1
            if byte & mask:
                reg += 1
            mask >>= 1
            if reg > 0xFFFF:
                reg &= 0xFFFF
                reg ^= poly
    return reg // 256, reg % 256
