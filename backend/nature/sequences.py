"""Ordered lists found in nature: the value of rank n is set against the surah or letter n.

Each function returns one row per rank (index from 1) and one column per property. The lists
and properties were chosen before any computation. Do not remove one because it gave
nothing, nor add a variant of a near miss: the correction would no longer hold.
"""

import json
import re

import numpy as np
import pandas as pd

from backend.db import SOURCES

FOLDER = SOURCES / "nature"
LENGTH = 114
MAGIC = (2, 8, 20, 28, 50, 82, 126)  # full nuclear shells
OBLIQUITY = np.radians(23.4393)
PRECESSION = 50.29 / 3600  # degrees per year
YEAR = 610  # beginning of the revelation


def _circle(name: str, degrees: pd.Series) -> dict[str, pd.Series]:
    """An angle as two coordinates, so that 359° and 1° are close."""
    angle = np.radians(degrees)
    return {f"{name} (cosinus)": np.cos(angle), f"{name} (sinus)": np.sin(angle)}


def nuclides() -> pd.DataFrame:
    """n, z, a, binding (keV per nucleon), one row per known nuclide."""
    rows = []
    for line in (FOLDER / "nuclides.txt").read_text().splitlines():
        # Fixed columns; '#' replaces the decimal point of an estimated value.
        n, z, a, binding = line[4:9], line[9:14], line[14:19], line[54:67]
        if not (n.strip().isdigit() and z.strip().isdigit() and a.strip().isdigit()):
            continue
        value = binding.replace("#", ".").strip()
        rows.append((int(n), int(z), int(a), float(value) if value else np.nan))
    return pd.DataFrame(rows, columns=["n", "z", "a", "binding"])


def elements() -> pd.DataFrame:
    t = pd.read_csv(FOLDER / "elements.csv", keep_default_na=False, na_values=[""])
    t = t.set_index("AtomicNumber")
    known = nuclides()
    best = known.loc[known.dropna().groupby("z").binding.idxmax()].set_index("z")
    group = t.GroupBlock
    return pd.DataFrame(
        {
            "masse atomique": t.AtomicWeight,
            "électronégativité": t.Electronegativity,
            "rayon atomique": t.AtomicRadius,
            "énergie d'ionisation": t.IonizationEnergy,
            "point de fusion": t.MeltingPoint,
            "point d'ébullition": t.BoilingPoint,
            "densité": t.Density,
            "gaz": t.StandardState == "Gas",
            "gaz noble": group == "Noble gas",
            "métal alcalin": group == "Alkali metal",
            "métal alcalino-terreux": group == "Alkaline earth metal",
            "halogène": group == "Halogen",
            "métal de transition": group == "Transition metal",
            "lanthanide": group == "Lanthanide",
            "isotopes connus": known.groupby("z").size(),
            "énergie de liaison du meilleur noyau": best.binding,
            "neutrons par proton du meilleur noyau": best.n / best.index,
            "nombre magique": t.index.isin(MAGIC),
        },
        index=t.index,
    )


def nuclei() -> pd.DataFrame:
    """Rank n is the number of nucleons."""
    known = nuclides()
    best = known.loc[known.dropna().groupby("a").binding.idxmax()].set_index("a")
    return pd.DataFrame(
        {
            "énergie de liaison": best.binding,
            "nombre de noyaux connus": known.groupby("a").size(),
            "part de protons": best.z / best.index,
        }
    )


def stars() -> pd.DataFrame:
    """Every star kept, with its place in the sky of the year 610."""
    t = pd.read_csv(FOLDER / "stars.csv")
    ra, dec = np.radians(15 * t.ra), np.radians(t.dec)
    x, y, z = np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)
    t["latitude"] = np.degrees(np.arcsin(z * np.cos(OBLIQUITY) - y * np.sin(OBLIQUITY)))
    longitude = np.degrees(np.arctan2(y * np.cos(OBLIQUITY) + z * np.sin(OBLIQUITY), x))
    t["longitude"] = (longitude - (2000 - YEAR) * PRECESSION) % 360
    # Galactic latitude, from the direction of the north galactic pole.
    pole_ra, pole_dec = np.radians(192.85948), np.radians(27.12825)
    t["galactic"] = np.degrees(
        np.arcsin(
            np.sin(dec) * np.sin(pole_dec) + np.cos(dec) * np.cos(pole_dec) * np.cos(ra - pole_ra)
        )
    )
    return t


