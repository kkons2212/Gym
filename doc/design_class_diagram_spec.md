# ĐẶC TẢ DESIGN CLASS DIAGRAM (LAYER 1 MODELS + LAYER 2 SERVICES)

> **Mục đích:** Tài liệu chuẩn bị sẵn đầy đủ **thuộc tính, phương thức và quan hệ** giữa **Layer 1 (`UI/models/`)** và **Layer 2 (`UI/services/`)** để bạn vẽ **Design Class Diagram** hoàn chỉnh (bao gồm cả phần `[Hiện có]` và `[Sẽ thêm]` từ `ui_ref/` + `init_mysql.sql`).
> - Bạn có thể dùng kết hợp file này cùng bảng lộ trình chi tiết ở [business_functions_inventory_and_roadmap.md](business_functions_inventory_and_roadmap.md).

---

## 1. LAYER 2 — TẦNG SERVICE / CONTROL (`UI/services/`)

> Quy ước ký hiệu trong bài vẽ:
> - **`[Hiện có]`**: Đã chạy trong mã nguồn hiện tại.
> - **`[Sẽ thêm]`**: Cần bổ sung khi đồng bộ hết nghiệp vụ từ `ui_ref/` xuống DB.
> - **`-> Data Model:`**: Chú thích rõ tính năng/hàm đó thuộc về **Lớp Data Model / Actor nào ở Layer 1 (`UI/models/`)**.

### 1.1. `MemberAccountService` *(Quản lý tài khoản & đăng ký hội viên)*
* **Phụ thuộc (Fields):** `user_repo`, `plan_repo`, `sub_repo`, `invoice_repo`, `noti_repo`, `db`
* **Methods:**
  * `+ validate_registration(full_name, phone, plan_id, payment_method, email, username, password, start_date) -> PackagePlan` `[Hiện có]` — *Data Model: `Member.validate_registration_fields()`, `Invoice.normalize_payment_method()`, `PackagePlan.is_available()`*
  * `+ validate_registration_inputs(...) -> Tuple` `[Hiện có]` — *Data Model: `Member`, `Invoice`, `PackagePlan`*
  * `+ register_member_with_package(...) -> Dict` `[Hiện có]` — *Data Model: `Admin.build_registration_bundle()` tạo `Member`, `MemberSubscription`, `Invoice`, `Notification`*
  * `+ update_member_profile(username, full_name, phone, email, gender) -> Dict` `[Hiện có]` — *Data Model: `User.update_profile()` (`Member` kế thừa `User`)*

### 1.2. `SubscriptionLifecycleService` *(Vòng đời thẻ & gói tập)*
* **Phụ thuộc:** `user_repo`, `plan_repo`, `sub_repo`, `invoice_repo`, `noti_repo`, `db`
* **Methods:**
  * `+ sync_due_freezes(as_of_date) -> int` `[Hiện có]` — *Data Model: `MemberSubscription`, `Notification.auto_unfrozen()`*
  * `+ freeze_subscription(subscription_id, freeze_start_date, freeze_end_date, reason, today) -> Dict` `[Hiện có]` — *Data Model: `Admin.freeze_member_subscription()`, `MemberSubscription.apply_freeze()`, `Notification.freeze_scheduled()`*
  * `+ cancel_subscription(subscription_id, reason) -> Dict` `[Hiện có]` — *Data Model: `Admin.cancel_member_subscription()`, `MemberSubscription.cancel()`, `Notification.cancelled()`*
  * `+ calculate_renew_or_upgrade_quote(subscription_id, mode, months, new_plan_id, today) -> Dict` `[Hiện có]` — *Data Model: `Admin.calculate_renew_or_upgrade_quote()`, `MemberSubscription.ensure_renewable_or_upgradable()`, `PackagePlan.calculate_renew_quote()` / `calculate_upgrade_quote()`*
  * `+ renew_or_upgrade_subscription(subscription_id, mode, payment_method, months, new_plan_id, admin_id, invoice_code, today) -> Dict` `[Hiện có]` — *Data Model: `MemberSubscription.apply_renew_or_upgrade()`, `Invoice.create_paid()`, `Notification.renewed_or_upgraded()`*
  * `+ assign_pt(subscription_id, pt_id, admin_id) -> Dict` `[Sẽ thêm]` — *Data Model: `Admin.assign_pt_to_subscription()`, `MemberSubscription.assign_pt()`, `PT`*

