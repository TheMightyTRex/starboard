"""Real series for books and audiobooks (DASH-838).

Open Library lists every "series" an edition was ever filed under, including the publisher's imprint ("Compactos",
"Fontana books -- 434", "Penguin Galaxy"), reading lists, marketing ("Bestseller -- 342/21") and the series' name in
other languages. Starboard keeps one real series for each book, by a small set of rules and no outside service:

1. Strip the volume ("-- 434", "#29", "bk. 2", "Tome 3", a trailing number) so that all volumes share one name.
2. Drop what is not a series: imprints and editions, large print, marketing, awards and lists, the author's own name,
   words that name no series ("Science fiction"), bracketed labels and non-Latin scripts.
3. Fold known translations onto one English name (Scheibenwelt and Swiat Dysku are Discworld).
4. Of what is left, keep the name that most of that author's English editions share, then the shortest.

A book whose edition is not in English keeps only a name an English edition of the same author also has, or a known
translation. Reading Reelix's lists is the only cost: one pass, no storage.
"""
import re
import unicodedata
from collections import Counter

# Known series, by words in the label (folded: lower case, no accents). The canonical name is what is shown.
KNOWN = (
    (("discworld", "scheibenwelt", "swiat dysku", "disque monde", "mundodisco", "ploskii mir", "ploskij mir", "schijfwereld",
      "zemeplocha", "olam ha disk", "sifre mistorin"), "Discworld"),
    (("hitchhiker", "hitch hiker", "hitchiker", "h2g2", "mochileiro", "autostopem", "autostopu", "hitchhikers"),
     "The Hitchhiker's Guide to the Galaxy"),
    (("hercule poirot",), "Hercule Poirot"),
    (("marple",), "Miss Marple"),
    (("tommy and tuppence", "tommy tuppence"), "Tommy and Tuppence"),
    (("foundation", "fundacao", "fondation", "fundacion"), "Foundation"),
    (("forever war",), "The Forever War"),  # Haldeman: Audiobookshelf names it "The Forever War", not "Forever War"
    (("space odyssey", "odisseia no espaco", "odisea espacial"), "Space Odyssey"),  # Clarke: "Odyssey" alone is an imprint word
    (("rivers of london", "peter grant"), "Rivers of London"),
    (("commonwealth saga", "naufragos du commonwealth"), "Commonwealth Saga"),
    (("night s dawn", "nights dawn"), "The Night's Dawn Trilogy"),
    (("void trilogy",), "The Void Trilogy"),
    (("sword of truth", "epee de verite"), "Sword of Truth"),
    (("bobiverse", "we are legion", "nous sommes bob"), "Bobiverse"),
    (("armageddon zyklus",), "Night's Dawn Trilogy"),
    (("chronicle of the fallers", "chronik der faller"), "Chronicle of the Fallers"),
    (("venus prime",), "Venus Prime"),
    (("robot series", "serie de los robots", "robots"), "Robot series"),
)

