"""OOP service layer wrapping mock portal repositories for Part 4 preparation."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from exceptions import ValidationException
from repositories.mock_portal_repositories import (
    MockInvoiceRepository,
    MockPackagePlanRepository,
    MockPtPortalRepository,
    MockPtScheduleRepository,
    MockReportRepository,
    MockStaffRepository,
)


class DashboardReportService:
    """Service providing DashboardPage KPI, chart, and summary data."""

    def __init__(
        self, report_repo: Optional[MockReportRepository] = None
    ) -> None:
        self.report_repo = report_repo or MockReportRepository()

    def get_kpi_cards(self) -> List[Dict[str, Any]]:
        return self.report_repo.get_kpi_cards()

    def get_peak_hours_chart_data(self) -> Dict[str, List[Any]]:
        return self.report_repo.get_peak_hours()

    def get_revenue_breakdown_chart_data(self) -> Dict[str, List[Any]]:
        return self.report_repo.get_revenue_breakdown()

    def get_operational_summary(self) -> List[Tuple[str, str]]:
        return self.report_repo.get_operational_summary()

    def get_dashboard_snapshot(self) -> Dict[str, Any]:
        """Return all dashboard sections in a single structured dictionary."""
        return {
            "kpi_cards": self.get_kpi_cards(),
            "peak_hours": self.get_peak_hours_chart_data(),
            "revenue_breakdown": self.get_revenue_breakdown_chart_data(),
            "operational_summary": self.get_operational_summary(),
        }


class PackageCatalogService:
    """Service providing listed gym package plans for PackagePlansPage."""

    def __init__(
        self, package_repo: Optional[MockPackagePlanRepository] = None
    ) -> None:
        self.package_repo = package_repo or MockPackagePlanRepository()

    def list_packages(self) -> List[Dict[str, Any]]:
        return self.package_repo.get_all()

    def get_package(self, plan_id: str) -> Optional[Dict[str, Any]]:
        if not isinstance(plan_id, str) or not plan_id.strip():
            return None
        return self.package_repo.get_by_id(plan_id.strip())


class InvoiceHistoryService:
    """Service handling mock invoice lookup, filtering, and refund updates."""

    def __init__(
        self, invoice_repo: Optional[MockInvoiceRepository] = None
    ) -> None:
        self.invoice_repo = invoice_repo or MockInvoiceRepository()

    def list_invoices(self) -> List[Dict[str, Any]]:
        return self.invoice_repo.get_all()

    def filter_invoices(
        self, status_filter: str = "ALL", query: str = ""
    ) -> List[Dict[str, Any]]:
        return self.invoice_repo.filter_invoices(
            status_filter=status_filter, query=query
        )

    def refund_invoice(self, code: str) -> Optional[Dict[str, Any]]:
        if not isinstance(code, str) or not code.strip():
            raise ValidationException(
                "Mã hóa đơn không được để trống.", "code"
            )
        return self.invoice_repo.mark_refunded(code.strip())


class PtScheduleService:
    """Service coordinating PT trainers, members, and schedule slots."""

    def __init__(
        self, schedule_repo: Optional[MockPtScheduleRepository] = None
    ) -> None:
        self.schedule_repo = schedule_repo or MockPtScheduleRepository()

    def list_trainers(self) -> List[Dict[str, Any]]:
        return self.schedule_repo.get_trainers()

    def list_members(self) -> List[Dict[str, Any]]:
        return self.schedule_repo.get_members()

    def get_trainer_slots(self, trainer_name: str) -> List[Dict[str, Any]]:
        if not isinstance(trainer_name, str) or not trainer_name.strip():
            return []
        return self.schedule_repo.get_slots_by_trainer(trainer_name.strip())

    def book_slot(
        self,
        pt_data: Optional[Dict[str, Any]],
        member_data: Optional[Dict[str, Any]],
        start_time: str,
        end_time: str,
        slot_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Book a schedule slot matching PtSchedulePage.book_schedule_slot."""
        if not pt_data or not member_data:
            raise ValidationException(
                "Vui lòng chọn HLV và hội viên!", "pt_data"
            )
        pt_name = str(pt_data.get("name", "")).strip()
        member_name = str(member_data.get("name", "")).strip()
        if not pt_name or not member_name:
            raise ValidationException(
                "Thông tin HLV và hội viên không hợp lệ!", "pt_data"
            )
        time_range = f"{start_time.strip()} - {end_time.strip()}"
        return self.schedule_repo.add_slot(
            pt_name=pt_name,
            time_range=time_range,
            member_name=member_name,
            status="Đã xác nhận",
            slot_date=slot_date,
        )

    def confirm_slot(
        self,
        pt_name: str,
        time_range: str,
        member_name: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        return self.schedule_repo.confirm_slot(
            pt_name=pt_name, time_range=time_range, member_name=member_name
        )


class StaffDirectoryService:
    """Service managing operational staff accounts for SettingsPage."""

    def __init__(
        self, staff_repo: Optional[MockStaffRepository] = None
    ) -> None:
        self.staff_repo = staff_repo or MockStaffRepository()

    def list_staff(self) -> List[Dict[str, Any]]:
        return self.staff_repo.get_all()

    def create_staff(
        self,
        username: str,
        full_name: str,
        email: str = "",
        phone: str = "",
        password: str = "",
        role: str = "PT",
    ) -> Dict[str, Any]:
        """Create a staff entry matching SettingsPage.add_staff defaults."""
        clean_username = username.strip() if isinstance(username, str) else ""
        clean_name = full_name.strip() if isinstance(full_name, str) else ""
        if not clean_username or not clean_name:
            raise ValidationException(
                "Vui lòng nhập tên đăng nhập và họ tên!", "username"
            )

        clean_email = email.strip() if isinstance(email, str) else ""
        clean_phone = phone.strip() if isinstance(phone, str) else ""
        clean_password = password.strip() if isinstance(password, str) else ""
        clean_role = role.strip() if isinstance(role, str) and role.strip() else "PT"

        return self.staff_repo.add_staff(
            {
                "username": clean_username,
                "name": clean_name,
                "email": clean_email or f"{clean_username}@gymsystem.vn",
                "phone": clean_phone or "—",
                "password": clean_password or "staff123",
                "role": clean_role,
                "status": "Hoạt động",
            }
        )

    def toggle_staff_status(self, username: str) -> Optional[Dict[str, Any]]:
        if not isinstance(username, str) or not username.strip():
            return None
        return self.staff_repo.toggle_status(username.strip())


class PtPortalService:
    """Service backing PtPortalWindow schedule, students, and availability tabs."""

    def __init__(
        self, pt_portal_repo: Optional[MockPtPortalRepository] = None
    ) -> None:
        self.pt_portal_repo = pt_portal_repo or MockPtPortalRepository()

    def get_default_pt(self) -> Dict[str, Any]:
        return self.pt_portal_repo.get_default_pt()

    def get_week_days(self) -> List[date]:
        return self.pt_portal_repo.get_week_days()

    def get_schedule_sessions(
        self, target_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        return self.pt_portal_repo.get_schedule_sessions(target_date)

    def complete_session(
        self, slot_date: date, time_range: str, member_name: str
    ) -> Optional[Dict[str, Any]]:
        return self.pt_portal_repo.complete_session(
            slot_date=slot_date, time_range=time_range, member_name=member_name
        )

    def search_students(self, keyword: str = "") -> List[Dict[str, Any]]:
        return self.pt_portal_repo.get_students(keyword)

    def get_availability_slots(
        self, target_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        return self.pt_portal_repo.get_availability_slots(target_date)

    def open_availability_slot(
        self,
        slot_date: date,
        start_time: str,
        end_time: str,
        today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Validate and add a new OPEN availability slot."""
        ref_today = today or self.pt_portal_repo.get_today()
        if slot_date < ref_today:
            raise ValidationException(
                "Không thể mở khung giờ cho ngày đã qua trong quá khứ!",
                "available_date",
            )

        try:
            start_parsed = datetime.strptime(start_time.strip(), "%H:%M").time()
            end_parsed = datetime.strptime(end_time.strip(), "%H:%M").time()
        except (AttributeError, ValueError) as exc:
            raise ValidationException(
                "Khung giờ phải có định dạng HH:MM.", "start_time"
            ) from exc

        if end_parsed <= start_parsed:
            raise ValidationException(
                "Giờ kết thúc phải lớn hơn giờ bắt đầu (tối thiểu 60 phút)!",
                "end_time",
            )

        slot_str = f"{start_time.strip()} - {end_time.strip()}"
        existing = self.pt_portal_repo.get_availability_slots(slot_date)
        if any(s.get("time") == slot_str for s in existing):
            raise ValidationException(
                f"Khung giờ {slot_str} đã tồn tại trong ngày này!", "time"
            )

        return self.pt_portal_repo.add_availability_slot(slot_date, slot_str)

    def remove_availability_slot(
        self,
        slot_date: date,
        time_range: str,
        today: Optional[date] = None,
    ) -> bool:
        """Remove an OPEN future availability slot; reject BOOKED or past slots."""
        ref_today = today or self.pt_portal_repo.get_today()
        if slot_date < ref_today:
            raise ValidationException(
                "Không thể hủy khung giờ trong quá khứ!", "available_date"
            )

        day_slots = self.pt_portal_repo.get_availability_slots(slot_date)
        for slot in day_slots:
            if slot.get("time") == time_range:
                if slot.get("status") == "BOOKED":
                    raise ValidationException(
                        "Không thể hủy khung giờ đã có học viên đặt!",
                        "status",
                    )
                return self.pt_portal_repo.remove_availability_slot(
                    slot_date, time_range
                )
        return False
