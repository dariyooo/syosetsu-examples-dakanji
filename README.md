# syosetsu-examples-dakanji

Example sentences from Syosetu web novels for DaKanji, one pack per word frequency band.

Each pack covers the words of one band of [Jiten](https://jiten.moe) ranks (DaKanji's default frequency dictionary)
with about 10 sentences per word. Install the bands you need: someone learning the 5,000 most common words takes
the first five packs.

| Pack | Words |
|---|---|
| `syosetsu-examples-dakanji-00001-01000` … `-09001-10000` | Jiten ranks 1–10,000, 1,000 words per pack |
| `syosetsu-examples-dakanji-10001-20000` | ranks 10,001–20,000 |
| `syosetsu-examples-dakanji-20001-50000` | ranks 20,001–50,000 |
| `syosetsu-examples-dakanji-50001-plus` | ranks above 50,000 and words without a rank |

The packs are in the `dakanji-examples` format and only work in DaKanji.

## Sources

* **Sentences**: novels on [Shōsetsuka ni Narō](https://syosetu.com), from a corpus that is not public
  (the `syosetu_jpn` dataset of the private ml-datasets repo).
* **Words and quality**: DaLang's language processing finds the words of every sentence (term + reading, the same
  matcher as DaKanji's lookup) and scores how natural it reads (n-gram model, 1–100).
* **Bands**: Jiten's word ranks, from [japanese-jiten-frequency-yomitan](https://github.com/dariyooo/japanese-jiten-frequency-yomitan),
  locked in `sources.lock.json`.

### How sentences are chosen

1. Only sentences of works that are online and not on the takedown list, 6–120 characters long, with at most 10% of
   unrecognized tokens, without duplicates.
2. Best first by quality, a sentence is taken while one of the band's words has fewer than 10 examples.
3. Spread over works: a word takes at most ceil(10 / works it occurs in) sentences from one work, so a rare word
   still gets its examples from its few works, while a common one comes from many works.

The packs hold a small share of each work's sentences and no work in full.

### Source of every sentence

Every sentence carries two tags (hidden from the tag menu, shown on the sentence):

* the work: its title cut to 8 characters, tapping it shows the full title, the author and the link to the novel
* the author: the pen name cut to 5 characters, tapping it shows the full name and the link to the profile

### Takedowns

Authors who do not want sentences of their work in the packs: open an issue in this repository with the work's
ncode (e.g. `n1234ab`). It is added to [`takedowns.txt`](takedowns.txt) and left out of every future pack.
Works that are deleted from Syosetu are left out of future packs as well.

## Installation

Make sure [uv](https://github.com/astral-sh/uv) is installed on your system and run

``` bash
uv sync
```

## Usage

``` bash
uv run build.py --corpus <syosetu_jpn corpus> --words <extractor output>.jsonl
```

The input format is described in [`syosetsu_examples/corpus.py`](syosetsu_examples/corpus.py). This creates one pack
per band in `out/` (`.zip`, `.index.json`, `.manifest.json`); the uncompressed packs are kept in `tmp/`.

## Development

``` bash
uv run ruff check .          # lint
uv run ruff format .         # format
uv run pyright               # type check
uv run pytest                # tests
```

The tests build packs from a small made-up corpus. The repo follows the
[DaLang dictionary repo standard](https://github.com/dariyooo/dalang-dict-authoring/blob/main/docs/repo-standard.md),
update the shared setup with `uvx copier update --trust`.

## Release

This repo holds the build code only. The packs are built and released from ml-datasets, which has the corpus: its
workflow checks out this repo, runs the build and publishes the packs as a release here.
Installed packs pick up new releases through "Check for updates".

## License

The sentences are copyrighted by their authors and quoted with their source. Jiten's ranks are CC BY-SA 4.0.
