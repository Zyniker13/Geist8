/// The static dictionary word lookup and the transforms (RFC 7932 Appendix A):
/// given a distance and a copy length, find the dictionary word and apply its
/// transform (the reference's `BrotliTransformDictionaryWord`, `ToUpperCase`,
/// and `Shift`).
///
/// A malformed stream is an error with the byte offset and the rule it
/// breaks, never a crash or a hang (ROADMAP.md).

/// The transform types (the reference's `BrotliWordTransformType`).
public enum BrotliWordTransformType: Int {
    case identity = 0
    case omitLast1 = 1
    case omitLast2 = 2
    case omitLast3 = 3
    case omitLast4 = 4
    case omitLast5 = 5
    case omitLast6 = 6
    case omitLast7 = 7
    case omitLast8 = 8
    case omitLast9 = 9
    case uppercaseFirst = 10
    case uppercaseAll = 11
    case omitFirst1 = 12
    case omitFirst2 = 13
    case omitFirst3 = 14
    case omitFirst4 = 15
    case omitFirst5 = 16
    case omitFirst6 = 17
    case omitFirst7 = 18
    case omitFirst8 = 19
    case omitFirst9 = 20
    case shiftFirst = 21
    case shiftAll = 22
}

/// Look up a dictionary word by distance and length, and return the word and
/// the transform index. The distance is the backward distance (larger than the
/// max LZ77 distance); the length is the copy length. Returns nil if the
/// distance or length is out of range.
///
/// The address is `distance - maxDistance - 1` (the compound dictionary size
/// is zero for the built-in dictionary). The word index is `address & mask`
/// and the transform index is `address >> shift`, where `mask` and `shift`
/// come from `sizeBitsByLength[length]`.
public func dictionaryWord(
    distance: Int, maxDistance: Int, length: Int
) -> (word: [UInt8], transformIdx: Int)? {
    guard length >= brotliMinDictionaryWordLength,
          length <= brotliMaxDictionaryWordLength else { return nil }
    let shift = Int(brotliDictionary.sizeBitsByLength[length])
    guard shift > 0 else { return nil }
    let address = distance - maxDistance - 1
    guard address >= 0 else { return nil }
    let mask = (1 << shift) - 1
    let wordIdx = address & mask
    let transformIdx = address >> shift
    // The reference distinguishes a transform index past the table
    // (FORMAT_TRANSFORM, decode.c:2289) from an invalid word (FORMAT_
    // DICTIONARY, decode.c:2256). Report the transform index so the caller
    // can throw the right error.
    guard transformIdx < brotliTransforms.numTransforms else {
        return (word: [], transformIdx: transformIdx)
    }
    let offset = Int(brotliDictionary.offsetsByLength[length]) + wordIdx * length
    guard offset + length <= brotliDictionary.dataSize else { return nil }
    let word = Array(brotliDictionary.data[offset ..< offset + length])
    return (word, transformIdx)
}

/// Apply the transform at `transformIdx` to `word` and return the result
/// (the reference's `BrotliTransformDictionaryWord`). The transform is a
/// (prefix_id, type, suffix_id) triplet: the prefix and suffix stringlets
/// wrap the word, and the type transforms the word itself.
public func transformDictionaryWord(
    _ word: [UInt8], transformIdx: Int
) -> [UInt8] {
    let transforms = brotliTransforms
    guard transformIdx >= 0, transformIdx < transforms.numTransforms else {
        return word
    }
    let prefixId = Int(transforms.transforms[transformIdx * 3])
    let type = BrotliWordTransformType(
        rawValue: Int(transforms.transforms[transformIdx * 3 + 1])) ?? .identity
    let suffixId = Int(transforms.transforms[transformIdx * 3 + 2])
    var out = [UInt8]()
    // The prefix.
    let prefixOffset = Int(transforms.prefixSuffixMap[prefixId])
    let prefixLen = Int(transforms.prefixSuffix[prefixOffset])
    out.append(contentsOf: transforms.prefixSuffix[(prefixOffset + 1) ..< (prefixOffset + 1 + prefixLen)])
    // The transformed word.
    var w = word
    var len = word.count
    switch type {
    case .identity:
        break
    case .omitLast1, .omitLast2, .omitLast3, .omitLast4, .omitLast5,
         .omitLast6, .omitLast7, .omitLast8, .omitLast9:
        len -= type.rawValue
        w = Array(word[0 ..< max(0, len)])
    case .omitFirst1, .omitFirst2, .omitFirst3, .omitFirst4, .omitFirst5,
         .omitFirst6, .omitFirst7, .omitFirst8, .omitFirst9:
        let skip = type.rawValue - (BrotliWordTransformType.omitFirst1.rawValue - 1)
        if skip < word.count {
            w = Array(word[skip...])
            len = w.count
        } else {
            w = []
            len = 0
        }
    case .uppercaseFirst:
        if !w.isEmpty {
            let step = toUpperCase(&w, 0)
            _ = step
        }
    case .uppercaseAll:
        var i = 0
        while i < w.count {
            i += toUpperCase(&w, i)
        }
    case .shiftFirst:
        if !w.isEmpty {
            _ = shift(&w, 0, w.count, transformIdx)
        }
    case .shiftAll:
        var i = 0
        while i < w.count {
            i += shift(&w, i, w.count, transformIdx)
        }
    }
    out.append(contentsOf: w)
    // The suffix.
    let suffixOffset = Int(transforms.prefixSuffixMap[suffixId])
    let suffixLen = Int(transforms.prefixSuffix[suffixOffset])
    out.append(contentsOf: transforms.prefixSuffix[(suffixOffset + 1) ..< (suffixOffset + 1 + suffixLen)])
    return out
}

