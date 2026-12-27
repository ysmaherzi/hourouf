import pytest
from sqlalchemy import func, select

from backend.corpus import importer
from backend.corpus import letters as L
from backend.corpus.access import Corpus
from backend.models import Convention, LetterCount, Text, Verse, Word


@pytest.mark.parametrize(
    ("code", "file"),
    [("hafs-uthmani", "quran-uthmani.txt"), ("hafs-imlai", "quran-simple.txt")],
)
def test_text_identical_to_source(session, code, file):
    lines = (importer.TANZIL / file).read_text(encoding="utf-8").splitlines()
    source = [line for line in lines if line[:1].isdigit()]
    verses = session.scalars(
        select(Verse)
        .join(Text, Verse.text_id == Text.id)
        .where(Text.code == code)
        .order_by(Verse.surah, Verse.number)
    ).all()
    assert [
        f"{v.surah}|{v.number}|" + (f"{v.basmala} " if v.basmala else "") + v.content
        for v in verses
    ] == source
    assert sum(v.basmala is not None for v in verses) == 112


@pytest.mark.parametrize(
    ("rules", "expected"),
    [
        ({}, {"ا": 2, "و": 1, "ي": 1, "ت": 1, "ء": 1}),
        ({"hamza": "separate"}, {"ا": 1, "ء": 5, "ت": 1}),
        ({"hamza": "alif"}, {"ا": 6, "ت": 1}),
        ({"ta_marbuta": "ha"}, {"ا": 2, "و": 1, "ي": 1, "ه": 1, "ء": 1}),
        ({"dagger_alif": True}, {"ا": 3, "و": 1, "ي": 1, "ت": 1, "ء": 1}),
    ],
)
def test_rules(rules, expected):
    # أ, ؤ, ئ, ء, آ, ة and a dagger alif
    assert L.count("أؤئءآة\u0670", L.Rules(**rules).table()) == expected


def test_number_of_conventions(session):
    n = session.scalar(
        select(func.count()).select_from(Convention).join(Text).where(Text.code != "warsh")
    )
    assert n == 48


def test_known_alif_count_in_surah_2(session):
    assert Corpus(session).counts(openings=True).at[2, "ا"] == 4214


def test_stored_counts_match_direct_count(session):
    for code in ("hafs-uthmani", "hafs-imlai"):
        rules = L.Rules(hamza="separate", dagger_alif=True, ta_marbuta="ha", basmala=True)
        c = Corpus(session, rules.code(code))
        v = c.verses[c.verses.surah == 19]
        direct = L.count("".join(v.content) + v.basmala.iloc[0], rules.table())
        stored = c.counts(openings=True).loc[19]
        assert {k: n for k, n in stored.items() if n} == dict(direct)


def test_openings_excluded_by_default(session):
    c = Corpus(session)
    assert c.counts(openings=True).at[50, "ق"] == 57
    assert c.counts().at[50, "ق"] == 56
    assert c.counts().at[42, "ق"] == 56  # the qāf is in verse 2
    assert (c.totals(openings=True) - c.totals()).sum() == 78
    assert c.rate("ق")[50] == pytest.approx(100 * 56 / c.totals()[50])


def test_opening_words(session):
    c = Corpus(session)
    opening = c.words[c.words.opening]
    assert len(opening) == 30  # 29 surahs, one of which (42) has two words
    assert "".join(opening.form.map(L.skeleton)) == "".join(c.openings.values())


def test_indices_point_to_the_right_signs():
    text = "قٓ ۚ وَٱلْقُرْءَانِ"
    assert [text[i] for i in L.indices(text, "ق", L.Rules().table())] == ["ق", "ق"]


def test_reimport_keeps_conventions(session):
    before = dict(session.execute(select(Convention.code, Convention.id)).all())
    n_words = session.scalar(select(func.count()).select_from(Word))
    n_counts = session.scalar(select(func.count()).select_from(LetterCount))
    session.commit()
    importer.import_corpus(session)
    session.commit()
    assert dict(session.execute(select(Convention.code, Convention.id)).all()) == before
    assert session.scalar(select(func.count()).select_from(Word)) == n_words
    assert session.scalar(select(func.count()).select_from(LetterCount)) == n_counts


def test_read_morphology(tmp_path):
    file = tmp_path / "m.txt"
    file.write_text(
        "# comment\nLOCATION\tFORM\tTAG\tFEATURES\n"
        "(1:1:1:1)\tbi\tP\tPREFIX|bi+\n"
        "(1:1:1:2)\tsomi\tN\tSTEM|POS:N|LEM:{som|ROOT:smw|M|GEN\n",
        encoding="utf-8",
    )
    assert importer.read_morphology(file) == {
        (1, 1): {1: {"root": "سمو", "lemma": "ٱسْم", "category": "N"}}
    }
