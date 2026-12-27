"""Reads the properties declared in features/, one file each.

A file defines FEATURE = Feature(...) and compute(corpus), which returns a Series indexed
by surah, or a DataFrame with one column per property. Files are authoritative; those in
features/_proposed/ and features/_rejected/ are never executed.
"""

import importlib.util
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd

from backend import db
from backend.formats import Model
from backend.loading import SLUG


class Feature(Model):
    title: str
    rationale: str  # why it could be linked to the openings; written before any computation
    family: str
    origin: Literal["claude", "literature", "user"]
    adjust: bool = True  # control for length, period and revelation order
    every_convention: bool = False  # recomputed under each convention


@dataclass(frozen=True)
class LoadedFeature:
    slug: str
    declared: Feature
    compute: Callable

    def frame(self, corpus) -> pd.DataFrame:
        """One row per surah, one column per property; a lone property has the name ''."""
        values = self.compute(corpus)
        if isinstance(values, pd.Series):
            values = values.to_frame("")
        if not isinstance(values, pd.DataFrame):
            raise TypeError(f"features/{self.slug}.py must return a Series or a DataFrame")
        values = values.reindex(corpus.surahs).astype(float)
        values.columns = [str(c) for c in values.columns]
        if not np.isfinite(values.to_numpy()).all():
            raise ValueError(f"features/{self.slug}.py: a surah has no value")
        return values


def feature_files() -> list[Path]:
    return sorted(f for f in db.FEATURES_DIR.glob("*.py") if SLUG.fullmatch(f.stem))


def load_feature(slug: str) -> LoadedFeature:
    file = db.FEATURES_DIR / f"{slug}.py"
    if not SLUG.fullmatch(slug) or not file.exists():
        raise FileNotFoundError(f"no file features/{slug}.py")
    spec = importlib.util.spec_from_file_location(f"features.{slug}", file)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        declared, compute = module.FEATURE, module.compute
    except Exception as e:
        raise RuntimeError(f"features/{slug}.py: {type(e).__name__}: {e}") from e
    if not isinstance(declared, Feature):
        raise TypeError(f"features/{slug}.py must define FEATURE = Feature(...)")
    return LoadedFeature(slug, declared, compute)


def load_features() -> list[LoadedFeature]:
    """A broken file stops the search: skipping it silently would distort the correction."""
    return [load_feature(f.stem) for f in feature_files()]
