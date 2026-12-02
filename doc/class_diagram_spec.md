# ĐẶC TẢ CLASS DIAGRAM

> Tài liệu đặc tả chi tiết toàn bộ **13 lớp** trích xuất từ [class_diagram_extracted.md](class_diagram_extracted.md), trình bày theo đúng mẫu chuẩn [xample.docx](xample.docx) và sắp xếp theo thứ tự 1–13.

---

## 1. Tài khoản (User)

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `UserName` | `string` | Tên đăng nhập / mã định danh duy nhất của tài khoản |
| 2 | `PasswordHash` | `string` | Mật khẩu đã băm (hoặc chuỗi mật khẩu xác thực) |
| 3 | `RoleId` | `string` | Mã vai trò người dùng (`ADMIN`, `MEMBER`, `PT`) |
| 4 | `Status` | `string` | Trạng thái tài khoản (`ACTIVE`, `LOCKED`, `INACTIVE`) |
| 5 | `FullName` | `string` | Họ và tên đầy đủ |
| 6 | `Phone` | `string` | Số điện thoại liên hệ (duy nhất) |
| 7 | `Email` | `string` | Địa chỉ email |
| 8 | `Gender` | `byte` | Giới tính (`1`: Nam, `0`: Nữ) |
| 9 | `CreatedAt` | `date` | Ngày tạo tài khoản |

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `is_active()` | Kiểm tra tài khoản có đang ở trạng thái hoạt động hay không |
| 2 | `verify_password()` | Xác thực mật khẩu đăng nhập khớp với `PasswordHash` |
| 3 | `validate_phone()` | Kiểm tra và chuẩn hóa số điện thoại của tài khoản |
| 4 | `normalize_and_validate_phone()` | Chuẩn hóa đầu số (`+84` $\rightarrow$ `0`) và kiểm tra định dạng SĐT 10 số Việt Nam |
| 5 | `validate_optional_email()` | Kiểm tra tính hợp lệ của địa chỉ email (cho phép để trống) |
| 6 | `validate_full_name()` | Kiểm tra họ và tên hợp lệ (không rỗng, đúng giới hạn độ dài) |
| 7 | `update_profile()` | Cập nhật thông tin hồ sơ cá nhân của người dùng |

---

## 2. Quản trị viên (admin)

> Kế thừa toàn bộ thuộc tính từ lớp **Tài khoản (User)**.

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `build_registration_bundle()` | Khởi tạo bộ thực thể đăng ký hội viên mới (`Member`, `MemberSubscription`, `Invoice`, `Notification`) |
| 2 | `calculate_renew_or_upgrade_quote()` | Tính toán báo giá gia hạn hoặc nâng cấp gói tập cho hội viên |
| 3 | `cancel_member_subscription()` | Hủy gói đăng ký tập của hội viên kèm lý do |
| 4 | `verify_member_checkin()` | Xác thực điều kiện hợp lệ và xử lý check-in cho hội viên |
| 5 | `process_invoice_refund()` | Xử lý hoàn tiền hóa đơn và thu hồi gói tập tương ứng |
| 6 | `override_member_checkin()` | Cho phép check-in ngoại lệ (thủ công) khi quên thẻ hoặc sự cố cổng |
| 7 | `assign_pt_to_subscription()` | Phân công huấn luyện viên (PT) phụ trách gói tập của hội viên |
| 8 | `unlock_user_account()` | Mở khóa tài khoản người dùng đang bị khóa |
| 9 | `review_pt_session()` | Rà soát và xác nhận kết quả ca tập PT (hoàn thành, vắng mặt, hoãn ca) |
| 10 | `create_staff()` | Tạo tài khoản nhân sự / quản trị viên / PT mới |
| 11 | `update_staff_role()` | Cập nhật vai trò phân quyền cho tài khoản nhân sự |
| 12 | `lock_or_unlock_user()` | Khóa hoặc mở khóa tài khoản người dùng trong hệ thống |

---

