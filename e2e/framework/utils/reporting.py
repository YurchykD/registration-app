"""Допоміжне для Allure: environment.properties, categories.json, вкладення при падінні."""

from __future__ import annotations

import json
import platform
from pathlib import Path

import allure
from playwright.sync_api import Page

from framework.config import Settings

# Категорії розділяють «продукт зламався» і «тест/середовище зламалось» у звіті
CATEGORIES = [
    {"name": "Product defects", "matchedStatuses": ["failed"], "messageRegex": ".*AssertionError.*"},
    {
        "name": "Timeouts / flaky",
        "matchedStatuses": ["failed", "broken"],
        "messageRegex": ".*(Timeout|timed out).*",
    },
    {
        "name": "Environment / infra",
        "matchedStatuses": ["broken"],
        "messageRegex": ".*(ConnectionError|ConnectionRefused|net::ERR).*",
    },
    {"name": "Test code errors", "matchedStatuses": ["broken"]},
]


def write_allure_metadata(results_dir: Path, settings: Settings, browser: str) -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    env = {
        "Environment": settings.test_env,
        "Base URL": settings.base_url_str,
        "Browser": browser,
        "Python": platform.python_version(),
        "OS": platform.platform(terse=True),
        "Token TTL (s)": settings.app_token_ttl_seconds,
        "Resend cooldown (s)": settings.app_resend_cooldown_seconds,
    }
    # Тільки несекретні значення! Паролі/токени сюди не пишемо.
    lines = [f"{k.replace(' ', '.')}={v}" for k, v in env.items()]
    (results_dir / "environment.properties").write_text("\n".join(lines), encoding="utf-8")
    (results_dir / "categories.json").write_text(json.dumps(CATEGORIES, indent=2), encoding="utf-8")


def attach_page_state(page: Page, name: str = "on failure") -> None:
    if page.is_closed():
        return
    allure.attach(page.url, name=f"URL {name}", attachment_type=allure.attachment_type.URI_LIST)
    allure.attach(
        page.screenshot(full_page=True), name=f"Screenshot {name}", attachment_type=allure.attachment_type.PNG
    )
    allure.attach(page.content(), name=f"HTML {name}", attachment_type=allure.attachment_type.HTML)
