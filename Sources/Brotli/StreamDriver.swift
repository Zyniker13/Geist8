/// The incremental stream driver (M3 step 2c): the meta-block loop as a
/// resumable state machine over the `StreamBitReader`. It consumes each input
/// chunk as it arrives, keeps the ring buffer and the decoder state between
/// calls, and hands output to the caller as soon as it is written — holding
/// no more than the window plus one meta-block of working state.
///
/// The driver is the engine behind `BrotliStreamDecoder`; the public decoder
/// adds the chunk-buffer and drain API on top. The one-shot decoder
/// (`brotliDecode`) is untouched: it runs the same format decoders over the
/// `BitReader` in one call.
///
/// A malformed stream is an error with the byte offset and the rule it
/// breaks, never a crash or a hang (ROADMAP.md).


// MARK: - The driver

/// The resumable state machine that drives the format decoders over a
/// `StreamBitReader`.
///
/// ## Resumability
///
/// Every parse section (the stream header, a meta-block header, a compressed
/// meta-block's prelude, an uncompressed meta-block's bytes, a metadata
/// meta-block's bytes, the body loop) is run from a `mark()` taken before the
/// section. A `BrotliNeedMoreInputError` from anywhere inside a section
/// rewinds the reader to the section's mark and returns: the section is
/// re-run from its start when the next chunk arrives. The body loop is
/// different — its state lives in the `MetaBlockBodyDecoder` (resumable
/// stored state), so a pause inside the body resumes the loop itself, not the
/// section; the body's mark is only used to restart the section that built
/// the body, and the body decoder is kept across pauses.
///
/// The driver never holds more than:
/// - the reader's retained tail (input from the last discard point on),
/// - the ring buffer (the window, 2^windowBits bytes),
/// - one meta-block's working state (the body decoder, the current header),
/// - the output buffer, which is yielded to the caller at every
///   `runChunk` return (so the caller's drain bounds it).
public struct BrotliStreamDriver {
    // MARK: The reader and the options.

    /// The resumable bit reader.
    private var reader = StreamBitReader()
    /// The decode options (the limits).
    private let options: BrotliDecodeOptions

    // MARK: Stream state (persist across chunks).

    /// The stream header, once read (nil before the first chunk is parsed).
    private var streamHeader: WBITSCode.Result?
    /// The ring buffer, once the stream header is known (the window).
    private var ring: RingBuffer?
    /// The distance ring buffer (persist across meta-blocks).
    private var distRing = DistanceRingBuffer()
    /// The max_distance high-water mark (persist across meta-blocks).
    private var maxDistance = 0
    /// The total input bytes consumed so far (for the ratio limit). The
    /// driver counts every byte pushed, not just the bytes read, so the cap
    /// measures the whole stream like the one-shot decoder's.
    private var inputBytesPushed = 0
    /// Whether the final chunk has been pushed.
    private var isFinal = false
    /// Whether the last meta-block has been parsed (the stream is done).
    private var streamFinished = false

    // MARK: Section state (the current parse section).

    /// The current section's state.
    private enum Section {
        /// Nothing started: read the stream header.
        case streamHeader
        /// Reading a meta-block header.
        case metaBlockHeader
        /// Reading a compressed meta-block's prelude (the body decoder is
        /// built when the prelude completes).
        case prelude
        /// Running a compressed meta-block's body.
        case body
        /// Copying an uncompressed meta-block's bytes.
        case uncompressed
        /// Skipping a metadata meta-block's bytes.
        case metadata
        /// The stream is finished.
        case done
    }
    private var section: Section = .streamHeader

    /// The mark taken before the current section (for the restart).
    private var sectionMark = 0
    /// The meta-block header of the current meta-block (set in
    /// `.metaBlockHeader`, used by `.prelude`/`.body`/`.uncompressed`/
    /// `.metadata`).
    private var header: MetaBlockHeader?
    /// The body decoder of the current compressed meta-block (built in
    /// `.prelude`, run in `.body`).
    private var body: MetaBlockBodyDecoder?
    /// The partial output of the current body across pauses (the body
    /// decoder appends to the array it is given, so a paused body must be
    /// given the same array; nil when no body is running).
    private var bodyOutputStorage: [UInt8]?
    /// Whether the current uncompressed meta-block's leading align is done
    /// (the section's mark is taken after it, so a restart never re-aligns).
    private var uncompressedAligned = false
    /// The number of uncompressed bytes read so far in the current
    /// uncompressed meta-block (the read is bounded by the input available).
    private var uncompressedRead = 0
    /// The number of metadata bytes skipped so far in the current metadata
    /// meta-block.
    private var metadataSkipped = 0
    /// Whether the current metadata meta-block's leading align is done (the
    /// section's mark is taken after it, so a restart never re-aligns).
    private var metadataAligned = false

    // MARK: Output.

