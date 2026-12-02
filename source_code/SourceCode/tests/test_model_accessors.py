from datetime import date, datetime
from decimal import Decimal

import pytest

from constants import (
    CheckInStatus,
    InvoiceStatus,
    PaymentMethod,
    RoleID,
    SubscriptionStatus,
    TransactionType,
    UserStatus,
)
from exceptions import ValidationException
from models import (
    Admin,
    CheckInLog,
    Invoice,
    Member,
    MemberSubscription,
    Notification,
    PackagePlan,
    PT,
    Role,
    User,
)


def _sample_models():
    return [
        Role("ROLE01"),
        User(username="user01"),
        Admin(username="admin01"),
        Member(username="member01"),
        PT(username="pt01"),
        PackagePlan(plan_id="PLAN01", name="Monthly"),
        MemberSubscription(
            subscription_id="SUB01",
            username="member01",
            plan_id="PLAN01",
        ),
        Invoice(
            invoice_id="INV01",
            username="member01",
            subscription_id="SUB01",
        ),
        CheckInLog(check_in_id="CHK01", username="member01"),
        Notification(
            notification_id="NOT01",
            username="member01",
            title="Welcome",
            message="Welcome to the gym",
        ),
    ]


@pytest.mark.parametrize("model", _sample_models())
def test_domain_models_expose_getters_setters_properties_and_private_storage(model):
    model_fields = model.get_model_fields()
    assert model_fields
    assert tuple(model.to_dict().keys()) == model_fields

    # Internal state must be stored strictly in private _<field> attributes
    for key in model.__dict__:
        assert key.startswith("_"), f"Unexpected public attribute in __dict__: {key}"

    for field_name in model_fields:
        assert f"_{field_name}" in model.__dict__
        getter = getattr(model, f"get_{field_name}")
        setter = getattr(model, f"set_{field_name}")
        current_value = getter()

        # Round-trip via explicit get_/set_
        setter(current_value)
        assert getter() == current_value

        # Round-trip via @property / .setter
        setattr(model, field_name, current_value)
        assert getattr(model, field_name) == current_value


@pytest.mark.parametrize(
    ("role_id", "model_type"),
    [
        (RoleID.ADMIN.value, Admin),
        (RoleID.MEMBER.value, Member),
        (RoleID.PT.value, PT),
    ],
)
def test_user_from_row_returns_role_specific_subclass(role_id, model_type):
    user = User.from_row(
        {
            "UserName": "account01",
            "RoleID": role_id,
            "FullName": "Account Name",
        }
    )

    assert isinstance(user, model_type)
    assert user.get_username() == "account01"
    assert user.get_role_id() == role_id
    assert user.get_full_name() == "Account Name"
    assert user.to_dict()["username"] == "account01"
    assert user.to_dict()["role_id"] == role_id


def test_user_getters_and_setters_update_fields():
    user = Member(username="member01")

    user.set_username("member02")
    user.set_status(UserStatus.LOCKED.value)
    user.gender = 0

    assert user.get_username() == "member02"
    assert user.get_status() == UserStatus.LOCKED.value
    assert user.get_gender() == 0

    user.gender = None
    assert user.gender is None


def test_role_validation_and_mutation_atomicity():
    with pytest.raises(ValidationException) as exc:
        Role("   ")
    assert exc.value.field_name == "role_id"

    role = Role("ROLE01", role_name=None)
    assert role.role_name is None

    with pytest.raises(ValidationException):
        role.role_id = ""
    assert role.role_id == "ROLE01"

    with pytest.raises(ValidationException):
        role.set_role_name("  ")
    assert role.role_name is None


def test_user_validation_on_init_property_and_setter():
    with pytest.raises(ValidationException):
        User(username="  ")

    with pytest.raises(ValidationException):
        User(username="u1", gender=2)

    with pytest.raises(ValidationException):
        User(username="u1", gender=True)  # type: ignore[arg-type]

    with pytest.raises(ValidationException):
        User(username="u1", status="BANNED")

    user = User(username="u1", full_name=None, phone=None, email=None, gender=None)
    assert user.full_name is None
    assert user.phone is None
    assert user.gender is None

    # Validate before mutating: invalid assignment preserves prior value
    with pytest.raises(ValidationException):
        user.status = "INVALID"
    assert user.status == UserStatus.ACTIVE.value

    with pytest.raises(ValidationException):
        user.set_phone("   ")
    assert user.phone is None

    with pytest.raises(ValidationException):
        user.set_gender(-1)
    assert user.gender is None


