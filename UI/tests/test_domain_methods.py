"""Unit tests for pure domain & actor methods across UI/models/ (Part 2)."""

from datetime import date, datetime, time, timedelta

import pytest

from constants import (
    CheckInStatus,
    DenialReason,
    InvoiceStatus,
    PaymentMethod,
    RoleID,
    SubscriptionStatus,
    TransactionType,
    UserStatus,
)
from exceptions import PackageNotFoundException, ValidationException
from models.admin import Admin
from models.check_in_log import CheckInLog
from models.invoice import Invoice
from models.member import Member
from models.member_subscription import MemberSubscription
from models.notification import Notification
from models.package_plan import PackagePlan
from models.pt import PT
from models.user import User


def _plan_basic(is_active: int = 1) -> PackagePlan:
    return PackagePlan(
        plan_id="PLAN_BASIC",
        name="Gói Cơ Bản",
        duration_days=30,
        price=600000.0,
        max_check_in_sessions=15,
        is_pt_included=0,
        total_pt_sessions=0,
        is_active=is_active,
    )


def _plan_vip() -> PackagePlan:
    return PackagePlan(
        plan_id="PLAN_VIP",
        name="Gói VIP",
        duration_days=90,
        price=1500000.0,
        max_check_in_sessions=None,
        is_pt_included=1,
        total_pt_sessions=6,
        is_active=1,
    )


# ---------------------------------------------------------------------------
# User & Member Actor Domain Methods
# ---------------------------------------------------------------------------

def test_user_phone_email_name_and_profile_update():
    assert User.normalize_and_validate_phone("+84 912-345.678") == "0912345678"
    assert User.validate_optional_email("  test@gym.vn  ") == "test@gym.vn"
    assert User.validate_optional_email("   ") is None
    assert User.validate_full_name("  Nguyễn Văn A  ", max_length=50) == "Nguyễn Văn A"

    with pytest.raises(ValidationException) as exc:
        User.normalize_and_validate_phone("12345")
    assert exc.value.field_name == "phone"

    with pytest.raises(ValidationException) as exc:
        User.validate_optional_email("bad-email")
    assert exc.value.field_name == "email"

    with pytest.raises(ValidationException) as exc:
        User.validate_full_name("A" * 51, max_length=50)
    assert exc.value.field_name == "full_name"

    user = Member(username="HV01", full_name="Old Name", phone="0900000001")
    result = user.update_profile(
        full_name="  Trần Văn B ",
        phone="+84987654321",
        email="b@gym.vn",
        gender=0,
    )
    assert result == {
        "username": "HV01",
        "full_name": "Trần Văn B",
        "phone": "0987654321",
        "email": "b@gym.vn",
        "gender": 0,
    }
    assert user.get_full_name() == "Trần Văn B"
    assert user.get_phone() == "0987654321"
    assert user.get_gender() == 0

    # Atomic failure: bad gender does not mutate name/phone
    with pytest.raises(ValidationException):
        user.update_profile(full_name="New Name", phone="0911111111", gender=5)
    assert user.get_full_name() == "Trần Văn B"
    assert user.get_phone() == "0987654321"


def test_member_validate_registration_and_create_new():
    clean_name, clean_phone, clean_email, clean_user = (
        Member.validate_registration_fields(
            full_name="  Lê Văn C ",
            phone="0912 345 678",
            email="c@gym.vn",
            username="HV_C01",
            password="secret123",
        )
    )
    assert (clean_name, clean_phone, clean_email, clean_user) == (
        "Lê Văn C",
        "0912345678",
        "c@gym.vn",
        "HV_C01",
    )

    with pytest.raises(ValidationException) as exc:
        Member.validate_registration_fields("Lê C", "0912345678", username="TOO_LONG_USERNAME")
    assert exc.value.field_name == "username"

    with pytest.raises(ValidationException) as exc:
        Member.validate_registration_fields("Lê C", "0912345678", username="HV@1")
    assert exc.value.field_name == "username"

    with pytest.raises(ValidationException) as exc:
        Member.validate_registration_fields("Lê C", "0912345678", password="123")
    assert exc.value.field_name == "password"

    member = Member.create_new(
        full_name="Lê Văn C",
        phone="0912345678",
        gender=1,
        created_at=date(2026, 11, 1),
    )
    assert member.get_role_id() == RoleID.MEMBER.value
    assert member.get_username().startswith("HV")
    assert member.get_email() == "0912345678@gym.vn"
    assert member.get_password_hash() == "member123"
    assert member.get_status() == UserStatus.ACTIVE.value


# ---------------------------------------------------------------------------
# Entity Methods: PackagePlan, MemberSubscription, Invoice, CheckInLog, Notification
# ---------------------------------------------------------------------------

