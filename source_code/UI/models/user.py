"""Domain Entity User mapped to database table User."""

from __future__ import annotations

import hashlib
import re
from datetime import date
from typing import Any, ClassVar, Dict, Optional, Tuple, Type

from constants import RoleID, UserStatus
from exceptions import ValidationException
from models.base_model import BaseModel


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

    model_fields: ClassVar[Tuple[str, ...]] = (
        "username",
        "role_id",
        "full_name",
        "phone",
        "email",
        "password_hash",
        "gender",
        "status",
        "created_at",
    )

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
        self.username = username
        self.role_id = role_id
        self.full_name = full_name
        self.phone = phone
        self.email = email
        self.password_hash = password_hash
        self.gender = gender
        self.status = status
        self.created_at = created_at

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

    @property
    def username(self) -> str:
        return self._username

    @username.setter
    def username(self, value: str) -> None:
        self._username = self._validate_non_empty(
            value, "username", "Tên đăng nhập"
        )

    @property
    def role_id(self) -> str:
        return self._role_id

    @role_id.setter
    def role_id(self, value: str) -> None:
        self._role_id = self._validate_enum_value(
            value, RoleID, "role_id", "Vai trò"
        )

    @property
    def full_name(self) -> Optional[str]:
        return self._full_name

    @full_name.setter
    def full_name(self, value: Optional[str]) -> None:
        self._full_name = self._validate_optional_non_empty(
            value, "full_name", "Họ và tên"
        )

    @property
    def phone(self) -> Optional[str]:
        return self._phone

    @phone.setter
    def phone(self, value: Optional[str]) -> None:
        self._phone = self._validate_optional_non_empty(
            value, "phone", "Số điện thoại"
        )

    @property
    def email(self) -> Optional[str]:
        return self._email

    @email.setter
    def email(self, value: Optional[str]) -> None:
        self._email = self._validate_optional_non_empty(
            value, "email", "Email"
        )

    @property
    def password_hash(self) -> Optional[str]:
        return self._password_hash

    @password_hash.setter
    def password_hash(self, value: Optional[str]) -> None:
        self._password_hash = self._validate_optional_non_empty(
            value, "password_hash", "Mật khẩu"
        )

    @property
    def gender(self) -> Optional[int]:
        return self._gender

    @gender.setter
    def gender(self, value: Optional[int]) -> None:
        if value is None:
            self._gender = None
            return
        self._gender = self._validate_binary_flag(value, "gender", "Giới tính")

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = self._validate_enum_value(
            value, UserStatus, "status", "Trạng thái tài khoản"
        )

    @property
    def created_at(self) -> Optional[date]:
        return self._created_at

    @created_at.setter
    def created_at(self, value: Optional[date]) -> None:
        self._created_at = self._validate_optional_date(
            value, "created_at", "Ngày tạo"
        )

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
        return (
            password_hash.lower()
            == hashlib.sha256(password.encode("utf-8")).hexdigest().lower()
        )

    def validate_phone(self) -> str:
        """Chuẩn hóa và kiểm tra tính hợp lệ của số điện thoại Việt Nam."""
        clean_phone = self.normalize_and_validate_phone(
            self.get_phone() or ""
        )
        self.set_phone(clean_phone)
        return clean_phone

    @staticmethod
    def normalize_and_validate_phone(phone: str) -> str:
        """Normalize +84 prefix / separators and validate 10-digit VN phone."""
        raw_phone = phone.strip() if isinstance(phone, str) else ""
        if not raw_phone:
            raise ValidationException(
                "Số điện thoại không được để trống.", "phone"
            )
        clean_phone = re.sub(r"[\s\-\.]", "", raw_phone)
        if clean_phone.startswith("+84"):
            clean_phone = "0" + clean_phone[3:]
        if not re.match(r"^0\d{9}$", clean_phone):
            raise ValidationException(
                f"Số điện thoại '{raw_phone}' không hợp lệ. "
                "Bắt buộc phải là 10 chữ số tại Việt Nam.",
                "phone",
            )
        return clean_phone

    @staticmethod
    def validate_optional_email(email: Optional[str]) -> Optional[str]:
        """Strip and validate optional email; empty returns None."""
        clean_email = email.strip() if isinstance(email, str) else ""
        if email is not None and not isinstance(email, str):
            raise ValidationException(
                "Địa chỉ email không đúng định dạng.", "email"
            )
        if not clean_email:
            return None
        if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", clean_email):
            raise ValidationException(
                f"Địa chỉ email '{clean_email}' không đúng định dạng.",
                "email",
            )
        return clean_email

    @staticmethod
    def validate_full_name(
        full_name: str, max_length: Optional[int] = None
    ) -> str:
        """Trim and validate a user's full name with optional max length."""
        clean_name = full_name.strip() if isinstance(full_name, str) else ""
        if not clean_name:
            raise ValidationException(
                "Họ và tên hội viên không được để trống.", "full_name"
            )
        if max_length is not None and len(clean_name) > max_length:
            raise ValidationException(
                f"Họ và tên hội viên không được vượt quá {max_length} ký tự.",
                "full_name",
            )
        return clean_name

    def update_profile(
        self,
        full_name: str,
        phone: str,
        email: Optional[str] = None,
        gender: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Validate and update profile attributes atomically on this User."""
        clean_name = self.validate_full_name(full_name, max_length=50)
        clean_phone = self.normalize_and_validate_phone(phone)
        clean_email = self.validate_optional_email(email)
        if gender is not None:
            self._validate_binary_flag(gender, "gender", "Giới tính")

        self.set_full_name(clean_name)
        self.set_phone(clean_phone)
        self.set_email(clean_email)
        self.set_gender(gender)

        return {
            "username": self.get_username(),
            "full_name": clean_name,
            "phone": clean_phone,
            "email": clean_email,
            "gender": gender,
        }
