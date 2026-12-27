"""Builds the corpus in the database from sources/. Can be rerun: `python -m backend.corpus.importer`.

Leads and their runs are kept.
"""

import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

from alembic import command
from alembic.config import Config
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from backend import db
from backend.corpus.letters import LETTERS, Rules, all_rules, count, skeleton, words
from backend.corpus.reference import NAMES_FR, OPENINGS
from backend.models import Convention, LetterCount, Opening, Source, Surah, Text, Verse, Word

TANZIL = db.SOURCES / "tanzil"
WARSH = db.SOURCES / "kfgqpc" / "warshData_v10.json"
MORPHOLOGY = db.SOURCES / "qac" / "quranic-corpus-morphology-0.4.txt"


class InvalidCorpus(Exception):
    pass


def ensure(condition: bool, message: str) -> None:
    if not condition:
        raise InvalidCorpus(message)


@dataclass
class ParsedVerse:
    surah: int
    number: int
    content: str
    basmala: str | None = None
    words: list[str] = field(default_factory=list)
    n_opening: int = 0  # number of leading words that are opening letters


# --- Reading the files -------------------------------------------------------


def read_tanzil(file: Path) -> list[ParsedVerse]:
    verses = []
    for line in file.read_text(encoding="utf-8").splitlines():
        if not line[:1].isdigit():
            continue
        surah, number, content = line.split("|", 2)
        verses.append(ParsedVerse(int(surah), int(number), content))
    ensure(len(verses) == 6236, f"{file.name}: {len(verses)} verses instead of 6236")

    # Tanzil prepends the basmala to verse 1. It is 4 words long, with slight mark variants.
    model = skeleton(verses[0].content)
    for v in verses:
        if v.number == 1 and v.surah not in (1, 9):
            parts = v.content.split(" ", 4)
            ensure(
                len(parts) == 5 and skeleton("".join(parts[:4])) == model,
                f"{file.name}: no basmala found at the start of surah {v.surah}",
            )
            v.basmala, v.content = " ".join(parts[:4]), parts[4]
    return verses


def read_warsh(file: Path) -> list[ParsedVerse]:
    """The verse number written at the end of the text is kept: it does not count as a letter."""
    verses = [
        ParsedVerse(int(v["sura_no"]), int(v["aya_no"]), v["aya_text"])
        for v in json.loads(file.read_text(encoding="utf-8-sig"))
    ]
    ensure(len(verses) == 6214, f"{file.name}: {len(verses)} verses instead of 6214")
    return verses


def locate_openings(verses: list[ParsedVerse]) -> None:
    """Marks the words made of the opening letters, which may span two verses."""
    by_surah = defaultdict(list)
    for v in verses:
        v.words = words(v.content)
        by_surah[v.surah].append(v)
    for surah, expected in OPENINGS.items():
        found = ""
        for v in by_surah[surah]:
            for word in v.words:
                if found == expected:
                    break
                found += skeleton(word)
                v.n_opening += 1
            if len(found) >= len(expected):
                break
        ensure(found == expected, f'surah {surah}: opening "{found}" instead of "{expected}"')


_BUCKWALTER = dict(
    zip(
        "'|>&<}AbptvjHxd*rzs$SDTZEg_fqklmnhwYyFNKaui~o`{^#",
        "ءآأؤإئابةتثجحخدذرزسشصضطظعغـفقكلمنهوىي\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670ٱ\u0653\u0654",
        strict=True,
    )
)


def _arabic(transliteration: str) -> str:
    return "".join(_BUCKWALTER.get(c, "") for c in transliteration)


_NO_ANALYSIS = dict.fromkeys(("root", "lemma", "category"))


def read_morphology(file: Path) -> dict[tuple[int, int], dict[int, dict[str, str | None]]]:
    """(surah, verse) → word position → root, lemma and category of the stem."""
    analyses: dict = defaultdict(dict)
    for line in file.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\((\d+):(\d+):(\d+):\d+\)\t[^\t]*\t([^\t]*)\t(.*)", line)
        if not m:
            continue
        s, v, position = int(m[1]), int(m[2]), int(m[3])
        analysis = analyses[s, v].setdefault(position, dict(_NO_ANALYSIS))
        features = m[5].split("|")
        if "STEM" in features:
            values = dict(f.split(":", 1) for f in features if ":" in f)
            analysis["category"] = values.get("POS", m[4])
            analysis["lemma"] = _arabic(values.get("LEM", "")) or None
            analysis["root"] = _arabic(values.get("ROOT", "")) or None
    ensure(bool(analyses), f"{file.name}: no line recognised")
    return analyses


# --- Writing to the database -------------------------------------------------


def _source(session: Session, file: Path, name: str, url: str, license_: str) -> Source:
    source = session.scalar(select(Source).where(Source.name == name)) or Source(name=name)
    source.url, source.license = url, license_
    source.sha256 = hashlib.sha256(file.read_bytes()).hexdigest()
    session.add(source)
    session.flush()
    return source


def import_surahs(session: Session) -> None:
    file = TANZIL / "quran-data.xml"
    _source(session, file, "Tanzil, métadonnées", "https://tanzil.net/docs/quran_metadata", "CC BY")
    for s in ElementTree.parse(file).iterfind("suras/sura"):
        number = int(s.get("index"))
        session.merge(
            Surah(
                number=number,
                name_ar=s.get("name"),
                name_fr=NAMES_FR[number - 1],
                period=s.get("type").lower(),
                revelation_order=int(s.get("order")),
            )
        )
    for surah, letters in OPENINGS.items():
        for position, letter in enumerate(letters, 1):
            session.merge(Opening(surah=surah, position=position, letter=letter))
    session.flush()


