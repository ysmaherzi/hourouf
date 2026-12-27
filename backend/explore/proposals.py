"""Asks Claude for new properties to test, through the Claude API.

A proposal is a file in features/_proposed/. It is never executed there: the user reads the
code, then accepts it (moved to features/) or rejects it (moved to features/_rejected/).

The results of past searches are deliberately not sent. Proposing variants of a near miss
until one passes would bypass the correction.
"""

import re
from pathlib import Path

import anthropic
from pydantic import BaseModel, Field, ValidationError

from backend import db
from backend.explore.features import feature_files
from backend.loading import SLUG

MODEL = "claude-opus-5-6"


class ProposalError(Exception):
    """Shown as is in the site."""


class Proposal(BaseModel):
    slug: str = Field(description="File name in English, snake_case, without extension")
    title: str = Field(description="Short title, in French")
    rationale: str = Field(description="Why it could be linked to the openings, in French")
    family: str = Field(description="frequency, phonetics, spelling, structure or text")
    adjust: bool = Field(description="False only if it describes length, period or order")
    every_convention: bool = Field(description="True if it depends on how letters are counted")
    code: str = Field(description="Python: imports, then def compute(corpus)")


class Proposals(BaseModel):
    proposals: list[Proposal]


SYSTEM = """\
You extend a statistics tool that studies the isolated letters opening 29 surahs of the Quran.
The tool crosses groups of surahs (sharing opening letters) with properties of the text, and
corrects the p-values for the whole search. You propose new properties.

Rules:
- A property gives one finite number per surah, for all 114 surahs, computed from the text.
- It must be new: not a variant of an existing, proposed or rejected property.
- The rationale states a plausible mechanism, written before any result is known. Do not cite
  a source or a number, since you cannot check them here.
- Few columns: each one makes the correction stricter for all the others. Prefer 1 to 5.
- Exclude the opening letters themselves: words where corpus.words.opening is true.
- Prefer shares and means to totals, which mostly measure length.
- Titles, rationales and column names in French, with Arabic names in Arabic script and no
  transliteration. Code and comments in English.
- The code only imports numpy, pandas, scipy and backend.corpus. It reads nothing but
  `corpus`: no file, no network, no randomness.
- root, lemma and category are empty unless stated otherwise.
"""


def _folder(name: str) -> Path:
    return db.FEATURES_DIR / name


def _files(name: str) -> dict[str, Path]:
    return {f.stem: f for f in sorted(_folder(name).glob("*.py")) if SLUG.fullmatch(f.stem)}


def list_proposals() -> list[tuple[str, str]]:
    return [(slug, f.read_text(encoding="utf-8")) for slug, f in _files("_proposed").items()]


def _prompt(count: int) -> str:
    def block(title: str, files) -> str:
        texts = "\n\n".join(f"# {f.name}\n{f.read_text(encoding='utf-8')}" for f in files)
        return f"<{title}>\n{texts or 'none'}\n</{title}>"

    corpus = [db.ROOT / "backend" / "corpus" / f for f in ("access.py", "letters.py")]
    return "\n\n".join(
        [
            block("corpus_api", corpus),
            block("existing_properties", feature_files()),
            block("already_proposed", _files("_proposed").values()),
            block("rejected_by_the_user", _files("_rejected").values()),
            f"Propose {count} new properties.",
        ]
    )


def _call(count: int) -> Proposals:
    try:
        response = anthropic.Anthropic().beta.messages.parse(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": "high"},
            # A request declined by mistake is retried by the API on another model.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=SYSTEM,
            messages=[{"role": "user", "content": _prompt(count)}],
            output_format=Proposals,
        )
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as e:
        raise ProposalError("Accès à l'API Claude refusé : vérifiez la clé.") from e
    except anthropic.RateLimitError as e:
        raise ProposalError("Limite de l'API Claude atteinte. Réessayez plus tard.") from e
    except anthropic.APIStatusError as e:
        raise ProposalError(f"Erreur de l'API Claude ({e.status_code}) : {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise ProposalError("L'API Claude est injoignable.") from e
    except ValidationError as e:
        raise ProposalError("Réponse de Claude illisible. Réessayez.") from e
    except TypeError as e:  # raised by the SDK when it finds no credentials
        if "authentication" not in str(e):
            raise
        raise ProposalError(
            "Aucun accès à l'API Claude. Définissez ANTHROPIC_API_KEY avant « make dev »."
        ) from e
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise ProposalError(f"Claude n'a pas répondu ({response.stop_reason}). Réessayez.")
    return response.parsed_output


def _write(p: Proposal) -> str:
    base = re.sub(r"[^a-z0-9]+", "_", p.slug.lower()).strip("_") or "property"
    taken = {f.stem for f in feature_files()} | set(_files("_proposed")) | set(_files("_rejected"))
    slug, n = base, 2
    while slug in taken:
        slug, n = f"{base}_{n}", n + 1
    source = (
        "from backend.explore.features import Feature\n"
        f"{p.code.strip()}\n\n\n"
        "FEATURE = Feature(\n"
        f"    title={p.title!r},\n"
        f"    rationale={p.rationale!r},\n"
        f"    family={p.family!r},\n"
        '    origin="claude",\n'
        f"    adjust={p.adjust},\n"
        f"    every_convention={p.every_convention},\n"
        ")\n"
    )
    compile(source, f"{slug}.py", "exec")  # syntax only: nothing is executed
    _folder("_proposed").mkdir(parents=True, exist_ok=True)
    (_folder("_proposed") / f"{slug}.py").write_text(source, encoding="utf-8")
    return slug


def propose(count: int) -> list[str]:
    written = []
    for p in _call(count).proposals:
        try:
            written.append(_write(p))
        except (SyntaxError, ValueError):
            continue
    if not written:
        raise ProposalError("Claude n'a proposé aucun code valide. Réessayez.")
    return written


def decide(slug: str, accept: bool) -> None:
    file = _files("_proposed").get(slug)
    if file is None:
        raise FileNotFoundError(slug)
    folder = db.FEATURES_DIR if accept else _folder("_rejected")
    folder.mkdir(exist_ok=True)
    if (folder / file.name).exists():
        raise FileExistsError(slug)
    file.rename(folder / file.name)
