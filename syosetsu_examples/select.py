"""Which sentences go into which pack.

Every pack covers one frequency band of words (by Jiten rank). Per band, sentences are taken best first while one
of their band words has fewer than `per_word` examples; a word takes at most ceil(per_word / works it occurs in)
sentences from one work, so a rare word still gets its examples from its few works and a common one is spread over
many works.
"""

import math
import unicodedata
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from syosetsu_examples.corpus import Sentence, Word, Work

EXAMPLES_PER_WORD = 10
MAX_UNKNOWN_SHARE = 0.1
MIN_LENGTH = 6
MAX_LENGTH = 120


@dataclass(frozen=True)
class Band:
    """Jiten ranks `first` to `last` (inclusive), `last` None for every rank after `first` and unranked words."""

    first: int
    last: int | None

    @property
    def name(self) -> str:
        return f"{self.first:05d}-{self.last:05d}" if self.last else f"{self.first:05d}-plus"

    @property
    def label(self) -> str:
        return f"{self.first:,}–{self.last:,}" if self.last else f"{self.first:,}+"

    def contains(self, rank: int | None) -> bool:
        if rank is None:
            return self.last is None
        return self.first <= rank and (self.last is None or rank <= self.last)


# 1,000 words per band up to rank 10,000, wider bands for the long tail
BANDS = [Band(first, first + 999) for first in range(1, 10_000, 1_000)] + [
    Band(10_001, 20_000),
    Band(20_001, 50_000),
    Band(50_001, None),
]


def _normalized(text: str) -> str:
    return "".join(unicodedata.normalize("NFKC", text).split())


def usable_sentences(sentences: Iterable[Sentence], works: dict[str, Work], takedowns: set[str]) -> list[Sentence]:
    """Sentences of online works not taken down, of a readable length, mostly known words, without duplicates.

    Sorted best first (quality, then corpus order).
    """
    seen = set()
    usable = []
    for sentence in sentences:
        work = works.get(sentence.ncode)
        if work is None or work.removed or sentence.ncode in takedowns:
            continue
        if not MIN_LENGTH <= len(sentence.text.strip()) <= MAX_LENGTH or sentence.unknown_share > MAX_UNKNOWN_SHARE:
            continue
        key = _normalized(sentence.text)
        if key in seen:
            continue
        seen.add(key)
        usable.append(sentence)
    # sorted() is stable, sentences of the same quality keep their corpus order
    return sorted(usable, key=lambda s: -s.quality)


def select(sentences: list[Sentence], band_words: set[Word], per_word: int = EXAMPLES_PER_WORD) -> list[Sentence]:
    """The sentences of one band's pack; `sentences` best first (see `usable_sentences`)."""
    works_of: dict[Word, set[str]] = defaultdict(set)
    for sentence in sentences:
        for word in sentence.words & band_words:
            works_of[word].add(sentence.ncode)
    cap = {word: math.ceil(per_word / len(ncodes)) for word, ncodes in works_of.items()}

    need = {word: per_word for word in works_of}
    from_work: dict[tuple[Word, str], int] = defaultdict(int)
    selected = []
    for sentence in sentences:
        useful = [
            word
            for word in sentence.words & band_words
            if need[word] > 0 and from_work[word, sentence.ncode] < cap[word]
        ]
        if not useful:
            continue
        selected.append(sentence)
        for word in useful:
            need[word] -= 1
            from_work[word, sentence.ncode] += 1
    return selected


def band_words(ranks: dict[Word, int], words: Iterable[Word], band: Band) -> set[Word]:
    """The corpus words in `band`, a word without Jiten rank belongs to the last band."""
    return {word for word in words if band.contains(ranks.get(word))}
