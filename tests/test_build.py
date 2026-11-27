import json
import zipfile

import pyarrow as pa
import pyarrow.parquet as pq

from syosetsu_examples.build import build_pack_index, build_packs, jiten_ranks, read_takedowns
from syosetsu_examples.corpus import read_sentences, read_works
from syosetsu_examples.select import BANDS, Band, usable_sentences


def test_index_has_required_fields():
    index = build_pack_index(BANDS[0])
    for field in ("title", "author", "url", "description", "attribution", "sourceLanguage"):
        assert index[field]
    assert index["title"] == "Syosetu Examples (1–1,000)"
    assert index["downloadUrl"].endswith("syosetsu-examples-dakanji-00001-01000.zip")


def _corpus(tmp_path):
    corpus = tmp_path / "corpus"
    (corpus / "sentences").mkdir(parents=True)
    works = [
        {
            "ncode": "n0001aa",
            "title": "転生したらスライムだった件",
            "author": "伏瀬",
            "user_id": "1",
            "removed_on": None,
        },
        {"ncode": "n0002bb", "title": "無職転生", "author": "理不尽な孫の手", "user_id": "2", "removed_on": None},
        {"ncode": "n0003cc", "title": "消えた作品", "author": "誰か", "user_id": "3", "removed_on": "2026-11-01"},
    ]
    pq.write_table(pa.Table.from_pylist(works), corpus / "works.parquet")
    sentences = [
        {"ncode": "n0001aa", "chapter": 1, "line": 1, "text": "猫がご飯を食べている。"},
        {"ncode": "n0002bb", "chapter": 1, "line": 1, "text": "犬も食べるのが好きだ。"},
        {"ncode": "n0003cc", "chapter": 1, "line": 1, "text": "消えた作品の文です。"},
        {"ncode": "n0002bb", "chapter": 2, "line": 4, "text": "分析されていない文。"},
    ]
    pq.write_table(pa.Table.from_pylist(sentences), corpus / "sentences" / "shard-00000.parquet")
    words = tmp_path / "words.jsonl"
    lines = [
        {
            "ncode": "n0001aa",
            "chapter": 1,
            "line": 1,
            "quality": 80,
            "unknown_share": 0,
            "words": [{"term": "猫", "reading": "ねこ"}, {"term": "食べる", "reading": "たべる"}],
        },
        {
            "ncode": "n0002bb",
            "chapter": 1,
            "line": 1,
            "quality": 60,
            "unknown_share": 0,
            "words": [
                {"term": "犬", "reading": "いぬ"},
                {"term": "食べる", "reading": "たべる"},
                {"term": "太郎", "reading": "たろう", "name": True},
            ],
        },
        {
            "ncode": "n0003cc",
            "chapter": 1,
            "line": 1,
            "quality": 90,
            "unknown_share": 0,
            "words": [{"term": "作品", "reading": "さくひん"}],
        },
    ]
    words.write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines), encoding="utf-8")
    return corpus, words


def test_reads_the_analyzed_sentences_without_names(tmp_path):
    corpus, words = _corpus(tmp_path)
    sentences = read_sentences(corpus, words)
    assert [s.text for s in sentences] == ["猫がご飯を食べている。", "犬も食べるのが好きだ。", "消えた作品の文です。"]
    assert sentences[1].words == {("犬", "いぬ"), ("食べる", "たべる")}


def test_builds_a_valid_pack_per_band_without_removed_works(tmp_path):
    corpus, words = _corpus(tmp_path)
    works = read_works(corpus)
    sentences = usable_sentences(read_sentences(corpus, words), works, set())
    ranks = {("食べる", "たべる"): 10, ("猫", "ねこ"): 1500, ("犬", "いぬ"): 1600, ("作品", "さくひん"): 20}
    bands = [Band(1, 1000), Band(1001, 2000)]

    counts = build_packs(sentences, works, ranks, bands, tmp_dir=tmp_path / "tmp", out_dir=tmp_path / "out")

    assert counts == {"syosetsu-examples-dakanji-00001-01000": 2, "syosetsu-examples-dakanji-01001-02000": 2}
    with zipfile.ZipFile(tmp_path / "out" / "syosetsu-examples-dakanji-00001-01000.zip") as zipf:
        bank = json.loads(zipf.read("example_bank_1.json"))
        tag_bank = json.loads(zipf.read("tag_bank_1.json"))
        index = json.loads(zipf.read("index.json"))
    assert [entry["sentence"] for entry in bank] == ["猫がご飯を食べている。", "犬も食べるのが好きだ。"]
    assert bank[0]["tags"] == ["転生したらスライ…", "伏瀬"]
    assert [
        "転生したらスライ…",
        ".source",
        0,
        "転生したらスライムだった件 / 伏瀬 / https://ncode.syosetu.com/n0001aa/",
        0,
    ] in tag_bank
    assert not any("消えた" in entry["sentence"] for entry in bank)
    assert index["minimumDaLangVersion"] == "4.0"


def test_jiten_ranks_take_the_best_rank_and_kana_entries_read_as_themselves(tmp_path):
    archive = tmp_path / "jiten.zip"
    entries = [
        ["猫", "freq", {"reading": "ねこ", "frequency": {"value": 1562, "displayValue": "1562"}}],
        ["猫", "freq", {"reading": "ねこ", "frequency": {"value": 18458, "displayValue": "18458㋕"}}],
        ["ねこ", "freq", {"value": 18458, "displayValue": "18458㋕"}],
    ]
    with zipfile.ZipFile(archive, "w") as zipf:
        zipf.writestr("index.json", "{}")
        zipf.writestr("term_meta_bank_1.json", json.dumps(entries, ensure_ascii=False))
    assert jiten_ranks(archive) == {("猫", "ねこ"): 1562, ("ねこ", "ねこ"): 18458}


def test_takedowns_ignore_comments_and_blank_lines(tmp_path):
    path = tmp_path / "takedowns.txt"
    path.write_text("# requests\nn0001aa  # 2026-11-27, by mail\n\nn0002bb\n", encoding="utf-8")
    assert read_takedowns(path) == {"n0001aa", "n0002bb"}
    assert read_takedowns(tmp_path / "missing.txt") == set()