### 1.3. `CheckInService` *(Kiểm soát ra vào & điểm danh)*
* **Phụ thuộc:** `sub_repo`, `user_repo`, `plan_repo`, `check_in_repo`, `db`
* **Methods:**
  * `+ process_checkin(key, method, admin_id, target_date) -> Dict` `[Hiện có]` — *Data Model: `Admin.verify_member_checkin()`, `MemberSubscription.is_eligible_for_checkin()`, `CheckInLog.create_success()` / `create_denied()`*
  * `- _record_denial_log(subscription, user, reason, admin_id) -> str` `[Hiện có]` — *Data Model: `CheckInLog.create_denied()`*
  * `- _build_member_info(user, subscription) -> Dict` `[Hiện có]` — *Data Model: `User`, `MemberSubscription`, `PackagePlan`*
  * `- _classify_denial_code(subscription, reason) -> str` `[Hiện có]` — *Data Model: `MemberSubscription.classify_denial_code()`*
  * `+ override_checkin(username_or_phone, reason, admin_id) -> Dict` `[Sẽ thêm]` — *Data Model: `Admin.override_member_checkin()`, `CheckInLog.create_override()`*

### 1.4. `InvoiceService` *(Hóa đơn & Hoàn tiền)*
* **Phụ thuộc:** `invoice_repo`, `sub_repo`, `noti_repo`, `db`
* **Methods:**
  * `+ generate_invoice_code() -> str` `[Hiện có]` — *Data Model: `Invoice.generate_code()`*
  * `+ build_paid_invoice(...) -> Invoice` `[Hiện có]` — *Data Model: `Invoice.create_paid()`*
  * `+ create_with_cursor(cursor, invoice) -> None` `[Hiện có]` — *Data Model: `Invoice`*
  * `+ list_recent_invoices(limit) -> List[Invoice]` `[Sẽ thêm]` — *Data Model: `Invoice`*
  * `+ search_invoices(query, status, date_from, date_to) -> List[Invoice]` `[Sẽ thêm]` — *Data Model: `Invoice`*
  * `+ refund_invoice(invoice_id, refund_amount, refund_reason, admin_id) -> Dict` `[Sẽ thêm]` — *Data Model: `Admin.process_invoice_refund()`, `Invoice.can_refund()` / `apply_refund()`, `MemberSubscription.cancel()`, `Notification.refunded()`*

### 1.5. `VietQrService` *(Sinh mã QR thanh toán)*
* **Phụ thuộc:** cấu hình `settings` (`vietqr_*`)
* **Methods:**
  * `+ generate_qr_payment(amount, order_code) -> Tuple[bool, str]` `[Hiện có]` — *Data Model: Dịch vụ tích hợp ngoài (liên kết mã đơn từ `Invoice`)*
  * `- _generate_offline_qr(amount, order_code) -> str` `[Hiện có]` — *Data Model: Không gắn Entity (tiện ích hạ tầng)*

### 1.6. `WorkoutHistoryService` *(Lịch sử tập luyện Member Portal)*
* **Phụ thuộc:** `check_in_repo`, `pt_session_repo`
* **Methods:**
  * `+ get_workout_events(username, pt_name) -> List[Dict]` `[Hiện có]` — *Data Model: `CheckInLog`, `PtTrainingSession` (thuộc `Member`)*
  * `+ filter_events(events, filter_type) -> List[Dict]` `[Hiện có]` — *Data Model: `CheckInLog`, `PtTrainingSession`*

### 1.7. `PackagePlanService` *(Quản lý danh mục gói tập — thay cho `PackageCatalogService` mock)*
* **Phụ thuộc:** `plan_repo`, `db`
* **Methods:**
  * `+ list_packages(active_only) -> List[PackagePlan]` `[Hiện có qua mock]` — *Data Model: `PackagePlan`*
  * `+ get_package(plan_id) -> Optional[PackagePlan]` `[Hiện có qua mock]` — *Data Model: `PackagePlan`*
  * `+ create_plan(plan_id, name, price, duration_days, max_check_in_sessions, is_pt_included, total_pt_sessions, description) -> PackagePlan` `[Sẽ thêm]` — *Data Model: `PackagePlan.create_new()`*
  * `+ update_plan(plan_id, ...) -> PackagePlan` `[Sẽ thêm]` — *Data Model: `PackagePlan.update_details()`*
  * `+ toggle_plan_active(plan_id, is_active) -> bool` `[Sẽ thêm]` — *Data Model: `PackagePlan.activate()` / `deactivate()`*

