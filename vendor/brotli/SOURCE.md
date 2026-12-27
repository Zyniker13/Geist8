# Vendored google/brotli

The reference implementation and test corpus, vendored as test tooling only.
They are **never** part of a product: `swift-brotli` is a pure-Swift library
with no C code and no dependencies outside the standard library and Foundation
(see `ROADMAP.md`). The C sources here exist so that `scripts/build-reference.sh`
can build the `brotli` command-line tool to check our decoder and encoder
against, and so that the reference test corpus can serve as an oracle.

## What is vendored

- `c/` — the full `c/` tree of google/brotli at tag `v1.2.1` (the C reference
  implementation: decoder, encoder, command-line tool, and the static
  dictionary in `c/common/dictionary_inc.h`).
- `tests/testdata/` — the reference test corpus, downloaded separately with
  the project's own `scripts/download_testdata.sh` (the corpus is not in the
  source archive; it ships as a release asset). The 12 MB `bb.binast` (a
  WebAssembly binary with no `.compressed` pair, so not part of the decode
  oracle) is excluded to keep the repository lean; `SOURCE.md` records this.
- `LICENSE` — the MIT license that covers both.

## Pin

- **Project:** google/brotli (MIT)
- **Tag:** `v1.2.1`
- **Commit:** `db24a98aed38a16de78cc05ca15cdd8dc2a0d92d`
- **Source archive:**
  `https://github.com/google/brotli/archive/db24a98aed38a16de78cc05ca15cdd8dc2a0d92d.tar.gz`
  - SHA-256: `113b9685dfc14dd2f3360d077283266eec2fbdfb0fe3e5600f11be151da0d68e`
- **Test corpus:**
  `https://github.com/google/brotli/releases/download/v1.2.1/testdata.txz`
  - SHA-256: `00a4375c03b7cf6bdb71ecb9ad6bec847f23affd52f27e75270efaf720219589`

To re-vendor at a new release: download the source archive for the tag and the
`testdata.txz` release asset, verify both SHA-256 sums, replace `c/` and
`tests/testdata/`, update this file's pin and sums, and re-run
`scripts/make-fixtures.sh` and `scripts/check.sh`.

## License

MIT, Copyright (c) 2009, 2010, 2013-2016 by the Brotli Authors. See `LICENSE`.