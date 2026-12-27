import XCTest

@testable import Brotli

/// M0 conformance harness: the skeleton that every later milestone fills in.
///
/// At M0 the library is a placeholder (ROADMAP.md M0: "Every case fails at
/// first, so list them all"). This harness prints the pass count and fails on
/// any case that is not named in `Tests/Conformance/expected-failures.txt`,
/// so the list only ever shrinks. Each case here is a stub that the matching
/// milestone implements; until then it is expected to fail and is listed.
///
/// The oracles (ROADMAP.md):
/// - the reference test corpus (`vendor/brotli/tests/testdata/`): every
///   `*.compressed*` file decodes to its original, one-shot and streaming;
/// - fixtures made by the reference tool (`Tests/Fixtures/`): the decoder
///   reads every one;
/// - cross-checks of the encoder: the reference tool decodes our output;
/// - the specification (RFC 7932): each part is a section-named test;
/// - malformed streams (`Tests/Fixtures/bad-streams.json`);
/// - fuzzing (100,000 mutated streams).
final class ConformanceHarnessTests: XCTestCase {
    /// The conformance cases, each with the milestone that implements it and
    /// whether it is expected to fail at M0. The harness fails on any case
    /// that is not in `expected-failures.txt`, and on any listed case that
    /// passes, so this list and the file must agree.
    struct Case {
        let scope: String
        let milestone: String
    }

    private let cases: [Case] = [
        Case(scope: "decode corpus-one-shot", milestone: "M2"),
        Case(scope: "decode corpus-streaming", milestone: "M3"),
        Case(scope: "decode fixtures", milestone: "M2"),
        Case(scope: "decode bad-streams", milestone: "M2"),
        Case(scope: "encode roundtrip", milestone: "M4"),
        Case(scope: "encode cross-check", milestone: "M4"),
        Case(scope: "encode size-checks", milestone: "M4"),
        Case(scope: "encoder streaming", milestone: "M4"),
        Case(scope: "limits", milestone: "M3"),
        Case(scope: "fuzz", milestone: "M5"),
    ]

    /// The scopes listed in expected-failures.txt. Each entry line is
    /// `<scope> <milestone>`; comment lines (starting with "#") and blank
    /// lines are ignored. The scope is the first whitespace-separated token.
    private func expectedFailures() throws -> Set<String> {
        let url = try XCTUnwrap(
            Bundle.module.url(forResource: "Conformance", withExtension: nil)?
                .appendingPathComponent("expected-failures.txt"))
        let text = try String(contentsOf: url, encoding: .utf8)
        var scopes = Set<String>()
        for line in text.split(separator: "\n") {
            let trimmed = line.trimmingCharacters(in: .whitespaces)
            guard !trimmed.isEmpty, !trimmed.hasPrefix("#") else { continue }
            // A case line is "<scope...> <milestone>", where the milestone is
            // a bare "M<number>" and the scope is everything before it. Split
            // on the milestone token so multi-word scopes ("decode
            // corpus-one-shot") parse correctly.
            guard let milestoneRange = trimmed.range(of: " M", options: .backwards) else {
                continue
            }
            let scope = String(trimmed[trimmed.startIndex ..< milestoneRange.lowerBound])
            // The milestone token is "M<number>"; the range starts at the
            // space before "M", so drop the space and the "M" to leave the
            // digits. Require the rest to be ASCII digits.
            let afterSpace = trimmed[milestoneRange.lowerBound...]
            let milestone = String(afterSpace.dropFirst().dropFirst())
            let milestoneOK = milestone.count >= 1
                && milestone.unicodeScalars.allSatisfy({ (30...57).contains($0.value) })
            guard milestoneOK else { continue }
            scopes.insert(scope)
        }
        return scopes
    }

    /// The harness: every case must either pass or be listed as an expected
    /// failure, and every listed scope must be a real case. This test passes
    /// when the list and the case set agree, and prints the pass count.
    func testHarnessListsEveryCase() throws {
        let listed = try expectedFailures()
        let caseScopes = Set(cases.map { $0.scope })
        // Every listed scope must be a real case (no stale entries).
        let stale = listed.subtracting(caseScopes)
        XCTAssertTrue(stale.isEmpty, "stale entries in expected-failures.txt: \(stale.sorted())")
        // Every case must either pass or be listed as an expected failure;
        // a case that passes must NOT be listed (a stale entry is a failure).
        var passing: [String] = []
        for c in cases {
            if passes(c) {
                passing.append(c.scope)
                XCTAssertFalse(listed.contains(c.scope),
                    "case that passes is listed as an expected failure: \(c.scope)")
            } else {
                XCTAssertTrue(listed.contains(c.scope),
                    "failing case not listed as an expected failure: \(c.scope)")
            }
        }
        print("NOTE: \(cases.count) conformance cases, \(passing.count) passing, \(listed.count) listed as expected failures")
    }

    /// Whether a case passes. The M2 decode cases run the real conformance
    /// checks; every other case is not implemented yet and fails.
    private func passes(_ c: Case) -> Bool {
        switch c.scope {
        case "decode corpus-one-shot":
            return (try? ConformanceChecks.corpusDecodeOneShot())?.failures.isEmpty ?? false
        case "decode fixtures":
            return (try? ConformanceChecks.fixtureDecodeOneShot())?.failures.isEmpty ?? false
        case "decode bad-streams":
            return (try? ConformanceChecks.badStreamsDecode())?.failures.isEmpty ?? false
        case "decode corpus-streaming":
            return (try? ConformanceChecks.corpusDecodeStreaming())?.failures.isEmpty ?? false
        case "limits":
            return ConformanceChecks.limitsPass()
        default:
            // Not implemented yet (encode, fuzz): the case fails and must be
            // listed.
            return false
        }
    }
}