def _ranked_stars(by: str) -> pd.DataFrame:
    t = stars().sort_values([by, "id"]).head(LENGTH).reset_index(drop=True)
    t.index += 1
    return pd.DataFrame(
        {
            **_circle("longitude", t.longitude),
            "latitude": t.latitude,
            "déclinaison": t.dec,
            "latitude galactique": t.galactic,
            "distance": t.dist,
            "éclat apparent": -t.mag,
            "éclat réel": -t.absmag,
            "couleur": t.ci,
            "mouvement propre": np.hypot(t.pmra, t.pmdec),
        }
    )


def brightest_stars() -> pd.DataFrame:
    return _ranked_stars("mag")


def nearest_stars() -> pd.DataFrame:
    return _ranked_stars("dist")


def _small_bodies(file: str) -> pd.DataFrame:
    content = json.loads((FOLDER / file).read_text())
    t = pd.DataFrame(content["data"], columns=content["fields"])
    t.index = [int(re.match(r"\d+", d)[0]) for d in t.pdes]
    t = t[~t.index.duplicated()].drop(columns=["pdes", "name"])  # first piece of a broken comet
    return t.apply(pd.to_numeric)


def asteroids() -> pd.DataFrame:
    t = _small_bodies("asteroids.json")
    return pd.DataFrame(
        {
            "demi-grand axe": t.a,
            "excentricité": t.e,
            "inclinaison": t.i,
            **_circle("nœud ascendant", t.om),
            **_circle("périhélie", t.w),
            "éclat": -t.H,
            "diamètre": t.diameter,
            "albédo": t.albedo,
            "durée de rotation": t.rot_per,
        }
    )


def comets() -> pd.DataFrame:
    t = _small_bodies("comets.json")
    return pd.DataFrame(
        {
            "période": t.per_y,
            "excentricité": t.e,
            "inclinaison": t.i,
            "distance au Soleil": t.q,
            **_circle("nœud ascendant", t.om),
        }
    )


def mansions() -> pd.DataFrame:
    """The ecliptic cut into 28 equal parts from the vernal point: only 28 ranks."""
    t = stars()
    t = t[(t.mag <= 6) & (t.latitude.abs() <= 15)]
    part = (t.longitude // (360 / 28)).astype(int) + 1
    brightest = t.loc[t.groupby(part).mag.idxmin()].set_index(part[t.groupby(part).mag.idxmin()])
    return pd.DataFrame(
        {
            "étoiles visibles": t.groupby(part).size(),
            "lumière totale": (10 ** (-0.4 * t.mag)).groupby(part).sum(),
            "éclat de la plus brillante": -brightest.mag,
            "latitude de la plus brillante": brightest.latitude,
        }
    ).reindex(range(1, 29))


LISTS = {
    "Élément chimique": elements,
    "Noyau": nuclei,
    "Étoile, par éclat": brightest_stars,
    "Étoile, par distance": nearest_stars,
    "Astéroïde": asteroids,
    "Comète": comets,
}


def table(ranks: list[int], lists: dict = LISTS) -> pd.DataFrame:
    """Every property at the given ranks. Up to 10 % of missing values become the median;
    beyond that, the property is left out."""
    columns = {}
    for title, read in lists.items():
        frame = read().reindex(ranks).astype(float)
        for name in frame:
            values = frame[name]
            if values.isna().mean() > 0.1:
                continue
            columns[f"{title} : {name}"] = values.fillna(values.median()).to_numpy()
    result = pd.DataFrame(columns)
    return result.loc[:, result.nunique() > 1]


def constants() -> pd.DataFrame:
    """name, value, unit of the CODATA constants, without the values fixed by convention."""
    rows = []
    started = False
    for line in (FOLDER / "constants.txt").read_text().splitlines():
        if line.startswith("-----"):
            started = True
        elif started and line.strip():
            name = line[:60].strip()
            if name.startswith(("conventional value", "standard")):
                continue
            value = float(line[60:85].replace(" ", "").replace("...", ""))
            rows.append((name, abs(value), line[110:].strip()))
    return pd.DataFrame(rows, columns=["name", "value", "unit"])
