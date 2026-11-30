"""REQ-5: захист від спаму повторними листами (cooldown, капча, ліміт на годину)."""

from __future__ import annotations

import allure
import pytest
from playwright.sync_api import expect

from framework.clients.mailpit import MailpitClient
from framework.config import Settings
from framework.data.models import User
from framework.pages import CheckEmailPage

pytestmark = [pytest.mark.ui, pytest.mark.slow, allure.epic("Реєстрація"), allure.feature("Антиспам")]


@allure.story("REQ-5 Пауза між листами з таймером")
@allure.tag("REQ-5", "P2")
@pytest.mark.regression
def test_resend_button_disabled_with_timer_right_after_registration(
    check_email_page: CheckEmailPage, registered_user: User, settings: Settings
) -> None:
    if settings.app_resend_cooldown_seconds < 2:
        pytest.skip("Cooldown занадто короткий, щоб стабільно побачити таймер")

    check_email_page.open_for(registered_user.email)

    expect(check_email_page.resend_button).to_be_disabled()
    expect(check_email_page.resend_timer).to_be_visible()
    seconds = int(check_email_page.resend_seconds.inner_text())
    assert 0 < seconds <= settings.app_resend_cooldown_seconds

    check_email_page.wait_resend_available(settings.app_resend_cooldown_seconds)
    expect(check_email_page.resend_timer).to_be_hidden()


@allure.story("REQ-5 Капча після N-го повторного листа")
@allure.tag("REQ-5", "P2")
@pytest.mark.regression
def test_captcha_required_after_configured_number_of_resends(
    check_email_page: CheckEmailPage, registered_user: User, settings: Settings, mailpit: MailpitClient
) -> None:
    check_email_page.open_for(registered_user.email)

    for i in range(1, settings.app_captcha_after + 1):
        with allure.step(f"Повторний лист #{i} без капчі"):
            expect(check_email_page.captcha_block).to_be_hidden()
            check_email_page.resend(settings.app_resend_cooldown_seconds)
            expect(check_email_page.flash_success).to_be_visible()

    expect(check_email_page.captcha_block).to_be_visible()
    mailpit.wait_for_emails(registered_user.email, count=1 + settings.app_captcha_after)


@allure.story("REQ-5 Невірна капча")
@allure.tag("REQ-5", "P2")
@pytest.mark.regression
def test_wrong_captcha_answer_does_not_send_email(
    check_email_page: CheckEmailPage, registered_user: User, settings: Settings, mailpit: MailpitClient
) -> None:
    cooldown = settings.app_resend_cooldown_seconds
    check_email_page.open_for(registered_user.email)
    for _ in range(settings.app_captcha_after):
        check_email_page.resend(cooldown)
    expected_count = 1 + settings.app_captcha_after
    mailpit.wait_for_emails(registered_user.email, count=expected_count)

    check_email_page.wait_resend_available(cooldown)
    check_email_page.captcha_input.fill("-1")
    check_email_page.click_resend()

    expect(check_email_page.flash_error).to_have_text("Невірна відповідь на капчу.")
    assert mailpit.count(registered_user.email) == expected_count


@allure.story("REQ-5 Ліміт повторних листів на годину")
@allure.tag("REQ-5", "P1")
@pytest.mark.regression
def test_resend_limit_per_hour(
    check_email_page: CheckEmailPage, registered_user: User, settings: Settings, mailpit: MailpitClient
) -> None:
    check_email_page.open_for(registered_user.email)

    for i in range(1, settings.app_resend_max_per_hour + 1):
        with allure.step(f"Повторний лист #{i}"):
            check_email_page.resend(settings.app_resend_cooldown_seconds)
            expect(check_email_page.flash_success).to_be_visible()

    expect(check_email_page.resend_limit).to_be_visible()
    expect(check_email_page.resend_button).to_have_count(0)
    # 1 початковий + N повторних, жодного зайвого
    total = 1 + settings.app_resend_max_per_hour
    mailpit.wait_for_emails(registered_user.email, count=total)
    assert mailpit.count(registered_user.email) == total
