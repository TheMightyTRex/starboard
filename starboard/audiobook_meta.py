"""Clean metadata for books and audiobooks at download time (DASH-837).

Pure functions, no network and no files: the rules from the 16 December 2026 audiobook audit
(design/AUDIOBOOK-COLLECTIONS-2026-12-16.md) in one place. Series come from `series_names`, so imprints, marketing,
awards and other-language labels are ignored the same way as in the Library.
"""
import re
import unicodedata

from . import series_names

# Names that are not people. They are never used as the author or as a folder.
NOT_AUTHORS = {"top 100 sci-fi books", "star trek", "various", "various authors", "unknown", "unknown author", "audible studios",
               "full cast", "recent cutbacks", "hfy reddit stories", "bbc", "bbc radio 4"}
# One spelling for authors seen written two ways (key: folded name without full stops).
AUTHOR_SPELLINGS = {"arthur c clark": "Arthur C. Clarke", "arthur c clarke": "Arthur C. Clarke", "phil farand": "Phil Farrand",
                    "ken macleod": "Ken MacLeod", "j k rowling": "J. K. Rowling", "robert a heinlein": "Robert A. Heinlein"}
_CODES = re.compile(r"\s*\[(?:B0[0-9A-Z]{8}|\d{9,13}[0-9X]?|ISBN[^\]]*)\]", re.I)
_NOISE = re.compile(r"\s*[\(\[]\s*(?:unabridged|abridged|dramati[sz]ed|audio ?cd|audiobook|mp3|\d+ ?kbps)\s*[\)\]]|\s+-?\s*unabridged\b|\s+audio ?cd\b", re.I)
_YEAR = re.compile(r"^\s*(?:19|20)\d\d\s+-\s+")
_BOOK = re.compile(r"^(?:.*?,\s*)?(?:book|vol(?:ume)?\.?|no\.?|part)\s*(\d+(?:\.\d+)?)\s*$|^\((?:.*?\s)?(?:novel|book)\s+(\d+)\)$", re.I)
_HASH = re.compile(r"^(.*?)\s*#\s*(\d+(?:\.\d+)?)\s*$")
_MARKETING_SUB = re.compile(r"bestsell|thrilling|hilarious|from the minds|master of|for fans of|instant", re.I)


def _key(text):
    s = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[.,'’]", "", s)).strip()


def clean_title(title, author="", series="", strip_series_prefix=False):
    """The title without store codes, a repeated author or year, 'Unabridged' and similar words."""
    t = _CODES.sub("", str(title or ""))
    t = _YEAR.sub("", t)
    t = _NOISE.sub("", t)
    for name in split_author(author) + [author]:
        if name:
            t = re.sub(r"\s+-\s+" + re.escape(name) + r"(\s+-\s+(?:19|20)\d\d)?\s*$", "", t, flags=re.I)
    if strip_series_prefix and series:
        t = re.sub(r"^" + re.escape(series) + r"\s*:\s+(?=\S)", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip(" -")


def clean_subtitle(subtitle, series=""):
    """'' when the subtitle only repeats the series and book number or is marketing; else the subtitle."""
    s = str(subtitle or "").strip()
    if not s:
        return ""
    if _BOOK.match(s) or (series and _key(s).startswith(_key(series)) and re.search(r"book \d+|series|trilogy", s, re.I)):
        return ""
    if re.match(r"^book \d+ in the", s, re.I) or _MARKETING_SUB.search(s):
        return ""
    return s


def split_author(raw):
    """People in an author field: 'A, B', 'A and B' and 'A & B' give a list; non-person names are dropped."""
    parts = [p.strip() for p in re.split(r",|&|\band\b|;", str(raw or "")) if p.strip()]
    return [p for p in parts if _key(p) not in NOT_AUTHORS]


def canonical_author(name, known=()):
    """One spelling per author: from the table, or from `known` names that differ only by case and full stops."""
    k = _key(name)
    if k in AUTHOR_SPELLINGS:
        return AUTHOR_SPELLINGS[k]
    for other in known:
        if _key(other) == k and other != name and other != other.lower() and other != other.upper():
            return other if sum(c.isupper() for c in other) >= sum(c.isupper() for c in name) else name
    return str(name or "").strip()


def series_and_number(labels, author="", subtitle="", title=""):
    """(series, number) for a book: the real series from the labels, and a number from 'Series #9', 'Book 9' or the title."""
    number = ""
    raws = list(labels or [])
    for raw in raws:
        m = _HASH.match(str(raw))
        if m:
            number = number or m.group(2)
    m = _BOOK.match(str(subtitle or "").strip())
    if m:
        number = number or m.group(1) or m.group(2) or ""
    m = re.search(r"\((?:[^)]*?)\s(?:book\s+)?(\d+)\)\s*$", str(title or ""), re.I)
    if m:
        number = number or m.group(1)
    return series_names.canonical([_HASH.sub(r"\1", str(r)) for r in raws], author), number


def is_latin_text(text):
    return series_names.is_latin(text) and not any(ord(c) > 127 and unicodedata.category(c)[0] == "L" and c not in "éèêëáàâäíîïóôöúûüñçœæøåÉ" for c in str(text))


def detect_language(title="", author="", tag=""):
    """'English', another language name as tagged, or '' when unsure. Plain Latin text with no foreign function words is English."""
    t = str(tag or "").strip().lower()
    if t in ("en", "eng", "english", "en-gb", "en-us"):
        return "English"
    if t and t not in ("und", "zxx", "mul"):
        return t.capitalize() if len(t) > 3 else t
    words = [w for w in series_names.fold(title).split() if len(w) > 1]
    if not is_latin_text(title) or (len(words) > 1 and any(w in series_names.STOP and w not in series_names.ENGLISH_ODD for w in words)):
        return ""
    return "English"


def target_folder(author, series="", number="", title=""):
    """Author/Series/NN - Title for a real series, Author/Title for a standalone. Paths cannot hold / or other bad marks."""
    def safe(s):
        return re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|]', "", str(s or ""))).strip(" .")
    a = safe(canonical_author(split_author(author)[0] if split_author(author) else author))
    t = safe(title)
    if series and number:
        try:
            n = float(number)
            num = f"{int(n):02d}" if n == int(n) else f"{int(n):02d}." + str(number).split(".")[1]
        except ValueError:
            num = str(number)
        return f"{a}/{safe(series)}/{num} - {t}"
    return f"{a}/{safe(series)}/{t}" if series else f"{a}/{t}"
