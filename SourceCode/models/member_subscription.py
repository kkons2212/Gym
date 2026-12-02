"""Domain Entity MemberSubscription mapped to MemberSubscription table."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Any, ClassVar, Dict, Optional, Tuple
from uuid import uuid4

from constants import DenialReason, SubscriptionStatus
from exceptions import ValidationException
from models.base_model import BaseModel

if TYPE_CHECKING:
    from models.package_plan import PackagePlan


class MemberSubscription(BaseModel):
    """Thực thể Thẻ hội viên / Gói đăng ký của hội viên.

    Thuộc tính:
        subscription_id: Mã số định danh thẻ tập (PK).
        qr_code: Chuỗi mã token QR định danh duy nhất (Unique).
        start_date: Ngày kích hoạt gói tập.
        end_date: Ngày hết hạn của gói tập.
        remaining_check_in_sessions: Số lượt điểm danh còn lại
            (None = không giới hạn).
        remaining_pt_sessions: Số buổi PT còn lại.
        freeze_start_date: Ngày bắt đầu bảo lưu (nếu có).
        freeze_end_date: Ngày kết thúc bảo lưu (nếu có).
        status: Trạng thái (ACTIVE, EXPIRED, FROZEN, CANCELLED).
        created_at: Thời điểm tạo bản ghi.
        username: Tên đăng nhập / mã hội viên (FK -> User).
        assigned_pt_id: Mã HLV phụ trách nếu có (FK -> User).
        plan_id: Mã gói tập đã mua (FK -> PackagePlan).
        pt_session_id: Khóa ngoại buổi tập nếu có.
    """

    model_fields: ClassVar[Tuple[str, ...]] = (
        "subscription_id",
        "username",
        "plan_id",
        "qr_code",
        "start_date",
        "end_date",
        "remaining_check_in_sessions",
        "remaining_pt_sessions",
        "freeze_start_date",
        "freeze_end_date",
        "status",
        "created_at",
        "assigned_pt_id",
        "pt_session_id",
    )

    def __init__(
        self,
        subscription_id: str,
        username: str,
        plan_id: str,
        qr_code: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        remaining_check_in_sessions: Optional[int] = None,
        remaining_pt_sessions: Optional[int] = None,
        freeze_start_date: Optional[date] = None,
        freeze_end_date: Optional[date] = None,
        status: str = SubscriptionStatus.ACTIVE.value,
        created_at: Optional[date] = None,
        assigned_pt_id: Optional[str] = None,
        pt_session_id: Optional[str] = None,
    ) -> None:
        self.subscription_id = subscription_id
        self.username = username
        self.plan_id = plan_id
        self.qr_code = qr_code
        self.start_date = start_date
        self.end_date = end_date
        self.remaining_check_in_sessions = remaining_check_in_sessions
        self.remaining_pt_sessions = remaining_pt_sessions
        self.freeze_start_date = freeze_start_date
        self.freeze_end_date = freeze_end_date
        self.status = status
        self.created_at = created_at
        self.assigned_pt_id = assigned_pt_id
        self.pt_session_id = pt_session_id

    @property
    def subscription_id(self) -> str:
        return self._subscription_id

    @subscription_id.setter
    def subscription_id(self, value: str) -> None:
        self._subscription_id = self._validate_non_empty(
            value, "subscription_id", "Mã thẻ hội viên"
        )

    @property
    def username(self) -> str:
        return self._username

    @username.setter
    def username(self, value: str) -> None:
        self._username = self._validate_non_empty(
            value, "username", "Tên đăng nhập"
        )

    @property
    def plan_id(self) -> str:
        return self._plan_id

    @plan_id.setter
    def plan_id(self, value: str) -> None:
        self._plan_id = self._validate_non_empty(
            value, "plan_id", "Mã gói tập"
        )

    @property
    def qr_code(self) -> Optional[str]:
        return self._qr_code

    @qr_code.setter
    def qr_code(self, value: Optional[str]) -> None:
        self._qr_code = self._validate_optional_non_empty(
            value, "qr_code", "Mã QR"
        )

    @property
    def start_date(self) -> Optional[date]:
        return self._start_date

    @start_date.setter
    def start_date(self, value: Optional[date]) -> None:
        self._start_date = self._validate_optional_date(
            value, "start_date", "Ngày bắt đầu"
        )

    @property
    def end_date(self) -> Optional[date]:
        return self._end_date

    @end_date.setter
    def end_date(self, value: Optional[date]) -> None:
        self._end_date = self._validate_optional_date(
            value, "end_date", "Ngày kết thúc"
        )

    @property
    def remaining_check_in_sessions(self) -> Optional[int]:
        return self._remaining_check_in_sessions

    @remaining_check_in_sessions.setter
    def remaining_check_in_sessions(self, value: Optional[int]) -> None:
        self._remaining_check_in_sessions = (
            self._validate_optional_non_negative_int(
                value, "remaining_check_in_sessions", "Số lượt check-in còn lại"
            )
        )

    @property
    def remaining_pt_sessions(self) -> Optional[int]:
        return self._remaining_pt_sessions

    @remaining_pt_sessions.setter
    def remaining_pt_sessions(self, value: Optional[int]) -> None:
        self._remaining_pt_sessions = self._validate_optional_non_negative_int(
            value, "remaining_pt_sessions", "Số buổi PT còn lại"
        )

    @property
    def freeze_start_date(self) -> Optional[date]:
        return self._freeze_start_date

    @freeze_start_date.setter
    def freeze_start_date(self, value: Optional[date]) -> None:
        self._freeze_start_date = self._validate_optional_date(
            value, "freeze_start_date", "Ngày bắt đầu bảo lưu"
        )

    @property
    def freeze_end_date(self) -> Optional[date]:
        return self._freeze_end_date

    @freeze_end_date.setter
    def freeze_end_date(self, value: Optional[date]) -> None:
        self._freeze_end_date = self._validate_optional_date(
            value, "freeze_end_date", "Ngày kết thúc bảo lưu"
        )

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = self._validate_enum_value(
            value, SubscriptionStatus, "status", "Trạng thái thẻ"
        )

    @property
    def created_at(self) -> Optional[date]:
        return self._created_at

    @created_at.setter
    def created_at(self, value: Optional[date]) -> None:
        self._created_at = self._validate_optional_date(
            value, "created_at", "Ngày tạo"
        )

    @property
    def assigned_pt_id(self) -> Optional[str]:
        return self._assigned_pt_id

    @assigned_pt_id.setter
    def assigned_pt_id(self, value: Optional[str]) -> None:
        self._assigned_pt_id = self._validate_optional_non_empty(
            value, "assigned_pt_id", "Mã HLV phụ trách"
        )

    @property
    def pt_session_id(self) -> Optional[str]:
        return self._pt_session_id

    @pt_session_id.setter
    def pt_session_id(self, value: Optional[str]) -> None:
        self._pt_session_id = self._validate_optional_non_empty(
            value, "pt_session_id", "Mã buổi tập PT"
        )

    def get_subscription_id(self) -> str:
        return self.subscription_id

    def set_subscription_id(self, value: str) -> None:
        self.subscription_id = value

    def get_username(self) -> str:
        return self.username

    def set_username(self, value: str) -> None:
        self.username = value

    def get_plan_id(self) -> str:
        return self.plan_id

    def set_plan_id(self, value: str) -> None:
        self.plan_id = value

    def get_qr_code(self) -> Optional[str]:
        return self.qr_code

    def set_qr_code(self, value: Optional[str]) -> None:
        self.qr_code = value

    def get_start_date(self) -> Optional[date]:
        return self.start_date

    def set_start_date(self, value: Optional[date]) -> None:
        self.start_date = value

    def get_end_date(self) -> Optional[date]:
        return self.end_date

    def set_end_date(self, value: Optional[date]) -> None:
        self.end_date = value

    def get_remaining_check_in_sessions(self) -> Optional[int]:
        return self.remaining_check_in_sessions

    def set_remaining_check_in_sessions(self, value: Optional[int]) -> None:
        self.remaining_check_in_sessions = value

    def get_remaining_pt_sessions(self) -> Optional[int]:
        return self.remaining_pt_sessions

    def set_remaining_pt_sessions(self, value: Optional[int]) -> None:
        self.remaining_pt_sessions = value

    def get_freeze_start_date(self) -> Optional[date]:
        return self.freeze_start_date

    def set_freeze_start_date(self, value: Optional[date]) -> None:
        self.freeze_start_date = value

    def get_freeze_end_date(self) -> Optional[date]:
        return self.freeze_end_date

    def set_freeze_end_date(self, value: Optional[date]) -> None:
        self.freeze_end_date = value

    def get_status(self) -> str:
        return self.status

    def set_status(self, value: str) -> None:
        self.status = value

    def get_created_at(self) -> Optional[date]:
        return self.created_at

    def set_created_at(self, value: Optional[date]) -> None:
        self.created_at = value

    def get_assigned_pt_id(self) -> Optional[str]:
        return self.assigned_pt_id

    def set_assigned_pt_id(self, value: Optional[str]) -> None:
        self.assigned_pt_id = value

    def get_pt_session_id(self) -> Optional[str]:
        return self.pt_session_id

    def set_pt_session_id(self, value: Optional[str]) -> None:
        self.pt_session_id = value

    def is_eligible_for_checkin(
        self, target_date: Optional[date] = None
    ) -> Tuple[bool, str]:
        """Kiểm tra điều kiện hợp lệ để hội viên được check-in vào phòng tập.

        Áp dụng Guard Clauses theo UC03.1 & UC03.2.

        Args:
            target_date: Ngày cần kiểm tra (mặc định: ngày hiện tại).

        Returns:
            Tuple[bool, str]: (Đủ điều kiện: True/False, Thông điệp/Lý do).
        """
        check_date = target_date or date.today()

        # 1. Guard clause: Trạng thái thẻ phải là ACTIVE
        if self.status != SubscriptionStatus.ACTIVE.value:
            if self.status == SubscriptionStatus.FROZEN.value:
                if self.freeze_end_date:
                    end_str = self.freeze_end_date.strftime("%d/%m/%Y")
                    return (
                        False,
                        f"Thẻ hội viên đang bảo lưu đến ngày {end_str}.",
                    )
                return False, "Thẻ hội viên đang trong thời gian bảo lưu."
            if self.status == SubscriptionStatus.EXPIRED.value:
                return False, DenialReason.EXPIRED.value
            if self.status == SubscriptionStatus.CANCELLED.value:
                return False, "Thẻ hội viên đã bị hủy bỏ."
            return False, DenialReason.NOT_ACTIVE.value

        # 2. Guard clause: Kiểm tra ngày bắt đầu hiệu lực
        if self.start_date and self.start_date > check_date:
            start_str = self.start_date.strftime("%d/%m/%Y")
            return (
                False,
                f"Gói tập chưa đến ngày hiệu lực (bắt đầu từ {start_str}).",
            )

        # 3. Guard clause: Kiểm tra thời hạn kết thúc
        if self.end_date and self.end_date < check_date:
            return False, DenialReason.EXPIRED.value

        # 4. Guard clause: Kiểm tra số buổi còn lại nếu gói có giới hạn
        if self.remaining_check_in_sessions is not None:
            if self.remaining_check_in_sessions <= 0:
                return False, DenialReason.OUT_OF_SESSIONS.value

        return True, "Hợp lệ"

    @classmethod
    def create_for_plan(
        cls,
        username: str,
        plan: "PackagePlan",
        start_date: Optional[date] = None,
        assigned_pt_id: Optional[str] = None,
        subscription_id: Optional[str] = None,
        qr_code: Optional[str] = None,
        created_at: Optional[date] = None,
    ) -> "MemberSubscription":
        """Create a new ACTIVE subscription initialized from a PackagePlan."""
        today_ref = created_at or date.today()
        effective_start = start_date or today_ref
        end_date = plan.calculate_end_date(effective_start)
        remaining_checkins = plan.get_max_check_in_sessions()
        remaining_pts = (
            plan.get_total_pt_sessions() if plan.get_is_pt_included() else 0
        )
        sub_id = subscription_id or f"SUB{uuid4().hex[:6].upper()}"
        qr_token = qr_code or f"GYM-QR-{username}-{uuid4().hex[:8].upper()}"
        return cls(
            subscription_id=sub_id,
            username=username,
            plan_id=plan.get_plan_id(),
            qr_code=qr_token,
            start_date=effective_start,
            end_date=end_date,
            remaining_check_in_sessions=remaining_checkins,
            remaining_pt_sessions=remaining_pts,
            status=SubscriptionStatus.ACTIVE.value,
            created_at=today_ref,
            assigned_pt_id=assigned_pt_id,
        )

    def apply_freeze(
        self,
        freeze_start_date: date,
        freeze_end_date: date,
        reason: str,
        today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Validate and apply a freeze window onto this subscription."""
        if self.status != SubscriptionStatus.ACTIVE.value:
            raise ValidationException(
                "Chỉ có thể bảo lưu gói tập đang hoạt động.",
                "subscription_id",
            )
        if (
            self.freeze_start_date is not None
            and self.freeze_end_date is not None
        ):
            raise ValidationException(
                "Gói tập này đã có lịch bảo lưu.", "subscription_id"
            )

        ref_today = today or date.today()
        if freeze_start_date < ref_today:
            raise ValidationException(
                "Ngày bắt đầu nghỉ không được nằm trong quá khứ.",
                "freeze_start_date",
            )
        if freeze_end_date <= freeze_start_date:
            raise ValidationException(
                "Ngày tập lại phải sau ngày bắt đầu nghỉ ít nhất 1 ngày.",
                "freeze_end_date",
            )

        clean_reason = (reason or "").strip()
        if len(clean_reason) < 3:
            raise ValidationException(
                "Vui lòng nhập lý do bảo lưu gói tập (tối thiểu 3 ký tự).",
                "reason",
            )

        days_frozen = (freeze_end_date - freeze_start_date).days
        new_end_date = (
            self.end_date + timedelta(days=days_frozen)
            if self.end_date
            else None
        )
        new_status = (
            SubscriptionStatus.FROZEN.value
            if freeze_start_date <= ref_today
            else SubscriptionStatus.ACTIVE.value
        )

        self.set_freeze_start_date(freeze_start_date)
        self.set_freeze_end_date(freeze_end_date)
        self.set_end_date(new_end_date)
        self.set_status(new_status)

        return {
            "subscription_id": self.subscription_id,
            "status": new_status,
            "days_frozen": days_frozen,
            "freeze_start_date": freeze_start_date,
            "freeze_end_date": freeze_end_date,
            "new_end_date": new_end_date,
            "reason": clean_reason,
        }

    def cancel(self, reason: str) -> str:
        """Validate cancellation reason and transition status to CANCELLED."""
        if self.status not in (
            SubscriptionStatus.ACTIVE.value,
            SubscriptionStatus.FROZEN.value,
        ):
            raise ValidationException(
                "Chỉ có thể hủy gói tập đang hoạt động hoặc đang bảo lưu.",
                "subscription_id",
            )

        clean_reason = (reason or "").strip()
        if len(clean_reason) < 10:
            raise ValidationException(
                "Vui lòng nhập lý do hủy gói (tối thiểu 10 ký tự).",
                "reason",
            )

        self.set_status(SubscriptionStatus.CANCELLED.value)
        return clean_reason

    def ensure_renewable_or_upgradable(self) -> None:
        """Verify subscription status allows renewal or upgrade."""
        if self.status == SubscriptionStatus.FROZEN.value:
            raise ValidationException(
                "Thẻ đang trong thời gian bảo lưu. "
                "Không thể gia hạn/nâng cấp lúc này.",
                "subscription_id",
            )
        if self.status == SubscriptionStatus.CANCELLED.value:
            raise ValidationException(
                "Gói tập đã bị hủy, không đủ điều kiện gia hạn/nâng cấp. "
                "Vui lòng chuyển sang đăng ký gói mới.",
                "subscription_id",
            )
        if self.status not in (
            SubscriptionStatus.ACTIVE.value,
            SubscriptionStatus.EXPIRED.value,
        ):
            raise ValidationException(
                "Trạng thái thẻ không hợp lệ. Vui lòng đăng ký gói mới.",
                "subscription_id",
            )

    def apply_renew_or_upgrade(self, quote: Dict[str, Any]) -> None:
        """Apply a computed renewal or upgrade quote onto this subscription."""
        target_plan = quote["target_plan"]
        self.set_plan_id(target_plan.get_plan_id())
        self.set_start_date(quote["new_start_date"])
        self.set_end_date(quote["new_end_date"])
        self.set_remaining_check_in_sessions(
            quote["remaining_check_in_sessions"]
        )
        self.set_remaining_pt_sessions(quote["remaining_pt_sessions"])
        self.set_status(SubscriptionStatus.ACTIVE.value)

    def classify_denial_code(self, reason: str) -> str:
        """Classify a check-in denial into a machine-readable status code."""
        if self.status == SubscriptionStatus.FROZEN.value:
            return "FROZEN"
        if (
            reason == DenialReason.NOT_STARTED.value
            or "chưa đến ngày hiệu lực" in reason.casefold()
        ):
            return "NOT_STARTED"
        if (
            self.status == SubscriptionStatus.EXPIRED.value
            or reason == DenialReason.EXPIRED.value
        ):
            return "EXPIRED"
        if self.status == SubscriptionStatus.CANCELLED.value:
            return "CANCELLED"
        if reason == DenialReason.OUT_OF_SESSIONS.value:
            return "OUT_OF_SESSIONS"
        if reason == DenialReason.USER_LOCKED.value:
            return "USER_LOCKED"
        return "DENIED"
