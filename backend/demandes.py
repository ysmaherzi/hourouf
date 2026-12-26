"""Déposer une demande de calcul dans la file d'attente (table execution)."""

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.corpus.acces import CONVENTION_DEFAUT
from backend.modeles import Convention, Execution, Piste


class DemandeInvalide(ValueError):
    pass


def _convertir(nom: str, valeur, defaut):
    """La valeur doit avoir le type de la valeur par défaut déclarée par la piste."""
    if isinstance(defaut, float) and type(valeur) is int:
        return float(valeur)
    if type(valeur) is not type(defaut):
        raise DemandeInvalide(f"paramètre « {nom} » : {type(defaut).__name__} attendu")
    return valeur


def demander(
    session: Session, piste: Piste, parametres: dict | None = None, graine: int | None = None
) -> Execution:
    parametres = dict(parametres or {})
    convention = parametres.pop("convention", CONVENTION_DEFAUT)
    if not session.scalar(select(Convention.id).where(Convention.code == convention)):
        raise DemandeInvalide(f"convention inconnue : {convention}")
    if inconnus := set(parametres) - set(piste.parametres):
        raise DemandeInvalide(f"paramètres inconnus : {', '.join(sorted(inconnus))}")
    complets = {
        nom: _convertir(nom, parametres.get(nom, defaut), defaut)
        for nom, defaut in piste.parametres.items()
    }
    execution = Execution(
        piste=piste,
        parametres={"convention": convention, **complets},
        # Toujours enregistrée, pour pouvoir refaire exactement le même calcul.
        graine=graine if graine is not None else secrets.randbelow(2**31),
    )
    session.add(execution)
    session.flush()
    return execution
