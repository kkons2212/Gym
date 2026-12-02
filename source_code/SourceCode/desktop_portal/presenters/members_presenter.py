"""MVP Presenter for MembersPage (member lookup, filtering, and lifecycle)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from repositories.subscription_repository import SubscriptionRepository
from services.invoice_service import InvoiceService
from services.member_account_service import MemberAccountService
from services.subscription_lifecycle_service import (
    SubscriptionLifecycleService,
)
from utils.date_formatter import format_date


class MembersPresenter:
    """Coordinate member summary loading, mapping, filtering, and action rules."""

    TAG_STATUS_MAP: Dict[str, Optional[str]] = {
        "ALL": None,
        "ACTIVE": "Đang hoạt động",
        "FROZEN": "Đang bảo lưu",
        "EXPIRED": "Hết hạn",
    }

    def __init__(
        self,
        view: Any = None,
        subscription_repo: Optional[SubscriptionRepository] = None,
        account_service: Optional[MemberAccountService] = None,
        subscription_service: Optional[SubscriptionLifecycleService] = None,
        invoice_service: Optional[InvoiceService] = None,
    ) -> None:
        self.view = view
        self.subscription_repo = subscription_repo or SubscriptionRepository()
        self.invoice_service = invoice_service or InvoiceService()
        self.account_service = account_service or MemberAccountService(
            sub_repo=self.subscription_repo,
            invoice_service=self.invoice_service,
        )
        self.subscription_service = (
            subscription_service
            or SubscriptionLifecycleService(
                sub_repo=self.subscription_repo,
                invoice_service=self.invoice_service,
            )
        )
        self.members: List[Dict[str, Any]] = []

    @staticmethod
    def _resolve_member_status(
        row: Dict[str, Any], end_date: Optional[date], today: date
    ) -> str:
        user_status = row.get("user_status")
        subscription_status = row.get("subscription_status")
        remaining_checkins = row.get("remaining_check_in_sessions")

        if user_status != "ACTIVE":
            return "Tạm khóa"
        if not row.get("subscription_id"):
            return "Chưa đăng ký"
        if subscription_status == "FROZEN":
            return "Đang bảo lưu"
        if subscription_status == "CANCELLED":
            return "Đã hủy"
        if (
            subscription_status == "ACTIVE"
            and remaining_checkins is not None
            and remaining_checkins <= 0
        ):
            return "Hết lượt"
        if (
            subscription_status == "ACTIVE"
            and (not end_date or end_date >= today)
            and (remaining_checkins is None or remaining_checkins > 0)
        ):
            return "Đang hoạt động"
        return "Hết hạn"

    @classmethod
    def to_member_view(cls, row: Dict[str, Any]) -> Dict[str, Any]:
        """Map a raw subscription summary dictionary into the table view model."""
        today = date.today()
        end_date = row.get("end_date")
        if isinstance(end_date, datetime):
            end_date = end_date.date()
        elif isinstance(end_date, str):
            end_date = date.fromisoformat(end_date[:10])

        status = cls._resolve_member_status(row, end_date, today)
        return {
            "code": row.get("username") or "—",
            "name": row.get("full_name") or "—",
            "phone": row.get("phone") or "—",
            "email": row.get("email") or "",
            "gender": row.get("gender"),
            "subscription_id": row.get("subscription_id"),
            "subscription_status": row.get("subscription_status"),
            "package_name": row.get("plan_name") or "Chưa đăng ký",
            "start_date": format_date(row.get("start_date")),
            "expiry_date": format_date(end_date),
            "freeze_start_date": format_date(row.get("freeze_start_date")),
            "freeze_end_date": format_date(row.get("freeze_end_date")),
            "status": status,
            "sessions_left": row.get("remaining_pt_sessions"),
            "check_ins_left": row.get("remaining_check_in_sessions"),
            "pt_assigned": row.get("assigned_pt_id"),
            "qr_code": row.get("qr_code"),
            "weight": None,
            "height": None,
            "body_fat": None,
            "muscle_mass": None,
        }

    def load_members(self) -> List[Dict[str, Any]]:
        """Sync due freezes when supported and reload member summary view models."""
        if (
            hasattr(self.subscription_repo, "sync_scheduled_freezes")
            and hasattr(self.subscription_service, "sync_due_freezes")
        ):
            self.subscription_service.sync_due_freezes()
        rows = self.subscription_repo.get_member_summaries()
        self.members = [self.to_member_view(row) for row in rows]
        return self.members

    @classmethod
    def filter_members(
        cls,
        members: List[Dict[str, Any]],
        filter_tag: str = "ALL",
        query: str = "",
    ) -> List[Dict[str, Any]]:
        """Filter members by status tag and name/code/phone substring."""
        clean_query = query.strip().casefold()
        target_status = cls.TAG_STATUS_MAP.get(filter_tag)

        return [
            member
            for member in members
            if (target_status is None or member["status"] == target_status)
            and any(
                clean_query in str(member[key]).casefold()
                for key in ("name", "code", "phone")
            )
        ]

    @staticmethod
    def get_row_action_state(member: Dict[str, Any]) -> Dict[str, Any]:
        """Compute button enablement and tooltip metadata for a member row."""
        sub_status = member.get("subscription_status")
        freeze_start = member.get("freeze_start_date")
        freeze_end = member.get("freeze_end_date")

        can_freeze = sub_status == "ACTIVE" and freeze_start in (None, "—")
        freeze_tooltip = ""
        if not can_freeze:
            if sub_status == "FROZEN":
                end_text = freeze_end or "—"
                freeze_tooltip = (
                    f"Đang bảo lưu đến {end_text} (tự động mở lại)"
                )
            elif sub_status == "ACTIVE":
                freeze_tooltip = (
                    f"Đã hẹn bảo lưu: {freeze_start} → {freeze_end}"
                )
            else:
                freeze_tooltip = "Chỉ bảo lưu được gói đang hoạt động"

        can_cancel = sub_status in ("ACTIVE", "FROZEN")
        cancel_tooltip = (
            "" if can_cancel else "Không có gói hoạt động để hủy"
        )

        status_tooltip = ""
        if member.get("status") == "Đang bảo lưu" and freeze_end not in (
            None,
            "—",
        ):
            status_tooltip = f"Tự động mở lại vào ngày {freeze_end}"

        return {
            "can_freeze": can_freeze,
            "freeze_tooltip": freeze_tooltip,
            "can_cancel": can_cancel,
            "cancel_tooltip": cancel_tooltip,
            "status_tooltip": status_tooltip,
        }

    @staticmethod
    def check_renew_eligibility(
        member: Dict[str, Any],
    ) -> Tuple[bool, Optional[str]]:
        """Return whether a member can open RenewUpgradeDialog and any denial reason."""
        status = member.get("status")
        sub_id = member.get("subscription_id")
        sub_status = member.get("subscription_status")

        if (
            status == "Tạm khóa"
            or not sub_id
            or sub_status not in ("ACTIVE", "EXPIRED")
        ):
            if status == "Tạm khóa":
                reason = "Tài khoản hội viên đang bị tạm khóa."
            elif not sub_id:
                reason = "Hội viên chưa có gói tập nào."
            elif sub_status == "FROZEN":
                reason = "Gói tập hiện tại đang ở trạng thái bảo lưu."
            elif sub_status == "CANCELLED":
                reason = "Gói tập hiện tại đã bị hủy."
            else:
                reason = "Trạng thái gói tập hiện tại không hợp lệ."
            return False, (
                f"{reason}\n"
                "Vui lòng sử dụng '+ Đăng Ký Hội Viên Mới' "
                "để tạo gói mới."
            )
        return True, None
