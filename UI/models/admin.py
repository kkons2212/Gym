"""Administrator account model."""

from __future__ import annotations

from datetime import date
from typing import Optional

from constants import RoleID, UserStatus
from models.user import User


class Admin(User):
    """Tài khoản Quản trị viên phòng tập."""

    def __init__(
        self,
        username: str,
        role_id: str = RoleID.ADMIN.value,
        full_name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        password_hash: Optional[str] = None,
        gender: Optional[int] = 1,
        status: str = UserStatus.ACTIVE.value,
        created_at: Optional[date] = None,
    ) -> None:
        super().__init__(
            username=username,
            role_id=role_id,
            full_name=full_name,
            phone=phone,
            email=email,
            password_hash=password_hash,
            gender=gender,
            status=status,
            created_at=created_at,
        )
