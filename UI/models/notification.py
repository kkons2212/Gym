"""Domain Entity Notification mapped to database table Notification."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from models.base_model import BaseModel


@dataclass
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

    notification_id: str
    username: str
    title: str
    message: str
    is_read: int = 0
    created_at: Optional[datetime] = None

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
