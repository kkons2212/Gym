"""Domain Entity Invoice mapped to database table Invoice."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from constants import InvoiceStatus, PaymentMethod, TransactionType
from exceptions import ValidationException
from models.base_model import BaseModel


@dataclass
class Invoice(BaseModel):
    """Thực thể Hóa đơn thanh toán giao dịch phòng tập.

    Thuộc tính:
        invoice_id: Khóa chính (HD001...).
        invoice_code: Mã hóa đơn duy nhất hiển thị cho khách (INV-20261117-XXXX).
        transaction_type: Loại giao dịch (NEW_REGISTRATION, RENEWAL).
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

    invoice_id: str
    username: str
    subscription_id: str
    invoice_code: Optional[str] = None
    transaction_type: str = TransactionType.NEW_REGISTRATION.value
    subtotal_amount: float = 0.0
    total_amount: float = 0.0
    payment_method: str = PaymentMethod.VIETQR.value
    status: str = InvoiceStatus.PAID.value
    refund_amount: float = 0.0
    refund_reason: Optional[str] = None
    paid_at: Optional[date] = None
    created_by_admin_id: Optional[str] = None
    check_in_log_id: Optional[str] = None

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

    def __post_init__(self) -> None:
        """Kiểm tra tính hợp lệ của phương thức thanh toán (Zero POS rule)."""
        allowed = {PaymentMethod.CASH.value, PaymentMethod.VIETQR.value}
        if self.payment_method not in allowed:
            raise ValidationException(
                f"Phương thức thanh toán '{self.payment_method}' không được hỗ trợ. Chỉ chấp nhận CASH hoặc VIETQR.",
                "payment_method",
            )
