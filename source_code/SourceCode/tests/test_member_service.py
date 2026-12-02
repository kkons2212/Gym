"""Unit tests for split MemberAccountService, SubscriptionLifecycleService, and InvoiceService.

Tests business rules in complete isolation from the physical database (AAA Pattern).
"""

from contextlib import contextmanager
from datetime import date, timedelta
from unittest.mock import MagicMock

import pytest
from constants import (
    InvoiceStatus,
    PaymentMethod,
    RoleID,
    SubscriptionStatus,
    TransactionType,
    UserStatus,
)
from exceptions import (
    DuplicateUserException,
    PackageNotFoundException,
    ValidationException,
)
from models.member_subscription import MemberSubscription
from models.package_plan import PackagePlan
from models.user import User
from repositories.subscription_repository import SubscriptionRepository
from services.invoice_service import InvoiceService
from services.member_account_service import MemberAccountService
from services.subscription_lifecycle_service import (
    SubscriptionLifecycleService,
)


@pytest.fixture
def mock_dependencies():
    """Create mock repositories and db connection for split member services."""
    user_repo = MagicMock()
    plan_repo = MagicMock()
    sub_repo = MagicMock()
    invoice_repo = MagicMock()
    noti_repo = MagicMock()

    mock_db = MagicMock()
    mock_cursor = MagicMock()

    @contextmanager
    def mock_transaction():
        yield mock_cursor

    mock_db.transaction = mock_transaction

    invoice_service = InvoiceService(invoice_repo=invoice_repo)
    account_service = MemberAccountService(
        user_repo=user_repo,
        plan_repo=plan_repo,
        sub_repo=sub_repo,
        invoice_repo=invoice_repo,
        noti_repo=noti_repo,
        invoice_service=invoice_service,
    )
    account_service.db = mock_db

    subscription_service = SubscriptionLifecycleService(
        user_repo=user_repo,
        plan_repo=plan_repo,
        sub_repo=sub_repo,
        invoice_repo=invoice_repo,
        noti_repo=noti_repo,
        invoice_service=invoice_service,
    )
    subscription_service.db = mock_db

    sample_plan = PackagePlan(
        plan_id="PLAN_TEST",
        name="Gói 10 Buổi Test",
        duration_days=30,
        price=500000.0,
        max_check_in_sessions=10,
        is_pt_included=0,
        is_active=1,
    )
    plan_repo.get_by_id.return_value = sample_plan
    user_repo.find_by_phone.return_value = None

    return {
        "account_service": account_service,
        "subscription_service": subscription_service,
        "invoice_service": invoice_service,
        "user_repo": user_repo,
        "plan_repo": plan_repo,
        "sub_repo": sub_repo,
        "invoice_repo": invoice_repo,
        "noti_repo": noti_repo,
        "plan": sample_plan,
        "cursor": mock_cursor,
    }


def test_register_member_success(mock_dependencies):
    # Arrange
    service = mock_dependencies["account_service"]
    user_repo = mock_dependencies["user_repo"]
    sub_repo = mock_dependencies["sub_repo"]
    invoice_repo = mock_dependencies["invoice_repo"]
    noti_repo = mock_dependencies["noti_repo"]

    # Act
    result = service.register_member_with_package(
        full_name="Nguyễn Văn A",
        phone="0912345678",
        plan_id="PLAN_TEST",
        payment_method=PaymentMethod.VIETQR.value,
        email="vana@gmail.com",
    )

    # Assert
    assert result["success"] is True
    assert result["user"].full_name == "Nguyễn Văn A"
    assert result["user"].phone == "0912345678"
    assert result["subscription"].remaining_check_in_sessions == 10
    assert result["subscription"].status == SubscriptionStatus.ACTIVE.value
    assert result["qr_code"].startswith("GYM-QR-")
    assert result["invoice"].invoice_code.startswith("HD-")

    # Verify transaction calls across 4 repositories
    user_repo.create_with_cursor.assert_called_once()
    sub_repo.create_with_cursor.assert_called_once()
    invoice_repo.create_with_cursor.assert_called_once()
    noti_repo.create_with_cursor.assert_called_once()


