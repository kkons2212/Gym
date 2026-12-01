"""Dialog for freezing an active member subscription."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, Optional

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QDateEdit,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from exceptions import (
    DatabaseTransactionException,
    ValidationException,
)
from services.subscription_lifecycle_service import (
    SubscriptionLifecycleService,
)
from styles.color_tokens import (
    ACCENT_PRIMARY,
    CARD_BG,
    STATUS_DANGER,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


class FreezeSubscriptionDialog(QDialog):
    """Collect freeze date range and reason, showing projected expiry."""

    def __init__(
        self,
        member: Dict[str, Any],
        parent=None,
        subscription_service: Optional[SubscriptionLifecycleService] = None,
    ) -> None:
        super().__init__(parent)
        self.member = member
        self.subscription_service = (
            subscription_service or SubscriptionLifecycleService()
        )
        self.result_data: Optional[Dict[str, Any]] = None

        self.setWindowTitle("Bảo Lưu Gói Tập Hội Viên")
        self.setFixedWidth(480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        title = QLabel("BẢO LƯU GÓI TẬP HỘI VIÊN")
        title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
        )
        layout.addWidget(title)

        summary_card = QFrame()
        summary_card.setObjectName("cardFrame")
        summary_layout = QVBoxLayout(summary_card)
        summary_layout.setContentsMargins(14, 12, 14, 12)
        summary_layout.setSpacing(6)

        name = member.get("name") or "—"
        code = member.get("code") or "—"
        package_name = member.get("package_name") or "Chưa đăng ký"
        expiry_date = member.get("expiry_date") or "—"

        lbl_member = QLabel(f"{name} ({code})")
        lbl_member.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 15px; font-weight: bold;"
        )
        summary_layout.addWidget(lbl_member)

        lbl_pkg = QLabel(
            f"Gói tập: {package_name}  •  Hạn hiện tại: {expiry_date}"
        )
        lbl_pkg.setWordWrap(True)
        lbl_pkg.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 13px;"
        )
        summary_layout.addWidget(lbl_pkg)
        layout.addWidget(summary_card)

        date_row = QHBoxLayout()
        date_row.setSpacing(12)

        today_qdate = QDate.currentDate()
        self.dp_start = QDateEdit()
        self.dp_start.setFixedHeight(36)
        self.dp_start.setCalendarPopup(True)
        self.dp_start.setDisplayFormat("dd/MM/yyyy")
        self.dp_start.setMinimumDate(today_qdate)
        self.dp_start.setDate(today_qdate)
        date_row.addWidget(
            self._wrap_field("Ngày bắt đầu nghỉ:", self.dp_start), 1
        )

        self.dp_end = QDateEdit()
        self.dp_end.setFixedHeight(36)
        self.dp_end.setCalendarPopup(True)
        self.dp_end.setDisplayFormat("dd/MM/yyyy")
        self.dp_end.setDate(today_qdate.addDays(7))
        date_row.addWidget(
            self._wrap_field("Ngày tập lại:", self.dp_end), 1
        )
        layout.addLayout(date_row)

        self.txt_reason = QLineEdit()
        self.txt_reason.setFixedHeight(36)
        self.txt_reason.setPlaceholderText(
            "Nhập lý do bảo lưu (ví dụ: Đi công tác, điều trị chấn thương...)"
        )
        layout.addWidget(
            self._wrap_field("Lý do bảo lưu *:", self.txt_reason)
        )

        proj_card = QFrame()
        proj_card.setStyleSheet(
            f"background-color: {CARD_BG}; "
            f"border: 1px solid {ACCENT_PRIMARY}; border-radius: 8px;"
        )
        proj_layout = QVBoxLayout(proj_card)
        proj_layout.setContentsMargins(12, 10, 12, 10)
        proj_layout.setSpacing(4)

        self.lbl_days_frozen = QLabel("Số ngày bảo lưu: 0 ngày")
        self.lbl_days_frozen.setStyleSheet(
            f"color: {ACCENT_PRIMARY}; font-weight: bold; font-size: 13px; "
            "border: none;"
        )
        proj_layout.addWidget(self.lbl_days_frozen)

        self.lbl_projected_end = QLabel("Hạn mới dự kiến: ...")
        self.lbl_projected_end.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 13px; border: none;"
        )
        proj_layout.addWidget(self.lbl_projected_end)

        self.lbl_auto_unfreeze = QLabel("Tự động mở lại vào ngày: ...")
        self.lbl_auto_unfreeze.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 12px; border: none;"
        )
        proj_layout.addWidget(self.lbl_auto_unfreeze)
        layout.addWidget(proj_card)

        self.lbl_error = QLabel()
        self.lbl_error.setWordWrap(True)
        self.lbl_error.setStyleSheet(
            f"color: {STATUS_DANGER}; font-size: 12px; font-weight: 500;"
        )
        self.lbl_error.hide()
        layout.addWidget(self.lbl_error)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.btn_cancel = QPushButton("Hủy Bỏ")
        self.btn_cancel.setFixedHeight(38)
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_confirm = QPushButton("Xác Nhận Bảo Lưu")
        self.btn_confirm.setFixedHeight(38)
        self.btn_confirm.setProperty("primary", True)
        self.btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_confirm.clicked.connect(self.confirm_freeze)

        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_confirm)
        layout.addLayout(btn_row)

        self.dp_start.dateChanged.connect(self.update_projection)
        self.dp_end.dateChanged.connect(self.update_projection)
        self.update_projection()

    def _wrap_field(self, label_text: str, field: QWidget) -> QWidget:
        container = QWidget()
        box = QVBoxLayout(container)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(4)
        lbl = QLabel(label_text)
        lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        box.addWidget(lbl)
        box.addWidget(field)
        return container

    def update_projection(self) -> None:
        """Recalculate frozen days and projected expiry from date pickers."""
        start_qdate = self.dp_start.date()
        end_qdate = self.dp_end.date()
        days = start_qdate.daysTo(end_qdate)

        if days <= 0:
            self.lbl_days_frozen.setText(
                "Số ngày bảo lưu: 0 ngày "
                "(Ngày tập lại phải sau ngày bắt đầu)"
            )
            self.lbl_projected_end.setText("Hạn mới dự kiến: ...")
            self.lbl_auto_unfreeze.setText("Tự động mở lại vào ngày: ...")
            return

        self.lbl_days_frozen.setText(f"Số ngày bảo lưu: {days} ngày")

        raw_expiry = self.member.get("expiry_date")
        projected_str = "..."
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

        self.lbl_projected_end.setText(
            f"Hạn mới dự kiến: {projected_str}"
        )
        auto_unfreeze = end_qdate.toString("dd/MM/yyyy")
        self.lbl_auto_unfreeze.setText(
            f"Tự động mở lại vào ngày: {auto_unfreeze}"
        )

    def confirm_freeze(self) -> None:
        """Submit subscription freeze request through SubscriptionLifecycleService."""
        self.lbl_error.clear()
        self.lbl_error.hide()

        sub_id = str(self.member.get("subscription_id", "") or "")
        try:
            self.result_data = self.subscription_service.freeze_subscription(
                subscription_id=sub_id,
                freeze_start_date=self.dp_start.date().toPyDate(),
                freeze_end_date=self.dp_end.date().toPyDate(),
                reason=self.txt_reason.text(),
            )
        except (ValidationException, DatabaseTransactionException) as err:
            self.lbl_error.setText(str(err))
            self.lbl_error.show()
            return

        self.accept()
