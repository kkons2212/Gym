"""Member registration and subscription service (UC02.1 & UC05.1).

Coordinates ACID transactions across User, MemberSubscription, Invoice, and
Notification entities.
"""

from __future__ import annotations

import logging
import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, Optional, Tuple
from uuid import uuid4

from constants import (
    InvoiceStatus,
    PaymentMethod,
    RoleID,
    SubscriptionStatus,
    TransactionType,
    UserStatus,
)
from database.db_connection import db
from exceptions import (
    DuplicateUserException,
    PackageNotFoundException,
    ValidationException,
)
from models.invoice import Invoice
from models.member_subscription import MemberSubscription
from models.notification import Notification
from models.package_plan import PackagePlan
from models.user import User
from repositories.invoice_repository import InvoiceRepository
from repositories.notification_repository import NotificationRepository
from repositories.package_plan_repository import PackagePlanRepository
from repositories.subscription_repository import SubscriptionRepository
from repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class MemberService:
    """Dịch vụ nghiệp vụ quản lý vòng đời Hội viên và Gói đăng ký."""

    def __init__(
        self,
        user_repo: Optional[UserRepository] = None,
        plan_repo: Optional[PackagePlanRepository] = None,
        sub_repo: Optional[SubscriptionRepository] = None,
        invoice_repo: Optional[InvoiceRepository] = None,
        noti_repo: Optional[NotificationRepository] = None,
    ) -> None:
        self.user_repo = user_repo or UserRepository()
        self.plan_repo = plan_repo or PackagePlanRepository()
        self.sub_repo = sub_repo or SubscriptionRepository()
        self.invoice_repo = invoice_repo or InvoiceRepository()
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
    ) -> PackagePlan:
        """Validate a registration before a payment request is presented."""
        return self._validate_registration_inputs(
            full_name,
            phone,
            plan_id,
            payment_method,
            email,
            username,
            password,
        )[4]

    def _validate_registration_inputs(
        self,
        full_name: str,
        phone: str,
        plan_id: str,
        payment_method: str,
        email: Optional[str],
        username: Optional[str] = None,
        password: Optional[str] = None,
    ) -> Tuple[str, str, Optional[str], str, PackagePlan]:
        full_name = full_name.strip() if full_name else ""
        if not full_name:
            raise ValidationException(
                "Họ và tên hội viên không được để trống.", "full_name"
            )

        clean_phone = self._normalize_and_validate_phone(phone)

        if username:
            clean_user = username.strip()
            if len(clean_user) > 10:
                raise ValidationException(
                    "Mã hội viên không được vượt quá 10 ký tự.", "username"
                )
            if not re.match(r"^[A-Za-z0-9_-]+$", clean_user):
                raise ValidationException(
                    "Mã hội viên chỉ được chứa chữ cái, chữ số, "
                    "gạch ngang (-) hoặc gạch dưới (_).",
                    "username",
                )
            if self.user_repo.find_by_username(clean_user):
                raise DuplicateUserException("Tên đăng nhập", clean_user)

        if password is not None and len(password) < 6:
            raise ValidationException(
                "Mật khẩu đăng nhập phải có ít nhất 6 ký tự.", "password"
            )

        email = self._validate_optional_email(email)

        payment_method = payment_method.upper().strip()
        if payment_method not in {
            PaymentMethod.CASH.value,
            PaymentMethod.VIETQR.value,
        }:
            raise ValidationException(
                "Chỉ chấp nhận phương thức CASH hoặc VIETQR.",
                "payment_method",
            )

        existing_phone = self.user_repo.find_by_phone(clean_phone)
        if existing_phone:
            raise DuplicateUserException("Số điện thoại", clean_phone)

        plan = self.plan_repo.get_by_id(plan_id)
        if not plan or not plan.is_available():
            raise PackageNotFoundException(plan_id)

        return full_name, clean_phone, email, payment_method, plan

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
    ) -> Dict[str, Any]:
        """Thực hiện quy trình đăng ký hội viên mới kèm gói tập và hóa đơn.

        Quy trình được thực thi nguyên tử trong một transaction.
        Nếu phát sinh bất kỳ lỗi nào, toàn bộ dữ liệu 4 bảng sẽ được rollback.

        Args:
            full_name: Họ tên hội viên.
            phone: Số điện thoại (chuẩn 10 số).
            plan_id: Mã gói tập lựa chọn.
            payment_method: CASH hoặc VIETQR (nghiêm cấm quẹt thẻ POS).
            email: Địa chỉ email (tùy chọn).
            admin_id: Mã quản trị viên thực hiện giao dịch.
            assigned_pt_id: Mã HLV phụ trách nếu gói có PT.
            gender: Giới tính (1: Nam, 0: Nữ).
            invoice_code: Mã đơn dùng chung với nội dung chuyển khoản VietQR.

        Returns:
            Dict[str, Any]: Kết quả chi tiết của đăng ký.

        Raises:
            ValidationException: Khi thông tin nhập liệu không hợp lệ.
            DuplicateUserException: Số điện thoại đã tồn tại.
            PackageNotFoundException: Gói không tồn tại hoặc đã ngừng bán.
        """
        # 1. Fail-Fast Validation
        (
            full_name,
            clean_phone,
            email,
            payment_method,
            plan,
        ) = self._validate_registration_inputs(
            full_name,
            phone,
            plan_id,
            payment_method,
            email,
            username,
            password,
        )

        if invoice_code is not None:
            invoice_code = invoice_code.strip()
            if not invoice_code or len(invoice_code) > 255:
                raise ValidationException(
                    "Mã hóa đơn không hợp lệ.", "invoice_code"
                )

        # 4. Tính toán thời hạn và số buổi
        today = date.today()
        end_date = today + timedelta(days=plan.duration_days)
        remaining_checkins = plan.max_check_in_sessions
        remaining_pts = plan.total_pt_sessions if plan.is_pt_included else 0

        # 5. Sinh các khóa chính phù hợp kích thước VARCHAR(10) trong Schema
        user_name = (
            username.strip()
            if username and username.strip()
            else f"HV{uuid4().hex[:6].upper()}"
        )
        if username and self.user_repo.find_by_username(user_name):
            raise DuplicateUserException("Tên đăng nhập", user_name)

        sub_id = f"SUB{uuid4().hex[:6].upper()}"
        inv_id = f"INV{uuid4().hex[:6].upper()}"
        noti_id = f"NOT{uuid4().hex[:6].upper()}"
        qr_token = f"GYM-QR-{user_name}-{uuid4().hex[:8].upper()}"
        inv_code = invoice_code or self.generate_invoice_code()

        # 6. Tạo các thực thể Entity
        new_user = User(
            username=user_name,
            role_id=RoleID.MEMBER.value,
            full_name=full_name,
            phone=clean_phone,
            email=email or f"{clean_phone}@gym.vn",
            password_hash=password or "member123",
            gender=gender,
            status=UserStatus.ACTIVE.value,
            created_at=today,
        )

        new_sub = MemberSubscription(
            subscription_id=sub_id,
            username=user_name,
            plan_id=plan.plan_id,
            qr_code=qr_token,
            start_date=today,
            end_date=end_date,
            remaining_check_in_sessions=remaining_checkins,
            remaining_pt_sessions=remaining_pts,
            status=SubscriptionStatus.ACTIVE.value,
            created_at=today,
            assigned_pt_id=assigned_pt_id,
        )

        new_invoice = Invoice(
            invoice_id=inv_id,
            invoice_code=inv_code,
            transaction_type=TransactionType.NEW_REGISTRATION.value,
            subtotal_amount=float(plan.price),
            total_amount=float(plan.price),
            payment_method=payment_method,
            status=InvoiceStatus.PAID.value,
            paid_at=today,
            username=user_name,
            subscription_id=sub_id,
            created_by_admin_id=admin_id,
        )

        new_noti = Notification(
            notification_id=noti_id,
            username=user_name,
            title="Chào mừng hội viên mới!",
            message=(
                "Chúc mừng bạn đã kích hoạt thành công "
                f"gói tập '{plan.name}'. "
                f"Mã QR thẻ tập của bạn: {qr_token}"
            ),
            created_at=datetime.now(),
        )

        # 7. Mở Transaction nguyên tử ghi vào 4 bảng CSDL
        with self.db.transaction() as cursor:
            self.user_repo.create_with_cursor(cursor, new_user)
            self.sub_repo.create_with_cursor(cursor, new_sub)
            self.invoice_repo.create_with_cursor(cursor, new_invoice)
            self.noti_repo.create_with_cursor(cursor, new_noti)

        logger.info(
            "Đăng ký hội viên thành công: "
            "username=%s, phone=%s, plan=%s, invoice=%s",
            user_name,
            clean_phone,
            plan.name,
            inv_code,
        )

        return {
            "success": True,
            "user": new_user,
            "subscription": new_sub,
            "invoice": new_invoice,
            "notification": new_noti,
            "qr_code": qr_token,
        }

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
                freeze_end_str = self._format_date_vn(
                    item.get("freeze_end_date")
                )
                end_date_str = self._format_date_vn(item.get("end_date"))
                noti = Notification(
                    notification_id=f"NOT{uuid4().hex[:6].upper()}",
                    username=item["username"],
                    title="Gói tập đã tự động mở lại",
                    message=(
                        "Gói tập của bạn đã tự động mở lại từ ngày "
                        f"{freeze_end_str}. Hạn sử dụng mới: {end_date_str}."
                    ),
                    created_at=datetime.now(),
                )
                self.noti_repo.create_with_cursor(cursor, noti)
        return len(reopened)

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
        if not clean_username or not self.user_repo.find_by_username(
            clean_username
        ):
            raise ValidationException("Không tìm thấy hội viên.", "username")

        clean_name = full_name.strip() if full_name else ""
        if not clean_name:
            raise ValidationException(
                "Họ và tên hội viên không được để trống.", "full_name"
            )
        if len(clean_name) > 50:
            raise ValidationException(
                "Họ và tên hội viên không được vượt quá 50 ký tự.",
                "full_name",
            )

        clean_phone = self._normalize_and_validate_phone(phone)
        existing = self.user_repo.find_by_phone(clean_phone)
        if existing and existing.username != clean_username:
            raise DuplicateUserException("Số điện thoại", clean_phone)

        clean_email = self._validate_optional_email(email)

        with self.db.transaction() as cursor:
            self.user_repo.update_profile_with_cursor(
                cursor,
                clean_username,
                clean_name,
                clean_phone,
                clean_email,
                gender,
            )

        return {
            "success": True,
            "username": clean_username,
            "full_name": clean_name,
            "phone": clean_phone,
            "email": clean_email,
            "gender": gender,
        }

    def freeze_subscription(
        self,
        subscription_id: str,
        freeze_start_date: date,
        freeze_end_date: date,
        reason: str,
        today: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Freeze or schedule freeze for an active member subscription."""
        ref_today = today or date.today()
        sub = self.sub_repo.get_by_id(subscription_id)
        if not sub:
            raise ValidationException(
                "Không tìm thấy gói đăng ký.", "subscription_id"
            )
        if sub.status != SubscriptionStatus.ACTIVE.value:
            raise ValidationException(
                "Chỉ có thể bảo lưu gói tập đang hoạt động.",
                "subscription_id",
            )
        if (
            sub.freeze_start_date is not None
            and sub.freeze_end_date is not None
        ):
            raise ValidationException(
                "Gói tập này đã có lịch bảo lưu.", "subscription_id"
            )

        if freeze_start_date < ref_today:
            raise ValidationException(
                "Ngày bắt đầu nghỉ không được nằm trong quá khứ.",
                "freeze_start_date",
            )
        if freeze_end_date <= freeze_start_date:
            raise ValidationException(
                "Ngày tập lại phải sau ngày bắt đầu nghỉ ít nhất 1 ngày.",
                "freeze_end_date",
            )

        clean_reason = (reason or "").strip()
        if len(clean_reason) < 3:
            raise ValidationException(
                "Vui lòng nhập lý do bảo lưu gói tập (tối thiểu 3 ký tự).",
                "reason",
            )

        days_frozen = (freeze_end_date - freeze_start_date).days
        new_end_date = (
            sub.end_date + timedelta(days=days_frozen)
            if sub.end_date
            else None
        )
        new_status = (
            SubscriptionStatus.FROZEN.value
            if freeze_start_date <= ref_today
            else SubscriptionStatus.ACTIVE.value
        )

        start_str = freeze_start_date.strftime("%d/%m/%Y")
        end_str = freeze_end_date.strftime("%d/%m/%Y")
        new_end_str = (
            new_end_date.strftime("%d/%m/%Y") if new_end_date else "—"
        )

        with self.db.transaction() as cursor:
            updated = self.sub_repo.freeze_with_cursor(
                cursor,
                subscription_id,
                freeze_start_date,
                freeze_end_date,
                new_end_date,
                new_status,
            )
            if not updated:
                raise ValidationException(
                    "Không thể bảo lưu gói tập ở trạng thái hiện tại.",
                    "subscription_id",
                )
            noti = Notification(
                notification_id=f"NOT{uuid4().hex[:6].upper()}",
                username=sub.username,
                title="Gói tập đã được đăng ký bảo lưu",
                message=(
                    f"Gói tập {subscription_id} đã được đăng ký bảo lưu "
                    f"từ {start_str} đến {end_str} ({days_frozen} ngày). "
                    f"Tự động mở lại vào ngày {end_str}. "
                    f"Hạn mới: {new_end_str}. Lý do: {clean_reason}."
                ),
                created_at=datetime.now(),
            )
            self.noti_repo.create_with_cursor(cursor, noti)

        return {
            "success": True,
            "subscription_id": subscription_id,
            "status": new_status,
            "days_frozen": days_frozen,
            "freeze_start_date": freeze_start_date,
            "freeze_end_date": freeze_end_date,
            "new_end_date": new_end_date,
        }

    def cancel_subscription(
        self, subscription_id: str, reason: str
    ) -> Dict[str, Any]:
        """Cancel an active or frozen subscription while keeping User."""
        sub = self.sub_repo.get_by_id(subscription_id)
        if not sub:
            raise ValidationException(
                "Không tìm thấy gói đăng ký.", "subscription_id"
            )
        if sub.status not in (
            SubscriptionStatus.ACTIVE.value,
            SubscriptionStatus.FROZEN.value,
        ):
            raise ValidationException(
                "Chỉ có thể hủy gói tập đang hoạt động hoặc đang bảo lưu.",
                "subscription_id",
            )

        clean_reason = (reason or "").strip()
        if len(clean_reason) < 10:
            raise ValidationException(
                "Vui lòng nhập lý do hủy gói (tối thiểu 10 ký tự).",
                "reason",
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
            noti = Notification(
                notification_id=f"NOT{uuid4().hex[:6].upper()}",
                username=sub.username,
                title="Gói tập đã bị hủy",
                message=(
                    f"Gói tập {subscription_id} đã bị hủy. "
                    f"Lý do: {clean_reason}."
                ),
                created_at=datetime.now(),
            )
            self.noti_repo.create_with_cursor(cursor, noti)

        return {
            "success": True,
            "subscription_id": subscription_id,
            "status": SubscriptionStatus.CANCELLED.value,
        }

    @staticmethod
    def _normalize_and_validate_phone(phone: str) -> str:
        """Normalize +84 prefix / separators and validate 10-digit VN phone."""
        raw_phone = phone.strip() if phone else ""
        if not raw_phone:
            raise ValidationException(
                "Số điện thoại không được để trống.", "phone"
            )
        clean_phone = re.sub(r"[\s\-\.]", "", raw_phone)
        if clean_phone.startswith("+84"):
            clean_phone = "0" + clean_phone[3:]
        if not re.match(r"^0\d{9}$", clean_phone):
            raise ValidationException(
                f"Số điện thoại '{raw_phone}' không hợp lệ. "
                "Bắt buộc phải là 10 chữ số tại Việt Nam.",
                "phone",
            )
        return clean_phone

    @staticmethod
    def _validate_optional_email(email: Optional[str]) -> Optional[str]:
        """Strip and validate optional email; empty returns None."""
        clean_email = email.strip() if email else ""
        if not clean_email:
            return None
        if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", clean_email):
            raise ValidationException(
                f"Địa chỉ email '{clean_email}' không đúng định dạng.",
                "email",
            )
        return clean_email

    @staticmethod
    def _format_date_vn(value: Any) -> str:
        """Format date-like values to dd/mm/YYYY for notifications."""
        if hasattr(value, "strftime"):
            return value.strftime("%d/%m/%Y")
        return str(value) if value else "—"

    @staticmethod
    def generate_invoice_code() -> str:
        """Create a unique invoice code for payment transfer details."""
        return (
            f"HD-{datetime.now().strftime('%Y%m%d%H%M%S')}-"
            f"{uuid4().hex[:8].upper()}"
        )
