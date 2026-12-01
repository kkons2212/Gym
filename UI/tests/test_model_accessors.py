from dataclasses import fields

import pytest

from constants import RoleID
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


@pytest.mark.parametrize(
    "model",
    [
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
    ],
)
def test_domain_models_expose_getters_and_setters_for_all_fields(model):
    for model_field in fields(model):
        getter = getattr(model, f"get_{model_field.name}")
        setter = getattr(model, f"set_{model_field.name}")
        current_value = getter()

        setter(current_value)

        assert getter() == current_value


@pytest.mark.parametrize(
    ("role_id", "model_type"),
    [
        (RoleID.ADMIN.value, Admin),
        (RoleID.MEMBER.value, Member),
        (RoleID.PT.value, PT),
    ],
)
def test_user_from_row_returns_role_specific_subclass(role_id, model_type):
    user = User.from_row({
        "UserName": "account01",
        "RoleID": role_id,
        "FullName": "Account Name",
    })

    assert isinstance(user, model_type)
    assert user.get_username() == "account01"
    assert user.get_role_id() == role_id
    assert user.get_full_name() == "Account Name"


def test_user_getters_and_setters_update_fields():
    user = Member(username="member01")

    user.set_username("member02")
    user.set_status("LOCKED")

    assert user.get_username() == "member02"
    assert user.get_status() == "LOCKED"
