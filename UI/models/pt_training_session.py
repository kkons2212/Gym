"""Domain Entity PtTrainingSession mapped to table PTTrainingSession."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Optional, Tuple

from exceptions import ValidationException
from models.base_model import BaseModel


class PtTrainingSession(BaseModel):
    """Thực thể Ca tập 1-1 giữa Hội viên và Huấn luyện viên cá nhân (PT).

    Thuộc tính:
        pt_session_id: Khóa chính (SES001...).
        member_id: Mã hội viên (FK -> User.UserName).
        pt_id: Mã HLV phụ trách (FK -> User.UserName).
        availability_id: Mã khung giờ rảnh liên kết (FK -> PTAvailability).
        session_start_time: Thời điểm bắt đầu buổi tập.
        session_end_time: Thời điểm kết thúc buổi tập.
        status: Trạng thái buổi tập (Đã xác nhận, Đã hoàn thành, Hoàn tất...).
        workout_notes: Ghi chú giáo án / nội dung buổi tập.
        rating_stars: Điểm đánh giá sao (1-5).
        review_comment: Nhận xét của hội viên.
        completed_at: Thời điểm hoàn tất buổi tập.
    """

    model_fields: ClassVar[Tuple[str, ...]] = (
        "pt_session_id",
        "member_id",
        "pt_id",
        "availability_id",
        "session_start_time",
        "session_end_time",
        "status",
        "workout_notes",
        "rating_stars",
        "review_comment",
        "completed_at",
    )

    def __init__(
        self,
        pt_session_id: str,
        member_id: str,
        pt_id: str,
        availability_id: Optional[str] = None,
        session_start_time: Optional[datetime] = None,
        session_end_time: Optional[datetime] = None,
        status: Optional[str] = None,
        workout_notes: Optional[str] = None,
        rating_stars: Optional[int] = None,
        review_comment: Optional[str] = None,
        completed_at: Optional[datetime] = None,
    ) -> None:
        self.pt_session_id = pt_session_id
        self.member_id = member_id
        self.pt_id = pt_id
        self.availability_id = availability_id
        self.session_start_time = session_start_time
        self.session_end_time = session_end_time
        self.status = status
        self.workout_notes = workout_notes
        self.rating_stars = rating_stars
        self.review_comment = review_comment
        self.completed_at = completed_at

    @staticmethod
    def _validate_optional_rating(value: Any) -> Optional[int]:
        """Allow None or an integer star rating in [1, 5] (rejecting bool)."""
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValidationException(
                "Số sao đánh giá phải là số nguyên từ 1 đến 5 hoặc None.",
                "rating_stars",
            )
        if value < 1 or value > 5:
            raise ValidationException(
                "Số sao đánh giá phải nằm trong khoảng từ 1 đến 5.",
                "rating_stars",
            )
        return value

    @property
    def pt_session_id(self) -> str:
        return self._pt_session_id

    @pt_session_id.setter
    def pt_session_id(self, value: str) -> None:
        self._pt_session_id = self._validate_non_empty(
            value, "pt_session_id", "Mã buổi tập PT"
        )

    @property
    def member_id(self) -> str:
        return self._member_id

    @member_id.setter
    def member_id(self, value: str) -> None:
        self._member_id = self._validate_non_empty(
            value, "member_id", "Mã hội viên"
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
    def availability_id(self) -> Optional[str]:
        return self._availability_id

    @availability_id.setter
    def availability_id(self, value: Optional[str]) -> None:
        self._availability_id = self._validate_optional_non_empty(
            value, "availability_id", "Mã lịch rảnh"
        )

    @property
    def session_start_time(self) -> Optional[datetime]:
        return self._session_start_time

    @session_start_time.setter
    def session_start_time(self, value: Optional[datetime]) -> None:
        self._session_start_time = self._validate_optional_date(  # type: ignore[assignment]
            value, "session_start_time", "Thời gian bắt đầu buổi tập"
        )

    @property
    def session_end_time(self) -> Optional[datetime]:
        return self._session_end_time

    @session_end_time.setter
    def session_end_time(self, value: Optional[datetime]) -> None:
        self._session_end_time = self._validate_optional_date(  # type: ignore[assignment]
            value, "session_end_time", "Thời gian kết thúc buổi tập"
        )

    @property
    def status(self) -> Optional[str]:
        return self._status

    @status.setter
    def status(self, value: Optional[str]) -> None:
        self._status = self._validate_optional_non_empty(
            value, "status", "Trạng thái buổi tập"
        )

    @property
    def workout_notes(self) -> Optional[str]:
        return self._workout_notes

    @workout_notes.setter
    def workout_notes(self, value: Optional[str]) -> None:
        self._workout_notes = self._validate_optional_text(
            value, "workout_notes", "Ghi chú buổi tập"
        )

    @property
    def rating_stars(self) -> Optional[int]:
        return self._rating_stars

    @rating_stars.setter
    def rating_stars(self, value: Optional[int]) -> None:
        self._rating_stars = self._validate_optional_rating(value)

    @property
    def review_comment(self) -> Optional[str]:
        return self._review_comment

    @review_comment.setter
    def review_comment(self, value: Optional[str]) -> None:
        self._review_comment = self._validate_optional_text(
            value, "review_comment", "Nhận xét đánh giá"
        )

    @property
    def completed_at(self) -> Optional[datetime]:
        return self._completed_at

    @completed_at.setter
    def completed_at(self, value: Optional[datetime]) -> None:
        self._completed_at = self._validate_optional_date(  # type: ignore[assignment]
            value, "completed_at", "Thời điểm hoàn tất"
        )

    def get_pt_session_id(self) -> str:
        return self.pt_session_id

    def set_pt_session_id(self, value: str) -> None:
        self.pt_session_id = value

    def get_member_id(self) -> str:
        return self.member_id

    def set_member_id(self, value: str) -> None:
        self.member_id = value

    def get_pt_id(self) -> str:
        return self.pt_id

    def set_pt_id(self, value: str) -> None:
        self.pt_id = value

    def get_availability_id(self) -> Optional[str]:
        return self.availability_id

    def set_availability_id(self, value: Optional[str]) -> None:
        self.availability_id = value

    def get_session_start_time(self) -> Optional[datetime]:
        return self.session_start_time

    def set_session_start_time(self, value: Optional[datetime]) -> None:
        self.session_start_time = value

    def get_session_end_time(self) -> Optional[datetime]:
        return self.session_end_time

    def set_session_end_time(self, value: Optional[datetime]) -> None:
        self.session_end_time = value

    def get_status(self) -> Optional[str]:
        return self.status

    def set_status(self, value: Optional[str]) -> None:
        self.status = value

    def get_workout_notes(self) -> Optional[str]:
        return self.workout_notes

    def set_workout_notes(self, value: Optional[str]) -> None:
        self.workout_notes = value

    def get_rating_stars(self) -> Optional[int]:
        return self.rating_stars

    def set_rating_stars(self, value: Optional[int]) -> None:
        self.rating_stars = value

    def get_review_comment(self) -> Optional[str]:
        return self.review_comment

    def set_review_comment(self, value: Optional[str]) -> None:
        self.review_comment = value

    def get_completed_at(self) -> Optional[datetime]:
        return self.completed_at

    def set_completed_at(self, value: Optional[datetime]) -> None:
        self.completed_at = value

    def is_completed(self) -> bool:
        """Kiểm tra buổi tập PT đã hoàn thành hay chưa."""
        if self.completed_at is not None:
            return True
        if not self.status:
            return False
        normalized = self.status.strip().lower()
        return normalized in (
            "completed",
            "done",
            "hoàn tất",
            "đã hoàn thành",
        )
