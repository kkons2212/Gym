"""Unit and integration tests for UserRepository.authenticate, live member login,
portal sync, and headless launch verification.
"""

from datetime import datetime
import hashlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from PyQt6.QtWidgets import QLabel, QMessageBox

from components.login_window import LoginWindow
from constants import RoleID, SubscriptionStatus, UserStatus
from desktop_portal.main_window import DesktopMainWindow
from exceptions import DatabaseTransactionException
from main_admin import AdminApp
from main_member import MemberApp
from models.package_plan import PackagePlan
from models.member_subscription import MemberSubscription
from models.user import User
from repositories.check_in_repository import CheckInRepository
from repositories.user_repository import UserRepository
from web_portal.member_portal_window import MemberPortalWindow


# ---------------------------------------------------------------------------
# 1. Tests for User.verify_password and UserRepository.authenticate
# ---------------------------------------------------------------------------

class TestUserAuthentication:
    def test_user_verify_password_direct_match(self):
        user = User(
            username="member01",
            password_hash="plainSecret123",
            role_id=RoleID.MEMBER.value,
        )
        assert user.verify_password("plainSecret123") is True
        assert user.verify_password("wrongPassword") is False
        assert user.verify_password("") is False

    def test_user_verify_password_sha256_match(self):
        plain_password = "securePassword!@#"
        sha256_hex = hashlib.sha256(plain_password.encode("utf-8")).hexdigest()

        user = User(
            username="member02",
            password_hash=sha256_hex,
            role_id=RoleID.MEMBER.value,
        )
        assert user.verify_password(plain_password) is True
        assert user.verify_password("otherPassword") is False

        # Case-insensitivity check for hash
        user_upper = User(
            username="member02",
            password_hash=sha256_hex.upper(),
            role_id=RoleID.MEMBER.value,
        )
        assert user_upper.verify_password(plain_password) is True

    def test_user_verify_password_empty_hash(self):
        user = User(username="member03", password_hash=None)
        assert user.verify_password("anyPassword") is False

    def test_user_repository_authenticate_empty_input(self):
        repo = UserRepository()
        assert repo.authenticate("", "password") is None
        assert repo.authenticate("user", "") is None
        assert repo.authenticate(None, None) is None

    def test_user_repository_authenticate_user_not_found(self):
        repo = UserRepository()
        repo.find_by_username = MagicMock(return_value=None)
        assert repo.authenticate("nonexistent", "secret") is None
        repo.find_by_username.assert_called_once_with("nonexistent")

    def test_user_repository_authenticate_success_plain_and_sha256(self):
        repo = UserRepository()

        # Plaintext password
        plain_user = User(
            username="user_plain",
            password_hash="plain123",
            role_id=RoleID.MEMBER.value,
            status=UserStatus.ACTIVE.value,
        )
        repo.find_by_username = MagicMock(return_value=plain_user)
        assert repo.authenticate("user_plain", "plain123") == plain_user
        assert repo.authenticate("user_plain", "wrong") is None

        # SHA-256 password
        raw_pwd = "myPassword999"
        hash_pwd = hashlib.sha256(raw_pwd.encode("utf-8")).hexdigest()
        sha_user = User(
            username="user_sha",
            password_hash=hash_pwd,
            role_id=RoleID.MEMBER.value,
            status=UserStatus.ACTIVE.value,
        )
        repo.find_by_username = MagicMock(return_value=sha_user)
        assert repo.authenticate("user_sha", raw_pwd) == sha_user
        assert repo.authenticate("user_sha", "wrong") is None


# ---------------------------------------------------------------------------
# 2. Tests for LoginWindow Live Member Authentication Flow
# ---------------------------------------------------------------------------

