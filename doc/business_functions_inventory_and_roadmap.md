# DANH MỤC HÀM NGHIỆP VỤ: HIỆN TẠI & PHẦN CẦN BỔ SUNG (THEO KIẾN TRÚC OOP)

> **Phạm vi tài liệu:**
> - **Hiện có (Current):** Kiểm kê trực tiếp từ `UI/models/`, `UI/services/`, `UI/repositories/` (sau khi hoàn tất tái cấu trúc OOP 5 phần).
> - **Sẽ thêm (To-Do Backend Only):** Các nghiệp vụ từ `ui_ref/UI_CATALOG.md` và `init_mysql.sql` chưa được nối xuống MySQL thật, được thiết kế theo đúng chuẩn OOP của dự án (**luật nghiệp vụ đặt trong Entity/Actor Models, SQL đặt trong Repositories, Transaction đặt trong Services** — không đụng UI).

---

## PHẦN 1: TẦNG ENTITY & ACTOR MODELS (`UI/models/`)

> Tất cả các lớp dưới đây (trừ `BaseModel`) đều đã có thuộc tính private `_<field>`, `@property`/`.setter` có validation và cặp `get_<field>()`/`set_<field>()`.

| Lớp | File | Hàm nghiệp vụ **HIỆN CÓ** | Hàm nghiệp vụ **SẼ THÊM** (Từ `ui_ref` & `init_mysql.sql`) |
| :--- | :--- | :--- | :--- |
| **`BaseModel`** | `UI/models/base_model.py` | `get_model_fields()`, `to_dict()`, `from_row()`, `_from_row()`, 9 hàm `_validate_*` | *(Không cần thêm)* |
| **`User`** | `UI/models/user.py` | `from_row()` *(trả về `Admin`/`Member`/`PT`)*, `is_active()`, `verify_password()`, `validate_phone()`, `normalize_and_validate_phone()`, `validate_optional_email()`, `validate_full_name()`, `update_profile()` | *(Đã đủ cho thực thể nền)* |
| **`Admin`** | `UI/models/admin.py` | `build_registration_bundle()`, `calculate_renew_or_upgrade_quote()`, `freeze_member_subscription()`, `cancel_member_subscription()`, `verify_member_checkin()` | • `process_invoice_refund(invoice, subscription, amount, reason)`<br>• `override_member_checkin(subscription, member_user, reason)`<br>• `assign_pt_to_subscription(subscription, pt_user)`<br>• `lock_user_account(target_user)` / `unlock_user_account(target_user)` *(chặn khóa SuperAdmin & tự khóa chính mình)*<br>• `review_pt_session(session, status, notes)` |
| **`Member`** | `UI/models/member.py` | `validate_registration_fields()`, `create_new()` *(+ kế thừa `User`)* | • `book_pt_session(subscription, pt, availability)`<br>• `cancel_pt_session(session, availability, now)`<br>• `reschedule_pt_session(session, old_avail, new_avail, now)`<br>• `rate_pt_session(session, stars, comment)` |
| **`PT`** | `UI/models/pt.py` | `validate_availability_slot()`, `validate_inbody_metrics()`, `complete_training_session()` | • `create_availability_slot(...)` *(factory trả về `PtAvailability`)*<br>• `record_member_inbody(...)` *(factory trả về `MemberBodyMetric`)* |
| **`Role`** | `UI/models/role.py` | Chỉ có `get_*`/`set_*` | *(Không cần thêm — bảng enum tham chiếu)* |
| **`PackagePlan`** | `UI/models/package_plan.py` | `is_available()`, `calculate_end_date()`, `calculate_renew_quote()`, `calculate_upgrade_quote()` | • `PackagePlan.create_new(...)` *(factory)*<br>• `update_details(...)`<br>• `activate()` / `deactivate()` |
| **`MemberSubscription`** | `UI/models/member_subscription.py` | `is_eligible_for_checkin()`, `create_for_plan()`, `apply_freeze()`, `cancel()`, `ensure_renewable_or_upgradable()`, `apply_renew_or_upgrade()`, `classify_denial_code()` | • `assign_pt(pt_id)`<br>• `consume_pt_session()`<br>• `refund_pt_session()` |
| **`Invoice`** | `UI/models/invoice.py` | `generate_code()`, `normalize_payment_method()`, `validate_invoice_code()`, `create_paid()` *(kèm Zero POS rule)* | • `can_refund(amount)`<br>• `apply_refund(amount, reason)` *(chuyển `REFUNDED`, kiểm tra `0 < amount <= total_amount`)* |
| **`CheckInLog`** | `UI/models/check_in_log.py` | `is_success()`, `create_success()`, `create_denied()` | • `create_override(username, subscription_id, admin_id, reason)` *(check-in ngoại lệ)* |
| **`Notification`** | `UI/models/notification.py` | `format_date_vn()`, `welcome()`, `auto_unfrozen()`, `freeze_scheduled()`, `cancelled()`, `renewed_or_upgraded()` | • `mark_as_read()` / `is_unread()`<br>• `refunded(...)`, `pt_session_booked(...)`, `pt_session_cancelled(...)`, `pt_session_rescheduled(...)` |
| **`PtAvailability`** | `UI/models/pt_availability.py` | `is_available()`, `validate_time_range()`, `format_time_range()` | • `book()` *(kiểm tra `is_Booked == 0` -> `1`)*<br>• `release()` *(trả về `is_Booked = 0`)* |
| **`PtTrainingSession`** | `UI/models/pt_training_session.py` | `is_completed()` *(+ validate `rating_stars` 1–5)* | • `create_booked(member_id, pt_id, availability)`<br>• `can_cancel(now)` / `cancel(now)` *(luật hủy trước 2 tiếng)*<br>• `reschedule(new_availability, now)`<br>• `complete(notes, completed_at)` / `mark_absent(status, notes)`<br>• `rate(stars, comment)` |
| **`MemberBodyMetric`** | `UI/models/member_body_metric.py` | `calculate_bmi()`, `compute_bmi()`, `get_bmi_category()`, `from_mock_member()` | • `MemberBodyMetric.record(...)` *(factory chuẩn hóa chỉ số InBody)* |

