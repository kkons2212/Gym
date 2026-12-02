"""Domain Entity PackagePlan mapped to database table PackagePlan."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Any, ClassVar, Dict, Optional, Tuple

from constants import TransactionType
from exceptions import PackageNotFoundException, ValidationException
from models.base_model import BaseModel

if TYPE_CHECKING:
    from models.member_subscription import MemberSubscription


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

    model_fields: ClassVar[Tuple[str, ...]] = (
        "plan_id",
        "name",
        "description",
        "duration_days",
        "price",
        "max_check_in_sessions",
        "is_pt_included",
        "total_pt_sessions",
        "is_active",
    )

    def __init__(
        self,
        plan_id: str,
        name: str,
        description: Optional[str] = None,
        duration_days: int = 30,
        price: float = 0.0,
        max_check_in_sessions: Optional[int] = None,
        is_pt_included: int = 0,
        total_pt_sessions: int = 0,
        is_active: int = 1,
    ) -> None:
        self.plan_id = plan_id
        self.name = name
        self.description = description
        self.duration_days = duration_days
        self.price = price
        self.max_check_in_sessions = max_check_in_sessions
        self.is_pt_included = is_pt_included
        self.total_pt_sessions = total_pt_sessions
        self.is_active = is_active

    @property
    def plan_id(self) -> str:
        return self._plan_id

    @plan_id.setter
    def plan_id(self, value: str) -> None:
        self._plan_id = self._validate_non_empty(
            value, "plan_id", "Mã gói tập"
        )

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = self._validate_non_empty(value, "name", "Tên gói tập")

    @property
    def description(self) -> Optional[str]:
        return self._description

    @description.setter
    def description(self, value: Optional[str]) -> None:
        self._description = self._validate_optional_text(
            value, "description", "Mô tả gói tập"
        )

    @property
    def duration_days(self) -> int:
        return self._duration_days

    @duration_days.setter
    def duration_days(self, value: int) -> None:
        validated = self._validate_positive(
            value, "duration_days", "Số ngày hiệu lực"
        )
        if not isinstance(validated, int):
            raise ValidationException(
                "Số ngày hiệu lực phải là số nguyên dương.", "duration_days"
            )
        self._duration_days = validated

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        self._price = float(
            self._validate_non_negative(value, "price", "Đơn giá")
        )

    @property
    def max_check_in_sessions(self) -> Optional[int]:
        return self._max_check_in_sessions

    @max_check_in_sessions.setter
    def max_check_in_sessions(self, value: Optional[int]) -> None:
        self._max_check_in_sessions = self._validate_optional_non_negative_int(
            value, "max_check_in_sessions", "Số lượt check-in tối đa"
        )

    @property
    def is_pt_included(self) -> int:
        return self._is_pt_included

    @is_pt_included.setter
    def is_pt_included(self, value: int) -> None:
        self._is_pt_included = self._validate_binary_flag(
            value, "is_pt_included", "Cờ kèm PT"
        )

    @property
    def total_pt_sessions(self) -> int:
        return self._total_pt_sessions

    @total_pt_sessions.setter
    def total_pt_sessions(self, value: int) -> None:
        validated = self._validate_non_negative(
            value, "total_pt_sessions", "Tổng số buổi PT"
        )
        if not isinstance(validated, int):
            raise ValidationException(
                "Tổng số buổi PT phải là số nguyên không âm.",
                "total_pt_sessions",
            )
        self._total_pt_sessions = validated

    @property
    def is_active(self) -> int:
        return self._is_active

    @is_active.setter
    def is_active(self, value: int) -> None:
        self._is_active = self._validate_binary_flag(
            value, "is_active", "Trạng thái mở bán"
        )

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

    def calculate_end_date(self, start_date: date) -> date:
        """Compute subscription expiration date from start_date and plan duration."""
        return start_date + timedelta(days=self.duration_days)

    def calculate_renew_quote(
        self,
        subscription: "MemberSubscription",
        months: int = 1,
        ref_today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Compute renewal quote, new dates, and session allocations."""
        if not self.is_available():
            raise ValidationException(
                "Gói tập hiện tại đã ngừng kinh doanh, không hỗ trợ "
                "gia hạn. Vui lòng chọn nâng cấp hoặc đăng ký gói mới.",
                "plan_id",
            )
        if (
            not isinstance(months, int)
            or isinstance(months, bool)
            or not (1 <= months <= 24)
        ):
            raise ValidationException(
                "Số tháng gia hạn phải từ 1 đến 24 tháng.", "months"
            )

        today_ref = ref_today or date.today()
        added_days = months * 30
        sub_end = subscription.get_end_date()
        base_date = (
            sub_end if (sub_end and sub_end >= today_ref) else today_ref
        )
        new_end_date = base_date + timedelta(days=added_days)
        if new_end_date > today_ref + timedelta(days=365 * 3):
            raise ValidationException(
                "Thời hạn sau gia hạn vượt quá giới hạn tối đa (3 năm). "
                "Vui lòng đăng ký gói mới sau khi hết hạn.",
                "months",
            )

        duration = self.duration_days if self.duration_days > 0 else 30
        amount = int(round(float(self.price) * added_days / duration))
        new_start_date = subscription.get_start_date() or today_ref

        if (
            self.max_check_in_sessions is not None
            and self.max_check_in_sessions > 0
        ):
            added_checkins = max(
                1,
                round(self.max_check_in_sessions * added_days / duration),
            )
            new_checkins: Optional[int] = (
                subscription.get_remaining_check_in_sessions() or 0
            ) + added_checkins
        else:
            new_checkins = subscription.get_remaining_check_in_sessions()

        if self.is_pt_included and self.total_pt_sessions > 0:
            added_pts = max(
                1,
                round(self.total_pt_sessions * added_days / duration),
            )
            new_pts = (
                subscription.get_remaining_pt_sessions() or 0
            ) + added_pts
        else:
            new_pts = subscription.get_remaining_pt_sessions() or 0

        return {
            "mode": "RENEW",
            "transaction_type": TransactionType.RENEWAL.value,
            "target_plan": self,
            "current_plan": self,
            "amount": amount,
            "unused_value": 0,
            "added_days": added_days,
            "new_start_date": new_start_date,
            "new_end_date": new_end_date,
            "remaining_check_in_sessions": new_checkins,
            "remaining_pt_sessions": new_pts,
            "explanation": (
                f"Gia hạn {months} tháng ({added_days} ngày) gói {self.name}"
            ),
        }

    def calculate_upgrade_quote(
        self,
        subscription: "MemberSubscription",
        target_plan: Optional["PackagePlan"],
        requested_plan_id: str = "",
        ref_today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Compute upgrade quote deducting unused value of the current plan."""
        if not target_plan or not target_plan.is_available():
            raise PackageNotFoundException(requested_plan_id or "")
        if (
            target_plan.get_plan_id() == self.plan_id
            or float(target_plan.get_price()) <= float(self.price)
        ):
            raise ValidationException(
                "Vui lòng chọn gói tập mới có mức giá cao hơn "
                "gói hiện tại để nâng cấp.",
                "new_plan_id",
            )

        today_ref = ref_today or date.today()
        duration = self.duration_days if self.duration_days > 0 else 30
        sub_end = subscription.get_end_date()
        if sub_end and sub_end >= today_ref:
            remaining_days = max(0, (sub_end - today_ref).days)
            unused_value = int(
                round(
                    float(self.price)
                    * min(remaining_days, duration)
                    / duration
                )
            )
        else:
            remaining_days = 0
            unused_value = 0

        amount = max(
            0, int(round(float(target_plan.get_price()) - unused_value))
        )
        new_start_date = today_ref
        new_end_date = target_plan.calculate_end_date(today_ref)
        new_checkins = target_plan.get_max_check_in_sessions()
        new_pts = (
            target_plan.get_total_pt_sessions()
            if target_plan.get_is_pt_included()
            else 0
        )

        return {
            "mode": "UPGRADE",
            "transaction_type": TransactionType.UPGRADE.value,
            "target_plan": target_plan,
            "current_plan": self,
            "amount": amount,
            "unused_value": unused_value,
            "added_days": target_plan.get_duration_days(),
            "new_start_date": new_start_date,
            "new_end_date": new_end_date,
            "remaining_check_in_sessions": new_checkins,
            "remaining_pt_sessions": new_pts,
            "explanation": (
                f"Giá gói mới ({int(target_plan.get_price()):,} đ) - "
                f"Giá trị còn lại ({unused_value:,} đ / "
                f"{remaining_days} ngày)"
            ),
        }
