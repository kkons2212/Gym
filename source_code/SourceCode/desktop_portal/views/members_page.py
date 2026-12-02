"""Live member lookup and registration page."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QShowEvent
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from desktop_portal.dialogs.cancel_subscription_dialog import (
    CancelSubscriptionDialog,
)
from desktop_portal.dialogs.edit_member_dialog import EditMemberDialog
from desktop_portal.dialogs.freeze_subscription_dialog import (
    FreezeSubscriptionDialog,
)
from desktop_portal.dialogs.member_detail_dialog import MemberDetailDialog
from desktop_portal.dialogs.register_member_dialog import RegisterMemberDialog
from desktop_portal.dialogs.renew_upgrade_dialog import RenewUpgradeDialog
from desktop_portal.presenters.members_presenter import MembersPresenter
from exceptions import DatabaseTransactionException
from repositories.subscription_repository import SubscriptionRepository
from services.invoice_service import InvoiceService
from services.member_account_service import MemberAccountService
from services.subscription_lifecycle_service import (
    SubscriptionLifecycleService,
)
from styles.color_tokens import (
    STATUS_DANGER,
    STATUS_SUCCESS,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from utils.date_formatter import format_date


class MembersPage(QWidget):
    """Search members and view their persisted membership details."""

    def __init__(
        self,
        parent=None,
        subscription_repo: Optional[SubscriptionRepository] = None,
        account_service: Optional[MemberAccountService] = None,
        subscription_service: Optional[SubscriptionLifecycleService] = None,
        invoice_service: Optional[InvoiceService] = None,
    ) -> None:
        super().__init__(parent)
        self.presenter = MembersPresenter(
            view=self,
            subscription_repo=subscription_repo,
            account_service=account_service,
            subscription_service=subscription_service,
            invoice_service=invoice_service,
        )
        self.subscription_repo = self.presenter.subscription_repo
        self.invoice_service = self.presenter.invoice_service
        self.account_service = self.presenter.account_service
        self.subscription_service = self.presenter.subscription_service
        self._members: List[Dict[str, Any]] = []
        self._skip_next_show = True

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(16)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(4)
        title = QLabel("QUẢN LÝ HỘI VIÊN & GÓI TẬP")
        title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 20px; font-weight: bold;"
        )
        description = QLabel(
            "Tra cứu thông tin, gia hạn và bảo lưu gói tập (F3)"
        )
        description.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        title_box.addWidget(title)
        title_box.addWidget(description)
        header.addLayout(title_box)
        header.addStretch()

        add_button = QPushButton("  + Đăng Ký Hội Viên Mới  ")
        add_button.setFixedHeight(40)
        add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        add_button.setProperty("primary", True)
        add_button.clicked.connect(self.open_register_dialog)
        header.addWidget(add_button)
        main_layout.addLayout(header)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(16)

        self.txt_search = QLineEdit()
        self.txt_search.setFixedHeight(40)
        self.txt_search.setPlaceholderText(
            "Tìm kiếm theo Họ tên, SĐT, hoặc Mã hội viên..."
        )
        self.txt_search.textChanged.connect(self.filter_table)
        filter_row.addWidget(self.txt_search, 1)

        self._filter_tag = "ALL"
        self._filter_buttons: Dict[str, QPushButton] = {}
        filters_box = QHBoxLayout()
        filters_box.setSpacing(8)

        filter_configs = [
            ("ALL", "Tất cả", TEXT_PRIMARY),
            ("ACTIVE", "Đang Hoạt Động", STATUS_SUCCESS),
            ("FROZEN", "Đang bảo lưu", "#FBBF24"),
            ("EXPIRED", "Đã hết hạn", STATUS_DANGER),
        ]

        for tag, label_text, color in filter_configs:
            btn = QPushButton(label_text)
            btn.setFixedHeight(40)
            btn.setProperty("filterButton", True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if tag == "ALL":
                btn.setProperty("active", True)
            if color != TEXT_PRIMARY:
                btn.setStyleSheet(f"color: {color};")
            btn.clicked.connect(lambda ch, t=tag: self._set_filter(t))
            self._filter_buttons[tag] = btn
            filters_box.addWidget(btn)

        filter_row.addLayout(filters_box)
        main_layout.addLayout(filter_row)

        self.cbo_status = QComboBox()
        self.cbo_status.addItems([
            "Tất cả trạng thái", "Đang hoạt động", "Hết hạn", "Hết lượt",
            "Đang bảo lưu", "Đã hủy", "Chưa đăng ký", "Tạm khóa"
        ])
        self.cbo_status.hide()

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        self.status_label.hide()
        main_layout.addWidget(self.status_label)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            [
                "Mã HV",
                "Họ tên",
                "Số điện thoại",
                "Gói tập hiện tại",
                "Hạn sử dụng",
                "Trạng thái",
                "Thao tác",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.horizontalHeader().setSectionResizeMode(
            6, QHeaderView.ResizeMode.Fixed
        )
        self.table.setColumnWidth(6, 335)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.cellDoubleClicked.connect(self._on_cell_double_clicked)
        main_layout.addWidget(self.table)
        self._displayed_members: List[Dict[str, Any]] = []
        self._load_members()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self._skip_next_show:
            self._skip_next_show = False
            return
        self._load_members()

    def _set_filter(self, tag: str) -> None:
        self._filter_tag = tag
        for btn_tag, btn in self._filter_buttons.items():
            is_active = btn_tag == tag
            btn.setProperty("active", is_active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.filter_table()

    @staticmethod
    def _format_date(value: Any) -> str:
        return format_date(value)

    @classmethod
    def _to_member_view(cls, row: Dict[str, Any]) -> Dict[str, Any]:
        return MembersPresenter.to_member_view(row)

    def _load_members(self) -> None:
        try:
            self._members = self.presenter.load_members()
        except DatabaseTransactionException as err:
            self.status_label.setText(str(err))
            self.status_label.show()
            return

        self.status_label.clear()
        self.status_label.hide()
        self.filter_table()

    def _build_action_cell(
        self, member: Dict[str, Any], action_state: Dict[str, Any]
    ) -> QWidget:
        btn_renew = QPushButton("Gia hạn / Nâng cấp")
        btn_renew.setProperty("tableAction", True)
        btn_renew.setProperty("actionVariant", "success")
        btn_renew.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_renew.clicked.connect(
            lambda ch, m=member: self.open_renew_upgrade_dialog(m)
        )

        btn_edit = QPushButton("Sửa")
        btn_edit.setProperty("tableAction", True)
        btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_edit.clicked.connect(
            lambda ch, m=member: self.open_edit_dialog(m)
        )

        btn_freeze = QPushButton("Bảo lưu")
        btn_freeze.setProperty("tableAction", True)
        btn_freeze.setProperty("actionVariant", "warning")
        btn_freeze.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_freeze.setEnabled(action_state["can_freeze"])
        if action_state["freeze_tooltip"]:
            btn_freeze.setToolTip(action_state["freeze_tooltip"])
        btn_freeze.clicked.connect(
            lambda ch, m=member: self.open_freeze_dialog(m)
        )

        btn_cancel = QPushButton("Hủy gói")
        btn_cancel.setProperty("tableAction", True)
        btn_cancel.setProperty("actionVariant", "danger")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setEnabled(action_state["can_cancel"])
        if action_state["cancel_tooltip"]:
            btn_cancel.setToolTip(action_state["cancel_tooltip"])
        btn_cancel.clicked.connect(
            lambda ch, m=member: self.open_cancel_dialog(m)
        )

        action_widget = QWidget()
        action_widget.btn_renew = btn_renew
        action_widget.btn_edit = btn_edit
        action_widget.btn_freeze = btn_freeze
        action_widget.btn_cancel = btn_cancel
        action_layout = QHBoxLayout(action_widget)
        action_layout.setContentsMargins(4, 2, 4, 2)
        action_layout.setSpacing(6)
        action_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        action_layout.addWidget(btn_renew)
        action_layout.addWidget(btn_edit)
        action_layout.addWidget(btn_freeze)
        action_layout.addWidget(btn_cancel)
        return action_widget

    def render_table(self, members: List[Dict[str, Any]]) -> None:
        self._displayed_members = members
        self.table.setRowCount(len(members))
        for row_index, member in enumerate(members):
            action_state = self.presenter.get_row_action_state(member)
            values = (
                member["code"],
                member["name"],
                member["phone"],
                member["package_name"],
                member["expiry_date"],
                member["status"],
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column == 5:
                    if member["status"] == "Đang hoạt động":
                        color = STATUS_SUCCESS
                    elif member["status"] == "Đang bảo lưu":
                        color = "#FBBF24"
                        if action_state["status_tooltip"]:
                            item.setToolTip(action_state["status_tooltip"])
                    else:
                        color = STATUS_DANGER
                    item.setForeground(QColor(color))
                self.table.setItem(row_index, column, item)

            self.table.setCellWidget(
                row_index, 6, self._build_action_cell(member, action_state)
            )

    def _on_cell_double_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._displayed_members):
            self.open_detail_dialog(self._displayed_members[row])

    def filter_table(self) -> None:
        filtered = self.presenter.filter_members(
            self._members,
            filter_tag=self._filter_tag,
            query=self.txt_search.text(),
        )
        self.render_table(filtered)

    def open_register_dialog(self) -> None:
        dialog = RegisterMemberDialog(
            self,
            account_service=self.account_service,
            invoice_service=self.invoice_service,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._load_members()

    def open_detail_dialog(self, member: Dict[str, Any]) -> None:
        MemberDetailDialog(member, self).exec()

    def open_edit_dialog(self, member: Dict[str, Any]) -> None:
        dialog = EditMemberDialog(
            member, self, account_service=self.account_service
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._load_members()

    def open_freeze_dialog(self, member: Dict[str, Any]) -> None:
        dialog = FreezeSubscriptionDialog(
            member, self, subscription_service=self.subscription_service
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._load_members()

    def open_cancel_dialog(self, member: Dict[str, Any]) -> None:
        dialog = CancelSubscriptionDialog(
            member, self, subscription_service=self.subscription_service
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._load_members()

    def open_renew_upgrade_dialog(self, member: Dict[str, Any]) -> None:
        eligible, denial_message = self.presenter.check_renew_eligibility(
            member
        )
        if not eligible:
            QMessageBox.warning(
                self,
                "Không Đủ Điều Kiện",
                denial_message or "",
            )
            return

        dialog = RenewUpgradeDialog(
            member,
            self,
            subscription_service=self.subscription_service,
            invoice_service=self.invoice_service,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._load_members()
