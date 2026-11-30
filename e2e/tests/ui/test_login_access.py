"""REQ-4: без підтвердження email увійти в кабінет не можна. E2E happy path."""

from __future__ import annotations

import re

import allure
import pytest
from playwright.sync_api import expect

from framework.clients.mailpit import MailpitClient
from framework.data.models import User
from framework.pages import CheckEmailPage, ConfirmPage, ConfirmStatus, LoginPage, ProfilePage, RegisterPage

pytestmark = [pytest.mark.ui, allure.epic("Реєстрація"), allure.feature("Доступ до кабінету")]


@allure.story("E2E: реєстрація → лист → підтвердження → вхід")
@allure.tag("REQ-1", "REQ-3", "REQ-4", "P1")
@allure.severity(allure.severity_level.BLOCKER)
@pytest.mark.smoke
@pytest.mark.regression
def test_full_registration_flow(
    register_page: RegisterPage,
    check_email_page: CheckEmailPage,
    confirm_page: ConfirmPage,
    login_page: LoginPage,
    profile_page: ProfilePage,
    new_user: User,
    mailpit: MailpitClient,
) -> None:
    register_page.open().register(new_user)
    expect(check_email_page.email_address).to_have_text(new_user.email)

    confirm_page.open_link(mailpit.latest_confirm_link(new_user.email))
    expect(confirm_page.status_container).to_have_attribute("data-status", ConfirmStatus.CONFIRMED)

    confirm_page.login_link.click()
    login_page.login(new_user)

    expect(profile_page.page).to_have_url(re.compile(r"/profile$"))
    expect(profile_page.email).to_have_text(new_user.email)


@allure.story("REQ-4 Непідтверджений користувач")
@allure.tag("REQ-4", "P1")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
@pytest.mark.regression
def test_unconfirmed_user_cannot_login(login_page: LoginPage, registered_user: User) -> None:
    login_page.open().login(registered_user)

    expect(login_page.error).to_have_text("Спочатку підтвердіть email. Перевірте пошту.")
    expect(login_page.resend_link).to_be_visible()
    expect(login_page.page).to_have_url(re.compile(r"/login$"))


@allure.story("REQ-4 Прямий перехід у кабінет")
@allure.tag("REQ-4", "P1")
@pytest.mark.regression
def test_profile_requires_authentication(profile_page: ProfilePage, login_page: LoginPage) -> None:
    profile_page.open()

    expect(login_page.page).to_have_url(re.compile(r"/login$"))
    expect(login_page.flash_error).to_have_text("Увійдіть, щоб переглянути кабінет.")


@allure.story("REQ-4 Підтверджений користувач")
@allure.tag("REQ-4", "P1")
@pytest.mark.regression
def test_confirmed_user_can_login_and_logout(
    login_page: LoginPage, profile_page: ProfilePage, confirmed_user: User
) -> None:
    login_page.open().login(confirmed_user)
    expect(profile_page.email).to_have_text(confirmed_user.email)

    profile_page.logout()

    expect(login_page.page).to_have_url(re.compile(r"/login$"))


@allure.story("Вхід з невірним паролем")
@allure.tag("REQ-4", "P2")
@pytest.mark.regression
def test_wrong_password_shows_generic_error(login_page: LoginPage, confirmed_user: User) -> None:
    login_page.open().login_with(confirmed_user.email, confirmed_user.password + "wrong")

    # Повідомлення не має розкривати, що саме невірно (email чи пароль)
    expect(login_page.error).to_have_text("Невірний email або пароль")
