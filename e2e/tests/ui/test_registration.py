"""REQ-1, REQ-2: форма реєстрації, валідація email і пароля."""

from __future__ import annotations

import re

import allure
import pytest
from playwright.sync_api import expect

from framework.clients.mailpit import MailpitClient
from framework.data.factories import build_user, unique_email
from framework.data.models import User
from framework.data.test_data import INVALID_EMAILS, VALID_PASSWORDS, WEAK_PASSWORDS
from framework.pages import CheckEmailPage, RegisterPage

PASSWORD_RULES_ERROR = "Пароль має містити щонайменше 8 символів, велику й малу літеру та цифру"

pytestmark = [pytest.mark.ui, allure.epic("Реєстрація"), allure.feature("Форма реєстрації")]


@allure.story("REQ-1 Успішна реєстрація")
@allure.tag("REQ-1", "P1")
@pytest.mark.smoke
@pytest.mark.regression
def test_successful_registration_redirects_to_check_email(
    register_page: RegisterPage, check_email_page: CheckEmailPage, new_user: User, mailpit: MailpitClient
) -> None:
    register_page.open().register(new_user)

    expect(check_email_page.page).to_have_url(re.compile(r"/check-email"))
    expect(check_email_page.email_address).to_have_text(new_user.email)
    assert mailpit.wait_for_emails(new_user.email)[0].subject == "Підтвердіть ваш email"


@allure.story("REQ-1 Існуючий email")
@allure.tag("REQ-1", "P1")
@pytest.mark.regression
@pytest.mark.parametrize("transform", [str, str.upper], ids=["same-case", "upper-case"])
def test_registration_with_existing_email_shows_error(
    register_page: RegisterPage, registered_user: User, transform: type[str]
) -> None:
    duplicate = build_user(email=transform(registered_user.email))

    register_page.open().register(duplicate)

    expect(register_page.email_error).to_have_text("Користувач з таким email вже існує")


@allure.story("REQ-1 Порожні поля")
@allure.tag("REQ-1", "REQ-2", "P2")
@pytest.mark.regression
def test_empty_form_shows_error_for_each_field(register_page: RegisterPage) -> None:
    register_page.open().submit()

    expect(register_page.email_error).to_have_text("Введіть email")
    expect(register_page.password_error).to_have_text("Введіть пароль")
    expect(register_page.confirm_password_error).to_have_text("Підтвердіть пароль")


@allure.story("REQ-1 Невалідний email")
@allure.tag("REQ-1", "P2")
@pytest.mark.regression
@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_invalid_email_format_shows_error(register_page: RegisterPage, new_user: User, email: str) -> None:
    register_page.open().fill_form(email, new_user.password, new_user.password).submit()

    expect(register_page.email_error).to_have_text("Невірний формат email")


@allure.story("REQ-2 Правила пароля")
@allure.tag("REQ-2", "P1")
@pytest.mark.regression
@pytest.mark.parametrize("password", WEAK_PASSWORDS)
def test_weak_password_is_rejected(register_page: RegisterPage, password: str) -> None:
    register_page.open().fill_form(unique_email(), password, password).submit()

    expect(register_page.password_error).to_have_text(PASSWORD_RULES_ERROR)
    expect(register_page.page).to_have_url(re.compile(r"/register$"))


@allure.story("REQ-2 Правила пароля")
@allure.tag("REQ-2", "P2")
@pytest.mark.regression
@pytest.mark.parametrize("password", VALID_PASSWORDS)
def test_boundary_valid_password_is_accepted(
    register_page: RegisterPage, check_email_page: CheckEmailPage, password: str
) -> None:
    user = build_user(password=password)

    register_page.open().register(user)

    expect(check_email_page.email_address).to_have_text(user.email)


@allure.story("REQ-2 Підтвердження пароля")
@allure.tag("REQ-2", "P1")
@pytest.mark.regression
def test_password_confirmation_mismatch_shows_error(register_page: RegisterPage, new_user: User) -> None:
    register_page.open().fill_form(new_user.email, new_user.password, new_user.password + "x").submit()

    expect(register_page.confirm_password_error).to_have_text("Паролі не співпадають")


@allure.story("REQ-2 Показати / сховати пароль")
@allure.tag("REQ-2", "P3")
@pytest.mark.regression
def test_toggle_shows_and_hides_password(register_page: RegisterPage, new_user: User) -> None:
    register_page.open().password_input.fill(new_user.password)
    expect(register_page.password_input).to_have_attribute("type", "password")

    register_page.click_toggle_password()
    expect(register_page.password_input).to_have_attribute("type", "text")
    expect(register_page.toggle_password).to_have_text("Сховати")

    register_page.click_toggle_password()
    expect(register_page.password_input).to_have_attribute("type", "password")
    expect(register_page.toggle_password).to_have_text("Показати")
