"""Dialog for freezing an active member subscription."""

from __future__ import annotations

from typing import Any, Dict, Optional

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from desktop_portal.dialogs.base_form_dialog import BaseFormDialog
from desktop_portal.presenters.dialog_presenters import (
    FreezeSubscriptionPresenter,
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
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


class FreezeSubscriptionDialog(BaseFormDialog):
    """Collect freeze date range and reason, showing projected expiry."""

    def __init__(
        self,
        member: Dict[str, Any],
        parent=None,
        subscription_service: Optional[SubscriptionLifecycleService] = None,
    ) -> None:
        super().__init__(
            parent,
            title="Bảo Lưu Gói Tập Hội Viên",
            fixed_width=480,
            boxed_error=False,
        )
        self.presenter = FreezeSubscriptionPresenter(
            member, subscription_service=subscription_service
        )
        self.member = member
        self.subscription_service = self.presenter.subscription_service
        self.result_data: Optional[Dict[str, Any]] = None

        layout = self._init_form_layout()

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

    def update_projection(self) -> None:
        """Recalculate frozen days and projected expiry from date pickers."""
        projection = self.presenter.calculate_projection(
            start_date=self.dp_start.date().toPyDate(),
            end_date=self.dp_end.date().toPyDate(),
        )
        self.lbl_days_frozen.setText(projection["days_text"])
        self.lbl_projected_end.setText(projection["projected_end_text"])
        self.lbl_auto_unfreeze.setText(projection["auto_unfreeze_text"])

    def confirm_freeze(self) -> None:
        """Submit subscription freeze request through presenter."""
        self._clear_error()

        try:
            self.result_data = self.presenter.confirm_freeze(
                start_date=self.dp_start.date().toPyDate(),
                end_date=self.dp_end.date().toPyDate(),
                reason=self.txt_reason.text(),
            )
        except (ValidationException, DatabaseTransactionException) as err:
            self._show_error(str(err))
            return

        self.accept()
