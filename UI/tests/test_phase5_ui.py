"""Headless tests for the Phase 5 desktop workflows."""

import base64
from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from PyQt6.QtCore import QBuffer, QDate, QIODevice, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QDialog, QLabel

from components.qr_widget import QRWidget
from constants import (
    CheckInMethod,
    CheckInStatus,
    DenialReason,
    PaymentMethod,
)
from desktop_portal.dialogs import register_member_dialog as register_module
from desktop_portal.dialogs import renew_upgrade_dialog as renew_module
from desktop_portal.dialogs import cancel_subscription_dialog as cancel_module
from desktop_portal.dialogs import edit_member_dialog as edit_module
from desktop_portal.dialogs.cancel_subscription_dialog import (
    CancelSubscriptionDialog,
)
from desktop_portal.dialogs.edit_member_dialog import EditMemberDialog
from desktop_portal.dialogs.freeze_subscription_dialog import (
    FreezeSubscriptionDialog,
)
from desktop_portal.dialogs.register_member_dialog import RegisterMemberDialog
from desktop_portal.dialogs.renew_upgrade_dialog import RenewUpgradeDialog
from desktop_portal.views import members_page as members_page_module
from desktop_portal.views.checkin_counter_page import CheckInCounterPage
from desktop_portal.views.members_page import MembersPage
from desktop_portal.views.pos_billing_page import PosBillingPage
from exceptions import CheckInDeniedException, ValidationException
from models.package_plan import PackagePlan
from web_portal.member_portal_window import MemberPortalWindow
from web_portal.pt_portal_window import PtPortalWindow


class _FakePlanRepository:
    def __init__(self, plan):
        self.plan = plan

    def get_active_plans(self):
        return [self.plan]


class _FakeInvoiceService:
    def __init__(self, code="HD-TEST-100"):
        self.code = code

    def generate_invoice_code(self):
        return self.code


class _FakeAccountService:
    def __init__(self, plan):
        self.plan_repo = _FakePlanRepository(plan)
        self.plan = plan
        self.registrations = []
        self.validations = []

    def validate_registration(self, *args, **kwargs):
        self.validations.append((args, kwargs))
        return self.plan

    def register_member_with_package(self, **kwargs):
        self.registrations.append(kwargs)
        return {
            "user": SimpleNamespace(full_name="Nguyen A", username="HV000001"),
            "qr_code": "GYM-QR-HV000001",
        }


def _plan():
    return PackagePlan(
        plan_id="PKG01",
        name="Gói tháng",
        price=500000,
        duration_days=30,
        max_check_in_sessions=20,
    )


def _fill_registration(dialog):
    dialog.txt_name.setText("Nguyen A")
    dialog.txt_phone.setText("0912345678")


def test_qr_widget_displays_data_url_image():
    source_image = QImage(8, 8, QImage.Format.Format_RGB32)
    source_image.fill(Qt.GlobalColor.white)
    buffer = QBuffer()
    assert buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert source_image.save(buffer, "PNG")
    data_url = "data:image/png;base64," + base64.b64encode(
        bytes(buffer.data())
    ).decode("ascii")

    widget = QRWidget(data=data_url, size=100)

    assert widget.qr_label.pixmap() is not None
    assert not widget.qr_label.pixmap().isNull()


def test_qr_widget_rejects_malformed_data_url():
    with pytest.raises(ValueError, match="Base64"):
        QRWidget(data="data:image/png;base64,not base64!", size=100)


def test_vietqr_registration_saves_only_after_confirmation(
    monkeypatch,
):
    plan = _plan()
    service = _FakeAccountService(plan)
    dialog = RegisterMemberDialog(
        account_service=service, invoice_service=_FakeInvoiceService()
    )
    _fill_registration(dialog)
    dialog._set_busy(True)

    def skip_success(result, selected_plan):
        assert result["qr_code"] == "GYM-QR-HV000001"
        assert selected_plan is plan

    dialog._show_success = skip_success

    class _ConfirmedPaymentDialog:
        def __init__(
            self,
            amount,
            order_code,
            package_name,
            parent=None,
            qr_data_url=None,
        ):
            assert amount == 500000
            assert order_code == "HD-TEST-100"
            assert package_name == plan.name
            assert parent is dialog
            assert qr_data_url.startswith("data:image/")

        def exec(self):
            return QDialog.DialogCode.Accepted

    monkeypatch.setattr(
        register_module, "VietQrPaymentDialog", _ConfirmedPaymentDialog
    )
    dialog._on_qr_ready(
        True, "data:image/png;base64,cGF5bWVudA==", plan, "HD-TEST-100"
    )

    assert len(service.registrations) == 1
    assert (
        service.registrations[0]["payment_method"]
        == PaymentMethod.VIETQR.value
    )
    assert service.registrations[0]["invoice_code"] == "HD-TEST-100"
    assert service.registrations[0]["start_date"] == date.today()


