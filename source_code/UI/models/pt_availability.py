"""Domain Entity PtAvailability mapped to database table PTAvailability."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any, ClassVar, Optional, Tuple, Union

from exceptions import ValidationException
from models.base_model import BaseModel


class PtAvailability(BaseModel):
    """Thực thể Lịch rảnh dạy kèm của Huấn luyện viên cá nhân (PT).

    Thuộc tính:
        availability_id: Khóa chính (AV001...).
        pt_id: Mã HLV sở hữu ca rảnh (FK -> User.UserName).
        available_date: Ngày áp dụng ca rảnh.
        start_time: Giờ bắt đầu ca rảnh.
        end_time: Giờ kết thúc ca rảnh.
        is_booked: 1 nếu đã có học viên đặt, 0 nếu còn trống.
    """

    model_fields: ClassVar[Tuple[str, ...]] = (
        "availability_id",
        "pt_id",
        "available_date",
        "start_time",
        "end_time",
        "is_booked",
    )

    def __init__(
        self,
        availability_id: str,
        pt_id: str,
        available_date: Optional[date] = None,
        start_time: Optional[Union[time, timedelta, str]] = None,
        end_time: Optional[Union[time, timedelta, str]] = None,
        is_booked: int = 0,
    ) -> None:
        self.availability_id = availability_id
        self.pt_id = pt_id
        self.available_date = available_date
        self.start_time = start_time
        self.end_time = end_time
        self.is_booked = is_booked

    @staticmethod
    def _validate_optional_time(
        value: Any, field_name: str, label: str
    ) -> Optional[time]:
        """Allow None, datetime.time, non-negative <24h timedelta, or HH:MM[:SS]."""
        if value is None:
            return None
        if isinstance(value, time) and not isinstance(value, datetime):
            return value
        if isinstance(value, timedelta):
            total_seconds = int(value.total_seconds())
            if (
                value.days < 0
                or total_seconds < 0
                or total_seconds >= 86400
                or value.total_seconds() != total_seconds
            ):
                raise ValidationException(
                    f"{label} không hợp lệ ({value}).", field_name
                )
            hours, remainder = divmod(total_seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            return time(hours, minutes, seconds)
        if isinstance(value, str):
            text = value.strip()
            for fmt in ("%H:%M:%S", "%H:%M"):
                try:
                    return datetime.strptime(text, fmt).time()
                except ValueError:
                    continue
            raise ValidationException(
                f"{label} phải có định dạng HH:MM hoặc HH:MM:SS.", field_name
            )
        raise ValidationException(
            f"{label} phải là kiểu time, timedelta, chuỗi HH:MM hoặc None.",
            field_name,
        )

    @property
    def availability_id(self) -> str:
        return self._availability_id

    @availability_id.setter
    def availability_id(self, value: str) -> None:
        self._availability_id = self._validate_non_empty(
            value, "availability_id", "Mã lịch rảnh"
        )

    @property
    def pt_id(self) -> str:
        return self._pt_id

    @pt_id.setter
    def pt_id(self, value: str) -> None:
        self._pt_id = self._validate_non_empty(
            value, "pt_id", "Mã huấn luyện viên"
        )

    @property
    def available_date(self) -> Optional[date]:
        return self._available_date

    @available_date.setter
    def available_date(self, value: Optional[date]) -> None:
        self._available_date = self._validate_optional_date(
            value, "available_date", "Ngày rảnh"
        )

    @property
    def start_time(self) -> Optional[time]:
        return self._start_time

    @start_time.setter
    def start_time(
        self, value: Optional[Union[time, timedelta, str]]
    ) -> None:
        self._start_time = self._validate_optional_time(
            value, "start_time", "Giờ bắt đầu"
        )

    @property
    def end_time(self) -> Optional[time]:
        return self._end_time

    @end_time.setter
    def end_time(
        self, value: Optional[Union[time, timedelta, str]]
    ) -> None:
        self._end_time = self._validate_optional_time(
            value, "end_time", "Giờ kết thúc"
        )

    @property
    def is_booked(self) -> int:
        return self._is_booked

    @is_booked.setter
    def is_booked(self, value: int) -> None:
        self._is_booked = self._validate_binary_flag(
            value, "is_booked", "Trạng thái đã đặt"
        )

    def get_availability_id(self) -> str:
        return self.availability_id

    def set_availability_id(self, value: str) -> None:
        self.availability_id = value

    def get_pt_id(self) -> str:
        return self.pt_id

    def set_pt_id(self, value: str) -> None:
        self.pt_id = value

    def get_available_date(self) -> Optional[date]:
        return self.available_date

    def set_available_date(self, value: Optional[date]) -> None:
        self.available_date = value

    def get_start_time(self) -> Optional[time]:
        return self.start_time

    def set_start_time(
        self, value: Optional[Union[time, timedelta, str]]
    ) -> None:
        self.start_time = value

    def get_end_time(self) -> Optional[time]:
        return self.end_time

    def set_end_time(
        self, value: Optional[Union[time, timedelta, str]]
    ) -> None:
        self.end_time = value

    def get_is_booked(self) -> int:
        return self.is_booked

    def set_is_booked(self, value: int) -> None:
        self.is_booked = value

    def is_available(self) -> bool:
        """Kiểm tra khung giờ rảnh còn trống để đặt lịch hay không."""
        return not bool(self.is_booked)

    def validate_time_range(self) -> bool:
        """Kiểm tra giờ kết thúc có lớn hơn giờ bắt đầu hay không."""
        if self.start_time is None or self.end_time is None:
            return False
        return self.end_time > self.start_time

    def format_time_range(self) -> str:
        """Trả về chuỗi khung giờ dạng HH:MM - HH:MM."""
        if self.start_time is None or self.end_time is None:
            return ""
        return f"{self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')}"
