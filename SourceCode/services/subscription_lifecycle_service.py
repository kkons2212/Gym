"""Subscription lifecycle orchestration service (UC05.1 & UC02.3)."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, Optional

from constants import PaymentMethod
from Database.db_connection import db
from exceptions import PackageNotFoundException, ValidationException
from models.admin import Admin
from models.invoice import Invoice
from models.notification import Notification
from repositories.invoice_repository import InvoiceRepository
from repositories.notification_repository import NotificationRepository
from repositories.package_plan_repository import PackagePlanRepository
from repositories.subscription_repository import SubscriptionRepository
from repositories.user_repository import UserRepository
from services.invoice_service import InvoiceService


class SubscriptionLifecycleService:
    """Service coordinating freeze, cancel, renew, and upgrade workflows."""

    def __init__(
        self,
        user_repo: Optional[UserRepository] = None,
        plan_repo: Optional[PackagePlanRepository] = None,
        sub_repo: Optional[SubscriptionRepository] = None,
        invoice_repo: Optional[InvoiceRepository] = None,
        noti_repo: Optional[NotificationRepository] = None,
        invoice_service: Optional[InvoiceService] = None,
    ) -> None:
        self.user_repo = user_repo or UserRepository()
        self.plan_repo = plan_repo or PackagePlanRepository()
        self.sub_repo = sub_repo or SubscriptionRepository()
        if invoice_service is not None:
            self.invoice_service = invoice_service
            self.invoice_repo = invoice_repo or invoice_service.invoice_repo
        else:
            self.invoice_repo = invoice_repo or InvoiceRepository()
            self.invoice_service = InvoiceService(
                invoice_repo=self.invoice_repo
            )
        self.noti_repo = noti_repo or NotificationRepository()
        self.db = db

    def sync_due_freezes(self, as_of_date: Optional[date] = None) -> int:
        """Activate due scheduled freezes and auto-unfreeze expired ones."""
        if not hasattr(self.sub_repo, "sync_scheduled_freezes"):
            return 0
        reopened = self.sub_repo.sync_scheduled_freezes(
            as_of_date or date.today()
        )
        if not reopened:
            return 0

        with self.db.transaction() as cursor:
            for item in reopened:
                noti = Notification.auto_unfrozen(
                    username=item["username"],
                    freeze_end_date=item.get("freeze_end_date"),
                    end_date=item.get("end_date"),
                )
                self.noti_repo.create_with_cursor(cursor, noti)
        return len(reopened)

    def freeze_subscription(
        self,
        subscription_id: str,
        freeze_start_date: date,
        freeze_end_date: date,
        reason: str,
        today: Optional[date] = None,
        admin_id: Optional[str] = "ADMIN",
    ) -> Dict[str, Any]:
        """Freeze or schedule freeze for an active member subscription."""
        sub = self.sub_repo.get_by_id(subscription_id)
        if not sub:
            raise ValidationException(
                "Không tìm thấy gói đăng ký.", "subscription_id"
            )

        admin = Admin(username=admin_id or "ADMIN")
        freeze_result = admin.freeze_member_subscription(
            subscription=sub,
            freeze_start_date=freeze_start_date,
            freeze_end_date=freeze_end_date,
            reason=reason,
            today=today,
        )

        with self.db.transaction() as cursor:
            updated = self.sub_repo.freeze_with_cursor(
                cursor,
                subscription_id,
                freeze_start_date,
                freeze_end_date,
                freeze_result["new_end_date"],
                freeze_result["status"],
            )
            if not updated:
                raise ValidationException(
                    "Không thể bảo lưu gói tập ở trạng thái hiện tại.",
                    "subscription_id",
                )
            self.noti_repo.create_with_cursor(
                cursor, freeze_result["notification"]
            )

        return {
            "success": True,
            "subscription_id": subscription_id,
            "status": freeze_result["status"],
            "days_frozen": freeze_result["days_frozen"],
            "freeze_start_date": freeze_start_date,
            "freeze_end_date": freeze_end_date,
            "new_end_date": freeze_result["new_end_date"],
        }

    def cancel_subscription(
        self,
        subscription_id: str,
        reason: str,
        admin_id: Optional[str] = "ADMIN",
    ) -> Dict[str, Any]:
        """Cancel an active or frozen subscription while keeping User."""
        sub = self.sub_repo.get_by_id(subscription_id)
        if not sub:
            raise ValidationException(
                "Không tìm thấy gói đăng ký.", "subscription_id"
            )

        admin = Admin(username=admin_id or "ADMIN")
        cancel_result = admin.cancel_member_subscription(
            subscription=sub, reason=reason
        )

        with self.db.transaction() as cursor:
            updated = self.sub_repo.cancel_with_cursor(
                cursor, subscription_id
            )
            if not updated:
                raise ValidationException(
                    "Không thể hủy gói tập ở trạng thái hiện tại.",
                    "subscription_id",
                )
            self.noti_repo.create_with_cursor(
                cursor, cancel_result["notification"]
            )

        return {
            "success": True,
            "subscription_id": subscription_id,
            "status": cancel_result["status"],
        }

    def calculate_renew_or_upgrade_quote(
        self,
        subscription_id: str,
        mode: str,
        months: int = 1,
        new_plan_id: Optional[str] = None,
        today: Optional[date] = None,
        admin_id: Optional[str] = "ADMIN",
    ) -> Dict[str, Any]:
        """Compute quote, dates, and sessions for renewing or upgrading."""
        sub = self.sub_repo.get_by_id(subscription_id)
        if not sub:
            raise ValidationException(
                "Không tìm thấy gói tập của hội viên. "
                "Vui lòng chuyển sang đăng ký gói mới.",
                "subscription_id",
            )

        user = self.user_repo.find_by_username(sub.get_username())
        if not user or not user.is_active():
            raise ValidationException(
                "Tài khoản hội viên đang bị khóa hoặc không hoạt động.",
                "username",
            )

        sub.ensure_renewable_or_upgradable()

        current_plan = self.plan_repo.get_by_id(sub.get_plan_id())
        if not current_plan:
            raise PackageNotFoundException(sub.get_plan_id())

        norm_mode = (mode or "").strip().upper()
        target_plan = (
            self.plan_repo.get_by_id(new_plan_id or "")
            if norm_mode == "UPGRADE"
            else None
        )

        admin = Admin(username=admin_id or "ADMIN")
        return admin.calculate_renew_or_upgrade_quote(
            subscription=sub,
            member_user=user,
            current_plan=current_plan,
            mode=mode,
            months=months,
            target_plan=target_plan,
            requested_plan_id=new_plan_id or "",
            today=today,
        )

    def renew_or_upgrade_subscription(
        self,
        subscription_id: str,
        mode: str,
        payment_method: str = PaymentMethod.VIETQR.value,
        months: int = 1,
        new_plan_id: Optional[str] = None,
        admin_id: Optional[str] = "ADMIN",
        invoice_code: Optional[str] = None,
        today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Renew or upgrade a subscription and record invoice & notice."""
        clean_method = Invoice.normalize_payment_method(payment_method)
        validated_code = Invoice.validate_invoice_code(invoice_code)

        quote = self.calculate_renew_or_upgrade_quote(
            subscription_id,
            mode,
            months=months,
            new_plan_id=new_plan_id,
            today=today,
            admin_id=admin_id,
        )
        sub = self.sub_repo.get_by_id(subscription_id)
        if not sub:
            raise ValidationException(
                "Không tìm thấy gói tập của hội viên.",
                "subscription_id",
            )

        ref_today = today or date.today()
        target_plan = quote["target_plan"]
        inv_code = (
            validated_code or self.invoice_service.generate_invoice_code()
        )

        new_invoice = self.invoice_service.build_paid_invoice(
            username=sub.get_username(),
            subscription_id=subscription_id,
            amount=float(quote["amount"]),
            payment_method=clean_method,
            transaction_type=quote["transaction_type"],
            created_by_admin_id=admin_id,
            invoice_code=inv_code,
            paid_at=ref_today,
        )
        new_noti = Notification.renewed_or_upgraded(
            username=sub.get_username(),
            mode=quote["mode"],
            plan_name=target_plan.get_name(),
            new_end_date=quote["new_end_date"],
            invoice_code=inv_code,
        )
        sub.apply_renew_or_upgrade(quote)

        with self.db.transaction() as cursor:
            updated = self.sub_repo.renew_or_upgrade_with_cursor(
                cursor,
                subscription_id,
                sub.get_plan_id(),
                sub.get_start_date(),
                sub.get_end_date(),
                sub.get_remaining_check_in_sessions(),
                sub.get_remaining_pt_sessions(),
                sub.get_status(),
            )
            if not updated:
                raise ValidationException(
                    "Không thể gia hạn/nâng cấp gói tập "
                    "ở trạng thái hiện tại.",
                    "subscription_id",
                )
            self.invoice_service.create_with_cursor(cursor, new_invoice)
            self.noti_repo.create_with_cursor(cursor, new_noti)

        return {
            "success": True,
            "subscription_id": subscription_id,
            "mode": quote["mode"],
            "plan": target_plan,
            "amount": quote["amount"],
            "new_end_date": quote["new_end_date"],
            "invoice": new_invoice,
            "notification": new_noti,
        }
