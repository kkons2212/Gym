"""Dialog for cancelling a member's active subscription."""

from __future__ import annotations

from typing import Any, Dict, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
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
    STATUS_DANGER,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


class CancelSubscriptionDialog(QDialog):
    """Confirm irreversible cancellation of a member subscription."""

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

        self.setWindowTitle("Xác nhận hủy đăng ký gói tập")
        self.setFixedWidth(480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        title = QLabel("XÁC NHẬN HỦY ĐĂNG KÝ GÓI TẬP")
        title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
        )
        layout.addWidget(title)

        warning_card = QFrame()
        warning_card.setStyleSheet(
            "background-color: #2D1214; "
            "border: 1px solid #EF4444; border-radius: 8px;"
        )
        warn_layout = QVBoxLayout(warning_card)
        warn_layout.setContentsMargins(14, 12, 14, 12)
        warn_layout.setSpacing(6)

        warn_title = QLabel("⚠ CẢNH BÁO QUAN TRỌNG")
        warn_title.setStyleSheet(
            f"color: {STATUS_DANGER}; font-weight: bold; font-size: 13px; "
            "border: none;"
        )
        warn_layout.addWidget(warn_title)

        warn_body = QLabel(
            "Thao tác này sẽ chấm dứt quyền sử dụng phòng tập của hội viên "
            "ngay lập tức. Toàn bộ lượt tập gym và ca PT còn lại sẽ bị "
            "hủy bỏ theo quy định. Tài khoản đăng nhập của khách hàng vẫn "
            "được bảo lưu."
        )
        warn_body.setWordWrap(True)
        warn_body.setStyleSheet(
            "color: #FCA5A5; font-size: 12px; border: none;"
        )
        warn_layout.addWidget(warn_body)
        layout.addWidget(warning_card)

        summary_row = QHBoxLayout()
        summary_row.setSpacing(12)

        member_col = QVBoxLayout()
        member_col.setSpacing(2)
        lbl_m_hdr = QLabel("Hội viên:")
        lbl_m_hdr.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px;")
        member_name = member.get("name") or "—"
        member_code = member.get("code") or "—"
        lbl_m_val = QLabel(f"{member_name} ({member_code})")
        lbl_m_val.setWordWrap(True)
        lbl_m_val.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 13px; font-weight: bold;"
        )
        member_col.addWidget(lbl_m_hdr)
        member_col.addWidget(lbl_m_val)
        summary_row.addLayout(member_col, 1)

        pkg_col = QVBoxLayout()
        pkg_col.setSpacing(2)
        lbl_p_hdr = QLabel("Gói tập hiện tại:")
        lbl_p_hdr.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px;")
        pkg_name = member.get("package_name") or "Chưa đăng ký"
        expiry = member.get("expiry_date") or "—"
        lbl_p_val = QLabel(pkg_name)
        lbl_p_val.setWordWrap(True)
        lbl_p_val.setStyleSheet(
            f"color: {ACCENT_PRIMARY}; font-size: 13px; font-weight: bold;"
        )
        lbl_p_exp = QLabel(f"Hết hạn: {expiry}")
        lbl_p_exp.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 12px;"
        )
        pkg_col.addWidget(lbl_p_hdr)
        pkg_col.addWidget(lbl_p_val)
        pkg_col.addWidget(lbl_p_exp)
        summary_row.addLayout(pkg_col, 1)
        layout.addLayout(summary_row)

        reason_lbl = QLabel(
            "Lý do hủy gói (bắt buộc, tối thiểu 10 ký tự) *"
        )
        reason_lbl.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 12px; font-weight: 600;"
        )
        layout.addWidget(reason_lbl)

        self.txt_reason = QPlainTextEdit()
        self.txt_reason.setFixedHeight(80)
        self.txt_reason.setPlaceholderText(
            "Nhập lý do khách hàng yêu cầu hủy gói..."
        )
        layout.addWidget(self.txt_reason)

        self.lbl_error = QLabel()
        self.lbl_error.setWordWrap(True)
        self.lbl_error.setStyleSheet(
            f"color: {STATUS_DANGER}; font-size: 12px; font-weight: 500;"
        )
        self.lbl_error.hide()
        layout.addWidget(self.lbl_error)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.btn_keep = QPushButton("Giữ Lại Gói")
        self.btn_keep.setFixedHeight(38)
        self.btn_keep.setDefault(True)
        self.btn_keep.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_keep.clicked.connect(self.reject)

        self.btn_confirm = QPushButton("Xác Nhận Hủy Gói")
        self.btn_confirm.setFixedHeight(38)
        self.btn_confirm.setProperty("danger", True)
        self.btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_confirm.clicked.connect(self.confirm_cancel)

        btn_row.addWidget(self.btn_keep)
        btn_row.addWidget(self.btn_confirm)
        layout.addLayout(btn_row)

    def confirm_cancel(self) -> None:
        """Submit subscription cancellation request via SubscriptionLifecycleService."""
        self.lbl_error.clear()
        self.lbl_error.hide()

        sub_id = str(self.member.get("subscription_id", "") or "")
        reason = self.txt_reason.toPlainText().strip()

        try:
            self.result_data = self.subscription_service.cancel_subscription(
                subscription_id=sub_id,
                reason=reason,
            )
        except (ValidationException, DatabaseTransactionException) as err:
            self.lbl_error.setText(str(err))
            self.lbl_error.show()
            return

        member_name = self.member.get("name", "")
        pkg_name = self.member.get("package_name", "gói tập")
        QMessageBox.information(
            self,
            "Thành Công",
            f"Đã hủy gói {pkg_name} của hội viên {member_name} thành công.",
        )
        self.accept()
