"""The build's input: the Syosetu corpus of ml-datasets and the words the extractor found in its sentences.

Corpus directory: the split folder of ml-datasets' syosetu_jpn (``datasets/language_modeling/syosetu_jpn/all``)

    works.parquet             one row per work: ncode, title, author, user_id, removed_on (null while online), ...
    sentences-00000.parquet … one row per sentence: sentence, ncode, chapter, line

Words file (JSON Lines, written by DaLang's extractor), one line per sentence:

    {"ncode": "n1234ab", "chapter": 3, "line": 12, "quality": 73.5, "unknown_share": 0.02,
     "words": [{"term": "食べる", "reading": "たべる", "name": false}, ...]}

`quality` is the n-gram score scaled to 1-100 (the example bank's `quality`), `unknown_share` the share of tokens
that matched no dictionary entry, `words` every (term, reading) of the sentence once, `name` marks proper nouns.
A sentence without a line in the words file is not used.
"""

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pyarrow.parquet as pq


@dataclass(frozen=True)
class Work:
    ncode: str
    title: str
    author: str
    user_id: str
    removed: bool


# (term, reading), the key of a word everywhere in DaLang
Word = tuple[str, str]


@dataclass(frozen=True)
class Sentence:
    ncode: str
    chapter: int
    line: int
    text: str
    quality: float
    unknown_share: float
    # The words to cover, names left out
    words: frozenset[Word]


def read_works(corpus_dir: Path) -> dict[str, Work]:
    table = pq.read_table(corpus_dir / "works.parquet", columns=["ncode", "title", "author", "user_id", "removed_on"])
    return {
        row["ncode"]: Work(
            ncode=row["ncode"],
            title=row["title"] or "",
            author=row["author"] or "",
            user_id=str(row["user_id"] or ""),
            removed=row["removed_on"] is not None,
        )
        for row in table.to_pylist()
    }


SHARD_NAME = re.compile(r"^sentences-\d{5}\.parquet$")


def _sentence_texts(corpus_dir: Path) -> Iterator[tuple[tuple[str, int, int], str]]:
    for shard in sorted(path for path in corpus_dir.iterdir() if SHARD_NAME.match(path.name)):
        table = pq.read_table(shard, columns=["sentence", "ncode", "chapter", "line"])
        for row in table.to_pylist():
            yield (row["ncode"], row["chapter"], row["line"]), row["sentence"]


def read_sentences(corpus_dir: Path, words_file: Path) -> list[Sentence]:
    """The sentences that have words from the extractor, in corpus order."""
    analyses = {}
    with words_file.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                record = json.loads(line)
                analyses[(record["ncode"], record["chapter"], record["line"])] = record
    sentences = []
    for key, text in _sentence_texts(corpus_dir):
        record = analyses.get(key)
        if record is None:
            continue
        words = frozenset((w["term"], w["reading"]) for w in record["words"] if not w.get("name"))
        sentences.append(
            Sentence(
                ncode=key[0],
                chapter=key[1],
                line=key[2],
                text=text,
                quality=float(record["quality"]),
                unknown_share=float(record["unknown_share"]),
                words=words,
            )
        )
    return sentences
