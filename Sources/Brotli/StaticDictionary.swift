/// The static dictionary and its transforms (RFC 7932 Appendix A): the
/// reference's `kBrotliDictionary` (the word lists by length) and
/// `kBrotliTransforms` (the prefix/suffix table and the transform list),
/// ported to Swift. The dictionary data is in `DictionaryData.swift` and the
/// transform data in `TransformsData.swift` (both decoded at first use).
///
/// A malformed stream is an error with the byte offset and the rule it
/// breaks, never a crash or a hang (ROADMAP.md).

/// The static dictionary: the word lists by length (RFC 7932 Appendix A).
public struct BrotliDictionary {
    /// The number of bits to encode the index of a dictionary word in a
    /// bucket, by word length (0 = no words of that length).
    public let sizeBitsByLength: [UInt8]
    /// The offset of the first word of each length.
    public let offsetsByLength: [UInt32]
    /// The total size of the data.
    public let dataSize: Int
    /// The data.
    public let data: [UInt8]

    public init(sizeBitsByLength: [UInt8], offsetsByLength: [UInt32],
                dataSize: Int, data: [UInt8]) {
        self.sizeBitsByLength = sizeBitsByLength
        self.offsetsByLength = offsetsByLength
        self.dataSize = dataSize
        self.data = data
    }
}

/// The static dictionary transforms (RFC 7932 Appendix A): the
/// prefix/suffix table and the transform list.
public struct BrotliTransforms {
    /// The prefix/suffix data (the stringlets, null-terminated).
    public let prefixSuffix: [UInt8]
    /// The map from transform index to the offset of its prefix/suffix
    /// stringlet in `prefixSuffix`.
    public let prefixSuffixMap: [UInt16]
    /// The number of transforms.
    public let numTransforms: Int
    /// The transforms: each is a (prefix_id, transform_type, suffix_id)
    /// triplet.
    public let transforms: [UInt8]
    /// The cutoff transforms: for each transform type that is an
    /// "omit last N" with an empty prefix and suffix, the index of the
    /// transform; -1 if it does not exist.
    public let cutOffTransforms: [Int16]

    public init(prefixSuffix: [UInt8], prefixSuffixMap: [UInt16],
                numTransforms: Int, transforms: [UInt8],
                cutOffTransforms: [Int16]) {
        self.prefixSuffix = prefixSuffix
        self.prefixSuffixMap = prefixSuffixMap
        self.numTransforms = numTransforms
        self.transforms = transforms
        self.cutOffTransforms = cutOffTransforms
    }
}

/// The static dictionary (the word lists by length).
public let brotliDictionary: BrotliDictionary = BrotliDictionary(
    sizeBitsByLength: [
        0, 0, 0, 0, 10, 10, 11, 11, 10, 10, 10, 10, 10, 9, 9, 8,
        7, 7, 8, 7, 7, 6, 6, 5, 5, 0, 0, 0, 0, 0, 0, 0,
    ],
    offsetsByLength: [
        0, 0, 0, 0, 0, 4096, 9216, 21504, 35840, 44032, 53248, 63488,
        74752, 87040, 93696, 100864, 104704, 106752, 108928, 113536,
        115968, 118528, 119872, 121280, 122016, 122784, 122784, 122784,
        122784, 122784, 122784, 122784,
    ],
    dataSize: 122784,
    data: BrotliDictionaryData.data)

/// The static dictionary transforms.
public let brotliTransforms: BrotliTransforms = BrotliTransforms(
    prefixSuffix: BrotliTransformsData.prefixSuffix,
    prefixSuffixMap: BrotliTransformsData.prefixSuffixMap,
    numTransforms: 121,
    transforms: BrotliTransformsData.transforms,
    cutOffTransforms: [0, 12, 27, 23, 42, 63, 56, 48, 59, 64])