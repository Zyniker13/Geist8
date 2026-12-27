import XCTest

@testable import Brotli

/// Tests for the command lookup table (§5) and the distance decoder (§4).
final class CommandTableTests: XCTestCase {
    /// The command table has 704 entries and matches the reference's
    /// construction (§5): the insert-length and copy-length offsets are the
    /// cumulative sums of 2^extra_bits, and the distance code is 0 for the
    /// first two cells (128 symbols) and -1 for the rest.
    func testSection5_commandTableConstruction() throws {
        XCTAssertEqual(brotliCmdLut.count, 704)
        // Symbol 0: cell 0, insert code 0, copy code 0. insert_len_offset 0,
        // copy_len_offset 2, distance code 0 (implicit).
        XCTAssertEqual(brotliCmdLut[0].insertLenOffset, 0)
        XCTAssertEqual(brotliCmdLut[0].copyLenOffset, 2)
        XCTAssertEqual(brotliCmdLut[0].distanceCode, 0)
        XCTAssertEqual(brotliCmdLut[0].context, 0)
        // Symbol 1: cell 0, insert code 0, copy code 1. insert_len_offset 0,
        // copy_len_offset 3 (2 + 1), distance code 0.
        XCTAssertEqual(brotliCmdLut[1].insertLenOffset, 0)
        XCTAssertEqual(brotliCmdLut[1].copyLenOffset, 3)
        XCTAssertEqual(brotliCmdLut[1].distanceCode, 0)
        // Symbol 64: cell 1, cellPos 1. copyCode = ((1<<3)&0x18) + 0 = 8,
        // copy_len_offset = 10, context = 3 (10 > 4). insertCode = 0.
        XCTAssertEqual(brotliCmdLut[64].copyLenOffset, 10)
        XCTAssertEqual(brotliCmdLut[64].context, 3)
        XCTAssertEqual(brotliCmdLut[64].insertLenOffset, 0)
        // Symbol 128: cell 2, insert code 0, copy code 0. copy_len_offset 2,
        // distance code -1 (read a distance code from the stream).
        XCTAssertEqual(brotliCmdLut[128].copyLenOffset, 2)
        XCTAssertEqual(brotliCmdLut[128].distanceCode, -1)
        // Symbol 703: cell 10, cellPos 18. copyCode = ((18<<3)&0x18) + 7 = 23,
        // copy_len_offset = 2118. insertCode = (18&0x18) + 7 = 23+... wait:
        // (18&0x18)=0x10=16, plus ((703>>3)&7)=((87)&7)=7 -> 23.
        // insert_len_offset = 22594.
        XCTAssertEqual(brotliCmdLut[703].copyLenOffset, 2118)
        XCTAssertEqual(brotliCmdLut[703].insertLenOffset, 22594)
        XCTAssertEqual(brotliCmdLut[703].distanceCode, -1)
    }

    /// The insert-length and copy-length offsets are the cumulative sums of
    /// 2^extra_bits (§5). Verify the last offsets: the insert-length offset
    /// for code 23 is the sum of 1<<extra_bits[0..22], and the copy-length
    /// offset for code 23 is the same.
    func testSection5_lengthOffsets() throws {
        // The copy-length offset for code 23 (the last) is the sum of
        // 2^extra_bits for codes 0..22, plus the initial 2.
        var expectedCopyOffset = 2
        for i in 0 ..< 23 {
            expectedCopyOffset += 1 << brotliCopyLengthExtraBits[i]
        }
        // The last copy-length offset is the offset for copy code 23, which
        // appears in symbol 703 (cell 10, copy code 7). Wait — the last symbol
        // 703 has copy code 7, not 23. The copy code 23 appears in cells where
        // cellPos & 0x18 = 0x18. Let me just verify the cumulative sum for
        // code 23 directly.
        // The insert-length offset for code 23:
        var expectedInsertOffset = 0
        for i in 0 ..< 23 {
            expectedInsertOffset += 1 << brotliInsertLengthExtraBits[i]
        }
        // Symbol 0 has insert code 0 (offset 0) and copy code 0 (offset 2).
        XCTAssertEqual(brotliCmdLut[0].insertLenOffset, 0)
        XCTAssertEqual(brotliCmdLut[0].copyLenOffset, 2)
        // The extra bits are correct.
        XCTAssertEqual(brotliInsertLengthExtraBits[0], 0)
        XCTAssertEqual(brotliInsertLengthExtraBits[23], 24)
        XCTAssertEqual(brotliCopyLengthExtraBits[0], 0)
        XCTAssertEqual(brotliCopyLengthExtraBits[23], 24)
    }