def test_register_dialog_effective_start_date_updates_end_date_and_persists():
    plan = _plan()
    service = _FakeAccountService(plan)
    dialog = RegisterMemberDialog(
        account_service=service, invoice_service=_FakeInvoiceService()
    )
    _fill_registration(dialog)

    today_qd = QDate.currentDate()
    assert dialog.dp_start_date.minimumDate() == today_qd
    assert dialog.dp_start_date.date() == today_qd
    assert dialog.txt_end_date.text() == today_qd.addDays(plan.duration_days).toString("dd/MM/yyyy")

    # Past date blocked even if minimumDate constraint bypassed
    past_qd = today_qd.addDays(-1)
    dialog.dp_start_date.setMinimumDate(past_qd)
    dialog.dp_start_date.setDate(past_qd)
    dialog.save_member()
    assert not dialog._errors["start_date"].isHidden()
    assert "trước ngày hiện tại" in dialog._errors["start_date"].text()
    assert len(service.validations) == 0

    dialog.dp_start_date.setMinimumDate(today_qd)
    future_qd = today_qd.addDays(7)
    dialog.dp_start_date.setDate(future_qd)
    assert dialog.txt_end_date.text() == future_qd.addDays(plan.duration_days).toString("dd/MM/yyyy")

    dialog._show_success = lambda *args, **kwargs: None
    dialog._persist_registration(plan, PaymentMethod.CASH.value, None)
    assert len(service.registrations) == 1
    assert service.registrations[0]["start_date"] == future_qd.toPyDate()


def test_cancelled_vietqr_payment_does_not_register(monkeypatch):
    plan = _plan()
    service = _FakeAccountService(plan)
    dialog = RegisterMemberDialog(
        account_service=service, invoice_service=_FakeInvoiceService()
    )
    _fill_registration(dialog)
    dialog._set_busy(True)

    class _CancelledPaymentDialog:
        def __init__(
            self,
            amount,
            order_code,
            package_name,
            parent=None,
            qr_data_url=None,
        ):
            assert amount == 500000
            assert order_code == "HD-TEST-100"
            assert package_name == plan.name
            assert parent is dialog
            assert qr_data_url.startswith("data:image/")

        def exec(self):
            return QDialog.DialogCode.Rejected

    monkeypatch.setattr(
        register_module, "VietQrPaymentDialog", _CancelledPaymentDialog
    )
    dialog._on_qr_ready(
        True, "data:image/png;base64,cGF5bWVudA==", plan, "HD-TEST-100"
    )

    assert service.registrations == []
    assert not dialog._is_submitting


def test_cash_registration_uses_live_service():
    service = _FakeAccountService(_plan())
    dialog = RegisterMemberDialog(
        account_service=service, invoice_service=_FakeInvoiceService()
    )
    _fill_registration(dialog)

    def skip_success(result, selected_plan):
        assert result["qr_code"] == "GYM-QR-HV000001"
        assert selected_plan is service.plan

    dialog._show_success = skip_success

    dialog.save_member()

    assert len(service.registrations) == 1
    assert (
        service.registrations[0]["payment_method"]
        == PaymentMethod.CASH.value
    )
    assert service.registrations[0]["invoice_code"] is None


def test_register_member_wizard_2step_fields_and_validation():
    plan = _plan()
    service = _FakeAccountService(plan)
    dialog = RegisterMemberDialog(
        account_service=service, invoice_service=_FakeInvoiceService()
    )

    # Check 2-Step fields exist and initialized
    assert dialog.txt_code.placeholderText().startswith("VD: MBR-0010")
    assert dialog.cbo_gender.count() == 3
    assert dialog.cbo_gender.currentText() == "Nam"
    assert dialog.txt_password.text() == "123456"
    assert "500,000" in dialog.txt_total_amount.text()

    # Fill invalid short password
    dialog.txt_name.setText("Le Van B")
    dialog.txt_phone.setText("0908889999")
    dialog.txt_password.setText("123")
    dialog.save_member()
    assert len(service.registrations) == 0
    assert not dialog._errors["password"].isHidden()
    assert "ít nhất 6 ký tự" in dialog._errors["password"].text()

    # Fill valid data with custom member code
    dialog.txt_password.setText("securePass123")
    dialog.txt_code.setText("MBR-0099")
    dialog.cbo_gender.setCurrentIndex(1)  # Nu

    def dummy_success(result, selected_plan):
        pass

    dialog._show_success = dummy_success
    dialog.save_member()

    assert len(service.registrations) == 1
    reg = service.registrations[0]
    assert reg["full_name"] == "Le Van B"
    assert reg["phone"] == "0908889999"
    assert reg["username"] == "MBR-0099"
    assert reg["password"] == "securePass123"
    assert reg["gender"] == 0


class _FakeCheckInService:
    def __init__(self, outcome):
        self.outcome = outcome
        self.calls = []

    def process_checkin(self, key, method):
        self.calls.append((key, method))
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


class _FakeCheckInRepository:
    def __init__(self, logs=None):
        self.logs = logs or []

    def get_today_logs(self):
        return self.logs


class _FakeMemberSummaryRepository:
    def get_member_summaries(self):
        return [
            {
                "username": "HV000001",
                "full_name": "Nguyen A",
                "phone": "0912345678",
                "email": "a@example.com",
                "user_status": "ACTIVE",
                "subscription_id": "SUB0001",
                "qr_code": "GYM-QR-HV000001",
                "start_date": date.today(),
                "end_date": date.today(),
                "subscription_status": "ACTIVE",
                "remaining_check_in_sessions": 4,
                "remaining_pt_sessions": 2,
                "assigned_pt_id": None,
                "plan_id": "PKG01",
                "plan_name": "Gói tháng",
            }
        ]


