"""Personal trainer account model."""

from __future__ import annotations

import math
from datetime import date, time
from typing import Any, Dict, Iterable, Optional

from constants import RoleID, UserStatus
from exceptions import ValidationException
from models.user import User


class PT(User):
    """Tài khoản Huấn luyện viên cá nhân (PT)."""

    def __init__(
        self,
        username: str,
        role_id: str = RoleID.PT.value,
        full_name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        password_hash: Optional[str] = None,
        gender: Optional[int] = 1,
        status: str = UserStatus.ACTIVE.value,
        created_at: Optional[date] = None,
    ) -> None:
        super().__init__(
            username=username,
            role_id=role_id,
            full_name=full_name,
            phone=phone,
            email=email,
            password_hash=password_hash,
            gender=gender,
            status=status,
            created_at=created_at,
        )

    @staticmethod
    def _parse_time_minutes(value: Any, field_name: str) -> tuple[int, str]:
        """Parse 'HH:MM' string or time object into total minutes and HH:MM label."""
        if isinstance(value, time):
            return value.hour * 60 + value.minute, value.strftime("%H:%M")
        if isinstance(value, str) and ":" in value:
            parts = value.strip().split(":")
            if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                hour, minute = int(parts[0]), int(parts[1])
                if 0 <= hour <= 23 and 0 <= minute <= 59:
                    return hour * 60 + minute, f"{hour:02d}:{minute:02d}"
        raise ValidationException(
            f"Giá trị thời gian '{value}' không hợp lệ.", field_name
        )

    def validate_availability_slot(
        self,
        available_date: date,
        start_time: Any,
        end_time: Any,
        existing_slots: Iterable[Dict[str, Any]] = (),
        today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Validate a PT availability slot (future date, >= 60 mins, no collision)."""
        ref_today = today or date.today()
        if not isinstance(available_date, date):
            raise ValidationException(
                "Ngày mở lịch không hợp lệ.", "available_date"
            )
        if available_date < ref_today:
            raise ValidationException(
                "Không thể mở khung giờ cho ngày đã qua trong quá khứ!",
                "available_date",
            )

        start_mins, start_label = self._parse_time_minutes(
            start_time, "start_time"
        )
        end_mins, end_label = self._parse_time_minutes(end_time, "end_time")
        if end_mins - start_mins < 60:
            raise ValidationException(
                "Giờ kết thúc phải lớn hơn giờ bắt đầu (tối thiểu 60 phút)!",
                "end_time",
            )

        slot_label = f"{start_label} - {end_label}"
        for slot in existing_slots:
            if (
                slot.get("date") == available_date
                and slot.get("time") == slot_label
            ):
                raise ValidationException(
                    f"Khung giờ {slot_label} đã tồn tại trong ngày này!",
                    "slot",
                )

        return {
            "pt_id": self.get_username(),
            "date": available_date,
            "time": slot_label,
            "status": "OPEN",
            "member": "",
        }

    @staticmethod
    def validate_inbody_metrics(
        weight_kg: float,
        body_fat_pct: float,
        skeletal_muscle_kg: float,
        height_cm: Optional[float] = None,
    ) -> Dict[str, Optional[float]]:
        """Validate InBody measurements against PT portal UI bounds."""
        checks = (
            ("weight_kg", weight_kg, 30.0, 200.0, "Cân nặng (kg)"),
            ("body_fat_pct", body_fat_pct, 3.0, 60.0, "Tỷ lệ mỡ (%)"),
            (
                "skeletal_muscle_kg",
                skeletal_muscle_kg,
                10.0,
                100.0,
                "Khối lượng cơ (kg)",
            ),
        )
        cleaned: Dict[str, Optional[float]] = {}
        for field_name, val, low, high, label in checks:
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ValidationException(
                    f"{label} phải là giá trị số hợp lệ.", field_name
                )
            num = float(val)
            if math.isnan(num) or math.isinf(num) or not (low <= num <= high):
                raise ValidationException(
                    f"{label} phải nằm trong khoảng {low:g} đến {high:g}.",
                    field_name,
                )
            cleaned[field_name] = round(num, 2)

        bmi: Optional[float] = None
        if height_cm is not None:
            if isinstance(height_cm, bool) or not isinstance(
                height_cm, (int, float)
            ):
                raise ValidationException(
                    "Chiều cao (cm) phải là giá trị số hợp lệ.", "height_cm"
                )
            h_num = float(height_cm)
            if math.isnan(h_num) or math.isinf(h_num) or not (100.0 <= h_num <= 250.0):
                raise ValidationException(
                    "Chiều cao (cm) phải nằm trong khoảng 100 đến 250.",
                    "height_cm",
                )
            bmi = round(cleaned["weight_kg"] / ((h_num / 100.0) ** 2), 1)  # type: ignore[operator]

        cleaned["bmi"] = bmi
        return cleaned

    @staticmethod
    def complete_training_session(slot_item: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and mark a booked PT training session slot as completed."""
        member_name = (slot_item.get("member") or "").strip()
        if not member_name:
            raise ValidationException(
                "Không thể hoàn tất ca tập chưa có học viên đặt lịch.",
                "member",
            )
        if slot_item.get("status") in ("Đã hoàn thành", "COMPLETED"):
            raise ValidationException(
                "Buổi tập này đã được ghi nhận hoàn tất trước đó.",
                "status",
            )
        slot_item["status"] = "Đã hoàn thành"
        return slot_item
