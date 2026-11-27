"""The source of every sentence as two tags with hidden categories (shown on the sentence, not in the tag menu).

`.source` names the work, `.author` its author. Their names are short (title and pen name cut to a few characters),
their notes hold the full title, author and links.
"""

from dataclasses import dataclass

from syosetsu_examples.corpus import Work

SOURCE_CATEGORY = ".source"
AUTHOR_CATEGORY = ".author"
TITLE_LENGTH = 8
AUTHOR_LENGTH = 5
ELLIPSIS = "…"


def shorten(text: str, length: int) -> str:
    """`text` cut to `length` characters (code points) plus an ellipsis."""
    text = text.strip()
    return text if len(text) <= length else text[:length] + ELLIPSIS


def work_url(ncode: str) -> str:
    return f"https://ncode.syosetu.com/{ncode}/"


def author_url(user_id: str) -> str:
    return f"https://mypage.syosetu.com/{user_id}/"


@dataclass(frozen=True)
class PackTags:
    """The tag names of a pack's works and authors and its tag bank."""

    source: dict[str, str]  # ncode -> tag name
    author: dict[str, str]  # user id -> tag name
    bank: list[list]


def _unique_names(keys_and_names: list[tuple[str, str]]) -> dict[str, str]:
    """Gives every key its name, a repeated name gets the suffix (2), (3), ... in key order."""
    names: dict[str, str] = {}
    used: dict[str, int] = {}
    for key, name in sorted(keys_and_names):
        count = used.get(name, 0) + 1
        used[name] = count
        names[key] = name if count == 1 else f"{name}({count})"
    return names


def pack_tags(works: list[Work]) -> PackTags:
    """The source and author tags of the works whose sentences are in a pack."""
    by_ncode = {work.ncode: work for work in works}
    source = _unique_names([(work.ncode, shorten(work.title, TITLE_LENGTH)) for work in by_ncode.values()])
    authors = {work.user_id: work.author for work in by_ncode.values()}
    author = _unique_names([(user_id, shorten(name, AUTHOR_LENGTH)) for user_id, name in authors.items()])

    bank: list[list] = []
    for ncode in sorted(source):
        work = by_ncode[ncode]
        bank.append([source[ncode], SOURCE_CATEGORY, 0, f"{work.title} / {work.author} / {work_url(ncode)}", 0])
    for user_id in sorted(author):
        bank.append([author[user_id], AUTHOR_CATEGORY, 0, f"{authors[user_id]} / {author_url(user_id)}", 0])
    return PackTags(source=source, author=author, bank=bank)