class _FakePackageRepository:
    def __init__(self, plans):
        self.plans = plans

    def get_active_plans(self):
        return self.plans


def test_checkin_page_uses_manual_service_and_refreshes_logs():
    checkin_service = _FakeCheckInService(
        {
            "check_in_id": "CK000001",
            "check_in_at": date.today(),
            "username": "HV000001",
            "full_name": "Nguyen A",
            "plan_name": "Gói tháng",
            "end_date": date.today(),
            "remaining_sessions": 19,
        }
    )
    logs = [
        {
            "check_in_id": "CK000001",
            "check_in_at": date.today(),
            "username": "HV000001",
            "full_name": "Nguyen A",
            "status": CheckInStatus.SUCCESS.value,
        }
    ]
    page = CheckInCounterPage(
        checkin_service=checkin_service,
        check_in_repo=_FakeCheckInRepository(logs),
    )
    page.txt_search.setText("0912345678")
    page.do_checkin()

    assert checkin_service.calls == [
        ("0912345678", CheckInMethod.MANUAL.value)
    ]
    assert page.table.rowCount() == 1
    assert page.status_title.text() == "ĐIỂM DANH THÀNH CÔNG"


def test_checkin_without_subscription_does_not_add_persisted_log():
    service = _FakeCheckInService(
        CheckInDeniedException(
            "Không tìm thấy thẻ hoặc gói tập hợp lệ.",
            username="0912345678",
        )
    )
    page = CheckInCounterPage(
        checkin_service=service,
        check_in_repo=_FakeCheckInRepository(),
    )
    page.txt_search.setText("0912345678")
    page.do_checkin()

    assert page.table.rowCount() == 0
    assert page.status_title.text() == "ĐIỂM DANH BỊ TỪ CHỐI"


def test_checkin_page_expired_denial_shows_member_preview_and_log():
    expired_end = date(2026, 11, 20)
    err = CheckInDeniedException(
        DenialReason.EXPIRED.value,
        username="HV000001",
        check_in_id="CK000101",
        denial_code="EXPIRED",
        member_info={
            "username": "HV000001",
            "full_name": "Nguyen A",
            "plan_name": "Gói tháng",
            "end_date": expired_end,
            "freeze_start_date": None,
            "freeze_end_date": None,
            "status": "EXPIRED",
        },
    )
    logs = [
        {
            "check_in_id": "CK000101",
            "check_in_at": date(2026, 11, 29),
            "username": "HV000001",
            "full_name": "Nguyen A",
            "status": CheckInStatus.DENIED.value,
            "denial_reason": DenialReason.EXPIRED.value,
        }
    ]
    page = CheckInCounterPage(
        checkin_service=_FakeCheckInService(err),
        check_in_repo=_FakeCheckInRepository(logs),
    )
    page.txt_search.setText("0912345678")
    page.do_checkin()

    assert page.status_title.text() == "THẺ HỘI VIÊN ĐÃ HẾT HẠN"
    assert page.badge_status.text() == "HẾT HẠN"
    assert "20/11/2026" in page.status_message.text()
    assert page.lbl_member_name.text() == "Nguyen A"
    assert page.lbl_code.text() == "Mã HV: HV000001"
    assert page.lbl_pkg.text() == "Gói: Gói tháng"
    assert page.lbl_expiry.text() == "Hạn: 2026-11-20"
    assert page.table.rowCount() == 1
    assert page.table.item(0, 4).text() == "Từ chối (Hết hạn)"


def test_checkin_page_frozen_denial_shows_warning_and_log():
    freeze_start = date(2026, 11, 25)
    freeze_end = date(2026, 12, 5)
    denial_reason = "Thẻ hội viên đang bảo lưu đến ngày 05/12/2026."
    err = CheckInDeniedException(
        denial_reason,
        username="HV000002",
        check_in_id="CK000102",
        denial_code="FROZEN",
        member_info={
            "username": "HV000002",
            "full_name": "Tran B",
            "plan_name": "Gói VIP",
            "end_date": date(2027, 1, 10),
            "freeze_start_date": freeze_start,
            "freeze_end_date": freeze_end,
            "status": "FROZEN",
        },
    )
    logs = [
        {
            "check_in_id": "CK000102",
            "check_in_at": date(2026, 11, 29),
            "username": "HV000002",
            "full_name": "Tran B",
            "status": CheckInStatus.DENIED.value,
            "denial_reason": denial_reason,
        }
    ]
    page = CheckInCounterPage(
        checkin_service=_FakeCheckInService(err),
        check_in_repo=_FakeCheckInRepository(logs),
    )
    page.txt_search.setText("HV000002")
    page.do_checkin()

    assert page.status_title.text() == "THẺ ĐANG ĐƯỢC BẢO LƯU"
    assert page.badge_status.text() == "ĐANG BẢO LƯU"
    assert page.status_card.property("checkinStatus") == "warning"
    assert "25/11/2026" in page.status_message.text()
    assert "05/12/2026" in page.status_message.text()
    assert page.lbl_member_name.text() == "Tran B"
    assert page.lbl_code.text() == "Mã HV: HV000002"
    assert page.lbl_pkg.text() == "Gói: Gói VIP"
    assert page.lbl_expiry.text() == "Hạn: 2027-01-10"
    assert page.table.rowCount() == 1
    assert page.table.item(0, 4).text() == "Từ chối (Đang bảo lưu)"


