import XCTest

@testable import Brotli

/// M1 "Done when": every corpus and fixture file's meta-block header parses.
///
/// The conformance oracle: the reference test corpus (`vendor/brotli/
/// tests/testdata/`) and the generated fixtures (`Tests/BrotliTests/
/// Fixtures/compressed/`) are real Brotli streams. This test reads the stream
/// header (§9.1) and the first meta-block header (§9.2) of every one, and
/// fails if any does not parse. It does not decode the meta-block data (that
/// is M2); it checks that the header parsing works on real streams.
final class MetaBlockHeaderConformanceTests: XCTestCase {
    /// The corpus files (every `*.compressed*` file in the vendored corpus).
    private func corpusFiles() throws -> [URL] {
        let dir = try XCTUnwrap(
            Bundle.module.url(forResource: "Fixtures", withExtension: nil)?
                .deletingLastPathComponent()
                .deletingLastPathComponent()
                .deletingLastPathComponent()
                .appendingPathComponent("vendor/brotli/tests/testdata"))
        // The bundle does not include the vendor directory; read from the
        // source tree directly. The test runs from the package root.
        let sourceDir = URL(fileURLWithPath: "vendor/brotli/tests/testdata")
        guard FileManager.default.fileExists(atPath: sourceDir.path) else {
            // Fall back to the bundle if the source tree is not available.
            return corpusFilesFromBundle(dir)
        }
        let names = try FileManager.default.contentsOfDirectory(atPath: sourceDir.path)
        return names
            .filter { $0.hasSuffix(".compressed") || $0.contains(".compressed.") }
            .sorted()
            .map { sourceDir.appendingPathComponent($0) }
    }

    private func corpusFilesFromBundle(_ dir: URL) -> [URL] {
        // The bundle does not include the corpus; this is a fallback that
        // returns an empty list (the test skips the corpus check).
        []
    }

    /// The fixture files (every `*.br` under Fixtures/compressed/).
    private func fixtureFiles() throws -> [URL] {
        let dir = try XCTUnwrap(
            Bundle.module.url(forResource: "Fixtures", withExtension: nil)?
                .appendingPathComponent("compressed"))
        let fm = FileManager.default
        guard let en = fm.enumerator(at: dir, includingPropertiesForKeys: nil) else {
            return []
        }
        var out: [URL] = []
        for case let url as URL in en {
            var isDir: ObjCBool = false
            guard fm.fileExists(atPath: url.path, isDirectory: &isDir),
                  !isDir.boolValue, url.path.hasSuffix(".br") else { continue }
            out.append(url)
        }
        return out.sorted { $0.path < $1.path }
    }

    /// Read the stream header and the first meta-block header of a stream.
    /// Throws `BrotliError` if the header does not parse.
    private func parseHeader(_ url: URL) throws -> (Int, MetaBlockHeader) {
        let data = [UInt8](try Data(contentsOf: url))
        var br = BitReader(data)
        let windowBits = try WBITSCode.decode(&br)
        let header = try MetaBlockHeaderDecoder.decode(&br)
        return (windowBits, header)
    }

    /// Every corpus file's meta-block header parses.
    func testM1_corpusMetaBlockHeadersParse() throws {
        let files = try corpusFiles()
        XCTAssertFalse(files.isEmpty, "no corpus files found")
        var parsed = 0
        var errors: [String] = []
        for url in files {
            do {
                _ = try parseHeader(url)
                parsed += 1
            } catch {
                errors.append("\(url.lastPathComponent): \(error)")
            }
        }
        XCTAssertGreaterThan(parsed, 10, "too few corpus files parsed: \(parsed)")
        XCTAssertTrue(errors.isEmpty, "corpus header parse errors:\n" + errors.prefix(20).joined(separator: "\n"))
        print("NOTE: parsed \(parsed) corpus meta-block headers")
    }

    /// Every fixture file's meta-block header parses.
    func testM1_fixtureMetaBlockHeadersParse() throws {
        let files = try fixtureFiles()
        XCTAssertFalse(files.isEmpty, "no fixture files found")
        var parsed = 0
        var errors: [String] = []
        for url in files {
            do {
                _ = try parseHeader(url)
                parsed += 1
            } catch {
                errors.append("\(url.path): \(error)")
            }
        }
        XCTAssertGreaterThan(parsed, 100, "too few fixture files parsed: \(parsed)")
        XCTAssertTrue(errors.isEmpty, "fixture header parse errors:\n" + errors.prefix(20).joined(separator: "\n"))
        print("NOTE: parsed \(parsed) fixture meta-block headers")
    }
}