def import_text(
    session: Session, code: str, source: Source, verses: list[ParsedVerse], morphology=None
) -> None:
    locate_openings(verses)
    text = session.scalar(select(Text).where(Text.code == code)) or Text(code=code)
    text.source_id = source.id
    session.add(text)
    session.flush()

    previous = select(Verse.id).where(Verse.text_id == text.id)
    session.execute(delete(Word).where(Word.verse_id.in_(previous)))
    session.execute(delete(Verse).where(Verse.text_id == text.id))

    ids = session.scalars(
        insert(Verse).returning(Verse.id, sort_by_parameter_order=True),
        [
            {
                "text_id": text.id,
                "surah": v.surah,
                "number": v.number,
                "content": v.content,
                "basmala": v.basmala,
            }
            for v in verses
        ],
    ).all()
    rows, mismatched = [], []
    for id_, v in zip(ids, verses, strict=True):
        analyses = (morphology or {}).get((v.surah, v.number), {})
        if analyses and len(analyses) != len(v.words):
            mismatched.append(f"{v.surah}:{v.number}")
            analyses = {}
        for position, form in enumerate(v.words, 1):
            rows.append(
                {
                    "verse_id": id_,
                    "position": position,
                    "form": form,
                    "opening": position <= v.n_opening,
                    **analyses.get(position, _NO_ANALYSIS),
                }
            )
    session.execute(insert(Word), rows)
    if mismatched:
        print(f"  {code}: words split differently, no morphology for: {', '.join(mismatched)}")

    _count(session, text, verses)
    print(f"  {code}: {len(verses)} verses, {len(rows)} words")


def _count(session: Session, text: Text, verses: list[ParsedVerse]) -> None:
    # Rules apply sign by sign, so the signs are counted only once.
    contents, basmalas, openings = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    for v in verses:
        contents[v.surah].update(v.content)
        basmalas[v.surah].update(v.basmala or "")
        for word in v.words[: v.n_opening]:
            openings[v.surah].update(word)

    for rules in all_rules(with_basmala=any(v.basmala for v in verses)):
        code = rules.code(text.code)
        convention = session.scalar(select(Convention).where(Convention.code == code))
        if convention is None:
            convention = Convention(code=code, text_id=text.id, rules=rules.model_dump())
            session.add(convention)
            session.flush()
        session.execute(delete(LetterCount).where(LetterCount.convention_id == convention.id))
        table = rules.table()
        rows = []
        for surah, signs in contents.items():
            n = count(signs, table)
            if rules.basmala:
                n += count(basmalas[surah], table)
            n_opening = count(openings[surah], table)
            rows += [
                {
                    "convention_id": convention.id,
                    "surah": surah,
                    "letter": letter,
                    "n": n[letter],
                    "n_opening": n_opening[letter],
                }
                for letter in LETTERS
            ]
        session.execute(insert(LetterCount), rows)


def verify(session: Session) -> None:
    openings = session.scalars(select(Opening)).all()
    ensure(len(openings) == 78, f"{len(openings)} opening letters instead of 78")
    ensure(len({o.surah for o in openings}) == 29, "there must be 29 surahs with letters")
    for code in ("hafs-uthmani", "hafs-imlai"):
        for surah in (42, 50):
            n = session.scalar(
                select(LetterCount.n)
                .join(Convention)
                .where(
                    Convention.code == Rules().code(code),
                    LetterCount.surah == surah,
                    LetterCount.letter == "ق",
                )
            )
            ensure(n == 57, f"{code}, surah {surah}: {n} qāf instead of 57")


def import_corpus(session: Session) -> None:
    import_surahs(session)
    morphology = None
    if MORPHOLOGY.exists():
        _source(
            session,
            MORPHOLOGY,
            "Quranic Arabic Corpus 0.4",
            "https://corpus.quran.com/download/default.jsp",
            "GNU GPL",
        )
        morphology = read_morphology(MORPHOLOGY)
    for code, file, name in (
        ("hafs-uthmani", "quran-uthmani.txt", "Tanzil, texte uthmani"),
        ("hafs-imlai", "quran-simple.txt", "Tanzil, texte simple (imlāʾī)"),
    ):
        source = _source(session, TANZIL / file, name, "https://tanzil.net", "CC BY 3.0")
        import_text(session, code, source, read_tanzil(TANZIL / file), morphology)
        # The analysis follows the Uthmani word split: other spellings get no morphology.
        morphology = None
    if WARSH.exists():
        source = _source(
            session,
            WARSH,
            "KFGQPC, Warsh v10",
            "https://github.com/ibnhazm/KFGQPC",
            "non indiquée, usage local",
        )
        import_text(session, "warsh", source, read_warsh(WARSH))
    verify(session)


def migrate() -> None:
    command.upgrade(Config(db.ROOT / "alembic.ini"), "head")


if __name__ == "__main__":
    migrate()
    print("Importing the corpus")
    with db.open_session() as session, session.begin():
        import_corpus(session)
    print("Checks passed: 6,236 verses, 29 surahs with letters, 78 letters, 57 qāf in 42 and 50")