def test_checkin_page_not_started_denial_shows_warning_and_start_date():
    future_start = date(2026, 12, 10)
    denial_reason = "Gói tập chưa đến ngày hiệu lực (bắt đầu từ 10/12/2026)."
    err = CheckInDeniedException(
        denial_reason,
        username="HV000003",
        check_in_id="CK000103",
        denial_code="NOT_STARTED",
        member_info={
            "username": "HV000003",
            "full_name": "Le C",
            "plan_name": "Gói Standard",
            "start_date": future_start,
            "end_date": date(2027, 1, 9),
            "status": "ACTIVE",
        },
    )
    page = CheckInCounterPage(
        checkin_service=_FakeCheckInService(err),
        check_in_repo=_FakeCheckInRepository([]),
    )
    page.txt_search.setText("HV000003")
    page.do_checkin()

    assert page.status_title.text() == "GÓI TẬP CHƯA CÓ HIỆU LỰC"
    assert page.badge_status.text() == "CHƯA HIỆU LỰC"
    assert page.status_card.property("checkinStatus") == "warning"
    assert "10/12/2026" in page.status_message.text()
    assert page.lbl_member_name.text() == "Le C"


def test_members_page_maps_live_summary_to_active_member():
    page = MembersPage(
        subscription_repo=_FakeMemberSummaryRepository()
    )

    assert page.table.rowCount() == 1
    assert page._members[0]["status"] == "Đang hoạt động"
    assert page._members[0]["qr_code"] == "GYM-QR-HV000001"


def test_package_catalog_uses_repository_plans():
    plan = _plan()
    page = PosBillingPage(package_repo=_FakePackageRepository([plan]))

    assert page._plans == [plan]
    assert any(
        label.text() == plan.name
        for label in page.findChildren(QLabel)
    )


def test_member_portal_tabs_and_workout_history():
    window = MemberPortalWindow()
    assert window.tabs.count() == 4
    tab_titles = [window.tabs.tabText(i) for i in range(4)]
    assert tab_titles == [
        "💳 Thẻ Điện Tử & Hồ Sơ",
        "📅 Đặt Lịch Huấn Luyện Viên",
        "📈 Chỉ Số Cơ Thể InBody",
        "🕒 Nhật Ký Tập Luyện",
    ]

    # Verify initial state of history table
    assert window.history_table.columnCount() == 4
    total_events = len(window.workout_events)
    assert window.history_table.rowCount() == total_events

    # Test CHECKIN filter
    window.apply_history_filter("CHECKIN")
    checkin_count = sum(
        1 for e in window.workout_events if e["type"] == "CHECKIN"
    )
    assert window.history_table.rowCount() == checkin_count

    # Test PT filter
    window.apply_history_filter("PT")
    pt_count = sum(1 for e in window.workout_events if e["type"] == "PT")
    assert window.history_table.rowCount() == pt_count

    # Reset to ALL
    window.apply_history_filter("ALL")
    assert window.history_table.rowCount() == total_events


def test_pt_portal_tabs_and_availability_grid():
    window = PtPortalWindow()
    assert window.tabs.count() == 4
    tab_titles = [window.tabs.tabText(i) for i in range(4)]
    assert tab_titles == [
        "📅 Lịch Dạy & Buổi Hẹn",
        "👥 Danh Sách Học Viên",
        "⏱ Đăng Ký Ca Rảnh",
        "👤 Hồ Sơ & Đánh Giá",
    ]

    # Tab 1 Schedule layout verification (with Ngày column)
    assert window.schedule_table.columnCount() == 6
    assert window.schedule_table.columnWidth(5) == 150

    # Tab 2 Students layout & search verification
    assert window.students_table.columnCount() == 5
    assert window.students_table.columnWidth(4) == 160
    window.txt_student_search.setText("Hoàng Nam")
    assert window.students_table.rowCount() == 1
    window.txt_student_search.setText("")
    assert window.students_table.rowCount() > 1

    # Tab 3 Availability grid verification
    assert len(window.day_buttons) == 7
    assert window.avail_table.columnCount() == 4
    assert window.avail_table.columnWidth(3) == 140

    # Test adding a slot
    initial_count = len(window.availability_slots)
    window.cbo_start_time.setCurrentText("14:00")
    window.cbo_end_time.setCurrentText("15:00")
    window.add_avail_slot()
    assert len(window.availability_slots) == initial_count + 1

    # Test removing slot
    added_slot = window.availability_slots[-1]
    window.remove_avail_slot(added_slot)
    assert len(window.availability_slots) == initial_count


class _FakeAccountLifecycleService:
    def __init__(self):
        self.profile_updates = []
        self.error_to_raise = None

    def update_member_profile(self, **kwargs):
        if self.error_to_raise:
            raise self.error_to_raise
        self.profile_updates.append(kwargs)
        return {"success": True, **kwargs}


