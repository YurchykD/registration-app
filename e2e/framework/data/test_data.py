"""Набори даних для параметризації (класи еквівалентності та граничні значення)."""

from __future__ import annotations

import pytest

# REQ-1: невалідні email. id робить назви тестів читабельними у звіті.
INVALID_EMAILS = [
    pytest.param("plainaddress", id="no-at"),
    pytest.param("user@", id="no-domain"),
    pytest.param("@example.com", id="no-local-part"),
    pytest.param("user@example", id="no-tld"),
    pytest.param("user name@example.com", id="space-inside"),
]

# REQ-2: паролі, що порушують рівно одне правило (таблиця рішень)
WEAK_PASSWORDS = [
    pytest.param("Abcdef1", id="7-chars-boundary"),
    pytest.param("abcdefg1", id="no-uppercase"),
    pytest.param("ABCDEFG1", id="no-lowercase"),
    pytest.param("Abcdefgh", id="no-digit"),
]

# REQ-2: валідні граничні значення
VALID_PASSWORDS = [
    pytest.param("Abcdef12", id="8-chars-boundary"),
    pytest.param("A1" + "b" * 62, id="64-chars"),
]
