# TRÍCH XUẤT CHI TIẾT CLASS DIAGRAM (13 LỚP)

> **Nguồn:** Trích xuất đầy đủ 100% các lớp, thuộc tính (fields), phương thức (methods) và quan hệ từ sơ đồ Class Diagram trong ảnh.

---

## 1. `Tài khoản (User)`
* **Kế thừa:** Lớp cha của `Quản trị viên (admin)`, `Hội viên (member)`, `Huấn luyện viên (PT)`.
* **Fields:**
  * `+UserName : string`
  * `+PasswordHash : string`
  * `+RoleId : string`
  * `+Status : string`
  * `+FullName : string`
  * `+Phone : string`
  * `+Email : string`
  * `+Gender : byte`
  * `+CreatedAt : date`
* **Methods:**
  * `+is_active() : boolean`
  * `+verify_password() : boolean`
  * `+validate_phone() : boolean`
  * `+normalize_and_validate_phone() : boolean`
  * `+validate_optional_email() : boolean`
  * `+validate_full_name() : boolean`
  * `+update_profile() : boolean`

---

## 2. `Role`
* **Fields:**
  * `-role_id : string`
  * `-role_name : string`
* **Methods:** *(Không có)*

---

## 3. `Quản trị viên (admin)`
* **Kế thừa:** `Tài khoản (User)`
* **Fields:** *(Kế thừa từ `User`)*
* **Methods:**
  * `+build_registration_bundle()`
  * `+calculate_renew_or_upgrade_quote()`
  * `+cancel_member_subscription()`
  * `+verify_member_checkin()`
  * `+process_invoice_refund()`
  * `+override_member_checkin()`
  * `+assign_pt_to_subscription()`
  * `+unlock_user_account()`
  * `+review_pt_session()`
  * `+create_staff()`
  * `+update_staff_role()`
  * `+lock_or_unlock_user()`

---

## 4. `Hội viên (member)`
* **Kế thừa:** `Tài khoản (User)`
* **Fields:** *(Kế thừa từ `User`)*
* **Methods:**
  * `+getWorkoutHistory()`
  * `+update_member_profile()`
  * `+register_member_with_package()`
  * `+validate_registration_fields()`
  * `+validate_inbody_metrics()`
  * `+complete_training_session()`
  * `+create_availability_slot()`
  * `+record_member_inbody()`
  * `+book_session()`
  * `+cancel_booking()`

---

## 5. `Huấn luyện viên (PT)`
* **Kế thừa:** `Tài khoản (User)`
* **Fields:** *(Kế thừa từ `User`)*
* **Methods:**
  * `+validate_availability_slot()`
  * `+validate_inbody_metrics()`
  * `+complete_training_session()`
  * `+create_availability_slot()`
  * `+record_member_inbody()`
  * `+remove_availability()`

---

## 6. `Hóa đơn (Invoice)`
* **Fields:**
  * `+InvoiceId : string`
  * `+PaidAt : Date`
  * `+PaymentMethod : string`
  * `+Status : string`
  * `+InvoiceCode : string`
  * `+TransactionType : string`
  * `+RefundAmount : decimal`
  * `+RefundReason : string`
  * `+CreateByAdminId : string`
  * `+UserName : string`
  * `+SubscriptionId : string`
  * `+CreatedByAdminId : string`
* **Methods:**
  * `+generate_code()`
  * `+normalize_payment_method()`
  * `+validate_invoice_code()`
  * `+create_paid()`
  * `+can_refund()`
  * `+apply_refund()`
  * `+list_recent_invoices()`
  * `+search_invoices()`

---

## 7. `Gói tập (PackagePlan)`
* **Fields:**
  * `+PlanId : string`
  * `+Name : string`
  * `+IsPtIncluded : byte`
  * `+Description : string`
  * `+IsActive : string`
  * `+DurationDays : int`
  * `+MaxCheckInSessions : int`
  * `+Price : decimal`
  * `+TotalPtSessions : int`
* **Methods:**
  * `+is_available() : boolean`
  * `+calculate_end_date() : string`
  * `+calculate_renew_quote()`
  * `+calculate_upgrade_quote()`
  * `+create_new()`
  * `+activate()`
  * `+deactivate()`
  * `+list_packages()`
  * `+get_package()`
  * `+update_plan()`

---

## 8. `Đăng Ký Gói (MemberSubscription)`
* **Fields:**
  * `+PlanId : string`
  * `+StartDate : date`
  * `+EndDate : date`
  * `+RemainingCheckInSessions : int`
  * `+Status : string`
  * `+UserName : string`
  * `+SubscriptionId : string`
  * `-QrCode : string`
  * `+RemainingPtSessions : int`
  * `+FreezeStartDate : date`
  * `+FreezeEndDate : date`
  * `+AssignedPtId : string`
  * `+PTSessionId : string`
  * `+created_at : date`
