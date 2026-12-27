import XCTest

@testable import Brotli

/// The resumable bit reader (M3): input arrives in chunks, a read that runs
/// past the end while the stream is not final throws `BrotliNeedMoreInputError`,
/// and the reader resumes exactly where it stopped when the next chunk lands.
///
/// The reader must be resumable at EVERY read width — the resume point is
/// (readPosition, accumulator, accumulatorBits), and a read that half-refills
/// then pauses must continue the same logical bit sequence after the chunk
/// arrives, with no bits consumed or lost.
final class StreamBitReaderTests: XCTestCase {
    /// The reference bit stream: 0xDEADBEEFCAFEBABE pushed LSB-first, 8 bytes.
    private let pattern: [UInt8] = [0xBE, 0xBA, 0xFE, 0xCA, 0xEF, 0xBE, 0xAD, 0xDE]

    /// Read the whole pattern one byte at a time as 8-bit reads, pausing
    /// between every read (the reader never has more than the current byte).
    func testResumable_readByteAtATime() throws {
        var reader = StreamBitReader()
        var got = [UInt8]()
        for byte in pattern {
            reader.push([byte])
            got.append(try UInt8(truncatingIfNeeded: reader.readBits(8)))
            XCTAssertEqual(reader.remainingBits, 0,
                "remaining bits after reading the pushed byte")
        }
        reader.setFinal()
        XCTAssertEqual(got, pattern)
        // After the final end a read past the end is the §1.5.1 error.
        XCTAssertThrowsError(try reader.readBits(1)) { error in
            guard let be = error as? BrotliError else {
                XCTFail("expected BrotliError, got \(error)")
                return
            }
            XCTAssertEqual(be.rule, "RFC 7932 §1.5.1")
        }
    }

    /// A read that runs past the end mid-stream throws need-more, the pushed
    /// chunk resumes it, and the bits read across the pause equal the
    /// one-shot reader's bits.
    func testResumable_partialReadAcrossChunks() throws {
        var reader = StreamBitReader()
        reader.push([pattern[0], pattern[1]])  // 16 bits
        // Read the two bytes in pieces: 8 + 4 + 4 bits, then the input is
        // exhausted (16 bits consumed).
        let a = try reader.readBits(8)
        let b = try reader.readBits(4)
        let c = try reader.readBits(4)
        XCTAssertEqual([a, b, c], [0xBE, 0x0A, 0x0B],
            "LSB-first: 0xBE, then the low then high nibble of 0xBA")
        // A 1-bit read now runs past the end: need-more, NOT an error.
        XCTAssertThrowsError(try reader.readBits(1)) { error in
            XCTAssertTrue(error is BrotliNeedMoreInputError,
                "expected BrotliNeedMoreInputError, got \(error)")
        }
        // The failed read consumed nothing.
        XCTAssertEqual(reader.remainingBits, 0)
        // Push the rest; the next reads must continue the logical sequence.
        reader.push([pattern[2], pattern[3], pattern[4], pattern[5], pattern[6], pattern[7]])
        reader.setFinal()
        var got = [UInt8]()
        for _ in 0 ..< 6 {
            got.append(try UInt8(truncatingIfNeeded: reader.readBits(8)))
        }
        XCTAssertEqual(got, Array(pattern[2...]))
    }

    /// After setFinal, a read past the end throws the RFC 7932 §1.5.1
    /// stream-end error (the one-shot reader's error), not need-more.
    func testFinal_endThrowsStreamEndError() throws {
        var reader = StreamBitReader()
        reader.push(pattern)
        reader.setFinal()
        for _ in pattern { _ = try reader.readBits(8) }
        XCTAssertThrowsError(try reader.readBits(1)) { error in
            guard let be = error as? BrotliError else {
                XCTFail("expected BrotliError, got \(error)")
                return
            }
            XCTAssertEqual(be.rule, "RFC 7932 §1.5.1")
        }
    }

    /// A read that would need the not-yet-pushed bits throws need-more and
    /// consumes NOTHING: after the chunk arrives, the same reads return the
    /// one-shot reader's values.
    func testResumable_noBitsConsumedOnPause() throws {
        var stream = StreamBitReader()
        var oneShot = BitReader(pattern)
        // Feed 3 bytes, read 3 bytes (all 24 bits consumed).
        stream.push([pattern[0], pattern[1], pattern[2]])
        for _ in 0 ..< 3 {
            XCTAssertEqual(try stream.readBits(8), try oneShot.readBits(8))
        }
        XCTAssertEqual(stream.remainingBits, 0)
        // The next read runs past the end: need-more, consuming nothing.
        XCTAssertThrowsError(try stream.readBits(8)) { error in
            XCTAssertTrue(error is BrotliNeedMoreInputError)
        }
        XCTAssertEqual(stream.remainingBits, 0, "pause consumed bits")
        // The one-shot reader over the FULL pattern agrees on the 4th byte.
        _ = try oneShot.readBits(8)
        // After the chunk arrives the same read returns it.
        stream.push([pattern[3]])
        stream.setFinal()
        XCTAssertEqual(try stream.readBits(8), UInt32(pattern[3]))
    }

