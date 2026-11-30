"""Фікстури та хуки. Тести не створюють клієнтів/сторінки самі: усе приходить звідси."""

from __future__ import annotations

import logging
from collections.abc import Generator, Iterator
from pathlib import Path
from typing import Any

import allure
import pytest
import requests
from playwright.sync_api import Page, expect

from framework.clients.app_api import AppClient
from framework.clients.mailpit import MailpitClient
from framework.config import Settings, get_settings
from framework.data.factories import build_user
from framework.data.models import User
from framework.pages import CheckEmailPage, ConfirmPage, LoginPage, ProfilePage, RegisterPage
from framework.utils.reporting import attach_page_state, write_allure_metadata

log = logging.getLogger(__name__)


# =====================================================================================
# Хуки
# =====================================================================================
def _is_xdist_worker(config: pytest.Config) -> bool:
    return hasattr(config, "workerinput")


def pytest_sessionstart(session: pytest.Session) -> None:
    """Fail fast: якщо сайт або Mailpit не запущені, одразу кажемо про це, а не валимо 40 тестів."""
    config = session.config
    if _is_xdist_worker(config) or config.option.collectonly:
        return
    s = get_settings()
    problems = []
    for name, url in (("Сайт", f"{s.base_url_str}/login"), ("Mailpit", f"{s.mailpit_url_str}/api/v1/info")):
        try:
            requests.get(url, timeout=5).raise_for_status()
        except requests.RequestException as exc:
            problems.append(f"  - {name} недоступний: {url} ({exc.__class__.__name__})")
    if problems:
        pytest.exit(
            "Середовище не готове:\n"
            + "\n".join(problems)
            + "\nЗапустіть сайт і Mailpit або перевірте BASE_URL / MAILPIT_URL у .env",
            returncode=3,
        )


def pytest_sessionfinish(session: pytest.Session) -> None:
    config = session.config
    if _is_xdist_worker(config):
        return
    alluredir = config.getoption("--alluredir", default=None)
    if alluredir:
        browsers = config.getoption("--browser", default=None) or ["chromium"]
        channel = config.getoption("--browser-channel", default=None)
        browser = ",".join(browsers) + (f" ({channel})" if channel else "")
        write_allure_metadata(Path(alluredir), get_settings(), browser)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]) -> Generator[None, Any, None]:
    """Зберігаємо результат кожної фази на item, щоб фікстури знали, чи впав тест."""
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_teardown(item: pytest.Item) -> Generator[None, None, None]:
    """Після закриття контексту Playwright записує trace.zip і відео: прикріплюємо їх до Allure."""
    yield
    rep = getattr(item, "rep_call", None)
    out_dir = getattr(item, "_pw_output_path", None)
    if not (rep and rep.failed and out_dir and Path(out_dir).exists()):
        return
    for f in sorted(Path(out_dir).iterdir()):
        if f.suffix == ".zip":
            allure.attach.file(
                str(f),
                name="Playwright trace (npx playwright show-trace / trace.playwright.dev)",
                extension="zip",
            )
        elif f.suffix == ".webm":
            allure.attach.file(str(f), name="Video", attachment_type=allure.attachment_type.WEBM)


# =====================================================================================
# Конфіг і Playwright
# =====================================================================================
@pytest.fixture(scope="session")
def settings() -> Settings:
    return get_settings()


@pytest.fixture(scope="session")
def base_url(settings: Settings) -> str:
    """Перевизначає base_url з pytest-base-url: page.goto('/register') працює відносно нього."""
    return settings.base_url_str


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any], base_url: str) -> dict[str, Any]:
    return {
        **browser_context_args,
        "base_url": base_url,
        "locale": "uk-UA",
        "timezone_id": "Europe/Kyiv",
        "viewport": {"width": 1366, "height": 900},
    }


@pytest.fixture(scope="session", autouse=True)
def _expect_timeout(settings: Settings) -> None:
    expect.set_options(timeout=settings.default_timeout_ms)


@pytest.fixture
def page(page: Page, settings: Settings, request: pytest.FixtureRequest, output_path: str) -> Iterator[Page]:
    """Обгортка над page з pytest-playwright: таймаути + вкладення в Allure при падінні."""
    page.set_default_timeout(settings.default_timeout_ms)
    page.set_default_navigation_timeout(settings.navigation_timeout_ms)
    request.node._pw_output_path = output_path
    yield page
    rep = getattr(request.node, "rep_call", None)
    if rep is not None and rep.failed:
        attach_page_state(page)


# =====================================================================================
# Клієнти
# =====================================================================================
@pytest.fixture(scope="session")
def mailpit(settings: Settings) -> Iterator[MailpitClient]:
    client = MailpitClient(settings.mailpit_url_str)
    yield client
    client.close()


@pytest.fixture(scope="session")
def app_api(settings: Settings) -> Iterator[AppClient]:
    client = AppClient(settings.base_url_str)
    yield client
    client.close()


# =====================================================================================
# Тестові дані (кожен тест має свого користувача → незалежність і паралельність)
# =====================================================================================
@pytest.fixture
def new_user() -> User:
    """Користувач, якого ще немає в системі."""
    return build_user()


@pytest.fixture
def registered_user(app_api: AppClient, mailpit: MailpitClient, settings: Settings) -> User:
    """Зареєстрований, але НЕ підтверджений користувач (створений через HTTP)."""
    user = build_user()
    app_api.register(user)
    mailpit.wait_for_emails(user.email, timeout_s=settings.email_wait_timeout_s)
    return user


@pytest.fixture
def confirmed_user(registered_user: User, app_api: AppClient, mailpit: MailpitClient) -> User:
    """Зареєстрований і підтверджений користувач."""
    link = mailpit.latest_confirm_link(registered_user.email)
    resp = app_api.open_confirm_link(link)
    assert resp.ok, f"Precondition failed: confirm link returned HTTP {resp.status_code}"
    return registered_user


# =====================================================================================
# Page objects
# =====================================================================================
@pytest.fixture
def register_page(page: Page) -> RegisterPage:
    return RegisterPage(page)


@pytest.fixture
def check_email_page(page: Page) -> CheckEmailPage:
    return CheckEmailPage(page)


@pytest.fixture
def confirm_page(page: Page) -> ConfirmPage:
    return ConfirmPage(page)


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    return LoginPage(page)


@pytest.fixture
def profile_page(page: Page) -> ProfilePage:
    return ProfilePage(page)
