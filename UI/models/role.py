"""Domain Entity Role mapped to database table Role."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from models.base_model import BaseModel


@dataclass
class Role(BaseModel):
    """Thực thể vai trò người dùng trong hệ thống (ADMIN, MEMBER, PT)."""

    role_id: str
    role_name: Optional[str] = None

    def get_role_id(self) -> str:
        return self.role_id

    def set_role_id(self, value: str) -> None:
        self.role_id = value

    def get_role_name(self) -> Optional[str]:
        return self.role_name

    def set_role_name(self, value: Optional[str]) -> None:
        self.role_name = value