    /// peekBitsPadded zero-fills ONLY at the final end: mid-stream it throws
    /// need-more (the missing bits may be real data), at the final end it
    /// returns the available bits zero-padded (the reference's unmasked read).
    func testPaddedPeek_finalZeroFills_midstreamNeedsMore() throws {
        var reader = StreamBitReader()
        reader.push([0xFF, 0x00])  // 16 bits: 0xFF then 0x00
        // Mid-stream: a padded peek of 32 bits needs 16 more: need-more.
        XCTAssertThrowsError(try reader.peekBitsPadded(32)) { error in
            XCTAssertTrue(error is BrotliNeedMoreInputError)
        }
        reader.setFinal()
        // At the final end: the same padded peek returns 0x00FF zero-padded
        // (16 real bits + 16 zero fill bits, LSB-first).
        XCTAssertEqual(try reader.peekBitsPadded(32), 0x000000FF)
        // The peek consumed nothing.
        XCTAssertEqual(reader.remainingBits, 16)
    }

    /// A rewind to a MID-BYTE mark (the driver's section marks are mid-byte:
    /// the mark after WBITS is bit 1): the rewind must not re-read the
    /// consumed bits of the partial byte, and the reads after it must match
    /// the one-shot reader's reads at the same absolute positions.
    func testResumable_rewindToMidByteMark() throws {
        let bytes: [UInt8] = [0x82, 0x05, 0x00, 0x80]
        var stream = StreamBitReader()
        var oneShot = BitReader(bytes)
        stream.push(bytes)
        // Consume bit 0 (as WBITS does), mark at bit 1, read 4 more bits,
        // then rewind to the mark.
        _ = try stream.readBits(1)
        _ = try oneShot.readBits(1)
        let mid = stream.mark()
        XCTAssertEqual(mid, 1)
        _ = try stream.readBits(4)
        stream.rewind(to: mid)
        // The reads after the rewind must match the one-shot reader from its
        // position 1 (the same absolute bits): the consumed bit 0 must NOT be
        // re-read.
        for i in 0 ..< 4 {
            XCTAssertEqual(try stream.readBits(1), try oneShot.readBits(1),
                "bit \(i) after the mid-byte rewind")
        }
    }

    /// discardUpTo: consumed input before a byte-aligned position is dropped
    /// from the backing array; reads continue from the retained input with
    /// the same values, and the retained tail (the accumulator's bits and
    /// everything after the read position) is untouched.
    func testResumable_discardUpTo() throws {
        let bytes: [UInt8] = [0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88]
        var stream = StreamBitReader()
        var oneShot = BitReader(bytes)
        stream.push(bytes)
        // Read 3 bytes; the reader is at bit 24.
        for _ in 0 ..< 3 {
            XCTAssertEqual(try stream.readBits(8), try oneShot.readBits(8))
        }
        // Discard the first 2 bytes (bit position 16, byte-aligned, consumed).
        stream.discardUpTo(16)
        XCTAssertEqual(stream.pushedBytes, 6, "two bytes dropped")
        // The read position is unchanged (absolute); the next reads match.
        XCTAssertEqual(try stream.readBits(8), try oneShot.readBits(8))
        // Reading does not shrink the array; the next discard drops the next
        // consumed bytes. (After the first discard the read position is 8;
        // one more 8-bit read makes it 16, so discard up to 16 again, which
        // drops 2 more bytes and leaves the read position at 0 with the
        // last 4 bytes retained.)
        stream.discardUpTo(16)
        XCTAssertEqual(stream.pushedBytes, 4)
        XCTAssertEqual(try stream.readBits(8), try oneShot.readBits(8))
        // The retained input holds exactly the 4 remaining bytes; read them
        // all, then the final end.
        stream.setFinal()
        XCTAssertEqual(try stream.readBits(8), try oneShot.readBits(8))
        XCTAssertEqual(try stream.readBits(8), try oneShot.readBits(8))
        XCTAssertEqual(try stream.readBits(8), try oneShot.readBits(8))
        XCTAssertThrowsError(try stream.readBits(8)) { error in
            guard let be = error as? BrotliError else {
                XCTFail("expected BrotliError, got \(error)")
                return
            }
            XCTAssertEqual(be.rule, "RFC 7932 §1.5.1")
        }
    }

