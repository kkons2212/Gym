"""Base Model for Domain Entities in Gym Management System.

Provides bidirectional serialization between OOP entity attributes (snake_case)
and physical database column names (PascalCase/case-insensitive), plus shared
validation helpers for encapsulated domain models.
"""

from __future__ import annotations

import math
from abc import ABC
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any, ClassVar, Dict, Iterable, Optional, Tuple, Type, TypeVar, Union

from exceptions import ValidationException

T = TypeVar("T", bound="BaseModel")


class BaseModel(ABC):
    """Abstract Base Class for all domain entities."""

    model_fields: ClassVar[Tuple[str, ...]] = ()

    @classmethod
    def get_model_fields(cls) -> Tuple[str, ...]:
        """Return ordered unique declared public field names across the MRO."""
        ordered: list[str] = []
        for base in reversed(cls.__mro__):
            declared = base.__dict__.get("model_fields", ())
            for field_name in declared:
                if field_name not in ordered:
                    ordered.append(field_name)
        return tuple(ordered)

    @staticmethod
    def _validate_non_empty(
        value: Any, field_name: str, label: Optional[str] = None
    ) -> str:
        """Ensure a required string field is non-empty and return its trimmed value."""
        display = label or field_name
        if not isinstance(value, str) or not value.strip():
            raise ValidationException(
                f"{display} không được để trống.", field_name
            )
        return value.strip()

    @staticmethod
    def _validate_non_negative(
        value: Any, field_name: str, label: Optional[str] = None
    ) -> Union[int, float]:
        """Ensure a numeric value is finite and >= 0 (rejecting booleans)."""
        display = label or field_name
        if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
            raise ValidationException(
                f"{display} phải là số không âm.", field_name
            )
        numeric = float(value)
        if math.isnan(numeric) or math.isinf(numeric) or numeric < 0:
            raise ValidationException(
                f"{display} không được âm.", field_name
            )
        return int(value) if isinstance(value, int) else float(value)

    @staticmethod
    def _validate_positive(
        value: Any, field_name: str, label: Optional[str] = None
    ) -> Union[int, float]:
        """Ensure a numeric value is finite and > 0 (rejecting booleans)."""
        display = label or field_name
        if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
            raise ValidationException(
                f"{display} phải là số dương.", field_name
            )
        numeric = float(value)
        if math.isnan(numeric) or math.isinf(numeric) or numeric <= 0:
            raise ValidationException(
                f"{display} phải lớn hơn 0.", field_name
            )
        return int(value) if isinstance(value, int) else float(value)

    @staticmethod
    def _validate_binary_flag(
        value: Any, field_name: str, label: Optional[str] = None
    ) -> int:
        """Ensure a flag value is strictly 0 or 1 (rejecting booleans and strings)."""
        display = label or field_name
        if isinstance(value, bool) or not isinstance(value, int) or value not in (0, 1):
            raise ValidationException(
                f"{display} chỉ nhận giá trị 0 hoặc 1.", field_name
            )
        return value

    @staticmethod
    def _validate_enum_value(
        value: Any,
        enum_cls: Type[Enum],
        field_name: str,
        label: Optional[str] = None,
        extra_allowed: Optional[Iterable[str]] = None,
    ) -> str:
        """Ensure a string or Enum member matches an allowed Enum value."""
        display = label or field_name
        candidate = value.value if isinstance(value, enum_cls) else value
        allowed = {str(item.value) for item in enum_cls}
        if extra_allowed is not None:
            allowed.update(str(item) for item in extra_allowed)
        if not isinstance(candidate, str) or candidate not in allowed:
            allowed_str = ", ".join(sorted(allowed))
            raise ValidationException(
                f"{display} không hợp lệ ('{value}'). Giá trị cho phép: {allowed_str}.",
                field_name,
            )
        return candidate

    @staticmethod
    def _validate_optional_non_negative_int(
        value: Any, field_name: str, label: Optional[str] = None
    ) -> Optional[int]:
        """Allow None or an integer >= 0 (rejecting booleans and floats)."""
        if value is None:
            return None
        display = label or field_name
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValidationException(
                f"{display} phải là số nguyên không âm hoặc None.", field_name
            )
        return value

    @classmethod
    def _validate_optional_non_empty(
        cls, value: Any, field_name: str, label: Optional[str] = None
    ) -> Optional[str]:
        """Allow None or a non-empty trimmed string."""
        if value is None:
            return None
        return cls._validate_non_empty(value, field_name, label)

    @staticmethod
    def _validate_optional_text(
        value: Any, field_name: str, label: Optional[str] = None
    ) -> Optional[str]:
        """Allow None or any string (trimmed), rejecting non-string values."""
        if value is None:
            return None
        display = label or field_name
        if not isinstance(value, str):
            raise ValidationException(
                f"{display} phải là chuỗi ký tự hoặc None.", field_name
            )
        return value.strip()

    @staticmethod
    def _validate_optional_date(
        value: Any, field_name: str, label: Optional[str] = None
    ) -> Optional[date]:
        """Allow None or a date/datetime instance."""
        if value is None:
            return None
        display = label or field_name
        if not isinstance(value, date):
            raise ValidationException(
                f"{display} phải là kiểu date/datetime hoặc None.", field_name
            )
        return value

    def to_dict(self) -> Dict[str, Any]:
        """Chuyển đổi thực thể thành dictionary Python qua các public properties."""
        field_names = self.get_model_fields()
        if field_names:
            return {name: getattr(self, name) for name in field_names}
        return {
            k[1:] if k.startswith("_") else k: v
            for k, v in self.__dict__.items()
            if not k.startswith("__")
        }

    @classmethod
    def from_row(cls: Type[T], row: Dict[str, Any]) -> T:
        """Tạo đối tượng Entity từ kết quả truy vấn CSDL (dictionary cursor).

        Tự động chuẩn hóa tên cột để hỗ trợ cả PascalCase và snake_case.

        Args:
            row: Dòng dữ liệu từ MySQL dictionary cursor.

        Returns:
            Đối tượng Entity thuộc lớp con kế thừa.
        """
        return cls._from_row(row)

    @classmethod
    def _from_row(cls: Type[T], row: Dict[str, Any]) -> T:
        """Create a model instance from a row, including inherited fields."""
        if not row:
            raise ValueError(
                f"Không thể khởi tạo {cls.__name__} từ dữ liệu rỗng."
            )

        normalized = {k.lower().replace("_", ""): v for k, v in row.items()}
        kwargs: Dict[str, Any] = {}
        for field_name in cls.get_model_fields():
            norm_field = field_name.lower().replace("_", "")
            if norm_field in normalized:
                kwargs[field_name] = normalized[norm_field]

        return cls(**kwargs)

    def __repr__(self) -> str:
        field_names = self.get_model_fields()
        attrs = ", ".join(f"{name}={getattr(self, name)!r}" for name in field_names)
        return f"{self.__class__.__name__}({attrs})"

    def __eq__(self, other: object) -> bool:
        if type(self) is not type(other):
            return False
        return self.to_dict() == other.to_dict()  # type: ignore[union-attr]
