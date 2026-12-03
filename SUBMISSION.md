# OctetPress

**Category** · Intelligent Contracts

OctetPress constructs a canonical Huffman codec for arbitrary byte messages using the observed distribution of a published RFC. Other contracts can use the resulting book to pack and unpack messages and enforce one frame representation.

The leader and every validator independently fetch the requested RFC from the RFC Editor, verify the document identifier, and compute the byte counts and code widths. Exact equivalence covers the source digest, every count, and every width. Adding one to every byte's weight keeps the codebook usable even for symbols absent from the source.

The contract stores the agreed book and provides bounded encode and decode views. Tests cover all 256 byte values, altered padding, truncated codewords, source changes with identical histograms, and invalid evidence. An independent replay reconstructs the tree and frame bytes and compares them with the onchain views.