## 3. Hóa đơn (Invoice)

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `InvoiceId` | `string` | Mã định danh hóa đơn (khóa chính) |
| 2 | `PaidAt` | `Date` | Thời điểm thanh toán hóa đơn |
| 3 | `PaymentMethod` | `string` | Phương thức thanh toán (`CASH` hoặc `VIETQR`) |
| 4 | `Status` | `string` | Trạng thái hóa đơn (`PAID`, `REFUNDED`, `CANCELLED`) |
| 5 | `InvoiceCode` | `string` | Mã hóa đơn hiển thị / nội dung chuyển khoản duy nhất |
| 6 | `TransactionType` | `string` | Loại giao dịch (`NEW_REGISTRATION`, `RENEWAL`, `UPGRADE`) |
| 7 | `RefundAmount` | `decimal` | Số tiền hoàn lại (nếu có hoàn tiền) |
| 8 | `RefundReason` | `string` | Lý do hoàn tiền hóa đơn |
| 9 | `CreateByAdminId` | `string` | Mã quản trị viên khởi tạo giao dịch |
| 10 | `UserName` | `string` | Mã hội viên thực hiện thanh toán |
| 11 | `SubscriptionId` | `string` | Mã thẻ gói tập liên kết với hóa đơn |
| 12 | `CreatedByAdminId` | `string` | Mã quản trị viên lập hóa đơn |

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `generate_code()` | Sinh mã hóa đơn duy nhất theo thời gian thực |
| 2 | `normalize_payment_method()` | Chuẩn hóa và kiểm tra phương thức thanh toán hợp lệ (`CASH` / `VIETQR`) |
| 3 | `validate_invoice_code()` | Kiểm tra tính hợp lệ của mã hóa đơn |
| 4 | `create_paid()` | Khởi tạo hóa đơn ở trạng thái đã thanh toán |
| 5 | `can_refund()` | Kiểm tra hóa đơn có đủ điều kiện hoàn tiền với số tiền yêu cầu không |
| 6 | `apply_refund()` | Thực hiện hoàn tiền và chuyển trạng thái hóa đơn sang `REFUNDED` |
| 7 | `list_recent_invoices()` | Lấy danh sách các hóa đơn gần nhất |
| 8 | `search_invoices()` | Tìm kiếm, lọc danh sách hóa đơn theo từ khóa, trạng thái hoặc ngày |

---

## 4. Hội viên (member)

> Kế thừa toàn bộ thuộc tính từ lớp **Tài khoản (User)**.

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `getWorkoutHistory()` | Lấy lịch sử tập luyện và điểm danh của hội viên |
| 2 | `update_member_profile()` | Cập nhật thông tin hồ sơ cá nhân của hội viên |
| 3 | `register_member_with_package()` | Đăng ký hội viên mới kèm gói tập và thanh toán hóa đơn |
| 4 | `validate_registration_fields()` | Kiểm tra hợp lệ dữ liệu đầu vào khi đăng ký hội viên |
| 5 | `validate_inbody_metrics()` | Kiểm tra tính hợp lệ của các chỉ số thể hình InBody |
| 6 | `complete_training_session()` | Xác nhận hoàn thành buổi tập luyện PT |
| 7 | `create_availability_slot()` | Tạo khung giờ rảnh để xếp lịch tập |
| 8 | `record_member_inbody()` | Ghi nhận chỉ số đo thể hình InBody của hội viên |
| 9 | `book_session()` | Đặt lịch tập 1-1 với huấn luyện viên |
| 10 | `cancel_booking()` | Hủy lịch tập PT đã đặt |

---

## 5. Huấn luyện viên (PT)

> Kế thừa toàn bộ thuộc tính từ lớp **Tài khoản (User)**.

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `validate_availability_slot()` | Kiểm tra tính hợp lệ và trùng lặp khung giờ rảnh của PT |
| 2 | `validate_inbody_metrics()` | Kiểm tra tính hợp lệ các chỉ số InBody trước khi lưu |
| 3 | `complete_training_session()` | Xác nhận hoàn tất buổi dạy PT và ghi chú buổi tập |
| 4 | `create_availability_slot()` | Đăng ký khung giờ rảnh mới trong lịch làm việc của PT |
| 5 | `record_member_inbody()` | Đo và ghi nhận chỉ số cơ thể InBody cho học viên |
| 6 | `remove_availability()` | Xóa khung giờ rảnh chưa có học viên đặt |

---

## 6. Lịch trình PT (PTAvailability)

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `AvailabilityId` | `string` | Mã định danh ca rảnh (khóa chính) |
| 2 | `AvailableDate` | `date` | Ngày làm việc có lịch rảnh |
| 3 | `StartTime` | `TimeOnly` | Giờ bắt đầu ca rảnh |
| 4 | `IsBooked` | `byte` | Trạng thái đã được đặt lịch (`1`: Đã đặt, `0`: Còn trống) |
| 5 | `PtId` | `string` | Mã huấn luyện viên đăng ký ca rảnh |
| 6 | `EndTime` | `TimeOnly` | Giờ kết thúc ca rảnh |

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `is_available()` | Kiểm tra ca rảnh có còn trống để đặt lịch hay không |
| 2 | `validate_time_range()` | Kiểm tra khung giờ bắt đầu và kết thúc có hợp lệ không |
| 3 | `format_time_range()` | Định dạng chuỗi khung giờ (`HH:MM - HH:MM`) để hiển thị |
| 4 | `book()` | Đánh dấu ca rảnh đã được đặt (`IsBooked = 1`) |
| 5 | `release()` | Giải phóng ca rảnh về trạng thái trống (`IsBooked = 0`) |

