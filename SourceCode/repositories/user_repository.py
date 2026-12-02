"""Repository operations for users and gym members."""

from __future__ import annotations

import hashlib
from typing import List, Optional, Type

from mysql.connector.cursor import MySQLCursor

from constants import RoleID
from models.user import User
from repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    """Read and write user records."""

    table_name = "User"
    id_column = "UserName"

    @property
    def entity_type(self) -> Type[User]:
        return User

    def create_with_cursor(self, cursor: MySQLCursor, user: User) -> None:
        """Insert a user using the caller's transaction."""
        query = (
            "INSERT INTO `User` "
            "(`UserName`, `RoleID`, `FullName`, `Phone`, `Email`, "
            "`PasswordHash`, `Gender`, `Status`, `created_at`) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
        )
        params = (
            user.get_username(),
            user.get_role_id(),
            user.get_full_name(),
            user.get_phone(),
            user.get_email(),
            user.get_password_hash(),
            user.get_gender(),
            user.get_status(),
            user.get_created_at(),
        )
        self.execute_with_cursor(cursor, query, params)

    def find_by_username(self, username: str) -> Optional[User]:
        """Find a user by username."""
        rows = self.execute_query(
            "SELECT * FROM `User` WHERE `UserName` = %s LIMIT 1",
            (username,),
        )
        return User.from_row(rows[0]) if rows else None

    def authenticate(self, username: str, password: str) -> Optional[User]:
        """Xác thực người dùng dựa trên username và password.

        Hỗ trợ so sánh trực tiếp chuỗi mật khẩu (seeded) và chuỗi mã hóa băm SHA-256 hex.
        Trả về thực thể User nếu xác thực thành công, ngược lại trả về None.
        """
        if not username or not password:
            return None
        user = self.find_by_username(username)
        if not user:
            return None
        if hasattr(user, "verify_password") and callable(user.verify_password):
            return user if user.verify_password(password) else None

        password_hash = user.get_password_hash()
        if not password_hash:
            return None
        if password_hash == password:
            return user
        if (
            password_hash.lower()
            == hashlib.sha256(password.encode("utf-8")).hexdigest().lower()
        ):
            return user
        return None

    def find_by_phone(self, phone: str) -> Optional[User]:
        """Find a user by phone number."""
        rows = self.execute_query(
            "SELECT * FROM `User` WHERE `Phone` = %s LIMIT 1",
            (phone,),
        )
        return User.from_row(rows[0]) if rows else None

    def find_by_phone_or_username(self, search_key: str) -> Optional[User]:
        """Find a user by username or phone, preferring the username."""
        rows = self.execute_query(
            "SELECT * FROM `User` "
            "WHERE `UserName` = %s OR `Phone` = %s "
            "ORDER BY (`UserName` = %s) DESC LIMIT 1",
            (search_key, search_key, search_key),
        )
        return User.from_row(rows[0]) if rows else None

    def get_all_members(self, limit: int = 100) -> List[User]:
        """Fetch members ordered by newest account first."""
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit phải là số nguyên dương.")

        rows = self.execute_query(
            "SELECT * FROM `User` WHERE `RoleID` = %s "
            "ORDER BY `created_at` DESC, `UserName` ASC LIMIT %s",
            (RoleID.MEMBER.value, limit),
        )
        return [User.from_row(row) for row in rows]

    def update_profile_with_cursor(
        self,
        cursor: MySQLCursor,
        username: str,
        full_name: str,
        phone: str,
        email: Optional[str],
        gender: Optional[int],
    ) -> bool:
        """Update member profile fields inside the caller's transaction."""
        query = (
            "UPDATE `User` "
            "SET `FullName` = %s, `Phone` = %s, `Email` = %s, `Gender` = %s "
            "WHERE `UserName` = %s"
        )
        affected_rows = self.execute_with_cursor(
            cursor, query, (full_name, phone, email, gender, username)
        )
        return affected_rows >= 0
