"""Calcule une exécution déjà prise par le worker : `python -m backend.worker.executer <id>`.

Lancé dans un processus à part, pour relire le code de la piste à chaque fois et
pour qu'un plantage n'arrête pas le worker.
"""

import sys
import traceback

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import base, chargement
from backend.corpus.acces import Corpus
from backend.formats import Sortie
from backend.modeles import Convention, Execution, Graphique, Mesure, Resultat, maintenant


def _enregistrer(session: Session, execution: Execution, sortie: Sortie, convention: str) -> None:
    ids = dict(session.execute(select(Convention.code, Convention.id)).all())
    for m in sortie.mesures:
        code = m.convention or convention
        if code not in ids:
            raise ValueError(f"mesure « {m.nom} » : convention inconnue {code}")
        execution.mesures.append(
            Mesure(nom=m.nom, valeur=m.valeur, unite=m.unite, convention_id=ids[code])
        )
    for r in sortie.resultats:
        execution.resultats.append(
            Resultat(
                nom=r.nom,
                format=r.format,
                donnees=r.donnees.model_dump(),
                graphiques=[
                    Graphique(
                        type=g.type,
                        titre=g.titre,
                        options=g.options.model_dump(exclude_defaults=True),
                        ordre=ordre,
                    )
                    for ordre, g in enumerate(r.graphiques)
                ],
            )
        )


def executer(session: Session, execution_id: int) -> str:
    execution = session.get_one(Execution, execution_id)
    try:
        parametres = dict(execution.parametres)
        corpus = Corpus(session, parametres.pop("convention", None), execution.graine)
        sortie = chargement.charger(execution.piste.slug).calculer(corpus, parametres)
        if not isinstance(sortie, Sortie):
            raise TypeError(f"calculer doit renvoyer une Sortie, pas {type(sortie).__name__}")
        _enregistrer(session, execution, sortie, corpus.convention)
        execution.etat = "terminee"
        execution.fin = maintenant()
        session.commit()
    except Exception:  # noqa: BLE001 — code de piste quelconque
        session.rollback()  # aucun résultat partiel
        execution = session.get_one(Execution, execution_id)
        execution.etat, execution.erreur = "erreur", traceback.format_exc()
        execution.fin = maintenant()
        session.commit()
    return execution.etat


if __name__ == "__main__":
    with base.ouvrir_session() as session:
        executer(session, int(sys.argv[1]))