---

## PHẦN 2: TẦNG SERVICE — ĐIỀU PHỐI TRANSACTION (`UI/services/`)

| Service | File | Hàm **HIỆN CÓ** | Hàm **SẼ THÊM** (Chỉ điều phối DB/Repo, logic gọi Model) |
| :--- | :--- | :--- | :--- |
| **`MemberAccountService`** | `UI/services/member_account_service.py` | `validate_registration()`, `validate_registration_inputs()`, `register_member_with_package()`, `update_member_profile()` | *(Đã đủ cho hội viên)* |
| **`SubscriptionLifecycleService`** | `UI/services/subscription_lifecycle_service.py` | `sync_due_freezes()`, `freeze_subscription()`, `cancel_subscription()`, `calculate_renew_or_upgrade_quote()`, `renew_or_upgrade_subscription()` | • `assign_pt(subscription_id, pt_id, admin_id)` |
| **`CheckInService`** | `UI/services/checkin_service.py` | `process_checkin()`, `_record_denial_log()`, `_build_member_info()`, `_classify_denial_code()` | • `override_checkin(username_or_phone, reason, admin_id)` |
| **`InvoiceService`** | `UI/services/invoice_service.py` | `generate_invoice_code()`, `build_paid_invoice()`, `create_with_cursor()` | • `refund_invoice(invoice_id, refund_amount, refund_reason, admin_id)` *(thay thế `InvoiceHistoryService` mock)*<br>• `list_recent_invoices()` / `search_invoices(...)` |
| **`VietQrService`** | `UI/services/vietqr_service.py` | `generate_qr_payment()`, `_generate_offline_qr()` | *(Đã đủ)* |
| **`WorkoutHistoryService`** | `UI/services/workout_history_service.py` | `get_workout_events()`, `filter_events()` | *(Đã đủ cho phần lịch sử đọc DB)* |
| **`PackagePlanService`** *(Mới / Thay mock)* | *(Hiện là `PackageCatalogService` mock)* | `list_packages()`, `get_package()` *(trong `portal_mock_services.py`)* | • `create_plan(...)`, `update_plan(...)`, `toggle_plan_active(plan_id, is_active)` |
| **`PtSchedulingService`** *(Mới / Thay mock)* | *(Hiện là `PtScheduleService` & `PtPortalService` mock)* | Các hàm đọc/sửa trên `MockPtScheduleRepository` & `MockPtPortalRepository` | • `register_availability(pt_id, date, start_time, end_time)`<br>• `remove_availability(availability_id)`<br>• `book_session(member_id, pt_id, availability_id)`<br>• `cancel_booking(session_id, actor_id, now)`<br>• `reschedule_booking(session_id, new_availability_id, now)`<br>• `review_or_complete_session(session_id, status, notes, actor_id)`<br>• `rate_session(session_id, member_id, rating_stars, review_comment)` |
| **`BodyMetricService`** *(Mới)* | *(Chưa có file riêng)* | *(Đang xử lý cục bộ qua `PT.validate_inbody_metrics` & `PtPortalPresenter`)* | • `record_body_metric(...)` *(lưu bảng `MemberBodyMetric`)*<br>• `get_inbody_timeline(username)` |
| **`StaffAccountService`** *(Mới / Thay mock)* | *(Hiện là `StaffDirectoryService` mock)* | `list_staff()`, `create_staff()`, `toggle_staff_status()` *(trong `portal_mock_services.py`)* | • `create_staff(...)` *(lưu bảng `User`)*<br>• `update_staff_role(...)`<br>• `lock_or_unlock_user(target_username, new_status, actor_username)` |
| **`NotificationService`** *(Mới)* | *(Chưa có)* | *(Mới chỉ tạo thông báo trong transaction của `MemberAccountService` / `SubscriptionLifecycleService`)* | • `get_user_notifications(username, unread_only)`<br>• `mark_as_read(notification_id)`<br>• `mark_all_as_read(username)` |
| **`ReportService`** *(Mới / Thay mock)* | *(Hiện là `DashboardReportService` mock)* | `get_kpi_cards()`, `get_peak_hours_chart_data()`, `get_revenue_breakdown_chart_data()`, `get_operational_summary()` | • Truy vấn tổng hợp thật từ MySQL: `get_dashboard_kpis()`, `get_peak_checkin_hours()`, `get_revenue_by_package()` |