class _FakeSubscriptionLifecycleService:
    def __init__(self):
        self.freeze_calls = []
        self.cancel_calls = []
        self.error_to_raise = None

    def freeze_subscription(self, **kwargs):
        reason = (kwargs.get("reason") or "").strip()
        if len(reason) < 3:
            raise ValidationException(
                "Vui lòng nhập lý do bảo lưu gói tập (tối thiểu 3 ký tự).",
                "reason",
            )
        if self.error_to_raise:
            raise self.error_to_raise
        self.freeze_calls.append(kwargs)
        return {"success": True, **kwargs}

    def cancel_subscription(self, **kwargs):
        reason = (kwargs.get("reason") or "").strip()
        if len(reason) < 10:
            raise ValidationException(
                "Vui lòng nhập lý do hủy gói (tối thiểu 10 ký tự).",
                "reason",
            )
        if self.error_to_raise:
            raise self.error_to_raise
        self.cancel_calls.append(kwargs)
        return {"success": True, **kwargs}


def _sample_member_view(**overrides):
    data = {
        "code": "HV000001",
        "name": "Nguyen Van A",
        "phone": "0912345678",
        "email": "a@example.com",
        "gender": 0,
        "subscription_id": "SUB0001",
        "subscription_status": "ACTIVE",
        "package_name": "Gói tháng",
        "expiry_date": "2026-12-31",
    }
    data.update(overrides)
    return data


def test_edit_member_dialog_prefill_validation_and_save(monkeypatch):
    info_calls = []
    monkeypatch.setattr(
        edit_module.QMessageBox,
        "information",
        lambda parent, title, text: info_calls.append((title, text)),
    )
    service = _FakeAccountLifecycleService()
    dialog = EditMemberDialog(
        _sample_member_view(), account_service=service
    )

    assert dialog.txt_username.isReadOnly()
    assert dialog.txt_username.text() == "HV000001"
    assert dialog.txt_full_name.text() == "Nguyen Van A"
    assert dialog.txt_phone.text() == "0912345678"
    assert dialog.txt_email.text() == "a@example.com"
    assert dialog.cbo_gender.currentData() == 0

    # Validation error displayed without accepting
    service.error_to_raise = ValidationException(
        "Số điện thoại không hợp lệ.", "phone"
    )
    dialog.save_changes()
    assert not dialog.lbl_error.isHidden()
    assert "Số điện thoại không hợp lệ." in dialog.lbl_error.text()
    assert dialog.result() != QDialog.DialogCode.Accepted

    # Valid save calls service and accepts
    service.error_to_raise = None
    dialog.txt_full_name.setText("Nguyen Van A Updated")
    dialog.txt_phone.setText("0988777666")
    dialog.txt_email.setText("updated@example.com")
    dialog.cbo_gender.setCurrentIndex(2)
    dialog.save_changes()

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert len(service.profile_updates) == 1
    assert service.profile_updates[0] == {
        "username": "HV000001",
        "full_name": "Nguyen Van A Updated",
        "phone": "0988777666",
        "email": "updated@example.com",
        "gender": 2,
    }
    assert dialog.result_data["full_name"] == "Nguyen Van A Updated"
    assert len(info_calls) == 1
    assert "Nguyen Van A Updated" in info_calls[0][1]


def test_freeze_subscription_dialog_projection_and_confirm():
    service = _FakeSubscriptionLifecycleService()
    dialog = FreezeSubscriptionDialog(
        _sample_member_view(expiry_date="2026-12-31"),
        subscription_service=service,
    )

    today_qd = QDate.currentDate()
    start_qd = today_qd.addDays(2)
    end_qd = today_qd.addDays(12)

    dialog.dp_start.setDate(start_qd)
    dialog.dp_end.setDate(end_qd)

    assert "10 ngày" in dialog.lbl_days_frozen.text()
    assert "2027-01-10" in dialog.lbl_projected_end.text()
    assert end_qd.toString("dd/MM/yyyy") in dialog.lbl_auto_unfreeze.text()

    # Invalid range (end <= start) updates projection cleanly
    dialog.dp_end.setDate(start_qd)
    assert "0 ngày" in dialog.lbl_days_frozen.text()
    assert "..." in dialog.lbl_projected_end.text()

    # Restore valid dates and test short reason block
    dialog.dp_end.setDate(end_qd)
    dialog.txt_reason.setText("ab")
    dialog.confirm_freeze()
    assert not dialog.lbl_error.isHidden()
    assert "tối thiểu 3 ký tự" in dialog.lbl_error.text()
    assert service.freeze_calls == []
    assert dialog.result() != QDialog.DialogCode.Accepted

    # Valid reason calls service & accepts
    dialog.txt_reason.setText("Đi công tác nước ngoài")
    dialog.confirm_freeze()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert len(service.freeze_calls) == 1
    assert service.freeze_calls[0] == {
        "subscription_id": "SUB0001",
        "freeze_start_date": start_qd.toPyDate(),
        "freeze_end_date": end_qd.toPyDate(),
        "reason": "Đi công tác nước ngoài",
    }


