"""Uzbek Latin orthography, law ZRU-1184 (21 Oct 2026, effective 22 Apr 2027).

New letters: Oʻ -> Ö, Gʻ -> Ğ, Sh -> Ş, Ch -> Ç (and lower-case forms).
The digraph "ng" is no longer a letter but its spelling is unchanged.
The tutuq belgisi remains, written ʼ (U+02BC): maʼlumot, eʼlon, taʼlim.

convert() is for Uzbek Latin text only. Never run it on Karakalpak,
Russian, English or Uzbek Cyrillic strings, on URLs/slugs/SOATO codes or
other identifiers, or on verbatim source-citation titles. URLs, e-mail
addresses and path/identifier-like tokens inside an Uzbek string are
protected automatically.

fold_search() normalises old and new spellings to one form so search
accepts both: Özbek/O'zbek, Toşkent/Toshkent, Çilonzor/Chilonzor,
Ğuzor/G'uzor.
"""
import re
import unicodedata

_APOS = "ʻ‘’'ʼ`´"
_PROTECT = re.compile(
    r"https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.[\w.]+"
    r"|\bochiq-(?:tuman|mahalla|ecoatlas)\b"  # repository/site slugs, not display text
    r"|\b(?:docs|data|scripts|district|flags)/[\w./-]*"  # repo paths
    r"|\b[\w-]+\.(?:com|uz|dev|io|org|net)/[\w./-]*"     # domains with paths
    r"|\b\w+(?:_\w+)+\b"            # identifiers: ochiq_tuman, district_name_uz_lat
    r"|\b[\w-]+\.(?:csv|json|html|md|py|js|xlsx|geojson|xml|svg|png|txt)\b"
)
_OLD_APOS = re.compile(r"[oOgG][" + _APOS + r"]")
_OLD_DIGRAPH = re.compile(r"(?i)sh|ch")


def _convert_plain(s):
    s = re.sub(r"O[" + _APOS + r"]", "Ö", s)
    s = re.sub(r"o[" + _APOS + r"]", "ö", s)
    s = re.sub(r"G[" + _APOS + r"]", "Ğ", s)
    s = re.sub(r"g[" + _APOS + r"]", "ğ", s)

    def digraph(m):
        word, repl = m.group(0), {"s": "ş", "c": "ç"}[m.group(0)[0].lower()]
        return repl.upper() if word[0].isupper() else repl

    s = re.sub(r"(?i)sh|ch", digraph, s)
    # Remaining apostrophes between/after letters are the tutuq belgisi.
    s = re.sub(r"(?<=[A-Za-zÖöĞğŞşÇç])[" + _APOS + r"](?=[A-Za-zÖöĞğŞşÇç])",
               "ʼ", s)
    return s


def convert(s):
    """Convert an Uzbek Latin string to the ZRU-1184 orthography."""
    if not isinstance(s, str) or not s:
        return s
    out, pos = [], 0
    for m in _PROTECT.finditer(s):
        out.append(_convert_plain(s[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(_convert_plain(s[pos:]))
    return "".join(out)


def fold_search(s):
    """Fold old/new Uzbek Latin (and apostrophe variants) for search."""
    s = unicodedata.normalize("NFC", str(s)).lower()
    s = (s.replace("ö", "o'").replace("ğ", "g'")
           .replace("ş", "sh").replace("ç", "ch"))
    s = re.sub(r"[" + _APOS + r"]", "'", s)
    s = unicodedata.normalize("NFD", s)
    return re.sub(r"[\u0300-\u036f]", "", s)


def old_forms(s):
    """Old-orthography markers in an Uzbek Latin string (protected tokens
    such as URLs/identifiers excluded). Returns a list of matches."""
    if not isinstance(s, str):
        return []
    plain = _PROTECT.sub(" ", s)
    return _OLD_APOS.findall(plain) + _OLD_DIGRAPH.findall(plain)
