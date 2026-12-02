"""Dialog for editing a member's profile information."""

from __future__ import annotations

from typing import Any, Dict, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
)

from desktop_portal.dialogs.base_form_dialog import BaseFormDialog
from desktop_portal.presenters.dialog_presenters import EditMemberPresenter
from exceptions import (
    DatabaseTransactionException,
    DuplicateUserException,
    ValidationException,
)
from services.member_account_service import MemberAccountService
from styles.color_tokens import (
    INPUT_BG,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


class EditMemberDialog(BaseFormDialog):
    """Edit member profile details (name, phone, email, gender)."""

    def __init__(
        self,
        member: Dict[str, Any],
        parent=None,
        account_service: Optional[MemberAccountService] = None,
    ) -> None:
        super().__init__(
            parent,
            title="Cập nhật thông tin hội viên",
            fixed_width=480,
            boxed_error=True,
        )
        self.presenter = EditMemberPresenter(
            member, account_service=account_service
        )
        self.member = member
        self.account_service = self.presenter.account_service
        self.result_data: Optional[Dict[str, Any]] = None

        layout = self._init_form_layout()

        title = QLabel("CẬP NHẬT THÔNG TIN HỘI VIÊN")
        title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
        )
        layout.addWidget(title)

        subtitle = QLabel(
            "Chỉnh sửa thông tin hồ sơ và liên hệ của hội viên."
        )
        subtitle.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 12px;"
        )
        layout.addWidget(subtitle)

        initial = self.presenter.get_initial_profile()

        self.txt_username = QLineEdit()
        self.txt_username.setFixedHeight(36)
        self.txt_username.setReadOnly(True)
        self.txt_username.setText(initial["username"])
        self.txt_username.setStyleSheet(
            f"background-color: {INPUT_BG}; color: {TEXT_SECONDARY};"
        )
        layout.addWidget(
            self._wrap_field(
                "Tên đăng nhập / Mã hội viên", self.txt_username
            )
        )

        self.txt_full_name = QLineEdit()
        self.txt_full_name.setFixedHeight(36)
        self.txt_full_name.setPlaceholderText("Nhập họ và tên...")
        self.txt_full_name.setText(initial["full_name"])
        layout.addWidget(
            self._wrap_field("Họ và tên *", self.txt_full_name)
        )

        contact_row = QHBoxLayout()
        contact_row.setSpacing(12)

        self.txt_phone = QLineEdit()
        self.txt_phone.setFixedHeight(36)
        self.txt_phone.setPlaceholderText("0901234567")
        self.txt_phone.setText(initial["phone"])
        contact_row.addWidget(
            self._wrap_field("Số điện thoại *", self.txt_phone), 1
        )

        self.txt_email = QLineEdit()
        self.txt_email.setFixedHeight(36)
        self.txt_email.setPlaceholderText("email@gymsystem.vn")
        self.txt_email.setText(initial["email"])
        contact_row.addWidget(
            self._wrap_field("Địa chỉ Email", self.txt_email), 1
        )
        layout.addLayout(contact_row)

        self.cbo_gender = QComboBox()
        self.cbo_gender.setFixedHeight(36)
        self.cbo_gender.addItem("Nam", 1)
        self.cbo_gender.addItem("Nữ", 0)
        self.cbo_gender.addItem("Khác", 2)
        gender = initial["gender"]
        if gender is not None:
            idx = self.cbo_gender.findData(gender)
            if idx >= 0:
                self.cbo_gender.setCurrentIndex(idx)
        layout.addWidget(
            self._wrap_field("Giới tính", self.cbo_gender)
        )

        layout.addWidget(self.lbl_error)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.btn_cancel = QPushButton("Đóng")
        self.btn_cancel.setFixedHeight(38)
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton("✓ Lưu Thay Đổi")
        self.btn_save.setFixedHeight(38)
        self.btn_save.setProperty("primary", True)
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.clicked.connect(self.save_changes)

        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_save)
        layout.addLayout(btn_row)

        self.txt_full_name.returnPressed.connect(self.save_changes)
        self.txt_phone.returnPressed.connect(self.save_changes)
        self.txt_email.returnPressed.connect(self.save_changes)

    def save_changes(self) -> None:
        """Validate and persist updated member profile via presenter."""
        self._clear_error()

        username = self.txt_username.text().strip()
        full_name = self.txt_full_name.text().strip()
        phone = self.txt_phone.text().strip()
        email = self.txt_email.text().strip() or None
        gender = self.cbo_gender.currentData()

        try:
            self.result_data = self.presenter.save_changes(
                username=username,
                full_name=full_name,
                phone=phone,
                email=email,
                gender=gender,
            )
        except (
            ValidationException,
            DuplicateUserException,
            DatabaseTransactionException,
        ) as err:
            self._show_error(str(err))
            return

        QMessageBox.information(
            self,
            "Thành Công",
            f"Đã cập nhật thông tin hội viên {full_name} ({username}) thành công.",
        )
        self.accept()