### 1.8. `PtSchedulingService` *(Lịch rảnh PT & Ca tập 1-1 — thay cho `PtScheduleService` / `PtPortalService` mock)*
* **Phụ thuộc:** `pt_avail_repo`, `pt_session_repo`, `sub_repo`, `user_repo`, `noti_repo`, `db`
* **Methods:**
  * `+ get_weekly_schedule(pt_id, week_dates) -> List[PtTrainingSession]` `[Hiện có qua mock]` — *Data Model: `PtTrainingSession` (thuộc `PT`)*
  * `+ get_assigned_students(pt_id, keyword) -> List[Member]` `[Hiện có qua mock]` — *Data Model: `Member`, `MemberSubscription` (lọc theo `PT`)*
  * `+ register_availability(pt_id, available_date, start_time, end_time) -> PtAvailability` `[Sẽ thêm]` — *Data Model: `PT.validate_availability_slot()` / `create_availability_slot()`, `PtAvailability`*
  * `+ remove_availability(availability_id, pt_id) -> bool` `[Sẽ thêm]` — *Data Model: `PtAvailability.is_available()` / `release()`*
  * `+ book_session(member_id, pt_id, availability_id) -> PtTrainingSession` `[Sẽ thêm]` — *Data Model: `Member.book_pt_session()`, `MemberSubscription.consume_pt_session()`, `PtAvailability.book()`, `PtTrainingSession.create_booked()`, `Notification.pt_session_booked()`*
  * `+ cancel_booking(session_id, actor_id, now) -> Dict` *(luật hủy trước 2h)* `[Sẽ thêm]` — *Data Model: `Member.cancel_pt_session()`, `PtTrainingSession.can_cancel()` / `cancel()`, `PtAvailability.release()`, `Notification.pt_session_cancelled()`*
  * `+ reschedule_booking(session_id, new_availability_id, now) -> PtTrainingSession` `[Sẽ thêm]` — *Data Model: `Member.reschedule_pt_session()`, `PtTrainingSession.reschedule()`, `PtAvailability.release()` / `book()`, `Notification.pt_session_rescheduled()`*
  * `+ review_or_complete_session(session_id, status, workout_notes, actor_id) -> Dict` `[Sẽ thêm]` — *Data Model: `Admin.review_pt_session()` / `PT.complete_training_session()`, `PtTrainingSession.complete()` / `mark_absent()`*
  * `+ rate_session(session_id, member_id, rating_stars, review_comment) -> PtTrainingSession` `[Sẽ thêm]` — *Data Model: `Member.rate_pt_session()`, `PtTrainingSession.rate()`*

### 1.9. `BodyMetricService` *(Chỉ số thể hình InBody)*
* **Phụ thuộc:** `body_metric_repo`, `user_repo`, `pt_session_repo`, `db`
* **Methods:**
  * `+ record_body_metric(member_id, pt_id, weight_kg, height_cm, muscle_mass, body_fat, notes, session_id) -> MemberBodyMetric` `[Sẽ thêm]` — *Data Model: `PT.validate_inbody_metrics()` / `record_member_inbody()`, `MemberBodyMetric.record()` / `compute_bmi()`*
  * `+ get_inbody_timeline(username) -> List[MemberBodyMetric]` `[Sẽ thêm]` — *Data Model: `MemberBodyMetric` (thuộc `Member`)*

