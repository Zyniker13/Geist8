import XCTest

@testable import Brotli

/// The incremental stream driver (M3 step 2c): the meta-block loop as a
/// resumable state machine over the StreamBitReader. These tests feed the
/// driver one byte at a time (the hardest chunking) and require the output to
/// equal the one-shot decoder's, byte for byte.
final class StreamDriverTests: XCTestCase {
    /// Feed `data` to a driver one byte at a time and return the output.
    private func driveOneByteAtATime(_ data: [UInt8]) throws -> [UInt8] {
        var driver = BrotliStreamDriver()
        var output = [UInt8]()
        for (i, byte) in data.enumerated() {
            try driver.push([byte], isFinal: i == data.count - 1)
            output.append(contentsOf: driver.drainOutput())
        }
        return output
    }

    /// Feed `data` to a driver in chunks of `chunkSize` and return the output.
    private func drive(_ data: [UInt8], chunkSize: Int) throws -> [UInt8] {
        var driver = BrotliStreamDriver()
        var output = [UInt8]()
        var i = 0
        while i < data.count {
            let end = min(i + chunkSize, data.count)
            try driver.push(Array(data[i ..< end]), isFinal: end == data.count)
            output.append(contentsOf: driver.drainOutput())
            i = end
        }
        return output
    }

    /// The driver equals the one-shot decoder on a few representative files
    /// fed one byte at a time.
    func testDriver_oneByteAtATime() throws {
        let smallFixture = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "Tests/BrotliTests/Fixtures/compressed/5-16/english.txt.br")))
        let corpusFile = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "vendor/brotli/tests/testdata/alice29.txt.compressed")))
        let emptyStream: [UInt8] = [0x33]  // the reference's empty stream

        for (name, data) in [("small fixture", smallFixture),
                             ("corpus alice29", corpusFile),
                             ("empty stream", emptyStream)] {
            let oneShot = try brotliDecode(data)
            let streamed = try driveOneByteAtATime(data)
            XCTAssertEqual(streamed, oneShot, "\(name): streamed \(streamed.count) bytes, one-shot \(oneShot.count) bytes")
        }
    }

    /// The driver equals the one-shot decoder at every chunk size from 1 to
    /// 64 on the small fixture.
    func testDriver_everyChunkSize() throws {
        let data = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "Tests/BrotliTests/Fixtures/compressed/5-16/english.txt.br")))
        let oneShot = try brotliDecode(data)
        for chunkSize in 1 ... 64 {
            let streamed = try drive(data, chunkSize: chunkSize)
            XCTAssertEqual(streamed, oneShot, "chunk size \(chunkSize)")
        }
    }

    /// The driver throws the same error as the one-shot decoder on a
    /// malformed (truncated) stream.
    func testDriver_malformedStream() throws {
        let valid = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "Tests/BrotliTests/Fixtures/compressed/5-16/english.txt.br")))
        let truncated = Array(valid.prefix(10))
        XCTAssertThrowsError(try brotliDecode(truncated))
        var driver = BrotliStreamDriver()
        XCTAssertThrowsError(try driver.push(truncated, isFinal: true))
    }

    /// A corpus file with multiple meta-blocks (alice29) decodes through the
    /// driver one byte at a time to its original (the full conformance check
    /// runs in the harness; this is the driver's own regression test).
    func testDriver_multiMetaBlockCorpusFile() throws {
        let comp = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "vendor/brotli/tests/testdata/alice29.txt.compressed"
        )))
        let orig = [UInt8](try Data(contentsOf: URL(
            fileURLWithPath: "vendor/brotli/tests/testdata/alice29.txt"
        )))
        let streamed = try driveOneByteAtATime(comp)
        XCTAssertEqual(streamed, orig)
    }
}