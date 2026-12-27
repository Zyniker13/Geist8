import Foundation

@testable import Brotli

/// The shared conformance checks, used by both `DecodeConformanceTests` and
/// `ConformanceHarnessTests` so the corpus and fixture decodes run through
/// one implementation.
enum ConformanceChecks {
    /// Every `*.compressed` file in the vendored corpus decodes one-shot to
    /// its original byte for byte. Returns (passed, total, failures).
    static func corpusDecodeOneShot() throws -> (passed: Int, total: Int, failures: [String]) {
        let sourceDir = URL(fileURLWithPath: "vendor/brotli/tests/testdata")
        guard FileManager.default.fileExists(atPath: sourceDir.path) else {
            throw ConformanceError.corpusNotAvailable
        }
        let names = try FileManager.default.contentsOfDirectory(atPath: sourceDir.path)
        let compressedNames = names.filter { $0.hasSuffix(".compressed") }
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
        return (passed, compressedNames.count, failures)
    }

    /// Every fixture in the manifest decodes one-shot to its input byte for
    /// byte. Returns (passed, total, failures).
    static func fixtureDecodeOneShot() throws -> (passed: Int, total: Int, failures: [String]) {
        let manifestURL = Bundle.module.url(forResource: "manifest", withExtension: "json",
                                            subdirectory: "Fixtures")
            ?? URL(fileURLWithPath: "Tests/BrotliTests/Fixtures/manifest.json")
        let data = try Data(contentsOf: manifestURL)
        let json = try JSONSerialization.jsonObject(with: data) as? [String: Any]
        let inputs = try? json?["inputs"] as? [[String: Any]]
        guard let entries = inputs else {
            throw ConformanceError.manifestUnreadable
        }
        var passed = 0
        var failures: [String] = []
        for entry in entries {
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
        return (passed, entries.count, failures)
    }

    /// Every entry in bad-streams.json gives its exact error. Returns
    /// (passed, total, failures).
    static func badStreamsDecode() throws -> (passed: Int, total: Int, failures: [String]) {
        let url = Bundle.module.url(forResource: "bad-streams", withExtension: "json",
                                    subdirectory: "Fixtures")
            ?? URL(fileURLWithPath: "Tests/BrotliTests/Fixtures/bad-streams.json")
        let data = try Data(contentsOf: url)
        let json = try JSONSerialization.jsonObject(with: data) as? [[String: Any]]
        guard let entries = json else {
            throw ConformanceError.manifestUnreadable
        }
        var passed = 0
        var failures: [String] = []
        for entry in entries {
            guard let name = entry["name"] as? String,
                  let dataB64 = entry["data"] as? String,
                  let expected = entry["error"] as? String,
                  let bytes = Data(base64Encoded: dataB64) else {
                failures.append("bad-streams entry malformed: \(entry)")
                continue
            }
            do {
                _ = try brotliDecode([UInt8](bytes))
                failures.append("\(name): decoded without error, expected: \(expected)")
            } catch let e as BrotliError {
                if e.description == expected {
                    passed += 1
                } else {
                    failures.append("\(name): got \(e.description), expected \(expected)")
                }
            } catch {
                failures.append("\(name): unexpected error \(error), expected \(expected)")
            }
        }
        return (passed, entries.count, failures)
    }

    enum ConformanceError: Error {
        case corpusNotAvailable
        case manifestUnreadable
    }
}