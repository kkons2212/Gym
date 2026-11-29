"""
Member Portal Window: Cổng dịch vụ hội viên (1:1 with Web/Components/Member).
Tabs:
- Thẻ Điện Tử & Hồ Sơ (/member/dashboard - DigitalSubscriptionWidget.razor)
- Đặt Lịch Huấn Luyện Viên (/member/booking - PtBooking.razor)
- Chỉ Số Cơ Thể InBody (/member/inbody - InBody.razor)
- Nhật Ký Tập Luyện & Vào Cửa (/member/history - WorkoutHistoryTimeline.razor)
"""

from typing import Any, Dict, List, Optional
from PyQt6.QtCore import QDate, Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from components.chart_widget import ChartWidget
from components.qr_widget import QRWidget
from mock_data import MEMBERS, TRAINERS
from styles.color_tokens import (
    ACCENT_PRIMARY,
    BORDER_SUBTLE,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


class MemberPortalWindow(QMainWindow):
    switch_portal_requested = pyqtSignal()

    def __init__(
        self,
        current_member: Optional[Dict[str, Any]] = None,
        subscription_repo: Optional[Any] = None,
        check_in_repo: Optional[Any] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.member = dict(current_member or MEMBERS[0])
        self.subscription_repo = subscription_repo
        self.check_in_repo = check_in_repo

        # Determine active subscription status
        self._has_active_sub = self._evaluate_active_subscription()

        member_display_name = self.member.get("name") or self.member.get("code", "Hội Viên")
        self.setWindowTitle(
            f"Cổng Hội Viên Thể Thao • Gym Member Portal "
            f"({member_display_name})"
        )
        self.resize(1180, 780)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(16)

        # 1. Top Navbar
        nav_header = QHBoxLayout()
        logo_box = QVBoxLayout()
        logo_box.setSpacing(2)
        lbl_brand = QLabel("GYM MEMBER PORTAL")
        lbl_brand.setStyleSheet(
            f"color: {ACCENT_PRIMARY}; font-size: 11px; "
            "font-weight: bold; letter-spacing: 1px;"
        )

        lbl_welcome = QLabel(f"Xin chào, {member_display_name} 👋")
        lbl_welcome.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 18px; font-weight: bold;"
        )
        logo_box.addWidget(lbl_brand)
        logo_box.addWidget(lbl_welcome)
        nav_header.addLayout(logo_box)
        nav_header.addStretch()

        btn_logout = QPushButton("🚪 Đăng Xuất")
        btn_logout.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_logout.clicked.connect(self.switch_portal_requested.emit)
        nav_header.addWidget(btn_logout)
        main_layout.addLayout(nav_header)

        # 2. Main Tabs (4 tabs matching NavMenu.razor 1:1)
        self.tabs = QTabWidget()
        self.tabs.addTab(
            self.create_dashboard_tab(), "💳 Thẻ Điện Tử & Hồ Sơ"
        )
        self.tabs.addTab(
            self.create_pt_booking_tab(), "📅 Đặt Lịch Huấn Luyện Viên"
        )
        self.tabs.addTab(
            self.create_inbody_tab(), "📈 Chỉ Số Cơ Thể InBody"
        )
        self.tabs.addTab(
            self.create_history_tab(), "🕒 Nhật Ký Tập Luyện"
        )

        main_layout.addWidget(self.tabs)

    def has_active_subscription(self) -> bool:
        """Public helper to query subscription active state."""
        return self._has_active_sub

    def _is_frozen_subscription(self) -> bool:
        """Return True when the member's subscription is frozen."""
        if not self.member:
            return False
        return (
            self.member.get("subscription_status") == "FROZEN"
            or self.member.get("status") == "Đang bảo lưu"
        )

    def _evaluate_active_subscription(self) -> bool:
        """Evaluate whether current member has an active subscription."""
        if not self.member:
            return False

        if self.member.get("subscription_status") in (
            "FROZEN",
            "EXPIRED",
            "CANCELLED",
        ):
            return False

        if "has_active_subscription" in self.member:
            return bool(self.member["has_active_subscription"])

        # Check explicit qr_code
        if self.member.get("qr_code"):
            return True

        # Check package name
        pkg = self.member.get("package_name")
        if pkg and pkg not in ("Chưa có gói tập", "Không có", "None", "", None):
            return True

        # Fallback query to subscription_repo if available
        username = self.member.get("username") or self.member.get("code")
        if username:
            repo = self.subscription_repo
            if repo is None:
                try:
                    from repositories.subscription_repository import SubscriptionRepository
                    repo = SubscriptionRepository()
                except Exception:
                    repo = None
            if repo and hasattr(repo, "find_active_by_username"):
                try:
                    sub = repo.find_active_by_username(username)
                    if sub:
                        if not self.member.get("qr_code") and getattr(sub, "qr_code", None):
                            self.member["qr_code"] = sub.qr_code
                        return True
                except Exception:
                    pass

        return False

    def create_dashboard_tab(self):
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(20)

        has_sub = self.has_active_subscription()

        # Left: Digital Membership Card with QR or Empty-state card
        card_frame = QFrame()
        card_frame.setObjectName("cardFrame")

        if has_sub:
            card_frame.setStyleSheet("""
                QFrame#cardFrame {
                    background: qlineargradient(
                        x1:0, y1:0, x2:1, y2:1,
                        stop:0 #1E3A5F, stop:1 #0F172A
                    );
                    border: 1px solid #38BDF8;
                    border-radius: 16px;
                    padding: 16px;
                }
            """)
            c_layout = QVBoxLayout(card_frame)
            c_layout.setSpacing(12)

            lbl_card_title = QLabel("THẺ HỘI VIÊN ĐIỆN TỬ")
            lbl_card_title.setStyleSheet(
                "color: #38BDF8; font-size: 13px; font-weight: bold; "
                "letter-spacing: 1px;"
            )
            c_layout.addWidget(
                lbl_card_title, alignment=Qt.AlignmentFlag.AlignCenter
            )

            # Live QR code from member['qr_code'] in QRWidget
            qr_data = self.member.get("qr_code") or self.member.get("code", "")
            self.qr_code = QRWidget(
                data=qr_data,
                size=160,
                caption="Đưa mã này trước máy quét để check-in",
            )
            c_layout.addWidget(
                self.qr_code, alignment=Qt.AlignmentFlag.AlignCenter
            )

            lbl_code = QLabel(f"MÃ SỐ: {self.member.get('code') or self.member.get('username', '—')}")
            lbl_code.setStyleSheet(
                f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
            )
            lbl_code.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(lbl_code)

            badge_status = QLabel(f"  {str(self.member.get('status', 'ACTIVE')).upper()}  ")
            badge_status.setStyleSheet(
                "color: #4ADE80; background-color: #064E3B; border-radius: 4px; "
                "font-size: 11px; font-weight: bold; padding: 4px;"
            )
            badge_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(badge_status)

        elif self._is_frozen_subscription():
            card_frame.setStyleSheet("""
                QFrame#cardFrame {
                    background: qlineargradient(
                        x1:0, y1:0, x2:1, y2:1,
                        stop:0 #1E293B, stop:1 #0F172A
                    );
                    border: 1px solid #F59E0B;
                    border-radius: 16px;
                    padding: 24px;
                }
            """)
            c_layout = QVBoxLayout(card_frame)
            c_layout.setSpacing(14)
            c_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            lbl_frozen_icon = QLabel("❄️")
            lbl_frozen_icon.setStyleSheet(
                "font-size: 44px; margin-bottom: 4px;"
            )
            lbl_frozen_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(lbl_frozen_icon)

            lbl_frozen_title = QLabel("Gói Tập Đang Được Bảo Lưu")
            lbl_frozen_title.setObjectName("frozen_state_title")
            lbl_frozen_title.setStyleSheet(
                f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
            )
            lbl_frozen_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(lbl_frozen_title)

            pkg_name = self.member.get("package_name") or "Gói tập hiện tại"
            f_start = self.member.get("freeze_start_date") or ""
            f_end = self.member.get("freeze_end_date") or ""
            if f_start and f_end:
                frozen_desc = (
                    f"{pkg_name}\n"
                    f"Thời gian bảo lưu: {f_start} → {f_end}\n"
                    f"Gói tập sẽ tự động mở lại vào ngày {f_end}."
                )
            elif f_end:
                frozen_desc = (
                    f"{pkg_name}\n"
                    f"Gói tập sẽ tự động mở lại vào ngày {f_end}."
                )
            else:
                frozen_desc = (
                    f"{pkg_name}\n"
                    "Gói tập đang được tạm ngưng theo lịch bảo lưu."
                )

            lbl_frozen_text = QLabel(frozen_desc)
            lbl_frozen_text.setObjectName("frozen_state_text")
            lbl_frozen_text.setStyleSheet(
                f"color: {TEXT_SECONDARY}; font-size: 12px; line-height: 1.4;"
            )
            lbl_frozen_text.setWordWrap(True)
            lbl_frozen_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(lbl_frozen_text)

            self.qr_code = QRWidget(
                data="",
                size=160,
                caption="",
            )
            self.qr_code.hide()
            c_layout.addWidget(self.qr_code)

            code_val = (
                self.member.get("code")
                or self.member.get("username", "—")
            )
            lbl_code = QLabel(f"MÃ SỐ: {code_val}")
            lbl_code.setStyleSheet(
                f"color: {TEXT_SECONDARY}; font-size: 13px; "
                "font-weight: bold; margin-top: 8px;"
            )
            lbl_code.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(lbl_code)

            badge_status = QLabel("  ĐANG BẢO LƯU  ")
            badge_status.setStyleSheet(
                "color: #FBBF24; background-color: rgba(120, 53, 15, 0.6); "
                "border: 1px solid #F59E0B; border-radius: 4px; "
                "font-size: 11px; font-weight: bold; padding: 4px;"
            )
            badge_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(badge_status)

        else:
            # Empty-state card matching ui_ref/Web/Components/Member/DigitalSubscriptionWidget.razor:10-16
            card_frame.setStyleSheet("""
                QFrame#cardFrame {
                    background-color: #1E293B;
                    border: 1px dashed #475569;
                    border-radius: 16px;
                    padding: 24px;
                }
            """)
            c_layout = QVBoxLayout(card_frame)
            c_layout.setSpacing(14)
            c_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            lbl_empty_icon = QLabel("🪪")
            lbl_empty_icon.setStyleSheet("font-size: 44px; margin-bottom: 4px;")
            lbl_empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(lbl_empty_icon)

            # 1:1 match with DigitalSubscriptionWidget.razor:13
            lbl_empty_title = QLabel("Bạn Chưa Có Gói Tập Nào")
            lbl_empty_title.setObjectName("empty_state_title")
            lbl_empty_title.setStyleSheet(
                f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
            )
            lbl_empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(lbl_empty_title)

            # 1:1 match with DigitalSubscriptionWidget.razor:14
            lbl_empty_text = QLabel("Vui lòng liên hệ quầy lễ tân để đăng ký gói tập và kích hoạt tài khoản.")
            lbl_empty_text.setObjectName("empty_state_text")
            lbl_empty_text.setStyleSheet(
                f"color: {TEXT_SECONDARY}; font-size: 12px; line-height: 1.4;"
            )
            lbl_empty_text.setWordWrap(True)
            lbl_empty_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(lbl_empty_text)

            # QR code is hidden
            self.qr_code = QRWidget(
                data="",
                size=160,
                caption="",
            )
            self.qr_code.hide()
            c_layout.addWidget(self.qr_code)

            lbl_code = QLabel(f"MÃ SỐ: {self.member.get('code') or self.member.get('username', '—')}")
            lbl_code.setStyleSheet(
                f"color: {TEXT_SECONDARY}; font-size: 13px; font-weight: bold; margin-top: 8px;"
            )
            lbl_code.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(lbl_code)

            badge_status = QLabel("  CHƯA CÓ GÓI TẬP  ")
            badge_status.setStyleSheet(
                "color: #FBBF24; background-color: rgba(120, 53, 15, 0.6); border: 1px solid #D97706; border-radius: 4px; "
                "font-size: 11px; font-weight: bold; padding: 4px;"
            )
            badge_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_layout.addWidget(badge_status)

        layout.addWidget(card_frame, 4)

        # Right: Subscription details & Profile update form
        right_frame = QFrame()
        right_frame.setObjectName("cardFrame")
        r_layout = QVBoxLayout(right_frame)
        r_layout.setContentsMargins(20, 20, 20, 20)
        r_layout.setSpacing(12)

        lbl_info_title = QLabel("THÔNG TIN DỊCH VỤ & TÀI KHOẢN")
        lbl_info_title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
        )
        r_layout.addWidget(lbl_info_title)

        pkg_name = self.member.get("package_name") or ("VIP Platinum 12 Tháng" if has_sub else "Chưa có gói tập nào")
        start_date = str(self.member.get("start_date") or ("2026-01-15" if has_sub else "—"))
        expiry_date = str(self.member.get("expiry_date") or ("2027-01-15" if has_sub else "—"))
        sessions_left = self.member.get("sessions_left", 2 if has_sub else 0)
        pt_assigned = self.member.get("pt_assigned") or ("Nguyễn Văn Hưng" if has_sub else "Chưa phân công")

        info_list = [
            ("Gói tập hiện tại:", pkg_name),
            ("Ngày bắt đầu:", start_date),
            ("Ngày hết hạn:", expiry_date),
            (
                "Số buổi kèm PT còn lại:",
                f"{sessions_left} buổi",
            ),
            (
                "Huấn luyện viên phụ trách:",
                pt_assigned,
            ),
            ("Số điện thoại:", self.member.get("phone", "—")),
            ("Email:", self.member.get("email", "—")),
        ]

        for k, v in info_list:
            row = QHBoxLayout()
            row.addWidget(QLabel(k))
            row.addStretch()
            val_lbl = QLabel(str(v))
            val_lbl.setStyleSheet(f"color: {TEXT_PRIMARY}; font-weight: bold;")
            row.addWidget(val_lbl)
            r_layout.addLayout(row)

        r_layout.addStretch()

        btn_update = QPushButton("Chỉnh Sửa Thông Tin Cá Nhân")
        btn_update.clicked.connect(
            lambda: QMessageBox.information(
                self,
                "Cập Nhật Hồ Sơ",
                "Lưu thay đổi thông tin liên lạc thành công!",
            )
        )
        r_layout.addWidget(btn_update)

        layout.addWidget(right_frame, 6)
        return tab

    def create_pt_booking_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        lbl_title = QLabel("ĐẶT LỊCH HẸN VỚI HUẤN LUYỆN VIÊN (PT 1-1)")
        lbl_title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
        )
        layout.addWidget(lbl_title)

        form_card = QFrame()
        form_card.setObjectName("cardFrame")
        f_layout = QVBoxLayout(form_card)
        f_layout.setContentsMargins(20, 20, 20, 20)
        f_layout.setSpacing(12)

        has_sub = self.has_active_subscription()
        if not has_sub:
            warning_frame = QFrame()
            warning_frame.setStyleSheet(
                "background-color: rgba(239, 68, 68, 0.1); "
                "border: 1px solid rgba(239, 68, 68, 0.3); "
                "border-radius: 8px; padding: 12px; margin-bottom: 8px;"
            )
            w_layout = QVBoxLayout(warning_frame)
            lbl_warn = QLabel(
                "⚠️ Tài khoản chưa có gói tập kích hoạt. Vui lòng đăng ký gói tập tại quầy lễ tân để đặt lịch với Huấn luyện viên."
            )
            lbl_warn.setStyleSheet("color: #F87171; font-size: 13px; font-weight: bold;")
            lbl_warn.setWordWrap(True)
            w_layout.addWidget(lbl_warn)
            f_layout.addWidget(warning_frame)

        f_layout.addWidget(QLabel("1. Chọn Huấn Luyện Viên:"))
        self.cbo_booking_pt = QComboBox()
        for pt in TRAINERS:
            self.cbo_booking_pt.addItem(pt["name"], pt)
        f_layout.addWidget(self.cbo_booking_pt)

        f_layout.addWidget(QLabel("2. Chọn Ngày Tập:"))
        self.dt_booking = QDateEdit()
        self.dt_booking.setDate(QDate.currentDate().addDays(1))
        self.dt_booking.setCalendarPopup(True)
        f_layout.addWidget(self.dt_booking)

        f_layout.addWidget(QLabel("3. Chọn Khung Giờ Ca Rảnh:"))
        self.cbo_booking_slot = QComboBox()
        self.cbo_booking_slot.addItems([
            "07:00 - 08:00 (Sáng sớm)",
            "09:00 - 10:00 (Sáng)",
            "15:00 - 16:00 (Chiều)",
            "18:00 - 19:00 (Giờ vàng)",
        ])
        f_layout.addWidget(self.cbo_booking_slot)

        f_layout.addStretch()

        self.btn_confirm = QPushButton("✓ Xác Nhận Đặt Lịch Hẹn")
        self.btn_confirm.setFixedHeight(42)
        self.btn_confirm.setProperty("primary", True)
        self.btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_confirm.clicked.connect(self.confirm_booking)
        f_layout.addWidget(self.btn_confirm)

        if not has_sub:
            self.btn_confirm.setEnabled(False)
            if self._is_frozen_subscription():
                self.btn_confirm.setText(
                    "Gói tập đang bảo lưu — chưa thể đặt lịch"
                )
            else:
                self.btn_confirm.setText("Chưa có gói tập để đặt lịch")
            self.cbo_booking_pt.setEnabled(False)
            self.dt_booking.setEnabled(False)
            self.cbo_booking_slot.setEnabled(False)

        layout.addWidget(form_card)
        return tab

    def confirm_booking(self):
        if not self.has_active_subscription():
            QMessageBox.warning(
                self,
                "Không Thể Đặt Lịch",
                "Bạn chưa có gói tập nào đang hoạt động. Vui lòng đăng ký gói tập tại quầy lễ tân!",
            )
            return

        pt_name = self.cbo_booking_pt.currentText().split("(")[0].strip()
        date_str = self.dt_booking.date().toString("dd/MM/yyyy")
        slot_str = self.cbo_booking_slot.currentText().split("(")[0].strip()
        QMessageBox.information(
            self,
            "Đặt Lịch Thành Công",
            f"Đã gửi lịch hẹn tới HLV {pt_name} vào ngày {date_str} "
            f"lúc {slot_str}!",
        )

    def create_inbody_tab(self):
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(20)

        # Stats List
        card = QFrame()
        card.setObjectName("cardFrame")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(16, 16, 16, 16)
        c_layout.setSpacing(12)

        c_title = QLabel("CHỈ SỐ THỂ TRẠNG INBODY")
        c_title.setStyleSheet(
            f"color: {ACCENT_PRIMARY}; font-size: 14px; font-weight: bold;"
        )
        c_layout.addWidget(c_title)

        weight = self.member.get("weight", 70.0)
        height = self.member.get("height", 175)
        body_fat = self.member.get("body_fat", 18.0)
        muscle_mass = self.member.get("muscle_mass", 32.0)
        bmi = self.member.get("bmi", 22.9)

        stats = [
            ("Cân nặng hiện tại:", f"{weight} kg"),
            ("Chiều cao:", f"{height} cm"),
            ("Tỷ lệ mỡ cơ thể (Body Fat):", f"{body_fat} %"),
            ("Khối lượng cơ (Muscle):", f"{muscle_mass} kg"),
            ("Chỉ số BMI:", f"{bmi} (Bình thường)"),
            ("Tỷ lệ chuyển hóa cơ bản (BMR):", "1,640 kcal/ngày"),
        ]

        for k, v in stats:
            r = QHBoxLayout()
            r.addWidget(QLabel(k))
            r.addStretch()
            lbl_v = QLabel(v)
            lbl_v.setStyleSheet(f"color: {TEXT_PRIMARY}; font-weight: bold;")
            r.addWidget(lbl_v)
            c_layout.addLayout(r)

        c_layout.addStretch()
        layout.addWidget(card, 4)

        # Matplotlib Chart
        chart = ChartWidget(width=6, height=4)
        labels = ["Cân Nặng", "Khối Lượng Cơ", "Tỷ Lệ Mỡ"]
        curr = [
            float(weight or 70.0),
            float(muscle_mass or 32.0),
            float(body_fat or 18.0),
        ]
        targ = [70.0, 38.0, 14.0]
        chart.plot_inbody_radar(labels, curr, targ)
        layout.addWidget(chart, 6)

        return tab

    def create_history_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        # Header Title & Subtitle (1:1 with Web/Pages/Member/History.razor)
        header_box = QVBoxLayout()
        header_box.setSpacing(4)
        lbl_title = QLabel("NHẬT KÝ TẬP LUYỆN & VÀO CỬA")
        lbl_title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
        )
        lbl_sub = QLabel(
            "Toàn bộ lịch sử quét mã qua cổng kiểm soát "
            "và các ca tập với huấn luyện viên"
        )
        lbl_sub.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        header_box.addWidget(lbl_title)
        header_box.addWidget(lbl_sub)
        layout.addLayout(header_box)

        # Filter buttons bar (1:1 with WorkoutHistoryTimeline.razor)
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(8)

        self.btn_filter_all = QPushButton("Tất Cả Hoạt Động")
        self.btn_filter_checkin = QPushButton("Vào Cửa Phòng Tập")
        self.btn_filter_pt = QPushButton("Tập Với HLV (PT)")

        for btn in (
            self.btn_filter_all,
            self.btn_filter_checkin,
            self.btn_filter_pt,
        ):
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(34)
            filter_layout.addWidget(btn)

        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Table Widget
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(4)
        self.history_table.setHorizontalHeaderLabels([
            "Thời Gian",
            "Loại Hoạt Động",
            "Nội Dung Hoạt Động",
            "Chi Tiết / Ghi Chú",
        ])
        header = self.history_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.history_table.setColumnWidth(0, 150)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.history_table.setColumnWidth(1, 170)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.history_table.setColumnWidth(2, 270)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.history_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        layout.addWidget(self.history_table)

        # Empty State Widget (1:1 with WorkoutHistoryTimeline.razor:32-39)
        self.empty_history_widget = QFrame()
        self.empty_history_widget.setObjectName("emptyHistoryCard")
        self.empty_history_widget.setStyleSheet(f"""
            QFrame#emptyHistoryCard {{
                background-color: #0F172A;
                border: 1px dashed {BORDER_SUBTLE};
                border-radius: 12px;
                padding: 32px 16px;
            }}
        """)
        empty_layout = QVBoxLayout(self.empty_history_widget)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(6)

        icon_lbl = QLabel("📋")
        icon_lbl.setStyleSheet("font-size: 32px; margin-bottom: 4px;")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(icon_lbl)

        title_lbl = QLabel("Chưa Có Dữ Liệu Tập Luyện")
        title_lbl.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 14px; font-weight: bold;"
        )
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(title_lbl)

        desc_lbl = QLabel(
            "Các lần quét mã vào phòng tập và buổi tập với HLV sẽ được lưu lại tại đây."
        )
        desc_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        desc_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(desc_lbl)

        layout.addWidget(self.empty_history_widget)

        # Events data (Checkin & PT sessions for current member)
        pt_name = self.member.get("pt_assigned", "Nguyễn Văn Hưng")
        self.workout_events = self._load_workout_events(pt_name)

        self.btn_filter_all.clicked.connect(
            lambda: self.apply_history_filter("ALL")
        )
        self.btn_filter_checkin.clicked.connect(
            lambda: self.apply_history_filter("CHECKIN")
        )
        self.btn_filter_pt.clicked.connect(
            lambda: self.apply_history_filter("PT")
        )

        self.apply_history_filter("ALL")
        return tab

    def _load_workout_events(self, pt_name: str) -> list:
        """Query real check-in logs and PT sessions by member's username from database.
        
        Strict rule: If it doesn't have info in the database, DO NOT load mock data.
        """
        username = self.member.get("username") or self.member.get("code")
        repo = self.check_in_repo
        if repo is None:
            try:
                from repositories.check_in_repository import CheckInRepository
                repo = CheckInRepository()
            except Exception:
                repo = None

        real_checkins = []
        if repo and username:
            try:
                logs = []
                if hasattr(repo, "get_logs_by_username"):
                    logs = repo.get_logs_by_username(username)
                elif hasattr(repo, "execute_query"):
                    logs = repo.execute_query(
                        "SELECT `CheckInId` AS `check_in_id`, `check_in_at`, "
                        "`Status` AS `status`, `DenialReason` AS `denial_reason`, "
                        "`SubscriptionId` AS `subscription_id`, `UserName` AS `username` "
                        "FROM `CheckInLog` "
                        "WHERE `UserName` = %s "
                        "ORDER BY `check_in_at` DESC, `CheckInId` DESC LIMIT 50",
                        (username,),
                    )
                for log in logs:
                    t = log.get("check_in_at")
                    time_str = (
                        t.strftime("%d/%m/%Y %H:%M")
                        if hasattr(t, "strftime")
                        else str(t or "—")
                    )
                    status = log.get("status") or log.get("Status") or "SUCCESS"
                    is_ok = status in ("SUCCESS", "Hợp lệ")
                    denial = log.get("denial_reason") or log.get("DenialReason")
                    status_text = (
                        "Hợp lệ"
                        if is_ok
                        else f"Từ chối ({denial or 'Không hợp lệ'})"
                    )
                    real_checkins.append({
                        "time": time_str,
                        "type": "CHECKIN",
                        "badge": "Vào Cửa Phòng Tập",
                        "title": "Điểm danh vào cổng phòng gym",
                        "detail": (
                            "Phương thức: Quét mã QR tại cổng kiểm soát - "
                            f"{status_text}"
                        ),
                    })
            except Exception:
                real_checkins = []

        # Query PT training sessions from database if table exists
        real_pt_sessions = []
        if repo and username and hasattr(repo, "execute_query"):
            try:
                pt_rows = repo.execute_query(
                    "SELECT s.`PTSessionId`, s.`SessionStartTime`, s.`SessionEndTime`, "
                    "s.`Status`, s.`WorkoutNotes`, u.`FullName` AS pt_name "
                    "FROM `PTTrainingSession` s "
                    "LEFT JOIN `User` u ON s.`PtID` = u.`UserName` "
                    "WHERE s.`MemberID` = %s "
                    "ORDER BY s.`SessionStartTime` DESC LIMIT 50",
                    (username,),
                )
                for row in pt_rows:
                    t_start = row.get("SessionStartTime")
                    time_str = (
                        t_start.strftime("%d/%m/%Y %H:%M")
                        if hasattr(t_start, "strftime")
                        else str(t_start or "—")
                    )
                    trainer = row.get("pt_name") or pt_name or "HLV"
                    status = row.get("Status") or "Hoàn tất"
                    notes = row.get("WorkoutNotes") or "Tập luyện cùng HLV cá nhân"
                    real_pt_sessions.append({
                        "time": time_str,
                        "type": "PT",
                        "badge": "Tập Luyện PT 1-1",
                        "title": f"Buổi tập cùng HLV {trainer}",
                        "detail": f"Trạng thái: {status} • {notes}",
                    })
            except Exception:
                real_pt_sessions = []

        # Return strictly live database records (do not load mock data!)
        return real_checkins + real_pt_sessions

    def apply_history_filter(self, filter_type: str) -> None:
        active_style = (
            "background-color: #38BDF8; color: #0F172A; font-weight: bold; "
            "border-radius: 6px; padding: 6px 14px; border: none;"
        )
        inactive_style = (
            "background-color: #1E293B; color: #94A3B8; font-weight: 500; "
            "border-radius: 6px; padding: 6px 14px; border: 1px solid #334155;"
        )

        self.btn_filter_all.setStyleSheet(
            active_style if filter_type == "ALL" else inactive_style
        )
        self.btn_filter_checkin.setStyleSheet(
            active_style if filter_type == "CHECKIN" else inactive_style
        )
        self.btn_filter_pt.setStyleSheet(
            active_style if filter_type == "PT" else inactive_style
        )

        if filter_type == "CHECKIN":
            filtered = [
                ev for ev in self.workout_events if ev["type"] == "CHECKIN"
            ]
        elif filter_type == "PT":
            filtered = [
                ev for ev in self.workout_events if ev["type"] == "PT"
            ]
        else:
            filtered = self.workout_events

        if not filtered:
            self.history_table.setRowCount(0)
            self.history_table.hide()
            self.empty_history_widget.show()
            return

        self.empty_history_widget.hide()
        self.history_table.show()
        self.history_table.setRowCount(len(filtered))
        for row_idx, ev in enumerate(filtered):
            self.history_table.setRowHeight(row_idx, 38)

            # Col 0: Thời Gian
            item_time = QTableWidgetItem(ev["time"])
            item_time.setTextAlignment(
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
            )
            item_time.setForeground(QColor("#94A3B8"))
            self.history_table.setItem(row_idx, 0, item_time)

            # Col 1: Loại Hoạt Động
            item_type = QTableWidgetItem(f" ● {ev['badge']}")
            item_type.setTextAlignment(
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
            )
            if ev["type"] == "PT":
                item_type.setForeground(QColor("#38BDF8"))
            else:
                item_type.setForeground(QColor("#34D399"))
            self.history_table.setItem(row_idx, 1, item_type)

            # Col 2: Nội Dung Hoạt Động
            item_title = QTableWidgetItem(ev["title"])
            item_title.setTextAlignment(
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
            )
            item_title.setForeground(QColor("#F8FAFC"))
            self.history_table.setItem(row_idx, 2, item_title)

            # Col 3: Chi Tiết / Ghi Chú
            item_detail = QTableWidgetItem(ev["detail"])
            item_detail.setTextAlignment(
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
            )
            item_detail.setForeground(QColor("#94A3B8"))
            self.history_table.setItem(row_idx, 3, item_detail)
