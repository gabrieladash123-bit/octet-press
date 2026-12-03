import hashlib
import re

import pytest


NUMBER = 8259
SOURCE = "https://www.rfc-editor.org/rfc/rfc8259.txt"
BODY = b"Request for Comments: 8259\n" + b"measured counts define a compact byte codebook. " * 40


@pytest.fixture
def contract(direct_deploy):
    return direct_deploy("contracts/octet_press.py", sdk_version="v0.2.16")


def provide(vm, payload=BODY, status=200):
    vm.clear_mocks()
    vm.mock_web(re.escape(SOURCE), {"status": status, "body": payload})


def test_codebook_and_all_256_octets_roundtrip(direct_vm, contract, direct_bob):
    provide(direct_vm)
    with direct_vm.prank(direct_bob):
        book = contract.build(NUMBER)
    assert direct_vm.run_validator() is True
    assert book["source_sha256"] == hashlib.sha256(BODY).hexdigest()
    assert book["observed_bytes"] == len(BODY)
    assert book["frequencies"][255] == 0
    assert book["lengths"][255] > 0
    widths = book["lengths"]
    depth = max(widths)
    assert sum(1 << (depth - width) for width in widths) == 1 << depth
    assert contract.get_book(book["id"]) == book
    data = bytes(range(256)) * 2
    encoded = contract.encode(book["id"], data.hex())
    assert encoded["bit_length"] == 2 * sum(widths)
    assert contract.decode(book["id"], encoded["payload_hex"], encoded["bit_length"]) == data.hex()


def test_padding_and_truncated_prefix_rejected(direct_vm, contract):
    provide(direct_vm)
    book = contract.build(NUMBER)
    key = book["id"]
    octet = next(index for index, width in enumerate(book["lengths"]) if width > 1 and width % 8 != 0)
    encoded = contract.encode(key, bytes([octet]).hex())
    bits = encoded["bit_length"]
    raw = bytearray.fromhex(encoded["payload_hex"])
    raw[-1] |= 1
    assert contract.decode(key, raw.hex(), bits) is None
    shortened = bits - 1
    raw = bytearray.fromhex(encoded["payload_hex"])[:(shortened + 7) // 8]
    raw[-1] &= 255 << ((-shortened) % 8)
    assert contract.decode(key, raw.hex(), shortened) is None
    assert contract.decode(key, encoded["payload_hex"] + "00", bits) is None
    assert contract.decode(key, "", bits) is None


def test_frame_validation_limits_and_empty_message(direct_vm, contract):
    provide(direct_vm)
    key = contract.build(NUMBER)["id"]
    assert contract.encode(key, "") == {"payload_hex": "", "bit_length": 0}
    assert contract.decode(key, "", 0) == ""
    for bad in ("ab  cd", "A0", "z0", "f", "00" * 513):
        assert contract.encode(key, bad) is None
    assert contract.decode("0" * 64, "", 0) is None
    # Append a single codeword to a full-size message through the raw bit representation.
    item = contract.encode(key, "20")
    bits = item["bit_length"]
    code = int(item["payload_hex"], 16) >> ((-bits) % 8)
    stream = f"{code:0{bits}b}" * 513
    byte_count = (len(stream) + 7) // 8
    frame = (int(stream, 2) << ((-len(stream)) % 8)).to_bytes(byte_count, "big")
    assert contract.decode(key, frame.hex(), len(stream)) is None


def test_same_histogram_different_origin_bytes_rejects_consensus(direct_vm, contract):
    provide(direct_vm, BODY + b"ab")
    first = contract.build(NUMBER)
    provide(direct_vm, BODY + b"ba")
    assert direct_vm.run_validator() is False
    second = contract.build(NUMBER)
    assert first["frequencies"] == second["frequencies"] and first["lengths"] == second["lengths"]
    assert first["id"] != second["id"]


@pytest.mark.parametrize("payload,status,error", [
    (BODY, 404, "RFC text unavailable or outside byte bounds"),
    (b"tiny", 200, "RFC text unavailable or outside byte bounds"),
    (BODY.replace(b"8259", b"82590"), 200, "Response does not identify the requested RFC"),
])
def test_bad_rfc_response_fails_closed(direct_vm, contract, payload, status, error):
    provide(direct_vm, payload, status)
    with direct_vm.expect_revert(error):
        contract.build(NUMBER)


def test_rfc_id_is_bounded_before_fetching(direct_vm, contract):
    with direct_vm.expect_revert("Expected an RFC number from 1 through 19999"):
        contract.build(20_000)
