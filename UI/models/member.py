"""Gym member account model."""

from dataclasses import dataclass

from constants import RoleID
from models.user import User


@dataclass
class Member(User):
    role_id: str = RoleID.MEMBER.value
