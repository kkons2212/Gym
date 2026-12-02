"""MVP Presenters for desktop admin form dialogs."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, Iterable, List, Optional, Tuple

from exceptions import (
    DatabaseTransactionException,
    DuplicateUserException,
    PackageNotFoundException,
    ValidationException,
)
from models.package_plan import PackagePlan
from repositories.package_plan_repository import PackagePlanRepository
from services.invoice_service import InvoiceService
from services.member_account_service import MemberAccountService
from services.subscription_lifecycle_service import (
    SubscriptionLifecycleService,
)
from services.vietqr_service import VietQrService
from utils.date_formatter import format_date, format_date_vn


class RegisterMemberPresenter:
    """Handle validation, plan calculations, persistence, and VietQR prep."""

    def __init__(
        self,
        account_service: Optional[MemberAccountService] = None,
        invoice_service: Optional[InvoiceService] = None,
        vietqr_service: Optional[VietQrService] = None,
        plan_repo: Optional[PackagePlanRepository] = None,
    ) -> None:
        self.invoice_service = invoice_service or InvoiceService()
        self.account_service = account_service or MemberAccountService(
            invoice_service=self.invoice_service
        )
        self.plan_repo = (
            plan_repo
            or getattr(self.account_service, "plan_repo", None)
            or PackagePlanRepository()
        )
        self.vietqr_service = vietqr_service or VietQrService()
        self.plans_by_id: Dict[str, PackagePlan] = {}

    def load_active_plans(self) -> List[PackagePlan]:
        """Fetch active plans and index them by plan_id."""
        plans = self.plan_repo.get_active_plans()
        self.plans_by_id = {plan.plan_id: plan for plan in plans}
        return plans

    def calculate_plan_summary(
        self, plan_id: Optional[str], start_date: date
    ) -> Dict[str, str]:
        """Compute total price and projected end date display text."""
        plan = self.plans_by_id.get(plan_id) if plan_id else None
        if not plan:
            return {"total_text": "", "end_date_text": ""}
        end_date = start_date + timedelta(days=plan.duration_days)
        return {
            "total_text": f"{plan.price:,.0f} đ",
            "end_date_text": format_date_vn(end_date, fallback=""),
        }

    @staticmethod
    def validate_client_inputs(
        username: Optional[str],
        full_name: str,
        phone: str,
        password: Optional[str],
        plan_id: Optional[str],
        start_date: date,
        today: Optional[date] = None,
    ) -> Optional[Tuple[Optional[str], str]]:
        """Run fast client-side validations returning (field_key, message) on error."""
        ref_today = today or date.today()
        if username:
            if len(username) > 10:
                return (
                    "username",
                    "Mã hội viên không được vượt quá 10 ký tự!",
                )
            if not re.match(r"^[A-Za-z0-9_-]+$", username):
                return (
                    "username",
                    "Mã hội viên chỉ được chứa chữ cái, chữ số, "
                    "gạch ngang (-) hoặc gạch dưới (_)!",
                )

        if not full_name:
            return ("full_name", "Họ và tên hội viên không được để trống!")

        if not phone or not re.match(r"^0\d{9}$", phone):
            return (
                "phone",
                "Số điện thoại không hợp lệ. "
                "Vui lòng nhập đúng 10 chữ số (bắt đầu bằng 0)!",
            )

        if not password or len(password) < 6:
            return (
                "password",
                "Mật khẩu đăng nhập phải có ít nhất 6 ký tự!",
            )

        if not plan_id:
            return (None, "Vui lòng chọn một gói dịch vụ để kích hoạt!")

        if start_date < ref_today:
            return (
                "start_date",
                "Ngày bắt đầu hiệu lực không được trước ngày hiện tại!",
            )

        return None

    @staticmethod
    def map_service_error(
        err: Exception, valid_field_keys: Iterable[str]
    ) -> Tuple[Optional[str], str]:
        """Map service exceptions to an optional field key and message."""
        if isinstance(err, DuplicateUserException):
            key = "phone" if "Số điện thoại" in str(err) else "username"
            return key, str(err)
        if isinstance(err, ValidationException):
            key = err.field_name if err.field_name in valid_field_keys else None
            return key, str(err)
        return None, str(err)

    def validate_registration(
        self,
        full_name: str,
        phone: str,
        plan_id: str,
        payment_method: str,
        email: Optional[str],
        username: Optional[str],
        password: Optional[str],
        start_date: date,
    ) -> PackagePlan:
        """Delegate registration pre-check to MemberAccountService."""
        return self.account_service.validate_registration(
            full_name=full_name,
            phone=phone,
            plan_id=plan_id,
            payment_method=payment_method,
            email=email,
            username=username,
            password=password,
            start_date=start_date,
        )

    def persist_registration(
        self,
        full_name: str,
        phone: str,
        plan_id: str,
        payment_method: str,
        email: Optional[str],
        invoice_code: Optional[str],
        username: Optional[str],
        password: Optional[str],
        gender: Optional[int],
        start_date: date,
    ) -> Dict[str, Any]:
        """Persist member account, subscription, and invoice via service."""
        return self.account_service.register_member_with_package(
            full_name=full_name,
            phone=phone,
            plan_id=plan_id,
            payment_method=payment_method,
            email=email,
            invoice_code=invoice_code,
            username=username,
            password=password,
            gender=gender,
            start_date=start_date,
        )

    def create_vietqr_request(self, plan: PackagePlan) -> Dict[str, Any]:
        """Generate an invoice code and payload parameters for VietQR generation."""
        invoice_code = self.invoice_service.generate_invoice_code()
        return {
            "amount": int(plan.price),
            "invoice_code": invoice_code,
        }


class EditMemberPresenter:
    """Coordinate profile prefill and update persistence for EditMemberDialog."""

    def __init__(
        self,
        member: Dict[str, Any],
        account_service: Optional[MemberAccountService] = None,
    ) -> None:
        self.member = member
        self.account_service = account_service or MemberAccountService()

    def get_initial_profile(self) -> Dict[str, Any]:
        """Extract initial profile fields from the member view dict."""
        return {
            "username": str(self.member.get("code") or ""),
            "full_name": str(self.member.get("name") or ""),
            "phone": str(self.member.get("phone") or ""),
            "email": str(self.member.get("email") or ""),
            "gender": self.member.get("gender"),
        }

    def save_changes(
        self,
        username: str,
        full_name: str,
        phone: str,
        email: Optional[str],
        gender: Any,
    ) -> Dict[str, Any]:
        """Validate and persist updated member profile."""
        clean_username = username.strip()
        clean_name = full_name.strip()
        clean_phone = phone.strip()
        clean_email = email.strip() or None if isinstance(email, str) else None
        return self.account_service.update_member_profile(
            username=clean_username,
            full_name=clean_name,
            phone=clean_phone,
            email=clean_email,
            gender=gender,
        )


class RenewUpgradePresenter:
    """Coordinate upgrade options, live quote calculation, and payment orchestration."""

    def __init__(
        self,
        member: Dict[str, Any],
        subscription_service: Optional[SubscriptionLifecycleService] = None,
        invoice_service: Optional[InvoiceService] = None,
        plan_repo: Optional[PackagePlanRepository] = None,
        vietqr_service: Optional[VietQrService] = None,
    ) -> None:
        self.member = member
        self.invoice_service = invoice_service or InvoiceService()
        self.subscription_service = (
            subscription_service
            or SubscriptionLifecycleService(
                invoice_service=self.invoice_service
            )
        )
        self.plan_repo = (
            plan_repo
            or getattr(self.subscription_service, "plan_repo", None)
            or PackagePlanRepository()
        )
        self.vietqr_service = vietqr_service or VietQrService()
        self.current_quote: Optional[Dict[str, Any]] = None

    def format_remaining_sessions(self) -> str:
        """Format remaining check-in and PT sessions for the member summary card."""
        check_ins = self.member.get("check_ins_left")
        if check_ins is None:
            check_ins = self.member.get("remaining_sessions")
        pt_left = self.member.get("sessions_left")

        if check_ins is None:
            base = "Không giới hạn lượt"
        else:
            base = f"Còn {check_ins} lượt"
        if pt_left is not None and int(pt_left) > 0:
            return f"{base} | {pt_left} PT"
        return base

    def resolve_current_price(self, active_plans: List[PackagePlan]) -> float:
        """Determine the price of the member's current plan for upgrade filtering."""
        sub_id = str(self.member.get("subscription_id") or "")
        sub_repo = getattr(self.subscription_service, "sub_repo", None)
        if sub_repo and sub_id:
            try:
                sub = sub_repo.get_by_id(sub_id)
                if sub is not None:
                    cur = self.plan_repo.get_by_id(sub.plan_id)
                    if cur is not None:
                        return float(cur.price)
            except Exception:
                pass

        pkg_name = self.member.get("package_name")
        for plan in active_plans:
            if plan.name == pkg_name:
                return float(plan.price)
        return float(self.member.get("package_price") or 0.0)

    def get_upgrade_plans(self) -> List[PackagePlan]:
        """Return active plans strictly higher priced than the current plan."""
        active_plans = self.plan_repo.get_active_plans()
        current_price = self.resolve_current_price(active_plans)
        return [p for p in active_plans if float(p.price) > current_price]

    def calculate_quote(
        self,
        mode: str,
        months: int = 1,
        new_plan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Compute renew/upgrade quote and formatted display strings."""
        subscription_id = str(self.member.get("subscription_id") or "")
        if mode == "UPGRADE" and not new_plan_id:
            self.current_quote = None
            return {
                "valid": False,
                "quote": None,
                "amount_text": "0 đ",
                "explanation_text": "Không có gói tập cao hơn để nâng cấp.",
                "new_expiry_text": "Hạn mới dự kiến: —",
                "error_message": None,
            }

        try:
            quote = self.subscription_service.calculate_renew_or_upgrade_quote(
                subscription_id=subscription_id,
                mode=mode,
                months=months,
                new_plan_id=new_plan_id,
            )
        except (
            ValidationException,
            PackageNotFoundException,
            DatabaseTransactionException,
        ) as err:
            self.current_quote = None
            return {
                "valid": False,
                "quote": None,
                "amount_text": "0 đ",
                "explanation_text": "",
                "new_expiry_text": "Hạn mới dự kiến: —",
                "error_message": str(err),
            }

        self.current_quote = quote
        end_str = format_date(quote.get("new_end_date"))
        return {
            "valid": True,
            "quote": quote,
            "amount_text": f"{int(quote['amount']):,} đ",
            "explanation_text": str(quote.get("explanation") or ""),
            "new_expiry_text": f"Hạn mới dự kiến: {end_str}",
            "error_message": None,
        }

    def create_vietqr_request(self, quote: Dict[str, Any]) -> Dict[str, Any]:
        """Generate an invoice code and amount for VietQR payment."""
        invoice_code = self.invoice_service.generate_invoice_code()
        return {
            "amount": int(quote["amount"]),
            "invoice_code": invoice_code,
        }

    def persist_operation(
        self,
        mode: str,
        payment_method: str,
        months: int,
        new_plan_id: Optional[str],
        invoice_code: Optional[str],
    ) -> Dict[str, Any]:
        """Commit renew or upgrade operation via SubscriptionLifecycleService."""
        subscription_id = str(self.member.get("subscription_id") or "")
        return self.subscription_service.renew_or_upgrade_subscription(
            subscription_id=subscription_id,
            mode=mode,
            payment_method=payment_method,
            months=months,
            new_plan_id=new_plan_id,
            invoice_code=invoice_code,
        )

    @staticmethod
    def format_success_message(result: Dict[str, Any]) -> str:
        """Format completion message after renew/upgrade succeeds."""
        plan = result.get("plan")
        plan_name = getattr(plan, "name", "") or "gói tập"
        end_str = format_date(result.get("new_end_date"))
        return (
            f"Thao tác thành công! Gói {plan_name} có hiệu lực đến "
            f"{end_str}."
        )


class FreezeSubscriptionPresenter:
    """Coordinate freeze projection calculations and freeze submission."""

    def __init__(
        self,
        member: Dict[str, Any],
        subscription_service: Optional[SubscriptionLifecycleService] = None,
    ) -> None:
        self.member = member
        self.subscription_service = (
            subscription_service or SubscriptionLifecycleService()
        )

    def calculate_projection(
        self, start_date: date, end_date: date
    ) -> Dict[str, str]:
        """Compute frozen days count, projected expiry, and auto-unfreeze text."""
        days = (end_date - start_date).days
        if days <= 0:
            return {
                "days_text": (
                    "Số ngày bảo lưu: 0 ngày "
                    "(Ngày tập lại phải sau ngày bắt đầu)"
                ),
                "projected_end_text": "Hạn mới dự kiến: ...",
                "auto_unfreeze_text": "Tự động mở lại vào ngày: ...",
            }

        raw_expiry = self.member.get("expiry_date")
        projected_str = "..."
        if isinstance(raw_expiry, datetime):
            raw_expiry = raw_expiry.date()
        if isinstance(raw_expiry, date):
            projected_str = (raw_expiry + timedelta(days=days)).isoformat()
        elif isinstance(raw_expiry, str):
            text = raw_expiry.strip()
            if text and text != "—":
                try:
                    parsed = date.fromisoformat(text)
                    projected_str = (
                        parsed + timedelta(days=days)
                    ).isoformat()
                except ValueError:
                    projected_str = "..."

        return {
            "days_text": f"Số ngày bảo lưu: {days} ngày",
            "projected_end_text": f"Hạn mới dự kiến: {projected_str}",
            "auto_unfreeze_text": (
                f"Tự động mở lại vào ngày: {format_date_vn(end_date)}"
            ),
        }

    def confirm_freeze(
        self, start_date: date, end_date: date, reason: str
    ) -> Dict[str, Any]:
        """Submit freeze request through SubscriptionLifecycleService."""
        sub_id = str(self.member.get("subscription_id", "") or "")
        return self.subscription_service.freeze_subscription(
            subscription_id=sub_id,
            freeze_start_date=start_date,
            freeze_end_date=end_date,
            reason=reason,
        )


class CancelSubscriptionPresenter:
    """Coordinate subscription cancellation validation and confirmation."""

    def __init__(
        self,
        member: Dict[str, Any],
        subscription_service: Optional[SubscriptionLifecycleService] = None,
    ) -> None:
        self.member = member
        self.subscription_service = (
            subscription_service or SubscriptionLifecycleService()
        )

    def confirm_cancel(self, reason: str) -> Dict[str, Any]:
        """Submit subscription cancellation request."""
        sub_id = str(self.member.get("subscription_id", "") or "")
        return self.subscription_service.cancel_subscription(
            subscription_id=sub_id,
            reason=reason.strip(),
        )

    def format_success_message(self) -> str:
        """Build confirmation message after cancellation succeeds."""
        member_name = self.member.get("name", "")
        pkg_name = self.member.get("package_name", "gói tập")
        return (
            f"Đã hủy gói {pkg_name} của hội viên {member_name} thành công."
        )
