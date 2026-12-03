# OctetPress

**Category** · Intelligent Contracts

OctetPress constructs a canonical Huffman codec for arbitrary byte messages using the observed distribution of a published RFC. Other contracts can use the resulting book to pack and unpack messages and enforce one frame representation.

The leader and every validator independently fetch the requested RFC from the RFC Editor, verify the document identifier, and compute the byte counts and code widths. Exact equivalence covers the source digest, every count, and every width. Adding one to every byte's weight keeps the codebook usable even for symbols absent from the source.

The contract stores the agreed book and provides bounded encode and decode views. Tests cover all 256 byte values, altered padding, truncated codewords, source changes with identical histograms, and invalid evidence. An independent replay reconstructs the tree and frame bytes and compares them with the onchain views.

StudioNet finalized a codebook from 28,360 bytes of RFC 8259. A 102-byte sample encoded to 65 payload bytes and decoded exactly. A second test round-tripped all 256 byte values. The contract rejected nonzero padding and an incomplete codeword.

- [Repository](https://github.com/gabrieladash123-bit/octet-press) · [GenVM checks](https://github.com/gabrieladash123-bit/octet-press/actions/runs/47093033645)
- [StudioNet contract](https://explorer-studio.genlayer.com/address/0xC8b8fd7f9643a12cBC9e15F6ce6e0BC7FD748884) · [Deployment](https://explorer-studio.genlayer.com/tx/0x99e37aa39f281f92ec39ca10426c0d14c75f78aaa4c3100c938e2e447a13eb17) · [Codebook transaction](https://explorer-studio.genlayer.com/tx/0xa69fc5f9131577d631647955e7cf6c75d02c434e41bb92f0a17ac6db83e209fa)
- [Proof journal](https://github.com/gabrieladash123-bit/octet-press/blob/main/proofs/studionet.json) · [Hosted verification](https://github.com/gabrieladash123-bit/octet-press/actions/runs/47093697492)
