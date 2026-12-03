# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

import hashlib
import heapq
import json
import re

from genlayer import *


BASE = "https://www.rfc-editor.org/rfc/rfc"
ALPHABET = 256
MAX_MESSAGE = 512


def _json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _hex(value: str, maximum: int) -> bool:
    return len(value) <= maximum * 2 and len(value) % 2 == 0 and re.fullmatch(r"[0-9a-f]*", value) is not None


def _lengths(counts: list[int]) -> list[int]:
    # One pseudocount per byte gives unseen symbols valid codewords too.
    pending = [(count + 1, symbol, [symbol]) for symbol, count in enumerate(counts)]
    heapq.heapify(pending)
    widths = [0] * ALPHABET
    while len(pending) > 1:
        left, right = heapq.heappop(pending), heapq.heappop(pending)
        symbols = left[2] + right[2]
        for symbol in symbols:
            widths[symbol] += 1
        heapq.heappush(pending, (left[0] + right[0], min(left[1], right[1]), symbols))
    return widths


def _codes(lengths: list[int]) -> list[tuple[int, int]]:
    code = previous = 0
    codes = [(0, 0)] * ALPHABET
    for symbol in sorted(range(ALPHABET), key=lambda symbol: (lengths[symbol], symbol)):
        width = lengths[symbol]
        code <<= width - previous
        codes[symbol] = (code, width)
        previous = width
        code += 1
    return codes


def _observed_book(number: int, source: str) -> dict:
    response = gl.nondet.web.get(source)
    body = response.body
    if response.status != 200 or not 1_024 <= len(body) <= 750_000:
        raise gl.vm.UserError("RFC text unavailable or outside byte bounds")
    marker = rb"Request[ \t]+for[ \t]+Comments:[ \t]+" + str(number).encode("ascii") + rb"(?![0-9])"
    if re.search(marker, body[:4096], re.I) is None:
        raise gl.vm.UserError("Response does not identify the requested RFC")
    counts = [0] * ALPHABET
    for symbol in body:
        counts[symbol] += 1
    lengths = _lengths(counts)
    return {"rfc": number, "source": source, "source_sha256": hashlib.sha256(body).hexdigest(),
            "observed_bytes": len(body), "frequencies": counts, "lengths": lengths,
            "corpus_bits": sum(count * width for count, width in zip(counts, lengths))}


class OctetPress(gl.Contract):
    books: TreeMap[str, str]

    def __init__(self):
        pass

    @gl.public.write
    def build(self, rfc: u32) -> dict:
        if not 1 <= rfc <= 19_999:
            raise gl.vm.UserError("Expected an RFC number from 1 through 19999")
        source = BASE + str(rfc) + ".txt"

        def observe():
            return _json(_observed_book(rfc, source))

        def validate(leader):
            if not isinstance(leader, gl.vm.Return):
                return False
            try:
                return observe() == leader.calldata
            except gl.vm.UserError:
                return False

        agreed = gl.vm.run_nondet_unsafe(observe, validate)
        result = json.loads(agreed)
        key = hashlib.sha256(agreed.encode("ascii")).hexdigest()
        result["id"] = key
        self.books[key] = _json(result)
        return result

    @gl.public.view
    def get_book(self, key: str) -> dict | None:
        return json.loads(self.books[key]) if len(key) == 64 and key in self.books else None

    @gl.public.view
    def encode(self, key: str, data_hex: str) -> dict | None:
        book = self.get_book(key)
        if book is None or not _hex(data_hex, MAX_MESSAGE):
            return None
        codes = _codes(book["lengths"])
        packed = bytearray()
        buffer = span = bits = 0
        for symbol in bytes.fromhex(data_hex):
            code, width = codes[symbol]
            buffer = (buffer << width) | code
            span += width
            bits += width
            while span >= 8:
                span -= 8
                packed.append(buffer >> span)
                buffer &= (1 << span) - 1
        if span:
            packed.append(buffer << (8 - span))
        return {"payload_hex": packed.hex(), "bit_length": bits}

    @gl.public.view
    def decode(self, key: str, payload_hex: str, bit_length: u32) -> str | None:
        book = self.get_book(key)
        if book is None:
            return None
        max_width = max(book["lengths"])
        if (bit_length > MAX_MESSAGE * max_width or len(payload_hex) != 2 * ((bit_length + 7) // 8)
                or not _hex(payload_hex, (MAX_MESSAGE * max_width + 7) // 8)):
            return None
        packed = bytes.fromhex(payload_hex)
        padding = (-bit_length) % 8
        if packed and packed[-1] & ((1 << padding) - 1):
            return None
        lookup = {pair: symbol for symbol, pair in enumerate(_codes(book["lengths"]))}
        result = bytearray()
        code = width = 0
        for index in range(bit_length):
            code = (code << 1) | ((packed[index // 8] >> (7 - index % 8)) & 1)
            width += 1
            symbol = lookup.get((code, width))
            if symbol is not None:
                result.append(symbol)
                if len(result) > MAX_MESSAGE:
                    return None
                code = width = 0
            elif width >= max_width:
                return None
        return result.hex() if width == 0 else None
