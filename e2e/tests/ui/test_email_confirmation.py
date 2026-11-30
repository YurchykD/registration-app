"""REQ-3: лист підтвердження, термін дії посилання, повторне надсилання, повторний клік."""

from __future__ import annotations

import time

import allure
import pytest
from playwright.sync_api import expect

from framework.clients.app_api import AppClient
from framework.clients.mailpit import MailpitClient
from framework.config import Settings
from framework.data.models import User
from framework.pages import CheckEmailPage, ConfirmPage, ConfirmStatus

pytestmark = [pytest.mark.ui, allure.epic("Реєстрація"), allure.feature("Підтвердження email")]


@allure.story("REQ-3 Лист з посиланням")
@allure.tag("REQ-3", "P1")
@pytest.mark.smoke
@pytest.mark.regression
def test_confirmation_link_from_email_confirms_account(
    confirm_page: ConfirmPage, registered_user: User, mailpit: MailpitClient
) -> None:
    link = mailpit.latest_confirm_link(registered_user.email)

    response = confirm_page.open_link(link)

    assert response is not None
    assert response.status == 200
    expect(confirm_page.status_container).to_have_attribute("data-status", ConfirmStatus.CONFIRMED)
    expect(confirm_page.login_link).to_be_visible()


@allure.story("REQ-3 Повторний перехід за посиланням")
@allure.tag("REQ-3", "P2")
@pytest.mark.regression
def test_used_link_shows_already_confirmed(
    confirm_page: ConfirmPage, registered_user: User, mailpit: MailpitClient, app_api: AppClient
) -> None:
    link = mailpit.latest_confirm_link(registered_user.email)
    app_api.open_confirm_link(link)  # перший перехід (Arrange)

    confirm_page.open_link(link)

    expect(confirm_page.status_container).to_have_attribute("data-status", ConfirmStatus.ALREADY_CONFIRMED)
    expect(confirm_page.message).to_contain_text("уже підтверджено")


@allure.story("REQ-3 Новий лист робить старе посилання недійсним")
@allure.tag("REQ-3", "P1")
@pytest.mark.regression
@pytest.mark.slow
def test_resend_invalidates_previous_link(
    check_email_page: CheckEmailPage,
    confirm_page: ConfirmPage,
    registered_user: User,
    mailpit: MailpitClient,
    settings: Settings,
) -> None:
    old_link = mailpit.latest_confirm_link(registered_user.email)

    check_email_page.open_for(registered_user.email).resend(settings.app_resend_cooldown_seconds)
    expect(check_email_page.flash_success).to_be_visible()
    new_link = mailpit.latest_confirm_link(registered_user.email, expected_count=2)
    assert new_link != old_link, "Resent email must contain a new token"

    with allure.step("Старе посилання → «більше не дійсне» (410)"):
        response = confirm_page.open_link(old_link)
        assert response is not None
        assert response.status == 410
        expect(confirm_page.status_container).to_have_attribute("data-status", ConfirmStatus.SUPERSEDED)
        expect(confirm_page.resend_link).to_be_visible()

    with allure.step("Нове посилання працює"):
        confirm_page.open_link(new_link)
        expect(confirm_page.status_container).to_have_attribute("data-status", ConfirmStatus.CONFIRMED)


@allure.story("REQ-3 Термін дії посилання")
@allure.tag("REQ-3", "P2")
@pytest.mark.regression
@pytest.mark.slow
def test_expired_link_shows_expired_state(
    confirm_page: ConfirmPage, registered_user: User, mailpit: MailpitClient, settings: Settings
) -> None:
    ttl = settings.app_token_ttl_seconds
    if ttl > settings.max_wait_for_timers_s:
        pytest.skip(
            f"TTL={ttl}s завеликий для автотесту. Запустіть сайт з TOKEN_TTL_SECONDS<=10 "
            f"і вкажіть APP_TOKEN_TTL_SECONDS у .env"
        )
    link = mailpit.latest_confirm_link(registered_user.email)

    with allure.step(f"Чекаємо, поки мине TTL ({ttl} с)"):
        # Єдиний виправданий sleep: ми свідомо чекаємо час, а не стан UI
        time.sleep(ttl + 1)

    response = confirm_page.open_link(link)

    assert response is not None
    assert response.status == 410
    expect(confirm_page.status_container).to_have_attribute("data-status", ConfirmStatus.EXPIRED)
    expect(confirm_page.resend_link).to_be_visible()


@allure.story("REQ-3 Недійсний токен")
@allure.tag("REQ-3", "P3")
@pytest.mark.regression
def test_unknown_token_shows_invalid_link(confirm_page: ConfirmPage) -> None:
    response = confirm_page.open_token("this-token-does-not-exist")

    assert response is not None
    assert response.status == 404
    expect(confirm_page.status_container).to_have_attribute("data-status", ConfirmStatus.INVALID)