def test_register_member_empty_name_fails(mock_dependencies):
    # Arrange
    service = mock_dependencies["account_service"]

    # Act & Assert
    with pytest.raises(ValidationException) as exc_info:
        service.register_member_with_package(
            full_name="   ",
            phone="0912345678",
            plan_id="PLAN_TEST",
        )
    assert "Họ và tên" in str(exc_info.value)
    assert exc_info.value.field_name == "full_name"


def test_register_member_invalid_phone_fails(mock_dependencies):
    # Arrange
    service = mock_dependencies["account_service"]

    # Act & Assert
    with pytest.raises(ValidationException) as exc_info:
        service.register_member_with_package(
            full_name="Nguyễn Văn A",
            phone="0912345",  # Under 10 digits
            plan_id="PLAN_TEST",
        )
    assert "Số điện thoại" in str(exc_info.value)
    assert exc_info.value.field_name == "phone"


def test_register_member_invalid_email_fails(mock_dependencies):
    # Arrange
    service = mock_dependencies["account_service"]

    # Act & Assert
    with pytest.raises(ValidationException) as exc_info:
        service.register_member_with_package(
            full_name="Nguyễn Văn A",
            phone="0912345678",
            plan_id="PLAN_TEST",
            email="invalid-email-format",
        )
    assert "email" in str(exc_info.value).lower()
    assert exc_info.value.field_name == "email"


def test_register_member_pos_swipe_disallowed(mock_dependencies):
    # Arrange
    service = mock_dependencies["account_service"]

    # Act & Assert (Zero POS card swipe rule)
    with pytest.raises(ValidationException) as exc_info:
        service.register_member_with_package(
            full_name="Nguyễn Văn A",
            phone="0912345678",
            plan_id="PLAN_TEST",
            payment_method="POS_CARD",
        )
    assert "CASH hoặc VIETQR" in str(exc_info.value)


def test_register_member_duplicate_phone_fails(mock_dependencies):
    # Arrange
    service = mock_dependencies["account_service"]
    user_repo = mock_dependencies["user_repo"]
    user_repo.find_by_phone.return_value = User(
        username="HV123456",
        password_hash="hash",
        full_name="Trùng Tên",
        role_id=RoleID.MEMBER.value,
        phone="0912345678",
    )

    # Act & Assert
    with pytest.raises(DuplicateUserException) as exc_info:
        service.register_member_with_package(
            full_name="Người Mới",
            phone="0912345678",
            plan_id="PLAN_TEST",
        )
    assert "Số điện thoại" in str(exc_info.value)


def test_register_member_package_not_found(mock_dependencies):
    # Arrange
    service = mock_dependencies["account_service"]
    plan_repo = mock_dependencies["plan_repo"]
    plan_repo.get_by_id.return_value = None

    # Act & Assert
    with pytest.raises(PackageNotFoundException):
        service.register_member_with_package(
            full_name="Nguyễn Văn A",
            phone="0912345678",
            plan_id="NON_EXISTENT_PLAN",
        )


def test_register_member_custom_invoice_code_preserved(mock_dependencies):
    # Arrange
    service = mock_dependencies["account_service"]
    custom_code = "HD-VIETQR-ORDER-123456"

    # Act
    result = service.register_member_with_package(
        full_name="Nguyễn Văn B",
        phone="0987654321",
        plan_id="PLAN_TEST",
        invoice_code=custom_code,
    )

    # Assert
    assert result["invoice"].invoice_code == custom_code


def _sample_user(username="HV000001", phone="0912345678"):
    return User(
        username=username,
        password_hash="hashed",
        full_name="Nguyễn Văn A",
        role_id=RoleID.MEMBER.value,
        phone=phone,
        email="vana@gmail.com",
        gender=1,
    )


def _sample_subscription(
    subscription_id="SUB001",
    username="HV000001",
    status=SubscriptionStatus.ACTIVE.value,
    end_date=None,
    freeze_start_date=None,
    freeze_end_date=None,
):
    return MemberSubscription(
        subscription_id=subscription_id,
        username=username,
        plan_id="PLAN_TEST",
        start_date=date(2026, 11, 1),
        end_date=end_date or date(2026, 12, 1),
        remaining_check_in_sessions=10,
        remaining_pt_sessions=2,
        freeze_start_date=freeze_start_date,
        freeze_end_date=freeze_end_date,
        status=status,
    )


