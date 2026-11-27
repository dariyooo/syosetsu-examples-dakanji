from syosetsu_examples.corpus import Sentence, Work
from syosetsu_examples.select import Band, band_words, select, usable_sentences

EAT = ("食べる", "たべる")
CAT = ("猫", "ねこ")


def _sentence(ncode: str, line: int, quality: float, *words, text: str | None = None, unknown: float = 0.0):
    return Sentence(ncode, 1, line, text or f"{ncode}の{line}番目の文です。", quality, unknown, frozenset(words))


def _work(ncode: str, removed: bool = False) -> Work:
    return Work(ncode, "題名", "作者", ncode, removed)


def test_a_rare_word_takes_all_its_examples_from_its_few_works():
    sentences = [_sentence(ncode, line, 100 - line, CAT) for ncode in ("n1", "n2") for line in range(8)]
    selected = select(sentences, {CAT}, per_word=10)
    assert len(selected) == 10
    assert {s.ncode for s in selected} == {"n1", "n2"}
    assert sum(s.ncode == "n1" for s in selected) == 5  # ceil(10 / 2) per work


def test_a_common_word_is_spread_over_many_works():
    sentences = [_sentence(f"n{work}", line, 100 - line, EAT) for work in range(20) for line in range(5)]
    selected = select(sentences, {EAT}, per_word=10)
    assert len(selected) == 10
    assert len({s.ncode for s in selected}) == 10  # ceil(10 / 20) = 1 per work


def test_takes_the_best_sentences_and_stops_once_every_word_is_covered():
    sentences = sorted(
        [_sentence("n1", 1, 50, EAT), _sentence("n2", 1, 90, EAT, CAT), _sentence("n3", 1, 70, CAT)],
        key=lambda s: -s.quality,
    )
    selected = select(sentences, {EAT, CAT}, per_word=1)
    assert [s.ncode for s in selected] == ["n2"]


def test_ignores_words_of_other_bands():
    selected = select([_sentence("n1", 1, 90, EAT)], {CAT}, per_word=10)
    assert selected == []


def test_usable_sentences_filter_and_sort_best_first():
    works = {"n1": _work("n1"), "n2": _work("n2"), "gone": _work("gone", removed=True), "down": _work("down")}
    sentences = [
        _sentence("n1", 1, 40, EAT),
        _sentence("n2", 1, 80, EAT),
        _sentence("n2", 2, 70, EAT, text="n1の1番目の文です。"),  # same text as the first
        _sentence("gone", 1, 99, EAT),
        _sentence("down", 1, 99, EAT),
        _sentence("n1", 2, 99, EAT, text="短い"),
        _sentence("n1", 3, 99, EAT, unknown=0.5),
    ]
    usable = usable_sentences(sentences, works, takedowns={"down"})
    assert [(s.ncode, s.line) for s in usable] == [("n2", 1), ("n1", 1)]


def test_bands_hold_their_ranks_and_the_last_one_unranked_words():
    ranks = {EAT: 10, CAT: 1500}
    words = {EAT, CAT, ("珍語", "ちんご")}
    assert band_words(ranks, words, Band(1, 1000)) == {EAT}
    assert band_words(ranks, words, Band(1001, 2000)) == {CAT}
    assert band_words(ranks, words, Band(50_001, None)) == {("珍語", "ちんご")}
