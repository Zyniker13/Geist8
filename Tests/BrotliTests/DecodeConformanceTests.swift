import XCTest

@testable import Brotli

/// M2 "Done when": every corpus and fixture file decodes one-shot to its
/// original byte for byte.
///
/// The conformance oracles:
/// - the reference test corpus (`vendor/brotli/tests/testdata/`): every
///   `*.compressed` file decodes to its original;
/// - the generated fixtures (`Tests/BrotliTests/Fixtures/compressed/`): every
///   fixture decodes to its input.
///
/// This test is the regression test for the distance block-length decrement
/// (the reference's `ReadDistanceInternal` decrements `block_length[2]` after
/// reading the distance code symbol; without it the distance block switch never
/// fires and the distance context map slice goes stale, corrupting every
/// stream whose distance block spans a block boundary — alice29.txt exposed
/// this).
final class DecodeConformanceTests: XCTestCase {
    /// Decode every corpus file one-shot and compare to its original.
    func testM2_corpusDecodeOneShot() throws {
        let (passed, total, failures) = try ConformanceChecks.corpusDecodeOneShot()
        XCTAssertEqual(failures, [], "corpus decode failures: \(failures.joined(separator: "; "))")
        XCTAssertEqual(passed, total, "only \(passed)/\(total) corpus files decoded")
        print("NOTE: corpus one-shot: \(passed)/\(total) decode identically")
    }

    /// Decode every fixture one-shot and compare to its input.
    func testM2_fixtureDecodeOneShot() throws {
        let (passed, total, failures) = try ConformanceChecks.fixtureDecodeOneShot()
        XCTAssertEqual(failures, [], "fixture decode failures: \(failures.prefix(20).joined(separator: "; "))")
        XCTAssertEqual(passed, total, "only \(passed)/\(total) fixtures decoded")
        print("NOTE: fixtures one-shot: \(passed)/\(total) decode identically")
    }

    /// Every entry in bad-streams.json gives its exact error.
    func testM2_badStreamsGiveTheirError() throws {
        let (passed, total, failures) = try ConformanceChecks.badStreamsDecode()
        XCTAssertEqual(failures, [], "bad-stream failures: \(failures.prefix(20).joined(separator: "; "))")
        XCTAssertEqual(passed, total, "only \(passed)/\(total) bad streams gave their error")
        print("NOTE: bad-streams: \(passed)/\(total) give their exact error")
    }
}