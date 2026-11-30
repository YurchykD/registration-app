"""Єдине джерело конфігурації тестів.

Значення беруться (за пріоритетом): змінні оточення → файл .env → дефолти нижче.
Жодних URL, паролів чи таймаутів, захардкоджених у тестах чи page objects.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    test_env: str = Field(default="local", description="local | ci | staging")

    base_url: HttpUrl = HttpUrl("http://localhost:5050")
    mailpit_url: HttpUrl = HttpUrl("http://localhost:8025")

    # Параметри сайту, з якими його запущено (мають збігатися з env самого сайту)
    app_token_ttl_seconds: int = Field(default=3600, ge=1)
    app_resend_cooldown_seconds: int = Field(default=60, ge=0)
    app_resend_max_per_hour: int = Field(default=5, ge=1)
    app_captcha_after: int = Field(default=3, ge=0)

    default_timeout_ms: int = 10_000
    navigation_timeout_ms: int = 20_000
    email_wait_timeout_s: float = 15.0

    # SecretStr: не потрапляє у repr/логи/звіт випадково. Значення дістається тільки через .get_secret_value()
    default_user_password: SecretStr = SecretStr("Passw0rd!Demo")

    # Межа, після якої тест на прострочення посилання пропускається (щоб не чекати годину)
    max_wait_for_timers_s: int = 120

    @property
    def base_url_str(self) -> str:
        return str(self.base_url).rstrip("/")

    @property
    def mailpit_url_str(self) -> str:
        return str(self.mailpit_url).rstrip("/")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