def test_cancel_subscription_dialog_validation_and_confirm(monkeypatch):
    info_calls = []
    monkeypatch.setattr(
        cancel_module.QMessageBox,
        "information",
        lambda parent, title, text: info_calls.append((title, text)),
    )
    service = _FakeSubscriptionLifecycleService()
    dialog = CancelSubscriptionDialog(
        _sample_member_view(), subscription_service=service
    )

    dialog.txt_reason.setPlainText("Quá ngắn")
    dialog.confirm_cancel()
    assert not dialog.lbl_error.isHidden()
    assert "tối thiểu 10 ký tự" in dialog.lbl_error.text()
    assert service.cancel_calls == []
    assert dialog.result() != QDialog.DialogCode.Accepted

    dialog.txt_reason.setPlainText("Khách hàng chuyển chỗ ở xa phòng tập")
    dialog.confirm_cancel()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert service.cancel_calls == [
        {
            "subscription_id": "SUB0001",
            "reason": "Khách hàng chuyển chỗ ở xa phòng tập",
        }
    ]
    assert len(info_calls) == 1
    assert "thành công" in info_calls[0][1].lower()


class _FakeLifecycleSummaryRepository:
    def __init__(self, rows):
        self.rows = rows
        self.calls = 0

    def get_member_summaries(self):
        self.calls += 1
        return self.rows


def test_members_page_action_button_states_and_dialog_reload(monkeypatch):
    today = date.today()
    rows = [
        {
            "username": "HV001",
            "full_name": "Active Member",
            "phone": "0911111111",
            "email": "a1@example.com",
            "gender": 1,
            "user_status": "ACTIVE",
            "subscription_id": "SUB001",
            "qr_code": "QR1",
            "start_date": today,
            "end_date": today + timedelta(days=30),
            "freeze_start_date": None,
            "freeze_end_date": None,
            "subscription_status": "ACTIVE",
            "remaining_check_in_sessions": 10,
            "remaining_pt_sessions": 0,
            "assigned_pt_id": None,
            "plan_id": "PKG01",
            "plan_name": "Gói tháng",
        },
        {
            "username": "HV002",
            "full_name": "Frozen Member",
            "phone": "0922222222",
            "email": "a2@example.com",
            "gender": 0,
            "user_status": "ACTIVE",
            "subscription_id": "SUB002",
            "qr_code": "QR2",
            "start_date": today,
            "end_date": today + timedelta(days=30),
            "freeze_start_date": today,
            "freeze_end_date": date(2026, 12, 10),
            "subscription_status": "FROZEN",
            "remaining_check_in_sessions": 10,
            "remaining_pt_sessions": 0,
            "assigned_pt_id": None,
            "plan_id": "PKG01",
            "plan_name": "Gói tháng",
        },
        {
            "username": "HV003",
            "full_name": "Cancelled Member",
            "phone": "0933333333",
            "email": "a3@example.com",
            "gender": 1,
            "user_status": "ACTIVE",
            "subscription_id": "SUB003",
            "qr_code": "QR3",
            "start_date": today,
            "end_date": today + timedelta(days=30),
            "freeze_start_date": None,
            "freeze_end_date": None,
            "subscription_status": "CANCELLED",
            "remaining_check_in_sessions": 0,
            "remaining_pt_sessions": 0,
            "assigned_pt_id": None,
            "plan_id": "PKG01",
            "plan_name": "Gói tháng",
        },
        {
            "username": "HV004",
            "full_name": "Scheduled Freeze Member",
            "phone": "0944444444",
            "email": "a4@example.com",
            "gender": 1,
            "user_status": "ACTIVE",
            "subscription_id": "SUB004",
            "qr_code": "QR4",
            "start_date": today,
            "end_date": today + timedelta(days=35),
            "freeze_start_date": date(2026, 12, 5),
            "freeze_end_date": date(2026, 12, 10),
            "subscription_status": "ACTIVE",
            "remaining_check_in_sessions": 10,
            "remaining_pt_sessions": 0,
            "assigned_pt_id": None,
            "plan_id": "PKG01",
            "plan_name": "Gói tháng",
        },
    ]
    repo = _FakeLifecycleSummaryRepository(rows)
    fake_account_service = _FakeAccountLifecycleService()
    fake_subscription_service = _FakeSubscriptionLifecycleService()
    fake_invoice_service = _FakeInvoiceService()
    page = MembersPage(
        subscription_repo=repo,
        account_service=fake_account_service,
        subscription_service=fake_subscription_service,
        invoice_service=fake_invoice_service,
    )

    assert page.table.rowCount() == 4
    assert repo.calls == 1

    # Row 0: ACTIVE -> edit, freeze, cancel all enabled
    w_active = page.table.cellWidget(0, 6)
    assert w_active.btn_edit.isEnabled()
    assert w_active.btn_freeze.isEnabled()
    assert w_active.btn_cancel.isEnabled()

    # Row 1: FROZEN -> freeze disabled with tooltip, cancel enabled
    w_frozen = page.table.cellWidget(1, 6)
    assert w_frozen.btn_edit.isEnabled()
    assert not w_frozen.btn_freeze.isEnabled()
    assert "Đang bảo lưu đến 2026-12-10" in w_frozen.btn_freeze.toolTip()
    assert w_frozen.btn_cancel.isEnabled()
    status_item = page.table.item(1, 5)
    assert status_item.text() == "Đang bảo lưu"
    assert "2026-12-10" in status_item.toolTip()

    # Row 2: CANCELLED -> freeze & cancel disabled
    w_cancelled = page.table.cellWidget(2, 6)
    assert w_cancelled.btn_edit.isEnabled()
    assert not w_cancelled.btn_freeze.isEnabled()
    assert not w_cancelled.btn_cancel.isEnabled()

    # Row 3: ACTIVE with scheduled freeze -> freeze disabled with schedule tip
    w_sched = page.table.cellWidget(3, 6)
    assert w_sched.btn_edit.isEnabled()
    assert not w_sched.btn_freeze.isEnabled()
    assert "Đã hẹn bảo lưu: 2026-12-05 → 2026-12-10" in (
        w_sched.btn_freeze.toolTip()
    )
    assert w_sched.btn_cancel.isEnabled()

    # Accepted dialogs reload members; rejected dialogs do not
    class _AcceptedAccountStub:
        def __init__(self, member, parent, account_service=None):
            assert account_service is fake_account_service

        def exec(self):
            return QDialog.DialogCode.Accepted

    class _AcceptedSubStub:
        def __init__(self, member, parent, subscription_service=None):
            assert subscription_service is fake_subscription_service

        def exec(self):
            return QDialog.DialogCode.Accepted

    class _RejectedAccountStub:
        def __init__(self, member, parent, account_service=None):
            assert account_service is fake_account_service

        def exec(self):
            return QDialog.DialogCode.Rejected

    monkeypatch.setattr(
        members_page_module, "EditMemberDialog", _AcceptedAccountStub
    )
    page.open_edit_dialog(page._members[0])
    assert repo.calls == 2

    monkeypatch.setattr(
        members_page_module, "FreezeSubscriptionDialog", _AcceptedSubStub
    )
    page.open_freeze_dialog(page._members[0])
    assert repo.calls == 3

    monkeypatch.setattr(
        members_page_module, "CancelSubscriptionDialog", _AcceptedSubStub
    )
    page.open_cancel_dialog(page._members[0])
    assert repo.calls == 4

    monkeypatch.setattr(
        members_page_module, "EditMemberDialog", _RejectedAccountStub
    )
    page.open_edit_dialog(page._members[0])
    assert repo.calls == 4