### 1.10. `StaffAccountService` *(Nhân sự & Phân quyền — thay cho `StaffDirectoryService` mock)*
* **Phụ thuộc:** `user_repo`, `db`
* **Methods:**
  * `+ list_staff() -> List[User]` `[Hiện có qua mock]` — *Data Model: `User` (`Admin`, `PT`), `Role`*
  * `+ create_staff(username, full_name, phone, email, role_id, password, actor_username) -> User` `[Sẽ thêm]` — *Data Model: `Admin.create_staff()`, `User` (`Admin` / `PT`), `Role`*
  * `+ update_staff_role(target_username, role_id, actor_username) -> User` `[Sẽ thêm]` — *Data Model: `Admin.update_staff_role()`, `User`, `Role`*
  * `+ lock_or_unlock_user(target_username, new_status, actor_username) -> bool` `[Sẽ thêm]` — *Data Model: `Admin.lock_user_account()` / `unlock_user_account()`, `User.set_status()`*

### 1.11. `NotificationService` & `ReportService` *(Thông báo & Báo cáo Dashboard BI)*
* **`NotificationService`** (`noti_repo`, `db`):
  * `+ get_user_notifications(username, unread_only) -> List[Notification]` `[Sẽ thêm]` — *Data Model: `Notification` (thuộc `User`)*
  * `+ mark_as_read(notification_id) -> bool` `[Sẽ thêm]` — *Data Model: `Notification.mark_as_read()`*
  * `+ mark_all_as_read(username) -> int` `[Sẽ thêm]` — *Data Model: `Notification.mark_as_read()`*
* **`ReportService`** (`invoice_repo`, `user_repo`, `check_in_repo`, `pt_session_repo`):
  * `+ get_dashboard_kpis() -> Dict` `[Hiện có qua mock]` — *Data Model: Tổng hợp từ `Invoice`, `User`, `CheckInLog`, `PtTrainingSession`*
  * `+ get_peak_checkin_hours() -> Tuple[List, List]` `[Hiện có qua mock]` — *Data Model: Tổng hợp từ `CheckInLog`*
  * `+ get_revenue_by_package() -> Tuple[List, List]` `[Hiện có qua mock]` — *Data Model: Tổng hợp từ `Invoice`, `MemberSubscription`, `PackagePlan`*
  * `+ export_report_excel(filepath) / export_report_pdf(filepath)` *(nếu đồng bộ nút xuất báo cáo)* `[Tùy chọn]` — *Data Model: Xuất dữ liệu từ `ReportService` (`Invoice`, `CheckInLog`, `Member`)*

---

## 2. BỔ SUNG NHỎ CHO LAYER 1 (`Admin` & `Member`) KHI VẼ SƠ ĐỒ ĐẦY ĐỦ

* **`Admin`** (`UI/models/admin.py`): thêm `+ create_staff(...)`, `+ update_staff_role(...)` để khớp với `StaffAccountService`.
* **`Member`** (`UI/models/member.py`): đã đủ `create_new()`, `update_profile()`, `book_pt_session()`, `cancel_pt_session()`, `reschedule_pt_session()`, `rate_pt_session()`.

---

## 3. SƠ ĐỒ CLASS DIAGRAM TỔNG QUAN (LAYER 1 + LAYER 2)