def test_package_plan_and_subscription_domain_methods():
    today = date(2026, 11, 29)
    basic = _plan_basic()
    vip = _plan_vip()

    assert basic.calculate_end_date(today) == today + timedelta(days=30)

    sub = MemberSubscription.create_for_plan(
        username="HV01",
        plan=basic,
        start_date=today - timedelta(days=15),
        created_at=today - timedelta(days=15),
    )
    assert sub.get_end_date() == today + timedelta(days=15)
    assert sub.get_remaining_check_in_sessions() == 15
    assert sub.get_remaining_pt_sessions() == 0
    assert sub.get_qr_code().startswith("GYM-QR-HV01-")

    # Renew quote & apply
    renew_quote = basic.calculate_renew_quote(sub, months=2, ref_today=today)
    assert renew_quote["mode"] == "RENEW"
    assert renew_quote["amount"] == 1200000
    assert renew_quote["new_end_date"] == today + timedelta(days=75)
    assert renew_quote["remaining_check_in_sessions"] == 45

    # Upgrade quote & apply
    upgrade_quote = basic.calculate_upgrade_quote(
        sub, target_plan=vip, requested_plan_id="PLAN_VIP", ref_today=today
    )
    assert upgrade_quote["mode"] == "UPGRADE"
    assert upgrade_quote["unused_value"] == 300000
    assert upgrade_quote["amount"] == 1200000
    assert upgrade_quote["remaining_check_in_sessions"] is None
    assert upgrade_quote["remaining_pt_sessions"] == 6

    sub.apply_renew_or_upgrade(upgrade_quote)
    assert sub.get_plan_id() == "PLAN_VIP"
    assert sub.get_remaining_pt_sessions() == 6
    assert sub.get_status() == SubscriptionStatus.ACTIVE.value

    # Inactive plan errors
    with pytest.raises(ValidationException):
        _plan_basic(is_active=0).calculate_renew_quote(sub, months=1, ref_today=today)
    with pytest.raises(PackageNotFoundException):
        basic.calculate_upgrade_quote(sub, target_plan=None, requested_plan_id="MISSING")


def test_subscription_freeze_cancel_and_denial_classification():
    today = date(2026, 11, 29)
    sub = MemberSubscription.create_for_plan(
        username="HV01",
        plan=_plan_basic(),
        start_date=today,
        created_at=today,
    )

    with pytest.raises(ValidationException):
        sub.apply_freeze(today - timedelta(days=1), today + timedelta(days=3), "Đi công tác", today=today)
    with pytest.raises(ValidationException):
        sub.apply_freeze(today, today + timedelta(days=3), "ab", today=today)

    freeze_res = sub.apply_freeze(
        freeze_start_date=today,
        freeze_end_date=today + timedelta(days=5),
        reason="  Đi công tác  ",
        today=today,
    )
    assert freeze_res["status"] == SubscriptionStatus.FROZEN.value
    assert freeze_res["days_frozen"] == 5
    assert sub.get_end_date() == today + timedelta(days=35)
    assert sub.classify_denial_code("frozen") == "FROZEN"

    with pytest.raises(ValidationException):
        sub.ensure_renewable_or_upgradable()

    with pytest.raises(ValidationException):
        sub.cancel("ngắn")

    clean_reason = sub.cancel("  Chuyển nơi sinh sống dài hạn  ")
    assert clean_reason == "Chuyển nơi sinh sống dài hạn"
    assert sub.get_status() == SubscriptionStatus.CANCELLED.value
    assert sub.classify_denial_code("cancelled") == "CANCELLED"


def test_invoice_checkin_log_and_notification_factories():
    code = Invoice.generate_code()
    assert code.startswith("HD-")
    assert Invoice.normalize_payment_method(" cash ") == PaymentMethod.CASH.value
    assert Invoice.validate_invoice_code("  HD-001 ") == "HD-001"
    assert Invoice.validate_invoice_code(None) is None

    with pytest.raises(ValidationException):
        Invoice.normalize_payment_method("POS_CARD")
    with pytest.raises(ValidationException):
        Invoice.validate_invoice_code("   ")

    inv = Invoice.create_paid(
        username="HV01",
        subscription_id="SUB01",
        amount=450000,
        payment_method="vietqr",
        transaction_type=TransactionType.NEW_REGISTRATION.value,
        created_by_admin_id="admin",
    )
    assert inv.get_status() == InvoiceStatus.PAID.value
    assert inv.get_payment_method() == PaymentMethod.VIETQR.value

    ok_log = CheckInLog.create_success("HV01", "SUB01", verified_by_admin_id="admin")
    assert ok_log.is_success() is True
    assert ok_log.get_status() == CheckInStatus.SUCCESS.value

    denied_log = CheckInLog.create_denied("HV01", DenialReason.EXPIRED.value, "SUB01")
    assert denied_log.is_success() is False
    assert denied_log.get_denial_reason() == DenialReason.EXPIRED.value

    assert Notification.format_date_vn(date(2026, 11, 29)) == "29/11/2026"
    assert Notification.format_date_vn(None) == "—"
    n1 = Notification.welcome("HV01", "VIP", "QR-1")
    n2 = Notification.auto_unfrozen("HV01", date(2026, 12, 5), date(2027, 1, 5))
    n3 = Notification.freeze_scheduled("HV01", "SUB01", date(2026, 12, 1), date(2026, 12, 6), date(2027, 1, 6), "Du lịch")
    n4 = Notification.cancelled("HV01", "SUB01", "Không còn nhu cầu")
    n5 = Notification.renewed_or_upgraded("HV01", "UPGRADE", "VIP", date(2027, 3, 1), "HD-123")
    assert "Chào mừng" in n1.get_title()
    assert "tự động mở lại" in n2.get_title()
    assert "bảo lưu" in n3.get_title()
    assert "bị hủy" in n4.get_title()
    assert "Nâng cấp" in n5.get_title()