---

## PHẦN 3: TẦNG REPOSITORY — TRUY VẤN MYSQL (`UI/repositories/`)

| Repository | File | Hàm **HIỆN CÓ** (MySQL thật) | Hàm **SẼ THÊM** (Thay thế các `Mock*Repository`) |
| :--- | :--- | :--- | :--- |
| **`BaseRepository`** | `base_repository.py` | `get_by_id()`, `get_all()`, `execute_query()`, `execute_scalar()`, `execute_with_cursor()` | *(Đã đủ)* |
| **`UserRepository`** | `user_repository.py` | `create_with_cursor()`, `find_by_username()`, `authenticate()`, `find_by_phone()`, `find_by_phone_or_username()`, `get_all_members()`, `update_profile_with_cursor()` | • `get_staff_accounts()`<br>• `update_role_and_status_with_cursor()` |
| **`PackagePlanRepository`** | `package_plan_repository.py` | `get_active_plans()`, `get_by_id()` | • `create_with_cursor()`<br>• `update_with_cursor()`<br>• `set_active_status_with_cursor()` |
| **`SubscriptionRepository`** | `subscription_repository.py` | `create_with_cursor()`, `find_by_qrcode()`, `find_active_by_username()`, `find_latest_by_username()`, `get_member_summaries()`, `decrement_sessions()`, `decrement_sessions_with_cursor()`, `freeze_with_cursor()`, `cancel_with_cursor()`, `renew_or_upgrade_with_cursor()`, `sync_scheduled_freezes()` | • `assign_pt_with_cursor()`<br>• `adjust_pt_sessions_with_cursor()` |
| **`InvoiceRepository`** | `invoice_repository.py` | `create_with_cursor()`, `get_by_id()`, `get_all()`, `get_recent_invoices()` | • `refund_with_cursor()`<br>• `search_invoices()` |
| **`CheckInRepository`** | `check_in_repository.py` | `create()`, `create_with_cursor()`, `get_today_logs()`, `get_logs_by_username()` | • `get_hourly_checkin_counts()` *(phục vụ `ReportService`)* |
| **`NotificationRepository`** | `notification_repository.py` | `create_with_cursor()` | • `get_by_username()`<br>• `mark_read_with_cursor()`<br>• `mark_all_read_with_cursor()` |
| **`PtSessionRepository`** | `pt_session_repository.py` | `get_sessions_by_member()` | • `create_with_cursor()`<br>• `get_sessions_by_pt()`<br>• `update_status_with_cursor()`<br>• `reschedule_with_cursor()`<br>• `rate_session_with_cursor()` |
| **`PtAvailabilityRepository`** *(Mới)* | *(Chưa có file riêng; hiện là `MockPtPortalRepository`)* | *(Mock trong `mock_portal_repositories.py`)* | • `create_with_cursor()`, `delete_unbooked_with_cursor()`, `get_available_slots()`, `set_booked_with_cursor()` |
| **`MemberBodyMetricRepository`** *(Mới)* | *(Chưa có file riêng)* | *(Mock trong `mock_portal_repositories.py`)* | • `create_with_cursor()`, `get_history_by_username()` |

---

## TỔNG KẾT NHANH

1. **Đã chạy thật với MySQL:** Đăng nhập/phân quyền (`User`/`Admin`/`Member`/`PT`), Đăng ký mới, Cập nhật hồ sơ, Gia hạn/Nâng cấp, Bảo lưu/Tự mở lại, Hủy gói, Check-in QR/Thủ công, Sinh mã VietQR, Lịch sử check-in & PT trên Member Portal.
2. **Phần sẽ bổ sung (chỉ ở tầng Models + Repositories + Services, không sửa UI):**
   - **7 nhóm nghiệp vụ:** Hoàn tiền hóa đơn thật (`Invoice`), CRUD Gói tập (`PackagePlan`), Check-in ngoại lệ (`CheckInLog`), Vòng đời lịch PT & Đánh giá (`PtAvailability`, `PtTrainingSession`), Chỉ số InBody (`MemberBodyMetric`), Quản lý nhân sự & Khóa tài khoản (`Admin`/`User`), Thông báo & Thống kê Dashboard (`Notification`, `ReportService`).