def test_update_member_profile_success(mock_dependencies):
    service = mock_dependencies["account_service"]
    user_repo = mock_dependencies["user_repo"]
    cursor = mock_dependencies["cursor"]
    user_repo.find_by_username.return_value = _sample_user()
    user_repo.find_by_phone.return_value = None

    result = service.update_member_profile(
        username="HV000001",
        full_name="Nguyễn Văn A Mới",
        phone="+84 912-345-679",
        email="new@example.com",
        gender=0,
    )

    assert result == {
        "success": True,
        "username": "HV000001",
        "full_name": "Nguyễn Văn A Mới",
        "phone": "0912345679",
        "email": "new@example.com",
        "gender": 0,
    }
    user_repo.update_profile_with_cursor.assert_called_once_with(
        cursor,
        "HV000001",
        "Nguyễn Văn A Mới",
        "0912345679",
        "new@example.com",
        0,
    )


def test_update_member_profile_invalid_phone_fails(mock_dependencies):
    service = mock_dependencies["account_service"]
    user_repo = mock_dependencies["user_repo"]
    user_repo.find_by_username.return_value = _sample_user()

    with pytest.raises(ValidationException) as exc_info:
        service.update_member_profile(
            username="HV000001",
            full_name="Nguyễn Văn A",
            phone="12345",
        )

    assert exc_info.value.field_name == "phone"
    user_repo.update_profile_with_cursor.assert_not_called()


def test_update_member_profile_duplicate_other_phone_fails(mock_dependencies):
    service = mock_dependencies["account_service"]
    user_repo = mock_dependencies["user_repo"]
    user_repo.find_by_username.return_value = _sample_user(
        username="HV000001", phone="0912345678"
    )
    user_repo.find_by_phone.return_value = _sample_user(
        username="HV999999", phone="0988888888"
    )

    with pytest.raises(DuplicateUserException) as exc_info:
        service.update_member_profile(
            username="HV000001",
            full_name="Nguyễn Văn A",
            phone="0988888888",
        )

    assert "Số điện thoại" in str(exc_info.value)
    user_repo.update_profile_with_cursor.assert_not_called()


def test_update_member_profile_same_phone_for_self_succeeds(mock_dependencies):
    service = mock_dependencies["account_service"]
    user_repo = mock_dependencies["user_repo"]
    self_user = _sample_user(username="HV000001", phone="0912345678")
    user_repo.find_by_username.return_value = self_user
    user_repo.find_by_phone.return_value = self_user

    result = service.update_member_profile(
        username="HV000001",
        full_name="Nguyễn Văn A",
        phone="0912345678",
        email="",
        gender=1,
    )

    assert result["success"] is True
    assert result["phone"] == "0912345678"
    assert result["email"] is None
    user_repo.update_profile_with_cursor.assert_called_once()


def test_freeze_subscription_immediate_sets_frozen_and_extends_end(
    mock_dependencies,
):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    noti_repo = mock_dependencies["noti_repo"]
    cursor = mock_dependencies["cursor"]
    today = date(2026, 11, 29)
    sub = _sample_subscription(end_date=date(2026, 12, 10))
    sub_repo.get_by_id.return_value = sub
    sub_repo.freeze_with_cursor.return_value = True

    result = service.freeze_subscription(
        subscription_id="SUB001",
        freeze_start_date=today,
        freeze_end_date=today + timedelta(days=5),
        reason="Đi công tác",
        today=today,
    )

    expected_end = date(2026, 12, 15)
    assert result["success"] is True
    assert result["status"] == SubscriptionStatus.FROZEN.value
    assert result["days_frozen"] == 5
    assert result["new_end_date"] == expected_end
    sub_repo.freeze_with_cursor.assert_called_once_with(
        cursor,
        "SUB001",
        today,
        today + timedelta(days=5),
        expected_end,
        SubscriptionStatus.FROZEN.value,
    )
    noti_repo.create_with_cursor.assert_called_once()
    noti = noti_repo.create_with_cursor.call_args[0][1]
    assert noti.username == "HV000001"
    assert "bảo lưu" in noti.title.lower()


