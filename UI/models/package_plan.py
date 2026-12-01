"""Domain Entity PackagePlan mapped to database table PackagePlan."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from models.base_model import BaseModel


@dataclass
class PackagePlan(BaseModel):
    """Thực thể Gói tập niêm yết trong hệ thống phòng tập.

    Thuộc tính:
        plan_id: Mã gói tập (PK).
        name: Tên gói tập (Standard 1M, VIP Platinum...).
        description: Mô tả quyền lợi.
        duration_days: Số ngày có hiệu lực.
        price: Đơn giá niêm yết (VNĐ).
        max_check_in_sessions: Số lượt check-in tối đa (None hoặc 0 = không giới hạn).
        is_pt_included: 1 nếu có kèm HLV, 0 nếu không.
        total_pt_sessions: Số buổi kèm PT nếu có.
        is_active: 1 nếu đang mở bán, 0 nếu tạm ngừng.
    """

    plan_id: str
    name: str
    description: Optional[str] = None
    duration_days: int = 30
    price: float = 0.0
    max_check_in_sessions: Optional[int] = None
    is_pt_included: int = 0
    total_pt_sessions: int = 0
    is_active: int = 1

    def get_plan_id(self) -> str:
        return self.plan_id

    def set_plan_id(self, value: str) -> None:
        self.plan_id = value

    def get_name(self) -> str:
        return self.name

    def set_name(self, value: str) -> None:
        self.name = value

    def get_description(self) -> Optional[str]:
        return self.description

    def set_description(self, value: Optional[str]) -> None:
        self.description = value

    def get_duration_days(self) -> int:
        return self.duration_days

    def set_duration_days(self, value: int) -> None:
        self.duration_days = value

    def get_price(self) -> float:
        return self.price

    def set_price(self, value: float) -> None:
        self.price = value

    def get_max_check_in_sessions(self) -> Optional[int]:
        return self.max_check_in_sessions

    def set_max_check_in_sessions(self, value: Optional[int]) -> None:
        self.max_check_in_sessions = value

    def get_is_pt_included(self) -> int:
        return self.is_pt_included

    def set_is_pt_included(self, value: int) -> None:
        self.is_pt_included = value

    def get_total_pt_sessions(self) -> int:
        return self.total_pt_sessions

    def set_total_pt_sessions(self, value: int) -> None:
        self.total_pt_sessions = value

    def get_is_active(self) -> int:
        return self.is_active

    def set_is_active(self, value: int) -> None:
        self.is_active = value

    def is_available(self) -> bool:
        """Kiểm tra gói tập có đang được kinh doanh mở bán hay không."""
        return bool(self.is_active)