# Publishers, imprints, editions and lists: never a series.
IMPRINTS = (
    "compactos", "contrasenas", "penguin", "puffin", "pelican", "sf masterworks", "masterworks", "fontana", "le livre de poche",
    "livre de poche", "le masque", "scherz", "ulverscroft", "g k hall", "charnwood", "center point", "new portway", "large print",
    "large type", "heyne", "goldmann", "fischer", "ullstein", "blanvalet", "dtv", "signet", "bantam", "ballantine", "berkley",
    "fawcett", "pocket book", "presses pocket", "ace double", "ace books", "vintage", "lancer", "nal book", "roc", "daw book",
    "corgi", "sphere", "pan science", "pan books", "gollancz", "voyager", "harper", "alfaguara", "plaza and janes", "jet de",
    "los jet", "oscar", "salani", "mondadori", "j ai lu", "folio", "gallimard", "club des masques", "crime club", "science fiction book club",
    "book club", "gregg press", "doubleday", "albatross", "chatto", "new windmills", "perennial", "phoenix library", "vanguard",
    "unicorn", "steamline", "legend books", "spectra", "a bantam", "labutxaca", "manpocket", "rotfuchs", "teadue", "tea due",
    "b de bolsillo", "biblioteca", "biblioteka", "colecc", "collection dirigee", "club", "selecciones", "exito", "knihy milionu",
    "grandes", "classici", "classics", "classic", "modern library", "queen s classics", "longman", "level ", "listening", "listeningand", "libros", "klassika", "collected", "odyssey", "no ",
    "accelerated reader", "cover to cover", "reader", "study", "lernmaterialien", "fremdsprachentexte", "esprios", "maestros de la novela",
    "gialli", "livre plastic", "mot de passe", "mephisto", "medusa", "millenium", "millennium", "strade blu", "i grandi del",
    "gigamesh", "nova ", "nova ciencia", "serie infinita", "realismo", "rotativa", "letras populares", "la obra inolvidable",
    "narrativa", "contemporanea", "paths to knowledge", "publishing people", "platform studies", "midwifery", "gestion del",
    "vgsf", "piccolo", "a science fiction", "folio sf", "harper fantasy", "dian cang", "kaigai", "kwahak", "segye", "xin chao", "gui guan", "da shi ming", "du ke",
    "ke huan", "kelisidi", "ajiasha", "aiximofu", "luo erde", "lu du yu", "piao liu", "disgfyd", "hyoronsha", "mastera", "shedevry",
    "zarubzhnai", "seria z", "fantastyka", "fantastika", "fantastikah", "madrikh", "marganit", "munrve", "roarudo", "stalnai",
    "annales du",
)
# Marketing, awards and lists: never a series (DASH-838, owner, 16 December 2026).
MARKETING = (
    "best seller", "bestseller", "best sellers", "bestsellers", "new york times", "nyt ", "award", "prize", "medal", "hugo",
    "nebula", "booker", "pulitzer", "winner", "nominee", "shortlist", "longlist", "must read", "top 100", "top ten", "best of",
    "the best", "world s best", "books of the", "recommended", "staff pick", "reading list", "book of the month", "oprah", "richard and judy",
    "great books", "100 best", "essential", "favourites", "favorites", "carnegie", "goodreads", "booktok", "bookclub",
)
GENERIC = {"science fiction", "fiction", "adventure", "novel", "novels", "fantasy", "mystery", "crime", "thriller", "horror",
           "romance", "classics", "collection", "collected works", "short stories", "series", "no 9", "v 2", "v 5", "1st ed",
           "2", "2001", "odyssey", "manhattan", "forerunner", "nova", "robot", "conan", "mindstar", "casey jones"}
GENERIC -= {"robot", "conan", "mindstar", "casey jones", "forerunner", "manhattan", "odyssey"}  # real names, kept
STOP = {"un", "une", "d", "l", "della", "dei", "de", "la", "le", "les", "el", "los", "las", "der", "die", "das", "des", "du", "et", "und", "del", "da", "do", "dos",
        "tome", "livre", "band", "bd", "dl", "sv", "svazek", "sefer", "nr", "serie", "reihe", "coleccion", "collection", "collezione",
        "biblioteca", "libro", "buch", "roman", "cycle", "ciclo", "zyklus", "reeks", "romanserie", "kniha", "tom", "seria"}
ENGLISH_ODD = {"la", "du", "da", "do", "de", "des", "serie", "collection", "cycle", "roman", "tom", "libro"}  # also in names like Da Vinci

_NUM = r"(?:\d+|[ivxl]+\b|\[|one\b|two\b|three\b|four\b|five\b|six\b|seven\b|eight\b|nine\b|ten\b)"
_VOLUME = re.compile(
    r"\s*(?:--|—|–|;|/|:)\s*.*$|\s*#\s*\d.*$|\s*[,(]\s*(?:bk|book|part|pt|vol|v|tome|livre|no|nr|band|bd|t|dl|sv)\b.*$|"
    r"\s*\(.*$|\s+(?:bk|book|part|pt|vol|v|tome|livre|no|nr|band|bd|t|dl|sv)\.?\s*" + _NUM + r".*$|"
    r"\s*,\s*(?:i{1,3}|iv|v|vi{0,3})\s*$|\s+\d+\s*$|\s*[\[\]?]+\s*$", re.I)
_TAIL = re.compile(r"\s+(?:series|serie|saga|novels?|novel|books?|mysteries|mystery|collection|cycle)$", re.I)
_HEAD = re.compile(r"^(?:the|a|an|his|her|il|le|la|les|el|los|die|der|das)\s+", re.I)


def fold(text):
    """Lower case, accents gone, punctuation to single spaces: 'Świat Dysku' is 'swiat dysku'."""
    t = unicodedata.normalize("NFKD", str(text or "")).lower().replace("ł", "l").replace("ø", "o").replace("đ", "d")
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t.replace("&", " and ")).strip()


def is_latin(text):
    """True when every letter is Latin (accents allowed): Chinese, Cyrillic, Hebrew, Arabic and Korean labels are not."""
    return all(("LATIN" in unicodedata.name(c, "")) or not c.isalpha() for c in str(text or ""))


def stem(raw):
    """The label without its volume number or its trailing 'series': 'Fontana books -- 434' is 'Fontana books'."""
    s = str(raw or "").strip()
    s = _VOLUME.sub("", s).strip(" ,.;:-[]")
    s = _VOLUME.sub("", s).strip(" ,.;:-[]")
    return s


