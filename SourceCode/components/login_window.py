"""
Reusable Login Window for Gym Management System.
Faithfully styled per Desktop/Views/LoginPage.xaml and Web/Components/Pages/Login.razor.
Dedicated for each independent role (Admin, Member, PT) without cross-portal jumping.
"""
import logging
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QPushButton, QCheckBox, QFrame, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from styles.color_tokens import (
    DIALOG_BG, BORDER_SUBTLE, TEXT_PRIMARY, TEXT_SECONDARY, 
    ACCENT_PRIMARY
)
from exceptions import DatabaseTransactionException
from models.member_subscription import MemberSubscription
from repositories.user_repository import UserRepository
from repositories.subscription_repository import SubscriptionRepository
from repositories.package_plan_repository import PackagePlanRepository
from services.portal_mock_services import PtScheduleService

logger = logging.getLogger(__name__)

ROLE_CONFIGS = {
    "ADMIN": {
        "title": "CỔNG QUẢN TRỊ VIÊN",
        "subtitle": "Đăng nhập để điều hành vận hành phòng tập",
        "tag": "ADMINISTRATION PORTAL",
        "color": ACCENT_PRIMARY,
    },
    "MEMBER": {
        "title": "CỔNG HỘI VIÊN THỂ THAO",
        "subtitle": "Đăng nhập để xem thẻ số, InBody và đặt lịch tập",
        "tag": "MEMBER SERVICES PORTAL",
        "color": "#10B981",
    },
    "PT": {
        "title": "CỔNG HUẤN LUYỆN VIÊN (PT)",
        "subtitle": "Đăng nhập để xem lịch dạy, học viên và chấm công",
        "tag": "TRAINER SERVICES PORTAL",
        "color": "#F59E0B",
    }
}