class TestLoginWindowMemberFlow:
    @pytest.fixture
    def mock_repos(self):
        user_repo = MagicMock(spec=UserRepository)
        sub_repo = MagicMock()
        pkg_repo = MagicMock()
        return {
            "user_repo": user_repo,
            "sub_repo": sub_repo,
            "pkg_repo": pkg_repo,
        }

    def test_login_window_empty_fields_warning(self, monkeypatch):
        warning_mock = MagicMock()
        monkeypatch.setattr(QMessageBox, "warning", warning_mock)

        win = LoginWindow(role="MEMBER")
        win.txt_username.setText("")
        win.txt_password.setText("")
        win.handle_login()

        warning_mock.assert_called_once()
        assert "Vui lòng nhập đầy đủ" in warning_mock.call_args[0][2]

    def test_login_window_db_offline_shows_critical_message(self, mock_repos, monkeypatch):
        critical_mock = MagicMock()
        monkeypatch.setattr(QMessageBox, "critical", critical_mock)

        mock_repos["user_repo"].find_by_username.side_effect = DatabaseTransactionException("DB down")

        win = LoginWindow(
            role="MEMBER",
            user_repo=mock_repos["user_repo"],
            subscription_repo=mock_repos["sub_repo"],
            package_repo=mock_repos["pkg_repo"],
        )
        win.txt_username.setText("member01")
        win.txt_password.setText("pass123")
        win.handle_login()

        critical_mock.assert_called_once()
        assert "Không thể kết nối đến máy chủ CSDL" in critical_mock.call_args[0][2]

    def test_login_window_locked_member_status(self, mock_repos, monkeypatch):
        warning_mock = MagicMock()
        monkeypatch.setattr(QMessageBox, "warning", warning_mock)

        locked_user = User(
            username="locked_member",
            password_hash="pass123",
            role_id=RoleID.MEMBER.value,
            status="LOCKED",
        )
        mock_repos["user_repo"].find_by_username.return_value = locked_user

        win = LoginWindow(
            role="MEMBER",
            user_repo=mock_repos["user_repo"],
            subscription_repo=mock_repos["sub_repo"],
            package_repo=mock_repos["pkg_repo"],
        )
        win.txt_username.setText("locked_member")
        win.txt_password.setText("pass123")
        win.handle_login()

        warning_mock.assert_called_once()
        assert "Tài khoản đã bị tạm khóa" in warning_mock.call_args[0][2]

    def test_login_window_invalid_credentials_warning(self, mock_repos, monkeypatch):
        warning_mock = MagicMock()
        monkeypatch.setattr(QMessageBox, "warning", warning_mock)

        active_user = User(
            username="active_member",
            password_hash="correctPass",
            role_id=RoleID.MEMBER.value,
            status=UserStatus.ACTIVE.value,
        )
        mock_repos["user_repo"].find_by_username.return_value = active_user
        mock_repos["user_repo"].authenticate.return_value = None

        win = LoginWindow(
            role="MEMBER",
            user_repo=mock_repos["user_repo"],
            subscription_repo=mock_repos["sub_repo"],
            package_repo=mock_repos["pkg_repo"],
        )
        win.txt_username.setText("active_member")
        win.txt_password.setText("wrongPass")
        win.handle_login()

        warning_mock.assert_called_once()
        assert "không chính xác" in warning_mock.call_args[0][2]

    def test_login_window_successful_login_with_active_subscription(self, mock_repos):
        active_user = User(
            username="hv000001",
            full_name="Nguyễn Văn A",
            phone="0911223344",
            email="nva@gym.vn",
            password_hash="secret123",
            role_id=RoleID.MEMBER.value,
            status=UserStatus.ACTIVE.value,
        )
        active_sub = MemberSubscription(
            subscription_id="SUB-001",
            username="hv000001",
            plan_id="PLAN-VIP",
            assigned_pt_id="PT-THANG",
            qr_code="GYM-QR-HV000001",
            remaining_check_in_sessions=15,
            remaining_pt_sessions=8,
            status=SubscriptionStatus.ACTIVE.value,
        )
        plan = PackagePlan(
            plan_id="PLAN-VIP",
            name="Gói Tập VIP 12 Tháng",
        )
        pt_user = User(
            username="PT-THANG",
            full_name="HLV Trần Văn Thắng",
        )

        mock_repos["user_repo"].find_by_username.side_effect = lambda u: (
            active_user if u == "hv000001" else (pt_user if u == "PT-THANG" else None)
        )
        mock_repos["user_repo"].authenticate.return_value = active_user
        mock_repos["sub_repo"].find_active_by_username.return_value = active_sub
        mock_repos["pkg_repo"].get_by_id.return_value = plan

        win = LoginWindow(
            role="MEMBER",
            user_repo=mock_repos["user_repo"],
            subscription_repo=mock_repos["sub_repo"],
            package_repo=mock_repos["pkg_repo"],
        )
        win.txt_username.setText("hv000001")
        win.txt_password.setText("secret123")

        received_data = []
        win.login_success.connect(lambda data: received_data.append(data))

        win.handle_login()

        assert len(received_data) == 1
        data = received_data[0]
        assert data["username"] == "hv000001"
        assert data["role"] == "MEMBER"

        member = data["member"]
        assert member["code"] == "hv000001"
        assert member["name"] == "Nguyễn Văn A"
        assert member["phone"] == "0911223344"
        assert member["email"] == "nva@gym.vn"
        assert member["package_name"] == "Gói Tập VIP 12 Tháng"
        assert member["pt_assigned"] == "HLV Trần Văn Thắng"
        assert member["qr_code"] == "GYM-QR-HV000001"
        assert member["has_active_subscription"] is True
        assert member["sessions_left"] == 8

    def test_login_window_successful_login_without_active_subscription(self, mock_repos):
        active_user = User(
            username="hv_no_sub",
            full_name="Lê Văn Không Gói",
            phone="0988776655",
            email="nosub@gym.vn",
            password_hash="secret123",
            role_id=RoleID.MEMBER.value,
            status=UserStatus.ACTIVE.value,
        )
        mock_repos["user_repo"].find_by_username.return_value = active_user
        mock_repos["user_repo"].authenticate.return_value = active_user
        mock_repos["sub_repo"].find_active_by_username.return_value = None

        win = LoginWindow(
            role="MEMBER",
            user_repo=mock_repos["user_repo"],
            subscription_repo=mock_repos["sub_repo"],
            package_repo=mock_repos["pkg_repo"],
        )
        win.txt_username.setText("hv_no_sub")
        win.txt_password.setText("secret123")

        received_data = []
        win.login_success.connect(lambda data: received_data.append(data))

        win.handle_login()

        assert len(received_data) == 1
        member = received_data[0]["member"]
        assert member["code"] == "hv_no_sub"
        assert member["package_name"] == "Chưa có gói tập"
        assert member["qr_code"] == ""
        assert member["has_active_subscription"] is False

    def test_login_window_frozen_member_sees_frozen_package(
        self, mock_repos
    ):
        frozen_user = User(
            username="hv_frozen",
            full_name="Phạm Bảo Lưu",
            phone="0901234567",
            email="frozen@gym.vn",
            password_hash="secret123",
            role_id=RoleID.MEMBER.value,
            status=UserStatus.ACTIVE.value,
        )
        frozen_sub = MemberSubscription(
            subscription_id="SUB-FRZ-01",
            username="hv_frozen",
            plan_id="PLAN-VIP",
            status=SubscriptionStatus.FROZEN.value,
            start_date=datetime(2026, 1, 1).date(),
            end_date=datetime(2027, 1, 1).date(),
            freeze_start_date=datetime(2026, 6, 1).date(),
            freeze_end_date=datetime(2026, 6, 15).date(),
            remaining_pt_sessions=6,
            qr_code="GYM-QR-FRZ01",
        )
        plan = PackagePlan(
            plan_id="PLAN-VIP",
            name="Gói Tập VIP 12 Tháng",
        )
        mock_repos["user_repo"].find_by_username.return_value = frozen_user
        mock_repos["user_repo"].authenticate.return_value = frozen_user
        mock_repos["sub_repo"].find_active_by_username.return_value = None
        mock_repos["sub_repo"].find_latest_by_username.return_value = (
            frozen_sub
        )
        mock_repos["pkg_repo"].get_by_id.return_value = plan

        win = LoginWindow(
            role="MEMBER",
            user_repo=mock_repos["user_repo"],
            subscription_repo=mock_repos["sub_repo"],
            package_repo=mock_repos["pkg_repo"],
        )
        win.txt_username.setText("hv_frozen")
        win.txt_password.setText("secret123")

        received_data = []
        win.login_success.connect(lambda data: received_data.append(data))

        win.handle_login()

        assert len(received_data) == 1
        member = received_data[0]["member"]
        assert member["package_name"] == "Gói Tập VIP 12 Tháng"
        assert member["package_name"] != "Chưa có gói tập"
        assert member["subscription_status"] == "FROZEN"
        assert member["status"] == "Đang bảo lưu"
        assert member["has_active_subscription"] is False
        assert member["freeze_start_date"] == "2026-06-01"
        assert member["freeze_end_date"] == "2026-06-15"


