// Brotli — a placeholder so the package builds. The real decoder and encoder
// land in M1–M4 (see ROADMAP.md). At M0 this target exists so that
// `swift build`, `swift test`, and the conformance harness have something to
// compile against; every conformance case is expected to fail until the
// implementation lands, and is listed in Tests/Conformance/expected-failures.txt.

/// The Brotli library version.
public enum Brotli {
    /// The library version, following semver.
    public static let version = "0.0.0"
}