from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class User:
    email: str
    password: str = field(repr=False)  # пароль не друкується у логах/звітах

    @property
    def confirm_password(self) -> str:
        return self.password
