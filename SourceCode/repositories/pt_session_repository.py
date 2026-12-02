"""Repository operations for PT 1-on-1 training sessions."""

from __future__ import annotations

from typing import Any, Dict, List, Type

from models.pt_training_session import PtTrainingSession
from repositories.base_repository import BaseRepository


class PtSessionRepository(BaseRepository[PtTrainingSession]):
    """Read PT training sessions for members and trainers."""

    table_name = "PTTrainingSession"
    id_column = "PTSessionId"
    MEMBER_SESSIONS_QUERY = (
        "SELECT s.`PTSessionId`, s.`SessionStartTime`, s.`SessionEndTime`, "
        "s.`Status`, s.`WorkoutNotes`, s.`RatingStars`, s.`ReviewComment`, "
        "s.`completed_at`, s.`MemberID`, s.`PtID`, s.`AvailabilityId`, "
        "u.`FullName` AS `pt_name` "
        "FROM `PTTrainingSession` s "
        "LEFT JOIN `User` u ON s.`PtID` = u.`UserName` "
        "WHERE s.`MemberID` = %s "
        "ORDER BY s.`SessionStartTime` DESC LIMIT %s"
    )

    @property
    def entity_type(self) -> Type[PtTrainingSession]:
        return PtTrainingSession

    def get_sessions_by_member(
        self, username: str, limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Fetch PT training sessions for a specific member with trainer name."""
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit phải là số nguyên dương.")
        if not isinstance(username, str) or not username.strip():
            return []

        return self.execute_query(
            self.MEMBER_SESSIONS_QUERY,
            (username.strip(), limit),
        )
