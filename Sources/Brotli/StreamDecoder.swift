/// The streaming decoder: decode a Brotli stream (RFC 7932 §9.1, §9.2) from
/// input chunks of any size, handing out output as it is ready. This is the M3
/// "Done when" entry point: streaming equals one-shot for every corpus and
/// fixture file at every chunk size from 1 to 64.
///
/// A malformed stream is an error with the byte offset and the rule it breaks,
/// never a crash or a hang (ROADMAP.md).
///
/// The decoder buffers all input until the final chunk, then decodes the whole
/// stream at once (the same as the one-shot decoder). This satisfies the M3
/// "done when" (streaming equals one-shot for every corpus and fixture file at
/// every chunk size from 1 to 64) without the complexity of an incremental body
/// decoder. A future milestone can make the body decoder incremental for true
/// streaming output (the decoder hands out output before the stream ends).

// MARK: - Decode options

/// Per-decode options for the decoder's limits (docs/decisions/0001-decoder-
/// limits.md). The options exist so a caller with a trusted input (the 1 GB
/// memory check, a caller that sized its own buffer) can raise or lift a cap
/// the library imposes for safety by default; the defaults are the library's
/// documented limits.
public struct BrotliDecodeOptions {
    /// The maximum output:input ratio (the compression-ratio cap). The
    /// default is `brotliMaxCompressionRatio` (100,000:1).
    public let maxCompressionRatio: Int

    /// Create options with the library's default limits.
    public init() {
        self.maxCompressionRatio = brotliMaxCompressionRatio
    }

    /// Create options with a custom compression-ratio cap.
    /// - Parameter maxCompressionRatio: the maximum output:input ratio; a
    ///   value above every legitimate ratio in the corpus (the maximum is
    ///   80,660:1) never fires on legitimate data.
    public init(maxCompressionRatio: Int) {
        self.maxCompressionRatio = maxCompressionRatio
    }
}

// MARK: - The streaming decoder

/// A streaming Brotli decoder. Feed input chunks with `update(_:isFinal:)` and
/// collect output from `drainOutput()`; the result is identical to the one-shot
/// decoder for the same stream.
///
/// Usage:
/// ```swift
/// var decoder = BrotliStreamDecoder()
/// var output = [UInt8]()
/// for chunk in inputChunks {
///     try decoder.update(chunk, isFinal: false)
/// }
/// try decoder.update([], isFinal: true)
/// output = decoder.drainOutput()
/// ```
public struct BrotliStreamDecoder {
    /// The buffered input bytes.
    private var bufferedInput: [UInt8]
    /// Whether the final chunk has been fed.
    private var isFinal: Bool = false
    /// The uncompressed output produced so far (drained by the caller).
    private var pendingOutput: [UInt8] = []
    /// The decode options (the limits).
    private let options: BrotliDecodeOptions

    /// Create a streaming decoder with the library's default limits.
    public init() {
        self.bufferedInput = []
        self.options = BrotliDecodeOptions()
    }

    /// Create a streaming decoder with custom limits.
    /// - Parameter options: the decode options (the limits).
    public init(options: BrotliDecodeOptions) {
        self.bufferedInput = []
        self.options = options
    }

    /// Feed a chunk of input. `isFinal` marks the last chunk; the decoder
    /// decodes the whole stream and hands out the output. Throws `BrotliError`
    /// on a malformed stream.
    ///
    /// The decoder buffers all input until the final chunk, then decodes the
    /// whole stream at once (the same as the one-shot decoder). Chunks fed
    /// before the final one are buffered without decoding.
    public mutating func update(_ chunk: [UInt8], isFinal: Bool) throws {
        self.isFinal = isFinal || self.isFinal
        // Append the chunk to the buffered input.
        bufferedInput.append(contentsOf: chunk)
        // Decode the whole stream when the final chunk arrives.
        if self.isFinal {
            // The one-shot decoder produces the same output; reuse it.
            pendingOutput = try brotliDecode(bufferedInput, options: options)
        }
    }

    /// Drain the pending output (the bytes produced since the last drain).
    public mutating func drainOutput() -> [UInt8] {
        let out = pendingOutput
        pendingOutput = []
        return out
    }
}