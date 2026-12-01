"""Gym member account model."""

from __future__ import annotations

import re
from datetime import date
from typing import Optional, Tuple
from uuid import uuid4

from constants import RoleID, UserStatus
from exceptions import ValidationException
from models.user import User


class Member(User):
    """Tài khoản Hội viên phòng tập."""

    def __init__(
        self,
        username: str,
        role_id: str = RoleID.MEMBER.value,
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

    @classmethod
    def validate_registration_fields(
        cls,
        full_name: str,
        phone: str,
        email: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ) -> Tuple[str, str, Optional[str], Optional[str]]:
        """Validate member registration fields without touching persistence."""
        clean_name = cls.validate_full_name(full_name)
        clean_phone = cls.normalize_and_validate_phone(phone)

        clean_user: Optional[str] = None
        if username:
            clean_user = username.strip()
            if len(clean_user) > 10:
                raise ValidationException(
                    "Mã hội viên không được vượt quá 10 ký tự.", "username"
                )
            if not re.match(r"^[A-Za-z0-9_-]+$", clean_user):
                raise ValidationException(
                    "Mã hội viên chỉ được chứa chữ cái, chữ số, "
                    "gạch ngang (-) hoặc gạch dưới (_).",
                    "username",
                )

        if password is not None and len(password) < 6:
            raise ValidationException(
                "Mật khẩu đăng nhập phải có ít nhất 6 ký tự.", "password"
            )

        clean_email = cls.validate_optional_email(email)
        return clean_name, clean_phone, clean_email, clean_user

    @classmethod
    def create_new(
        cls,
        full_name: str,
        phone: str,
        email: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        gender: Optional[int] = 1,
        created_at: Optional[date] = None,
    ) -> "Member":
        """Create a validated new Member account with standard defaults."""
        clean_name, clean_phone, clean_email, clean_user = (
            cls.validate_registration_fields(
                full_name=full_name,
                phone=phone,
                email=email,
                username=username,
                password=password,
            )
        )
        user_name = clean_user or f"HV{uuid4().hex[:6].upper()}"
        today_ref = created_at or date.today()
        return cls(
            username=user_name,
            role_id=RoleID.MEMBER.value,
            full_name=clean_name,
            phone=clean_phone,
            email=clean_email or f"{clean_phone}@gym.vn",
            password_hash=password or "member123",
            gender=gender,
            status=UserStatus.ACTIVE.value,
            created_at=today_ref,
        )
