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
        let sourceDir = URL(fileURLWithPath: "vendor/brotli/tests/testdata")
        guard FileManager.default.fileExists(atPath: sourceDir.path) else {
            throw XCTSkip("vendor corpus not available")
        }
        let names = try FileManager.default.contentsOfDirectory(atPath: sourceDir.path)
        let compressedNames = names.filter { $0.hasSuffix(".compressed") }
        XCTAssertFalse(compressedNames.isEmpty, "no corpus files found")
        var passed = 0
        var failures: [String] = []
        for name in compressedNames {
            let origName = String(name.dropLast(".compressed".count))
            let compURL = sourceDir.appendingPathComponent(name)
            let origURL = sourceDir.appendingPathComponent(origName)
            guard let comp = try? Data(contentsOf: compURL),
                  let orig = try? Data(contentsOf: origURL) else {
                failures.append("\(name): missing original")
                continue
            }
            do {
                let decoded = try brotliDecode([UInt8](comp))
                if decoded == [UInt8](orig) {
                    passed += 1
                } else {
                    failures.append("\(name): decoded \(decoded.count) bytes, want \(orig.count)")
                }
            } catch {
                failures.append("\(name): \(error)")
            }
        }
        XCTAssertEqual(failures, [], "corpus decode failures: \(failures.joined(separator: "; "))")
        XCTAssertEqual(passed, compressedNames.count, "only \(passed)/\(compressedNames.count) corpus files decoded")
        print("NOTE: corpus one-shot: \(passed)/\(compressedNames.count) decode identically")
    }

    /// Decode every fixture one-shot and compare to its input.
    func testM2_fixtureDecodeOneShot() throws {
        let manifestURL = Bundle.module.url(forResource: "manifest", withExtension: "json",
                                            subdirectory: "Fixtures")
            ?? URL(fileURLWithPath: "Tests/BrotliTests/Fixtures/manifest.json")
        let data = try Data(contentsOf: manifestURL)
        let json = try JSONSerialization.jsonObject(with: data) as? [String: Any]
        let inputs = try XCTUnwrap(json?["inputs"] as? [[String: Any]])
        XCTAssertFalse(inputs.isEmpty, "no fixture entries in manifest")
        var passed = 0
        var failures: [String] = []
        for entry in inputs {
            guard let input = entry["input"] as? String,
                  let quality = entry["quality"] as? Int,
                  let window = entry["window"] as? Int else { continue }
            let compPath = "Tests/BrotliTests/Fixtures/compressed/\(quality)-\(window)/\(input).br"
            let origPath = "Tests/BrotliTests/Fixtures/inputs/\(input)"
            guard let comp = try? Data(contentsOf: URL(fileURLWithPath: compPath)),
                  let orig = try? Data(contentsOf: URL(fileURLWithPath: origPath)) else {
                failures.append("\(compPath): missing")
                continue
            }
            do {
                let decoded = try brotliDecode([UInt8](comp))
                if decoded == [UInt8](orig) {
                    passed += 1
                } else {
                    failures.append("\(compPath): decoded \(decoded.count) want \(orig.count)")
                }
            } catch {
                failures.append("\(compPath): \(error)")
            }
        }
        XCTAssertEqual(failures, [], "fixture decode failures: \(failures.prefix(20).joined(separator: "; "))")
        XCTAssertEqual(passed, inputs.count, "only \(passed)/\(inputs.count) fixtures decoded")
        print("NOTE: fixtures one-shot: \(passed)/\(inputs.count) decode identically")
    }
}