---

## 7. Lịch tập (PTTrainingSession)

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `PTSessionId` | `string` | Mã định danh buổi tập PT (khóa chính) |
| 2 | `SessionStartTime` | `date` | Thời gian bắt đầu buổi tập |
| 3 | `Status` | `string` | Trạng thái buổi tập (đã đặt, hoàn thành, đã hủy, vắng mặt...) |
| 4 | `CompletedAt` | `date` | Thời điểm hoàn tất buổi tập |
| 5 | `MemberId` | `string` | Mã hội viên tham gia buổi tập |
| 6 | `PtId` | `string` | Mã huấn luyện viên hướng dẫn |
| 7 | `SessionEndTime` | `date` | Thời gian kết thúc buổi tập |
| 8 | `WorkoutNotes` | `string` | Ghi chú bài tập và nhận xét buổi tập |
| 9 | `RatingStars` | `int` | Điểm đánh giá chất lượng buổi tập (1 đến 5 sao) |
| 10 | `ReviewComment` | `string` | Nội dung nhận xét của hội viên sau buổi tập |
| 11 | `AvailabilityId` | `string` | Mã ca rảnh của PT tương ứng với lịch tập |

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `cancel()` | Hủy buổi tập PT (kiểm tra quy tắc hủy trước 2 tiếng) |
| 2 | `complete()` | Đánh dấu buổi tập hoàn thành và ghi nhận thời điểm kết thúc |
| 3 | `create_booked()` | Khởi tạo buổi tập PT mới ở trạng thái đã đặt lịch |
| 4 | `is_completed()` | Kiểm tra buổi tập đã hoàn thành hay chưa |
| 5 | `mark_absent()` | Đánh dấu vắng mặt (học viên vắng hoặc PT vắng) hoặc hoãn ca |
| 6 | `rating_stars()` | Truy xuất/gắn điểm đánh giá sao cho buổi tập |
| 7 | `reschedule()` | Dời lịch buổi tập sang một ca rảnh khác |
| 8 | `get_workout_events()` | Lấy danh sách các sự kiện/buổi tập của hội viên |
| 9 | `get_weekly_schedule()` | Lấy lịch dạy theo tuần của huấn luyện viên |
| 10 | `get_assigned_students()` | Lấy danh sách học viên đang được phân công cho PT |
| 11 | `review_pt_session()` | Rà soát, đối soát trạng thái ca tập PT |
| 12 | `complete_training_session()` | Xử lý hoàn tất buổi tập kèm ghi chú chuyên môn |

---

## 8. Gói tập (PackagePlan)

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `PlanId` | `string` | Mã định danh gói tập (khóa chính) |
| 2 | `Name` | `string` | Tên gói tập niêm yết |
| 3 | `IsPtIncluded` | `byte` | Cờ xác định gói có kèm huấn luyện viên (`1`: Có, `0`: Không) |
| 4 | `Description` | `string` | Mô tả chi tiết quyền lợi gói tập |
| 5 | `IsActive` | `string` | Trạng thái mở bán gói tập (`1`: Đang bán, `0`: Ngừng bán) |
| 6 | `DurationDays` | `int` | Thời hạn sử dụng gói tính theo ngày |
| 7 | `MaxCheckInSessions` | `int` | Số lượt check-in tối đa (để trống nếu không giới hạn) |
| 8 | `Price` | `decimal` | Giá niêm yết của gói tập (VNĐ) |
| 9 | `TotalPtSessions` | `int` | Tổng số buổi tập 1-1 cùng PT đi kèm |

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `is_available()` | Kiểm tra gói tập có đang được mở bán hay không |
| 2 | `calculate_end_date()` | Tính ngày hết hạn gói tập dựa trên ngày bắt đầu và `DurationDays` |
| 3 | `calculate_renew_quote()` | Tính chi phí, ngày hết hạn mới và số buổi cộng thêm khi gia hạn |
| 4 | `calculate_upgrade_quote()` | Tính phần bù trừ giá trị còn lại và chi phí khi nâng cấp lên gói cao hơn |
| 5 | `create_new()` | Khởi tạo thông tin gói tập mới |
| 6 | `activate()` | Kích hoạt mở bán lại gói tập |
| 7 | `deactivate()` | Tạm ngừng kinh doanh gói tập |
| 8 | `list_packages()` | Lấy danh sách các gói tập trong hệ thống |
| 9 | `get_package()` | Lấy thông tin chi tiết một gói tập theo mã `PlanId` |
| 10 | `update_plan()` | Cập nhật thông tin giá, thời hạn và quyền lợi gói tập |

