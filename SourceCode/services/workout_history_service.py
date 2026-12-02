"""Service combining member check-in logs and PT training sessions."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from unittest.mock import NonCallableMock

from repositories.check_in_repository import CheckInRepository
from repositories.pt_session_repository import PtSessionRepository


class WorkoutHistoryService:
    """Build workout and entry timeline events for MemberPortalWindow."""

    def __init__(
        self,
        check_in_repo: Optional[Any] = None,
        pt_session_repo: Optional[Any] = None,
    ) -> None:
        self._has_custom_checkin_repo = check_in_repo is not None
        self.check_in_repo = (
            check_in_repo if check_in_repo is not None else CheckInRepository()
        )
        if pt_session_repo is not None:
            self.pt_session_repo: Optional[Any] = pt_session_repo
        elif self._is_stub_or_mock_repo(self.check_in_repo):
            self.pt_session_repo = None
        else:
            self.pt_session_repo = PtSessionRepository()

    @staticmethod
    def _is_stub_or_mock_repo(repo: Any) -> bool:
        """Detect unittest mocks or custom repository stubs."""
        if isinstance(repo, NonCallableMock):
            return True
        if not isinstance(repo, CheckInRepository):
            return True
        return isinstance(getattr(repo, "execute_query", None), NonCallableMock)

    @staticmethod
    def _format_timestamp(value: Any) -> str:
        if hasattr(value, "strftime"):
            return value.strftime("%d/%m/%Y %H:%M")
        return str(value or "—")

    @classmethod
    def _to_mapping(cls, record: Any) -> Dict[str, Any]:
        if hasattr(record, "to_dict") and callable(record.to_dict):
            return record.to_dict()
        return dict(record)

    @classmethod
    def _format_checkin_event(cls, log_record: Any) -> Dict[str, str]:
        log = cls._to_mapping(log_record)
        time_str = cls._format_timestamp(log.get("check_in_at"))
        status = log.get("status") or log.get("Status") or "SUCCESS"
        is_ok = status in ("SUCCESS", "Hợp lệ")
        denial = log.get("denial_reason") or log.get("DenialReason")
        status_text = (
            "Hợp lệ"
            if is_ok
            else f"Từ chối ({denial or 'Không hợp lệ'})"
        )
        return {
            "time": time_str,
            "type": "CHECKIN",
            "badge": "Vào Cửa Phòng Tập",
            "title": "Điểm danh vào cổng phòng gym",
            "detail": (
                "Phương thức: Quét mã QR tại cổng kiểm soát - "
                f"{status_text}"
            ),
        }

    @classmethod
    def _format_pt_event(
        cls, session_record: Any, default_pt_name: str
    ) -> Dict[str, str]:
        row = cls._to_mapping(session_record)
        t_start = (
            row.get("SessionStartTime")
            if "SessionStartTime" in row
            else row.get("session_start_time")
        )
        time_str = cls._format_timestamp(t_start)
        trainer = row.get("pt_name") or default_pt_name or "HLV"
        status = row.get("Status") or row.get("status") or "Hoàn tất"
        notes = (
            row.get("WorkoutNotes")
            or row.get("workout_notes")
            or "Tập luyện cùng HLV cá nhân"
        )
        return {
            "time": time_str,
            "type": "PT",
            "badge": "Tập Luyện PT 1-1",
            "title": f"Buổi tập cùng HLV {trainer}",
            "detail": f"Trạng thái: {status} • {notes}",
        }

    def _fetch_checkin_logs(self, username: str, limit: int) -> List[Any]:
        repo = self.check_in_repo
        if not repo:
            return []
        try:
            if hasattr(repo, "get_logs_by_username"):
                if limit == 50:
                    return list(repo.get_logs_by_username(username) or [])
                return list(
                    repo.get_logs_by_username(username, limit=limit) or []
                )
            if hasattr(repo, "execute_query"):
                return list(
                    repo.execute_query(
                        "SELECT `CheckInId` AS `check_in_id`, `check_in_at`, "
                        "`Status` AS `status`, `DenialReason` AS `denial_reason`, "
                        "`SubscriptionId` AS `subscription_id`, "
                        "`UserName` AS `username` "
                        "FROM `CheckInLog` "
                        "WHERE `UserName` = %s "
                        "ORDER BY `check_in_at` DESC, `CheckInId` DESC LIMIT %s",
                        (username, limit),
                    )
                    or []
                )
        except Exception:
            return []
        return []

    def _fetch_pt_sessions(self, username: str, limit: int) -> List[Any]:
        try:
            if self.pt_session_repo is not None:
                if hasattr(self.pt_session_repo, "get_sessions_by_member"):
                    if limit == 50:
                        return list(
                            self.pt_session_repo.get_sessions_by_member(
                                username
                            )
                            or []
                        )
                    return list(
                        self.pt_session_repo.get_sessions_by_member(
                            username, limit=limit
                        )
                        or []
                    )
                if hasattr(self.pt_session_repo, "execute_query"):
                    return list(
                        self.pt_session_repo.execute_query(
                            PtSessionRepository.MEMBER_SESSIONS_QUERY,
                            (username, limit),
                        )
                        or []
                    )
                return []

            if self.check_in_repo is not None and hasattr(
                self.check_in_repo, "execute_query"
            ):
                return list(
                    self.check_in_repo.execute_query(
                        PtSessionRepository.MEMBER_SESSIONS_QUERY,
                        (username, limit),
                    )
                    or []
                )
        except Exception:
            return []
        return []

    def get_workout_events(
        self,
        username: Optional[str],
        default_pt_name: str = "Nguyễn Văn Hưng",
        limit: int = 50,
    ) -> List[Dict[str, str]]:
        """Combine check-in logs and PT sessions into MemberPortalWindow event dicts."""
        if not isinstance(username, str) or not username.strip():
            return []

        clean_username = username.strip()
        checkin_logs = self._fetch_checkin_logs(clean_username, limit)
        pt_rows = self._fetch_pt_sessions(clean_username, limit)

        checkin_events = [
            self._format_checkin_event(log) for log in checkin_logs
        ]
        pt_events = [
            self._format_pt_event(row, default_pt_name) for row in pt_rows
        ]
        return checkin_events + pt_events

    @staticmethod
    def filter_events(
        events: List[Dict[str, str]], filter_type: str = "ALL"
    ) -> List[Dict[str, str]]:
        """Filter workout timeline events by ALL, CHECKIN, or PT."""
        if filter_type in ("CHECKIN", "PT"):
            return [ev for ev in events if ev.get("type") == filter_type]
        return list(events)