```mermaid
classDiagram
    direction TB

    class BaseModel {
        <<abstract>>
        +get_model_fields()
        +to_dict()
        +from_row(row)
    }

    class User {
        -_username: str
        -_role_id: str
        -_full_name: str
        -_phone: str
        -_email: str
        -_status: str
        +is_active()
        +verify_password(pw)
        +validate_phone()
        +update_profile(...)
    }

    class Admin {
        +build_registration_bundle(...)
        +calculate_renew_or_upgrade_quote(...)
        +freeze_member_subscription(...)
        +cancel_member_subscription(...)
        +verify_member_checkin(...)
        +process_invoice_refund(...)
        +override_member_checkin(...)
        +assign_pt_to_subscription(...)
        +lock_user_account(...)
        +unlock_user_account(...)
        +create_staff(...)
        +update_staff_role(...)
    }

    class Member {
        +create_new(...)
        +book_pt_session(...)
        +cancel_pt_session(...)
        +reschedule_pt_session(...)
        +rate_pt_session(...)
    }

    class PT {
        +validate_availability_slot(...)
        +validate_inbody_metrics(...)
        +complete_training_session(...)
    }

    class PackagePlan {
        -_plan_id: str
        -_name: str
        -_duration_days: int
        -_price: float
        -_is_active: int
        +is_available()
        +calculate_end_date(...)
        +calculate_renew_quote(...)
        +calculate_upgrade_quote(...)
    }

    class MemberSubscription {
        -_subscription_id: str
        -_username: str
        -_plan_id: str
        -_status: str
        +is_eligible_for_checkin()
        +apply_freeze(...)
        +cancel(...)
        +apply_renew_or_upgrade(...)
    }

    class Invoice {
        -_invoice_id: str
        -_total_amount: float
        -_payment_method: str
        -_status: str
        +generate_code()
        +create_paid(...)
        +can_refund(...)
        +apply_refund(...)
    }

    class CheckInLog {
        -_check_in_id: str
        -_status: str
        +is_success()
        +create_success(...)
        +create_denied(...)
        +create_override(...)
    }

    class Notification {
        -_notification_id: str
        -_title: str
        -_is_read: int
        +mark_as_read()
        +welcome(...)
        +cancelled(...)
    }

    class PtAvailability {
        -_availability_id: str
        -_is_booked: int
        +is_available()
        +book()
        +release()
    }

    class PtTrainingSession {
        -_pt_session_id: str
        -_status: str
        -_rating_stars: int
        +is_completed()
        +cancel(now)
        +reschedule(...)
        +rate(...)
    }

    class MemberBodyMetric {
        -_body_metric_id: str
        -_weight_kg: float
        -_height_cm: float
        -_bmi: float
        +calculate_bmi()
        +get_bmi_category()
    }

    BaseModel <|-- User
    User <|-- Admin
    User <|-- Member
    User <|-- PT
    BaseModel <|-- PackagePlan
    BaseModel <|-- MemberSubscription
    BaseModel <|-- Invoice
    BaseModel <|-- CheckInLog
    BaseModel <|-- Notification
    BaseModel <|-- PtAvailability
    BaseModel <|-- PtTrainingSession
    BaseModel <|-- MemberBodyMetric

    Member "1" -- "*" MemberSubscription : owns
    PackagePlan "1" -- "*" MemberSubscription : defines
    MemberSubscription "1" -- "*" Invoice : billed_by
    MemberSubscription "1" -- "*" CheckInLog : logs
    User "1" -- "*" Notification : receives
    PT "1" -- "*" PtAvailability : registers
    PT "1" -- "*" PtTrainingSession : teaches
    Member "1" -- "*" PtTrainingSession : books
    Member "1" -- "*" MemberBodyMetric : tracks

    class MemberAccountService {
        +validate_registration(...)
        +register_member_with_package(...)
        +update_member_profile(...)
    }
    class SubscriptionLifecycleService {
        +sync_due_freezes(...)
        +freeze_subscription(...)
        +cancel_subscription(...)
        +calculate_renew_or_upgrade_quote(...)
        +renew_or_upgrade_subscription(...)
        +assign_pt(...)
    }
    class CheckInService {
        +process_checkin(...)
        +override_checkin(...)
    }
    class InvoiceService {
        +generate_invoice_code()
        +refund_invoice(...)
    }
    class PtSchedulingService {
        +register_availability(...)
        +book_session(...)
        +cancel_booking(...)
        +reschedule_booking(...)
        +rate_session(...)
    }
    class BodyMetricService {
        +record_body_metric(...)
        +get_inbody_timeline(...)
    }
    class StaffAccountService {
        +create_staff(...)
        +update_staff_role(...)
        +lock_or_unlock_user(...)
    }
    class ReportService {
        +get_dashboard_kpis()
        +get_peak_checkin_hours()
        +get_revenue_by_package()
    }
    class NotificationService {
        +get_user_notifications(...)
        +mark_as_read(...)
    }

    MemberAccountService ..> Member
    MemberAccountService ..> Admin
    MemberAccountService ..> MemberSubscription
    MemberAccountService ..> Invoice
    SubscriptionLifecycleService ..> Admin
    SubscriptionLifecycleService ..> MemberSubscription
    SubscriptionLifecycleService ..> PackagePlan
    CheckInService ..> Admin
    CheckInService ..> CheckInLog
    CheckInService ..> MemberSubscription
    InvoiceService ..> Invoice
    PtSchedulingService ..> PtAvailability
    PtSchedulingService ..> PtTrainingSession
    BodyMetricService ..> PT
    BodyMetricService ..> MemberBodyMetric
    StaffAccountService ..> Admin
    NotificationService ..> Notification
```