---

## 9. Điểm danh (CheckInLog)

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `CheckInId` | `string` | Mã lượt điểm danh (khóa chính) |
| 2 | `check_in_at` | `date` | Thời điểm hội viên quẹt thẻ hoặc nhập mã check-in |
| 3 | `Status` | `string` | Kết quả điểm danh (`SUCCESS` hoặc `DENIED`) |
| 4 | `DenialReason` | `string` | Lý do từ chối nếu trạng thái là `DENIED` |
| 5 | `SubscriptionId` | `string` | Mã thẻ gói tập được sử dụng để check-in |
| 6 | `VerifiedByAdminId` | `string` | Mã quản trị viên / lễ tân xác nhận tại quầy |
| 7 | `UserName` | `string` | Mã hội viên thực hiện điểm danh |

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `is_success()` | Kiểm tra lượt điểm danh có thành công hay không |
| 2 | `create_success()` | Tạo bản ghi điểm danh thành công |
| 3 | `create_denied()` | Tạo bản ghi điểm danh bị từ chối kèm lý do |
| 4 | `create_override()` | Tạo bản ghi điểm danh ngoại lệ do quản trị viên xác nhận |
| 5 | `process_checkin()` | Xử lý quy trình quét QR / nhập mã check-in và trừ lượt tập |
| 6 | `override_checkin()` | Xử lý cho vào thủ công (ngoại lệ) kèm lý do bắt buộc |

---

## 10. Chỉ số cơ thể (MemberBodyMetric)

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `BodyMetricId` | `string` | Mã định danh bản ghi chỉ số cơ thể (khóa chính) |
| 2 | `MeasuredAt` | `date` | Ngày đo chỉ số InBody |
| 3 | `WeightKg` | `decimal` | Cân nặng (kg) |
| 4 | `HeightCm` | `decimal` | Chiều cao (cm) |
| 5 | `BodyFatPercentage` | `decimal` | Tỷ lệ mỡ cơ thể (%) |
| 6 | `SkeletalMuscleMass` | `decimal` | Khối lượng cơ xương (kg) |
| 7 | `Bmi` | `decimal` | Chỉ số khối cơ thể (BMI) |
| 8 | `UserName` | `string` | Mã hội viên được đo chỉ số |
| 9 | `Notes` | `string` | Ghi chú đánh giá thể trạng của HLV |
| 10 | `measured_at` | `string` | Chuỗi thời gian đo phục vụ hiển thị |
| 11 | `PTSessionId` | `string` | Mã buổi tập PT gắn với lần đo (nếu có) |
| 12 | `RecordedByPtId` | `string` | Mã huấn luyện viên thực hiện đo và nhập chỉ số |

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `calculate_bmi()` | Tính chỉ số BMI dựa trên cân nặng và chiều cao hiện tại của bản ghi |
| 2 | `compute_bmi()` | Hàm tính toán chỉ số BMI từ giá trị cân nặng (kg) và chiều cao (cm) |
| 3 | `get_bmi_category()` | Phân loại tình trạng cơ thể dựa trên chỉ số BMI (Gầy, Bình thường, Thừa cân...) |
| 4 | `record()` | Khởi tạo và chuẩn hóa bản ghi chỉ số cơ thể mới |
| 5 | `record_body_metric()` | Lưu nhận chỉ số InBody mới của hội viên vào hệ thống |
| 6 | `get_inbody_timeline()` | Lấy chuỗi lịch sử thay đổi chỉ số InBody theo thời gian |

---

