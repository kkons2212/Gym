"""Dialog for registering a member with a live package plan (2-Step Wizard)."""

from __future__ import annotations

from typing import Any, Dict, Optional

from PyQt6.QtCore import QDate, Qt, QThreadPool, QTimer
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from components.qr_widget import QRWidget
from constants import PaymentMethod
from desktop_portal.dialogs.base_form_dialog import BaseFormDialog
from desktop_portal.dialogs.qr_task import QrGenerationTask
from desktop_portal.dialogs.vietqr_dialog import VietQrPaymentDialog
from desktop_portal.presenters.dialog_presenters import RegisterMemberPresenter
from exceptions import (
    DatabaseTransactionException,
    DuplicateUserException,
    PackageNotFoundException,
    ValidationException,
)
from models.package_plan import PackagePlan
from repositories.package_plan_repository import PackagePlanRepository
from services.invoice_service import InvoiceService
from services.member_account_service import MemberAccountService
from services.vietqr_service import VietQrService
from utils.date_formatter import format_date_vn


class _PaymentMethodRadioAdapter:
    """Adapter providing isChecked/setChecked compatibility for test suites."""

    def __init__(self, combo: QComboBox, method: str) -> None:
        self._combo = combo
        self._method = method

    def isChecked(self) -> bool:
        return self._combo.currentData() == self._method

    def setChecked(self, checked: bool) -> None:
        if checked:
            idx = self._combo.findData(self._method)
            if idx >= 0:
                self._combo.setCurrentIndex(idx)

    def setEnabled(self, enabled: bool) -> None:
        pass