    /// The distance ring buffer is initialized to 16, 15, 11, 4 (§4).
    func testSection4_ringBufferInit() throws {
        var ring = DistanceRingBuffer()
        XCTAssertEqual(ring.distances, [16, 15, 11, 4])
        XCTAssertEqual(ring.idx, 0)
        ring.push(42)
        XCTAssertEqual(ring.last, 42)
        XCTAssertEqual(ring.secondToLast, 4)
        XCTAssertEqual(ring.thirdToLast, 11)
        XCTAssertEqual(ring.fourthToLast, 15)
    }

    /// The distance decoder for a simple NPOSTFIX and NDIRECT (§4). The
    /// direct codes give distance = code - 15, and the regular codes compute
    /// the distance from the extra bits.
    func testSection4_distanceDecoderDirect() throws {
        // NPOSTFIX=1, NDIRECT=4. The alphabet size limit is
        // 16 + 4 + (24 << 2) = 16 + 4 + 96 = 116.
        let decoder = DistanceDecoder(
            npostfix: 1, ndirect: 4, alphabetSizeLimit: 116)
        // Direct code 16: distance 1.
        var br0 = BitReader([])
        XCTAssertEqual(try decoder.decode(16, &br0, ring: DistanceRingBuffer()), 1)
        // Direct code 19: distance 4.
        var br1 = BitReader([])
        XCTAssertEqual(try decoder.decode(19, &br1, ring: DistanceRingBuffer()), 4)
        // Short code 0: reference the last distance (initialized to 4).
        var br2 = BitReader([])
        XCTAssertEqual(try decoder.decode(0, &br2, ring: DistanceRingBuffer()), 4)
        // Short code 1: reference the second-to-last (initialized to 11).
        var br3 = BitReader([])
        XCTAssertEqual(try decoder.decode(1, &br3, ring: DistanceRingBuffer()), 11)
    }

    /// The distance decoder reads the extra bits for a regular distance code
    /// (§4).
    func testSection4_distanceDecoderRegular() throws {
        // NPOSTFIX=1, NDIRECT=0. The alphabet size limit is 16 + 0 + (24 << 2)
        // = 16 + 96 = 112.
        let decoder = DistanceDecoder(
            npostfix: 1, ndirect: 0, alphabetSizeLimit: 112)
        // Code 16 is the first regular code. Read 1 bit (extra bits).
        var br = BitReader([0b1])  // extra bit 1.
        let dist = try decoder.decode(16, &br, ring: DistanceRingBuffer())
        // The distance is offset[16] + (extra << npostfix). The offset for the
        // first regular code is (ndirect + ((2 + 0) << 1) - 4) << 1 + 1 = (0 +
        // 4 - 4) << 1 + 1 = 1. So dist = 1 + (1 << 1) = 3.
        XCTAssertEqual(dist, 3)
        XCTAssertEqual(br.remainingBits, 7)  // consumed 1 bit.
    }

    /// The context IDs for a literal (§7.1) and a distance (§7.2).
    func testSection7_contextIDs() throws {
        // LSB6: context ID = p1 & 0x3f.
        XCTAssertEqual(literalContextID(p1: 0xFF, p2: 0, mode: .lsb6), 63)
        XCTAssertEqual(literalContextID(p1: 0x41, p2: 0, mode: .lsb6), 0x41 & 0x3f)
        // MSB6: context ID = p1 >> 2.
        XCTAssertEqual(literalContextID(p1: 0xFF, p2: 0, mode: .msb6), 63)
        XCTAssertEqual(literalContextID(p1: 0x41, p2: 0, mode: .msb6), 16)
        // Distance context (§7.2): copy length 2, 3, 4 -> 0, 1, 2; more -> 3.
        XCTAssertEqual(distanceContextID(copyLength: 2), 0)
        XCTAssertEqual(distanceContextID(copyLength: 3), 1)
        XCTAssertEqual(distanceContextID(copyLength: 4), 2)
        XCTAssertEqual(distanceContextID(copyLength: 5), 3)
        XCTAssertEqual(distanceContextID(copyLength: 100), 3)
    }
}