/// Uppercase the byte at `index` (the reference's `ToUpperCase`). Returns the
/// number of bytes consumed (1, 2, or 3 for a UTF-8 character).
func toUpperCase(_ word: inout [UInt8], _ index: Int) -> Int {
    guard index < word.count else { return 1 }
    let b = word[index]
    if b < 0xC0 {
        if b >= UInt8(ascii: "a") && b <= UInt8(ascii: "z") {
            word[index] = b ^ 32
        }
        return 1
    }
    if b < 0xE0 {
        if index + 1 < word.count {
            word[index + 1] ^= 32
        }
        return 2
    }
    // An arbitrary transform for three-byte characters.
    if index + 2 < word.count {
        word[index + 2] ^= 5
    }
    return 3
}

/// Shift the UTF-8 character at `index` by `parameter` (the reference's
/// `Shift`). Returns the number of bytes consumed.
func shift(_ word: inout [UInt8], _ index: Int, _ wordLen: Int, _ transformIdx: Int) -> Int {
    guard index < word.count else { return 1 }
    // The parameter is read from the transforms' params (the built-in
    // dictionary has no params, so the parameter is 0).
    let parameter: UInt16 = 0
    // Limited sign extension: scalar < (1 << 24).
    var scalar: UInt32 = (UInt32(parameter) & 0x7FFF) + (0x1000000 - (UInt32(parameter) & 0x8000))
    let b = word[index]
    if b < 0x80 {
        // 1-byte rune / 0sssssss / 7 bit scalar (ASCII).
        scalar += UInt32(b)
        word[index] = UInt8(scalar & 0x7F)
        return 1
    } else if b < 0xC0 {
        // Continuation / 10AAAAAA.
        return 1
    } else if b < 0xE0 {
        // 2-byte rune / 110sssss AAssssss / 11 bit scalar.
        if wordLen < 2 { return 1 }
        scalar += UInt32((UInt32(word[index + 1]) & 0x3F) | ((UInt32(b) & 0x1F) << 6))
        word[index] = UInt8(0xC0 | ((scalar >> 6) & 0x1F))
        word[index + 1] = UInt8((UInt32(word[index + 1]) & 0xC0) | (scalar & 0x3F))
        return 2
    } else if b < 0xF0 {
        // 3-byte rune / 1110ssss AAssssss BBssssss / 16 bit scalar.
        if wordLen < 3 { return wordLen }
        scalar += UInt32((UInt32(word[index + 2]) & 0x3F) | ((UInt32(word[index + 1]) & 0x3F) << 6) | ((UInt32(b) & 0x0F) << 12))
        word[index] = UInt8(0xE0 | ((scalar >> 12) & 0x0F))
        word[index + 1] = UInt8(0xC0 | ((scalar >> 6) & 0x3F))
        word[index + 2] = UInt8((UInt32(word[index + 2]) & 0xC0) | (scalar & 0x3F))
        return 3
    } else if b < 0xF8 {
        // 4-byte rune / 11110sss AAssssss BBssssss CCssssss / 21 bit scalar.
        if wordLen < 4 { return wordLen }
        scalar += UInt32((UInt32(word[index + 3]) & 0x3F) | ((UInt32(word[index + 2]) & 0x3F) << 6) | ((UInt32(word[index + 1]) & 0x3F) << 12) | ((UInt32(b) & 0x07) << 18))
        word[index] = UInt8(0xF0 | ((scalar >> 18) & 0x07))
        word[index + 1] = UInt8(0xC0 | ((scalar >> 12) & 0x3F))
        word[index + 2] = UInt8(0xC0 | ((scalar >> 6) & 0x3F))
        word[index + 3] = UInt8((UInt32(word[index + 3]) & 0xC0) | (scalar & 0x3F))
        return 4
    }
    return 1
}