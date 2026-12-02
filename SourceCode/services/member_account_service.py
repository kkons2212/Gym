"""Member account registration and profile management service (UC02.1)."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any, Dict, Optional, Tuple

from constants import PaymentMethod
from Database.db_connection import db
from exceptions import (
    DuplicateUserException,
    PackageNotFoundException,
    ValidationException,
)
from models.admin import Admin
from models.invoice import Invoice
from models.member import Member
from models.package_plan import PackagePlan
from models.user import User
from repositories.invoice_repository import InvoiceRepository
from repositories.notification_repository import NotificationRepository
from repositories.package_plan_repository import PackagePlanRepository
from repositories.subscription_repository import SubscriptionRepository
from repositories.user_repository import UserRepository
from services.invoice_service import InvoiceService

logger = logging.getLogger(__name__)


class MemberAccountService:
    """Service coordinating member registration and profile updates."""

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

    def validate_registration(
        self,
        full_name: str,
        phone: str,
        plan_id: str,
        payment_method: str = PaymentMethod.VIETQR.value,
        email: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        start_date: Optional[date] = None,
    ) -> PackagePlan:
        """Validate a registration before a payment request is presented."""
        return self.validate_registration_inputs(
            full_name,
            phone,
            plan_id,
            payment_method,
            email,
            username,
            password,
            start_date,
        )[4]

    def validate_registration_inputs(
        self,
        full_name: str,
        phone: str,
        plan_id: str,
        payment_method: str,
        email: Optional[str],
        username: Optional[str] = None,
        password: Optional[str] = None,
        start_date: Optional[date] = None,
    ) -> Tuple[str, str, Optional[str], str, PackagePlan]:
        """Validate registration fields and repository uniqueness checks."""
        clean_name, clean_phone, clean_email, clean_user = (
            Member.validate_registration_fields(
                full_name=full_name,
                phone=phone,
                email=email,
                username=username,
                password=password,
            )
        )

        if clean_user and self.user_repo.find_by_username(clean_user):
            raise DuplicateUserException("Tên đăng nhập", clean_user)

        clean_method = Invoice.normalize_payment_method(payment_method)

        if self.user_repo.find_by_phone(clean_phone):
            raise DuplicateUserException("Số điện thoại", clean_phone)

        if start_date is not None and start_date < date.today():
            raise ValidationException(
                "Ngày bắt đầu hiệu lực không được trước ngày hiện tại.",
                "start_date",
            )

        plan = self.plan_repo.get_by_id(plan_id)
        if not plan or not plan.is_available():
            raise PackageNotFoundException(plan_id)

        return clean_name, clean_phone, clean_email, clean_method, plan

    def register_member_with_package(
        self,
        full_name: str,
        phone: str,
        plan_id: str,
        payment_method: str = PaymentMethod.VIETQR.value,
        email: Optional[str] = None,
        admin_id: Optional[str] = "ADMIN",
        assigned_pt_id: Optional[str] = None,
        gender: Optional[int] = 1,
        invoice_code: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        start_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Register a new member, subscription, invoice, and notice atomically."""
        (
            clean_name,
            clean_phone,
            clean_email,
            clean_method,
            plan,
        ) = self.validate_registration_inputs(
            full_name,
            phone,
            plan_id,
            payment_method,
            email,
            username,
            password,
            start_date,
        )

        validated_code = Invoice.validate_invoice_code(invoice_code)
        inv_code = (
            validated_code or self.invoice_service.generate_invoice_code()
        )

        admin = Admin(username=admin_id or "ADMIN")
        bundle = admin.build_registration_bundle(
            full_name=clean_name,
            phone=clean_phone,
            plan=plan,
            payment_method=clean_method,
            email=clean_email,
            assigned_pt_id=assigned_pt_id,
            gender=gender,
            invoice_code=inv_code,
            username=username,
            password=password,
            start_date=start_date,
            admin_id=admin_id,
        )

        new_user = bundle["user"]
        new_sub = bundle["subscription"]
        new_invoice = bundle["invoice"]
        new_noti = bundle["notification"]

        with self.db.transaction() as cursor:
            self.user_repo.create_with_cursor(cursor, new_user)
            self.sub_repo.create_with_cursor(cursor, new_sub)
            self.invoice_service.create_with_cursor(cursor, new_invoice)
            self.noti_repo.create_with_cursor(cursor, new_noti)

        logger.info(
            "Đăng ký hội viên thành công: "
            "username=%s, phone=%s, plan=%s, invoice=%s",
            new_user.get_username(),
            clean_phone,
            plan.get_name(),
            new_invoice.get_invoice_code(),
        )

        return {
            "success": True,
            **bundle,
        }

    def update_member_profile(
        self,
        username: str,
        full_name: str,
        phone: str,
        email: Optional[str] = None,
        gender: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Update member full name, phone, email, and gender atomically."""
        clean_username = username.strip() if username else ""
        user = (
            self.user_repo.find_by_username(clean_username)
            if clean_username
            else None
        )
        if not user:
            raise ValidationException("Không tìm thấy hội viên.", "username")

        clean_name = User.validate_full_name(full_name, max_length=50)
        clean_phone = User.normalize_and_validate_phone(phone)

        existing = self.user_repo.find_by_phone(clean_phone)
        if existing and existing.get_username() != clean_username:
            raise DuplicateUserException("Số điện thoại", clean_phone)

        profile = user.update_profile(
            full_name=clean_name,
            phone=clean_phone,
            email=email,
            gender=gender,
        )

        with self.db.transaction() as cursor:
            self.user_repo.update_profile_with_cursor(
                cursor,
                clean_username,
                profile["full_name"],
                profile["phone"],
                profile["email"],
                profile["gender"],
            )

        return {
            "success": True,
            **profile,
        }
