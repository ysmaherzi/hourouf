"""The `corpus` passed to `compute`: the text and its counts, under a given convention."""

import hashlib
from functools import cached_property

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.corpus import letters as L
from backend.models import Convention, LetterCount, Opening, Source, Surah, Verse, Word

DEFAULT_CONVENTION = L.Rules().code("hafs-uthmani")


def fingerprint(session: Session) -> str:
    """Changes as soon as a source file changes."""
    sources = session.execute(select(Source.name, Source.sha256).order_by(Source.name)).all()
    return hashlib.sha256(repr([tuple(s) for s in sources]).encode()).hexdigest()


class Corpus:
    def __init__(self, session: Session, convention: str | None = None, seed: int | None = None):
        convention = convention or DEFAULT_CONVENTION
        row = session.scalar(select(Convention).where(Convention.code == convention))
        if row is None:
            raise ValueError(f"convention inconnue : {convention}")
        self._session = session
        self._seed = seed
        self._id, self._text_id = row.id, row.text_id
        self.convention = row.code
        self.rules = L.Rules(**row.rules)
        self.text = row.text.code
        self._table = self.rules.table()
        self.rng = np.random.default_rng(seed)  # use it for every random draw

    def _read(self, query) -> pd.DataFrame:
        result = self._session.execute(query)
        return pd.DataFrame(result.all(), columns=list(result.keys()))

    # --- Surahs and openings

    @cached_property
    def info(self) -> pd.DataFrame:
        """name_ar, name_fr, period, revelation_order, by surah number."""
        return self._read(select(Surah.__table__).order_by(Surah.number)).set_index("number")

    @property
    def surahs(self) -> list[int]:
        return self.info.index.tolist()

    @cached_property
    def openings(self) -> dict[int, str]:
        """Surah → its opening letters, e.g. {2: "الم", …}."""
        rows = self._read(select(Opening.__table__).order_by(Opening.surah, Opening.position))
        return rows.groupby("surah")["letter"].agg("".join).to_dict()

    @property
    def opening_letters(self) -> list[str]:
        present = set("".join(self.openings.values()))
        return [letter for letter in L.ALPHABET if letter in present]

    def surahs_with(self, letter: str) -> list[int]:
        return [s for s, letters in self.openings.items() if letter in letters]

    # --- Counts. Opening letters are excluded unless asked for.

    @cached_property
    def _counts(self) -> pd.DataFrame:
        return self._read(
            select(LetterCount.__table__).where(LetterCount.convention_id == self._id)
        )

    def counts(self, *, openings: bool = False) -> pd.DataFrame:
        """One row per surah, one column per letter."""
        c = self._counts
        n = c["n"] if openings else c["n"] - c["n_opening"]
        table = c.assign(n=n).pivot(index="surah", columns="letter", values="n")
        return table[list(L.LETTERS)]

    def totals(self, *, openings: bool = False) -> pd.Series:
        """Number of letters in each surah."""
        return self.counts(openings=openings).sum(axis=1)

    def rate(self, letter: str, *, openings: bool = False) -> pd.Series:
        """Share of the letter in each surah, in %."""
        if letter not in L.LETTERS or len(letter) != 1:
            raise ValueError(f"« {letter} » n'est pas une lettre comptée ({L.LETTERS})")
        counts = self.counts(openings=openings)
        return 100 * counts[letter] / counts.sum(axis=1)

    def count(self, text: str) -> dict[str, int]:
        """Letters of any text, under the convention of the corpus."""
        return dict(L.count(text, self._table))

    def letters(self, text: str) -> str:
        """Letters of any text, in order, under the convention of the corpus."""
        return "".join(self._table.get(sign, "") for sign in text)

    # --- Text

    @cached_property
    def verses(self) -> pd.DataFrame:
        """id, surah, number, content, basmala."""
        return self._read(
            select(Verse.id, Verse.surah, Verse.number, Verse.content, Verse.basmala)
            .where(Verse.text_id == self._text_id)
            .order_by(Verse.surah, Verse.number)
        )

    @cached_property
    def words(self) -> pd.DataFrame:
        """surah, verse, position, form, opening, root, lemma, category."""
        return self._read(
            select(
                Verse.surah,
                Verse.number.label("verse"),
                Word.position,
                Word.form,
                Word.opening,
                Word.root,
                Word.lemma,
                Word.category,
            )
            .join(Verse, Word.verse_id == Verse.id)
            .where(Verse.text_id == self._text_id)
            .order_by(Verse.surah, Verse.number, Word.position)
        )

    # --- Other conventions

    @property
    def conventions(self) -> list[str]:
        """Codes of all conventions, across all texts."""
        return list(self._session.scalars(select(Convention.code).order_by(Convention.id)))

    def under(self, convention: str) -> "Corpus":
        """The same corpus under another convention."""
        return Corpus(self._session, convention, self._seed)