def test_package_plan_validation_and_decimal_support():
    plan = PackagePlan.from_row(
        {
            "PlanId": "PKG01",
            "Name": "Standard 1M",
            "Description": None,
            "DurationDays": 30,
            "Price": Decimal("450000"),
            "MaxCheckInSessions": None,
            "is_PtIncluded": 0,
            "TotalPtSessions": 0,
            "is_Active": 1,
        }
    )
    assert plan.price == 450000.0
    assert plan.is_available() is True

    with pytest.raises(ValidationException):
        PackagePlan(plan_id="P1", name="Test", duration_days=0)

    with pytest.raises(ValidationException):
        PackagePlan(plan_id="P1", name="Test", price=-1)

    with pytest.raises(ValidationException):
        plan.set_max_check_in_sessions(-5)
    assert plan.max_check_in_sessions is None

    with pytest.raises(ValidationException):
        plan.is_active = 2
    assert plan.is_active == 1

    with pytest.raises(ValidationException):
        plan.set_total_pt_sessions(-1)
    assert plan.total_pt_sessions == 0


def test_member_subscription_validation():
    sub = MemberSubscription(
        subscription_id="SUB01",
        username="u1",
        plan_id="P1",
        remaining_check_in_sessions=0,
        end_date=None,
    )
    assert sub.remaining_check_in_sessions == 0
    assert sub.end_date is None

    with pytest.raises(ValidationException):
        sub.remaining_check_in_sessions = -1
    assert sub.remaining_check_in_sessions == 0

    with pytest.raises(ValidationException):
        sub.set_status("UNKNOWN")
    assert sub.status == SubscriptionStatus.ACTIVE.value

    with pytest.raises(ValidationException):
        sub.set_start_date("2026-01-01")  # type: ignore[arg-type]
    assert sub.start_date is None


def test_invoice_zero_pos_and_numeric_validation():
    inv_cash = Invoice(
        invoice_id="I1",
        username="u1",
        subscription_id="S1",
        payment_method=PaymentMethod.CASH.value,
    )
    inv_qr = Invoice(
        invoice_id="I2",
        username="u1",
        subscription_id="S1",
        payment_method=PaymentMethod.VIETQR.value,
    )
    assert inv_cash.payment_method == "CASH"
    assert inv_qr.payment_method == "VIETQR"

    # Zero POS rule enforced at __init__, property, and set_*
    with pytest.raises(ValidationException) as exc:
        Invoice(
            invoice_id="I3",
            username="u1",
            subscription_id="S1",
            payment_method="POS_CARD",
        )
    assert exc.value.field_name == "payment_method"

    with pytest.raises(ValidationException):
        inv_cash.payment_method = "CREDIT_CARD"
    assert inv_cash.payment_method == PaymentMethod.CASH.value

    with pytest.raises(ValidationException):
        inv_cash.set_payment_method("POS")
    assert inv_cash.payment_method == PaymentMethod.CASH.value

    with pytest.raises(ValidationException):
        inv_cash.set_total_amount(-50000)
    assert inv_cash.total_amount == 0.0

    with pytest.raises(ValidationException):
        inv_cash.status = "UNKNOWN"
    assert inv_cash.status == InvoiceStatus.PAID.value

    # DB row with NULL RefundAmount, Decimal amounts, and seed TransactionType
    db_inv = Invoice.from_row(
        {
            "InvoiceId": "INV001",
            "UserName": "nam.nguyen",
            "SubscriptionId": "SUB001",
            "InvoiceCode": "INV-20260115-001",
            "TransactionType": "PACKAGE_REGISTRATION",
            "SubtotalAmount": Decimal("4500000"),
            "TotalAmount": 4500000,
            "PaymentMethod": "VIETQR",
            "Status": "PAID",
            "RefundAmount": None,
            "paid_at": datetime(2026, 1, 15, 10, 0, 0),
        }
    )
    assert db_inv.refund_amount == 0.0
    assert db_inv.total_amount == 4500000.0
    assert db_inv.transaction_type == "PACKAGE_REGISTRATION"


def test_checkin_log_and_notification_validation():
    log = CheckInLog(
        check_in_id="CHK01",
        username="u1",
        subscription_id=None,
        status=CheckInStatus.SUCCESS.value,
    )
    assert log.is_success() is True

    with pytest.raises(ValidationException):
        log.set_status("PENDING")
    assert log.status == CheckInStatus.SUCCESS.value

    with pytest.raises(ValidationException):
        CheckInLog(check_in_id="", username="u1")

    noti = Notification(
        notification_id="N1",
        username="u1",
        title="Hello",
        message="Welcome",
    )
    with pytest.raises(ValidationException):
        noti.set_title("   ")
    assert noti.title == "Hello"

    with pytest.raises(ValidationException):
        noti.message = ""
    assert noti.message == "Welcome"

    with pytest.raises(ValidationException):
        noti.set_is_read(2)
    assert noti.is_read == 0


def test_base_model_from_row_empty_and_equality():
    with pytest.raises(ValueError):
        User.from_row({})

    u1 = Member(username="m1", created_at=date(2026, 1, 1))
    u2 = Member(username="m1", created_at=date(2026, 1, 1))
    u3 = Admin(username="m1", created_at=date(2026, 1, 1))
    assert u1 == u2
    assert u1 != u3
    assert "Member(" in repr(u1)