def _known(f):
    for words, name in KNOWN:
        if name and any(w in f for w in words):
            return name
    return ""


def junk(raw, author=""):
    """True when the label is not a series: bracketed, non-Latin, an imprint or edition, marketing, the author's name or a
    word that is no series. A known series (Discworld in any language) is never junk."""
    raw = str(raw or "").strip()
    if not raw or raw[0] in "([":
        return True
    if not is_latin(raw):
        return not _known(fold(raw))
    f = fold(stem(raw))
    if not f or len(f) < 3 or f in ("no", "odyssey"):
        return True
    whole = fold(raw)
    if _known(whole) or _known(f):
        return False
    if any(m in f for m in MARKETING) or any(m in whole for m in ("best seller", "bestseller")):
        return True
    a = fold(author)
    if a and (f == a or f.startswith(a + " ") and fold(_TAIL.sub("", stem(raw))) in (a, "") or f in (a + " collection", "the " + a + " signature edition")):
        return True
    if a and a.split(" ")[-1] in f.split(" ") and re.search(r"collection|collected|signature|edition|audio cd|works|favourites|favorites", f):
        return True
    if f in GENERIC:
        return True
    padded = " " + f + " "
    if any(padded.startswith(" " + i.strip() + " ") or (" " + i.strip() + " ") in padded and len(i.strip()) >= 5 for i in IMPRINTS):
        return True
    if re.search(r"\b(?:edition|ed|paperback|hardback|pocket|taschenbuch|tb|cd|mp3|abridged)\b", f):
        return True
    return False


def foreign(raw):
    """True when a label is plainly not English: other scripts, or two or more foreign function words."""
    if not is_latin(raw):
        return True
    words = fold(raw).split()
    return (sum(1 for w in words if w in STOP and w not in ENGLISH_ODD) >= 1 and len(words) > 1
            or any(ord(c) > 127 and unicodedata.category(c)[0] in "LM" for c in unicodedata.normalize("NFC", str(raw))))


def _display(f, spellings):
    """The label as most often written, without its volume, 'The' or trailing 'series'."""
    best = Counter(spellings[f]).most_common(1)[0][0]
    return _TAIL.sub("", best).strip() if f not in ("",) and len(_TAIL.sub("", best).split()) > 0 else best


def canonical(labels, author="", english=True, shared=None):
    """The one real series for a book from its raw labels, or '' when there is none.
    shared: Counter of series names (folded) found on this author's English editions, used to rank and to vouch for
    names on editions in other languages."""
    shared = shared or Counter()
    cands = {}
    for raw in labels or []:
        if junk(raw, author):
            continue
        f = fold(stem(raw))
        known = _known(fold(raw)) or _known(f)
        if known:
            return known
        if not english and foreign(raw):
            continue
        if english and foreign(raw) and shared[_key(f)] < 2:
            continue
        name = _TAIL.sub("", stem(raw)).strip()
        cands.setdefault(_key(f), []).append(name)
    if not cands:
        return ""
    k = max(cands, key=lambda c: (shared[c], len(cands[c]), -len(c)))
    return Counter(cands[k]).most_common(1)[0][0]


def _key(f):
    return _HEAD.sub("", re.sub(r"\s+(?:trilogy|series|saga)$", "", _TAIL.sub("", f))).strip()


def tidy_genres(genres):
    """Genre tags without marketing or award labels ('New York Times bestseller', 'award:hugo_award=1973')."""
    out = []
    for g in genres or []:
        f = fold(g)
        if str(g).lower().startswith("award:") or any(m in f for m in MARKETING):
            continue
        out.append(g)
    return out


def tidy(entries):
    """Gives each book and audiobook entry one real series in "g" (or none), and clears marketing and award tags out of
    its genres. Works in place on a Library index list."""
    english = Counter()
    for e in entries:
        if (e.get("la") or "en") in ("en", ""):
            seen = set()
            for raw in e.get("g") or []:
                if not junk(raw, e.get("au")) and not foreign(raw):
                    k = _key(fold(stem(raw)))
                    if k not in seen:
                        seen.add(k)
                        english[(fold(e.get("au")), k)] += 1
    for e in entries:
        a = fold(e.get("au"))
        shared = Counter({k: n for (au, k), n in english.items() if au == a})
        name = canonical(e.get("g"), e.get("au") or "", (e.get("la") or "en") in ("en", ""), shared)
        e["g"] = [name] if name else []
        if e.get("ge"):
            ge = tidy_genres(e["ge"])
            if ge:
                e["ge"] = ge
            else:
                e.pop("ge")
    return entries
