"""Клієнт REST API Mailpit: знайти лист, дочекатися його, витягнути посилання підтвердження."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

import allure
import requests

from framework.utils.waits import wait_until

log = logging.getLogger(__name__)

CONFIRM_LINK_RE = re.compile(r"https?://\S+/confirm/[\w-]+")


@dataclass(frozen=True)
class Email:
    id: str
    subject: str
    to: list[str]
    text: str
    html: str

    @property
    def confirm_link(self) -> str:
        match = CONFIRM_LINK_RE.search(self.text)
        assert match, f"Confirmation link not found in email {self.id!r}"
        return match.group(0)


class MailpitClient:
    def __init__(self, base_url: str, *, timeout_s: float = 10.0) -> None:
        self._base = base_url.rstrip("/")
        self._http = requests.Session()
        self._timeout = timeout_s

    def close(self) -> None:
        self._http.close()

    # ------------------------------------------------------------ low level
    def _get(self, path: str, **params: str) -> dict:  # type: ignore[type-arg]
        resp = self._http.get(f"{self._base}{path}", params=params, timeout=self._timeout)
        resp.raise_for_status()
        return resp.json()  # type: ignore[no-any-return]

    def search_ids(self, to: str) -> list[str]:
        """ID листів на адресу, від найновішого до найстарішого."""
        data = self._get("/api/v1/search", query=f"to:{to}")
        return [m["ID"] for m in data.get("messages", [])]

    def get_message(self, message_id: str) -> Email:
        m = self._get(f"/api/v1/message/{message_id}")
        return Email(
            id=m["ID"],
            subject=m.get("Subject", ""),
            to=[a["Address"] for a in m.get("To", [])],
            text=m.get("Text", ""),
            html=m.get("HTML", ""),
        )

    # ------------------------------------------------------------ high level
    def count(self, to: str) -> int:
        return len(self.search_ids(to))

    def wait_for_emails(self, to: str, *, count: int = 1, timeout_s: float = 15.0) -> list[Email]:
        """Чекає, поки на адресу прийде щонайменше `count` листів. Повертає від найновішого."""
        with allure.step(f"Чекаємо {count} лист(и) на {to}"):
            ids = wait_until(
                lambda: found if len(found := self.search_ids(to)) >= count else None,
                timeout_s=timeout_s,
                message=f"expected >= {count} email(s) to {to}",
            )
            emails = [self.get_message(i) for i in ids]
            allure.attach(
                emails[0].text, name=f"latest email to {to}", attachment_type=allure.attachment_type.TEXT
            )
            return emails

    def latest_confirm_link(self, to: str, *, expected_count: int = 1, timeout_s: float = 15.0) -> str:
        return self.wait_for_emails(to, count=expected_count, timeout_s=timeout_s)[0].confirm_link