# ---------------------------------------------------------------------------
# 3. Tests for MemberPortalWindow Subscription & History Behaviors
# ---------------------------------------------------------------------------

class TestMemberPortalWindowFeatures:
    def test_member_portal_with_active_subscription(self):
        member_data = {
            "code": "HV001",
            "name": "Nguyễn Hoàng Nam",
            "phone": "0912345678",
            "package_name": "Gói Diamond 1 Năm",
            "qr_code": "GYM-QR-HV001",
            "has_active_subscription": True,
        }
        win = MemberPortalWindow(current_member=member_data)
        assert win.has_active_subscription() is True
        assert win.qr_code.isVisibleTo(win) or not win.qr_code.isHidden()
        assert win.btn_confirm.isEnabled() is True

    def test_member_portal_empty_state_without_active_subscription(self):
        member_data = {
            "code": "HV_EMPTY",
            "name": "Trần Thị Trống",
            "package_name": "Chưa có gói tập",
            "qr_code": "",
            "has_active_subscription": False,
        }
        win = MemberPortalWindow(current_member=member_data)
        assert win.has_active_subscription() is False
        assert win.qr_code.isHidden() is True
        assert win.btn_confirm.isEnabled() is False
        
        empty_title_lbl = win.findChild(QLabel, "empty_state_title")
        assert empty_title_lbl is not None
        assert empty_title_lbl.text() == "Bạn Chưa Có Gói Tập Nào"

    def test_member_portal_frozen_subscription_state(self):
        member_data = {
            "code": "HV_FROZEN",
            "name": "Phạm Bảo Lưu",
            "package_name": "Gói Tập VIP 12 Tháng",
            "status": "Đang bảo lưu",
            "subscription_status": "FROZEN",
            "freeze_start_date": "2026-06-01",
            "freeze_end_date": "2026-06-15",
            "qr_code": "GYM-QR-FRZ01",
            "has_active_subscription": False,
        }
        win = MemberPortalWindow(current_member=member_data)
        assert win.has_active_subscription() is False
        assert win.qr_code.isHidden() is True
        assert win.btn_confirm.isEnabled() is False
        assert "bảo lưu" in win.btn_confirm.text().lower()

        frozen_title = win.findChild(QLabel, "frozen_state_title")
        assert frozen_title is not None
        assert frozen_title.text() == "Gói Tập Đang Được Bảo Lưu"
        assert win.findChild(QLabel, "empty_state_title") is None

    def test_member_portal_loads_checkin_repository_logs(self):
        mock_checkin_repo = MagicMock(spec=CheckInRepository)
        mock_checkin_repo.get_logs_by_username.return_value = [
            {
                "check_in_id": 101,
                "check_in_at": "2026-11-28 08:30:00",
                "status": "SUCCESS",
                "denial_reason": None,
                "username": "HV002",
            },
            {
                "check_in_id": 102,
                "check_in_at": "2026-11-27 18:00:00",
                "status": "DENIED",
                "denial_reason": "Hết lượt tập",
                "username": "HV002",
            },
        ]

        member_data = {
            "code": "HV002",
            "username": "HV002",
            "name": "Vũ Minh Quân",
            "package_name": "Gói Standard",
            "qr_code": "GYM-QR-HV002",
            "has_active_subscription": True,
        }
        win = MemberPortalWindow(
            current_member=member_data,
            check_in_repo=mock_checkin_repo,
        )

        mock_checkin_repo.get_logs_by_username.assert_called_with("HV002")
        checkin_events = [e for e in win.workout_events if e["type"] == "CHECKIN"]
        assert len(checkin_events) == 2
        assert "Hợp lệ" in checkin_events[0]["detail"]
        assert "Từ chối (Hết lượt tập)" in checkin_events[1]["detail"]

    def test_member_portal_history_empty_when_no_db_records(self):
        """Strict rule: If it doesn't have info in database, DO NOT load mock data."""
        mock_checkin_repo = MagicMock(spec=CheckInRepository)
        mock_checkin_repo.get_logs_by_username.return_value = []
        mock_checkin_repo.execute_query.return_value = []

        member_data = {
            "code": "HV999",
            "username": "HV999",
            "name": "Hội Viên Chưa Có Lịch Sử",
            "package_name": "Gói Standard",
            "qr_code": "GYM-QR-HV999",
            "has_active_subscription": True,
        }
        win = MemberPortalWindow(
            current_member=member_data,
            check_in_repo=mock_checkin_repo,
        )

        assert win.workout_events == []
        assert win.history_table.rowCount() == 0
        assert win.history_table.isHidden() is True
        assert win.empty_history_widget.isHidden() is False

    def test_member_portal_loads_real_pt_sessions_from_db(self):
        mock_checkin_repo = MagicMock(spec=CheckInRepository)
        mock_checkin_repo.get_logs_by_username.return_value = []
        mock_checkin_repo.execute_query.return_value = [
            {
                "PTSessionId": "SES01",
                "SessionStartTime": datetime(2026, 11, 25, 14, 0),
                "SessionEndTime": datetime(2026, 11, 25, 15, 0),
                "Status": "Hoàn tất",
                "WorkoutNotes": "Tập cơ vai và tay trước",
                "pt_name": "Trần Thị Mai",
            }
        ]

        member_data = {
            "code": "HV888",
            "username": "HV888",
            "name": "Hội Viên Có Lịch PT",
            "has_active_subscription": True,
        }
        win = MemberPortalWindow(
            current_member=member_data,
            check_in_repo=mock_checkin_repo,
        )

        pt_events = [e for e in win.workout_events if e["type"] == "PT"]
        assert len(pt_events) == 1
        assert "Trần Thị Mai" in pt_events[0]["title"]
        assert "Tập cơ vai và tay trước" in pt_events[0]["detail"]


