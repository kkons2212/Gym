"""Domain Entity CheckInLog mapped to database table CheckInLog."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from constants import CheckInStatus
from models.base_model import BaseModel


@dataclass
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

    check_in_id: str
    username: str
    check_in_at: Optional[datetime] = None
    status: str = CheckInStatus.SUCCESS.value
    denial_reason: Optional[str] = None
    subscription_id: Optional[str] = None
    verified_by_admin_id: Optional[str] = None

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
