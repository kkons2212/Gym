"""Domain Entity Role mapped to database table Role."""

from __future__ import annotations

from typing import ClassVar, Optional, Tuple

from models.base_model import BaseModel


class Role(BaseModel):
    """Thực thể vai trò người dùng trong hệ thống (ADMIN, MEMBER, PT)."""

    model_fields: ClassVar[Tuple[str, ...]] = ("role_id", "role_name")

    def __init__(
        self, role_id: str, role_name: Optional[str] = None
    ) -> None:
        self.role_id = role_id
        self.role_name = role_name

    @property
    def role_id(self) -> str:
        return self._role_id

    @role_id.setter
    def role_id(self, value: str) -> None:
        self._role_id = self._validate_non_empty(
            value, "role_id", "Mã vai trò"
        )

    @property
    def role_name(self) -> Optional[str]:
        return self._role_name

    @role_name.setter
    def role_name(self, value: Optional[str]) -> None:
        self._role_name = self._validate_optional_non_empty(
            value, "role_name", "Tên vai trò"
        )

    def get_role_id(self) -> str:
        return self.role_id

    def set_role_id(self, value: str) -> None:
        self.role_id = value

    def get_role_name(self) -> Optional[str]:
        return self.role_name

    def set_role_name(self, value: Optional[str]) -> None:
        self.role_name = value
