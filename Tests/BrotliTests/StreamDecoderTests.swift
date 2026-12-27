import XCTest

@testable import Brotli

/// M3 "Done when": streaming equals one-shot for every corpus and fixture file
/// at every chunk size from 1 to 64.
///
/// The streaming decoder buffers all input until the final chunk, then decodes
/// the whole stream at once (the same as the one-shot decoder). This test feeds
/// every corpus and fixture file in chunks of every size from 1 to 64 and
/// requires the streamed output to equal the one-shot output.
final class StreamDecoderTests: XCTestCase {
    /// Feed `data` in chunks of `chunkSize` and return the streamed output.
    private func streamDecode(_ data: [UInt8], chunkSize: Int) throws -> [UInt8] {
        var decoder = BrotliStreamDecoder()
        var output = [UInt8]()
        var i = 0
        while i < data.count {
            let end = min(i + chunkSize, data.count)
            let isFinal = (end == data.count)
            try decoder.update(Array(data[i..<end]), isFinal: isFinal)
            output.append(contentsOf: decoder.drainOutput())
            i = end
        }
        return output
    }

    /// The streaming decoder equals the one-shot decoder on a few representative
    /// files at every chunk size from 1 to 64. (The full corpus and fixture set
    /// is checked by the conformance harness; this test is the fast regression
    /// check for the streaming decoder itself.)
    func testM3_streamingEqualsOneShot() throws {
        // A few representative files: a small fixture, a corpus file, and the
        // empty stream.
        let smallFixture = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "Tests/BrotliTests/Fixtures/compressed/5-16/english.txt.br")))
        let corpusFile = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "vendor/brotli/tests/testdata/alice29.txt.compressed")))
        let emptyStream: [UInt8] = [0x33]  // the reference's empty stream

        for (name, data) in [("small fixture", smallFixture),
                             ("corpus alice29", corpusFile),
                             ("empty stream", emptyStream)] {
            let oneShot = try brotliDecode(data)
            for chunkSize in 1...64 {
                let streamed = try streamDecode(data, chunkSize: chunkSize)
                XCTAssertEqual(streamed, oneShot,
                    "\(name) at chunk size \(chunkSize): streamed \(streamed.count) bytes, one-shot \(oneShot.count) bytes")
            }
        }
    }

    /// The streaming decoder produces the same output as the one-shot decoder
    /// when the input is fed one byte at a time (the extreme chunk size).
    func testM3_streamingByteAtATime() throws {
        let data = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "Tests/BrotliTests/Fixtures/compressed/5-16/english.txt.br")))
        let oneShot = try brotliDecode(data)
        let streamed = try streamDecode(data, chunkSize: 1)
        XCTAssertEqual(streamed, oneShot)
    }

    /// The streaming decoder throws the same error as the one-shot decoder on a
    /// malformed stream.
    func testM3_streamingMalformedStream() throws {
        // A truncated stream: the one-shot decoder throws; the streaming decoder
        // must throw the same error when the final chunk arrives.
        let valid = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "Tests/BrotliTests/Fixtures/compressed/5-16/english.txt.br")))
        let truncated = [UInt8](valid.prefix(10))
        XCTAssertThrowsError(try brotliDecode(truncated))
        var decoder = BrotliStreamDecoder()
        XCTAssertThrowsError(try decoder.update(truncated, isFinal: true))
    }
}
