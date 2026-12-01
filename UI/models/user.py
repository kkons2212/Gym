"""Domain Entity User mapped to database table User."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, Optional, Type

from constants import RoleID, UserStatus
from exceptions import ValidationException
from models.base_model import BaseModel


@dataclass
class User(BaseModel):
    """Thực thể Người dùng / Hội viên / Nhân viên phòng tập.

    Thuộc tính:
        username: Khóa chính (CCCD, mã định danh, hoặc username duy nhất).
        role_id: Khóa ngoại trỏ tới Role (ADMIN, MEMBER, PT).
        full_name: Họ và tên đầy đủ.
        phone: Số điện thoại liên hệ (Unique).
        email: Địa chỉ hòm thư điện tử.
        password_hash: Chuỗi hash mật khẩu bảo mật.
        gender: Giới tính (1: Nam, 0: Nữ, None: Khác).
        status: Trạng thái tài khoản (ACTIVE, LOCKED, INACTIVE).
        created_at: Ngày tạo hồ sơ.
    """

    username: str
    role_id: str = RoleID.MEMBER.value
    full_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    password_hash: Optional[str] = None
    gender: Optional[int] = 1
    status: str = UserStatus.ACTIVE.value
    created_at: Optional[date] = None

    @classmethod
    def from_row(cls: Type["User"], row: Dict[str, Any]) -> "User":
        if cls is not User:
            return super().from_row(row)

        normalized = {
            key.lower().replace("_", ""): value for key, value in row.items()
        }
        role_id = normalized.get("roleid", RoleID.MEMBER.value)

        from models.admin import Admin
        from models.member import Member
        from models.pt import PT

        role_models = {
            RoleID.ADMIN.value: Admin,
            RoleID.MEMBER.value: Member,
            RoleID.PT.value: PT,
        }
        model_type = role_models.get(str(role_id), User)
        return model_type._from_row(row)

    def get_username(self) -> str:
        return self.username

    def set_username(self, value: str) -> None:
        self.username = value

    def get_role_id(self) -> str:
        return self.role_id

    def set_role_id(self, value: str) -> None:
        self.role_id = value

    def get_full_name(self) -> Optional[str]:
        return self.full_name

    def set_full_name(self, value: Optional[str]) -> None:
        self.full_name = value

    def get_phone(self) -> Optional[str]:
        return self.phone

    def set_phone(self, value: Optional[str]) -> None:
        self.phone = value

    def get_email(self) -> Optional[str]:
        return self.email

    def set_email(self, value: Optional[str]) -> None:
        self.email = value

    def get_password_hash(self) -> Optional[str]:
        return self.password_hash

    def set_password_hash(self, value: Optional[str]) -> None:
        self.password_hash = value

    def get_gender(self) -> Optional[int]:
        return self.gender

    def set_gender(self, value: Optional[int]) -> None:
        self.gender = value

    def get_status(self) -> str:
        return self.status

    def set_status(self, value: str) -> None:
        self.status = value

    def get_created_at(self) -> Optional[date]:
        return self.created_at

    def set_created_at(self, value: Optional[date]) -> None:
        self.created_at = value

    def is_active(self) -> bool:
        """Kiểm tra tài khoản có đang ở trạng thái hoạt động hay không."""
        return self.get_status() == UserStatus.ACTIVE.value

    def verify_password(self, password: str) -> bool:
        """Kiểm tra mật khẩu khớp với password_hash (hỗ trợ cả plain text và SHA-256)."""
        password_hash = self.get_password_hash()
        if not password_hash or not password:
            return False
        if password_hash == password:
            return True
        import hashlib
        return (
            password_hash.lower()
            == hashlib.sha256(password.encode("utf-8")).hexdigest().lower()
        )

    def validate_phone(self) -> str:
        """Chuẩn hóa và kiểm tra tính hợp lệ của số điện thoại Việt Nam."""
        phone = self.get_phone()
        if not phone:
            raise ValidationException("Số điện thoại không được để trống.", "phone")

        clean_phone = re.sub(r"[\s\-\.]", "", phone)
        if clean_phone.startswith("+84"):
            clean_phone = "0" + clean_phone[3:]

        if not re.match(r"^0\d{9}$", clean_phone):
            raise ValidationException(
                f"Số điện thoại '{phone}' không đúng định dạng chuẩn 10 chữ số tại Việt Nam.",
                "phone",
            )
        self.set_phone(clean_phone)
        return clean_phone
