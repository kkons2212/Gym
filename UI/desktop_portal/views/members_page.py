"""Live member lookup and registration page."""

from __future__ import annotations

from datetime import date, datetime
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
        self.subscription_repo = subscription_repo or SubscriptionRepository()
        self.invoice_service = invoice_service or InvoiceService()
        self.account_service = account_service or MemberAccountService(
            sub_repo=self.subscription_repo,
            invoice_service=self.invoice_service,
        )
        self.subscription_service = (
            subscription_service
            or SubscriptionLifecycleService(
                sub_repo=self.subscription_repo,
                invoice_service=self.invoice_service,
            )
        )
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

        # Search Bar & Status Segmented Filters (1:1 with MembersPage.xaml)
        filter_row = QHBoxLayout()
        filter_row.setSpacing(16)

        self.txt_search = QLineEdit()
        self.txt_search.setFixedHeight(40)
        self.txt_search.setPlaceholderText(
            "Tìm kiếm theo Họ tên, SĐT, hoặc Mã hội viên..."
        )
        self.txt_search.textChanged.connect(self.filter_table)
        filter_row.addWidget(self.txt_search, 1)

        # Status filter buttons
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

        # Compatibility proxy for cbo_status if referenced externally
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
            is_active = (btn_tag == tag)
            btn.setProperty("active", is_active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.filter_table()

    @staticmethod
    def _format_date(value: Any) -> str:
        if isinstance(value, (date, datetime)):
            return value.strftime("%Y-%m-%d")
        return str(value) if value else "—"

    @classmethod
    def _to_member_view(cls, row: Dict[str, Any]) -> Dict[str, Any]:
        today = date.today()
        user_status = row.get("user_status")
        subscription_status = row.get("subscription_status")
        end_date = row.get("end_date")
        if isinstance(end_date, datetime):
            end_date = end_date.date()
        elif isinstance(end_date, str):
            end_date = date.fromisoformat(end_date[:10])

        if user_status != "ACTIVE":
            status = "Tạm khóa"
        elif not row.get("subscription_id"):
            status = "Chưa đăng ký"
        elif subscription_status == "FROZEN":
            status = "Đang bảo lưu"
        elif subscription_status == "CANCELLED":
            status = "Đã hủy"
        elif (
            subscription_status == "ACTIVE"
            and row.get("remaining_check_in_sessions") is not None
            and row.get("remaining_check_in_sessions") <= 0
        ):
            status = "Hết lượt"
        elif (
            subscription_status == "ACTIVE"
            and (not end_date or end_date >= today)
            and (
                row.get("remaining_check_in_sessions") is None
                or row.get("remaining_check_in_sessions") > 0
            )
        ):
            status = "Đang hoạt động"
        else:
            status = "Hết hạn"

        return {
            "code": row.get("username") or "—",
            "name": row.get("full_name") or "—",
            "phone": row.get("phone") or "—",
            "email": row.get("email") or "",
            "gender": row.get("gender"),
            "subscription_id": row.get("subscription_id"),
            "subscription_status": subscription_status,
            "package_name": row.get("plan_name") or "Chưa đăng ký",
            "start_date": cls._format_date(row.get("start_date")),
            "expiry_date": cls._format_date(end_date),
            "freeze_start_date": cls._format_date(
                row.get("freeze_start_date")
            ),
            "freeze_end_date": cls._format_date(row.get("freeze_end_date")),
            "status": status,
            "sessions_left": row.get("remaining_pt_sessions"),
            "check_ins_left": row.get("remaining_check_in_sessions"),
            "pt_assigned": row.get("assigned_pt_id"),
            "qr_code": row.get("qr_code"),
            "weight": None,
            "height": None,
            "body_fat": None,
            "muscle_mass": None,
        }

    def _load_members(self) -> None:
        try:
            if (
                hasattr(self.subscription_repo, "sync_scheduled_freezes")
                and hasattr(self.subscription_service, "sync_due_freezes")
            ):
                self.subscription_service.sync_due_freezes()
            rows = self.subscription_repo.get_member_summaries()
        except DatabaseTransactionException as err:
            self.status_label.setText(str(err))
            self.status_label.show()
            return

        self._members = [self._to_member_view(row) for row in rows]
        self.status_label.clear()
        self.status_label.hide()
        self.filter_table()

    def render_table(self, members: List[Dict[str, Any]]) -> None:
        self._displayed_members = members
        self.table.setRowCount(len(members))
        for row_index, member in enumerate(members):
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
                        freeze_end = member.get("freeze_end_date")
                        if freeze_end not in (None, "—"):
                            item.setToolTip(
                                f"Tự động mở lại vào ngày {freeze_end}"
                            )
                    else:
                        color = STATUS_DANGER
                    item.setForeground(QColor(color))
                self.table.setItem(row_index, column, item)

            sub_status = member.get("subscription_status")
            freeze_start = member.get("freeze_start_date")
            freeze_end = member.get("freeze_end_date")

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
            can_freeze = (
                sub_status == "ACTIVE" and freeze_start in (None, "—")
            )
            btn_freeze.setEnabled(can_freeze)
            if not can_freeze:
                if sub_status == "FROZEN":
                    end_text = freeze_end or "—"
                    btn_freeze.setToolTip(
                        f"Đang bảo lưu đến {end_text} (tự động mở lại)"
                    )
                elif sub_status == "ACTIVE":
                    btn_freeze.setToolTip(
                        f"Đã hẹn bảo lưu: {freeze_start} → {freeze_end}"
                    )
                else:
                    btn_freeze.setToolTip(
                        "Chỉ bảo lưu được gói đang hoạt động"
                    )
            btn_freeze.clicked.connect(
                lambda ch, m=member: self.open_freeze_dialog(m)
            )

            btn_cancel = QPushButton("Hủy gói")
            btn_cancel.setProperty("tableAction", True)
            btn_cancel.setProperty("actionVariant", "danger")
            btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
            can_cancel = sub_status in ("ACTIVE", "FROZEN")
            btn_cancel.setEnabled(can_cancel)
            if not can_cancel:
                btn_cancel.setToolTip("Không có gói hoạt động để hủy")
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
            self.table.setCellWidget(row_index, 6, action_widget)

    def _on_cell_double_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._displayed_members):
            self.open_detail_dialog(self._displayed_members[row])

    def filter_table(self) -> None:
        query = self.txt_search.text().strip().casefold()
        tag_status_map = {
            "ALL": None,
            "ACTIVE": "Đang hoạt động",
            "FROZEN": "Đang bảo lưu",
            "EXPIRED": "Hết hạn",
        }
        target_status = tag_status_map.get(self._filter_tag)

        filtered = [
            member
            for member in self._members
            if (
                target_status is None
                or member["status"] == target_status
            )
            and any(
                query in str(member[key]).casefold()
                for key in ("name", "code", "phone")
            )
        ]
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
        status = member.get("status")
        sub_id = member.get("subscription_id")
        sub_status = member.get("subscription_status")
        if (
            status == "Tạm khóa"
            or not sub_id
            or sub_status not in ("ACTIVE", "EXPIRED")
        ):
            if status == "Tạm khóa":
                reason = "Tài khoản hội viên đang bị tạm khóa."
            elif not sub_id:
                reason = "Hội viên chưa có gói tập nào."
            elif sub_status == "FROZEN":
                reason = "Gói tập hiện tại đang ở trạng thái bảo lưu."
            elif sub_status == "CANCELLED":
                reason = "Gói tập hiện tại đã bị hủy."
            else:
                reason = "Trạng thái gói tập hiện tại không hợp lệ."
            QMessageBox.warning(
                self,
                "Không Đủ Điều Kiện",
                f"{reason}\n"
                "Vui lòng sử dụng '+ Đăng Ký Hội Viên Mới' "
                "để tạo gói mới.",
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
