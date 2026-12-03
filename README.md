# OctetPress

**Build a shared byte codec from independently observed RFC text.**

[![GenVM checks](https://github.com/gabrieladash123-bit/octet-press/actions/workflows/checks.yml/badge.svg)](https://github.com/gabrieladash123-bit/octet-press/actions/workflows/checks.yml)
[Contract](contracts/octet_press.py) · [Direct tests](tests/direct) · [Submission](SUBMISSION.md)

[StudioNet contract](https://explorer-studio.genlayer.com/address/0xC8b8fd7f9643a12cBC9e15F6ce6e0BC7FD748884) · [Proof journal](proofs/studionet.json) · [Hosted verification](https://github.com/gabrieladash123-bit/octet-press/actions/runs/47093697492)

OctetPress gives cooperating contracts a common canonical Huffman codebook. A participant supplies a published RFC number. The leader and validators fetch the text independently from the RFC Editor, count every byte, and construct the same code lengths. Other contracts can encode and decode bounded binary messages using the agreed codebook ID.

```mermaid
flowchart LR
    R[RFC Editor text] --> L[Leader computes byte counts and code lengths]
    R --> V[Validators refetch and recompute]
    L --> A{Exact evidence and codebook agreement}
    V --> A
    A --> C[Publish canonical codebook]
    C --> E[Encode bytes]
    C --> D[Decode and validate frame]
```

## Consensus

Each node checks the requested RFC identifier in the response and derives a byte histogram, source digest, and code widths. Every validator compares the complete result, including every frequency and width. Two responses with the same histogram and different bytes yield different source digests and disagree. Each accepted book is immutable and identified by the digest of its canonical JSON. [RFC Editor source example](https://www.rfc-editor.org/rfc/rfc8259.txt) · [GenLayer equivalence](https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle)

## Bit format

Each of the 256 byte symbols receives a weight equal to its count plus one. That gives every byte a code even if it never appears in the source. Huffman trees merge the two lowest weights first, with ties broken by the smallest byte in each tree. The lengths determine canonical codewords in ascending order of length and byte. [RFC 1951 canonical code assignment](https://www.rfc-editor.org/rfc/rfc1951.html#section-3.2.2)

Codewords are packed most-significant bit first. The frame carries lowercase hex for the packed bytes and the exact unpadded bit length. The decoder requires zero padding and complete codewords. Payloads up to 512 uncompressed bytes can use the same book. Compression depends on the message's byte distribution and on whether the parties already share the book. The reported packed size describes the binary payload before hex, book IDs, and framing overhead.

| Method | Result |
| --- | --- |
| `build(rfc)` | Publish the byte counts, code lengths, digest, and book ID. |
| `get_book(id)` | Read the agreed book and its evidence. |
| `encode(id, data_hex)` | Return the payload hex and exact bit length. |
| `decode(id, payload_hex, bit_length)` | Return the original lowercase hex, or `None` for an invalid frame. |

## StudioNet proof

Validators agreed on a codebook derived from 28,360 bytes of RFC 8259. Both transactions finalized with 3 of 5 agree votes. The proof checked two byte-for-byte round trips and rejection of nonzero padding and a truncated codeword. [Deployment transaction](https://explorer-studio.genlayer.com/tx/0x99e37aa39f281f92ec39ca10426c0d14c75f78aaa4c3100c938e2e447a13eb17) · [Codebook transaction](https://explorer-studio.genlayer.com/tx/0xa69fc5f9131577d631647955e7cf6c75d02c434e41bb92f0a17ac6db83e209fa)

| Message | Input bytes | Payload bits | Packed bytes |
| --- | ---: | ---: | ---: |
| Example JSON message | 102 | 520 | 65 |
| Each byte value once | 256 | 3,254 | 407 |

## Checks

```sh
python -m pip install -r requirements-dev.txt
genvm-lint download --version v0.2.16
genvm-lint check contracts/octet_press.py
python -m pytest tests/direct -q
npm ci
npm run preflight
npm run verify
```

Replay rebuilds the codebook using a separate priority-queue implementation and constructs the packed frame independently. It checks every octet and rejects altered padding and an incomplete codeword through the live contract.
