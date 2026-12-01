"""Unit tests for shared DRY UI infrastructure helpers (Part 5 prep)."""

from __future__ import annotations

from datetime import date, datetime
from unittest.mock import MagicMock

from PyQt6.QtCore import QEventLoop, QRunnable, QThreadPool, QTimer
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout

from desktop_portal.dialogs.base_form_dialog import BaseFormDialog
from desktop_portal.dialogs.qr_task import (
    QrGenerationTask,
    QrSignals,
    _QrGenerationTask,
    _QrSignals,
)
from utils import format_date as pkg_format_date
from utils import format_date_vn as pkg_format_date_vn
from utils.date_formatter import format_date, format_date_vn


# ---------------------------------------------------------------------------
# date_formatter tests
# ---------------------------------------------------------------------------


def test_utils_package_reexports():
    assert pkg_format_date is format_date
    assert pkg_format_date_vn is format_date_vn


def test_format_date_vn_handles_date_datetime_strings_and_empty():
    assert format_date_vn(date(2026, 3, 5)) == "05/03/2026"
    assert format_date_vn(datetime(2026, 12, 31, 23, 59)) == "31/12/2026"
    assert format_date_vn("2026-12-01") == "2026-12-01"
    assert format_date_vn(None) == "—"
    assert format_date_vn("") == "—"


def test_format_date_matches_members_page_output():
    assert format_date(date(2026, 3, 5)) == "2026-03-05"
    assert format_date(datetime(2026, 12, 31, 8, 15)) == "2026-12-31"
    assert format_date(date(2026, 3, 5), fmt="%d/%m/%Y") == "05/03/2026"
    assert format_date("05/03/2026") == "05/03/2026"
    assert format_date(None) == "—"
    assert format_date("") == "—"


# ---------------------------------------------------------------------------
# QrGenerationTask / QrSignals tests
# ---------------------------------------------------------------------------


def test_qr_task_aliases_and_success_emission():
    assert _QrSignals is QrSignals
    assert _QrGenerationTask is QrGenerationTask

    mock_service = MagicMock()
    mock_service.generate_qr_payment.return_value = (
        True,
        "data:image/png;base64,AAA",
    )

    task = QrGenerationTask(mock_service, 500000, "HD-001")
    assert isinstance(task, QRunnable)
    assert isinstance(task.signals, QrSignals)

    received = []
    task.signals.finished.connect(lambda ok, payload: received.append((ok, payload)))
    task.run()

    mock_service.generate_qr_payment.assert_called_once_with(500000, "HD-001")
    assert received == [(True, "data:image/png;base64,AAA")]


def test_qr_task_failure_emission_in_threadpool():
    mock_service = MagicMock()
    mock_service.generate_qr_payment.return_value = (False, "Network error")

    task = QrGenerationTask(mock_service, 250000, "HD-002")
    task.setAutoDelete(False)
    received = []
    loop = QEventLoop()

    def _on_finished(ok: bool, payload: str) -> None:
        received.append((ok, payload))
        loop.quit()

    task.signals.finished.connect(_on_finished)
    QThreadPool.globalInstance().start(task)
    QTimer.singleShot(3000, loop.quit)
    loop.exec()

    mock_service.generate_qr_payment.assert_called_once_with(250000, "HD-002")
    assert received == [(False, "Network error")]


# ---------------------------------------------------------------------------
# BaseFormDialog tests
# ---------------------------------------------------------------------------