# ---------------------------------------------------------------------------
# Admin & PT Actor Domain Methods
# ---------------------------------------------------------------------------

def test_admin_actor_orchestrates_domain_workflows():
    today = date(2026, 11, 29)
    admin = Admin(username="admin01")
    basic = _plan_basic()
    vip = _plan_vip()

    bundle = admin.build_registration_bundle(
        full_name="Nguyễn Văn D",
        phone="0912345678",
        plan=basic,
        payment_method=PaymentMethod.CASH.value,
        today=today,
    )
    user = bundle["user"]
    sub = bundle["subscription"]
    assert isinstance(user, Member)
    assert bundle["invoice"].get_created_by_admin_id() == "admin01"
    assert bundle["end_date"] == today + timedelta(days=30)

    quote = admin.calculate_renew_or_upgrade_quote(
        subscription=sub,
        member_user=user,
        current_plan=basic,
        mode="UPGRADE",
        target_plan=vip,
        requested_plan_id="PLAN_VIP",
        today=today,
    )
    assert quote["amount"] == 900000  # 1,500,000 - 600,000 full 30 days left

    freeze_res = admin.freeze_member_subscription(
        sub, today + timedelta(days=1), today + timedelta(days=4), "Nghỉ phép", today=today
    )
    assert freeze_res["success"] is True
    assert "bảo lưu" in freeze_res["notification"].get_title()

    cancel_res = admin.cancel_member_subscription(sub, "Hội viên chuyển công tác")
    assert cancel_res["status"] == SubscriptionStatus.CANCELLED.value
    assert "bị hủy" in cancel_res["notification"].get_title()

    # Check-in verification: eligible vs denied
    active_sub = MemberSubscription.create_for_plan("HV99", basic, start_date=today, created_at=today)
    active_user = Member(username="HV99", status=UserStatus.ACTIVE.value)
    ok_check = admin.verify_member_checkin(active_sub, active_user, basic, target_date=today)
    assert ok_check["eligible"] is True
    assert ok_check["log"].is_success() is True

    locked_user = Member(username="HV99", status=UserStatus.LOCKED.value)
    denied_check = admin.verify_member_checkin(active_sub, locked_user, basic, target_date=today)
    assert denied_check["eligible"] is False
    assert denied_check["denial_code"] == "USER_LOCKED"
    assert denied_check["log"].is_success() is False


def test_pt_actor_domain_helpers():
    today = date(2026, 11, 29)
    pt = PT(username="pt_hung", full_name="Nguyễn Văn Hưng")

    slot = pt.validate_availability_slot(
        available_date=today,
        start_time="08:00",
        end_time=time(9, 0),
        existing_slots=[],
        today=today,
    )
    assert slot == {
        "pt_id": "pt_hung",
        "date": today,
        "time": "08:00 - 09:00",
        "status": "OPEN",
        "member": "",
    }

    with pytest.raises(ValidationException):
        pt.validate_availability_slot(today - timedelta(days=1), "08:00", "09:00", today=today)
    with pytest.raises(ValidationException):
        pt.validate_availability_slot(today, "09:00", "09:30", today=today)
    with pytest.raises(ValidationException):
        pt.validate_availability_slot(today, "08:00", "09:00", existing_slots=[slot], today=today)

    metrics = PT.validate_inbody_metrics(72.5, 16.5, 35.2, height_cm=175.0)
    assert metrics["bmi"] == 23.7
    with pytest.raises(ValidationException):
        PT.validate_inbody_metrics(20.0, 16.5, 35.2)

    session = {"member": "Nguyễn Văn A", "status": "UPCOMING"}
    PT.complete_training_session(session)
    assert session["status"] == "Đã hoàn thành"
    with pytest.raises(ValidationException):
        PT.complete_training_session(session)
    with pytest.raises(ValidationException):
        PT.complete_training_session({"member": "", "status": "OPEN"})