class _FakeRenewUpgradeService:
    def __init__(self, plans):
        self.plan_repo = _FakePackageRepository(plans)
        self.plans = {p.plan_id: p for p in plans}
        self.quote_calls = []
        self.persist_calls = []

    def calculate_renew_or_upgrade_quote(
        self, subscription_id, mode, months=1, new_plan_id=None
    ):
        self.quote_calls.append((subscription_id, mode, months, new_plan_id))
        if mode == "RENEW":
            plan = self.plans["PKG01"]
            amount = int(plan.price) * months
            new_end = date(2026, 12, 31) + timedelta(days=30 * months)
            return {
                "mode": "RENEW",
                "target_plan": plan,
                "amount": amount,
                "new_end_date": new_end,
                "explanation": f"Gia hạn {months} tháng",
            }
        plan = self.plans[new_plan_id]
        return {
            "mode": "UPGRADE",
            "target_plan": plan,
            "amount": int(plan.price) - 200000,
            "new_end_date": date(2027, 3, 1),
            "explanation": "Khấu trừ 200,000 đ",
        }

    def renew_or_upgrade_subscription(self, **kwargs):
        self.persist_calls.append(kwargs)
        plan = self.plans.get(kwargs.get("new_plan_id") or "PKG01")
        return {
            "success": True,
            "plan": plan,
            "new_end_date": date(2027, 1, 30),
        }


def test_renew_upgrade_dialog_mode_switch_quote_and_cash_success(
    monkeypatch,
):
    basic = _plan()  # 500,000
    vip = PackagePlan(
        plan_id="PKG_VIP",
        name="Gói VIP 90 Ngày",
        price=1500000,
        duration_days=90,
    )
    service = _FakeRenewUpgradeService([basic, vip])
    member = _sample_member_view(package_name=basic.name)
    dialog = RenewUpgradeDialog(
        member,
        subscription_service=service,
        invoice_service=_FakeInvoiceService("HD-RENEW-001"),
        plan_repo=service.plan_repo,
    )

    # Initial mode: RENEW 1 month -> 500,000 đ
    assert dialog.rb_renew.isChecked()
    assert "500,000 đ" in dialog.lbl_amount.text()
    assert "2027-01-30" in dialog.lbl_new_expiry.text()

    # Switch to 3 months -> 1,500,000 đ
    idx_3m = dialog.cbo_months.findData(3)
    dialog.cbo_months.setCurrentIndex(idx_3m)
    assert "1,500,000 đ" in dialog.lbl_amount.text()
    assert "2027-03-31" in dialog.lbl_new_expiry.text()

    # Switch to UPGRADE -> VIP plan (1,500,000 - 200,000 = 1,300,000 đ)
    dialog.rb_upgrade.setChecked(True)
    assert not dialog.cbo_plans.isHidden()
    assert "1,300,000 đ" in dialog.lbl_amount.text()
    assert "2027-03-01" in dialog.lbl_new_expiry.text()

    # Cash checkout success
    monkeypatch.setattr(
        renew_module.QMessageBox, "information", lambda *args, **kwargs: None
    )
    dialog.rb_cash.setChecked(True)
    dialog.submit_payment()

    assert dialog.result() == QDialog.DialogCode.Accepted
    assert len(service.persist_calls) == 1
    assert service.persist_calls[0]["mode"] == "UPGRADE"
    assert (
        service.persist_calls[0]["payment_method"]
        == PaymentMethod.CASH.value
    )


