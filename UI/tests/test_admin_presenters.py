"""Isolated unit tests for Desktop Admin Portal MVP presenters."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from constants import CheckInMethod, CheckInStatus, DenialReason, PaymentMethod
from desktop_portal.presenters import (
    CancelSubscriptionPresenter,
    CheckInPresenter,
    EditMemberPresenter,
    FreezeSubscriptionPresenter,
    InvoiceHistoryPresenter,
    MembersPresenter,
    PosBillingPresenter,
    PtSchedulePresenter,
    RegisterMemberPresenter,
    RenewUpgradePresenter,
    SettingsPresenter,
)
from exceptions import (
    CheckInDeniedException,
    DatabaseTransactionException,
    DuplicateUserException,
    ValidationException,
)
from models.package_plan import PackagePlan


def _sample_plan(
    plan_id: str = "PKG01",
    name: str = "Gói tháng",
    price: float = 500000,
    duration_days: int = 30,
    max_check_in_sessions: int | None = 20,
    total_pt_sessions: int | None = 0,
) -> PackagePlan:
    return PackagePlan(
        plan_id=plan_id,
        name=name,
        price=price,
        duration_days=duration_days,
        max_check_in_sessions=max_check_in_sessions,
        total_pt_sessions=total_pt_sessions,
    )


# ---------------------------------------------------------------------------
# MembersPresenter
# ---------------------------------------------------------------------------


def test_members_presenter_maps_statuses_and_loads_with_freeze_sync():
    today = date.today()
    rows = [
        {
            "username": "HV01",
            "full_name": "Active User",
            "phone": "0911111111",
            "user_status": "ACTIVE",
            "subscription_id": "SUB1",
            "subscription_status": "ACTIVE",
            "plan_name": "Gói tháng",
            "start_date": today,
            "end_date": today + timedelta(days=10),
            "remaining_check_in_sessions": 5,
            "remaining_pt_sessions": 2,
        },
        {
            "username": "HV02",
            "full_name": "Frozen User",
            "phone": "0922222222",
            "user_status": "ACTIVE",
            "subscription_id": "SUB2",
            "subscription_status": "FROZEN",
            "freeze_start_date": today,
            "freeze_end_date": today + timedelta(days=7),
            "end_date": today + timedelta(days=30),
        },
        {
            "username": "HV03",
            "full_name": "Zero Sessions",
            "phone": "0933333333",
            "user_status": "ACTIVE",
            "subscription_id": "SUB3",
            "subscription_status": "ACTIVE",
            "remaining_check_in_sessions": 0,
            "end_date": today + timedelta(days=10),
        },
        {
            "username": "HV04",
            "full_name": "Locked User",
            "phone": "0944444444",
            "user_status": "INACTIVE",
            "subscription_id": "SUB4",
            "subscription_status": "ACTIVE",
        },
        {
            "username": "HV05",
            "full_name": "Expired User",
            "phone": "0955555555",
            "user_status": "ACTIVE",
            "subscription_id": "SUB5",
            "subscription_status": "ACTIVE",
            "end_date": today - timedelta(days=1),
        },
        {
            "username": "HV06",
            "full_name": "No Sub User",
            "phone": "0966666666",
            "user_status": "ACTIVE",
            "subscription_id": None,
        },
    ]
    sub_repo = MagicMock()
    sub_repo.sync_scheduled_freezes = MagicMock()
    sub_repo.get_member_summaries.return_value = rows
    sub_service = MagicMock()

    presenter = MembersPresenter(
        subscription_repo=sub_repo,
        account_service=MagicMock(),
        subscription_service=sub_service,
        invoice_service=MagicMock(),
    )
    members = presenter.load_members()

    sub_service.sync_due_freezes.assert_called_once()
    sub_repo.get_member_summaries.assert_called_once()
    assert [m["status"] for m in members] == [
        "Đang hoạt động",
        "Đang bảo lưu",
        "Hết lượt",
        "Tạm khóa",
        "Hết hạn",
        "Chưa đăng ký",
    ]

    active_filtered = presenter.filter_members(members, "ACTIVE", "0911")
    assert [m["code"] for m in active_filtered] == ["HV01"]
    frozen_filtered = presenter.filter_members(members, "FROZEN", "frozen")
    assert [m["code"] for m in frozen_filtered] == ["HV02"]

    frozen_actions = presenter.get_row_action_state(members[1])
    assert frozen_actions["can_freeze"] is False
    assert frozen_actions["can_cancel"] is True
    assert "Đang bảo lưu" in frozen_actions["freeze_tooltip"]

    eligible, reason = presenter.check_renew_eligibility(members[0])
    assert eligible is True and reason is None
    eligible_frozen, frozen_reason = presenter.check_renew_eligibility(members[1])
    assert eligible_frozen is False and "bảo lưu" in frozen_reason


# ---------------------------------------------------------------------------
# CheckInPresenter
# ---------------------------------------------------------------------------


def test_checkin_presenter_handles_success_denials_and_logs():
    checkin_service = MagicMock()
    checkin_service.process_checkin.return_value = {
        "check_in_id": "CK01",
        "username": "HV01",
        "full_name": "Nguyen A",
        "plan_name": "Gói tháng",
        "end_date": date(2026, 12, 31),
        "remaining_sessions": 9,
    }
    check_in_repo = MagicMock()
    check_in_repo.get_today_logs.return_value = [
        {
            "check_in_id": "CK01",
            "check_in_at": datetime(2026, 12, 1, 8, 30, 0),
            "username": "HV01",
            "full_name": "Nguyen A",
            "status": CheckInStatus.SUCCESS.value,
        },
        {
            "check_in_id": "CK02",
            "check_in_at": datetime(2026, 12, 1, 8, 35, 0),
            "username": "HV02",
            "full_name": "Tran B",
            "status": CheckInStatus.DENIED.value,
            "denial_reason": "Thẻ đang bảo lưu",
        },
    ]

    presenter = CheckInPresenter(
        checkin_service=checkin_service,
        check_in_repo=check_in_repo,
    )
    outcome = presenter.process_checkin("HV01", CheckInMethod.MANUAL.value)
    assert outcome["success"] is True
    assert outcome["title"] == "ĐIỂM DANH THÀNH CÔNG"
    assert outcome["preview"]["expiry_text"] == "Hạn: 2026-12-31"
    assert outcome["should_reload_logs"] is True

    logs = presenter.load_today_logs()
    assert logs[0]["method_text"] == "Nhập mã"
    assert logs[0]["status_variant"] == "success"
    assert logs[1]["status_text"] == "Từ chối (Đang bảo lưu)"
    assert logs[1]["status_variant"] == "warning"

    # Frozen denial formatting
    checkin_service.process_checkin.side_effect = CheckInDeniedException(
        DenialReason.EXPIRED.value,
        username="HV02",
        check_in_id="CK03",
        denial_code="FROZEN",
        member_info={
            "username": "HV02",
            "full_name": "Tran B",
            "plan_name": "VIP",
            "end_date": date(2027, 1, 1),
            "freeze_start_date": date(2026, 12, 1),
            "freeze_end_date": date(2026, 12, 10),
        },
    )
    denied = presenter.process_checkin("QR-2", CheckInMethod.QR_SCAN.value)
    assert denied["success"] is False
    assert denied["tone"] == "warning"
    assert denied["badge_text"] == "ĐANG BẢO LƯU"
    assert "01/12/2026" in denied["message"]
    assert presenter.display_methods["CK03"] == "QR"

    # Database error
    checkin_service.process_checkin.side_effect = DatabaseTransactionException(
        "DB down"
    )
    db_err = presenter.process_checkin("HV01", CheckInMethod.MANUAL.value)
    assert db_err["handled"] is False
    assert db_err["title"] == "LỖI CƠ SỞ DỮ LIỆU"


# ---------------------------------------------------------------------------
# PosBillingPresenter
# ---------------------------------------------------------------------------


def test_pos_billing_presenter_loads_filters_and_summarizes():
    p1 = _sample_plan("P1", "Gói Cơ Bản", 500000, 30, 20, 0)
    p2 = _sample_plan("P2", "Gói VIP PT", 2000000, 90, None, 12)
    pkg_repo = MagicMock()
    pkg_repo.get_active_plans.return_value = [p1, p2]
    user_repo = MagicMock()
    user_repo.get_all_members.return_value = [
        SimpleNamespace(username="HV01", full_name="Nguyen A", phone="0912345678")
    ]

    presenter = PosBillingPresenter(package_repo=pkg_repo, user_repo=user_repo)
    assert presenter.load_members() == [
        {"display": "Nguyen A • 0912345678", "username": "HV01"}
    ]
    assert presenter.load_packages() == [p1, p2]
    assert presenter.filter_packages("vip") == [p2]

    summary = presenter.build_plan_summary(p2)
    assert summary["gym_sessions_text"] == "Không giới hạn"
    assert summary["pt_sessions_text"] == "12 buổi"
    assert summary["total_text"] == "2,000,000 đ"

    card = presenter.build_package_card_data(p2)
    assert card["pt_chip"] == "🏋️ 12 buổi PT"

    user_repo.get_all_members.side_effect = RuntimeError("db error")
    assert presenter.load_members() == []


# ---------------------------------------------------------------------------
# Dialog Presenters
# ---------------------------------------------------------------------------


def test_register_member_presenter_validation_summary_and_vietqr():
    plan = _sample_plan()
    plan_repo = MagicMock()
    plan_repo.get_active_plans.return_value = [plan]
    invoice_service = MagicMock()
    invoice_service.generate_invoice_code.return_value = "HD-999"
    account_service = MagicMock()

    presenter = RegisterMemberPresenter(
        account_service=account_service,
        invoice_service=invoice_service,
        vietqr_service=MagicMock(),
        plan_repo=plan_repo,
    )
    assert presenter.load_active_plans() == [plan]
    summary = presenter.calculate_plan_summary("PKG01", date(2026, 12, 1))
    assert summary["total_text"] == "500,000 đ"
    assert summary["end_date_text"] == "31/12/2026"

    today = date(2026, 12, 1)
    assert presenter.validate_client_inputs(
        "INVALID CODE!", "A", "0912345678", "123456", "PKG01", today, today
    )[0] == "username"
    assert presenter.validate_client_inputs(
        "HV01", "", "0912345678", "123456", "PKG01", today, today
    )[0] == "full_name"
    assert presenter.validate_client_inputs(
        "HV01", "A", "123", "123456", "PKG01", today, today
    )[0] == "phone"
    assert presenter.validate_client_inputs(
        "HV01", "A", "0912345678", "123", "PKG01", today, today
    )[0] == "password"
    assert presenter.validate_client_inputs(
        "HV01", "A", "0912345678", "123456", None, today, today
    ) == (None, "Vui lòng chọn một gói dịch vụ để kích hoạt!")
    assert presenter.validate_client_inputs(
        "HV01", "A", "0912345678", "123456", "PKG01", date(2026, 11, 30), today
    )[0] == "start_date"
    assert presenter.validate_client_inputs(
        "HV01", "A", "0912345678", "123456", "PKG01", today, today
    ) is None

    assert presenter.map_service_error(
        DuplicateUserException("Số điện thoại", "0912345678"), ["phone"]
    )[0] == "phone"
    assert presenter.map_service_error(
        ValidationException("Lỗi email", "email"), ["email"]
    ) == ("email", "[VALIDATION_ERROR] Lỗi email")
    assert presenter.create_vietqr_request(plan) == {
        "amount": 500000,
        "invoice_code": "HD-999",
    }


def test_edit_member_presenter_prefill_and_save():
    account_service = MagicMock()
    account_service.update_member_profile.return_value = {"success": True}
    presenter = EditMemberPresenter(
        {
            "code": "HV01",
            "name": "Nguyen A",
            "phone": "0912345678",
            "email": "a@example.com",
            "gender": 1,
        },
        account_service=account_service,
    )
    assert presenter.get_initial_profile()["username"] == "HV01"
    res = presenter.save_changes(" HV01 ", " Nguyen B ", " 0988777666 ", "  ", 0)
    assert res == {"success": True}
    account_service.update_member_profile.assert_called_once_with(
        username="HV01",
        full_name="Nguyen B",
        phone="0988777666",
        email=None,
        gender=0,
    )


def test_renew_upgrade_presenter_quote_and_persist():
    basic = _sample_plan("P1", "Basic", 500000, 30)
    vip = _sample_plan("P2", "VIP", 1500000, 90)
    plan_repo = MagicMock()
    plan_repo.get_active_plans.return_value = [basic, vip]
    plan_repo.get_by_id.return_value = basic

    sub_repo = MagicMock()
    sub_repo.get_by_id.return_value = SimpleNamespace(plan_id="P1")
    sub_service = MagicMock()
    sub_service.sub_repo = sub_repo
    sub_service.calculate_renew_or_upgrade_quote.return_value = {
        "amount": 1300000,
        "new_end_date": date(2027, 3, 1),
        "explanation": "Khấu trừ 200k",
        "target_plan": vip,
    }
    sub_service.renew_or_upgrade_subscription.return_value = {
        "success": True,
        "plan": vip,
        "new_end_date": date(2027, 3, 1),
    }
    invoice_service = MagicMock()
    invoice_service.generate_invoice_code.return_value = "HD-UPG-1"

    presenter = RenewUpgradePresenter(
        {
            "subscription_id": "SUB1",
            "package_name": "Basic",
            "check_ins_left": 10,
            "sessions_left": 2,
        },
        subscription_service=sub_service,
        invoice_service=invoice_service,
        plan_repo=plan_repo,
        vietqr_service=MagicMock(),
    )
    assert presenter.format_remaining_sessions() == "Còn 10 lượt | 2 PT"
    assert presenter.get_upgrade_plans() == [vip]

    missing_plan = presenter.calculate_quote("UPGRADE", 1, None)
    assert missing_plan["valid"] is False

    quote_res = presenter.calculate_quote("UPGRADE", 1, "P2")
    assert quote_res["valid"] is True
    assert quote_res["amount_text"] == "1,300,000 đ"
    assert quote_res["new_expiry_text"] == "Hạn mới dự kiến: 2027-03-01"

    assert presenter.create_vietqr_request(quote_res["quote"]) == {
        "amount": 1300000,
        "invoice_code": "HD-UPG-1",
    }
    op_res = presenter.persist_operation(
        "UPGRADE", PaymentMethod.VIETQR.value, 1, "P2", "HD-UPG-1"
    )
    assert "VIP" in presenter.format_success_message(op_res)


def test_freeze_and_cancel_presenters():
    sub_service = MagicMock()
    sub_service.freeze_subscription.return_value = {"success": True}
    sub_service.cancel_subscription.return_value = {"success": True}

    freeze_p = FreezeSubscriptionPresenter(
        {"subscription_id": "SUB1", "expiry_date": "2026-12-31"},
        subscription_service=sub_service,
    )
    proj = freeze_p.calculate_projection(date(2026, 12, 5), date(2026, 12, 15))
    assert proj["days_text"] == "Số ngày bảo lưu: 10 ngày"
    assert proj["projected_end_text"] == "Hạn mới dự kiến: 2027-01-10"
    assert proj["auto_unfreeze_text"] == "Tự động mở lại vào ngày: 15/12/2026"

    bad_proj = freeze_p.calculate_projection(date(2026, 12, 5), date(2026, 12, 5))
    assert "0 ngày" in bad_proj["days_text"]

    freeze_p.confirm_freeze(date(2026, 12, 5), date(2026, 12, 15), "Công tác")
    sub_service.freeze_subscription.assert_called_once()

    cancel_p = CancelSubscriptionPresenter(
        {"subscription_id": "SUB1", "name": "Nguyen A", "package_name": "VIP"},
        subscription_service=sub_service,
    )
    cancel_p.confirm_cancel("  Chuyển chỗ ở xa  ")
    sub_service.cancel_subscription.assert_called_once_with(
        subscription_id="SUB1", reason="Chuyển chỗ ở xa"
    )
    assert "VIP" in cancel_p.format_success_message()


# ---------------------------------------------------------------------------
# Admin Page Presenters (InvoiceHistory, PtSchedule, Settings)
# ---------------------------------------------------------------------------


def test_invoice_history_presenter():
    inv_service = MagicMock()
    inv = {
        "code": "HD001",
        "member_name": "Nguyen A",
        "package_name": "Gói tháng",
        "amount": 500000,
        "status": "Đã thanh toán",
    }
    inv_service.list_invoices.return_value = [inv]
    inv_service.filter_invoices.return_value = [inv]

    presenter = InvoiceHistoryPresenter(invoice_service=inv_service)
    assert presenter.list_invoices() == [inv]
    assert presenter.filter_invoices("PAID", "HD001") == [inv]
    assert presenter.is_invoice_paid(inv) is True
    assert "HD001" in presenter.format_refund_prompt(inv)

    presenter.refund_invoice(inv)
    inv_service.refund_invoice.assert_called_once_with("HD001")
    assert inv["status"] == "Đã hoàn tiền"
    assert presenter.is_invoice_paid(inv) is False


def test_pt_schedule_presenter():
    sched_service = MagicMock()
    sched_service.list_trainers.return_value = [{"name": "Coach A", "rating": 4.9}]
    sched_service.list_members.return_value = [{"name": "HV01", "sessions_left": 5}]
    slot = {"pt": "Coach A", "time": "07:00 - 08:00", "member": "HV01", "status": "Chờ xác nhận"}
    sched_service.get_trainer_slots.return_value = [slot]

    presenter = PtSchedulePresenter(schedule_service=sched_service)
    assert len(presenter.list_trainers()) == 1
    assert len(presenter.list_members()) == 1
    assert presenter.get_trainer_slots("Coach A") == [slot]

    presenter.book_slot({"name": "Coach A"}, {"name": "HV01"}, "08:00", "09:00", "01/12/2026")
    sched_service.book_slot.assert_called_once()

    presenter.confirm_slot(slot)
    assert slot["status"] == "Đã xác nhận"
    assert "Coach A" in presenter.format_slot_detail(slot)
    assert "4.9" in presenter.format_trainer_list()


def test_settings_presenter():
    staff_service = MagicMock()
    staff = [
        {"username": "pt01", "name": "Coach A", "role": "PT", "email": "pt@gym.vn", "status": "Hoạt động"}
    ]
    staff_service.list_staff.return_value = staff
    staff_service.toggle_staff_status.return_value = {"status": "Đã khóa"}

    presenter = SettingsPresenter(staff_service=staff_service)
    assert presenter.resolve_role_code("Huấn luyện viên cá nhân (PT)") == "PT"
    assert presenter.resolve_role_code("Quản trị viên (ADMIN)") == "ADMIN"

    presenter.create_staff(" pt02 ", " Coach B ", " b@gym.vn ", " 0901 ", " 123456 ", "PT")
    staff_service.create_staff.assert_called_once_with(
        username="pt02",
        full_name="Coach B",
        email="b@gym.vn",
        phone="0901",
        password="123456",
        role="PT",
    )

    row, new_st = presenter.toggle_staff_status(0)
    assert row["username"] == "pt01"
    assert new_st == "Đã khóa"
    assert "@pt01" in presenter.get_edit_summary(0)
