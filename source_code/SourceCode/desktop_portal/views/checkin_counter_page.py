"""Live QR/manual check-in counter with camera and database-backed history."""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, Optional

import cv2
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QImage, QPixmap
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from constants import CheckInMethod
from desktop_portal.presenters.checkin_presenter import CheckInPresenter
from exceptions import CheckInDeniedException, DatabaseTransactionException
from repositories.check_in_repository import CheckInRepository
from services.checkin_service import CheckInService
from styles.color_tokens import (
    BORDER_SUBTLE,
    INPUT_BG,
    STATUS_DANGER,
    STATUS_DANGER_BG,
    STATUS_SUCCESS,
    STATUS_SUCCESS_BG,
    STATUS_WARNING,
    STATUS_WARNING_BG,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from utils.date_formatter import format_date_vn


class CheckInCounterPage(QWidget):
    """Run member check-ins and show persisted outcomes."""

    def __init__(
        self,
        parent=None,
        checkin_service: Optional[CheckInService] = None,
        check_in_repo: Optional[CheckInRepository] = None,
        camera_factory: Optional[Callable[[], Any]] = None,
        qr_detector: Optional[Any] = None,
    ) -> None:
        super().__init__(parent)
        self.presenter = CheckInPresenter(
            view=self,
            checkin_service=checkin_service,
            check_in_repo=check_in_repo,
        )
        self.checkin_service = self.presenter.checkin_service
        self.check_in_repo = self.presenter.check_in_repo
        self.camera_factory = camera_factory or (lambda: cv2.VideoCapture(0))
        self.qr_detector = qr_detector or cv2.QRCodeDetector()
        self.camera = None
        self.is_camera_on = False
        self._last_scan_key = ""
        self._last_scan_at = 0.0
        self._display_methods = self.presenter.display_methods

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(24)

        left_column = QVBoxLayout()
        left_column.setSpacing(16)

        camera_card = QFrame()
        camera_card.setObjectName("cardFrame")
        camera_layout = QVBoxLayout(camera_card)
        camera_header = QHBoxLayout()
        camera_title = QLabel("WEBCAM QUÉT MÃ QR")
        camera_title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 13px; font-weight: bold;"
        )
        self.btn_toggle_cam = QPushButton("Bật camera")
        self.btn_toggle_cam.setProperty("primary", True)
        self.btn_toggle_cam.clicked.connect(self.toggle_camera)
        camera_header.addWidget(camera_title)
        camera_header.addStretch()
        camera_header.addWidget(self.btn_toggle_cam)
        camera_layout.addLayout(camera_header)

        self.video_label = QLabel("Camera đang tắt")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setFixedHeight(240)
        self.video_label.setStyleSheet(
            f"background-color: {INPUT_BG}; "
            f"border: 2px dashed {BORDER_SUBTLE}; "
            "border-radius: 8px;"
        )
        camera_layout.addWidget(self.video_label)
        left_column.addWidget(camera_card)

        lookup_card = QFrame()
        lookup_card.setObjectName("cardFrame")
        lookup_layout = QVBoxLayout(lookup_card)
        lookup_layout.addWidget(
            QLabel("TRA CỨU THỦ CÔNG (SĐT / MÃ HV)")
        )
        input_row = QHBoxLayout()
        input_row.setSpacing(8)
        self.txt_search = QLineEdit()
        self.txt_search.setFixedHeight(38)
        self.txt_search.setPlaceholderText(
            "Nhập mã hội viên hoặc SĐT (USR001 / 0901234567)"
        )
        self.txt_search.returnPressed.connect(self.do_checkin)
        self.btn_checkin = QPushButton("Điểm Danh")
        self.btn_checkin.setFixedHeight(38)
        self.btn_checkin.setProperty("primary", True)
        self.btn_checkin.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_checkin.clicked.connect(self.do_checkin)
        input_row.addWidget(self.txt_search, 1)
        input_row.addWidget(self.btn_checkin)
        lookup_layout.addLayout(input_row)
        left_column.addWidget(lookup_card)
        left_column.addStretch()
        main_layout.addLayout(left_column, 4)

        right_column = QVBoxLayout()
        right_column.setSpacing(16)

        self.status_card = QFrame()
        self.status_card.setObjectName("cardFrame")
        self.status_card.setProperty("checkinStatus", "neutral")
        status_layout = QVBoxLayout(self.status_card)
        self.status_title = QLabel("SẴN SÀNG ĐIỂM DANH")
        self.status_title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;"
        )
        self.status_message = QLabel(
            "Quét mã QR hoặc nhập thông tin hội viên."
        )
        self.status_message.setWordWrap(True)
        self.status_message.setStyleSheet(f"color: {TEXT_SECONDARY};")
        status_layout.addWidget(self.status_title)
        status_layout.addWidget(self.status_message)
        right_column.addWidget(self.status_card)

        self.preview_card = QFrame()
        self.preview_card.setObjectName("cardFrame")
        preview_layout = QVBoxLayout(self.preview_card)
        header = QHBoxLayout()
        self.lbl_member_name = QLabel("—")
        self.lbl_member_name.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 20px; font-weight: bold;"
        )
        self.badge_status = QLabel("—")
        header.addWidget(self.lbl_member_name)
        header.addStretch()
        header.addWidget(self.badge_status)
        preview_layout.addLayout(header)

        details = QHBoxLayout()
        self.lbl_code = QLabel("Mã HV: —")
        self.lbl_pkg = QLabel("Gói: —")
        self.lbl_expiry = QLabel("Hạn: —")
        for label in (self.lbl_code, self.lbl_pkg, self.lbl_expiry):
            label.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
            details.addWidget(label)
        details.addStretch()
        preview_layout.addLayout(details)
        right_column.addWidget(self.preview_card)

        log_title = QLabel("NHẬT KÝ ĐIỂM DANH HÔM NAY")
        log_title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 14px; font-weight: bold;"
        )
        right_column.addWidget(log_title)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(
            [
                "Thời gian",
                "Mã HV",
                "Họ tên hội viên",
                "Phương thức",
                "Trạng thái",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.horizontalHeaderItem(3).setToolTip(
            "Phương thức không được lưu trong CheckInLog; chỉ lượt hiện tại "
            "còn thông tin từ thao tác quầy."
        )
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(44)
        right_column.addWidget(self.table)
        main_layout.addLayout(right_column, 6)
        self._load_today_logs()

    def _set_status(
        self,
        title: str,
        message: str,
        success: Optional[bool],
        badge_text: Optional[str] = None,
        tone: Optional[str] = None,
    ) -> None:
        self.status_title.setText(title)
        self.status_message.setText(message)
        if tone == "warning":
            status = "warning"
            resolved_badge = (
                badge_text if badge_text is not None else "ĐANG BẢO LƯU"
            )
            badge_color = STATUS_WARNING
            badge_background = STATUS_WARNING_BG
        elif success is True:
            status = "success"
            resolved_badge = "HỢP LỆ"
            badge_color = STATUS_SUCCESS
            badge_background = STATUS_SUCCESS_BG
        elif success is False:
            status = "denied"
            resolved_badge = (
                badge_text if badge_text is not None else "TỪ CHỐI"
            )
            badge_color = STATUS_DANGER
            badge_background = STATUS_DANGER_BG
        else:
            status = "neutral"
            resolved_badge = ""
            badge_color = TEXT_SECONDARY
            badge_background = "transparent"
        self.status_card.setProperty("checkinStatus", status)
        self.status_card.style().unpolish(self.status_card)
        self.status_card.style().polish(self.status_card)

        self.badge_status.setText(resolved_badge)
        self.badge_status.setStyleSheet(
            f"color: {badge_color}; background-color: {badge_background}; "
            "border-radius: 4px; font-size: 11px; "
            "font-weight: bold; padding: 4px;"
        )
        self.status_title.setStyleSheet(
            f"color: {badge_color}; font-size: 16px; font-weight: bold;"
        )
        self.status_message.setStyleSheet(f"color: {badge_color};")

    @staticmethod
    def _format_date_vn(value: Any) -> str:
        return format_date_vn(value)

    def _format_denial_display(
        self, err: CheckInDeniedException
    ) -> tuple[str, str, str, Optional[str]]:
        return self.presenter.format_denial_display(err)

    def _set_member_preview(self, result: Dict[str, Any]) -> None:
        preview = self.presenter.format_member_preview(result)
        self._apply_preview(preview)

    def _apply_preview(self, preview: Dict[str, str]) -> None:
        self.lbl_member_name.setText(preview["name"])
        self.lbl_code.setText(preview["code_text"])
        self.lbl_pkg.setText(preview["pkg_text"])
        self.lbl_expiry.setText(preview["expiry_text"])

    def _clear_member_preview(self) -> None:
        self.lbl_member_name.setText("—")
        self.lbl_code.setText("Mã HV: —")
        self.lbl_pkg.setText("Gói: —")
        self.lbl_expiry.setText("Hạn: —")
        self.badge_status.clear()
        self.badge_status.setStyleSheet("")

    def do_checkin(self) -> None:
        key = self.txt_search.text().strip()
        if not key:
            self._set_status(
                "THIẾU THÔNG TIN",
                "Vui lòng nhập mã hội viên hoặc số điện thoại.",
                None,
            )
            self.txt_search.setFocus()
            return
        if self._process_checkin(key, CheckInMethod.MANUAL.value):
            self.txt_search.clear()

    def _process_checkin(self, key: str, method: str) -> bool:
        outcome = self.presenter.process_checkin(key, method)
        if outcome["preview"]:
            self._apply_preview(outcome["preview"])
        elif outcome["success"] is False:
            self._clear_member_preview()
            if outcome["lookup_username"]:
                self.lbl_code.setText(
                    f"Mã HV / tra cứu: {outcome['lookup_username']}"
                )

        self._set_status(
            outcome["title"],
            outcome["message"],
            outcome["success"],
            badge_text=outcome["badge_text"],
            tone=outcome["tone"],
        )
        if outcome["should_reload_logs"]:
            self._load_today_logs()
        return bool(outcome["handled"])

    def _load_today_logs(self) -> None:
        try:
            rows = self.presenter.load_today_logs()
        except DatabaseTransactionException as err:
            self._set_status(
                "KHÔNG TẢI ĐƯỢC NHẬT KÝ", str(err), None
            )
            return

        color_map = {
            "success": QColor(STATUS_SUCCESS),
            "warning": QColor(STATUS_WARNING),
            "danger": QColor(STATUS_DANGER),
        }
        self.table.setRowCount(len(rows))
        for row_index, record in enumerate(rows):
            values = (
                record["time_text"],
                record["username"],
                record["full_name"],
                record["method_text"],
                record["status_text"],
            )
            status_color = color_map.get(
                record["status_variant"], QColor(STATUS_DANGER)
            )
            denial_tooltip = record["denial_tooltip"]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column == 4:
                    item.setForeground(status_color)
                    if denial_tooltip:
                        item.setToolTip(denial_tooltip)
                self.table.setItem(row_index, column, item)

    def toggle_camera(self) -> None:
        if self.is_camera_on:
            self._stop_camera()
            self.video_label.setText("Camera đã dừng")
            return

        camera = self.camera_factory()
        if camera is None or not camera.isOpened():
            if camera is not None:
                camera.release()
            self._set_status(
                "KHÔNG MỞ ĐƯỢC CAMERA",
                "Kiểm tra webcam hoặc tiếp tục bằng cách nhập mã thủ công.",
                None,
            )
            return

        self.camera = camera
        self.is_camera_on = True
        self.btn_toggle_cam.setText("Tắt camera")
        self.btn_toggle_cam.setProperty("primary", False)
        self.btn_toggle_cam.setProperty("danger", True)
        self.btn_toggle_cam.style().unpolish(self.btn_toggle_cam)
        self.btn_toggle_cam.style().polish(self.btn_toggle_cam)
        self.timer.start(30)

    def _stop_camera(self) -> None:
        self.timer.stop()
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        self.is_camera_on = False
        self.btn_toggle_cam.setText("Bật camera")
        self.btn_toggle_cam.setProperty("danger", False)
        self.btn_toggle_cam.setProperty("primary", True)
        self.btn_toggle_cam.style().unpolish(self.btn_toggle_cam)
        self.btn_toggle_cam.style().polish(self.btn_toggle_cam)

    def update_frame(self) -> None:
        if self.camera is None or not self.camera.isOpened():
            return
        success, frame = self.camera.read()
        if not success:
            self.video_label.setText("Không đọc được hình ảnh từ camera")
            return

        try:
            decoded, _, _ = self.qr_detector.detectAndDecode(frame)
        except cv2.error as err:
            self._set_status("LỖI QUÉT QR", str(err), None)
            return
        if decoded:
            now = time.monotonic()
            is_new_scan = decoded != self._last_scan_key
            debounce_elapsed = now - self._last_scan_at >= 2.0
            if is_new_scan or debounce_elapsed:
                self._last_scan_key = decoded
                self._last_scan_at = now
                self._process_checkin(decoded, CheckInMethod.QR_SCAN.value)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb_frame.shape
        image = QImage(
            rgb_frame.data,
            width,
            height,
            channels * width,
            QImage.Format.Format_RGB888,
        ).copy()
        self.video_label.setPixmap(
            QPixmap.fromImage(image).scaled(
                self.video_label.width(),
                self.video_label.height(),
                Qt.AspectRatioMode.KeepAspectRatio,
            )
        )

    def closeEvent(self, event) -> None:
        self._stop_camera()
        super().closeEvent(event)