def test_freeze_subscription_future_schedule_stays_active(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    noti_repo = mock_dependencies["noti_repo"]
    cursor = mock_dependencies["cursor"]
    today = date(2026, 11, 29)
    start_dt = today + timedelta(days=3)
    end_dt = start_dt + timedelta(days=7)
    sub = _sample_subscription(end_date=date(2026, 12, 20))
    sub_repo.get_by_id.return_value = sub
    sub_repo.freeze_with_cursor.return_value = True

    result = service.freeze_subscription(
        subscription_id="SUB001",
        freeze_start_date=start_dt,
        freeze_end_date=end_dt,
        reason="Nghỉ phép dài ngày",
        today=today,
    )

    expected_end = date(2026, 12, 27)
    assert result["success"] is True
    assert result["status"] == SubscriptionStatus.ACTIVE.value
    assert result["days_frozen"] == 7
    assert result["new_end_date"] == expected_end
    sub_repo.freeze_with_cursor.assert_called_once_with(
        cursor,
        "SUB001",
        start_dt,
        end_dt,
        expected_end,
        SubscriptionStatus.ACTIVE.value,
    )
    noti_repo.create_with_cursor.assert_called_once()


def test_freeze_subscription_double_freeze_rejected(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    today = date(2026, 11, 29)
    sub_repo.get_by_id.return_value = _sample_subscription(
        freeze_start_date=today + timedelta(days=2),
        freeze_end_date=today + timedelta(days=5),
    )

    with pytest.raises(ValidationException) as exc_info:
        service.freeze_subscription(
            subscription_id="SUB001",
            freeze_start_date=today,
            freeze_end_date=today + timedelta(days=3),
            reason="Bảo lưu lần 2",
            today=today,
        )

    assert "lịch bảo lưu" in str(exc_info.value)
    sub_repo.freeze_with_cursor.assert_not_called()


def test_freeze_subscription_end_not_after_start_rejected(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    today = date(2026, 11, 29)
    sub_repo.get_by_id.return_value = _sample_subscription()

    with pytest.raises(ValidationException) as exc_info:
        service.freeze_subscription(
            subscription_id="SUB001",
            freeze_start_date=today,
            freeze_end_date=today,
            reason="Lý do hợp lệ",
            today=today,
        )

    assert exc_info.value.field_name == "freeze_end_date"
    sub_repo.freeze_with_cursor.assert_not_called()


def test_freeze_subscription_past_start_rejected(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    today = date(2026, 11, 29)
    sub_repo.get_by_id.return_value = _sample_subscription()

    with pytest.raises(ValidationException) as exc_info:
        service.freeze_subscription(
            subscription_id="SUB001",
            freeze_start_date=today - timedelta(days=1),
            freeze_end_date=today + timedelta(days=3),
            reason="Lý do hợp lệ",
            today=today,
        )

    assert exc_info.value.field_name == "freeze_start_date"
    sub_repo.freeze_with_cursor.assert_not_called()


def test_freeze_subscription_short_reason_rejected(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    today = date(2026, 11, 29)
    sub_repo.get_by_id.return_value = _sample_subscription()

    with pytest.raises(ValidationException) as exc_info:
        service.freeze_subscription(
            subscription_id="SUB001",
            freeze_start_date=today,
            freeze_end_date=today + timedelta(days=3),
            reason="ab",
            today=today,
        )

    assert exc_info.value.field_name == "reason"
    sub_repo.freeze_with_cursor.assert_not_called()


def test_sync_due_freezes_creates_notifications(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    noti_repo = mock_dependencies["noti_repo"]
    target = date(2026, 11, 29)
    sub_repo.sync_scheduled_freezes.return_value = [
        {
            "subscription_id": "SUB001",
            "username": "HV000001",
            "freeze_end_date": target,
            "end_date": date(2026, 12, 15),
        },
        {
            "subscription_id": "SUB002",
            "username": "HV000002",
            "freeze_end_date": target,
            "end_date": date(2026, 12, 20),
        },
    ]

    count = service.sync_due_freezes(as_of_date=target)

    assert count == 2
    sub_repo.sync_scheduled_freezes.assert_called_once_with(target)
    assert noti_repo.create_with_cursor.call_count == 2
    first_noti = noti_repo.create_with_cursor.call_args_list[0][0][1]
    assert first_noti.title == "Gói tập đã tự động mở lại"
    assert "29/11/2026" in first_noti.message
    assert "15/12/2026" in first_noti.message


def test_cancel_subscription_active_success(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    noti_repo = mock_dependencies["noti_repo"]
    cursor = mock_dependencies["cursor"]
    sub_repo.get_by_id.return_value = _sample_subscription(
        status=SubscriptionStatus.ACTIVE.value
    )
    sub_repo.cancel_with_cursor.return_value = True

    result = service.cancel_subscription(
        subscription_id="SUB001",
        reason="Khách hàng chuyển nơi sinh sống",
    )

    assert result == {
        "success": True,
        "subscription_id": "SUB001",
        "status": SubscriptionStatus.CANCELLED.value,
    }
    sub_repo.cancel_with_cursor.assert_called_once_with(cursor, "SUB001")
    noti_repo.create_with_cursor.assert_called_once()


def test_cancel_subscription_frozen_success(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    noti_repo = mock_dependencies["noti_repo"]
    cursor = mock_dependencies["cursor"]
    sub_repo.get_by_id.return_value = _sample_subscription(
        status=SubscriptionStatus.FROZEN.value
    )
    sub_repo.cancel_with_cursor.return_value = True

    result = service.cancel_subscription(
        subscription_id="SUB001",
        reason="Khách hàng yêu cầu dừng hẳn gói tập",
    )

    assert result["status"] == SubscriptionStatus.CANCELLED.value
    sub_repo.cancel_with_cursor.assert_called_once_with(cursor, "SUB001")
    noti_repo.create_with_cursor.assert_called_once()


def test_cancel_subscription_repo_zeroes_sessions():
    repo = SubscriptionRepository()
    mock_cursor = MagicMock()
    mock_cursor.rowcount = 1

    ok = repo.cancel_with_cursor(mock_cursor, "SUB001")

    assert ok is True
    sql, params = mock_cursor.execute.call_args[0]
    assert "`RemainingCheckInSessions` = 0" in sql
    assert "`RemainingPtSessions` = 0" in sql
    assert "`FreezeStartDate` = NULL" in sql
    assert "`FreezeEndDate` = NULL" in sql
    assert params[0] == SubscriptionStatus.CANCELLED.value
    assert params[1] == "SUB001"


def test_cancel_subscription_short_reason_rejected(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    sub_repo.get_by_id.return_value = _sample_subscription()

    with pytest.raises(ValidationException) as exc_info:
        service.cancel_subscription(
            subscription_id="SUB001",
            reason="Ngắn quá",
        )

    assert exc_info.value.field_name == "reason"
    sub_repo.cancel_with_cursor.assert_not_called()


def test_cancel_subscription_already_cancelled_rejected(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    sub_repo = mock_dependencies["sub_repo"]
    sub_repo.get_by_id.return_value = _sample_subscription(
        status=SubscriptionStatus.CANCELLED.value
    )

    with pytest.raises(ValidationException) as exc_info:
        service.cancel_subscription(
            subscription_id="SUB001",
            reason="Lý do đủ dài hơn mười ký tự",
        )

    assert exc_info.value.field_name == "subscription_id"
    sub_repo.cancel_with_cursor.assert_not_called()


def test_renew_active_subscription_extends_from_end_date(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    user_repo = mock_dependencies["user_repo"]
    sub_repo = mock_dependencies["sub_repo"]
    invoice_repo = mock_dependencies["invoice_repo"]
    noti_repo = mock_dependencies["noti_repo"]
    cursor = mock_dependencies["cursor"]

    today = date(2026, 11, 29)
    current_end = date(2026, 12, 10)
    user_repo.find_by_username.return_value = _sample_user()
    sub_repo.get_by_id.return_value = _sample_subscription(
        status=SubscriptionStatus.ACTIVE.value,
        end_date=current_end,
    )
    sub_repo.renew_or_upgrade_with_cursor.return_value = True

    quote = service.calculate_renew_or_upgrade_quote(
        subscription_id="SUB001",
        mode="RENEW",
        months=2,
        today=today,
    )
    assert quote["amount"] == 1000000
    assert quote["new_end_date"] == current_end + timedelta(days=60)
    assert quote["transaction_type"] == TransactionType.RENEWAL.value

    result = service.renew_or_upgrade_subscription(
        subscription_id="SUB001",
        mode="RENEW",
        payment_method=PaymentMethod.CASH.value,
        months=2,
        today=today,
    )

    assert result["success"] is True
    assert result["new_end_date"] == current_end + timedelta(days=60)
    assert result["invoice"].transaction_type == TransactionType.RENEWAL.value
    assert result["invoice"].total_amount == 1000000.0
    sub_repo.renew_or_upgrade_with_cursor.assert_called_once_with(
        cursor,
        "SUB001",
        "PLAN_TEST",
        date(2026, 11, 1),
        current_end + timedelta(days=60),
        30,
        2,
        SubscriptionStatus.ACTIVE.value,
    )
    invoice_repo.create_with_cursor.assert_called_once()
    noti_repo.create_with_cursor.assert_called_once()
    assert "Gia hạn" in result["notification"].title


def test_renew_expired_subscription_extends_from_today_and_reactivates(
    mock_dependencies,
):
    service = mock_dependencies["subscription_service"]
    user_repo = mock_dependencies["user_repo"]
    sub_repo = mock_dependencies["sub_repo"]
    cursor = mock_dependencies["cursor"]

    today = date(2026, 11, 29)
    user_repo.find_by_username.return_value = _sample_user()
    sub_repo.get_by_id.return_value = _sample_subscription(
        status=SubscriptionStatus.EXPIRED.value,
        end_date=date(2026, 11, 15),
    )
    sub_repo.renew_or_upgrade_with_cursor.return_value = True

    result = service.renew_or_upgrade_subscription(
        subscription_id="SUB001",
        mode="RENEW",
        payment_method=PaymentMethod.VIETQR.value,
        months=1,
        today=today,
    )

    expected_end = today + timedelta(days=30)
    assert result["new_end_date"] == expected_end
    sub_repo.renew_or_upgrade_with_cursor.assert_called_once_with(
        cursor,
        "SUB001",
        "PLAN_TEST",
        date(2026, 11, 1),
        expected_end,
        20,
        2,
        SubscriptionStatus.ACTIVE.value,
    )


def test_upgrade_subscription_deducts_prorated_unused_value(
    mock_dependencies,
):
    service = mock_dependencies["subscription_service"]
    user_repo = mock_dependencies["user_repo"]
    plan_repo = mock_dependencies["plan_repo"]
    sub_repo = mock_dependencies["sub_repo"]
    invoice_repo = mock_dependencies["invoice_repo"]
    noti_repo = mock_dependencies["noti_repo"]
    cursor = mock_dependencies["cursor"]

    today = date(2026, 11, 29)
    current_plan = PackagePlan(
        plan_id="PLAN_BASIC",
        name="Gói Cơ Bản",
        duration_days=30,
        price=600000.0,
        max_check_in_sessions=15,
        is_pt_included=0,
        is_active=1,
    )
    vip_plan = PackagePlan(
        plan_id="PLAN_VIP",
        name="Gói VIP",
        duration_days=90,
        price=1500000.0,
        max_check_in_sessions=None,
        is_pt_included=1,
        total_pt_sessions=6,
        is_active=1,
    )

    def _get_plan(pid):
        if pid == "PLAN_BASIC":
            return current_plan
        if pid == "PLAN_VIP":
            return vip_plan
        return None

    plan_repo.get_by_id.side_effect = _get_plan
    user_repo.find_by_username.return_value = _sample_user()
    sub = _sample_subscription(
        status=SubscriptionStatus.ACTIVE.value,
        end_date=today + timedelta(days=15),
    )
    sub.plan_id = "PLAN_BASIC"
    sub_repo.get_by_id.return_value = sub
    sub_repo.renew_or_upgrade_with_cursor.return_value = True

    quote = service.calculate_renew_or_upgrade_quote(
        subscription_id="SUB001",
        mode="UPGRADE",
        new_plan_id="PLAN_VIP",
        today=today,
    )
    assert quote["unused_value"] == 300000
    assert quote["amount"] == 1200000
    assert quote["transaction_type"] == TransactionType.UPGRADE.value

    result = service.renew_or_upgrade_subscription(
        subscription_id="SUB001",
        mode="UPGRADE",
        payment_method=PaymentMethod.CASH.value,
        new_plan_id="PLAN_VIP",
        today=today,
    )

    assert result["amount"] == 1200000
    assert result["invoice"].transaction_type == TransactionType.UPGRADE.value
    assert result["invoice"].total_amount == 1200000.0
    assert "Nâng cấp" in result["notification"].title
    sub_repo.renew_or_upgrade_with_cursor.assert_called_once_with(
        cursor,
        "SUB001",
        "PLAN_VIP",
        today,
        today + timedelta(days=90),
        None,
        6,
        SubscriptionStatus.ACTIVE.value,
    )
    invoice_repo.create_with_cursor.assert_called_once()
    noti_repo.create_with_cursor.assert_called_once()


def test_renew_upgrade_rejects_frozen_cancelled_and_locked_user(
    mock_dependencies,
):
    service = mock_dependencies["subscription_service"]
    user_repo = mock_dependencies["user_repo"]
    sub_repo = mock_dependencies["sub_repo"]

    # Frozen subscription
    user_repo.find_by_username.return_value = _sample_user()
    sub_repo.get_by_id.return_value = _sample_subscription(
        status=SubscriptionStatus.FROZEN.value
    )
    with pytest.raises(ValidationException, match="bảo lưu"):
        service.calculate_renew_or_upgrade_quote("SUB001", "RENEW", months=1)

    # Cancelled subscription
    sub_repo.get_by_id.return_value = _sample_subscription(
        status=SubscriptionStatus.CANCELLED.value
    )
    with pytest.raises(ValidationException, match="hủy"):
        service.calculate_renew_or_upgrade_quote("SUB001", "RENEW", months=1)

    # Locked user
    locked = _sample_user()
    locked.status = UserStatus.LOCKED.value
    user_repo.find_by_username.return_value = locked
    sub_repo.get_by_id.return_value = _sample_subscription(
        status=SubscriptionStatus.ACTIVE.value
    )
    with pytest.raises(ValidationException, match="khóa"):
        service.calculate_renew_or_upgrade_quote("SUB001", "RENEW", months=1)


def test_renew_rejects_inactive_plan_and_over_3_years_limit(
    mock_dependencies,
):
    service = mock_dependencies["subscription_service"]
    user_repo = mock_dependencies["user_repo"]
    plan_repo = mock_dependencies["plan_repo"]
    sub_repo = mock_dependencies["sub_repo"]

    today = date(2026, 11, 29)
    user_repo.find_by_username.return_value = _sample_user()
    sub_repo.get_by_id.return_value = _sample_subscription(
        status=SubscriptionStatus.ACTIVE.value,
        end_date=today + timedelta(days=900),
    )

    # Inactive plan on renew
    inactive_plan = PackagePlan(
        plan_id="PLAN_TEST",
        name="Gói Cũ",
        duration_days=30,
        price=500000.0,
        is_active=0,
    )
    plan_repo.get_by_id.return_value = inactive_plan
    with pytest.raises(ValidationException, match="ngừng kinh doanh"):
        service.calculate_renew_or_upgrade_quote(
            "SUB001", "RENEW", months=1, today=today
        )

    # Active plan but exceeds 3-year max expiry limit
    plan_repo.get_by_id.return_value = mock_dependencies["plan"]
    with pytest.raises(ValidationException, match="3 năm"):
        service.calculate_renew_or_upgrade_quote(
            "SUB001", "RENEW", months=12, today=today
        )


def test_upgrade_rejects_same_or_cheaper_plan(mock_dependencies):
    service = mock_dependencies["subscription_service"]
    user_repo = mock_dependencies["user_repo"]
    plan_repo = mock_dependencies["plan_repo"]
    sub_repo = mock_dependencies["sub_repo"]

    current_plan = mock_dependencies["plan"]  # price=500000
    cheaper_plan = PackagePlan(
        plan_id="PLAN_CHEAP",
        name="Gói Rẻ",
        duration_days=15,
        price=300000.0,
        is_active=1,
    )
    plan_repo.get_by_id.side_effect = (
        lambda pid: current_plan if pid == "PLAN_TEST" else cheaper_plan
    )
    user_repo.find_by_username.return_value = _sample_user()
    sub_repo.get_by_id.return_value = _sample_subscription()

    with pytest.raises(ValidationException, match="giá cao hơn"):
        service.calculate_renew_or_upgrade_quote(
            "SUB001", "UPGRADE", new_plan_id="PLAN_TEST"
        )

    with pytest.raises(ValidationException, match="giá cao hơn"):
        service.calculate_renew_or_upgrade_quote(
            "SUB001", "UPGRADE", new_plan_id="PLAN_CHEAP"
        )


def test_register_member_with_custom_and_past_start_date(mock_dependencies):
    service = mock_dependencies["account_service"]
    user_repo = mock_dependencies["user_repo"]
    plan_repo = mock_dependencies["plan_repo"]
    sub_repo = mock_dependencies["sub_repo"]
    invoice_repo = mock_dependencies["invoice_repo"]

    user_repo.find_by_phone.return_value = None
    user_repo.find_by_username.return_value = None
    plan_repo.get_by_id.return_value = mock_dependencies["plan"]

    custom_start = date.today() + timedelta(days=5)
    result = service.register_member_with_package(
        full_name="Nguyễn Văn B",
        phone="0912345679",
        plan_id="PLAN_TEST",
        payment_method=PaymentMethod.CASH.value,
        start_date=custom_start,
    )

    assert result["start_date"] == custom_start
    assert result["end_date"] == custom_start + timedelta(days=30)
    created_sub = sub_repo.create_with_cursor.call_args[0][1]
    assert created_sub.start_date == custom_start
    assert created_sub.end_date == custom_start + timedelta(days=30)
    assert invoice_repo.create_with_cursor.called

    past_start = date.today() - timedelta(days=1)
    with pytest.raises(ValidationException, match="trước ngày hiện tại"):
        service.validate_registration(
            full_name="Nguyễn Văn B",
            phone="0912345679",
            plan_id="PLAN_TEST",
            payment_method=PaymentMethod.CASH.value,
            start_date=past_start,
        )
    with pytest.raises(ValidationException, match="trước ngày hiện tại"):
        service.register_member_with_package(
            full_name="Nguyễn Văn B",
            phone="0912345679",
            plan_id="PLAN_TEST",
            payment_method=PaymentMethod.CASH.value,
            start_date=past_start,
        )


def test_invoice_service_code_build_and_persist(mock_dependencies):
    invoice_service = mock_dependencies["invoice_service"]
    invoice_repo = mock_dependencies["invoice_repo"]
    cursor = mock_dependencies["cursor"]

    code = invoice_service.generate_invoice_code()
    assert code.startswith("HD-")

    invoice = invoice_service.build_paid_invoice(
        username="HV000001",
        subscription_id="SUB001",
        amount=750000.0,
        payment_method=PaymentMethod.VIETQR.value,
        transaction_type=TransactionType.NEW_REGISTRATION.value,
        created_by_admin_id="admin",
        invoice_code="HD-CUSTOM-001",
    )
    assert invoice.get_status() == InvoiceStatus.PAID.value
    assert invoice.get_invoice_code() == "HD-CUSTOM-001"
    assert invoice.get_total_amount() == 750000.0

    invoice_service.create_with_cursor(cursor, invoice)
    invoice_repo.create_with_cursor.assert_called_once_with(cursor, invoice)