def test_renew_upgrade_dialog_vietqr_cancelled_shows_error_inline(
    monkeypatch,
):
    basic = _plan()
    service = _FakeRenewUpgradeService([basic])
    dialog = RenewUpgradeDialog(
        _sample_member_view(package_name=basic.name),
        subscription_service=service,
        invoice_service=_FakeInvoiceService("HD-RENEW-001"),
        plan_repo=service.plan_repo,
    )
    dialog._set_busy(True)

    class _CancelledQrDialog:
        def __init__(self, *args, **kwargs):
            pass

        def exec(self):
            return QDialog.DialogCode.Rejected

    monkeypatch.setattr(
        renew_module, "VietQrPaymentDialog", _CancelledQrDialog
    )
    quote = service.calculate_renew_or_upgrade_quote("SUB001", "RENEW", 1)
    dialog._on_qr_ready(
        True,
        "data:image/png;base64,cGF5bWVudA==",
        quote,
        "HD-RENEW-001",
    )

    assert service.persist_calls == []
    assert not dialog._is_submitting
    assert not dialog.lbl_error.isHidden()
    assert "hủy" in dialog.lbl_error.text().lower()


def test_members_page_renew_button_eligibility_and_reload(monkeypatch):
    today = date.today()
    rows = [
        {
            "username": "HV001",
            "full_name": "Active Member",
            "phone": "0911111111",
            "email": "a1@example.com",
            "gender": 1,
            "user_status": "ACTIVE",
            "subscription_id": "SUB001",
            "qr_code": "QR1",
            "start_date": today,
            "end_date": today + timedelta(days=30),
            "freeze_start_date": None,
            "freeze_end_date": None,
            "subscription_status": "ACTIVE",
            "remaining_check_in_sessions": 10,
            "remaining_pt_sessions": 0,
            "assigned_pt_id": None,
            "plan_id": "PKG01",
            "plan_name": "Gói tháng",
        },
        {
            "username": "HV002",
            "full_name": "Frozen Member",
            "phone": "0922222222",
            "email": "a2@example.com",
            "gender": 0,
            "user_status": "ACTIVE",
            "subscription_id": "SUB002",
            "qr_code": "QR2",
            "start_date": today,
            "end_date": today + timedelta(days=30),
            "freeze_start_date": today,
            "freeze_end_date": today + timedelta(days=5),
            "subscription_status": "FROZEN",
            "remaining_check_in_sessions": 10,
            "remaining_pt_sessions": 0,
            "assigned_pt_id": None,
            "plan_id": "PKG01",
            "plan_name": "Gói tháng",
        },
        {
            "username": "HV003",
            "full_name": "Cancelled Member",
            "phone": "0933333333",
            "email": "a3@example.com",
            "gender": 1,
            "user_status": "ACTIVE",
            "subscription_id": "SUB003",
            "qr_code": "QR3",
            "start_date": today,
            "end_date": today + timedelta(days=30),
            "freeze_start_date": None,
            "freeze_end_date": None,
            "subscription_status": "CANCELLED",
            "remaining_check_in_sessions": 0,
            "remaining_pt_sessions": 0,
            "assigned_pt_id": None,
            "plan_id": "PKG01",
            "plan_name": "Gói tháng",
        },
    ]
    repo = _FakeLifecycleSummaryRepository(rows)
    fake_account_service = _FakeAccountLifecycleService()
    fake_subscription_service = _FakeSubscriptionLifecycleService()
    fake_invoice_service = _FakeInvoiceService()
    page = MembersPage(
        subscription_repo=repo,
        account_service=fake_account_service,
        subscription_service=fake_subscription_service,
        invoice_service=fake_invoice_service,
    )

    assert page.table.columnWidth(6) == 335
    w_active = page.table.cellWidget(0, 6)
    assert w_active.btn_renew.text() == "Gia hạn / Nâng cấp"
    assert w_active.btn_renew.isEnabled()

    warnings = []
    dialog_opened = []

    class _RenewStub:
        def __init__(
            self,
            member,
            parent,
            subscription_service=None,
            invoice_service=None,
        ):
            assert subscription_service is fake_subscription_service
            assert invoice_service is fake_invoice_service
            dialog_opened.append(member["code"])

        def exec(self):
            return QDialog.DialogCode.Accepted

    monkeypatch.setattr(
        members_page_module.QMessageBox,
        "warning",
        lambda *args, **kwargs: warnings.append(args),
    )
    monkeypatch.setattr(
        members_page_module, "RenewUpgradeDialog", _RenewStub
    )

    # Ineligible FROZEN and CANCELLED trigger warning & do NOT open dialog
    page.open_renew_upgrade_dialog(page._members[1])
    page.open_renew_upgrade_dialog(page._members[2])
    assert len(warnings) == 2
    assert dialog_opened == []
    assert repo.calls == 1

    # Eligible ACTIVE opens RenewUpgradeDialog & reloads on Accepted
    page.open_renew_upgrade_dialog(page._members[0])
    assert dialog_opened == ["HV001"]
    assert repo.calls == 2
