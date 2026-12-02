"""Check-In Service for Member Access Control (UC03.1 & UC03.2).

Validates membership status, verifies expiration dates, deducts session quotas,
and logs entry audits in compliance with physical database rules.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Any, Dict, Optional

from constants import (
    CheckInMethod,
    DenialReason,
)
from database.db_connection import db
from exceptions import CheckInDeniedException
from models.admin import Admin
from models.check_in_log import CheckInLog
from models.member_subscription import MemberSubscription
from models.user import User
from repositories.check_in_repository import CheckInRepository
from repositories.package_plan_repository import PackagePlanRepository
from repositories.subscription_repository import SubscriptionRepository
from repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class CheckInService:
    """Service kiểm soát điểm danh ra vào phòng tập cho hội viên."""

    def __init__(
        self,
        sub_repo: Optional[SubscriptionRepository] = None,
        user_repo: Optional[UserRepository] = None,
        check_in_repo: Optional[CheckInRepository] = None,
        plan_repo: Optional[PackagePlanRepository] = None,
    ) -> None:
        self.sub_repo = sub_repo or SubscriptionRepository()
        self.user_repo = user_repo or UserRepository()
        self.check_in_repo = check_in_repo or CheckInRepository()
        self.plan_repo = plan_repo or PackagePlanRepository()
        self.db = db

    def process_checkin(
        self,
        key: str,
        method: str = CheckInMethod.QR_SCAN.value,
        admin_id: Optional[str] = "ADMIN",
        check_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Xử lý quy trình kiểm tra và điểm danh hội viên vào phòng tập.

        Hỗ trợ cả 2 phương thức:
        - UC03.1: Quét mã QR token từ webcam camera.
        - UC03.2: Nhập tay số điện thoại hoặc mã hội viên (Username).

        Args:
            key: Chuỗi mã QR token, hoặc Số điện thoại / Mã hội viên.
            method: QR_SCAN hoặc MANUAL.
            admin_id: Quản trị viên trực quầy xác nhận.
            check_date: Ngày điểm danh (mặc định: ngày hiện tại).

        Returns:
            Dict[str, Any]: Thông tin lượt điểm danh để UI hiển thị.

        Raises:
            CheckInDeniedException: Thẻ không đủ điều kiện điểm danh.
        """
        target_date = check_date or date.today()
        key = key.strip() if key else ""

        if not key:
            raise CheckInDeniedException(
                "Mã QR hoặc thông tin tra cứu không được để trống."
            )

        if hasattr(self.sub_repo, "sync_scheduled_freezes"):
            self.sub_repo.sync_scheduled_freezes(target_date)

        subscription: Optional[MemberSubscription] = None
        user: Optional[User] = None

        # 1. Nhận diện và tra cứu thông tin hội viên & gói tập
        if method == CheckInMethod.QR_SCAN.value:
            subscription = self.sub_repo.find_by_qrcode(key)
            if subscription:
                user = self.user_repo.find_by_username(
                    subscription.get_username()
                )
        else:
            # Tra cứu thủ công qua SĐT hoặc Username
            user = self.user_repo.find_by_phone_or_username(key)
            if user:
                subscription = self.sub_repo.find_active_by_username(
                    user.get_username()
                )
                if (
                    not subscription
                    and hasattr(self.sub_repo, "find_latest_by_username")
                ):
                    candidate = self.sub_repo.find_latest_by_username(
                        user.get_username()
                    )
                    if isinstance(candidate, MemberSubscription):
                        subscription = candidate

        # 2. Xử lý trường hợp không tìm thấy thẻ hoặc hội viên
        if not subscription or not user:
            logger.warning(
                "Từ chối điểm danh: Không tìm thấy thẻ hoặc hội viên "
                "khớp với key='%s' (method=%s)",
                key,
                method,
            )
            raise CheckInDeniedException(
                DenialReason.SUBSCRIPTION_NOT_FOUND.value,
                username=user.get_username() if user else key,
            )

        # 3-4. Đánh giá điều kiện check-in qua Actor Admin & Entity methods
        plan = self.plan_repo.get_by_id(subscription.get_plan_id())
        admin = Admin(username=admin_id or "ADMIN")
        verification = admin.verify_member_checkin(
            subscription=subscription,
            member_user=user,
            plan=plan,
            target_date=target_date,
            admin_id=admin_id,
        )
        plan_name = verification["plan_name"]

        if not verification["eligible"]:
            denial_log = verification["log"]
            with self.db.transaction(dictionary=False) as cursor:
                self.check_in_repo.create_with_cursor(cursor, denial_log)
            raise CheckInDeniedException(
                verification["reason"],
                username=user.get_username(),
                check_in_id=denial_log.get_check_in_id(),
                denial_code=verification["denial_code"],
                member_info=self._build_member_info(
                    user, subscription, plan_name=plan_name
                ),
            )

        # 5. Ghi log thành công cùng transaction với việc giảm lượt.
        success_log = verification["log"]
        remaining_sessions = subscription.get_remaining_check_in_sessions()
        has_limited_sessions = (
            remaining_sessions is not None and remaining_sessions > 0
        )
        decremented = False
        with self.db.transaction(dictionary=False) as cursor:
            if has_limited_sessions:
                decremented = self.sub_repo.decrement_sessions_with_cursor(
                    cursor, subscription.get_subscription_id()
                )
            else:
                decremented = True

            if decremented:
                self.check_in_repo.create_with_cursor(cursor, success_log)

        if not decremented:
            reason = DenialReason.OUT_OF_SESSIONS.value
            denied_check_in_id = self._record_denial_log(
                subscription=subscription,
                user=user,
                reason=reason,
                admin_id=admin_id,
            )
            raise CheckInDeniedException(
                reason,
                username=user.get_username(),
                check_in_id=denied_check_in_id,
                denial_code=subscription.classify_denial_code(reason),
                member_info=self._build_member_info(
                    user, subscription, plan_name=plan_name
                ),
            )

        if has_limited_sessions and remaining_sessions is not None:
            subscription.set_remaining_check_in_sessions(
                remaining_sessions - 1
            )

        logger.info(
            "Điểm danh thành công: user=%s, name=%s, plan=%s, remaining=%s",
            user.get_username(),
            user.get_full_name(),
            plan_name,
            subscription.get_remaining_check_in_sessions(),
        )

        return {
            "success": True,
            "check_in_id": success_log.get_check_in_id(),
            "check_in_at": success_log.get_check_in_at(),
            "username": user.get_username(),
            "full_name": user.get_full_name() or user.get_username(),
            "phone": user.get_phone() or "",
            "plan_name": plan_name,
            "end_date": subscription.get_end_date(),
            "remaining_sessions": (
                subscription.get_remaining_check_in_sessions()
            ),
            "status": subscription.get_status(),
        }

    def _record_denial_log(
        self,
        subscription: MemberSubscription,
        user: User,
        reason: str,
        admin_id: Optional[str] = None,
    ) -> str:
        """Ghi nhận lịch sử từ chối điểm danh vào bảng CheckInLog."""
        denial_log = CheckInLog.create_denied(
            username=user.get_username(),
            reason=reason,
            subscription_id=subscription.get_subscription_id(),
            verified_by_admin_id=admin_id,
        )
        with self.db.transaction(dictionary=False) as cursor:
            self.check_in_repo.create_with_cursor(cursor, denial_log)
        return denial_log.get_check_in_id()

    def _build_member_info(
        self,
        user: User,
        subscription: MemberSubscription,
        plan_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Build member and subscription details for UI preview on denial."""
        resolved_plan_name = plan_name
        if resolved_plan_name is None:
            plan = self.plan_repo.get_by_id(subscription.get_plan_id())
            resolved_plan_name = (
                plan.get_name() if plan else subscription.get_plan_id()
            )
        return {
            "username": user.get_username(),
            "full_name": user.get_full_name() or user.get_username(),
            "plan_name": resolved_plan_name,
            "start_date": subscription.get_start_date(),
            "end_date": subscription.get_end_date(),
            "freeze_start_date": subscription.get_freeze_start_date(),
            "freeze_end_date": subscription.get_freeze_end_date(),
            "status": subscription.get_status(),
        }

    @staticmethod
    def _classify_denial_code(
        subscription: MemberSubscription, reason: str
    ) -> str:
        """Classify a check-in denial into a machine-readable status code."""
        return subscription.classify_denial_code(reason)
