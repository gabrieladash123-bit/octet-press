import assert from "node:assert/strict";
import { createHash } from "node:crypto";

export const rfc = 8259;
export const source = `https://www.rfc-editor.org/rfc/rfc${rfc}.txt`;
export const sample = Buffer.from('{"status":"ok","message":"The remote system accepted the request and returned the expected response."}');

export function canonical(value) {
  if (typeof value === "bigint") return Number(value);
  if (Array.isArray(value)) return value.map(canonical);
  if (value instanceof Map) return canonical(Object.fromEntries(value));
  if (value !== null && typeof value === "object") {
    return Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])]));
  }
  return value;
}

export function sha(value) {
  return createHash("sha256").update(value).digest("hex");
}

export function compileBook(body) {
  assert(body.length >= 1024 && body.length <= 750_000);
  assert.match(body.subarray(0, 4096).toString("latin1"), /Request[ \t]+for[ \t]+Comments:[ \t]+8259(?![0-9])/i);
  const frequencies = Array(256).fill(0);
  for (const byte of body) frequencies[byte]++;
  const forest = frequencies.map((count, byte) => ({ weight: count + 1, smallest: byte, byte }));
  let mergeCost = 0;
  while (forest.length > 1) {
    forest.sort((a, b) => a.weight - b.weight || a.smallest - b.smallest);
    const [left, right] = forest.splice(0, 2);
    const weight = left.weight + right.weight;
    mergeCost += weight;
    forest.push({ weight, smallest: Math.min(left.smallest, right.smallest), left, right });
  }
  const lengths = Array(256).fill(0);
  const stack = [[forest[0], 0]];
  while (stack.length) {
    const [tree, depth] = stack.pop();
    if (tree.byte !== undefined) lengths[tree.byte] = depth;
    else stack.push([tree.left, depth + 1], [tree.right, depth + 1]);
  }
  const corpus_bits = frequencies.reduce((sum, count, byte) => sum + count * lengths[byte], 0);
  assert.equal(mergeCost, corpus_bits + lengths.reduce((sum, width) => sum + width, 0));
  const result = canonical({ rfc, source, source_sha256: sha(body), observed_bytes: body.length, frequencies, lengths, corpus_bits });
  return canonical({ ...result, id: sha(JSON.stringify(result)) });
}

export async function independentBook() {
  const response = await fetch(source, { signal: AbortSignal.timeout(20_000) });
  assert(response.ok, `RFC Editor HTTP ${response.status}`);
  return compileBook(Buffer.from(await response.arrayBuffer()));
}

export function codewords(lengths) {
  const max = Math.max(...lengths);
  const frequency = Array(max + 1).fill(0);
  for (const width of lengths) frequency[width]++;
  const next = [0];
  for (let bits = 1; bits <= max; bits++) next[bits] = 2 * (next[bits - 1] + frequency[bits - 1]);
  assert.equal(next[max] + frequency[max], 2 ** max);
  return lengths.map(width => (next[width]++).toString(2).padStart(width, "0"));
}

export function pack(bits) {
  const bytes = Buffer.alloc(Math.ceil(bits.length / 8));
  for (let index = 0; index < bytes.length; index++) bytes[index] = Number.parseInt(bits.slice(index * 8, index * 8 + 8).padEnd(8, "0"), 2);
  return { bit_length: bits.length, payload_hex: bytes.toString("hex") };
}

export function expectedFrame(words, bytes) {
  return pack(Array.from(bytes, byte => words[byte]).join(""));
}