    /// The output produced since the last yield (handed to the caller at
    /// every `runChunk` return).
    private var pendingOutput: [UInt8] = []

    /// Create a driver with the library's default limits.
    public init() {
        self.options = BrotliDecodeOptions()
    }

    /// Create a driver with custom limits.
    public init(options: BrotliDecodeOptions) {
        self.options = options
    }

    /// The limit-check closure for the current decode (the ratio cap is
    /// measured against the bytes pushed so far, so a bomb is stopped as
    /// soon as its output outruns its input).
    private func checkLimits(_ outputBytes: Int) throws {
        try brotliCheckOutputLimit(outputBytes: outputBytes, inputBytes: inputBytesPushed,
                                   maxCompressionRatio: options.maxCompressionRatio)
    }

    /// Push a chunk of input and decode as much as the chunk allows. Output
    /// produced is appended to `pendingOutput` (drain it with
    /// `drainOutput()`). A `BrotliNeedMoreInputError` is internal: the driver
    /// rewinds to the section's mark and returns, waiting for more input; it
    /// never escapes.
    ///
    /// Throws `BrotliError` on a malformed stream or a limit.
    public mutating func push(_ chunk: [UInt8], isFinal: Bool) throws {
        reader.push(chunk)
        inputBytesPushed += chunk.count
        if isFinal {
            reader.setFinal()
            self.isFinal = true
        }
        try runChunks()
    }

    /// Run the state machine until it pauses (need-more), finishes, or
    /// throws. Bounded by the input available: every pass consumes at least
    /// one bit or the machine is done, so it cannot spin.
    private mutating func runChunks() throws {
        var progress = true
        while progress && !streamFinished {
            progress = false
            switch section {
            case .streamHeader:
                progress = try runStreamHeaderSection()
            case .metaBlockHeader:
                progress = try runMetaBlockHeaderSection()
            case .prelude:
                progress = try runPreludeSection()
            case .body:
                progress = try runBodySection()
            case .uncompressed:
                progress = try runUncompressedSection()
            case .metadata:
                progress = try runMetadataSection()
            case .done:
                break
            }
        }
    }

    // MARK: The sections.

    /// The stream header section: read WBITS (§9.1) and initialize the ring.
    private mutating func runStreamHeaderSection() throws -> Bool {
        sectionMark = reader.mark()
        do {
            let header = try WBITSCode.decodeResult(&reader)
            streamHeader = header
            ring = RingBuffer(size: 1 << header.windowBits)
            section = .metaBlockHeader
            return true
        } catch is BrotliNeedMoreInputError {
            reader.rewind(to: sectionMark)
            return false
        }
    }

    /// The meta-block header section: read the header (§9.2) and dispatch on
    /// its kind.
    private mutating func runMetaBlockHeaderSection() throws -> Bool {
        sectionMark = reader.mark()
        do {
            let header = try MetaBlockHeaderDecoder.decode(&reader)
            self.header = header
            if header.isLast && header.kind == .empty {
                // The stream ends here: the last byte's remaining bits must
                // be zero (the reference's BrotliJumpToByteBoundary at
                // METABLOCK_DONE for the last meta-block).
                try reader.alignToByteBoundary()
                streamFinished = true
                section = .done
                return true
            }
            switch header.kind {
            case .empty:
                section = .metaBlockHeader
                return true
            case .metadata:
                metadataSkipped = 0
                metadataAligned = false
                section = .metadata
                return true
            case .uncompressed:
                uncompressedAligned = false
                uncompressedRead = 0
                section = .uncompressed
                return true
            case .compressed:
                section = .prelude
                return true
            }
        } catch is BrotliNeedMoreInputError {
            reader.rewind(to: sectionMark)
            return false
        }
    }

    /// The compressed meta-block's prelude section: read the trees, the tree
    /// groups, and the context maps; build the body decoder. The mark is
    /// taken fresh before EVERY attempt (not once on entry), so a pause
    /// mid-prelude restarts the prelude from the position where the previous
    /// attempt stopped reading — the prelude is a pure read, so re-running it
    /// from the mark reproduces the same decoder.
    private mutating func runPreludeSection() throws -> Bool {
        let windowBits = streamHeader!.windowBits
        let largeWindow = streamHeader!.largeWindow
        do {
            sectionMark = reader.mark()
            body = try readCompressedMetaBlockPrelude(
                &reader, windowBits: windowBits, largeWindow: largeWindow)
            section = .body
            return true
        } catch is BrotliNeedMoreInputError {
            reader.rewind(to: sectionMark)
            return false
        }
    }