* **Methods:**
  * `+is_eligible_for_checkin()`
  * `+create_for_plan()`
  * `+apply_freeze()`
  * `+cancel()`
  * `+ensure_renewable_or_upgradable()`
  * `+apply_renew_or_upgrade()`
  * `+classify_denial_code()`
  * `+assign_pt()`
  * `+consume_pt_session()`
  * `+refund_pt_session()`

---

## 9. `Điểm danh (CheckInLog)`
* **Fields:**
  * `+CheckInId : string`
  * `+check_in_at : date`
  * `+Status : string`
  * `+DenialReason : string`
  * `+SubscriptionId : string`
  * `+VerifiedByAdminId : string`
  * `+UserName : string`
* **Methods:**
  * `+is_success()`
  * `+create_success()`
  * `+create_denied()`
  * `+create_override()`
  * `+process_checkin()`
  * `+override_checkin()`

---

## 10. `Thông báo người dùng (Notification)`
* **Fields:**
  * `+NotificationId : string`
  * `+Title : string`
  * `+Message : string`
  * `+IsRead : boolean`
  * `+CreatedAt : date`
  * `+UserName : string`
* **Methods:**
  * `+format_date_vn()`
  * `+welcome()`
  * `+auto_unfrozen()`
  * `+freeze_scheduled()`
  * `+cancelled()`
  * `+renewed_or_upgraded()`
  * `+mark_as_read()`
  * `+is_unread()`
  * `+refunded()`
  * `+pt_session_booked()`
  * `+pt_session_cancelled()`
  * `+pt_session_rescheduled()`
  * `+get_user_notifications()`

---

## 11. `Chỉ số cơ thể (MemberBodyMetric)`
* **Fields:**
  * `+BodyMetricId : string`
  * `+MeasuredAt : date`
  * `+WeightKg : decimal`
  * `+HeightCm : decimal`
  * `+BodyFatPercentage : decimal`
  * `+SkeletalMuscleMass : decimal`
  * `+Bmi : decimal`
  * `+UserName : string`
  * `+Notes : string`
  * `+measured_at : string`
  * `+PTSessionId : string`
  * `+RecordedByPtId : string`
* **Methods:**
  * `+calculate_bmi()`
  * `+compute_bmi()`
  * `+get_bmi_category()`
  * `+record()`
  * `+record_body_metric()`
  * `+get_inbody_timeline()`

---

## 12. `Lịch tập (PTTrainingSession)`
* **Fields:**
  * `+PTSessionId : string`
  * `+SessionStartTime : date`
  * `+Status : string`
  * `+CompletedAt : date`
  * `+MemberId : string`
  * `+PtId : string`
  * `+SessionEndTime : date`
  * `+WorkoutNotes : string`
  * `+RatingStars : int`
  * `+ReviewComment : string`
  * `+AvailabilityId : string`
* **Methods:**
  * `+cancel()`
  * `+complete()`
  * `+create_booked()`
  * `+is_completed()`
  * `+mark_absent()`
  * `+rating_stars()`
  * `+reschedule()`
  * `+get_workout_events()`
  * `+get_weekly_schedule()`
  * `+get_assigned_students()`
  * `+review_pt_session()`
  * `+complete_training_session()`

---

## 13. `Lịch trình PT (PTAvailability)`
* **Fields:**
  * `+AvailabilityId : string`
  * `+AvailableDate : date`
  * `+StartTime : TimeOnly`
  * `+IsBooked : byte`
  * `+PtId : string`
  * `+EndTime : TimeOnly`
* **Methods:**
  * `+is_available()`
  * `+validate_time_range()`
  * `+format_time_range()`
  * `+book()`
  * `+release()`

---

## 14. TỔNG HỢP QUAN HỆ TRONG SƠ ĐỒ

* **Kế thừa (`Generalization`):** `Admin`, `Member`, `PT` kế thừa `User`.
* **Liên kết & Sở hữu:**
  * `User (1)` — `(1) Role`
  * `Admin (1)` — `(*) Invoice` *(lập)*
  * `Member (1)` — `(*) Invoice` *(thanh toán)*
  * `Invoice (*)` — `(1) MemberSubscription` *(Thanh toán cho)*
  * `PackagePlan (1)` o— `(*) MemberSubscription` *(Thuộc về)*
  * `Member (1)` ◆— `(*) MemberSubscription` *(Sở hữu)*
  * `MemberSubscription (1)` ◆— `(*) CheckInLog` *(sử dụng gói)*
  * `Member (1)` — `(*) CheckInLog` *(thực hiện)*
  * `Admin (1)` — `(*) CheckInLog` *(xác nhận)*
  * `Member (1)` — `(*) Notification` *(Thông báo)*
  * `Member (1)` ◆— `(*) MemberBodyMetric` *(theo dõi)*
  * `PT (1)` — `(*) Member` *(phụ trách)*
  * `Member (1)` — `(*) PTTrainingSession` *(đặt)*
  * `PT (1)` — `(*) PTTrainingSession` *(dạy)*
  * `PT (1)` ◆— `(*) PTAvailability` *(đăng ký)*
  * `PTTrainingSession (0..1)` — `(0..1) PTAvailability` *(khớp vào ca rảnh)*
