"""Zajednički tipovi koje vraćaju analizatori: Finding i Severity.

Polja se ne mijenjaju bez dogovora cijelog tima.
"""

from dataclasses import dataclass
from enum import Enum


class Severity(Enum):
    ERROR = "error"
    WARNING = "warning"
    NOTE = "note"


@dataclass(frozen=True)
class Finding:
    id: str  # stabilan ID za model, npr. "F012"
    tool: str  # "ruff", "bandit", "arijadna.tests"...
    rule_id: str  # "S105", "PT011", "EMPTY_TEST"...
    severity: Severity
    criterion: str  # ključ kriterijuma iz rubrike
    message: str  # opis problema
    file: str  # putanja relativno na korijen repozitorijuma
    line: int
    end_line: int | None = None
    rule_url: str | None = None  # link na dokumentaciju pravila
    source_reference: str | None = None  # citat definicije koju smo preuzeli


# TODO: dodati Metric kada se tim dogovori oko polja.