class RegisterMemberDialog(BaseFormDialog):
    """Collect registration details and save after payment confirmation."""

    def __init__(
        self,
        parent=None,
        account_service: Optional[MemberAccountService] = None,
        invoice_service: Optional[InvoiceService] = None,
        vietqr_service: Optional[VietQrService] = None,
        preferred_plan_id: Optional[str] = None,
        plan_repo: Optional[PackagePlanRepository] = None,
    ) -> None:
        super().__init__(
            parent,
            title="Đăng ký hội viên mới",
            fixed_width=560,
            boxed_error=False,
        )
        self.presenter = RegisterMemberPresenter(
            account_service=account_service,
            invoice_service=invoice_service,
            vietqr_service=vietqr_service,
            plan_repo=plan_repo,
        )
        self.invoice_service = self.presenter.invoice_service
        self.account_service = self.presenter.account_service
        self.plan_repo = self.presenter.plan_repo
        self.vietqr_service = self.presenter.vietqr_service
        self.preferred_plan_id = preferred_plan_id
        self._qr_task: Optional[QrGenerationTask] = None
        self._plans_by_id = self.presenter.plans_by_id

        main_layout = self._init_form_layout()

        title = QLabel("ĐĂNG KÝ HỘI VIÊN MỚI & KÍCH HOẠT GÓI (2-STEP)")
        title.setObjectName("pageTitle")
        title.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #F8FAFC;"
        )
        main_layout.addWidget(title)

        main_layout.addWidget(self._build_step1_card())
        main_layout.addWidget(self._build_step2_card())

        self.rb_cash = _PaymentMethodRadioAdapter(
            self.cbo_payment_method, PaymentMethod.CASH.value
        )
        self.rb_vietqr = _PaymentMethodRadioAdapter(
            self.cbo_payment_method, PaymentMethod.VIETQR.value
        )

        self.status_label = self.lbl_error
        main_layout.addWidget(self.status_label)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(12)

        self.cancel_button = QPushButton("Hủy")
        self.cancel_button.setFixedHeight(40)
        self.cancel_button.clicked.connect(self.reject)

        self.submit_button = QPushButton("✓ Hoàn tất đăng ký")
        self.submit_button.setFixedHeight(40)
        self.submit_button.setProperty("primary", True)
        self.submit_button.clicked.connect(self.save_member)

        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.submit_button)
        main_layout.addLayout(button_layout)

        self._configure_busy_controls(
            widgets=[
                self.cancel_button,
                self.txt_code,
                self.cbo_gender,
                self.txt_name,
                self.txt_phone,
                self.txt_email,
                self.txt_password,
                self.cbo_package,
                self.dp_start_date,
                self.cbo_payment_method,
            ],
            submit_button=self.submit_button,
            busy_text="Đang lưu dữ liệu…",
            idle_text="✓ Hoàn tất đăng ký",
        )

        self._load_active_plans()
        self.txt_name.returnPressed.connect(self.save_member)
        self.txt_phone.returnPressed.connect(self.save_member)
        self.txt_email.returnPressed.connect(self.save_member)
        self.txt_code.returnPressed.connect(self.save_member)
        self.txt_password.returnPressed.connect(self.save_member)
        QTimer.singleShot(0, self.txt_name.setFocus)

    def _build_step1_card(self) -> QFrame:
        step1_card = QFrame()
        step1_card.setObjectName("cardFrame")
        step1_layout = QVBoxLayout(step1_card)
        step1_layout.setContentsMargins(16, 14, 16, 14)
        step1_layout.setSpacing(10)

        step1_header = QLabel("BƯỚC 1: THÔNG TIN CÁ NHÂN HỘI VIÊN")
        step1_header.setStyleSheet(
            "color: #38BDF8; font-weight: bold; font-size: 12px;"
        )
        step1_layout.addWidget(step1_header)

        row1_layout = QHBoxLayout()
        row1_layout.setSpacing(12)

        self.txt_code = self._create_input_field(
            "VD: MBR-0010 (Tối đa 10 ký tự)", "username", max_length=10
        )
        row1_layout.addWidget(
            self._wrap_field(
                "Mã hội viên (Để trống để tự sinh mã):",
                self.txt_code,
                "username",
            ),
            6,
        )

        self.cbo_gender = QComboBox()
        self.cbo_gender.setFixedHeight(36)
        self.cbo_gender.addItem("Nam", 1)
        self.cbo_gender.addItem("Nữ", 0)
        self.cbo_gender.addItem("Khác", None)
        row1_layout.addWidget(
            self._wrap_field("Giới tính:", self.cbo_gender), 4
        )
        step1_layout.addLayout(row1_layout)

        row2_layout = QHBoxLayout()
        row2_layout.setSpacing(12)

        self.txt_name = self._create_input_field(
            "Ví dụ: Nguyễn Văn An", "full_name"
        )
        row2_layout.addWidget(
            self._wrap_field("Họ và tên (*):", self.txt_name, "full_name"),
            6,
        )

        self.txt_phone = self._create_input_field(
            "10 chữ số, ví dụ 0988112233", "phone", max_length=10
        )
        row2_layout.addWidget(
            self._wrap_field(
                "Số điện thoại (*):", self.txt_phone, "phone"
            ),
            4,
        )
        step1_layout.addLayout(row2_layout)

        self.txt_email = self._create_input_field(
            "Không bắt buộc (ví dụ: member@example.com)", "email"
        )
        step1_layout.addWidget(
            self._wrap_field("Email liên hệ:", self.txt_email, "email")
        )

        self.txt_password = self._create_input_field(
            "Nhập mật khẩu (tối thiểu 6 ký tự)...",
            "password",
            is_password=True,
        )
        self.txt_password.setText("123456")
        step1_layout.addWidget(
            self._wrap_field(
                "Mật khẩu đăng nhập (*):", self.txt_password, "password"
            )
        )
        return step1_card

    def _build_step2_card(self) -> QFrame:
        step2_card = QFrame()
        step2_card.setObjectName("cardFrame")
        step2_layout = QVBoxLayout(step2_card)
        step2_layout.setContentsMargins(16, 14, 16, 14)
        step2_layout.setSpacing(10)

        step2_header = QLabel("BƯỚC 2: CHỌN GÓI DỊCH VỤ & THANH TOÁN")
        step2_header.setStyleSheet(
            "color: #38BDF8; font-weight: bold; font-size: 12px;"
        )
        step2_layout.addWidget(step2_header)

        self.cbo_package = QComboBox()
        self.cbo_package.setFixedHeight(36)
        self.cbo_package.setObjectName("packageSelector")
        self.cbo_package.currentIndexChanged.connect(self._update_total_amount)
        step2_layout.addWidget(
            self._wrap_field(
                "Gói tập kích hoạt ngay (*):", self.cbo_package
            )
        )

        row_dates_layout = QHBoxLayout()
        row_dates_layout.setSpacing(12)

        today_qdate = QDate.currentDate()
        self.dp_start_date = QDateEdit()
        self.dp_start_date.setFixedHeight(36)
        self.dp_start_date.setObjectName("registration_start_date")
        self.dp_start_date.setCalendarPopup(True)
        self.dp_start_date.setDisplayFormat("dd/MM/yyyy")
        self.dp_start_date.setMinimumDate(today_qdate)
        self.dp_start_date.setDate(today_qdate)
        self.dp_start_date.dateChanged.connect(self._update_total_amount)
        self._register_field_error("start_date", self.dp_start_date)
        row_dates_layout.addWidget(
            self._wrap_field(
                "Ngày bắt đầu hiệu lực (*):",
                self.dp_start_date,
                "start_date",
            ),
            1,
        )

        self.txt_end_date = QLineEdit()
        self.txt_end_date.setFixedHeight(36)
        self.txt_end_date.setObjectName("registration_end_date")
        self.txt_end_date.setReadOnly(True)
        self.txt_end_date.setStyleSheet(
            "color: #E2E8F0; background-color: #0F172A;"
        )
        row_dates_layout.addWidget(
            self._wrap_field("Ngày hết hạn dự kiến:", self.txt_end_date),
            1,
        )
        step2_layout.addLayout(row_dates_layout)

        row_pay_layout = QHBoxLayout()
        row_pay_layout.setSpacing(12)

        self.cbo_payment_method = QComboBox()
        self.cbo_payment_method.setFixedHeight(36)
        self.cbo_payment_method.addItem(
            "Tiền mặt (CASH)", PaymentMethod.CASH.value
        )
        self.cbo_payment_method.addItem(
            "Chuyển khoản VietQR", PaymentMethod.VIETQR.value
        )
        row_pay_layout.addWidget(
            self._wrap_field(
                "Hình thức thanh toán:", self.cbo_payment_method
            ),
            1,
        )

        self.txt_total_amount = QLineEdit()
        self.txt_total_amount.setFixedHeight(36)
        self.txt_total_amount.setReadOnly(True)
        self.txt_total_amount.setStyleSheet(
            "font-weight: bold; color: #38BDF8; font-size: 14px; "
            "background-color: #0F172A;"
        )
        row_pay_layout.addWidget(
            self._wrap_field(
                "Tổng tiền thu (VNĐ):", self.txt_total_amount
            ),
            1,
        )
        step2_layout.addLayout(row_pay_layout)
        return step2_card

    def _create_input_field(
        self,
        placeholder: str,
        field_key: str,
        max_length: Optional[int] = None,
        is_password: bool = False,
    ) -> QLineEdit:
        field = QLineEdit()
        field.setFixedHeight(36)
        field.setPlaceholderText(placeholder)
        field.setObjectName(f"registration_{field_key}")
        if max_length:
            field.setMaxLength(max_length)
        if is_password:
            field.setEchoMode(QLineEdit.EchoMode.Password)
        self._register_field_error(field_key, field)
        return field

    def _update_total_amount(self) -> None:
        plan_id = self.cbo_package.currentData()
        summary = self.presenter.calculate_plan_summary(
            plan_id, self.dp_start_date.date().toPyDate()
        )
        self.txt_total_amount.setText(summary["total_text"])
        self.txt_end_date.setText(summary["end_date_text"])

    def _load_active_plans(self) -> None:
        try:
            plans = self.presenter.load_active_plans()
        except DatabaseTransactionException as err:
            self._show_status(str(err))
            self.submit_button.setEnabled(False)
            return

        self._plans_by_id = self.presenter.plans_by_id
        self.cbo_package.clear()
        for plan in plans:
            self.cbo_package.addItem(
                f"{plan.name} - {plan.price:,.0f} đ", plan.plan_id
            )

        if self.preferred_plan_id:
            selected_index = self.cbo_package.findData(self.preferred_plan_id)
            if selected_index >= 0:
                self.cbo_package.setCurrentIndex(selected_index)

        self._update_total_amount()

        if not plans:
            self._show_status("Hiện không có gói tập nào đang mở bán.")
            self.submit_button.setEnabled(False)

    def _show_status(self, message: str) -> None:
        self._show_error(message)

    def _apply_service_error(self, err: Exception) -> None:
        field_key, msg = self.presenter.map_service_error(
            err, self._fields.keys()
        )
        if field_key:
            self._set_field_error(field_key, msg)
        else:
            self._show_status(msg)

    def save_member(self) -> None:
        if self._is_submitting:
            return
        self._clear_errors()

        name = self.txt_name.text().strip()
        phone = self.txt_phone.text().strip()
        email = self.txt_email.text().strip() or None
        username = self.txt_code.text().strip() or None
        password = self.txt_password.text().strip() or None
        plan_id = self.cbo_package.currentData()
        payment_method = (
            self.cbo_payment_method.currentData() or PaymentMethod.CASH.value
        )
        start_date = self.dp_start_date.date().toPyDate()

        validation_error = self.presenter.validate_client_inputs(
            username=username,
            full_name=name,
            phone=phone,
            password=password,
            plan_id=plan_id,
            start_date=start_date,
        )
        if validation_error is not None:
            field_key, message = validation_error
            if field_key:
                self._set_field_error(field_key, message)
            else:
                self._show_status(message)
                self.cbo_package.setFocus()
            return

        self._set_busy(True)
        try:
            plan = self.presenter.validate_registration(
                full_name=name,
                phone=phone,
                plan_id=plan_id,
                payment_method=payment_method,
                email=email,
                username=username,
                password=password,
                start_date=start_date,
            )
        except (
            DuplicateUserException,
            PackageNotFoundException,
            ValidationException,
            DatabaseTransactionException,
        ) as err:
            self._set_busy(False)
            self._apply_service_error(err)
            return

        if payment_method == PaymentMethod.VIETQR.value:
            self._start_vietqr_payment(plan)
        else:
            self._persist_registration(plan, payment_method, None)

    def _persist_registration(
        self,
        plan: PackagePlan,
        payment_method: str,
        invoice_code: Optional[str],
    ) -> None:
        gender = (
            1
            if self.cbo_gender.currentIndex() == 0
            else (0 if self.cbo_gender.currentIndex() == 1 else None)
        )
        try:
            result = self.presenter.persist_registration(
                full_name=self.txt_name.text().strip(),
                phone=self.txt_phone.text().strip(),
                plan_id=plan.plan_id,
                payment_method=payment_method,
                email=self.txt_email.text().strip() or None,
                invoice_code=invoice_code,
                username=self.txt_code.text().strip() or None,
                password=self.txt_password.text().strip() or None,
                gender=gender,
                start_date=self.dp_start_date.date().toPyDate(),
            )
        except (
            DuplicateUserException,
            PackageNotFoundException,
            ValidationException,
            DatabaseTransactionException,
        ) as err:
            self._set_busy(False)
            self._apply_service_error(err)
        else:
            self._set_busy(False)
            self._show_success(result, plan)

    def _start_vietqr_payment(self, plan: PackagePlan) -> None:
        req = self.presenter.create_vietqr_request(plan)
        invoice_code = req["invoice_code"]
        self._set_busy(True)
        self._show_status("Đang tạo mã VietQR…")

        task = QrGenerationTask(
            self.vietqr_service, req["amount"], invoice_code
        )
        task.signals.finished.connect(
            lambda success, payload: self._on_qr_ready(
                success, payload, plan, invoice_code
            )
        )
        self._qr_task = task
        QThreadPool.globalInstance().start(task)

    def _on_qr_ready(
        self,
        success: bool,
        payload: str,
        plan: PackagePlan,
        invoice_code: str,
    ) -> None:
        self._qr_task = None
        if not success:
            self._set_busy(False)
            self._show_status(payload)
            return

        try:
            payment_dialog = VietQrPaymentDialog(
                int(plan.price),
                invoice_code,
                plan.name,
                self,
                qr_data_url=payload,
            )
        except ValueError as err:
            self._set_busy(False)
            self._show_status(f"Không thể hiển thị mã QR: {err}")
            return
        if payment_dialog.exec() == QDialog.DialogCode.Accepted:
            self._show_status("Đã xác nhận nhận tiền. Đang lưu đăng ký...")
            self._persist_registration(
                plan, PaymentMethod.VIETQR.value, invoice_code
            )
        else:
            self._set_busy(False)
            self._clear_error()

    def _show_success(self, result: Dict[str, Any], plan: PackagePlan) -> None:
        member = result["user"]
        success_dialog = QDialog(self)
        success_dialog.setWindowTitle("Đăng ký thành công")
        success_dialog.setFixedSize(360, 430)
        layout = QVBoxLayout(success_dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("ĐĂNG KÝ THÀNH CÔNG")
        title.setObjectName("pageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        start_val = (
            result.get("start_date")
            or getattr(result.get("subscription"), "start_date", None)
            or self.dp_start_date.date().toPyDate()
        )
        end_val = result.get("end_date") or getattr(
            result.get("subscription"), "end_date", None
        )
        _start_str = format_date_vn(start_val)
        _end_str = (
            format_date_vn(end_val)
            if hasattr(end_val, "strftime")
            else self.txt_end_date.text() or "—"
        )
        detail = QLabel(
            f"{member.get_full_name()}\n"
            f"Mã hội viên: {member.get_username()}\n"
            f"Gói tập: {plan.name}"
        )
        detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        detail.setWordWrap(True)
        layout.addWidget(detail)
        layout.addWidget(
            QRWidget(
                data=str(result["qr_code"]),
                size=200,
                caption="Mã QR điểm danh hội viên",
            ),
            alignment=Qt.AlignmentFlag.AlignCenter,
        )

        close_button = QPushButton("Hoàn tất")
        close_button.setProperty("primary", True)
        close_button.clicked.connect(success_dialog.accept)
        layout.addWidget(close_button)
        success_dialog.exec()
        self.accept()
