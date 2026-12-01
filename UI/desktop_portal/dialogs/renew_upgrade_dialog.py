"""Dialog for renewing or upgrading a member's gym subscription (UC2.3)."""

from __future__ import annotations

from typing import Any, Dict, Optional

from PyQt6.QtCore import QThreadPool
from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from constants import PaymentMethod
from desktop_portal.dialogs.base_form_dialog import BaseFormDialog
from desktop_portal.dialogs.qr_task import QrGenerationTask
from desktop_portal.dialogs.vietqr_dialog import VietQrPaymentDialog
from desktop_portal.presenters.dialog_presenters import RenewUpgradePresenter
from exceptions import (
    DatabaseTransactionException,
    PackageNotFoundException,
    ValidationException,
)
from repositories.package_plan_repository import PackagePlanRepository
from services.invoice_service import InvoiceService
from services.subscription_lifecycle_service import (
    SubscriptionLifecycleService,
)
from services.vietqr_service import VietQrService
from styles.color_tokens import (
    ACCENT_HOVER,
    ACCENT_PRIMARY,
    BORDER_SUBTLE,
    LAYER_BG,
    STATUS_SUCCESS,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


class RenewUpgradeDialog(BaseFormDialog):
    """Collect renew/upgrade selection, show live quote, and process pay."""

    MONTH_OPTIONS = (
        ("1 tháng", 1),
        ("2 tháng", 2),
        ("3 tháng", 3),
        ("6 tháng", 6),
        ("12 tháng", 12),
    )

    def __init__(
        self,
        member: Dict[str, Any],
        parent=None,
        subscription_service: Optional[SubscriptionLifecycleService] = None,
        invoice_service: Optional[InvoiceService] = None,
        plan_repo: Optional[PackagePlanRepository] = None,
        vietqr_service: Optional[VietQrService] = None,
    ) -> None:
        super().__init__(
            parent,
            title="Gia Hạn / Nâng Cấp Gói Tập",
            fixed_width=520,
            boxed_error=False,
        )
        self.presenter = RenewUpgradePresenter(
            member,
            subscription_service=subscription_service,
            invoice_service=invoice_service,
            plan_repo=plan_repo,
            vietqr_service=vietqr_service,
        )
        self.member = member
        self.invoice_service = self.presenter.invoice_service
        self.subscription_service = self.presenter.subscription_service
        self.plan_repo = self.presenter.plan_repo
        self.vietqr_service = self.presenter.vietqr_service
        self.result_data: Optional[Dict[str, Any]] = None
        self._qr_task: Optional[QrGenerationTask] = None
        self._current_quote: Optional[Dict[str, Any]] = None

        main_layout = self._init_form_layout()

        title = QLabel("GIA HẠN / NÂNG CẤP GÓI TẬP")
        title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
        )
        main_layout.addWidget(title)

        main_layout.addWidget(self._build_summary_card())
        self._build_mode_section(main_layout)
        self._build_selection_section(main_layout)
        main_layout.addWidget(self._build_payment_summary_card())
        self._build_payment_method_section(main_layout)

        main_layout.addWidget(self.lbl_error)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)
        self.btn_cancel = QPushButton("Hủy Bỏ")
        self.btn_cancel.setFixedHeight(40)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_confirm = QPushButton("Xác Nhận Thanh Toán")
        self.btn_confirm.setFixedHeight(40)
        self.btn_confirm.setProperty("primary", True)
        self.btn_confirm.clicked.connect(self.submit_payment)

        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_confirm)
        main_layout.addLayout(btn_layout)

        self._configure_busy_controls(
            widgets=[
                self.btn_cancel,
                self.rb_renew,
                self.rb_upgrade,
                self.cbo_months,
                self.rb_cash,
                self.rb_vietqr,
            ],
            submit_button=self.btn_confirm,
            busy_text="Đang xử lý…",
            idle_text="Xác Nhận Thanh Toán",
        )

        self._load_upgrade_plans()
        self._on_mode_changed()

    def _build_summary_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("cardFrame")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        row1 = QHBoxLayout()
        name = self.member.get("name") or "—"
        code = self.member.get("code") or "—"
        lbl_member = QLabel(f"{name} ({code})")
        lbl_member.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 13px; font-weight: bold;"
        )
        pkg_name = self.member.get("package_name") or "—"
        lbl_plan = QLabel(pkg_name)
        lbl_plan.setStyleSheet(
            f"color: {ACCENT_PRIMARY}; font-size: 13px; font-weight: 600;"
        )
        row1.addWidget(lbl_member)
        row1.addStretch()
        row1.addWidget(lbl_plan)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        expiry = self.member.get("expiry_date") or "—"
        lbl_expiry = QLabel(f"Hết hạn: {expiry}")
        lbl_expiry.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 12px;"
        )
        lbl_sessions = QLabel(self.presenter.format_remaining_sessions())
        lbl_sessions.setStyleSheet(
            f"color: {STATUS_SUCCESS}; font-size: 12px;"
        )
        row2.addWidget(lbl_expiry)
        row2.addStretch()
        row2.addWidget(lbl_sessions)
        layout.addLayout(row2)
        return card

    def _build_mode_section(self, parent_layout: QVBoxLayout) -> None:
        lbl = QLabel("Chọn hình thức thực hiện:")
        lbl.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 12px; font-weight: 600;"
        )
        parent_layout.addWidget(lbl)

        row = QHBoxLayout()
        row.setSpacing(24)
        self.rb_renew = QRadioButton("Gia Hạn Gói Hiện Tại")
        self.rb_upgrade = QRadioButton("Nâng Cấp Lên Gói Khác")
        self.rb_renew.setChecked(True)

        self._mode_group = QButtonGroup(self)
        self._mode_group.addButton(self.rb_renew)
        self._mode_group.addButton(self.rb_upgrade)
        self.rb_renew.toggled.connect(self._on_mode_changed)

        row.addWidget(self.rb_renew)
        row.addWidget(self.rb_upgrade)
        row.addStretch()
        parent_layout.addLayout(row)

    def _build_selection_section(self, parent_layout: QVBoxLayout) -> None:
        self._months_box = QWidget()
        m_layout = QVBoxLayout(self._months_box)
        m_layout.setContentsMargins(0, 0, 0, 0)
        m_layout.setSpacing(4)
        lbl_m = QLabel("Thời gian gia hạn:")
        lbl_m.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        self.cbo_months = QComboBox()
        self.cbo_months.setFixedHeight(36)
        for label, value in self.MONTH_OPTIONS:
            self.cbo_months.addItem(label, value)
        self.cbo_months.currentIndexChanged.connect(self.update_quote)
        m_layout.addWidget(lbl_m)
        m_layout.addWidget(self.cbo_months)
        parent_layout.addWidget(self._months_box)

        self._plans_box = QWidget()
        p_layout = QVBoxLayout(self._plans_box)
        p_layout.setContentsMargins(0, 0, 0, 0)
        p_layout.setSpacing(4)
        lbl_p = QLabel("Chọn gói tập nâng cấp:")
        lbl_p.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        self.cbo_plans = QComboBox()
        self.cbo_plans.setFixedHeight(36)
        self.cbo_plans.currentIndexChanged.connect(self.update_quote)
        p_layout.addWidget(lbl_p)
        p_layout.addWidget(self.cbo_plans)
        parent_layout.addWidget(self._plans_box)

    def _build_payment_summary_card(self) -> QFrame:
        card = QFrame()
        card.setStyleSheet(
            f"background-color: {LAYER_BG}; "
            f"border: 1px solid {BORDER_SUBTLE}; border-radius: 8px;"
        )
        layout = QHBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)

        left = QVBoxLayout()
        left.setSpacing(4)
        hdr = QLabel("TỔNG TIỀN THANH TOÁN:")
        hdr.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 11px; "
            "font-weight: bold; border: none;"
        )
        self.lbl_explanation = QLabel("")
        self.lbl_explanation.setWordWrap(True)
        self.lbl_explanation.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 11px; border: none;"
        )
        self.lbl_new_expiry = QLabel("Hạn mới dự kiến: —")
        self.lbl_new_expiry.setStyleSheet(
            f"color: {ACCENT_HOVER}; font-size: 12px; "
            "font-weight: 600; border: none;"
        )
        left.addWidget(hdr)
        left.addWidget(self.lbl_explanation)
        left.addWidget(self.lbl_new_expiry)

        self.lbl_amount = QLabel("0 đ")
        self.lbl_amount.setStyleSheet(
            f"color: {STATUS_SUCCESS}; font-size: 20px; "
            "font-weight: bold; border: none;"
        )
        layout.addLayout(left, 1)
        layout.addWidget(self.lbl_amount)
        return card

    def _build_payment_method_section(
        self, parent_layout: QVBoxLayout
    ) -> None:
        lbl = QLabel("Phương thức thu tiền:")
        lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        parent_layout.addWidget(lbl)

        row = QHBoxLayout()
        row.setSpacing(20)
        self.rb_cash = QRadioButton("Tiền Mặt")
        self.rb_vietqr = QRadioButton("Chuyển Khoản VietQR")
        self.rb_cash.setChecked(True)

        self._pay_group = QButtonGroup(self)
        self._pay_group.addButton(self.rb_cash)
        self._pay_group.addButton(self.rb_vietqr)

        row.addWidget(self.rb_cash)
        row.addWidget(self.rb_vietqr)
        row.addStretch()
        parent_layout.addLayout(row)

    def _load_upgrade_plans(self) -> None:
        self.cbo_plans.blockSignals(True)
        self.cbo_plans.clear()
        try:
            upgrade_plans = self.presenter.get_upgrade_plans()
        except DatabaseTransactionException as err:
            self.cbo_plans.addItem("Không tải được danh sách gói", None)
            self.cbo_plans.setEnabled(False)
            self._show_error(str(err))
            self.cbo_plans.blockSignals(False)
            return

        if not upgrade_plans:
            self.cbo_plans.addItem(
                "Không có gói cao hơn để nâng cấp", None
            )
            self.cbo_plans.setEnabled(False)
        else:
            self.cbo_plans.setEnabled(True)
            for plan in upgrade_plans:
                text = (
                    f"{plan.name} • {plan.duration_days} ngày "
                    f"({int(plan.price):,} đ)"
                )
                self.cbo_plans.addItem(text, plan.plan_id)
        self.cbo_plans.blockSignals(False)

    def _on_mode_changed(self) -> None:
        is_renew = self.rb_renew.isChecked()
        self._months_box.setVisible(is_renew)
        self.cbo_months.setVisible(is_renew)
        self._plans_box.setVisible(not is_renew)
        self.cbo_plans.setVisible(not is_renew)
        self.update_quote()

    def _current_mode_args(self) -> Dict[str, Any]:
        is_renew = self.rb_renew.isChecked()
        mode = "RENEW" if is_renew else "UPGRADE"
        months = int(self.cbo_months.currentData() or 1)
        new_plan_id = None if is_renew else self.cbo_plans.currentData()
        return {
            "mode": mode,
            "months": months,
            "new_plan_id": new_plan_id,
        }

    def update_quote(self) -> None:
        args = self._current_mode_args()
        quote_view = self.presenter.calculate_quote(**args)
        self._current_quote = quote_view["quote"]
        self.lbl_amount.setText(quote_view["amount_text"])
        self.lbl_new_expiry.setText(quote_view["new_expiry_text"])

        if not quote_view["valid"]:
            if quote_view["error_message"]:
                self._show_error(quote_view["error_message"])
            else:
                self.lbl_explanation.setText(quote_view["explanation_text"])
            self.btn_confirm.setEnabled(False)
            return

        self._clear_error()
        self.lbl_explanation.setText(quote_view["explanation_text"])
        self.btn_confirm.setEnabled(True)

    def _set_busy(self, busy: bool) -> None:
        super()._set_busy(busy)
        if self.cbo_plans.count() > 0 and self.cbo_plans.currentData():
            self.cbo_plans.setEnabled(not busy)

    def submit_payment(self) -> None:
        if self._is_submitting:
            return
        self._clear_error()
        args = self._current_mode_args()
        quote_view = self.presenter.calculate_quote(**args)
        if not quote_view["valid"]:
            if quote_view["error_message"]:
                self._show_error(quote_view["error_message"])
            else:
                self._show_error(quote_view["explanation_text"])
            self.lbl_amount.setText("0 đ")
            self.btn_confirm.setEnabled(False)
            return

        quote = quote_view["quote"]
        amount = int(quote["amount"])
        if self.rb_cash.isChecked():
            self._set_busy(True)
            self._persist_operation(PaymentMethod.CASH.value, None)
            return

        if amount <= 0:
            self._set_busy(True)
            self._persist_operation(PaymentMethod.VIETQR.value, None)
            return

        req = self.presenter.create_vietqr_request(quote)
        invoice_code = req["invoice_code"]
        self._set_busy(True)
        task = QrGenerationTask(
            self.vietqr_service, req["amount"], invoice_code
        )
        task.signals.finished.connect(
            lambda ok, payload: self._on_qr_ready(
                ok, payload, quote, invoice_code
            )
        )
        self._qr_task = task
        QThreadPool.globalInstance().start(task)

    def _on_qr_ready(
        self,
        success: bool,
        payload: str,
        quote: Dict[str, Any],
        invoice_code: str,
    ) -> None:
        self._qr_task = None
        if not success:
            self._set_busy(False)
            self._show_error(payload or "Không thể tạo mã VietQR.")
            return

        try:
            payment_dialog = VietQrPaymentDialog(
                int(quote["amount"]),
                invoice_code,
                quote["target_plan"].name,
                self,
                qr_data_url=payload,
            )
        except ValueError as err:
            self._set_busy(False)
            self._show_error(f"Không thể hiển thị mã QR: {err}")
            return

        if payment_dialog.exec() != QDialog.DialogCode.Accepted:
            self._set_busy(False)
            self._show_error(
                "Giao dịch thanh toán đã bị hủy. Gói tập chưa được cập nhật."
            )
            return

        self._persist_operation(PaymentMethod.VIETQR.value, invoice_code)

    def _persist_operation(
        self, payment_method: str, invoice_code: Optional[str]
    ) -> None:
        args = self._current_mode_args()
        try:
            result = self.presenter.persist_operation(
                mode=args["mode"],
                payment_method=payment_method,
                months=args["months"],
                new_plan_id=args["new_plan_id"],
                invoice_code=invoice_code,
            )
        except (
            ValidationException,
            PackageNotFoundException,
            DatabaseTransactionException,
        ) as err:
            self._set_busy(False)
            self._show_error(str(err))
            return

        self._set_busy(False)
        self.result_data = result
        self._show_success(result)
        self.accept()

    def _show_success(self, result: Dict[str, Any]) -> None:
        QMessageBox.information(
            self,
            "Thành Công",
            self.presenter.format_success_message(result),
        )
