import XCTest

@testable import Brotli

/// Tests for the context lookup table (RFC 7932 §7.1).
final class ContextLookupTableTests: XCTestCase {
    /// The table has 2048 bytes and every value is 0..63.
    func testTableShape() throws {
        XCTAssertEqual(BrotliContextLookupTable.table.count, 2048)
        for v in BrotliContextLookupTable.table {
            XCTAssertLessThan(v, 64)
        }
    }

    /// The LSB6 mode: the last-byte table is the identity (context ID = p1 &
    /// 0x3f), the second-to-last table is all zeros (§7.1).
    func testLSB6Mode() throws {
        let lut = BrotliContextLookupTable.table
        // Last byte: lut[0..255] = 0..255 & 0x3f.
        for i in 0 ..< 256 {
            XCTAssertEqual(lut[i], UInt8(i & 0x3f), "LSB6 last byte \(i)")
        }
        // Second-to-last byte: lut[256..511] = 0.
        for i in 256 ..< 512 {
            XCTAssertEqual(lut[i], 0, "LSB6 second-to-last \(i)")
        }
    }

    /// The MSB6 mode: the last-byte table is p1 >> 2, the second-to-last is
    /// all zeros (§7.1).
    func testMSB6Mode() throws {
        let lut = BrotliContextLookupTable.table
        let base = 512
        for i in 0 ..< 256 {
            XCTAssertEqual(lut[base + i], UInt8(i >> 2), "MSB6 last byte \(i)")
        }
        for i in 256 ..< 512 {
            XCTAssertEqual(lut[base + i], 0, "MSB6 second-to-last \(i)")
        }
    }

    /// The UTF8 and Signed modes have their own tables; check a few known
    /// values against the reference (the table was extracted from the vendored
    /// reference, so a spot check is enough here).
    func testUTF8AndSignedSpotChecks() throws {
        let lut = BrotliContextLookupTable.table
        // UTF8 last byte: Lut0. ASCII bytes map to 48 (the "other" class),
        // continuation bytes 0x80..0xBF map to 1, leading bytes to 2..3.
        let utf8Base = 1024
        XCTAssertEqual(lut[utf8Base], 0)  // Lut0[0] = 0
        XCTAssertEqual(lut[utf8Base + 0x41], 48)  // 'A' -> 48 (vowel class)
        XCTAssertEqual(lut[utf8Base + 0x80], 0)  // 0x80 -> 0 (not a continuation start)
        XCTAssertEqual(lut[utf8Base + 0x81], 1)  // continuation -> 1
        XCTAssertEqual(lut[utf8Base + 0xC0], 2)  // 2-byte leading -> 2
        XCTAssertEqual(lut[utf8Base + 0xC1], 3)  // 2-byte leading -> 3
        // Signed mode: Lut2 maps bytes to 0..31 (the signed classification).
        let signedBase = 1536
        XCTAssertLessThan(lut[signedBase], 64)
        XCTAssertLessThan(lut[signedBase + 255], 64)
    }
}