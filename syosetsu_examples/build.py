"""Builds one example pack per frequency band from the Syosetu corpus (see `corpus` for the input).

    uv run build.py --corpus <ml-datasets syosetu_jpn dir> --words <extractor output.jsonl>

The corpus is not in this repo: the release workflow of ml-datasets runs this build and publishes the packs here.
"""

import argparse
import json
import re
import zipfile
from pathlib import Path

from dalang_dict import GitHubReleaseAsset, build_index, fetch, package_dictionary, used_sources

from syosetsu_examples.corpus import Sentence, Word, Work, read_sentences, read_works
from syosetsu_examples.select import BANDS, Band, band_words, select, usable_sentences
from syosetsu_examples.tags import pack_tags

GITHUB_REPO = "dariyooo/syosetsu-examples-dakanji"
ASSET = "syosetsu-examples-dakanji"
TAKEDOWNS_FILE = Path("takedowns.txt")
BANK_FILE = re.compile(r"^term_meta_bank_\d+\.json$")

# Locked to a release in sources.lock.json: the bands follow DaKanji's default frequency dictionary
JITEN_TERMS = GitHubReleaseAsset(
    "jiten-terms.zip",
    repo="dariyooo/japanese-jiten-frequency-yomitan",
    asset="japanese-jiten-frequency-yomitan-terms.zip",
    used_for="Jiten word ranks, which frequency band a word belongs to",
)

INDEX_FIELDS = {
    "sourceLanguage": "ja",
    "author": "The authors of the novels on Shōsetsuka ni Narō (see each sentence's source tags)",
    "url": f"https://github.com/{GITHUB_REPO}",
    "attribution": "Sentences from novels on Shōsetsuka ni Narō (https://syosetu.com), copyright by their authors. "
    "Every sentence names its work and author in its tags. Takedown requests: see the url.",
}


def read_takedowns(path: Path = TAKEDOWNS_FILE) -> set[str]:
    """The ncodes in the takedown list, one per line, `#` starts a comment."""
    if not path.exists():
        return set()
    return {line.split("#")[0].strip() for line in path.read_text(encoding="utf-8").splitlines()} - {""}


def jiten_ranks(archive: Path) -> dict[Word, int]:
    """The best Jiten rank of every (term, reading), a kana entry without reading is its own reading."""
    ranks: dict[Word, int] = {}
    with zipfile.ZipFile(archive) as zipf:
        for name in zipf.namelist():
            if not BANK_FILE.match(name):
                continue
            for term, _, data in json.loads(zipf.read(name)):
                frequency = data.get("frequency", data)
                word = (term, data.get("reading", term))
                ranks[word] = min(ranks.get(word, frequency["value"]), frequency["value"])
    return ranks


def build_pack_index(band: Band) -> dict:
    return build_index(
        f"Syosetu Examples ({band.label})",
        GITHUB_REPO,
        f"{ASSET}-{band.name}",
        description=f"Example sentences from Syosetu web novels for the words of Jiten rank {band.label}, "
        "about 10 per word, spread over as many works as possible.",
        **INDEX_FIELDS,
    )


def pack_entries(sentences: list[Sentence], works: dict[str, Work]) -> tuple[list[dict], list[list]]:
    """The example bank and tag bank of one pack."""
    tags = pack_tags([works[ncode] for ncode in {s.ncode for s in sentences}])
    entries = [
        {
            "sentence": sentence.text,
            "quality": sentence.quality,
            "tags": [tags.source[sentence.ncode], tags.author[works[sentence.ncode].user_id]],
        }
        for sentence in sentences
    ]
    return entries, tags.bank


def build_packs(
    sentences: list[Sentence],
    works: dict[str, Work],
    ranks: dict[Word, int],
    bands: list[Band] = BANDS,
    **package_kwargs,
) -> dict[str, int]:
    """Packages one pack per band that has sentences, returns the sentence count per pack."""
    all_words = {word for sentence in sentences for word in sentence.words}
    sources = {k: v for k, v in used_sources().items() if k == JITEN_TERMS.name}
    counts = {}
    for band in bands:
        selected = select(sentences, band_words(ranks, all_words, band))
        if not selected:
            continue
        entries, tag_bank = pack_entries(selected, works)
        name = f"{ASSET}-{band.name}"
        package_dictionary(
            name,
            build_pack_index(band),
            {"example_bank": entries, "tag_bank": tag_bank},
            sources=sources,
            format="dakanji-examples",
            **package_kwargs,
        )
        counts[name] = len(selected)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--corpus", type=Path, required=True, help="the syosetu_jpn corpus of ml-datasets")
    parser.add_argument("--words", type=Path, required=True, help="the extractor's words of the corpus' sentences")
    args = parser.parse_args()

    works = read_works(args.corpus)
    sentences = usable_sentences(read_sentences(args.corpus, args.words), works, read_takedowns())
    counts = build_packs(sentences, works, jiten_ranks(fetch(JITEN_TERMS)))
    print(f"Built {len(counts)} packs: {counts}")
