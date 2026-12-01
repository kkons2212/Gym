"""MVP Presenter for CheckInCounterPage (manual/QR check-in & log formatting)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from constants import CheckInMethod, CheckInStatus
from exceptions import CheckInDeniedException, DatabaseTransactionException
from repositories.check_in_repository import CheckInRepository
from services.checkin_service import CheckInService
from utils.date_formatter import format_date, format_date_vn


class CheckInPresenter:
    """Coordinate check-in processing, denial display formatting, and today logs."""

    def __init__(
        self,
        view: Any = None,
        checkin_service: Optional[CheckInService] = None,
        check_in_repo: Optional[CheckInRepository] = None,
    ) -> None:
        self.view = view
        self.checkin_service = checkin_service or CheckInService()
        self.check_in_repo = check_in_repo or CheckInRepository()
        self.display_methods: Dict[str, str] = {}

    @staticmethod
    def format_denial_display(
        err: CheckInDeniedException,
    ) -> Tuple[str, str, str, Optional[str]]:
        """Map CheckInDeniedException to (title, message, badge_text, tone)."""
        reason = err.reason or ""
        reason_cf = reason.casefold()
        denial_code = getattr(err, "denial_code", None)
        info = getattr(err, "member_info", None) or {}

        if denial_code == "FROZEN" or "bảo lưu" in reason_cf:
            start_val = info.get("freeze_start_date")
            end_val = info.get("freeze_end_date")
            if start_val and end_val:
                start = format_date_vn(start_val)
                end = format_date_vn(end_val)
                message = (
                    f"Thẻ hội viên đang bảo lưu từ {start} đến {end}. "
                    f"Gói sẽ tự động mở lại vào ngày {end}."
                )
            elif end_val:
                end = format_date_vn(end_val)
                message = (
                    f"Thẻ hội viên đang bảo lưu đến ngày {end}. "
                    "Gói sẽ tự động mở lại đúng hạn."
                )
            else:
                message = reason
            return (
                "THẺ ĐANG ĐƯỢC BẢO LƯU",
                message,
                "ĐANG BẢO LƯU",
                "warning",
            )

        if denial_code == "NOT_STARTED" or "chưa đến ngày hiệu lực" in reason_cf:
            start_val = info.get("start_date")
            if start_val:
                start = format_date_vn(start_val)
                message = (
                    f"Gói tập chưa đến ngày hiệu lực (bắt đầu từ ngày {start}). "
                    "Hội viên chỉ có thể check-in từ ngày bắt đầu hiệu lực."
                )
            else:
                message = reason
            return (
                "GÓI TẬP CHƯA CÓ HIỆU LỰC",
                message,
                "CHƯA HIỆU LỰC",
                "warning",
            )

        if denial_code == "EXPIRED" or "hết hạn" in reason_cf:
            end_val = info.get("end_date")
            if end_val:
                end = format_date_vn(end_val)
                message = (
                    f"Gói tập đã hết hạn sử dụng từ ngày {end}. "
                    "Vui lòng gia hạn gói tập để tiếp tục check-in."
                )
            else:
                message = (
                    f"{reason}. "
                    "Vui lòng gia hạn gói tập để tiếp tục check-in."
                )
            return ("THẺ HỘI VIÊN ĐÃ HẾT HẠN", message, "HẾT HẠN", None)

        return ("ĐIỂM DANH BỊ TỪ CHỐI", reason, "TỪ CHỐI", None)

    @staticmethod
    def format_member_preview(result: Dict[str, Any]) -> Dict[str, str]:
        """Format member preview labels from check-in result or denial info."""
        expiry = format_date(result.get("end_date"))
        return {
            "name": result.get("full_name") or "—",
            "code_text": f"Mã HV: {result.get('username') or '—'}",
            "pkg_text": f"Gói: {result.get('plan_name') or '—'}",
            "expiry_text": f"Hạn: {expiry}",
        }

    def process_checkin(self, key: str, method: str) -> Dict[str, Any]:
        """Execute check-in via CheckInService and return a structured view outcome."""
        method_label = (
            "Nhập mã" if method == CheckInMethod.MANUAL.value else "QR"
        )
        try:
            result = self.checkin_service.process_checkin(key, method=method)
        except CheckInDeniedException as err:
            info = getattr(err, "member_info", None)
            title, msg, badge_text, tone = self.format_denial_display(err)
            if err.check_in_id:
                self.display_methods[err.check_in_id] = method_label
            return {
                "handled": True,
                "success": False,
                "title": title,
                "message": msg,
                "badge_text": badge_text,
                "tone": tone,
                "preview": self.format_member_preview(info) if info else None,
                "lookup_username": err.username,
                "should_reload_logs": bool(err.check_in_id),
            }
        except DatabaseTransactionException as err:
            return {
                "handled": False,
                "success": None,
                "title": "LỖI CƠ SỞ DỮ LIỆU",
                "message": str(err),
                "badge_text": None,
                "tone": None,
                "preview": None,
                "lookup_username": None,
                "should_reload_logs": False,
            }

        remaining = result.get("remaining_sessions")
        remaining_text = (
            str(remaining) if remaining is not None else "không giới hạn"
        )
        self.display_methods[result["check_in_id"]] = method_label
        return {
            "handled": True,
            "success": True,
            "title": "ĐIỂM DANH THÀNH CÔNG",
            "message": (
                f"Chào {result.get('full_name') or result.get('username')}! "
                f"Còn {remaining_text} lượt."
            ),
            "badge_text": None,
            "tone": None,
            "preview": self.format_member_preview(result),
            "lookup_username": None,
            "should_reload_logs": True,
        }

    def load_today_logs(self) -> List[Dict[str, Any]]:
        """Load today's check-in logs and map them into display row models."""
        logs = self.check_in_repo.get_today_logs()
        formatted: List[Dict[str, Any]] = []
        for record in logs:
            timestamp = record.get("check_in_at")
            time_text = (
                timestamp.strftime("%H:%M:%S")
                if hasattr(timestamp, "strftime")
                else str(timestamp or "—")
            )
            status = record.get("status")
            denial_reason = record.get("denial_reason") or ""
            denial_cf = denial_reason.casefold()
            if status == CheckInStatus.SUCCESS.value:
                status_text = "Hợp lệ"
                status_variant = "success"
                denial_tooltip = ""
            elif "bảo lưu" in denial_cf:
                status_text = "Từ chối (Đang bảo lưu)"
                status_variant = "warning"
                denial_tooltip = denial_reason
            elif "hết hạn" in denial_cf:
                status_text = "Từ chối (Hết hạn)"
                status_variant = "danger"
                denial_tooltip = denial_reason
            else:
                status_text = "Từ chối"
                status_variant = "danger"
                denial_tooltip = denial_reason

            formatted.append(
                {
                    "time_text": time_text,
                    "username": record.get("username") or "—",
                    "full_name": (
                        record.get("full_name")
                        or record.get("username")
                        or "—"
                    ),
                    "method_text": self.display_methods.get(
                        record.get("check_in_id"), "—"
                    ),
                    "status_text": status_text,
                    "status_variant": status_variant,
                    "denial_tooltip": denial_tooltip,
                }
            )
        return formatted