    /// The body section: run the resumable body loop. The body decoder's
    /// stored state resumes the loop; a pause inside the body does NOT
    /// restart the section (the body decoder is kept).
    private mutating func runBodySection() throws -> Bool {
        guard var body else {
            // No body (should not happen): fall back to the prelude.
            section = .prelude
            return true
        }
        let uncompressedLength = header!.uncompressedLength
        do {
            // The body appends to `bodyOutput`; the driver moves it to
            // `pendingOutput` (yielding it to the caller). The body is
            // resumable: a pause keeps the body decoder's stored state, so
            // the next call resumes the loop where it stopped. The bytes the
            // body produced before the pause stay in `bodyOutput` — but the
            // body decoder writes to the array it is given, so a paused body
            // must be given the SAME array it was given before, or its
            // partial output would be lost. The driver keeps the partial
            // output in `bodyOutputStorage` across pauses.
            if bodyOutputStorage == nil {
                bodyOutputStorage = [UInt8]()
                bodyOutputStorage!.reserveCapacity(uncompressedLength)
            }
            try body.decode(&reader, ring: &ring!, distRing: &distRing,
                            maxDistance: &maxDistance,
                            uncompressedLength: uncompressedLength,
                            output: &bodyOutputStorage!, checkLimits: checkLimits)
            // The body completed: yield its output and move on.
            pendingOutput.append(contentsOf: bodyOutputStorage!)
            bodyOutputStorage = nil
            self.body = nil
            // The meta-block was the LAST one (ISLAST): the stream ends here.
            // The reference does NOT align after a compressed meta-block — the
            // stream-end alignment happens once, at the end (the reference's
            // BrotliJumpToByteBoundary at METABLOCK_DONE for the last
            // meta-block). The one-shot decoder aligns once after the loop;
            // the driver does the same here.
            if header!.isLast {
                try reader.alignToByteBoundary()
                streamFinished = true
                section = .done
                header = nil
                return true
            }
            section = .metaBlockHeader
            header = nil
            return true
        } catch is BrotliNeedMoreInputError {
            // The body's stored state resumes the loop; keep the body and
            // its partial output for the next call.
            self.body = body
            return false
        }
    }

    /// The uncompressed meta-block section: read the bytes and write them to
    /// the ring and the output. The read is bounded by the input available,
    /// and the bytes read are written to the output and the ring BEFORE the
    /// section can pause, so a pause restarts only the unread tail (the mark
    /// is taken right before the read, after the leading align).
    private mutating func runUncompressedSection() throws -> Bool {
        let length = header!.uncompressedLength
        do {
            // The leading align (once per meta-block).
            if !uncompressedAligned {
                try reader.alignToByteBoundary()
                uncompressedAligned = true
            }
            // Read as many bytes as the input allows (bounded, so the read
            // never pauses mid-byte): the section's mark is taken right
            // before the read, so a pause restarts the unread tail only.
            let available = reader.remainingBits / 8
            let want = min(length - uncompressedRead, available)
            sectionMark = reader.mark()
            let bytes = try reader.readBytes(want)
            uncompressedRead += bytes.count
            // The decompression-bomb guard: check the limits before the
            // output grows (docs/decisions/0001-decoder-limits.md).
            try checkLimits(pendingOutput.count + bytes.count)
            pendingOutput.append(contentsOf: bytes)
            for byte in bytes {
                ring!.write(byte)
            }
            if uncompressedRead < length {
                throw BrotliNeedMoreInputError()
            }
            section = .metaBlockHeader
            header = nil
            return true
        } catch is BrotliNeedMoreInputError {
            reader.rewind(to: sectionMark)
            return false
        }
    }

    /// The metadata meta-block section: skip the metadata bytes (byte-aligned
    /// at the start and the end). The skip is bounded by the input available
    /// and the bytes skipped are counted BEFORE the section can pause, so a
    /// pause restarts only the unread tail (the mark is taken right before
    /// the read, after the leading align).
    private mutating func runMetadataSection() throws -> Bool {
        let length = header!.metadataLength
        do {
            // The leading align (once per meta-block).
            if !metadataAligned {
                try reader.alignToByteBoundary()
                metadataAligned = true
            }
            let available = reader.remainingBits / 8
            let want = min(length - metadataSkipped, available)
            sectionMark = reader.mark()
            if want > 0 {
                let skip = try reader.readBytes(want)
                metadataSkipped += skip.count
            }
            if metadataSkipped < length {
                throw BrotliNeedMoreInputError()
            }
            // The metadata ends at a byte boundary.
            try reader.alignToByteBoundary()
            section = .metaBlockHeader
            header = nil
            return true
        } catch is BrotliNeedMoreInputError {
            reader.rewind(to: sectionMark)
            return false
        }
    }

    // MARK: Output.

    /// Drain the pending output (the bytes produced since the last drain).
    public mutating func drainOutput() -> [UInt8] {
        let out = pendingOutput
        pendingOutput = []
        return out
    }

    /// Whether the stream has finished (the last meta-block parsed).
    public var isFinished: Bool { streamFinished }
}