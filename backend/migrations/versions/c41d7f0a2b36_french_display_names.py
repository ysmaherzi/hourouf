"""french display names

Revision ID: c41d7f0a2b36
Revises: b8e62a7a9825
"""

import sqlalchemy as sa
from alembic import op

revision = "c41d7f0a2b36"
down_revision = "b8e62a7a9825"
branch_labels = None
depends_on = None

SOURCES = {
    "Tanzil, metadata": "Tanzil, métadonnées",
    "Tanzil, Uthmani text": "Tanzil, texte uthmani",
    "Tanzil, simple text (imlāʾī)": "Tanzil, texte simple (imlāʾī)",
}


def _rename_sources(names: dict[str, str]) -> None:
    query = sa.text("UPDATE source SET name = :new WHERE name = :old")
    for old, new in names.items():
        op.execute(query.bindparams(old=old, new=new))


def upgrade() -> None:
    # The names themselves are filled in by the next corpus import.
    op.execute("ALTER TABLE surah RENAME COLUMN name_en TO name_fr")
    _rename_sources(SOURCES)


def downgrade() -> None:
    op.execute("ALTER TABLE surah RENAME COLUMN name_fr TO name_en")
    _rename_sources({new: old for old, new in SOURCES.items()})
