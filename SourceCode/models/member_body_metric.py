"""Domain Entity MemberBodyMetric mapped to database table MemberBodyMetric."""

from __future__ import annotations

from datetime import date
from typing import Any, ClassVar, Dict, Optional, Tuple

from exceptions import ValidationException
from models.base_model import BaseModel


class MemberBodyMetric(BaseModel):
    """Thực thể Chỉ số thể hình InBody của Hội viên.

    Thuộc tính:
        body_metric_id: Khóa chính (BM001...).
        username: Mã hội viên (FK -> User.UserName).
        weight_kg: Cân nặng (kg).
        height_cm: Chiều cao (cm).
        skeletal_muscle_mass: Khối lượng cơ xương (kg).
        body_fat_percentage: Tỷ lệ mỡ cơ thể (%).
        bmi: Chỉ số khối cơ thể (BMI).
        notes: Ghi chú đánh giá thể trạng.
        measured_at: Ngày đo InBody.
        pt_session_id: Mã buổi tập PT đi kèm nếu có (FK -> PTTrainingSession).
        recorded_by_pt_id: Mã HLV thực hiện đo (FK -> User.UserName).
    """

    model_fields: ClassVar[Tuple[str, ...]] = (
        "body_metric_id",
        "username",
        "weight_kg",
        "height_cm",
        "skeletal_muscle_mass",
        "body_fat_percentage",
        "bmi",
        "notes",
        "measured_at",
        "pt_session_id",
        "recorded_by_pt_id",
    )

    def __init__(
        self,
        body_metric_id: str,
        username: str,
        weight_kg: Optional[float] = None,
        height_cm: Optional[float] = None,
        skeletal_muscle_mass: Optional[float] = None,
        body_fat_percentage: Optional[float] = None,
        bmi: Optional[float] = None,
        notes: Optional[str] = None,
        measured_at: Optional[date] = None,
        pt_session_id: Optional[str] = None,
        recorded_by_pt_id: Optional[str] = None,
    ) -> None:
        self.body_metric_id = body_metric_id
        self.username = username
        self.weight_kg = weight_kg
        self.height_cm = height_cm
        self.skeletal_muscle_mass = skeletal_muscle_mass
        self.body_fat_percentage = body_fat_percentage
        self.bmi = bmi
        self.notes = notes
        self.measured_at = measured_at
        self.pt_session_id = pt_session_id
        self.recorded_by_pt_id = recorded_by_pt_id

    @property
    def body_metric_id(self) -> str:
        return self._body_metric_id

    @body_metric_id.setter
    def body_metric_id(self, value: str) -> None:
        self._body_metric_id = self._validate_non_empty(
            value, "body_metric_id", "Mã chỉ số InBody"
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
    def weight_kg(self) -> Optional[float]:
        return self._weight_kg

    @weight_kg.setter
    def weight_kg(self, value: Optional[float]) -> None:
        if value is None:
            self._weight_kg = None
            return
        self._weight_kg = float(
            self._validate_positive(value, "weight_kg", "Cân nặng (kg)")
        )

    @property
    def height_cm(self) -> Optional[float]:
        return self._height_cm

    @height_cm.setter
    def height_cm(self, value: Optional[float]) -> None:
        if value is None:
            self._height_cm = None
            return
        self._height_cm = float(
            self._validate_positive(value, "height_cm", "Chiều cao (cm)")
        )

    @property
    def skeletal_muscle_mass(self) -> Optional[float]:
        return self._skeletal_muscle_mass

    @skeletal_muscle_mass.setter
    def skeletal_muscle_mass(self, value: Optional[float]) -> None:
        if value is None:
            self._skeletal_muscle_mass = None
            return
        self._skeletal_muscle_mass = float(
            self._validate_non_negative(
                value, "skeletal_muscle_mass", "Khối lượng cơ xương (kg)"
            )
        )

    @property
    def body_fat_percentage(self) -> Optional[float]:
        return self._body_fat_percentage

    @body_fat_percentage.setter
    def body_fat_percentage(self, value: Optional[float]) -> None:
        if value is None:
            self._body_fat_percentage = None
            return
        numeric = float(
            self._validate_non_negative(
                value, "body_fat_percentage", "Tỷ lệ mỡ cơ thể (%)"
            )
        )
        if numeric > 100.0:
            raise ValidationException(
                "Tỷ lệ mỡ cơ thể (%) không được vượt quá 100%.",
                "body_fat_percentage",
            )
        self._body_fat_percentage = numeric

    @property
    def bmi(self) -> Optional[float]:
        return self._bmi

    @bmi.setter
    def bmi(self, value: Optional[float]) -> None:
        if value is None:
            self._bmi = None
            return
        self._bmi = float(
            self._validate_positive(value, "bmi", "Chỉ số BMI")
        )

    @property
    def notes(self) -> Optional[str]:
        return self._notes

    @notes.setter
    def notes(self, value: Optional[str]) -> None:
        self._notes = self._validate_optional_text(
            value, "notes", "Ghi chú InBody"
        )

    @property
    def measured_at(self) -> Optional[date]:
        return self._measured_at

    @measured_at.setter
    def measured_at(self, value: Optional[date]) -> None:
        self._measured_at = self._validate_optional_date(
            value, "measured_at", "Ngày đo InBody"
        )

    @property
    def pt_session_id(self) -> Optional[str]:
        return self._pt_session_id

    @pt_session_id.setter
    def pt_session_id(self, value: Optional[str]) -> None:
        self._pt_session_id = self._validate_optional_non_empty(
            value, "pt_session_id", "Mã buổi tập PT"
        )

    @property
    def recorded_by_pt_id(self) -> Optional[str]:
        return self._recorded_by_pt_id

    @recorded_by_pt_id.setter
    def recorded_by_pt_id(self, value: Optional[str]) -> None:
        self._recorded_by_pt_id = self._validate_optional_non_empty(
            value, "recorded_by_pt_id", "Mã HLV ghi nhận"
        )

    def get_body_metric_id(self) -> str:
        return self.body_metric_id

    def set_body_metric_id(self, value: str) -> None:
        self.body_metric_id = value

    def get_username(self) -> str:
        return self.username

    def set_username(self, value: str) -> None:
        self.username = value

    def get_weight_kg(self) -> Optional[float]:
        return self.weight_kg

    def set_weight_kg(self, value: Optional[float]) -> None:
        self.weight_kg = value

    def get_height_cm(self) -> Optional[float]:
        return self.height_cm

    def set_height_cm(self, value: Optional[float]) -> None:
        self.height_cm = value

    def get_skeletal_muscle_mass(self) -> Optional[float]:
        return self.skeletal_muscle_mass

    def set_skeletal_muscle_mass(self, value: Optional[float]) -> None:
        self.skeletal_muscle_mass = value

    def get_body_fat_percentage(self) -> Optional[float]:
        return self.body_fat_percentage

    def set_body_fat_percentage(self, value: Optional[float]) -> None:
        self.body_fat_percentage = value

    def get_bmi(self) -> Optional[float]:
        return self.bmi

    def set_bmi(self, value: Optional[float]) -> None:
        self.bmi = value

    def get_notes(self) -> Optional[str]:
        return self.notes

    def set_notes(self, value: Optional[str]) -> None:
        self.notes = value

    def get_measured_at(self) -> Optional[date]:
        return self.measured_at

    def set_measured_at(self, value: Optional[date]) -> None:
        self.measured_at = value

    def get_pt_session_id(self) -> Optional[str]:
        return self.pt_session_id

    def set_pt_session_id(self, value: Optional[str]) -> None:
        self.pt_session_id = value

    def get_recorded_by_pt_id(self) -> Optional[str]:
        return self.recorded_by_pt_id

    def set_recorded_by_pt_id(self, value: Optional[str]) -> None:
        self.recorded_by_pt_id = value

    @staticmethod
    def calculate_bmi(weight_kg: float, height_cm: float) -> float:
        """Tính chỉ số BMI làm tròn 1 chữ số thập phân khớp với mock_data.py."""
        validated_weight = float(
            BaseModel._validate_positive(weight_kg, "weight_kg", "Cân nặng (kg)")
        )
        validated_height = float(
            BaseModel._validate_positive(height_cm, "height_cm", "Chiều cao (cm)")
        )
        height_m = validated_height / 100.0
        return round(validated_weight / (height_m ** 2), 1)

    def compute_bmi(self) -> Optional[float]:
        """Tính BMI từ weight_kg và height_cm hiện tại, hoặc trả về bmi sẵn có."""
        if self.weight_kg is not None and self.height_cm is not None:
            return self.calculate_bmi(self.weight_kg, self.height_cm)
        return self.bmi

    def get_bmi_category(self) -> str:
        """Phân loại chỉ số BMI theo chuẩn hiển thị trên cổng hội viên."""
        value = self.bmi if self.bmi is not None else self.compute_bmi()
        if value is None:
            return "Chưa xác định"
        if value < 18.5:
            return "Thiếu cân"
        if value < 25.0:
            return "Bình thường"
        if value < 30.0:
            return "Thừa cân"
        return "Béo phì"

    @classmethod
    def from_mock_member(
        cls,
        member: Dict[str, Any],
        body_metric_id: str = "BM-MOCK",
    ) -> MemberBodyMetric:
        """Khởi tạo MemberBodyMetric từ dictionary mock hội viên."""
        username = str(member.get("username") or member.get("code") or "MOCK")
        weight = member.get("weight")
        height = member.get("height")
        bmi = member.get("bmi")
        if bmi is None and weight is not None and height is not None:
            bmi = cls.calculate_bmi(weight, height)
        return cls(
            body_metric_id=body_metric_id,
            username=username,
            weight_kg=weight,
            height_cm=height,
            skeletal_muscle_mass=member.get("muscle_mass"),
            body_fat_percentage=member.get("body_fat"),
            bmi=bmi,
        )