def test_base_form_dialog_wrap_field_and_layout():
    dialog = BaseFormDialog(title="Test Dialog", fixed_width=480)
    assert dialog.windowTitle() == "Test Dialog"
    assert dialog.width() == 480

    layout = dialog._init_form_layout()
    assert isinstance(layout, QVBoxLayout)
    margins = layout.contentsMargins()
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (
        24,
        20,
        24,
        20,
    )
    assert layout.spacing() == 14

    txt_name = QLineEdit()
    err_lbl = dialog._register_field_error("full_name", txt_name)
    wrapped = dialog._wrap_field("Họ và tên *", txt_name, field_key="full_name")

    wrapped_layout = wrapped.layout()
    assert isinstance(wrapped_layout, QVBoxLayout)
    assert wrapped_layout.count() == 3
    assert isinstance(wrapped_layout.itemAt(0).widget(), QLabel)
    assert wrapped_layout.itemAt(0).widget().text() == "Họ và tên *"
    assert wrapped_layout.itemAt(1).widget() is txt_name
    assert wrapped_layout.itemAt(2).widget() is err_lbl

    plain_input = QLineEdit()
    plain_wrapped = dialog._wrap_field("Ghi chú", plain_input)
    assert plain_wrapped.layout().count() == 2


def test_base_form_dialog_inline_and_field_errors():
    dialog = BaseFormDialog(boxed_error=True)
    assert dialog.lbl_error.isHidden() is True
    assert "#3D1212" in dialog.lbl_error.styleSheet()

    dialog._show_error("Lỗi hệ thống")
    assert dialog.lbl_error.text() == "Lỗi hệ thống"
    assert dialog.lbl_error.isHidden() is False

    dialog._clear_error()
    assert dialog.lbl_error.text() == ""
    assert dialog.lbl_error.isHidden() is True

    txt_phone = QLineEdit()
    err_phone = dialog._register_field_error("phone", txt_phone)
    dialog._set_field_error("phone", "Số điện thoại không hợp lệ")
    assert txt_phone.property("invalid") is True
    assert err_phone.text() == "Số điện thoại không hợp lệ"
    assert err_phone.isHidden() is False

    dialog._set_field_error("unknown_key", "Lỗi chung")
    assert dialog.lbl_error.text() == "Lỗi chung"
    assert dialog.lbl_error.isHidden() is False

    dialog._clear_errors()
    assert txt_phone.property("invalid") is False
    assert err_phone.text() == ""
    assert err_phone.isHidden() is True
    assert dialog.lbl_error.text() == ""
    assert dialog.lbl_error.isHidden() is True


def test_base_form_dialog_busy_toggle_and_close_guard():
    dialog = BaseFormDialog()
    txt_reason = QLineEdit()
    btn_cancel = QPushButton("Hủy Bỏ")
    btn_save = QPushButton("Xác Nhận")

    dialog._configure_busy_controls(
        widgets=[txt_reason, btn_cancel],
        submit_button=btn_save,
        busy_text="Đang lưu dữ liệu…",
    )

    dialog._set_busy(True)
    assert dialog._is_submitting is True
    assert txt_reason.isEnabled() is False
    assert btn_cancel.isEnabled() is False
    assert btn_save.isEnabled() is False
    assert btn_save.text() == "Đang lưu dữ liệu…"

    # Reject and close events must be blocked while busy
    dialog.reject()
    assert dialog.result() == 0
    close_ev = QCloseEvent()
    dialog.closeEvent(close_ev)
    assert close_ev.isAccepted() is False

    dialog._set_busy(False)
    assert dialog._is_submitting is False
    assert txt_reason.isEnabled() is True
    assert btn_cancel.isEnabled() is True
    assert btn_save.isEnabled() is True
    assert btn_save.text() == "Xác Nhận"

    # Close event is accepted when idle
    idle_close_ev = QCloseEvent()
    dialog.closeEvent(idle_close_ev)
    assert idle_close_ev.isAccepted() is True

    # Direct _set_busy with explicit widgets/submit_button restores idle text
    other_input = QLineEdit()
    other_btn = QPushButton("Lưu")
    dialog._set_busy(
        True,
        widgets=[other_input],
        submit_button=other_btn,
        busy_text="Đang xử lý…",
    )
    assert other_input.isEnabled() is False
    assert other_btn.isEnabled() is False
    assert other_btn.text() == "Đang xử lý…"

    dialog._set_busy(False, widgets=[other_input], submit_button=other_btn)
    assert other_input.isEnabled() is True
    assert other_btn.isEnabled() is True
    assert other_btn.text() == "Lưu"
