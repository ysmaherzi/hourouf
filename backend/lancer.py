"""Lancer des pistes depuis le terminal.

python -m backend.lancer frequence_qaf          une piste
python -m backend.lancer frequence_lettre lettre=ن graine=1
python -m backend.lancer --toutes
"""

import json
import sys

from sqlalchemy import select

from backend import base, chargement
from backend.demandes import DemandeInvalide, demander
from backend.modeles import Piste


def _valeur(texte: str):
    try:
        return json.loads(texte)
    except json.JSONDecodeError:
        return texte


def main(arguments: list[str]) -> int:
    if not arguments:
        print(__doc__)
        return 1
    toutes = arguments == ["--toutes"]
    slugs = [f.stem for f in chargement.fichiers()] if toutes else arguments[:1]
    parametres = {} if toutes else dict(a.split("=", 1) for a in arguments[1:])
    parametres = {k: _valeur(v) for k, v in parametres.items()}
    graine = parametres.pop("graine", None)
    with base.ouvrir_session() as session, session.begin():
        erreurs = chargement.synchroniser_tout(session, slugs)
        for slug, erreur in erreurs.items():
            print(f"{slug} : {erreur}", file=sys.stderr)
        for piste in session.scalars(
            select(Piste).where(Piste.slug.in_(set(slugs) - set(erreurs))).order_by(Piste.slug)
        ):
            try:
                execution = demander(session, piste, parametres, graine)
            except DemandeInvalide as e:
                print(f"{piste.slug} : {e}", file=sys.stderr)
                return 1
            print(f"{piste.slug} : exécution {execution.id} en attente")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
