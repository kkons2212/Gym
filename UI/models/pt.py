"""Personal trainer account model."""

from __future__ import annotations

from datetime import date
from typing import Optional

from constants import RoleID, UserStatus
from models.user import User


class PT(User):
    """Tài khoản Huấn luyện viên cá nhân (PT)."""

    def __init__(
        self,
        username: str,
        role_id: str = RoleID.PT.value,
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
