"""Domain Entity CheckInLog mapped to database table CheckInLog."""

from __future__ import annotations

from datetime import datetime
from typing import ClassVar, Optional, Tuple
from uuid import uuid4

from constants import CheckInStatus
from models.base_model import BaseModel


class CheckInLog(BaseModel):
    """Thực thể Nhật ký điểm danh của hội viên vào phòng tập.

    Thuộc tính:
        check_in_id: Khóa chính (CK001...).
        check_in_at: Thời điểm quẹt thẻ/nhập mã.
        status: SUCCESS hoặc DENIED.
        denial_reason: Lý do từ chối nếu status = DENIED.
        subscription_id: Thẻ tập được sử dụng (FK -> MemberSubscription).
        verified_by_admin_id: Quản trị viên trực quầy xác nhận.
        username: Mã hội viên (FK -> User).
    """

    model_fields: ClassVar[Tuple[str, ...]] = (
        "check_in_id",
        "username",
        "check_in_at",
        "status",
        "denial_reason",
        "subscription_id",
        "verified_by_admin_id",
    )

    def __init__(
        self,
        check_in_id: str,
        username: str,
        check_in_at: Optional[datetime] = None,
        status: str = CheckInStatus.SUCCESS.value,
        denial_reason: Optional[str] = None,
        subscription_id: Optional[str] = None,
        verified_by_admin_id: Optional[str] = None,
    ) -> None:
        self.check_in_id = check_in_id
        self.username = username
        self.check_in_at = check_in_at
        self.status = status
        self.denial_reason = denial_reason
        self.subscription_id = subscription_id
        self.verified_by_admin_id = verified_by_admin_id

    @property
    def check_in_id(self) -> str:
        return self._check_in_id

    @check_in_id.setter
    def check_in_id(self, value: str) -> None:
        self._check_in_id = self._validate_non_empty(
            value, "check_in_id", "Mã điểm danh"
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
    def check_in_at(self) -> Optional[datetime]:
        return self._check_in_at

    @check_in_at.setter
    def check_in_at(self, value: Optional[datetime]) -> None:
        self._check_in_at = self._validate_optional_date(  # type: ignore[assignment]
            value, "check_in_at", "Thời điểm điểm danh"
        )

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = self._validate_enum_value(
            value, CheckInStatus, "status", "Trạng thái điểm danh"
        )

    @property
    def denial_reason(self) -> Optional[str]:
        return self._denial_reason

    @denial_reason.setter
    def denial_reason(self, value: Optional[str]) -> None:
        self._denial_reason = self._validate_optional_text(
            value, "denial_reason", "Lý do từ chối"
        )

    @property
    def subscription_id(self) -> Optional[str]:
        return self._subscription_id

    @subscription_id.setter
    def subscription_id(self, value: Optional[str]) -> None:
        self._subscription_id = self._validate_optional_non_empty(
            value, "subscription_id", "Mã thẻ hội viên"
        )

    @property
    def verified_by_admin_id(self) -> Optional[str]:
        return self._verified_by_admin_id

    @verified_by_admin_id.setter
    def verified_by_admin_id(self, value: Optional[str]) -> None:
        self._verified_by_admin_id = self._validate_optional_non_empty(
            value, "verified_by_admin_id", "Mã quản trị viên xác nhận"
        )

    def get_check_in_id(self) -> str:
        return self.check_in_id

    def set_check_in_id(self, value: str) -> None:
        self.check_in_id = value

    def get_username(self) -> str:
        return self.username

    def set_username(self, value: str) -> None:
        self.username = value

    def get_check_in_at(self) -> Optional[datetime]:
        return self.check_in_at

    def set_check_in_at(self, value: Optional[datetime]) -> None:
        self.check_in_at = value

    def get_status(self) -> str:
        return self.status

    def set_status(self, value: str) -> None:
        self.status = value

    def get_denial_reason(self) -> Optional[str]:
        return self.denial_reason

    def set_denial_reason(self, value: Optional[str]) -> None:
        self.denial_reason = value

    def get_subscription_id(self) -> Optional[str]:
        return self.subscription_id

    def set_subscription_id(self, value: Optional[str]) -> None:
        self.subscription_id = value

    def get_verified_by_admin_id(self) -> Optional[str]:
        return self.verified_by_admin_id

    def set_verified_by_admin_id(self, value: Optional[str]) -> None:
        self.verified_by_admin_id = value

    def is_success(self) -> bool:
        """Kiểm tra lượt điểm danh có thành công hay không."""
        return self.status == CheckInStatus.SUCCESS.value

    @classmethod
    def create_success(
        cls,
        username: str,
        subscription_id: Optional[str],
        verified_by_admin_id: Optional[str] = None,
        check_in_at: Optional[datetime] = None,
        check_in_id: Optional[str] = None,
    ) -> "CheckInLog":
        """Factory creating a SUCCESS check-in log entry."""
        return cls(
            check_in_id=check_in_id or f"CK{uuid4().hex[:6].upper()}",
            username=username,
            check_in_at=check_in_at or datetime.now(),
            status=CheckInStatus.SUCCESS.value,
            denial_reason=None,
            subscription_id=subscription_id,
            verified_by_admin_id=verified_by_admin_id,
        )

    @classmethod
    def create_denied(
        cls,
        username: str,
        reason: str,
        subscription_id: Optional[str] = None,
        verified_by_admin_id: Optional[str] = None,
        check_in_at: Optional[datetime] = None,
        check_in_id: Optional[str] = None,
    ) -> "CheckInLog":
        """Factory creating a DENIED check-in log entry."""
        return cls(
            check_in_id=check_in_id or f"CK{uuid4().hex[:6].upper()}",
            username=username,
            check_in_at=check_in_at or datetime.now(),
            status=CheckInStatus.DENIED.value,
            denial_reason=reason,
            subscription_id=subscription_id,
            verified_by_admin_id=verified_by_admin_id,
        )
