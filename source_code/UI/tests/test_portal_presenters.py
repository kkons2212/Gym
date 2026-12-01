"""Isolated unit tests for MemberPortalPresenter and PtPortalPresenter (no PyQt6 widgets)."""

import ast
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from exceptions import ValidationException
from repositories.mock_portal_repositories import MockPtPortalRepository
from services.portal_mock_services import PtPortalService, PtScheduleService
from web_portal.presenters import MemberPortalPresenter, PtPortalPresenter
from web_portal.presenters import (
    member_portal_presenter as member_presenter_module,
    pt_portal_presenter as pt_presenter_module,
)


def _make_pt_service(base_date=None):
    ref = base_date or date(2026, 12, 2)  # Wednesday
    repo = MockPtPortalRepository(base_date=ref)
    return PtPortalService(pt_portal_repo=repo), repo


class TestPresenterIsolation:
    def test_presenters_do_not_import_pyqt6(self):
        for mod in (member_presenter_module, pt_presenter_module):
            tree = ast.parse(Path(mod.__file__).read_text(encoding="utf-8"))
            imported = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.append(node.module)
            assert not any(
                name.startswith("PyQt6") for name in imported
            ), f"Unexpected PyQt6 import in {mod.__file__}: {imported}"


class TestMemberPortalPresenter:
    def test_default_member_loaded_from_pt_portal_service(self):
        pt_service, _ = _make_pt_service()
        presenter = MemberPortalPresenter(pt_portal_service=pt_service)

        assert presenter.member["code"] == "HV-1001"
        assert presenter.has_active_subscription() is True
        assert presenter.get_member_display_name() == "Nguyễn Hoàng Nam"

    def test_subscription_evaluation_explicit_status_and_repo_fallback(self):
        # Frozen status overrides even if qr_code is present
        frozen_presenter = MemberPortalPresenter(
            current_member={
                "code": "HV_FRZ",
                "subscription_status": "FROZEN",
                "status": "Đang bảo lưu",
                "qr_code": "QR-123",
                "freeze_start_date": "2026-06-01",
                "freeze_end_date": "2026-06-15",
            }
        )
        assert frozen_presenter.has_active_subscription() is False
        assert frozen_presenter.is_frozen_subscription() is True

        # Expired status -> inactive, not frozen
        expired_presenter = MemberPortalPresenter(
            current_member={
                "code": "HV_EXP",
                "subscription_status": "EXPIRED",
                "package_name": "VIP",
            }
        )
        assert expired_presenter.has_active_subscription() is False
        assert expired_presenter.is_frozen_subscription() is False

        # Fallback to subscription_repo populates missing qr_code
        sub_repo = MagicMock()
        sub_repo.find_active_by_username.return_value = SimpleNamespace(
            qr_code="GYM-QR-LIVE"
        )
        repo_presenter = MemberPortalPresenter(
            current_member={
                "username": "hv_live",
                "name": "Live Member",
                "package_name": "Chưa có gói tập",
            },
            subscription_repo=sub_repo,
        )
        sub_repo.find_active_by_username.assert_called_once_with("hv_live")
        assert repo_presenter.has_active_subscription() is True
        assert repo_presenter.member["qr_code"] == "GYM-QR-LIVE"

        # Empty member -> False
        empty_presenter = MemberPortalPresenter(current_member={})
        assert empty_presenter.has_active_subscription() is False
        assert empty_presenter.is_frozen_subscription() is False

    def test_dashboard_data_for_active_frozen_and_empty_states(self):
        active_presenter = MemberPortalPresenter(
            current_member={
                "code": "HV01",
                "name": "An",
                "package_name": "VIP",
                "qr_code": "QR-01",
                "has_active_subscription": True,
                "sessions_left": 5,
            }
        )
        dash_active = active_presenter.get_dashboard_data()
        assert dash_active["has_active_subscription"] is True
        assert dash_active["qr_data"] == "QR-01"
        assert ("Số buổi kèm PT còn lại:", "5 buổi") in dash_active["info_rows"]

        frozen_presenter = MemberPortalPresenter(
            current_member={
                "code": "HV02",
                "package_name": "Gói VIP",
                "subscription_status": "FROZEN",
                "freeze_start_date": "2026-06-01",
                "freeze_end_date": "2026-06-15",
            }
        )
        dash_frozen = frozen_presenter.get_dashboard_data()
        assert dash_frozen["is_frozen"] is True
        assert dash_frozen["qr_data"] == ""
        assert "2026-06-01 → 2026-06-15" in dash_frozen["frozen_description"]

        empty_presenter = MemberPortalPresenter(
            current_member={
                "code": "HV03",
                "package_name": "Chưa có gói tập",
                "has_active_subscription": False,
            }
        )
        dash_empty = empty_presenter.get_dashboard_data()
        assert dash_empty["has_active_subscription"] is False
        assert dash_empty["is_frozen"] is False
        assert dash_empty["qr_data"] == ""

    def test_workout_history_loading_and_filtering(self):
        fake_history_service = MagicMock()
        sample_events = [
            {"time": "01/12/2026 08:00", "type": "CHECKIN", "badge": "Vào Cửa", "title": "Check-in", "detail": "OK"},
            {"time": "01/12/2026 18:00", "type": "PT", "badge": "PT 1-1", "title": "PT", "detail": "Leg day"},
        ]
        fake_history_service.get_workout_events.return_value = sample_events
        fake_history_service.filter_events.side_effect = (
            lambda events, ftype: [e for e in events if ftype == "ALL" or e["type"] == ftype]
        )

        presenter = MemberPortalPresenter(
            current_member={
                "username": "HV007",
                "pt_assigned": "HLV Mai",
                "has_active_subscription": True,
            },
            workout_history_service=fake_history_service,
        )

        loaded = presenter.load_workout_events()
        assert loaded == sample_events
        fake_history_service.get_workout_events.assert_called_once_with(
            username="HV007",
            default_pt_name="HLV Mai",
        )

        assert len(presenter.filter_workout_events("ALL")) == 2
        assert presenter.current_history_filter == "ALL"
        assert len(presenter.filter_workout_events("CHECKIN")) == 1
        assert presenter.current_history_filter == "CHECKIN"
        assert len(presenter.filter_workout_events("PT")) == 1
        assert presenter.current_history_filter == "PT"

    def test_pt_booking_data_and_confirmation_prep(self):
        pt_service, _ = _make_pt_service()
        schedule_service = PtScheduleService()

        active_presenter = MemberPortalPresenter(
            current_member={"code": "HV01", "has_active_subscription": True},
            pt_portal_service=pt_service,
            pt_schedule_service=schedule_service,
        )
        booking_data = active_presenter.get_pt_booking_data()
        assert booking_data["has_active_subscription"] is True
        assert len(booking_data["trainers"]) >= 1
        assert len(booking_data["slots"]) == 4

        confirm = active_presenter.prepare_booking_confirmation(
            pt_text="Nguyễn Văn Hưng (4.9★)",
            date_str=" 05/12/2026 ",
            slot_text="09:00 - 10:00 (Sáng)",
        )
        assert confirm["allowed"] is True
        assert confirm["pt_name"] == "Nguyễn Văn Hưng"
        assert confirm["date_str"] == "05/12/2026"
        assert confirm["slot_str"] == "09:00 - 10:00"
        assert "HLV Nguyễn Văn Hưng" in confirm["message"]
        assert "05/12/2026" in confirm["message"]
        assert "09:00 - 10:00" in confirm["message"]

        frozen_presenter = MemberPortalPresenter(
            current_member={
                "code": "HV02",
                "subscription_status": "FROZEN",
                "has_active_subscription": False,
            },
            pt_portal_service=pt_service,
            pt_schedule_service=schedule_service,
        )
        frozen_data = frozen_presenter.get_pt_booking_data()
        assert "bảo lưu" in frozen_data["disabled_button_text"].lower()
        blocked = frozen_presenter.prepare_booking_confirmation(
            "PT", "05/12/2026", "09:00 - 10:00"
        )
        assert blocked["allowed"] is False

    def test_inbody_metrics_mapping_custom_and_defaults(self):
        custom_presenter = MemberPortalPresenter(
            current_member={
                "code": "HV01",
                "weight": 74.5,
                "height": 178,
                "body_fat": 15.2,
                "muscle_mass": 36.4,
                "bmi": 23.5,
            }
        )
        metrics = custom_presenter.get_inbody_metrics()
        assert metrics["chart_current"] == [74.5, 36.4, 15.2]
        assert metrics["chart_target"] == [70.0, 38.0, 14.0]
        assert ("Cân nặng hiện tại:", "74.5 kg") in metrics["stats"]

        default_presenter = MemberPortalPresenter(current_member={"code": "HV02"})
        defaults = default_presenter.get_inbody_metrics()
        assert defaults["chart_current"] == [70.0, 32.0, 18.0]


