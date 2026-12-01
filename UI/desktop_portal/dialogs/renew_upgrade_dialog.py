"""Dialog for renewing or upgrading a member's gym subscription (UC2.3)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal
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
from desktop_portal.dialogs.vietqr_dialog import VietQrPaymentDialog
from exceptions import (
    DatabaseTransactionException,
    PackageNotFoundException,
    ValidationException,
)
from models.package_plan import PackagePlan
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
    STATUS_DANGER,
    STATUS_SUCCESS,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


class _QrSignals(QObject):
    finished = pyqtSignal(bool, str)


class _QrGenerationTask(QRunnable):
    """Background task generating VietQR payload off the UI thread."""

    def __init__(
        self, service: VietQrService, amount: int, invoice_code: str
    ) -> None:
        super().__init__()
        self.service = service
        self.amount = amount
        self.invoice_code = invoice_code
        self.signals = _QrSignals()

    def run(self) -> None:
        success, result = self.service.generate_qr_payment(
            self.amount, self.invoice_code
        )
        self.signals.finished.emit(success, result)


class RenewUpgradeDialog(QDialog):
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
        super().__init__(parent)
        self.member = member
        self.invoice_service = invoice_service or InvoiceService()
        self.subscription_service = (
            subscription_service
            or SubscriptionLifecycleService(
                invoice_service=self.invoice_service
            )
        )
        self.plan_repo = (
            plan_repo
            or getattr(self.subscription_service, "plan_repo", None)
            or PackagePlanRepository()
        )
        self.vietqr_service = vietqr_service or VietQrService()
        self.result_data: Optional[Dict[str, Any]] = None
        self._is_submitting = False
        self._qr_task: Optional[_QrGenerationTask] = None
        self._current_quote: Optional[Dict[str, Any]] = None

        self.setWindowTitle("Gia Hạn / Nâng Cấp Gói Tập")
        self.setFixedWidth(520)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(14)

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

        self.lbl_error = QLabel()
        self.lbl_error.setWordWrap(True)
        self.lbl_error.setStyleSheet(
            f"color: {STATUS_DANGER}; font-size: 12px; font-weight: 500;"
        )
        self.lbl_error.hide()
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
        lbl_sessions = QLabel(self._format_remaining_sessions())
        lbl_sessions.setStyleSheet(
            f"color: {STATUS_SUCCESS}; font-size: 12px;"
        )
        row2.addWidget(lbl_expiry)
        row2.addStretch()
        row2.addWidget(lbl_sessions)
        layout.addLayout(row2)
        return card

    def _format_remaining_sessions(self) -> str:
        check_ins = self.member.get("check_ins_left")
        if check_ins is None:
            check_ins = self.member.get("remaining_sessions")
        pt_left = self.member.get("sessions_left")

        if check_ins is None:
            base = "Không giới hạn lượt"
        else:
            base = f"Còn {check_ins} lượt"
        if pt_left is not None and int(pt_left) > 0:
            return f"{base} | {pt_left} PT"
        return base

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

    def _resolve_current_price(
        self, active_plans: List[PackagePlan]
    ) -> float:
        sub_id = str(self.member.get("subscription_id") or "")
        sub_repo = getattr(self.subscription_service, "sub_repo", None)
        if sub_repo and sub_id:
            try:
                sub = sub_repo.get_by_id(sub_id)
                if sub is not None:
                    cur = self.plan_repo.get_by_id(sub.plan_id)
                    if cur is not None:
                        return float(cur.price)
            except Exception:
                pass

        pkg_name = self.member.get("package_name")
        for plan in active_plans:
            if plan.name == pkg_name:
                return float(plan.price)
        return float(self.member.get("package_price") or 0.0)

    def _load_upgrade_plans(self) -> None:
        self.cbo_plans.blockSignals(True)
        self.cbo_plans.clear()
        try:
            active_plans = self.plan_repo.get_active_plans()
        except DatabaseTransactionException as err:
            self.cbo_plans.addItem("Không tải được danh sách gói", None)
            self.cbo_plans.setEnabled(False)
            self._show_error(str(err))
            self.cbo_plans.blockSignals(False)
            return

        current_price = self._resolve_current_price(active_plans)
        upgrade_plans = [
            p for p in active_plans if float(p.price) > current_price
        ]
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
            "subscription_id": str(self.member.get("subscription_id") or ""),
            "mode": mode,
            "months": months,
            "new_plan_id": new_plan_id,
        }

    def update_quote(self) -> None:
        args = self._current_mode_args()
        if args["mode"] == "UPGRADE" and not args["new_plan_id"]:
            self._current_quote = None
            self.lbl_amount.setText("0 đ")
            self.lbl_explanation.setText(
                "Không có gói tập cao hơn để nâng cấp."
            )
            self.lbl_new_expiry.setText("Hạn mới dự kiến: —")
            self.btn_confirm.setEnabled(False)
            return

        try:
            quote = self.subscription_service.calculate_renew_or_upgrade_quote(
                **args
            )
        except (
            ValidationException,
            PackageNotFoundException,
            DatabaseTransactionException,
        ) as err:
            self._current_quote = None
            self._show_error(str(err))
            self.lbl_amount.setText("0 đ")
            self.lbl_new_expiry.setText("Hạn mới dự kiến: —")
            self.btn_confirm.setEnabled(False)
            return

        self._current_quote = quote
        self._clear_error()
        self.lbl_amount.setText(f"{int(quote['amount']):,} đ")
        self.lbl_explanation.setText(str(quote.get("explanation") or ""))
        end_val = quote.get("new_end_date")
        if isinstance(end_val, (date, datetime)):
            end_str = end_val.strftime("%Y-%m-%d")
        else:
            end_str = str(end_val or "—")
        self.lbl_new_expiry.setText(f"Hạn mới dự kiến: {end_str}")
        self.btn_confirm.setEnabled(True)

    def _show_error(self, message: str) -> None:
        self.lbl_error.setText(message)
        self.lbl_error.show()

    def _clear_error(self) -> None:
        self.lbl_error.clear()
        self.lbl_error.hide()

    def _set_busy(self, busy: bool) -> None:
        self._is_submitting = busy
        self.btn_confirm.setEnabled(not busy)
        self.btn_cancel.setEnabled(not busy)
        self.rb_renew.setEnabled(not busy)
        self.rb_upgrade.setEnabled(not busy)
        self.cbo_months.setEnabled(not busy)
        if self.cbo_plans.count() > 0 and self.cbo_plans.currentData():
            self.cbo_plans.setEnabled(not busy)
        self.rb_cash.setEnabled(not busy)
        self.rb_vietqr.setEnabled(not busy)
        self.btn_confirm.setText(
            "Đang xử lý…" if busy else "Xác Nhận Thanh Toán"
        )

    def submit_payment(self) -> None:
        if self._is_submitting:
            return
        self._clear_error()
        args = self._current_mode_args()
        try:
            quote = self.subscription_service.calculate_renew_or_upgrade_quote(
                **args
            )
        except (
            ValidationException,
            PackageNotFoundException,
            DatabaseTransactionException,
        ) as err:
            self._show_error(str(err))
            self.lbl_amount.setText("0 đ")
            self.btn_confirm.setEnabled(False)
            return

        amount = int(quote["amount"])
        if self.rb_cash.isChecked():
            self._set_busy(True)
            self._persist_operation(PaymentMethod.CASH.value, None)
            return

        if amount <= 0:
            self._set_busy(True)
            self._persist_operation(PaymentMethod.VIETQR.value, None)
            return

        invoice_code = self.invoice_service.generate_invoice_code()
        self._set_busy(True)
        task = _QrGenerationTask(self.vietqr_service, amount, invoice_code)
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
            result = self.subscription_service.renew_or_upgrade_subscription(
                subscription_id=args["subscription_id"],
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
        plan = result.get("plan")
        plan_name = getattr(plan, "name", "") or "gói tập"
        end_val = result.get("new_end_date")
        if isinstance(end_val, (date, datetime)):
            end_str = end_val.strftime("%Y-%m-%d")
        else:
            end_str = str(end_val or "—")
        QMessageBox.information(
            self,
            "Thành Công",
            f"Thao tác thành công! Gói {plan_name} có hiệu lực đến "
            f"{end_str}.",
        )

    def reject(self) -> None:
        if self._is_submitting:
            return
        super().reject()

    def closeEvent(self, event) -> None:
        if self._is_submitting:
            event.ignore()
            return
        super().closeEvent(event)
