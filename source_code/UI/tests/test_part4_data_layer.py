"""Comprehensive unit tests for Part 4 data-layer preparation."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any, Dict, Generator, List, Optional, Sequence
from unittest.mock import MagicMock

import mysql.connector
import pytest

from exceptions import DatabaseTransactionException, ValidationException
from mock_data import INVOICES, MEMBERS, PACKAGES, TRAINERS
from models.check_in_log import CheckInLog
from models.member_body_metric import MemberBodyMetric
from models.pt_availability import PtAvailability
from models.pt_training_session import PtTrainingSession
from repositories.check_in_repository import CheckInRepository
from repositories.mock_portal_repositories import (
    MockInvoiceRepository,
    MockPackagePlanRepository,
    MockPtPortalRepository,
    MockPtScheduleRepository,
    MockReportRepository,
    MockStaffRepository,
)
from repositories.pt_session_repository import PtSessionRepository
from services.portal_mock_services import (
    DashboardReportService,
    InvoiceHistoryService,
    PackageCatalogService,
    PtPortalService,
    PtScheduleService,
    StaffDirectoryService,
)
from services.workout_history_service import WorkoutHistoryService


class _FakeCursor:
    """Capture parameterized queries and return preconfigured dictionary rows."""

    def __init__(
        self,
        rows: Optional[List[Dict[str, Any]]] = None,
        error: Optional[Exception] = None,
    ) -> None:
        self.rows = rows or []
        self.error = error
        self.query: Optional[str] = None
        self.params: Sequence[Any] = ()

    def execute(self, query: str, params: Sequence[Any] = ()) -> None:
        self.query = query
        self.params = params
        if self.error is not None:
            raise self.error

    def fetchall(self) -> List[Dict[str, Any]]:
        return self.rows

    def fetchone(self) -> Optional[Dict[str, Any]]:
        return self.rows[0] if self.rows else None


@contextmanager
def _fake_cursor_context(
    cursor: _FakeCursor,
) -> Generator[_FakeCursor, None, None]:
    yield cursor


def _patch_read_cursor(
    monkeypatch: pytest.MonkeyPatch, cursor: _FakeCursor
) -> None:
    def cursor_factory(
        dictionary: bool = True,
    ) -> Generator[_FakeCursor, None, None]:
        assert dictionary is True
        return _fake_cursor_context(cursor)

    monkeypatch.setattr(
        "repositories.base_repository.db.cursor",
        cursor_factory,
    )


# ---------------------------------------------------------------------------
# 1. Domain Models: PtAvailability, PtTrainingSession, MemberBodyMetric
# ---------------------------------------------------------------------------


def _sample_part4_models():
    return [
        PtAvailability(
            availability_id="AV001",
            pt_id="pt_hung",
            available_date=date(2026, 12, 2),
            start_time=time(8, 0),
            end_time=time(9, 0),
            is_booked=0,
        ),
        PtTrainingSession(
            pt_session_id="SES001",
            member_id="nam.nguyen",
            pt_id="pt_hung",
            availability_id="AV001",
            session_start_time=datetime(2026, 12, 2, 8, 0),
            session_end_time=datetime(2026, 12, 2, 9, 0),
            status="Đã xác nhận",
            workout_notes="Ngực và tay sau",
            rating_stars=5,
            review_comment="Buổi tập rất hiệu quả",
            completed_at=datetime(2026, 12, 2, 9, 5),
        ),
        MemberBodyMetric(
            body_metric_id="BM001",
            username="nam.nguyen",
            weight_kg=72.5,
            height_cm=175.0,
            skeletal_muscle_mass=35.2,
            body_fat_percentage=16.8,
            bmi=23.7,
            notes="Chỉ số cân đối",
            measured_at=date(2026, 12, 2),
            pt_session_id="SES001",
            recorded_by_pt_id="pt_hung",
        ),
    ]


@pytest.mark.parametrize("model", _sample_part4_models())
def test_part4_models_strict_private_encapsulation_and_accessors(model):
    fields = model.get_model_fields()
    assert fields
    assert tuple(model.to_dict().keys()) == fields

    for key in model.__dict__:
        assert key.startswith("_"), f"Unexpected public attribute: {key}"

    for field_name in fields:
        assert f"_{field_name}" in model.__dict__
        getter = getattr(model, f"get_{field_name}")
        setter = getattr(model, f"set_{field_name}")
        current = getter()

        setter(current)
        assert getter() == current

        setattr(model, field_name, current)
        assert getattr(model, field_name) == current


class TestPtAvailabilityModel:
    def test_from_row_maps_sql_columns_and_timedelta_times(self):
        model = PtAvailability.from_row(
            {
                "AvailabilityId": "AV10",
                "PtID": "pt_hung",
                "AvailableDate": date(2026, 12, 3),
                "StartTime": timedelta(hours=14, minutes=30),
                "EndTime": timedelta(hours=15, minutes=30),
                "is_Booked": 1,
            }
        )
        assert model.availability_id == "AV10"
        assert model.pt_id == "pt_hung"
        assert model.available_date == date(2026, 12, 3)
        assert model.start_time == time(14, 30)
        assert model.end_time == time(15, 30)
        assert model.is_booked == 1
        assert model.is_available() is False
        assert model.validate_time_range() is True
        assert model.format_time_range() == "14:30 - 15:30"

    def test_string_time_parsing_and_validation_atomicity(self):
        model = PtAvailability(
            availability_id="AV11",
            pt_id="pt_mai",
            start_time="07:00",
            end_time="08:00:00",
        )
        assert model.start_time == time(7, 0)
        assert model.end_time == time(8, 0)
        assert model.is_available() is True

        with pytest.raises(ValidationException) as exc:
            model.set_availability_id("   ")
        assert exc.value.field_name == "availability_id"
        assert model.availability_id == "AV11"

        with pytest.raises(ValidationException):
            model.pt_id = ""
        assert model.pt_id == "pt_mai"

        with pytest.raises(ValidationException):
            model.start_time = "25:99"
        assert model.start_time == time(7, 0)

        with pytest.raises(ValidationException):
            model.set_end_time(timedelta(days=-1))
        assert model.end_time == time(8, 0)

        with pytest.raises(ValidationException):
            model.is_booked = True  # type: ignore[assignment]
        assert model.is_booked == 0

        with pytest.raises(ValidationException):
            model.available_date = "2026-12-03"  # type: ignore[assignment]
        assert model.available_date is None


class TestPtTrainingSessionModel:
    def test_from_row_and_completed_helpers(self):
        session = PtTrainingSession.from_row(
            {
                "PTSessionId": "SES99",
                "MemberID": "nam.nguyen",
                "PtID": "pt_hung",
                "AvailabilityId": "AV01",
                "SessionStartTime": datetime(2026, 12, 1, 9, 0),
                "SessionEndTime": datetime(2026, 12, 1, 10, 0),
                "Status": "Đã hoàn thành",
                "WorkoutNotes": "Squat & Deadlift",
                "RatingStars": 5,
                "ReviewComment": "Rất tốt",
                "completed_at": datetime(2026, 12, 1, 10, 2),
            }
        )
        assert session.pt_session_id == "SES99"
        assert session.member_id == "nam.nguyen"
        assert session.pt_id == "pt_hung"
        assert session.rating_stars == 5
        assert session.is_completed() is True

        pending = PtTrainingSession(
            pt_session_id="SES100",
            member_id="nam.nguyen",
            pt_id="pt_hung",
            status="Đã xác nhận",
        )
        assert pending.is_completed() is False

    def test_validation_and_mutation_atomicity(self):
        session = PtTrainingSession(
            pt_session_id="SES01",
            member_id="u1",
            pt_id="pt1",
            rating_stars=4,
        )

        with pytest.raises(ValidationException):
            PtTrainingSession(pt_session_id=" ", member_id="u1", pt_id="pt1")

        with pytest.raises(ValidationException) as exc:
            session.set_rating_stars(6)
        assert exc.value.field_name == "rating_stars"
        assert session.rating_stars == 4

        with pytest.raises(ValidationException):
            session.rating_stars = 0
        assert session.rating_stars == 4

        with pytest.raises(ValidationException):
            session.rating_stars = True  # type: ignore[assignment]
        assert session.rating_stars == 4

        with pytest.raises(ValidationException):
            session.set_status("   ")
        assert session.status is None

        with pytest.raises(ValidationException):
            session.session_start_time = "2026-12-01"  # type: ignore[assignment]
        assert session.session_start_time is None


class TestMemberBodyMetricModel:
    def test_from_row_decimal_and_bmi_calculations(self):
        metric = MemberBodyMetric.from_row(
            {
                "BodyMetricId": "BM10",
                "UserName": "nam.nguyen",
                "WeightKg": Decimal("72.5"),
                "HeightCm": Decimal("175"),
                "SkeletalMuscleMass": Decimal("35.2"),
                "BodyFatPercentage": Decimal("16.8"),
                "Bmi": None,
                "Notes": "Đo định kỳ",
                "measured_at": date(2026, 12, 1),
                "PTSessionId": "SES01",
                "RecordedByPtId": "pt_hung",
            }
        )
        assert metric.weight_kg == 72.5
        assert metric.height_cm == 175.0
        assert metric.bmi is None
        assert metric.compute_bmi() == 23.7
        assert metric.get_bmi_category() == "Bình thường"

        for mock_member in MEMBERS:
            from_mock = MemberBodyMetric.from_mock_member(mock_member)
            assert from_mock.compute_bmi() == mock_member["bmi"]

        assert MemberBodyMetric(
            body_metric_id="BM-U", username="u1", bmi=17.9
        ).get_bmi_category() == "Thiếu cân"
        assert MemberBodyMetric(
            body_metric_id="BM-O", username="u1", bmi=26.5
        ).get_bmi_category() == "Thừa cân"
        assert MemberBodyMetric(
            body_metric_id="BM-OB", username="u1", bmi=31.0
        ).get_bmi_category() == "Béo phì"
        assert MemberBodyMetric(
            body_metric_id="BM-N", username="u1"
        ).get_bmi_category() == "Chưa xác định"

    def test_validation_rejects_invalid_metrics_and_preserves_state(self):
        metric = MemberBodyMetric(
            body_metric_id="BM01",
            username="nam.nguyen",
            weight_kg=70.0,
            height_cm=175.0,
            body_fat_percentage=18.0,
        )

        with pytest.raises(ValidationException):
            metric.weight_kg = 0
        assert metric.weight_kg == 70.0

        with pytest.raises(ValidationException):
            metric.set_height_cm(-170)
        assert metric.height_cm == 175.0

        with pytest.raises(ValidationException):
            metric.body_fat_percentage = 105.0
        assert metric.body_fat_percentage == 18.0

        with pytest.raises(ValidationException):
            metric.skeletal_muscle_mass = -1.0
        assert metric.skeletal_muscle_mass is None

        with pytest.raises(ValidationException):
            metric.bmi = True  # type: ignore[assignment]
        assert metric.bmi is None

        with pytest.raises(ValidationException):
            MemberBodyMetric.calculate_bmi(0, 170)


# ---------------------------------------------------------------------------
# 2. PtSessionRepository (mocked cursor/query)
# ---------------------------------------------------------------------------


class TestPtSessionRepository:
    def test_get_sessions_by_member_queries_with_join_and_limit(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        expected_rows = [
            {
                "PTSessionId": "SES01",
                "SessionStartTime": datetime(2026, 11, 25, 14, 0),
                "SessionEndTime": datetime(2026, 11, 25, 15, 0),
                "Status": "Hoàn tất",
                "WorkoutNotes": "Tập cơ vai",
                "MemberID": "nam.nguyen",
                "PtID": "pt_hung",
                "pt_name": "Nguyễn Văn Hưng",
            }
        ]
        cursor = _FakeCursor(rows=expected_rows)
        _patch_read_cursor(monkeypatch, cursor)

        repo = PtSessionRepository()
        rows = repo.get_sessions_by_member("nam.nguyen", limit=25)

        assert rows == expected_rows
        assert "FROM `PTTrainingSession` s" in cursor.query
        assert "LEFT JOIN `User` u ON s.`PtID` = u.`UserName`" in cursor.query
        assert "WHERE s.`MemberID` = %s" in cursor.query
        assert cursor.params == ("nam.nguyen", 25)

    def test_get_by_id_maps_pt_training_session_entity(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        cursor = _FakeCursor(
            rows=[
                {
                    "PTSessionId": "SES02",
                    "MemberID": "thao.tran",
                    "PtID": "pt_hung",
                    "Status": "Đã xác nhận",
                    "RatingStars": 5,
                }
            ]
        )
        _patch_read_cursor(monkeypatch, cursor)

        entity = PtSessionRepository().get_by_id("SES02")
        assert isinstance(entity, PtTrainingSession)
        assert entity.pt_session_id == "SES02"
        assert entity.rating_stars == 5

    def test_get_sessions_by_member_guards_and_mysql_error(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        repo = PtSessionRepository()
        assert repo.get_sessions_by_member("   ") == []

        with pytest.raises(ValueError):
            repo.get_sessions_by_member("nam.nguyen", limit=0)
        with pytest.raises(ValueError):
            repo.get_sessions_by_member("nam.nguyen", limit=True)

        cursor = _FakeCursor(error=mysql.connector.Error("connection lost"))
        _patch_read_cursor(monkeypatch, cursor)
        with pytest.raises(DatabaseTransactionException):
            repo.get_sessions_by_member("nam.nguyen")


# ---------------------------------------------------------------------------
# 3. WorkoutHistoryService
# ---------------------------------------------------------------------------


class TestWorkoutHistoryService:
    def test_combines_checkin_and_pt_session_repositories(self):
        checkin_repo = MagicMock(spec=CheckInRepository)
        checkin_repo.get_logs_by_username.return_value = [
            {
                "check_in_id": "CK01",
                "check_in_at": datetime(2026, 11, 28, 8, 30),
                "status": "SUCCESS",
                "denial_reason": None,
                "username": "HV002",
            },
            CheckInLog(
                check_in_id="CK02",
                username="HV002",
                check_in_at=datetime(2026, 11, 27, 18, 0),
                status="DENIED",
                denial_reason="Hết lượt tập",
            ),
        ]
        pt_repo = MagicMock(spec=PtSessionRepository)
        pt_repo.get_sessions_by_member.return_value = [
            {
                "PTSessionId": "SES01",
                "SessionStartTime": datetime(2026, 11, 25, 14, 0),
                "Status": "Hoàn tất",
                "WorkoutNotes": "Tập cơ vai và tay trước",
                "pt_name": "Trần Thị Mai",
            }
        ]

        service = WorkoutHistoryService(
            check_in_repo=checkin_repo, pt_session_repo=pt_repo
        )
        events = service.get_workout_events("HV002")

        assert len(events) == 3
        assert events[0] == {
            "time": "28/11/2026 08:30",
            "type": "CHECKIN",
            "badge": "Vào Cửa Phòng Tập",
            "title": "Điểm danh vào cổng phòng gym",
            "detail": "Phương thức: Quét mã QR tại cổng kiểm soát - Hợp lệ",
        }
        assert "Từ chối (Hết lượt tập)" in events[1]["detail"]
        assert events[2] == {
            "time": "25/11/2026 14:00",
            "type": "PT",
            "badge": "Tập Luyện PT 1-1",
            "title": "Buổi tập cùng HLV Trần Thị Mai",
            "detail": "Trạng thái: Hoàn tất • Tập cơ vai và tay trước",
        }
        assert len(service.filter_events(events, "CHECKIN")) == 2
        assert len(service.filter_events(events, "PT")) == 1
        assert len(service.filter_events(events, "ALL")) == 3

    def test_handles_magicmock_checkin_repo_stub_from_test_live_member_auth(self):
        mock_checkin_repo = MagicMock(spec=CheckInRepository)
        mock_checkin_repo.get_logs_by_username.return_value = [
            {
                "check_in_id": 101,
                "check_in_at": "2026-11-28 08:30:00",
                "status": "SUCCESS",
                "denial_reason": None,
                "username": "HV002",
            }
        ]
        mock_checkin_repo.execute_query.return_value = [
            {
                "PTSessionId": "SES01",
                "SessionStartTime": datetime(2026, 11, 25, 14, 0),
                "Status": "Hoàn tất",
                "WorkoutNotes": "Tập cơ vai",
                "pt_name": "Trần Thị Mai",
            }
        ]

        service = WorkoutHistoryService(check_in_repo=mock_checkin_repo)
        events = service.get_workout_events("HV002")

        mock_checkin_repo.get_logs_by_username.assert_called_with("HV002")
        assert len(events) == 2
        assert events[0]["time"] == "2026-11-28 08:30:00"
        assert events[0]["type"] == "CHECKIN"
        assert events[1]["type"] == "PT"
        assert "Trần Thị Mai" in events[1]["title"]

    def test_handles_minimal_stub_and_empty_or_failing_repos(self):
        class _MinimalStub:
            def get_logs_by_username(self, username: str):
                return [
                    {
                        "check_in_at": None,
                        "status": "DENIED",
                        "denial_reason": None,
                    }
                ]

        service = WorkoutHistoryService(check_in_repo=_MinimalStub())
        events = service.get_workout_events("HV003")
        assert len(events) == 1
        assert events[0]["time"] == "—"
        assert "Từ chối (Không hợp lệ)" in events[0]["detail"]
        assert service.get_workout_events("") == []

        broken_repo = MagicMock(spec=CheckInRepository)
        broken_repo.get_logs_by_username.side_effect = RuntimeError("DB down")
        broken_repo.execute_query.side_effect = RuntimeError("DB down")
        assert (
            WorkoutHistoryService(check_in_repo=broken_repo).get_workout_events(
                "HV003"
            )
            == []
        )


# ---------------------------------------------------------------------------
# 4. Mock Repositories & Services
# ---------------------------------------------------------------------------


class TestMockRepositoriesAndServices:
    def test_package_catalog_repository_and_service(self):
        repo = MockPackagePlanRepository()
        service = PackageCatalogService(package_repo=repo)

        packages = service.list_packages()
        assert len(packages) == len(PACKAGES)
        assert service.get_package("PKG01")["name"] == PACKAGES[0]["name"]
        assert service.get_package("NON_EXISTENT") is None
        assert service.get_package("   ") is None

    def test_invoice_history_repository_and_service(self):
        repo = MockInvoiceRepository()
        service = InvoiceHistoryService(invoice_repo=repo)

        assert len(service.list_invoices()) == len(INVOICES)
        assert len(service.filter_invoices("PAID")) == len(INVOICES)
        assert service.filter_invoices("REFUNDED") == []

        by_member = service.filter_invoices("ALL", "hoàng nam")
        assert len(by_member) == 1
        assert by_member[0]["code"] == "HD-20261117-001"

        refunded = service.refund_invoice("HD-20261117-001")
        assert refunded is not None
        assert refunded["status"] == "Đã hoàn tiền"
        assert len(service.filter_invoices("PAID")) == len(INVOICES) - 1
        assert len(service.filter_invoices("REFUNDED")) == 1

        with pytest.raises(ValidationException):
            service.refund_invoice(" ")

    def test_pt_schedule_repository_and_service(self):
        repo = MockPtScheduleRepository()
        service = PtScheduleService(schedule_repo=repo)

        assert len(service.list_trainers()) == len(TRAINERS)
        assert len(service.list_members()) == len(MEMBERS)

        initial_hung = service.get_trainer_slots("Nguyễn Văn Hưng")
        assert len(initial_hung) == 4

        created = service.book_slot(
            pt_data=TRAINERS[0],
            member_data=MEMBERS[0],
            start_time="10:00",
            end_time="11:00",
            slot_date="05/12/2026",
        )
        assert created["status"] == "Đã xác nhận"
        assert len(service.get_trainer_slots("Nguyễn Văn Hưng")) == 5

        confirmed = service.confirm_slot("Nguyễn Văn Hưng", "15:00 - 16:00")
        assert confirmed is not None
        assert confirmed["status"] == "Đã xác nhận"

        with pytest.raises(ValidationException):
            service.book_slot(None, MEMBERS[0], "10:00", "11:00")

    def test_dashboard_report_repository_and_service(self):
        repo = MockReportRepository()
        service = DashboardReportService(report_repo=repo)

        snapshot = service.get_dashboard_snapshot()
        assert len(snapshot["kpi_cards"]) == 4
        assert len(snapshot["peak_hours"]["hours"]) == 16
        assert len(snapshot["peak_hours"]["checkins"]) == 16
        assert sum(snapshot["revenue_breakdown"]["shares"]) == 100
        assert len(snapshot["operational_summary"]) == 4

    def test_staff_directory_repository_and_service(self):
        repo = MockStaffRepository()
        service = StaffDirectoryService(staff_repo=repo)

        initial = service.list_staff()
        assert len(initial) == 4

        created = service.create_staff(
            username="pt_new",
            full_name="Hoàng Minh",
            role="PT",
        )
        assert created["email"] == "pt_new@gymsystem.vn"
        assert created["phone"] == "—"
        assert created["status"] == "Hoạt động"
        assert len(service.list_staff()) == 5

        toggled = service.toggle_staff_status("pt_new")
        assert toggled is not None
        assert toggled["status"] == "Tạm khóa"
        toggled_back = service.toggle_staff_status("pt_new")
        assert toggled_back is not None
        assert toggled_back["status"] == "Hoạt động"

        with pytest.raises(ValidationException):
            service.create_staff(username=" ", full_name="Invalid")

    def test_pt_portal_repository_and_service(self):
        # Use Wednesday of a week so Mon/Tue are past and Wed..Sun are >= today
        fixed_today = date(2026, 12, 2)  # Wednesday
        repo = MockPtPortalRepository(base_date=fixed_today)
        service = PtPortalService(pt_portal_repo=repo)

        assert service.get_default_pt()["name"] == TRAINERS[0]["name"]
        week_days = service.get_week_days()
        assert len(week_days) == 7
        assert len(service.get_schedule_sessions()) == 12
        assert len(service.get_schedule_sessions(fixed_today)) == 4

        completed = service.complete_session(
            fixed_today, "07:00 - 08:00", "Nguyễn Hoàng Nam"
        )
        assert completed is not None
        assert completed["status"] == "Đã hoàn thành"

        assert len(service.search_students("")) == len(MEMBERS)
        assert len(service.search_students("thảo")) == 1
        assert len(service.search_students("HV-1001")) == 1

        # Past date rejected
        with pytest.raises(ValidationException):
            service.open_availability_slot(week_days[0], "10:00", "11:00")

        # Invalid time ordering rejected
        with pytest.raises(ValidationException):
            service.open_availability_slot(fixed_today, "10:00", "09:00")

        # Duplicate slot rejected
        with pytest.raises(ValidationException):
            service.open_availability_slot(fixed_today, "15:00", "16:00")

        added = service.open_availability_slot(fixed_today, "19:00", "20:00")
        assert added["status"] == "OPEN"
        assert added["time"] == "19:00 - 20:00"

        # Cannot remove BOOKED slot
        with pytest.raises(ValidationException):
            service.remove_availability_slot(fixed_today, "07:00 - 08:00")

        # Can remove OPEN future slot
        assert service.remove_availability_slot(fixed_today, "19:00 - 20:00") is True
        assert service.remove_availability_slot(fixed_today, "19:00 - 20:00") is False
