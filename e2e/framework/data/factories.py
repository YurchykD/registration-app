"""Фабрики тестових даних. Кожен тест отримує унікальні дані → тести незалежні і паралеляться."""

from __future__ import annotations

import uuid

from framework.config import get_settings
from framework.data.models import User

EMAIL_DOMAIN = "example.com"  # RFC 2606: зарезервований домен, листи нікуди реально не підуть


def unique_email(prefix: str = "qa") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}@{EMAIL_DOMAIN}"


def build_user(*, email: str | None = None, password: str | None = None) -> User:
    return User(
        email=email or unique_email(),
        password=password or get_settings().default_user_password.get_secret_value(),
    )
