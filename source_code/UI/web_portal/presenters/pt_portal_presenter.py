"""Presenter for PtPortalWindow (MVP separation, no PyQt6 imports)."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from exceptions import ValidationException
from models.pt import PT
from services.portal_mock_services import PtPortalService


class PtPortalPresenter:
    """Coordinate PT portal schedule, students, InBody entry, and availability slots."""

    DAY_NAMES: Tuple[str, ...] = (
        "Thứ 2",
        "Thứ 3",
        "Thứ 4",
        "Thứ 5",
        "Thứ 6",
        "Thứ 7",
        "Chủ Nhật",
    )

    def __init__(
        self,
        current_pt: Optional[Dict[str, Any]] = None,
        pt_portal_service: Optional[PtPortalService] = None,
        view: Optional[Any] = None,
    ) -> None:
        self.view = view
        self.pt_portal_service = pt_portal_service or PtPortalService()
        self.pt: Dict[str, Any] = (
            current_pt or self.pt_portal_service.get_default_pt()
        )
        self._pt_model = self._build_pt_model(self.pt)

        self.week_days: List[date] = self.pt_portal_service.get_week_days()
        self.monday: date = self.week_days[0]
        repo = getattr(self.pt_portal_service, "pt_portal_repo", None)
        self.today: date = (
            repo.get_today()
            if repo is not None and hasattr(repo, "get_today")
            else date.today()
        )

        self.selected_schedule_date: Optional[date] = self.today
        self.selected_avail_date: date = self.today
        self.schedule_sessions: List[Dict[str, Any]] = (
            self.pt_portal_service.get_schedule_sessions()
        )
        self.availability_slots: List[Dict[str, Any]] = (
            self.pt_portal_service.get_availability_slots()
        )

    @staticmethod
    def _build_pt_model(pt_data: Dict[str, Any]) -> PT:
        """Create a domain PT instance from the trainer dictionary."""
        username = (
            str(pt_data.get("id") or pt_data.get("username") or "PT01").strip()
            or "PT01"
        )
        full_name = pt_data.get("name") or pt_data.get("full_name")
        try:
            return PT(
                username=username,
                full_name=full_name,
                phone=pt_data.get("phone"),
                email=pt_data.get("email"),
            )
        except ValidationException:
            return PT(username=username, full_name=full_name)

    def select_schedule_date(
        self, date_val: Optional[date]
    ) -> List[Dict[str, Any]]:
        """Select a schedule date (or None for whole week) and return matching sessions."""
        self.selected_schedule_date = date_val
        return self.get_schedule_sessions_for_selected_date()

    def get_schedule_sessions_for_selected_date(self) -> List[Dict[str, Any]]:
        """Fetch schedule sessions matching the currently selected schedule date."""
        return self.pt_portal_service.get_schedule_sessions(
            self.selected_schedule_date
        )

    def complete_session(self, slot_item: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and mark a scheduled PT session completed, then refresh sessions."""
        PT.complete_training_session(slot_item)
        self.pt_portal_service.complete_session(
            slot_date=slot_item["date"],
            time_range=slot_item["time"],
            member_name=slot_item["member"],
        )
        self.schedule_sessions = self.pt_portal_service.get_schedule_sessions()
        return {
            "slot": slot_item,
            "sessions": self.schedule_sessions,
            "title": "Xác Nhận",
            "message": (
                "Đã ghi nhận hoàn tất buổi dạy cho học viên "
                f"{slot_item['member']}!"
            ),
        }

    def reload_schedule(self) -> List[Dict[str, Any]]:
        """Reload all weekly schedule sessions from PtPortalService."""
        self.schedule_sessions = self.pt_portal_service.get_schedule_sessions()
        return self.get_schedule_sessions_for_selected_date()

    def filter_students(self, keyword: str = "") -> List[Dict[str, Any]]:
        """Search and filter students by keyword via PtPortalService."""
        return self.pt_portal_service.search_students(keyword)

    def save_inbody_metrics(
        self,
        student_name: str,
        weight_kg: float,
        body_fat_pct: float,
        skeletal_muscle_kg: float,
        height_cm: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Validate InBody metrics via PT model and persist/associate via PtPortalService."""
        cleaned = PT.validate_inbody_metrics(
            weight_kg=weight_kg,
            body_fat_pct=body_fat_pct,
            skeletal_muscle_kg=skeletal_muscle_kg,
            height_cm=height_cm,
        )

        if hasattr(self.pt_portal_service, "save_inbody_metrics"):
            saved = self.pt_portal_service.save_inbody_metrics(
                student_name=student_name,
                metrics=cleaned,
            )
            return {
                "student": saved,
                "metrics": cleaned,
                "title": "Thành Công",
                "message": "Đã cập nhật chỉ số InBody mới cho học viên!",
            }

        matches = self.pt_portal_service.search_students(student_name)
        matched = next(
            (
                m
                for m in matches
                if m.get("name") == student_name or m.get("code") == student_name
            ),
            matches[0] if matches else None,
        )

        repo = getattr(self.pt_portal_service, "pt_portal_repo", None)
        members_store = getattr(repo, "_members", None) if repo else None
        if isinstance(members_store, list) and matched is not None:
            for member in members_store:
                if (
                    member.get("code") == matched.get("code")
                    or member.get("name") == matched.get("name")
                ):
                    member["weight"] = cleaned["weight_kg"]
                    member["body_fat"] = cleaned["body_fat_pct"]
                    member["muscle_mass"] = cleaned["skeletal_muscle_kg"]
                    if cleaned.get("bmi") is not None:
                        member["bmi"] = cleaned["bmi"]
                    matched = dict(member)
                    break

        return {
            "student": matched,
            "metrics": cleaned,
            "title": "Thành Công",
            "message": "Đã cập nhật chỉ số InBody mới cho học viên!",
        }

    def select_avail_date(self, date_val: date) -> Dict[str, Any]:
        """Select an availability date and return past-date status and day slots."""
        self.selected_avail_date = date_val
        is_past = date_val < self.today
        day_slots = self.pt_portal_service.get_availability_slots(date_val)
        return {
            "date": date_val,
            "date_str": date_val.strftime("%d/%m/%Y"),
            "is_past": is_past,
            "slots": day_slots,
        }

    def get_availability_slots_for_selected_date(self) -> List[Dict[str, Any]]:
        """Return availability slots for the currently selected availability date."""
        return self.pt_portal_service.get_availability_slots(
            self.selected_avail_date
        )

    def add_availability_slot(
        self,
        start_time: str,
        end_time: str,
        slot_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Validate availability slot via PT model and open it via PtPortalService."""
        target_date = slot_date or self.selected_avail_date
        existing = self.pt_portal_service.get_availability_slots(target_date)
        self._pt_model.validate_availability_slot(
            available_date=target_date,
            start_time=start_time,
            end_time=end_time,
            existing_slots=existing,
            today=self.today,
        )
        created = self.pt_portal_service.open_availability_slot(
            slot_date=target_date,
            start_time=start_time,
            end_time=end_time,
            today=self.today,
        )
        self.availability_slots = (
            self.pt_portal_service.get_availability_slots()
        )
        return created

    def remove_availability_slot(self, slot: Dict[str, Any]) -> bool:
        """Remove an OPEN future availability slot via PtPortalService."""
        removed = self.pt_portal_service.remove_availability_slot(
            slot_date=slot["date"],
            time_range=slot["time"],
            today=self.today,
        )
        if removed:
            self.availability_slots = (
                self.pt_portal_service.get_availability_slots()
            )
        return removed

    def reload_availability(self) -> List[Dict[str, Any]]:
        """Reload availability slots from PtPortalService."""
        self.availability_slots = (
            self.pt_portal_service.get_availability_slots()
        )
        return self.get_availability_slots_for_selected_date()

    def save_availability_changes(self) -> Dict[str, Any]:
        """Prepare confirmation payload for saved availability slots."""
        d_str = self.selected_avail_date.strftime("%d/%m/%Y")
        day_slots = self.get_availability_slots_for_selected_date()
        return {
            "date": self.selected_avail_date,
            "date_str": d_str,
            "slots": day_slots,
            "title": "Lưu Thành Công",
            "message": (
                f"Đã lưu thành công cấu hình ca rảnh ngày {d_str} "
                "lên hệ thống đặt lịch hội viên!"
            ),
        }

    def get_profile_summary(self) -> Dict[str, Any]:
        """Build summary metrics and detail rows for the PT profile tab."""
        metrics = [
            (
                "👥 Học Viên Phụ Trách",
                f"{self.pt.get('active_students', 0)} người",
                "#38BDF8",
            ),
            (
                "⭐ Đánh Giá HLV",
                f"{self.pt['rating']} ★ (28 đánh giá)",
                "#FBBF24",
            ),
            ("🏋️ Đã Hoàn Thành", "142 ca", "#34D399"),
            ("📅 Ca Sắp Tới", "8 ca", "#C084FC"),
        ]
        detail_rows = [
            ("Mã huấn luyện viên:", self.pt.get("id", "PT01")),
            ("Họ và tên HLV:", self.pt.get("name", "Huấn Luyện Viên")),
            (
                "Số điện thoại liên hệ:",
                self.pt.get("phone", "Chưa cập nhật"),
            ),
            (
                "Địa chỉ email cá nhân:",
                self.pt.get("email", "pt.hung@gympro.vn"),
            ),
        ]
        return {
            "name": self.pt.get("name", "Huấn Luyện Viên"),
            "rating": self.pt.get("rating", 0),
            "metrics": metrics,
            "detail_rows": detail_rows,
        }
