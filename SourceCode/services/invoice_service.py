"""Invoice domain orchestration service."""

from __future__ import annotations

from datetime import date
from typing import Optional

from mysql.connector.cursor import MySQLCursor

from constants import PaymentMethod, TransactionType
from models.invoice import Invoice
from repositories.invoice_repository import InvoiceRepository


class InvoiceService:
    """Service managing invoice code generation, creation, and persistence."""

    def __init__(
        self,
        invoice_repo: Optional[InvoiceRepository] = None,
    ) -> None:
        self.invoice_repo = invoice_repo or InvoiceRepository()

    @staticmethod
    def generate_invoice_code() -> str:
        """Create a unique invoice code for payment transfer details."""
        return Invoice.generate_code()

    @staticmethod
    def build_paid_invoice(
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
    ) -> Invoice:
        """Construct a validated PAID Invoice domain entity."""
        return Invoice.create_paid(
            username=username,
            subscription_id=subscription_id,
            amount=amount,
            payment_method=payment_method,
            transaction_type=transaction_type,
            created_by_admin_id=created_by_admin_id,
            invoice_code=invoice_code,
            paid_at=paid_at,
            invoice_id=invoice_id,
            check_in_log_id=check_in_log_id,
        )

    def create_with_cursor(
        self, cursor: MySQLCursor, invoice: Invoice
    ) -> None:
        """Persist an invoice within an active database transaction."""
        self.invoice_repo.create_with_cursor(cursor, invoice)
