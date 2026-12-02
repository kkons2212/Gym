"""Domain Entity Notification mapped to database table Notification."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, ClassVar, Optional, Tuple
from uuid import uuid4

from models.base_model import BaseModel


class Notification(BaseModel):
    """Thực thể Thông báo gửi tới hội viên.

    Thuộc tính:
        notification_id: Khóa chính (NOTI001...).
        title: Tiêu đề thông báo.
        message: Nội dung chi tiết.
        is_read: 0 nếu chưa đọc, 1 nếu đã đọc.
        created_at: Thời điểm gửi thông báo.
        username: Mã hội viên nhận thông báo (FK -> User).
    """

    model_fields: ClassVar[Tuple[str, ...]] = (
        "notification_id",
        "username",
        "title",
        "message",
        "is_read",
        "created_at",
    )

    def __init__(
        self,
        notification_id: str,
        username: str,
        title: str,
        message: str,
        is_read: int = 0,
        created_at: Optional[datetime] = None,
    ) -> None:
        self.notification_id = notification_id
        self.username = username
        self.title = title
        self.message = message
        self.is_read = is_read
        self.created_at = created_at

    @property
    def notification_id(self) -> str:
        return self._notification_id

    @notification_id.setter
    def notification_id(self, value: str) -> None:
        self._notification_id = self._validate_non_empty(
            value, "notification_id", "Mã thông báo"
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
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._title = self._validate_non_empty(
            value, "title", "Tiêu đề thông báo"
        )

    @property
    def message(self) -> str:
        return self._message

    @message.setter
    def message(self, value: str) -> None:
        self._message = self._validate_non_empty(
            value, "message", "Nội dung thông báo"
        )

    @property
    def is_read(self) -> int:
        return self._is_read

    @is_read.setter
    def is_read(self, value: int) -> None:
        self._is_read = self._validate_binary_flag(
            value, "is_read", "Trạng thái đã đọc"
        )

    @property
    def created_at(self) -> Optional[datetime]:
        return self._created_at

    @created_at.setter
    def created_at(self, value: Optional[datetime]) -> None:
        self._created_at = self._validate_optional_date(  # type: ignore[assignment]
            value, "created_at", "Thời điểm tạo thông báo"
        )

    def get_notification_id(self) -> str:
        return self.notification_id

    def set_notification_id(self, value: str) -> None:
        self.notification_id = value

    def get_username(self) -> str:
        return self.username

    def set_username(self, value: str) -> None:
        self.username = value

    def get_title(self) -> str:
        return self.title

    def set_title(self, value: str) -> None:
        self.title = value

    def get_message(self) -> str:
        return self.message

    def set_message(self, value: str) -> None:
        self.message = value

    def get_is_read(self) -> int:
        return self.is_read

    def set_is_read(self, value: int) -> None:
        self.is_read = value

    def get_created_at(self) -> Optional[datetime]:
        return self.created_at

    def set_created_at(self, value: Optional[datetime]) -> None:
        self.created_at = value

    @staticmethod
    def format_date_vn(value: Any) -> str:
        """Format date-like values to dd/mm/YYYY for notifications."""
        if hasattr(value, "strftime"):
            return value.strftime("%d/%m/%Y")
        return str(value) if value else "—"

    @classmethod
    def welcome(
        cls,
        username: str,
        plan_name: str,
        qr_code: str,
        notification_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ) -> "Notification":
        """Create the welcome notification for a newly registered member."""
        return cls(
            notification_id=notification_id or f"NOT{uuid4().hex[:6].upper()}",
            username=username,
            title="Chào mừng hội viên mới!",
            message=(
                "Chúc mừng bạn đã kích hoạt thành công "
                f"gói tập '{plan_name}'. "
                f"Mã QR thẻ tập của bạn: {qr_code}"
            ),
            created_at=created_at or datetime.now(),
        )

    @classmethod
    def auto_unfrozen(
        cls,
        username: str,
        freeze_end_date: Any,
        end_date: Any,
        notification_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ) -> "Notification":
        """Create notification when a scheduled freeze automatically reopens."""
        freeze_end_str = cls.format_date_vn(freeze_end_date)
        end_date_str = cls.format_date_vn(end_date)
        return cls(
            notification_id=notification_id or f"NOT{uuid4().hex[:6].upper()}",
            username=username,
            title="Gói tập đã tự động mở lại",
            message=(
                "Gói tập của bạn đã tự động mở lại từ ngày "
                f"{freeze_end_str}. Hạn sử dụng mới: {end_date_str}."
            ),
            created_at=created_at or datetime.now(),
        )

    @classmethod
    def freeze_scheduled(
        cls,
        username: str,
        subscription_id: str,
        freeze_start_date: date,
        freeze_end_date: date,
        new_end_date: Optional[date],
        reason: str,
        notification_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ) -> "Notification":
        """Create notification when a subscription freeze is registered."""
        days_frozen = (freeze_end_date - freeze_start_date).days
        start_str = cls.format_date_vn(freeze_start_date)
        end_str = cls.format_date_vn(freeze_end_date)
        new_end_str = cls.format_date_vn(new_end_date)
        return cls(
            notification_id=notification_id or f"NOT{uuid4().hex[:6].upper()}",
            username=username,
            title="Gói tập đã được đăng ký bảo lưu",
            message=(
                f"Gói tập {subscription_id} đã được đăng ký bảo lưu "
                f"từ {start_str} đến {end_str} ({days_frozen} ngày). "
                f"Tự động mở lại vào ngày {end_str}. "
                f"Hạn mới: {new_end_str}. Lý do: {reason}."
            ),
            created_at=created_at or datetime.now(),
        )

    @classmethod
    def cancelled(
        cls,
        username: str,
        subscription_id: str,
        reason: str,
        notification_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ) -> "Notification":
        """Create notification when a subscription is cancelled."""
        return cls(
            notification_id=notification_id or f"NOT{uuid4().hex[:6].upper()}",
            username=username,
            title="Gói tập đã bị hủy",
            message=f"Gói tập {subscription_id} đã bị hủy. Lý do: {reason}.",
            created_at=created_at or datetime.now(),
        )

    @classmethod
    def renewed_or_upgraded(
        cls,
        username: str,
        mode: str,
        plan_name: str,
        new_end_date: Optional[date],
        invoice_code: str,
        notification_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ) -> "Notification":
        """Create notification when a subscription is renewed or upgraded."""
        end_str = cls.format_date_vn(new_end_date)
        is_renew = (mode or "").strip().upper() == "RENEW"
        title = (
            "Gia hạn gói tập thành công"
            if is_renew
            else "Nâng cấp gói tập thành công"
        )
        action_verb = "gia hạn" if is_renew else "nâng cấp"
        return cls(
            notification_id=notification_id or f"NOT{uuid4().hex[:6].upper()}",
            username=username,
            title=title,
            message=(
                f"Gói tập của bạn đã được {action_verb} sang gói "
                f"'{plan_name}'. Hạn sử dụng mới: {end_str}. "
                f"Mã hóa đơn: {invoice_code}."
            ),
            created_at=created_at or datetime.now(),
        )
