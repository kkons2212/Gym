"""MVP Presenter for PosBillingPage (members, package catalog, checkout prep)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from models.package_plan import PackagePlan
from repositories.package_plan_repository import PackagePlanRepository


class PosBillingPresenter:
    """Coordinate POS package loading, filtering, member list, and plan summary."""

    def __init__(
        self,
        view: Any = None,
        package_repo: Optional[PackagePlanRepository] = None,
        user_repo: Any = None,
    ) -> None:
        self.view = view
        self.package_repo = package_repo or PackagePlanRepository()
        self.user_repo = user_repo
        self.plans: List[PackagePlan] = []
        self.selected_plan: Optional[PackagePlan] = None

    def load_members(self) -> List[Dict[str, Any]]:
        """Load registered members safely for the POS member selector."""
        try:
            repo = self.user_repo
            if repo is None:
                from repositories.user_repository import UserRepository

                repo = UserRepository()
            members = repo.get_all_members()
            return [
                {
                    "display": f"{m.full_name} • {m.phone or m.username}",
                    "username": m.username,
                }
                for m in members
            ]
        except Exception:
            return []

    def load_packages(self) -> List[PackagePlan]:
        """Fetch active package plans from PackagePlanRepository."""
        self.plans = self.package_repo.get_active_plans()
        return self.plans

    def filter_packages(
        self, query: str, plans: Optional[List[PackagePlan]] = None
    ) -> List[PackagePlan]:
        """Filter packages by case-insensitive name or description match."""
        source = self.plans if plans is None else plans
        clean_query = query.strip().casefold()
        return [
            plan
            for plan in source
            if clean_query in plan.name.casefold()
            or clean_query in (plan.description or "").casefold()
        ]

    def build_plan_summary(self, plan: PackagePlan) -> Dict[str, str]:
        """Build formatted summary fields for the POS invoice breakdown panel."""
        self.selected_plan = plan
        session_limit = (
            f"{plan.max_check_in_sessions} buổi"
            if plan.max_check_in_sessions
            else "Không giới hạn"
        )
        pt_limit = (
            f"{plan.total_pt_sessions} buổi"
            if plan.total_pt_sessions
            else "Không kèm PT"
        )
        price_text = f"{plan.price:,.0f} đ"
        return {
            "name": plan.name,
            "description": plan.description or "Gói tập niêm yết",
            "duration_text": f"{plan.duration_days} ngày",
            "gym_sessions_text": session_limit,
            "pt_sessions_text": pt_limit,
            "subtotal_text": price_text,
            "total_text": price_text,
        }

    @staticmethod
    def build_package_card_data(plan: PackagePlan) -> Dict[str, Any]:
        """Build display metadata for a package catalog card."""
        session_limit = (
            f"{plan.max_check_in_sessions} buổi Gym"
            if plan.max_check_in_sessions
            else "Gym không giới hạn"
        )
        pt_sessions = getattr(plan, "total_pt_sessions", None)
        return {
            "plan_id": plan.plan_id,
            "name": plan.name,
            "price_text": f"{plan.price:,.0f} đ",
            "description": plan.description or "Gói tập niêm yết phòng gym",
            "duration_chip": f"⏱ {plan.duration_days} ngày",
            "session_chip": f"⚡ {session_limit}",
            "pt_chip": f"🏋️ {pt_sessions} buổi PT" if pt_sessions else None,
        }
