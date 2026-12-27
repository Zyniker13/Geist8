import XCTest

@testable import Brotli

/// M3 "Done when": the limits. A decompression bomb (a tiny input declaring a
/// huge output) is stopped with its error instead of allocating unbounded
/// memory; legitimate streams (including the highest-ratio ones in the corpus
/// and fixtures) are unaffected.
///
/// The limits are documented in `docs/decisions/0001-decoder-limits.md`:
/// - an absolute output cap (`brotliMaxOutputBytes`, 1 GiB), and
/// - a compression-ratio cap (`brotliMaxCompressionRatio`, 100,000:1).
///
/// The bomb and the legitimate high-ratio stream are committed fixtures
/// (generated with the reference tool at quality 11, window 24):
/// - `limits/bomb-16m-zeros.br`: 16 MiB of zeros compressed to 14 bytes (a
///   1.2M:1 ratio, far above the cap) — a decompression bomb.
/// - `limits/legit-1m-zeros.br`: 1 MiB of zeros compressed to 14 bytes (a
///   74,898:1 ratio, under the cap) — legitimate, must decode.
final class DecoderLimitsTests: XCTestCase {
    /// The limit constants are the documented values.
    func testLimitsConstants() {
        XCTAssertEqual(brotliMaxOutputBytes, 1 << 30, "the absolute cap is 1 GiB")
        XCTAssertEqual(brotliMaxCompressionRatio, 100_000, "the ratio cap is 100,000:1")
    }

    /// The check function throws over the absolute cap.
    func testCheckOutputLimit_absoluteCap() {
        XCTAssertThrowsError(
            try brotliCheckOutputLimit(outputBytes: brotliMaxOutputBytes + 1,
                                       inputBytes: 1 << 20)) { error in
            guard let e = error as? BrotliError else {
                XCTFail("expected a BrotliError, got \(error)")
                return
            }
            XCTAssertEqual(e.rule, "output limit")
        }
    }

    /// The check function throws over the compression-ratio cap.
    func testCheckOutputLimit_ratioCap() {
        XCTAssertThrowsError(
            try brotliCheckOutputLimit(outputBytes: brotliMaxCompressionRatio + 1,
                                       inputBytes: 1)) { error in
            guard let e = error as? BrotliError else {
                XCTFail("expected a BrotliError, got \(error)")
                return
            }
            XCTAssertEqual(e.rule, "output limit")
        }
    }

    /// The check function does not throw under both caps, including at the
    /// highest ratio in the corpus and fixtures (80,660:1 for a 1 MiB all-zero
    /// input compressed to 13 bytes).
    func testCheckOutputLimit_underCaps() throws {
        XCTAssertNoThrow(try brotliCheckOutputLimit(outputBytes: 1000, inputBytes: 100))
        XCTAssertNoThrow(
            try brotliCheckOutputLimit(outputBytes: 1_048_576, inputBytes: 13))
        XCTAssertNoThrow(
            try brotliCheckOutputLimit(outputBytes: brotliMaxOutputBytes,
                                       inputBytes: brotliMaxOutputBytes))
    }

    /// A decompression bomb — a tiny input declaring a huge output — is stopped
    /// with its error instead of allocating unbounded memory. The committed
    /// bomb fixture is 16 MiB of zeros compressed to 14 bytes (a 1.2M:1 ratio,
    /// far above the 100,000:1 cap); before the limits it decoded fine, now it
    /// throws the output limit.
    func testLimits_decompressionBombThrows() throws {
        let bomb = try limitsFixture("bomb-16m-zeros.br")
        XCTAssertLessThan(bomb.count, 100, "the bomb must be tiny")
        XCTAssertThrowsError(try brotliDecode(bomb)) { error in
            guard let e = error as? BrotliError else {
                XCTFail("expected a BrotliError, got \(error)")
                return
            }
            XCTAssertEqual(e.rule, "output limit",
                "the bomb must be stopped by the output limit, got: \(e)")
        }
    }

    /// A legitimate high-ratio stream (1 MiB of zeros, 74,898:1) is NOT stopped
    /// by the limits: it is under both caps, so it decodes to its full size.
    func testLimits_legitimateHighRatioStreamDecodes() throws {
        let data = try limitsFixture("legit-1m-zeros.br")
        let out = try brotliDecode(data)
        XCTAssertEqual(out.count, 1_048_576, "the 1 MiB all-zero stream decodes to 1 MiB")
        let ratio = out.count / data.count
        XCTAssertGreaterThan(ratio, 1000, "the stream is high-ratio (a good bomb test)")
        XCTAssertLessThan(ratio, brotliMaxCompressionRatio,
            "but under the ratio cap, so it must decode")
    }

    /// Load a committed limits fixture by name.
    private func limitsFixture(_ name: String) throws -> [UInt8] {
        let url = try XCTUnwrap(
            Bundle.module.url(forResource: name, withExtension: nil,
                              subdirectory: "Fixtures/limits"),
            "missing limits fixture \(name)")
        return [UInt8](try Data(contentsOf: url))
    }
}