"""Domain Entity Invoice mapped to database table Invoice."""

from __future__ import annotations

from datetime import date, datetime
from typing import ClassVar, Optional, Tuple
from uuid import uuid4

from constants import InvoiceStatus, PaymentMethod, TransactionType
from exceptions import ValidationException
from models.base_model import BaseModel


class Invoice(BaseModel):
    """Thực thể Hóa đơn thanh toán giao dịch phòng tập.

    Thuộc tính:
        invoice_id: Khóa chính (HD001...).
        invoice_code: Mã hóa đơn duy nhất hiển thị cho khách (INV-20261117-XXXX).
        transaction_type: Loại giao dịch (NEW_REGISTRATION, RENEWAL, UPGRADE).
        subtotal_amount: Tiền trước giảm/thuế.
        total_amount: Tổng tiền thực thu (VNĐ).
        payment_method: Phương thức (CASH hoặc VIETQR).
        status: Trạng thái (PAID, REFUNDED, CANCELLED).
        refund_amount: Số tiền hoàn lại nếu có.
        refund_reason: Lý do hoàn tiền.
        paid_at: Ngày thanh toán.
        username: Mã hội viên (FK -> User).
        subscription_id: Mã gói thẻ tạo ra (FK -> MemberSubscription).
        created_by_admin_id: Quản trị viên lập hóa đơn.
        check_in_log_id: Mã log phạt nếu là hóa đơn quá giờ.
    """

    model_fields: ClassVar[Tuple[str, ...]] = (
        "invoice_id",
        "username",
        "subscription_id",
        "invoice_code",
        "transaction_type",
        "subtotal_amount",
        "total_amount",
        "payment_method",
        "status",
        "refund_amount",
        "refund_reason",
        "paid_at",
        "created_by_admin_id",
        "check_in_log_id",
    )

    def __init__(
        self,
        invoice_id: str,
        username: str,
        subscription_id: str,
        invoice_code: Optional[str] = None,
        transaction_type: str = TransactionType.NEW_REGISTRATION.value,
        subtotal_amount: float = 0.0,
        total_amount: float = 0.0,
        payment_method: str = PaymentMethod.VIETQR.value,
        status: str = InvoiceStatus.PAID.value,
        refund_amount: float = 0.0,
        refund_reason: Optional[str] = None,
        paid_at: Optional[date] = None,
        created_by_admin_id: Optional[str] = None,
        check_in_log_id: Optional[str] = None,
    ) -> None:
        self.invoice_id = invoice_id
        self.username = username
        self.subscription_id = subscription_id
        self.invoice_code = invoice_code
        self.transaction_type = transaction_type
        self.subtotal_amount = subtotal_amount
        self.total_amount = total_amount
        self.payment_method = payment_method
        self.status = status
        self.refund_amount = refund_amount
        self.refund_reason = refund_reason
        self.paid_at = paid_at
        self.created_by_admin_id = created_by_admin_id
        self.check_in_log_id = check_in_log_id

    @property
    def invoice_id(self) -> str:
        return self._invoice_id

    @invoice_id.setter
    def invoice_id(self, value: str) -> None:
        self._invoice_id = self._validate_non_empty(
            value, "invoice_id", "Mã hóa đơn"
        )

    @property
    def username(self) -> str:
        return self._username

    @username.setter
    def username(self, value: str) -> None:
        self._username = self._validate_non_empty(
            value, "username", "Tên đăng nhập"
        )

    @property
    def subscription_id(self) -> str:
        return self._subscription_id

    @subscription_id.setter
    def subscription_id(self, value: str) -> None:
        self._subscription_id = self._validate_non_empty(
            value, "subscription_id", "Mã thẻ hội viên"
        )

    @property
    def invoice_code(self) -> Optional[str]:
        return self._invoice_code

    @invoice_code.setter
    def invoice_code(self, value: Optional[str]) -> None:
        self._invoice_code = self._validate_optional_non_empty(
            value, "invoice_code", "Số hóa đơn"
        )

    @property
    def transaction_type(self) -> str:
        return self._transaction_type

    @transaction_type.setter
    def transaction_type(self, value: str) -> None:
        self._transaction_type = self._validate_enum_value(
            value,
            TransactionType,
            "transaction_type",
            "Loại giao dịch",
            extra_allowed=("PACKAGE_REGISTRATION",),
        )

    @property
    def subtotal_amount(self) -> float:
        return self._subtotal_amount

    @subtotal_amount.setter
    def subtotal_amount(self, value: float) -> None:
        self._subtotal_amount = float(
            self._validate_non_negative(
                value, "subtotal_amount", "Tiền trước giảm"
            )
        )

    @property
    def total_amount(self) -> float:
        return self._total_amount

    @total_amount.setter
    def total_amount(self, value: float) -> None:
        self._total_amount = float(
            self._validate_non_negative(value, "total_amount", "Tổng tiền")
        )

    @property
    def payment_method(self) -> str:
        return self._payment_method

    @payment_method.setter
    def payment_method(self, value: str) -> None:
        """Kiểm tra tính hợp lệ của phương thức thanh toán (Zero POS rule)."""
        try:
            self._payment_method = self._validate_enum_value(
                value,
                PaymentMethod,
                "payment_method",
                "Phương thức thanh toán",
            )
        except ValidationException as exc:
            raise ValidationException(
                f"Phương thức thanh toán '{value}' không được hỗ trợ. Chỉ chấp nhận CASH hoặc VIETQR.",
                "payment_method",
            ) from exc

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = self._validate_enum_value(
            value, InvoiceStatus, "status", "Trạng thái hóa đơn"
        )

    @property
    def refund_amount(self) -> float:
        return self._refund_amount

    @refund_amount.setter
    def refund_amount(self, value: float) -> None:
        if value is None:
            self._refund_amount = 0.0
            return
        self._refund_amount = float(
            self._validate_non_negative(
                value, "refund_amount", "Số tiền hoàn lại"
            )
        )

    @property
    def refund_reason(self) -> Optional[str]:
        return self._refund_reason

    @refund_reason.setter
    def refund_reason(self, value: Optional[str]) -> None:
        self._refund_reason = self._validate_optional_text(
            value, "refund_reason", "Lý do hoàn tiền"
        )

    @property
    def paid_at(self) -> Optional[date]:
        return self._paid_at

    @paid_at.setter
    def paid_at(self, value: Optional[date]) -> None:
        self._paid_at = self._validate_optional_date(
            value, "paid_at", "Ngày thanh toán"
        )

    @property
    def created_by_admin_id(self) -> Optional[str]:
        return self._created_by_admin_id

    @created_by_admin_id.setter
    def created_by_admin_id(self, value: Optional[str]) -> None:
        self._created_by_admin_id = self._validate_optional_non_empty(
            value, "created_by_admin_id", "Mã quản trị viên"
        )

    @property
    def check_in_log_id(self) -> Optional[str]:
        return self._check_in_log_id

    @check_in_log_id.setter
    def check_in_log_id(self, value: Optional[str]) -> None:
        self._check_in_log_id = self._validate_optional_non_empty(
            value, "check_in_log_id", "Mã nhật ký điểm danh"
        )

    def get_invoice_id(self) -> str:
        return self.invoice_id

    def set_invoice_id(self, value: str) -> None:
        self.invoice_id = value

    def get_username(self) -> str:
        return self.username

    def set_username(self, value: str) -> None:
        self.username = value

    def get_subscription_id(self) -> str:
        return self.subscription_id

    def set_subscription_id(self, value: str) -> None:
        self.subscription_id = value

    def get_invoice_code(self) -> Optional[str]:
        return self.invoice_code

    def set_invoice_code(self, value: Optional[str]) -> None:
        self.invoice_code = value

    def get_transaction_type(self) -> str:
        return self.transaction_type

    def set_transaction_type(self, value: str) -> None:
        self.transaction_type = value

    def get_subtotal_amount(self) -> float:
        return self.subtotal_amount

    def set_subtotal_amount(self, value: float) -> None:
        self.subtotal_amount = value

    def get_total_amount(self) -> float:
        return self.total_amount

    def set_total_amount(self, value: float) -> None:
        self.total_amount = value

    def get_payment_method(self) -> str:
        return self.payment_method

    def set_payment_method(self, value: str) -> None:
        self.payment_method = value

    def get_status(self) -> str:
        return self.status

    def set_status(self, value: str) -> None:
        self.status = value

    def get_refund_amount(self) -> float:
        return self.refund_amount

    def set_refund_amount(self, value: float) -> None:
        self.refund_amount = value

    def get_refund_reason(self) -> Optional[str]:
        return self.refund_reason

    def set_refund_reason(self, value: Optional[str]) -> None:
        self.refund_reason = value

    def get_paid_at(self) -> Optional[date]:
        return self.paid_at

    def set_paid_at(self, value: Optional[date]) -> None:
        self.paid_at = value

    def get_created_by_admin_id(self) -> Optional[str]:
        return self.created_by_admin_id

    def set_created_by_admin_id(self, value: Optional[str]) -> None:
        self.created_by_admin_id = value

    def get_check_in_log_id(self) -> Optional[str]:
        return self.check_in_log_id

    def set_check_in_log_id(self, value: Optional[str]) -> None:
        self.check_in_log_id = value

    @staticmethod
    def generate_code() -> str:
        """Create a unique invoice code for payment transfer details."""
        return (
            f"HD-{datetime.now().strftime('%Y%m%d%H%M%S')}-"
            f"{uuid4().hex[:8].upper()}"
        )

    @staticmethod
    def normalize_payment_method(payment_method: str) -> str:
        """Normalize and validate Zero POS payment method (CASH or VIETQR)."""
        clean_method = (
            payment_method.upper().strip()
            if isinstance(payment_method, str)
            else ""
        )
        if clean_method not in {
            PaymentMethod.CASH.value,
            PaymentMethod.VIETQR.value,
        }:
            raise ValidationException(
                "Chỉ chấp nhận phương thức CASH hoặc VIETQR.",
                "payment_method",
            )
        return clean_method

    @staticmethod
    def validate_invoice_code(invoice_code: Optional[str]) -> Optional[str]:
        """Validate optional invoice code length and non-blank value."""
        if invoice_code is None:
            return None
        clean_code = (
            invoice_code.strip() if isinstance(invoice_code, str) else ""
        )
        if not clean_code or len(clean_code) > 255:
            raise ValidationException(
                "Mã hóa đơn không hợp lệ.", "invoice_code"
            )
        return clean_code

    @classmethod
    def create_paid(
        cls,
        username: str,
        subscription_id: str,
        amount: float,
        payment_method: str = PaymentMethod.VIETQR.value,
        transaction_type: str = TransactionType.NEW_REGISTRATION.value,
        created_by_admin_id: Optional[str] = None,
        invoice_code: Optional[str] = None,
        paid_at: Optional[date] = None,
        invoice_id: Optional[str] = None,
        check_in_log_id: Optional[str] = None,
    ) -> "Invoice":
        """Create a validated PAID Invoice entity."""
        clean_method = cls.normalize_payment_method(payment_method)
        validated_code = cls.validate_invoice_code(invoice_code)
        return cls(
            invoice_id=invoice_id or f"INV{uuid4().hex[:6].upper()}",
            username=username,
            subscription_id=subscription_id,
            invoice_code=validated_code or cls.generate_code(),
            transaction_type=transaction_type,
            subtotal_amount=float(amount),
            total_amount=float(amount),
            payment_method=clean_method,
            status=InvoiceStatus.PAID.value,
            paid_at=paid_at or date.today(),
            created_by_admin_id=created_by_admin_id,
            check_in_log_id=check_in_log_id,
        )