class TestPtPortalPresenter:
    def test_schedule_date_selection_complete_session_and_reload(self):
        base = date(2026, 12, 2)  # Wednesday (week_days[2])
        pt_service, _ = _make_pt_service(base)
        presenter = PtPortalPresenter(pt_portal_service=pt_service)

        assert presenter.today == base
        assert presenter.selected_schedule_date == base

        week_sessions = presenter.select_schedule_date(None)
        assert presenter.selected_schedule_date is None
        assert len(week_sessions) == len(presenter.schedule_sessions)

        wed_sessions = presenter.select_schedule_date(base)
        assert presenter.selected_schedule_date == base
        assert all(s["date"] == base for s in wed_sessions)

        confirmed_slot = next(
            s for s in wed_sessions if s["member"] and s["status"] == "Đã xác nhận"
        )
        result = presenter.complete_session(confirmed_slot)
        assert confirmed_slot["status"] == "Đã hoàn thành"
        assert confirmed_slot["member"] in result["message"]

        # Re-completing the same session is rejected by PT domain validation
        with pytest.raises(ValidationException):
            presenter.complete_session(confirmed_slot)

        # Empty slot cannot be completed
        empty_slot = next(s for s in wed_sessions if not s["member"])
        with pytest.raises(ValidationException):
            presenter.complete_session(empty_slot)

        reloaded = presenter.reload_schedule()
        assert len(reloaded) == len(wed_sessions)

    def test_student_filtering(self):
        pt_service, _ = _make_pt_service()
        presenter = PtPortalPresenter(pt_portal_service=pt_service)

        all_students = presenter.filter_students("")
        assert len(all_students) >= 2

        matched = presenter.filter_students("Hoàng Nam")
        assert len(matched) == 1
        assert matched[0]["name"] == "Nguyễn Hoàng Nam"

    def test_inbody_validation_and_saving(self):
        pt_service, repo = _make_pt_service()
        presenter = PtPortalPresenter(pt_portal_service=pt_service)

        saved = presenter.save_inbody_metrics(
            student_name="Nguyễn Hoàng Nam",
            weight_kg=71.2,
            body_fat_pct=15.8,
            skeletal_muscle_kg=36.0,
            height_cm=175.0,
        )
        assert saved["metrics"]["weight_kg"] == 71.2
        assert saved["metrics"]["body_fat_pct"] == 15.8
        assert saved["metrics"]["skeletal_muscle_kg"] == 36.0
        assert saved["metrics"]["bmi"] == 23.2
        updated = repo.get_students("Nguyễn Hoàng Nam")[0]
        assert updated["weight"] == 71.2
        assert updated["body_fat"] == 15.8
        assert updated["muscle_mass"] == 36.0

        # Invalid weight raises ValidationException
        with pytest.raises(ValidationException) as exc_info:
            presenter.save_inbody_metrics(
                student_name="Nguyễn Hoàng Nam",
                weight_kg=20.0,
                body_fat_pct=15.0,
                skeletal_muscle_kg=30.0,
            )
        assert exc_info.value.field_name == "weight_kg"

    def test_availability_add_remove_validation_and_save(self):
        base = date(2026, 12, 2)  # Wednesday
        pt_service, _ = _make_pt_service(base)
        presenter = PtPortalPresenter(pt_portal_service=pt_service)

        past_state = presenter.select_avail_date(base - timedelta(days=1))
        assert past_state["is_past"] is True

        with pytest.raises(ValidationException) as exc_past:
            presenter.add_availability_slot("08:00", "09:00")
        assert exc_past.value.field_name == "available_date"

        future_date = base + timedelta(days=1)  # Thursday
        future_state = presenter.select_avail_date(future_date)
        assert future_state["is_past"] is False

        # Less than 60 mins rejected
        with pytest.raises(ValidationException) as exc_dur:
            presenter.add_availability_slot("10:00", "10:30")
        assert exc_dur.value.field_name == "end_time"

        initial_total = len(presenter.availability_slots)
        created = presenter.add_availability_slot("14:00", "15:00")
        assert created["time"] == "14:00 - 15:00"
        assert len(presenter.availability_slots) == initial_total + 1

        # Duplicate slot rejected
        with pytest.raises(ValidationException) as exc_dup:
            presenter.add_availability_slot("14:00", "15:00")
        assert exc_dup.value.field_name == "slot"

        # Save summary
        saved_summary = presenter.save_availability_changes()
        assert saved_summary["date"] == future_date
        assert future_date.strftime("%d/%m/%Y") in saved_summary["message"]

        # Remove open slot succeeds
        assert presenter.remove_availability_slot(created) is True
        assert len(presenter.availability_slots) == initial_total

        # Removing booked slot raises ValidationException
        booked_slot = next(
            s for s in presenter.availability_slots if s["status"] == "BOOKED"
        )
        with pytest.raises(ValidationException):
            presenter.remove_availability_slot(booked_slot)

    def test_profile_summary_mapping(self):
        pt_service, _ = _make_pt_service()
        presenter = PtPortalPresenter(
            current_pt={
                "id": "PT99",
                "name": "HLV Minh",
                "rating": 4.95,
                "active_students": 12,
                "phone": "0901112233",
                "email": "minh@gym.vn",
            },
            pt_portal_service=pt_service,
        )
        profile = presenter.get_profile_summary()
        assert profile["name"] == "HLV Minh"
        assert profile["rating"] == 4.95
        assert ("Mã huấn luyện viên:", "PT99") in profile["detail_rows"]
        assert ("👥 Học Viên Phụ Trách", "12 người", "#38BDF8") in profile["metrics"]