class LoginWindow(QMainWindow):
    login_success = pyqtSignal(dict)
    
    def __init__(
        self,
        role: str = "ADMIN",
        parent=None,
        user_repo=None,
        subscription_repo=None,
        package_repo=None,
        pt_schedule_service=None,
    ):
        super().__init__(parent)
        self.role = role.upper()
        self.cfg = ROLE_CONFIGS.get(self.role, ROLE_CONFIGS["ADMIN"])
        self._user_repo = user_repo
        self._subscription_repo = subscription_repo
        self._package_repo = package_repo
        self._pt_schedule_service = pt_schedule_service
        
        self.setWindowTitle(f"{self.cfg['title']} • Gym Management")
        self.setFixedSize(460, 500)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(36, 36, 36, 36)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        card = QFrame()
        card.setObjectName("cardFrame")
        card.setStyleSheet(f"""
            QFrame#cardFrame {{
                background-color: {DIALOG_BG};
                border: 1px solid {BORDER_SUBTLE};
                border-radius: 16px;
                padding: 24px;
            }}
        """)
        
        c_layout = QVBoxLayout(card)
        c_layout.setSpacing(16)
        
        # Header / Brand
        tag_lbl = QLabel(self.cfg["tag"])
        tag_lbl.setStyleSheet(f"color: {self.cfg['color']}; font-size: 11px; font-weight: bold; letter-spacing: 1px;")
        tag_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_layout.addWidget(tag_lbl)
        
        title_lbl = QLabel(self.cfg["title"])
        title_lbl.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 18px; font-weight: bold;")
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c_layout.addWidget(title_lbl)
        
        sub_lbl = QLabel(self.cfg["subtitle"])
        sub_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        sub_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub_lbl.setWordWrap(True)
        c_layout.addWidget(sub_lbl)
        
        # Inputs Form
        c_layout.addSpacing(10)
        
        c_layout.addWidget(QLabel("Tên đăng nhập / Số điện thoại / Email:"))
        self.txt_username = QLineEdit()
        self.txt_username.setFixedHeight(40)
        self.txt_username.setPlaceholderText("Nhập thông tin tài khoản...")
        c_layout.addWidget(self.txt_username)
        
        c_layout.addWidget(QLabel("Mật khẩu truy cập:"))
        self.txt_password = QLineEdit()
        self.txt_password.setFixedHeight(40)
        self.txt_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_password.setPlaceholderText("Nhập mật khẩu...")
        self.txt_password.returnPressed.connect(self.handle_login)
        c_layout.addWidget(self.txt_password)
        
        # Remember me
        self.chk_remember = QCheckBox("Ghi nhớ tài khoản trên thiết bị này")
        self.chk_remember.setChecked(True)
        c_layout.addWidget(self.chk_remember)
        
        # Login Button
        self.btn_login = QPushButton("ĐĂNG NHẬP")
        self.btn_login.setFixedHeight(42)
        self.btn_login.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_login.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.cfg['color']};
                color: #FFFFFF;
                font-weight: bold;
                border-radius: 8px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                opacity: 0.9;
            }}
        """)
        self.btn_login.clicked.connect(self.handle_login)
        c_layout.addWidget(self.btn_login)
        
        layout.addWidget(card)
        
    def handle_login(self):
        username = self.txt_username.text().strip()
        password = self.txt_password.text().strip()
        
        if not username or not password:
            QMessageBox.warning(self, "Lỗi Nhập Liệu", "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu!")
            return
            
        user_data = {"username": username, "role": self.role}
        
        if self.role == "MEMBER":
            user_repo = self._user_repo or UserRepository()
            sub_repo = self._subscription_repo or SubscriptionRepository()
            pkg_repo = self._package_repo or PackagePlanRepository()

            try:
                # 1. Look up the account by username through UserRepository.
                user = user_repo.find_by_username(username)
                if not user:
                    QMessageBox.warning(self, "Đăng Nhập Thất Bại", "Tên đăng nhập hoặc mật khẩu không chính xác!")
                    return

                # 2. Reject accounts that are not active.
                if user.get_status() != "ACTIVE":
                    QMessageBox.warning(self, "Tài Khoản Bị Khóa", "Tài khoản đã bị tạm khóa")
                    return

                # 3. Authenticate password (direct comparison or SHA-256)
                if not user_repo.authenticate(username, password):
                    QMessageBox.warning(self, "Đăng Nhập Thất Bại", "Tên đăng nhập hoặc mật khẩu không chính xác!")
                    return

                # 4. Sync scheduled freezes & fetch subscription
                if hasattr(sub_repo, "sync_scheduled_freezes"):
                    try:
                        sub_repo.sync_scheduled_freezes()
                    except Exception:
                        pass

                active_sub = sub_repo.find_active_by_username(
                    user.get_username()
                )
                if (
                    not active_sub
                    and hasattr(sub_repo, "find_latest_by_username")
                ):
                    candidate = sub_repo.find_latest_by_username(
                        user.get_username()
                    )
                    if isinstance(candidate, MemberSubscription):
                        active_sub = candidate
                package_name = "Chưa có gói tập"
                package_id = ""
                if active_sub and active_sub.plan_id:
                    package_id = active_sub.plan_id
                    try:
                        plan = pkg_repo.get_by_id(active_sub.plan_id)
                        if plan and plan.name:
                            package_name = plan.name
                        else:
                            package_name = active_sub.plan_id
                    except Exception:
                        package_name = active_sub.plan_id

                pt_name = "Chưa phân công"
                if active_sub and active_sub.assigned_pt_id:
                    pt_name = active_sub.assigned_pt_id
                    try:
                        pt_user = user_repo.find_by_username(active_sub.assigned_pt_id)
                        if pt_user and pt_user.full_name:
                            pt_name = pt_user.full_name
                    except Exception:
                        pass

                sessions_left = 0
                if active_sub:
                    if active_sub.remaining_pt_sessions is not None:
                        sessions_left = active_sub.remaining_pt_sessions
                    elif active_sub.remaining_check_in_sessions is not None:
                        sessions_left = active_sub.remaining_check_in_sessions

                if user.get_status() != "ACTIVE":
                    member_status = "Tạm khóa"
                elif active_sub and active_sub.status == "FROZEN":
                    member_status = "Đang bảo lưu"
                elif active_sub and active_sub.status == "EXPIRED":
                    member_status = "Hết hạn"
                elif active_sub and active_sub.status == "CANCELLED":
                    member_status = "Đã hủy"
                else:
                    member_status = "Đang hoạt động"

                sub_status = active_sub.status if active_sub else ""
                freeze_start = (
                    str(active_sub.freeze_start_date)
                    if active_sub and active_sub.freeze_start_date
                    else ""
                )
                freeze_end = (
                    str(active_sub.freeze_end_date)
                    if active_sub and active_sub.freeze_end_date
                    else ""
                )

                # 5. Construct member dict
                member_dict = {
                    "code": user.get_username(),
                    "name": user.get_full_name() or user.get_username(),
                    "username": user.get_username(),
                    "phone": user.get_phone() or "",
                    "email": user.get_email() or "",
                    "status": member_status,
                    "subscription_status": sub_status,
                    "freeze_start_date": freeze_start,
                    "freeze_end_date": freeze_end,
                    "package_name": package_name,
                    "package_id": package_id,
                    "start_date": str(active_sub.start_date) if active_sub and active_sub.start_date else "--",
                    "expiry_date": str(active_sub.end_date) if active_sub and active_sub.end_date else "--",
                    "sessions_left": sessions_left,
                    "remaining_checkins": active_sub.remaining_check_in_sessions if active_sub else 0,
                    "remaining_pt": active_sub.remaining_pt_sessions if active_sub else 0,
                    "pt_assigned": pt_name,
                    "qr_code": active_sub.qr_code if active_sub and active_sub.qr_code else "",
                    "subscription_id": active_sub.subscription_id if active_sub else "",
                    "has_active_subscription": bool(active_sub and active_sub.status == "ACTIVE"),
                    "weight": 70.0,
                    "height": 175,
                    "body_fat": 18.0,
                    "muscle_mass": 32.0,
                    "bmi": 22.9,
                    "avatar": "Assets/Square150x150Logo.scale-200.png",
                }
                user_data["member"] = member_dict

            except DatabaseTransactionException:
                QMessageBox.critical(
                    self,
                    "Lỗi Kết Nối CSDL",
                    "Không thể kết nối đến máy chủ CSDL. Vui lòng kiểm tra Docker hoặc MySQL server",
                )
                return
            except Exception as err:
                if "mysql" in type(err).__module__.lower() or "database" in type(err).__name__.lower():
                    QMessageBox.critical(
                        self,
                        "Lỗi Kết Nối CSDL",
                        "Không thể kết nối đến máy chủ CSDL. Vui lòng kiểm tra Docker hoặc MySQL server",
                    )
                    return
                raise

        elif self.role == "PT":
            pt_service = self._pt_schedule_service or PtScheduleService()
            trainers = pt_service.list_trainers()
            found = next(
                (
                    pt
                    for pt in trainers
                    if username.lower() in pt["name"].lower()
                    or username.lower() in pt["id"].lower()
                ),
                None,
            )
            user_data["pt"] = found or (trainers[0] if trainers else {})
            
        self.login_success.emit(user_data)
        self.close()
