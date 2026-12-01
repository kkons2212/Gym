"""Personal trainer account model."""

from dataclasses import dataclass

from constants import RoleID
from models.user import User


@dataclass
class PT(User):
    role_id: str = RoleID.PT.value
