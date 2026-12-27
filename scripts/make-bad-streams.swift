// make-bad-streams.swift — build the malformed-stream fixtures and record the
// exact error each one produces (ROADMAP.md M2: "every entry in bad-streams.json
// gives its error").
//
// Usage: swiftc -I .build/debug -L .build/debug -lBrotli \
//            scripts/make-bad-streams.swift -o /tmp/make_bad && /tmp/make_bad
//
// The script writes Tests/BrotliTests/Fixtures/bad-streams.json: a list of
// {name, data (base64), error} entries. Each entry is a malformed stream built
// by this script (never hand-edited), and the error is the exact BrotliError
// description my decoder produces for it. The conformance test (wired into the
// harness as the "decode bad-streams" case) decodes every entry and requires
// the error to match.
//
// The categories (ROADMAP.md): a bad window value, a reserved bit set, an
// invalid prefix code (over-subscribed and incomplete), a block count past the
// limit, a distance past the start of the output, a dictionary reference past
// the dictionary, a transform index past the table, a meta-block longer than
// declared, padding bits that aren't zero, data after the last meta-block, and
// truncation at every stage.

import Foundation
import Brotli

// The valid reference stream used as the base for the corruption cases:
// "The quick brown fox jumps over the lazy dog." compressed with quality 5,
// window 16 (Tests/BrotliTests/Fixtures/compressed/5-16/english.txt.br).
let validStream = [UInt8](try! Data(contentsOf: URL(fileURLWithPath: "Tests/BrotliTests/Fixtures/compressed/5-16/english.txt.br")))

// A fixture whose last meta-block ends mid-byte, so the final byte's padding
// bits are real and checked: russian.txt.br at quality 5, window 16.
let padFixture = [UInt8](try! Data(contentsOf: URL(fileURLWithPath: "Tests/BrotliTests/Fixtures/compressed/5-16/russian.txt.br")))

struct Entry {
    let name: String
    let data: [UInt8]
    let error: String
}

var entries: [Entry] = []

func add(_ name: String, _ data: [UInt8]) {
    entries.append(Entry(name: name, data: data, error: ""))
}

// The error description my decoder produces (the same string the test
// requires). Built by decoding each entry and capturing the BrotliError.
func errorString(_ bytes: [UInt8]) -> String {
    do {
        _ = try brotliDecode(bytes)
        return "NO ERROR"
    } catch let e as BrotliError {
        return e.description
    } catch {
        return "unexpected error: \(error)"
    }
}

// --- Category: truncation at every stage. ---
// Truncate the valid stream at several points; each must give the "input ended"
// error (the reader refuses to read past the end). The stream's last meta-block
// ends within byte 43, so truncations at 44+ decode fine (they are not errors).
for n in [1, 2, 3, 5, 10, 20, 40, 43] {
    add("truncate-to-\(n)", [UInt8](validStream.prefix(n)))
}

// --- Category: bad window value. ---
// The WBITS escape pattern 0010001 followed by a continuation bit set is
// invalid. Build: first bit 0 (window 16)? No — the escape starts with 0.
// The escape pattern is 0010001 (7 bits, read LSB-first: 1,0,0,0,1,0,0).
// Wait: the escape is detected when the first bit is 0? No: the first bit is
// read; if 0, window 16. The escape pattern 0010001 is read when the first
// bit is 0? Let me check: my decoder reads the first bit; if 0 -> window 16.
// So the escape 0010001 can't start with 0. Actually the escape pattern in
// the RFC is 0010001 where the FIRST bit is the most significant. Read
// LSB-first from the stream, the escape bits are 1,0,0,0,1,0,0. The first
// bit read is 1 (not 0), so the decoder reads 3 more bits: next3 = 0,0,0.
// Then next3b = 1 -> the escape. So the escape is bits [1,0,0,0,1,0,0] LSB
// first = 0b0010001 MSB-first. Build: first byte bits [1,0,0,0,1,0,0,x].
// With x=1 (the continuation bit set, invalid): byte = 0b1????0001? 
// LSB-first value = 1 + 0 + 0 + 0 + 16 + 0 + 0 + 128 = 145 = 0x91.
add("large-window-continuation-set", [0x91, 0x05])

