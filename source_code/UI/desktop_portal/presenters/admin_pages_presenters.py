"""MVP Presenters for InvoiceHistoryPage, PtSchedulePage, and SettingsPage."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from services.portal_mock_services import (
    InvoiceHistoryService,
    PtScheduleService,
    StaffDirectoryService,
)


class InvoiceHistoryPresenter:
    """Coordinate invoice lookup, status filtering, and refund actions."""

    def __init__(
        self,
        view: Any = None,
        invoice_service: Optional[InvoiceHistoryService] = None,
    ) -> None:
        self.view = view
        self.invoice_service = invoice_service or InvoiceHistoryService()

    def list_invoices(self) -> List[Dict[str, Any]]:
        """Return all invoices from InvoiceHistoryService."""
        return self.invoice_service.list_invoices()

    def filter_invoices(
        self, status_filter: str = "ALL", query: str = ""
    ) -> List[Dict[str, Any]]:
        """Filter invoices by status tag and search query."""
        return self.invoice_service.filter_invoices(
            status_filter=status_filter, query=query
        )

    @staticmethod
    def is_invoice_paid(invoice: Dict[str, Any]) -> bool:
        """Return True if invoice has paid status."""
        status_text = invoice.get("status", "Đã thanh toán")
        return status_text in ("Đã thanh toán", "PAID")

    @staticmethod
    def format_refund_prompt(invoice: Dict[str, Any]) -> str:
        """Format the confirmation message for refunding an invoice."""
        return (
            f"Bạn có muốn lập phiếu hoàn tiền cho hóa đơn {invoice['code']}?\n"
            f"Hội viên: {invoice['member_name']}\n"
            f"Gói dịch vụ: {invoice['package_name']}\n"
            f"Số tiền hoàn: {invoice['amount']:,.0f} đ\n\n"
            "Thao tác này sẽ chuyển trạng thái hóa đơn sang 'Đã hoàn tiền' "
            "và thu hồi quyền lợi gói tập tương ứng."
        )

    def refund_invoice(self, invoice: Dict[str, Any]) -> Dict[str, Any]:
        """Refund the given invoice via InvoiceHistoryService and update status."""
        self.invoice_service.refund_invoice(invoice["code"])
        invoice["status"] = "Đã hoàn tiền"
        return invoice


class PtSchedulePresenter:
    """Coordinate PT trainer schedules, slot booking, and slot confirmation."""

    def __init__(
        self,
        view: Any = None,
        schedule_service: Optional[PtScheduleService] = None,
    ) -> None:
        self.view = view
        self.schedule_service = schedule_service or PtScheduleService()

    def list_trainers(self) -> List[Dict[str, Any]]:
        """Return trainers from PtScheduleService."""
        return self.schedule_service.list_trainers()

    def list_members(self) -> List[Dict[str, Any]]:
        """Return bookable members from PtScheduleService."""
        return self.schedule_service.list_members()

    def get_trainer_slots(self, trainer_name: str) -> List[Dict[str, Any]]:
        """Return scheduled slots for the selected trainer."""
        return self.schedule_service.get_trainer_slots(trainer_name)

    def book_slot(
        self,
        pt_data: Optional[Dict[str, Any]],
        member_data: Optional[Dict[str, Any]],
        start_time: str,
        end_time: str,
        slot_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Book a new PT slot via PtScheduleService."""
        return self.schedule_service.book_slot(
            pt_data=pt_data,
            member_data=member_data,
            start_time=start_time,
            end_time=end_time,
            slot_date=slot_date,
        )

    def confirm_slot(self, slot: Dict[str, Any]) -> Dict[str, Any]:
        """Confirm an existing PT slot and update its status."""
        self.schedule_service.confirm_slot(
            pt_name=slot.get("pt", ""),
            time_range=slot.get("time", ""),
            member_name=slot.get("member"),
        )
        slot["status"] = "Đã xác nhận"
        return slot

    @staticmethod
    def format_slot_detail(slot: Dict[str, Any]) -> str:
        """Format slot detail summary text."""
        pt_name = slot.get("pt", "HLV")
        member = slot.get("member") or "Chưa có hội viên"
        return (
            f"Khung giờ: {slot['time']}\n"
            f"Huấn luyện viên: {pt_name}\n"
            f"Hội viên: {member}\n"
            f"Trạng thái: {slot['status']}"
        )

    def format_trainer_list(self) -> str:
        """Format trainer overview message."""
        info_lines: List[str] = []
        for trainer in self.list_trainers():
            rating = trainer.get("rating", 5.0)
            info_lines.append(f"• {trainer['name']} ({rating} ⭐)")
        return (
            "Danh sách HLV phụ trách tại trung tâm:\n\n"
            + "\n".join(info_lines)
        )


class SettingsPresenter:
    """Coordinate staff account listing, creation, and status toggling."""

    def __init__(
        self,
        view: Any = None,
        staff_service: Optional[StaffDirectoryService] = None,
    ) -> None:
        self.view = view
        self.staff_service = staff_service or StaffDirectoryService()

    def list_staff(self) -> List[Dict[str, Any]]:
        """Return operational staff accounts."""
        return self.staff_service.list_staff()

    @staticmethod
    def resolve_role_code(role_text: str) -> str:
        """Map UI role label to canonical role code."""
        if "PT" in role_text:
            return "PT"
        if "ADMIN" in role_text:
            return "ADMIN"
        return "STAFF"

    def create_staff(
        self,
        username: str,
        full_name: str,
        email: str,
        phone: str,
        password: str,
        role_text: str,
    ) -> Dict[str, Any]:
        """Create a staff account via StaffDirectoryService."""
        role = self.resolve_role_code(role_text)
        return self.staff_service.create_staff(
            username=username.strip(),
            full_name=full_name.strip(),
            email=email.strip(),
            phone=phone.strip(),
            password=password.strip(),
            role=role,
        )

    def toggle_staff_status(self, idx: int) -> Tuple[Dict[str, Any], str]:
        """Toggle staff account active/locked status by row index."""
        staff = self.list_staff()[idx]
        updated = self.staff_service.toggle_staff_status(staff["username"])
        new_status = updated["status"] if updated else staff["status"]
        return staff, new_status

    def get_edit_summary(self, idx: int) -> str:
        """Return formatted profile summary for a staff row."""
        staff = self.list_staff()[idx]
        user_name = staff["username"]
        return (
            f"Chỉnh sửa nhân sự: {staff['name']} (@{user_name})\n"
            f"Vai trò: {staff['role']} | Email: {staff.get('email', '—')}\n"
            "Form cập nhật hồ sơ và phân quyền đang sẵn sàng kết nối."
        )