## 11. Đăng Ký Gói (MemberSubscription)

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `PlanId` | `string` | Mã gói tập đã đăng ký |
| 2 | `StartDate` | `date` | Ngày bắt đầu hiệu lực gói tập |
| 3 | `EndDate` | `date` | Ngày hết hạn gói tập |
| 4 | `RemainingCheckInSessions` | `int` | Số lượt check-in còn lại |
| 5 | `Status` | `string` | Trạng thái thẻ (`ACTIVE`, `EXPIRED`, `FROZEN`, `CANCELLED`) |
| 6 | `UserName` | `string` | Mã hội viên sở hữu thẻ |
| 7 | `SubscriptionId` | `string` | Mã định danh thẻ đăng ký (khóa chính) |
| 8 | `QrCode` | `string` | Chuỗi mã QR cá nhân dùng để quét điểm danh (private) |
| 9 | `RemainingPtSessions` | `int` | Số buổi tập PT 1-1 còn lại |
| 10 | `FreezeStartDate` | `date` | Ngày bắt đầu bảo lưu gói tập |
| 11 | `FreezeEndDate` | `date` | Ngày kết thúc bảo lưu gói tập |
| 12 | `AssignedPtId` | `string` | Mã huấn luyện viên phụ trách cố định |
| 13 | `PTSessionId` | `string` | Mã buổi tập PT liên kết |
| 14 | `created_at` | `date` | Ngày tạo bản ghi đăng ký gói |

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `is_eligible_for_checkin()` | Kiểm tra thẻ có đủ điều kiện hợp lệ để vào cổng check-in không |
| 2 | `create_for_plan()` | Khởi tạo thẻ đăng ký mới theo gói tập đã chọn |
| 3 | `apply_freeze()` | Áp dụng bảo lưu gói tập và tự động cộng bù ngày hết hạn |
| 4 | `cancel()` | Hủy gói đăng ký đang hoạt động hoặc đang bảo lưu |
| 5 | `ensure_renewable_or_upgradable()` | Kiểm tra thẻ có đủ điều kiện để gia hạn hoặc nâng cấp không |
| 6 | `apply_renew_or_upgrade()` | Cập nhật gói mới, thời hạn và số buổi sau khi gia hạn/nâng cấp |
| 7 | `classify_denial_code()` | Phân loại mã lý do từ chối check-in (`FROZEN`, `EXPIRED`, `NOT_STARTED`...) |
| 8 | `assign_pt()` | Gán huấn luyện viên phụ trách cho thẻ đăng ký |
| 9 | `consume_pt_session()` | Trừ 1 buổi tập PT còn lại khi đặt/hoàn tất ca tập |
| 10 | `refund_pt_session()` | Hoàn lại 1 buổi tập PT khi hủy lịch tập hợp lệ |

---

## 12. Thông báo người dùng (Notification)

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `NotificationId` | `string` | Mã định danh thông báo (khóa chính) |
| 2 | `Title` | `string` | Tiêu đề thông báo |
| 3 | `Message` | `string` | Nội dung chi tiết thông báo |
| 4 | `IsRead` | `boolean` | Trạng thái đã đọc (`0`: Chưa đọc, `1`: Đã đọc) |
| 5 | `CreatedAt` | `date` | Thời điểm gửi thông báo |
| 6 | `UserName` | `string` | Mã người dùng nhận thông báo |

### Danh sách phương thức

| STT | Tên phương thức | Mô tả |
| :---: | :--- | :--- |
| 1 | `format_date_vn()` | Định dạng ngày theo chuẩn `dd/mm/YYYY` để hiển thị thông báo |
| 2 | `welcome()` | Tạo thông báo chào mừng khi đăng ký hội viên mới |
| 3 | `auto_unfrozen()` | Tạo thông báo khi gói tập tự động mở lại sau thời gian bảo lưu |
| 4 | `freeze_scheduled()` | Tạo thông báo xác nhận đăng ký bảo lưu gói tập |
| 5 | `cancelled()` | Tạo thông báo xác nhận hủy gói đăng ký |
| 6 | `renewed_or_upgraded()` | Tạo thông báo khi gia hạn hoặc nâng cấp gói tập thành công |
| 7 | `mark_as_read()` | Đánh dấu thông báo đã được đọc |
| 8 | `is_unread()` | Kiểm tra thông báo có đang ở trạng thái chưa đọc hay không |
| 9 | `refunded()` | Tạo thông báo xác nhận hoàn tiền hóa đơn |
| 10 | `pt_session_booked()` | Tạo thông báo khi đặt lịch tập PT thành công |
| 11 | `pt_session_cancelled()` | Tạo thông báo khi lịch tập PT bị hủy |
| 12 | `pt_session_rescheduled()` | Tạo thông báo khi lịch tập PT được dời sang khung giờ mới |
| 13 | `get_user_notifications()` | Lấy danh sách thông báo của người dùng |

---

## 13. Role

### Danh sách thuộc tính

| STT | Tên thuộc tính | Kiểu dữ liệu | Mô tả |
| :---: | :--- | :--- | :--- |
| 1 | `role_id` | `string` | Mã vai trò (`ADMIN`, `MEMBER`, `PT`) |
| 2 | `role_name` | `string` | Tên hiển thị của vai trò |

### Danh sách phương thức

*(Không có phương thức riêng)*
