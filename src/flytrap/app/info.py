"""Ledger, literature, scaffold and issue data for the app's info pages (DEC-047), read from ledger/ as it
stands."""
import re

from flytrap.core import literature, params

FITTED = "fitted, not measured"
FIELDS = ("value", "sweep", "unit", "desc", "scaffold", "source", "note")


def ledger_rows() -> list[dict]:
    return [{"name": name, "group": name.split(".")[0], **{f: entry.get(f) for f in FIELDS},
             "fitted": str(entry.get("note") or "").startswith(FITTED)} for name, entry in params.entries()]


def scaffold_cards() -> list[dict]:
    return [{"id": sid, **card} for sid, card in params.scaffolds().items()]


_INITIALS = re.compile(r"^[A-Z]+(-[A-Z]+)*$")      # "BR", "MA-Y", "GSXE": an author's initials


def _surname(author: str) -> str:
    words = author.split()
    return " ".join(words[:-1]) if len(words) > 1 and _INITIALS.match(words[-1]) else author


def short_citation(citation: str) -> str:
    """'Kallman et al. 2015' from 'Kallman BR, Kim H, Scott K (2015). ...'; two authors 'A and B 2013'."""
    text = " ".join(str(citation).split())
    m = re.match(r"^(.*?)\s*\((\d{4})[a-z]?\)", text)
    if not m:
        return text[:40]
    authors = [a.strip() for a in m.group(1).split(",") if a.strip()]
    named = [a for a in authors if a != "et al."]
    if not named:
        return m.group(2)
    if len(authors) > 2 or "et al." in authors:
        return f"{_surname(named[0])} et al. {m.group(2)}"
    return " and ".join(_surname(a) for a in named) + f" {m.group(2)}"


_IEEE_INITIALS = re.compile(r"^[A-Z]{1,4}(-[A-Za-z]{1,2})*$")   # "PK", "GSXE", "S-c", "Y-T"
_VENUE = re.compile(r"^(.+?)\s+(\d+)(?:\((\d+)\))?(?:\s+(Suppl \d+))?:([\w.-]+)$")   # "Nature 634:210-219", "eLife 8:e49257"


def _ieee_author(author: str) -> str:
    """'Shiu PK' -> 'P. K. Shiu', 'Yu S-c' -> 'S.-c. Yu'; a name without initials (a consortium) is kept."""
    words = author.split()
    if len(words) < 2 or not _IEEE_INITIALS.match(words[-1]):
        return author
    head, *tail = words[-1].split("-")
    initials = " ".join(f"{c}." for c in head) + "".join(f"-{t}." for t in tail)
    return f"{initials} {' '.join(words[:-1])}"


def ieee_citation(citation: str) -> dict | None:
    """The catalogue's 'Authors (Year). Title. Venue Vol:pages.' in IEEE parts: {authors, title, venue, details}.
    More than six authors (or a list already cut with 'et al.') gives the first author and 'et al.' (IEEE
    Reference Guide). A venue without volume and pages (a preprint, a book) is kept as written. None when the
    citation does not have the catalogue's form."""
    text = " ".join(str(citation).split())
    m = re.match(r"^(.*?)\s*\((\d{4})[a-z]?\)\.\s*(.+?[.?!])\s+(.+?)\.?$", text)
    if not m:
        return None
    names, year, title, venue = m.groups()
    authors = [a.strip() for a in names.split(",") if a.strip()]
    named = [_ieee_author(a) for a in authors if a != "et al."]
    if len(named) > 6 or "et al." in authors:
        who = f"{named[0]} et al."
    elif len(named) <= 2:
        who = " and ".join(named)
    else:
        who = ", ".join(named[:-1]) + f", and {named[-1]}"
    details = ""
    v = _VENUE.match(venue)
    if v:
        venue, vol, issue, suppl, pages = v.groups()
        span = pages.replace("-", "–", 1) if "-" in pages else None
        details = f", vol. {vol}" + (f", no. {issue}" if issue else "") + (f", {suppl}" if suppl else "") + (f", pp. {span}" if span else f", Art. no. {pages}")
    if venue.startswith("In: "):            # a book chapter: "in <book>"
        venue = "in " + venue[4:]
    return {"authors": who, "title": title.rstrip("."), "venue": venue, "details": f"{details}, {year}."}


def literature_rows() -> dict:
    """{key: {short, citation, ieee, doi, url}}: url is https://doi.org/<doi>, or None without a DOI."""
    out = {}
    for key, paper in literature.papers().items():
        doi = paper.get("doi")
        out[key] = {"short": short_citation(paper.get("citation", key)),
                    "citation": " ".join(str(paper.get("citation", "")).split()),
                    "ieee": ieee_citation(paper.get("citation", "")), "doi": doi,
                    "url": f"https://doi.org/{doi}" if doi else None, "used_for": paper.get("used_for")}
    return out