# ---------------------------------------------------------------------------
# 4. Tests for DesktopMainWindow Automatic Tab Data Refresh
# ---------------------------------------------------------------------------

class TestDesktopMainWindowTabRefresh:
    def test_switch_page_triggers_page_data_reload(self):
        win = DesktopMainWindow(current_user="Admin Test", role="ADMIN")

        page_members = win.pages["members"]
        page_checkin = win.pages["checkin"]
        page_packages = win.pages["packages"]

        page_members._load_members = MagicMock()
        page_checkin._load_today_logs = MagicMock()
        page_packages._load_packages = MagicMock()

        win.switch_page("members")
        page_members._load_members.assert_called_once()

        win.switch_page("checkin")
        page_checkin._load_today_logs.assert_called_once()

        win.switch_page("packages")
        page_packages._load_packages.assert_called_once()


# ---------------------------------------------------------------------------
# 5. Headless Application Launch Tests for AdminApp & MemberApp
# ---------------------------------------------------------------------------

class TestHeadlessAppLaunches:
    def test_admin_app_headless_launch_and_transition(self):
        admin_app = AdminApp()
        admin_app.start()
        assert admin_app.login_win is not None
        assert admin_app.login_win.role == "ADMIN"

        admin_app.show_main({"username": "AdminHeadless", "role": "ADMIN"})
        assert admin_app.main_win is not None
        assert isinstance(admin_app.main_win, DesktopMainWindow)

        admin_app.main_win.close()
        admin_app.login_win.close()

    def test_member_app_headless_launch_and_transition(self):
        member_app = MemberApp()
        member_app.start()
        assert member_app.login_win is not None
        assert member_app.login_win.role == "MEMBER"

        member_payload = {
            "username": "HV_HEADLESS",
            "role": "MEMBER",
            "member": {
                "code": "HV_HEADLESS",
                "name": "Test Member Headless",
                "package_name": "Gói Vip",
                "qr_code": "GYM-QR-TEST",
                "has_active_subscription": True,
            },
        }
        member_app.show_main(member_payload)
        assert member_app.main_win is not None
        assert isinstance(member_app.main_win, MemberPortalWindow)

        member_app.main_win.close()
        member_app.login_win.close()
