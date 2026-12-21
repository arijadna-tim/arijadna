from dataclasses import FrozenInstanceError

import pytest

from arijadna.core.finding import Finding, Severity


def test_finding_je_nepromjenljiv():
    finding = Finding(
        id="F001",
        tool="ruff",
        rule_id="F401",
        severity=Severity.WARNING,
        criterion="struktura",
        message="Neiskorišćen import",
        file="app.py",
        line=1,
    )

    with pytest.raises(FrozenInstanceError):
        finding.line = 2
