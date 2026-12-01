"""Domain Entity Notification mapped to database table Notification."""

from __future__ import annotations

from datetime import datetime
from typing import ClassVar, Optional, Tuple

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
