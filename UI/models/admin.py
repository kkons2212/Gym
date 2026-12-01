"""Administrator account model."""

from dataclasses import dataclass

from constants import RoleID
from models.user import User


@dataclass
class Admin(User):
    role_id: str = RoleID.ADMIN.value