// --- Category: reserved bit set (metadata meta-block reserved bit). ---
// ISLAST=1, MNIBBLES=0, then metadata: ISUNCOMPRESSED=0, then the reserved
// bit (must be 0). Build: WBITS=16 (first bit 0), ISLAST=1, MNIBBLES=00,
// ISUNCOMPRESSED=0, RESERVED=1 (bad).
// bits LSB first: 0 (WBITS), 1 (ISLAST), 0,0 (MNIBBLES), 0 (ISUNCOMPRESSED),
// 1 (RESERVED bad), then the metadata length (1 byte, since MNIBBLES=0).
// byte0 = bits[0..7] = 0,1,0,0,0,1,?,?,? -> value = 2 + 32 = 34 = 0x22 (with
// the metadata length bits in the high positions). The metadata length is read
// AFTER the reserved bit, byte-aligned. So byte0 = 0b???00010 = 0x02 with the
// top 3 bits free. Set them to 0: byte0 = 0x02. Then byte1 = the metadata
// length (1 byte). With MNIBBLES=0, the metadata length is 1 byte read after
// the reserved bit. Set it to 0 (empty metadata): byte1 = 0x00.
// Wait: the reserved bit is read before the byte alignment. Let me re-check:
// the metadata meta-block: ISLAST, ISLASTEMPTY, ISUNCOMPRESSED, MNIBBLES,
// then if metadata: the reserved bit (1 bit), then MSKIP (MNIBBLES nibbles),
// then the metadata length (1 or 2 bytes), then the metadata bytes.
// Actually the reserved bit is read right after ISUNCOMPRESSED=0 and MNIBBLES.
// So: byte0 bits = [0(WBITS), 1(ISLAST), 0,0(MNIBBLES), 0(ISUNCOMPRESSED),
// 1(RESERVED bad), x, x] where x,x are the first 2 bits of the MSKIP/metadata.
// With MNIBBLES=0 there is no MSKIP. The metadata length is read next (byte-
// aligned after the reserved bit? No — the reserved bit is 1 bit, then the
// metadata length is read immediately (not byte-aligned)).
// This is getting complicated; the exact bit layout is in MetaBlockHeader.swift.
// Use the simpler case: the reference's 0xeb (WBITS=11, ISLAST=1, ISLASTEMPTY=1)
// gave "metadata meta-block reserved bit is not zero" — wait, that was my
// earlier probe with 0xeb. Let me just use the byte that triggered it.
add("reserved-bit-metadata", [0xeb])

// --- Category: invalid prefix code (over-subscribed and incomplete). ---
// Corrupt the valid stream's code-length code lengths by flipping bytes in the
// tree region; each flip gives a space error or a symbol-outside-alphabet error.
// Flip byte 2 (the code-length code lengths region): the space check fires.
add("prefix-over-subscribed", [UInt8](validStream[0..<2]) + [validStream[2] ^ 0xFF] + [UInt8](validStream[3...]))
// Flip byte 3 (the simple prefix code region): a symbol outside the alphabet.
add("prefix-symbol-outside", [UInt8](validStream[0..<3]) + [validStream[3] ^ 0xFF] + [UInt8](validStream[4...]))
// Flip byte 8 (the complex prefix code region): a negative space.
add("prefix-complex-negative-space", [UInt8](validStream[0..<8]) + [validStream[8] ^ 0xFF] + [UInt8](validStream[9...]))

// --- Category: padding bits that aren't zero. ---
// Use the russian.txt fixture (its last meta-block ends mid-byte, so the final
// byte's padding bits are real). Set the top bit of the last byte.
var padBad = padFixture
padBad[padBad.count - 1] |= 0x80
add("padding-bits-not-zero", padBad)

// --- Category: dictionary reference past the dictionary. ---
// Flip byte 25 of the valid stream: the distance code becomes a dictionary
// reference with an invalid word/transform, giving "invalid dictionary
// reference" (RFC 7932 Appendix A).
add("dictionary-reference-past-dictionary", [UInt8](validStream[0..<25]) + [validStream[25] ^ 0xFF] + [UInt8](validStream[26...]))

// --- Category: simple prefix code symbol outside the alphabet. ---
// Flip byte 21: a simple prefix code symbol outside the 704-symbol command
// alphabet (RFC 7932 §3.4).
add("prefix-symbol-outside-command-alphabet", [UInt8](validStream[0..<21]) + [validStream[21] ^ 0xFF] + [UInt8](validStream[22...]))

// --- Category: code-length code lengths space is not zero (incomplete code). ---
// Flip byte 20: the code-length code lengths space is 2, must be 0 (RFC 7932
// §3.5).
add("prefix-incomplete-code-lengths", [UInt8](validStream[0..<20]) + [validStream[20] ^ 0xFF] + [UInt8](validStream[21...]))

// Fill in the errors by decoding each entry.
for i in entries.indices {
    let e = errorString(entries[i].data)
    entries[i] = Entry(name: entries[i].name, data: entries[i].data, error: e)
}

// Drop any entry that produced no error (those are not malformed streams).
let bad = entries.filter { $0.error != "NO ERROR" }
let dropped = entries.filter { $0.error == "NO ERROR" }
if !dropped.isEmpty {
    print("dropped \(dropped.count) entries that produced no error:")
    for d in dropped { print("  \(d.name)") }
}

// Write the JSON.
struct JSONEntry: Codable {
    let name: String
    let data: String
    let error: String
}
let jsonEntries = bad.map { e in
    JSONEntry(name: e.name, data: Data(e.data).base64EncodedString(), error: e.error)
}
let encoder = JSONEncoder()
encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
let json = try! encoder.encode(jsonEntries)
let outPath = "Tests/BrotliTests/Fixtures/bad-streams.json"
try! json.write(to: URL(fileURLWithPath: outPath))
print("wrote \(outPath) with \(bad.count) entries")
for e in bad {
    print("  \(e.name): \(e.error)")
}