from alembic import context

from backend.base import moteur
from backend.modeles import Base

with moteur.connect() as connexion:
    context.configure(connection=connexion, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
