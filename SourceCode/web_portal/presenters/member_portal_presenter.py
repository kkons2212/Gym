"""Presenter for MemberPortalWindow (MVP separation, no PyQt6 imports)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from services.portal_mock_services import PtPortalService, PtScheduleService
from services.workout_history_service import WorkoutHistoryService


class MemberPortalPresenter:
    """Coordinate member subscription state, workout history, booking prep, and InBody metrics."""

    DEFAULT_BOOKING_SLOTS: Tuple[str, ...] = (
        "07:00 - 08:00 (Sáng sớm)",
        "09:00 - 10:00 (Sáng)",
        "15:00 - 16:00 (Chiều)",
        "18:00 - 19:00 (Giờ vàng)",
    )

    _INVALID_PACKAGE_NAMES = ("Chưa có gói tập", "Không có", "None", "", None)
    _INACTIVE_SUB_STATUSES = ("FROZEN", "EXPIRED", "CANCELLED")

    def __init__(
        self,
        current_member: Optional[Dict[str, Any]] = None,
        subscription_repo: Optional[Any] = None,
        check_in_repo: Optional[Any] = None,
        pt_session_repo: Optional[Any] = None,
        workout_history_service: Optional[WorkoutHistoryService] = None,
        pt_portal_service: Optional[PtPortalService] = None,
        pt_schedule_service: Optional[PtScheduleService] = None,
        view: Optional[Any] = None,
    ) -> None:
        self.view = view
        self.pt_portal_service = pt_portal_service or PtPortalService()
        self.pt_schedule_service = pt_schedule_service or PtScheduleService()
        self.subscription_repo = subscription_repo
        self.check_in_repo = check_in_repo
        self.pt_session_repo = pt_session_repo
        self.workout_history_service = (
            workout_history_service
            or WorkoutHistoryService(
                check_in_repo=check_in_repo,
                pt_session_repo=pt_session_repo,
            )
        )

        if current_member is None:
            students = self.pt_portal_service.search_students("")
            default_member = students[0] if students else {}
        else:
            default_member = {}

        self.member: Dict[str, Any] = dict(current_member or default_member)
        self._has_active_sub: bool = self.evaluate_active_subscription()
        self.workout_events: List[Dict[str, str]] = []
        self.current_history_filter: str = "ALL"

    def evaluate_active_subscription(self) -> bool:
        """Evaluate whether the current member has an active subscription."""
        if not self.member:
            self._has_active_sub = False
            return False

        if self.member.get("subscription_status") in self._INACTIVE_SUB_STATUSES:
            self._has_active_sub = False
            return False

        if "has_active_subscription" in self.member:
            self._has_active_sub = bool(self.member["has_active_subscription"])
            return self._has_active_sub

        if self.member.get("qr_code"):
            self._has_active_sub = True
            return True

        pkg = self.member.get("package_name")
        if pkg and pkg not in self._INVALID_PACKAGE_NAMES:
            self._has_active_sub = True
            return True

        username = self.member.get("username") or self.member.get("code")
        if username:
            repo = self.subscription_repo
            if repo is None:
                try:
                    from repositories.subscription_repository import (
                        SubscriptionRepository,
                    )

                    repo = SubscriptionRepository()
                except Exception:
                    repo = None
            if repo and hasattr(repo, "find_active_by_username"):
                try:
                    sub = repo.find_active_by_username(username)
                    if sub:
                        if not self.member.get("qr_code") and getattr(
                            sub, "qr_code", None
                        ):
                            self.member["qr_code"] = sub.qr_code
                        self._has_active_sub = True
                        return True
                except Exception:
                    pass

        self._has_active_sub = False
        return False

    def has_active_subscription(self) -> bool:
        """Return cached active subscription state."""
        return self._has_active_sub

    def is_frozen_subscription(self) -> bool:
        """Return True when the member's subscription is frozen."""
        if not self.member:
            return False
        return (
            self.member.get("subscription_status") == "FROZEN"
            or self.member.get("status") == "Đang bảo lưu"
        )

    def get_member_display_name(self) -> str:
        """Return the display name used in the portal header and title."""
        return self.member.get("name") or self.member.get("code", "Hội Viên")

    def get_dashboard_data(self) -> Dict[str, Any]:
        """Build view-ready data for the digital membership card and details panel."""
        has_sub = self.has_active_subscription()
        is_frozen = self.is_frozen_subscription()
        code_val = self.member.get("code") or self.member.get("username", "—")

        pkg_name = self.member.get("package_name") or (
            "VIP Platinum 12 Tháng" if has_sub else "Chưa có gói tập nào"
        )
        start_date = str(
            self.member.get("start_date") or ("2026-01-15" if has_sub else "—")
        )
        expiry_date = str(
            self.member.get("expiry_date") or ("2027-01-15" if has_sub else "—")
        )
        sessions_left = self.member.get("sessions_left", 2 if has_sub else 0)
        pt_assigned = self.member.get("pt_assigned") or (
            "Nguyễn Văn Hưng" if has_sub else "Chưa phân công"
        )

        f_start = self.member.get("freeze_start_date") or ""
        f_end = self.member.get("freeze_end_date") or ""
        frozen_pkg = self.member.get("package_name") or "Gói tập hiện tại"
        if f_start and f_end:
            frozen_desc = (
                f"{frozen_pkg}\n"
                f"Thời gian bảo lưu: {f_start} → {f_end}\n"
                f"Gói tập sẽ tự động mở lại vào ngày {f_end}."
            )
        elif f_end:
            frozen_desc = (
                f"{frozen_pkg}\n"
                f"Gói tập sẽ tự động mở lại vào ngày {f_end}."
            )
        else:
            frozen_desc = (
                f"{frozen_pkg}\n"
                "Gói tập đang được tạm ngưng theo lịch bảo lưu."
            )

        info_rows = [
            ("Gói tập hiện tại:", pkg_name),
            ("Ngày bắt đầu:", start_date),
            ("Ngày hết hạn:", expiry_date),
            ("Số buổi kèm PT còn lại:", f"{sessions_left} buổi"),
            ("Huấn luyện viên phụ trách:", pt_assigned),
            ("Số điện thoại:", self.member.get("phone", "—")),
            ("Email:", self.member.get("email", "—")),
        ]

        return {
            "has_active_subscription": has_sub,
            "is_frozen": is_frozen,
            "display_name": self.get_member_display_name(),
            "code": code_val,
            "qr_data": (
                (self.member.get("qr_code") or self.member.get("code", ""))
                if has_sub
                else ""
            ),
            "status_badge": str(self.member.get("status", "ACTIVE")).upper(),
            "frozen_description": frozen_desc,
            "info_rows": info_rows,
        }

    def get_pt_booking_data(self) -> Dict[str, Any]:
        """Prepare trainer options, availability slots, and permission state for PT booking."""
        has_sub = self.has_active_subscription()
        is_frozen = self.is_frozen_subscription()
        disabled_button_text = (
            "Gói tập đang bảo lưu — chưa thể đặt lịch"
            if is_frozen
            else "Chưa có gói tập để đặt lịch"
        )
        return {
            "has_active_subscription": has_sub,
            "is_frozen": is_frozen,
            "trainers": self.pt_schedule_service.list_trainers(),
            "availability_slots": self.pt_portal_service.get_availability_slots(),
            "slots": list(self.DEFAULT_BOOKING_SLOTS),
            "disabled_button_text": disabled_button_text,
        }

    def prepare_booking_confirmation(
        self, pt_text: str, date_str: str, slot_text: str
    ) -> Dict[str, Any]:
        """Validate booking eligibility and format PT booking confirmation details."""
        if not self.has_active_subscription():
            return {
                "allowed": False,
                "title": "Không Thể Đặt Lịch",
                "message": (
                    "Bạn chưa có gói tập nào đang hoạt động. "
                    "Vui lòng đăng ký gói tập tại quầy lễ tân!"
                ),
            }

        pt_name = (pt_text or "").split("(")[0].strip()
        clean_date = (date_str or "").strip()
        slot_str = (slot_text or "").split("(")[0].strip()
        open_slots = [
            slot
            for slot in self.pt_portal_service.get_availability_slots()
            if slot.get("status") == "OPEN"
        ]
        return {
            "allowed": True,
            "pt_name": pt_name,
            "date_str": clean_date,
            "slot_str": slot_str,
            "open_slots_available": len(open_slots),
            "title": "Đặt Lịch Thành Công",
            "message": (
                f"Đã gửi lịch hẹn tới HLV {pt_name} vào ngày {clean_date} "
                f"lúc {slot_str}!"
            ),
        }

    def get_inbody_metrics(self) -> Dict[str, Any]:
        """Map member InBody metrics into stat rows and radar chart series."""
        weight = self.member.get("weight", 70.0)
        height = self.member.get("height", 175)
        body_fat = self.member.get("body_fat", 18.0)
        muscle_mass = self.member.get("muscle_mass", 32.0)
        bmi = self.member.get("bmi", 22.9)

        stats = [
            ("Cân nặng hiện tại:", f"{weight} kg"),
            ("Chiều cao:", f"{height} cm"),
            ("Tỷ lệ mỡ cơ thể (Body Fat):", f"{body_fat} %"),
            ("Khối lượng cơ (Muscle):", f"{muscle_mass} kg"),
            ("Chỉ số BMI:", f"{bmi} (Bình thường)"),
            ("Tỷ lệ chuyển hóa cơ bản (BMR):", "1,640 kcal/ngày"),
        ]

        return {
            "weight": weight,
            "height": height,
            "body_fat": body_fat,
            "muscle_mass": muscle_mass,
            "bmi": bmi,
            "stats": stats,
            "chart_labels": ["Cân Nặng", "Khối Lượng Cơ", "Tỷ Lệ Mỡ"],
            "chart_current": [
                float(weight or 70.0),
                float(muscle_mass or 32.0),
                float(body_fat or 18.0),
            ],
            "chart_target": [70.0, 38.0, 14.0],
        }

    def load_workout_events(
        self, pt_name: Optional[str] = None
    ) -> List[Dict[str, str]]:
        """Load live check-in logs and PT sessions via WorkoutHistoryService."""
        resolved_pt = (
            pt_name
            if pt_name is not None
            else self.member.get("pt_assigned", "Nguyễn Văn Hưng")
        )
        username = self.member.get("username") or self.member.get("code")
        self.workout_events = self.workout_history_service.get_workout_events(
            username=username,
            default_pt_name=resolved_pt,
        )
        return self.workout_events

    def filter_workout_events(
        self, filter_type: str = "ALL"
    ) -> List[Dict[str, str]]:
        """Filter cached workout events by ALL, CHECKIN, or PT."""
        self.current_history_filter = filter_type
        return self.workout_history_service.filter_events(
            self.workout_events, filter_type
        )
