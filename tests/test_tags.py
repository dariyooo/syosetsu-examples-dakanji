from syosetsu_examples.corpus import Work
from syosetsu_examples.tags import pack_tags, shorten


def test_shorten_counts_characters():
    assert shorten("転生したらスライムだった件", 8) == "転生したらスライ…"
    assert shorten("伏瀬", 5) == "伏瀬"


def test_repeated_short_names_get_a_suffix_in_ncode_order():
    works = [
        Work("n0002", "転生したらスライムだった件 外伝", "伏瀬", "1", False),
        Work("n0001", "転生したらスライムだった件", "伏瀬", "1", False),
        Work("n0003", "別の作品", "伏瀬", "9", False),
    ]
    tags = pack_tags(works)
    assert tags.source == {"n0001": "転生したらスライ…", "n0002": "転生したらスライ…(2)", "n0003": "別の作品"}
    assert tags.author == {"1": "伏瀬", "9": "伏瀬(2)"}
    assert ["伏瀬", ".author", 0, "伏瀬 / https://mypage.syosetu.com/1/", 0] in tags.bank
