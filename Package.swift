// swift-tools-version:5.10
// The swift-tools-version declares the minimum version of Swift required to
// build this package. swift-brotli targets Swift 5.10+, macOS 13+, iOS 16+,
// and Linux (see ROADMAP.md).
//
// One library product, `Brotli`, with no dependencies outside the Swift
// standard library and Foundation: no zlib, no Compression framework, and no
// C code in the product. The vendored google/brotli C sources under vendor/
// are test tooling only (see vendor/brotli/SOURCE.md) and are never part of a
// product.

import PackageDescription

let package = Package(
    name: "swift-brotli",
    platforms: [
        .macOS(.v13),
        .iOS(.v16),
    ],
    products: [
        .library(name: "Brotli", targets: ["Brotli"]),
        // The M3 memory check: a release-mode executable that decodes a
        // generated 1 GB stream and reports its peak memory from getrusage
        // (ROADMAP.md M3). Test tooling only, never part of the library.
        .executable(name: "MemoryCheck", targets: ["MemoryCheck"]),
    ],
    targets: [
        .target(
            name: "Brotli",
            dependencies: []
        ),
        .executableTarget(
            name: "MemoryCheck",
            dependencies: ["Brotli"]
        ),
        .testTarget(
            name: "BrotliTests",
            dependencies: ["Brotli"],
            resources: [
                .copy("Fixtures"),
                .copy("Conformance"),
            ]
        ),
    ]
)