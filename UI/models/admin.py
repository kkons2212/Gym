"""Administrator account model."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, Optional

from constants import DenialReason, PaymentMethod, RoleID, TransactionType, UserStatus
from exceptions import PackageNotFoundException, ValidationException
from models.check_in_log import CheckInLog
from models.invoice import Invoice
from models.member import Member
from models.member_subscription import MemberSubscription
from models.notification import Notification
from models.package_plan import PackagePlan
from models.user import User


class Admin(User):
    """Tài khoản Quản trị viên phòng tập."""

    def __init__(
        self,
        username: str,
        role_id: str = RoleID.ADMIN.value,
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

    def build_registration_bundle(
        self,
        full_name: str,
        phone: str,
        plan: Optional[PackagePlan],
        payment_method: str = PaymentMethod.VIETQR.value,
        email: Optional[str] = None,
        assigned_pt_id: Optional[str] = None,
        gender: Optional[int] = 1,
        invoice_code: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        start_date: Optional[date] = None,
        admin_id: Optional[str] = None,
        today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Construct validated Member, Subscription, Invoice, and Notification."""
        clean_method = Invoice.normalize_payment_method(payment_method)
        validated_code = Invoice.validate_invoice_code(invoice_code)
        ref_today = today or date.today()
        if start_date is not None and start_date < ref_today:
            raise ValidationException(
                "Ngày bắt đầu hiệu lực không được trước ngày hiện tại.",
                "start_date",
            )
        if not plan or not plan.is_available():
            raise PackageNotFoundException(
                plan.get_plan_id() if plan else ""
            )

        new_user = Member.create_new(
            full_name=full_name,
            phone=phone,
            email=email,
            username=username,
            password=password,
            gender=gender,
            created_at=ref_today,
        )
        effective_start = start_date or ref_today
        new_sub = MemberSubscription.create_for_plan(
            username=new_user.get_username(),
            plan=plan,
            start_date=effective_start,
            assigned_pt_id=assigned_pt_id,
            created_at=ref_today,
        )
        inv_code = validated_code or Invoice.generate_code()
        new_invoice = Invoice.create_paid(
            username=new_user.get_username(),
            subscription_id=new_sub.get_subscription_id(),
            amount=float(plan.get_price()),
            payment_method=clean_method,
            transaction_type=TransactionType.NEW_REGISTRATION.value,
            created_by_admin_id=(
                admin_id if admin_id is not None else self.get_username()
            ),
            invoice_code=inv_code,
            paid_at=ref_today,
        )
        new_noti = Notification.welcome(
            username=new_user.get_username(),
            plan_name=plan.get_name(),
            qr_code=new_sub.get_qr_code() or "",
        )
        return {
            "user": new_user,
            "subscription": new_sub,
            "invoice": new_invoice,
            "notification": new_noti,
            "qr_code": new_sub.get_qr_code(),
            "start_date": effective_start,
            "end_date": new_sub.get_end_date(),
        }

    def calculate_renew_or_upgrade_quote(
        self,
        subscription: MemberSubscription,
        member_user: Optional[User],
        current_plan: PackagePlan,
        mode: str,
        months: int = 1,
        target_plan: Optional[PackagePlan] = None,
        requested_plan_id: str = "",
        today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Compute renewal or upgrade quote after validating member and card."""
        if not member_user or not member_user.is_active():
            raise ValidationException(
                "Tài khoản hội viên đang bị khóa hoặc không hoạt động.",
                "username",
            )
        subscription.ensure_renewable_or_upgradable()

        norm_mode = (mode or "").strip().upper()
        if norm_mode not in ("RENEW", "UPGRADE"):
            raise ValidationException(
                "Hình thức không hợp lệ (chọn RENEW hoặc UPGRADE).", "mode"
            )

        if norm_mode == "RENEW":
            return current_plan.calculate_renew_quote(
                subscription, months=months, ref_today=today
            )
        return current_plan.calculate_upgrade_quote(
            subscription,
            target_plan=target_plan,
            requested_plan_id=requested_plan_id,
            ref_today=today,
        )

    def freeze_member_subscription(
        self,
        subscription: MemberSubscription,
        freeze_start_date: date,
        freeze_end_date: date,
        reason: str,
        today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Freeze a member subscription and build its notification."""
        result = subscription.apply_freeze(
            freeze_start_date=freeze_start_date,
            freeze_end_date=freeze_end_date,
            reason=reason,
            today=today,
        )
        noti = Notification.freeze_scheduled(
            username=subscription.get_username(),
            subscription_id=subscription.get_subscription_id(),
            freeze_start_date=freeze_start_date,
            freeze_end_date=freeze_end_date,
            new_end_date=result["new_end_date"],
            reason=result["reason"],
        )
        return {
            **result,
            "success": True,
            "notification": noti,
        }

    def cancel_member_subscription(
        self,
        subscription: MemberSubscription,
        reason: str,
    ) -> Dict[str, Any]:
        """Cancel a member subscription and build its cancellation notice."""
        clean_reason = subscription.cancel(reason)
        noti = Notification.cancelled(
            username=subscription.get_username(),
            subscription_id=subscription.get_subscription_id(),
            reason=clean_reason,
        )
        return {
            "success": True,
            "subscription_id": subscription.get_subscription_id(),
            "status": subscription.get_status(),
            "notification": noti,
        }

    def verify_member_checkin(
        self,
        subscription: MemberSubscription,
        member_user: User,
        plan: Optional[PackagePlan],
        target_date: Optional[date] = None,
        admin_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Evaluate member check-in eligibility and produce the audit log."""
        check_date = target_date or date.today()
        verifier_id = (
            admin_id if admin_id is not None else self.get_username()
        )
        plan_name = plan.get_name() if plan else subscription.get_plan_id()

        if not member_user.is_active():
            reason = DenialReason.USER_LOCKED.value
            log = CheckInLog.create_denied(
                username=member_user.get_username(),
                reason=reason,
                subscription_id=subscription.get_subscription_id(),
                verified_by_admin_id=verifier_id,
            )
            return {
                "eligible": False,
                "reason": reason,
                "denial_code": subscription.classify_denial_code(reason),
                "log": log,
                "plan_name": plan_name,
            }

        is_eligible, reason = subscription.is_eligible_for_checkin(check_date)
        if not is_eligible:
            log = CheckInLog.create_denied(
                username=member_user.get_username(),
                reason=reason,
                subscription_id=subscription.get_subscription_id(),
                verified_by_admin_id=verifier_id,
            )
            return {
                "eligible": False,
                "reason": reason,
                "denial_code": subscription.classify_denial_code(reason),
                "log": log,
                "plan_name": plan_name,
            }

        log = CheckInLog.create_success(
            username=member_user.get_username(),
            subscription_id=subscription.get_subscription_id(),
            verified_by_admin_id=verifier_id,
        )
        return {
            "eligible": True,
            "reason": reason,
            "denial_code": None,
            "log": log,
            "plan_name": plan_name,
        }
