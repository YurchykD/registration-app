"""REQ-5 на рівні HTTP: сервер сам захищається, навіть якщо обійти UI (кнопка disabled — це не захист)."""

from __future__ import annotations

import allure
import pytest

from framework.clients.app_api import AppClient
from framework.clients.mailpit import MailpitClient
from framework.config import Settings
from framework.data.factories import unique_email
from framework.data.models import User

pytestmark = [pytest.mark.api, allure.epic("Реєстрація"), allure.feature("Антиспам (API)")]


@allure.story("REQ-5 Cooldown на сервері")
@allure.tag("REQ-5", "Security", "P1")
@pytest.mark.smoke
@pytest.mark.regression
def test_server_rejects_resend_during_cooldown(
    app_api: AppClient, registered_user: User, mailpit: MailpitClient, settings: Settings
) -> None:
    if settings.app_resend_cooldown_seconds < 2:
        pytest.skip("Cooldown занадто короткий для стабільної перевірки")

    response = app_api.resend(registered_user.email)

    assert response.ok
    assert "Зачекайте" in response.text
    assert mailpit.count(registered_user.email) == 1, "No extra email must be sent during cooldown"


@allure.story("REQ-5 Не розкриваємо існування акаунта")
@allure.tag("REQ-5", "Security", "P2")
@pytest.mark.regression
def test_resend_for_unknown_email_looks_the_same(app_api: AppClient, mailpit: MailpitClient) -> None:
    email = unique_email("ghost")

    response = app_api.resend(email)

    assert response.ok
    assert "Лист надіслано повторно" in response.text
    assert mailpit.count(email) == 0