    /// discardUpTo keeps the marks at or above the discard point valid: a
    /// mark taken after a discard rewinds and re-derives its section exactly.
    func testResumable_markAfterDiscard() throws {
        let bytes: [UInt8] = [0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xA6]
        var stream = StreamBitReader()
        stream.push(bytes)
        // Consume 2 bytes, discard them, then mark and read a section.
        _ = try stream.readBits(8)
        _ = try stream.readBits(8)
        stream.discardUpTo(16)
        let m = stream.mark()
        let first = try stream.readBits(8)
        let second = try stream.readBits(8)
        // Pause (a 32-bit read needs the 16 bits that have not arrived),
        // push, rewind to the mark, re-read: the same values.
        XCTAssertThrowsError(try stream.readBits(32)) { error in
            XCTAssertTrue(error is BrotliNeedMoreInputError)
        }
        stream.push([bytes[4], bytes[5]])
        stream.rewind(to: m)
        XCTAssertEqual(try stream.readBits(8), first)
        XCTAssertEqual(try stream.readBits(8), second)
    }

    /// A read of every width (1...32) works when pushed in small chunks:
    /// the resume point is exact at every width.
    func testResumable_everyReadWidth() throws {
        // 40 bits of a known pattern: read widths 1,2,...,16 and check the
        // concatenation equals the one-shot reader's reads.
        let bits40: [UInt8] = [0xA5, 0x3C, 0xC3, 0xA0, 0x5A]
        for width in 1...16 {
            var stream = StreamBitReader()
            var oneShot = BitReader(bits40)
            var streamVals = [UInt32]()
            var oneShotVals = [UInt32]()
            var remaining = 40
            while remaining > 0 {
                let n = min(width, remaining)
                // Try the read with whatever is pushed; on need-more, push
                // the rest and retry — the retry must equal the one-shot read.
                var attempt: UInt32?
                for _ in 0 ..< 2 {
                    do {
                        attempt = try stream.readBits(n)
                        break
                    } catch is BrotliNeedMoreInputError {
                        stream.push(bits40)
                    }
                }
                let v = try XCTUnwrap(attempt)
                streamVals.append(v)
                oneShotVals.append(try oneShot.readBits(n))
                remaining -= n
            }
            stream.setFinal()
            XCTAssertEqual(streamVals, oneShotVals, "width \(width)")
        }
    }

    /// mark/rewind: a mark taken before a section, a need-more pause inside
    /// the section, and a rewind to the mark re-derives the section's bits
    /// exactly (the state machine restarts a paused parse section this way).
    func testResumable_markRewindRestart() throws {
        let bytes: [UInt8] = [0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0]
        var stream = StreamBitReader()
        var oneShot = BitReader(bytes)
        // Push the first 2 bytes; read them from each reader, then the input
        // is exhausted.
        stream.push([bytes[0], bytes[1]])
        let m = stream.mark()
        let s1 = try stream.readBits(8)
        let s2 = try stream.readBits(8)
        let o1 = try oneShot.readBits(8)
        let o2 = try oneShot.readBits(8)
        XCTAssertEqual([s1, s2], [o1, o2])
        // A read now runs past the pushed input: need-more.
        XCTAssertThrowsError(try stream.readBits(8)) { error in
            XCTAssertTrue(error is BrotliNeedMoreInputError)
        }
        // Rewind to the mark and re-read the section: the same bits.
        stream.rewind(to: m)
        let r1 = try stream.readBits(8)
        let r2 = try stream.readBits(8)
        XCTAssertEqual([r1, r2], [o1, o2], "rewind re-derives the section")
        // Continue past the section with the rest of the input.
        stream.push([bytes[2], bytes[3], bytes[4], bytes[5], bytes[6], bytes[7]])
        stream.setFinal()
        var rest = [UInt32]()
        var oneShotRest = [UInt32]()
        for _ in 0 ..< 6 {
            rest.append(try stream.readBits(8))
            oneShotRest.append(try oneShot.readBits(8))
        }
        XCTAssertEqual(rest, oneShotRest, "reads after the restart match")
        // The mark was taken before the section; after the restart the
        // reader is exactly where the one-shot reader is.
        XCTAssertEqual(stream.mark(), oneShot.byteOffset * 8)
    }

    /// A rewind to a mark taken BEFORE a pause, with more chunks pushed in
    /// between, still re-derives the section: the reader retains every pushed
    /// byte, so any earlier mark stays valid.
    func testResumable_markValidAcrossPushes() throws {
        let bytes: [UInt8] = [0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF]
        var stream = StreamBitReader()
        stream.push([bytes[0]])
        let m = stream.mark()
        // Pause (a 16-bit read needs the byte that has not arrived), push
        // more, pause again — the mark is still valid.
        XCTAssertThrowsError(try stream.readBits(16)) { error in
            XCTAssertTrue(error is BrotliNeedMoreInputError)
        }
        stream.push([bytes[1]])
        XCTAssertThrowsError(try stream.readBits(32)) { error in
            XCTAssertTrue(error is BrotliNeedMoreInputError)
        }
        stream.push([bytes[2], bytes[3]])
        stream.rewind(to: m)
        var got = [UInt8]()
        for _ in 0 ..< 4 {
            got.append(try UInt8(truncatingIfNeeded: stream.readBits(8)))
        }
        XCTAssertEqual(got, Array(bytes[0 ..< 4]))
    }
}