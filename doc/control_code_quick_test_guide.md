# BỘ 5 CÂU HỎI THỰC HÀNH & KIỂM TRA MÃ ĐIỀU KHIỂN (CONTROL CODE QUICK TEST GUIDE)
> **Mục tiêu:** Cung cấp danh sách 5 bài toán/câu hỏi chỉnh sửa mã điều khiển (Control / Service / Controller Logic) theo 5 Sơ đồ Tuần tự (Sequence Diagrams). Mỗi câu hỏi có thể chỉnh sửa và kiểm chứng nhanh trong **5 - 10 phút**, phân định rõ các tầng kiến trúc và vị trí file.

---

## TỔNG QUAN KIẾN TRÚC PHÂN TẦNG (SYSTEM ARCHITECTURE LAYERS)

Dự án áp dụng mô hình phân tầng chuẩn (Layered Architecture):

```
┌────────────────────────────────────────────────────────────────────────┐
│ 1. TẦNG GIAO DIỆN / TRÌNH DIỄN (Presentation / View Layer)            │
│    - UI/desktop_portal/views/members_page.py                           │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 2. TẦNG ĐIỀU KHIỂN HỘP THOẠI (Dialog / UI Controller Layer)           │
│    - UI/desktop_portal/dialogs/*_dialog.py                             │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 3. TẦNG NGHIỆP VỤ & ĐIỀU KHIỂN TRUNG TÂM (Service / Business Layer)    │
│    - UI/services/member_service.py  <-- [TRỌNG TÂM CONTROL CODE]       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 4. TẦNG TRUY XUẤT DỮ LIỆU (Data Access / Repository Layer)            │
│    - UI/repositories/*_repository.py                                   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 5. TẦNG CƠ SỞ DỮ LIỆU & GIAO DỊCH (Database & Transaction Layer)       │
│    - UI/database/db_connection.py                                      │
└────────────────────────────────────────────────────────────────────────┘
```

---

## CÂU 1: ĐĂNG KÝ HỘI VIÊN MỚI & GÓI TẬP (SƠ ĐỒ 01)

### 1. Mục tiêu kiểm tra (Thao tác trong 5 - 10 phút)
Kiểm tra logic điều khiển luồng tạo hội viên và phân bổ gói tập trong `MemberService.register_member_with_package`:
- **Đề bài yêu cầu:** Thêm ràng buộc nghiệp vụ: *Hội viên phải có độ tuổi từ 15 trở lên (dựa vào `birth_date`), nếu dưới 15 tuổi hoặc chưa chọn ngày sinh hợp lệ thì chặn lại và báo lỗi `ValueError("Hội viên phải từ 15 tuổi trở lên")`*.

### 2. Danh sách file thay đổi & Tầng kiến trúc

| Tầng Kiến Trúc | Đường Dẫn File | Vai Trò & Trách Nhiệm |
| :--- | :--- | :--- |
| **View Layer** | `UI/desktop_portal/views/members_page.py` | Bắt sự kiện bấm nút Thêm Hội Viên (`open_register_dialog`) |
| **Controller / Dialog** | `UI/desktop_portal/dialogs/register_member_dialog.py` | Thu thập form nhập liệu, tính toán tạm tính (`_update_total_amount`), gửi lệnh `save_member` |
| **Service Layer (Control Code)** | `UI/services/member_service.py` | **Nơi sửa chính:** Điều phối kiểm tra trùng SĐT/Username, mở Transaction DB, gọi Repository lưu thông tin |
| **Repository Layer** | `UI/repositories/user_repository.py`<br>`UI/repositories/subscription_repository.py` | Thực thi các câu lệnh `INSERT` hội viên và gói tập trong transaction cursor |
| **Test Layer** | `flow_test/scenarios/test_part1_seq01_register_member.py` | Kịch bản kiểm thử tự động xác thực luồng tuần tự |

### 3. Vị trí code mẫu cần chỉnh sửa
- Mở file: `UI/services/member_service.py`, tìm hàm `register_member_with_package` (khoảng dòng 151):

```python
# [Vị trí sửa nhanh trong 5 phút]:
from datetime import date

# Thêm đoạn kiểm tra nghiệp vụ tuổi trước khi mở transaction:
if hasattr(member_data, "birth_date") and member_data.birth_date:
    today = date.today()
    age = today.year - member_data.birth_date.year - (
        (today.month, today.day) < (member_data.birth_date.month, member_data.birth_date.day)
    )
    if age < 15:
        raise ValueError("Hội viên phải từ 15 tuổi trở lên để đăng ký gói tập.")
```

### 4. Lệnh chạy kiểm thử xác nhận
```powershell
# Chạy giao diện thực tế (Visual)
.venv\Scripts\python.exe flow_test\real_flow_runner.py 1 --delay 50

# Hoặc chạy kiểm tra luồng hàm chi tiết (Headless trace)
.venv\Scripts\python.exe flow_test\real_flow_runner.py 1 --headless
```

---

## CÂU 2: CẬP NHẬT THÔNG TIN HỒ SƠ HỘI VIÊN (SƠ ĐỒ 02)

### 1. Mục tiêu kiểm tra (Thao tác trong 5 - 10 phút)
Kiểm tra luồng cập nhật thông tin cá nhân và kiểm tra trùng lặp thông tin liên hệ trong `MemberService.update_member_profile`:
- **Đề bài yêu cầu:** Thêm quy tắc kiểm tra: *Họ tên hội viên (`full_name`) không được chứa ký tự số và phải có độ dài tối thiểu 5 ký tự. Nếu vi phạm, từ chối cập nhật.*

### 2. Danh sách file thay đổi & Tầng kiến trúc

| Tầng Kiến Trúc | Đường Dẫn File | Vai Trò & Trách Nhiệm |
| :--- | :--- | :--- |
| **View Layer** | `UI/desktop_portal/views/members_page.py` | Hiển thị danh sách, nút chỉnh sửa trên từng dòng bảng (`open_edit_dialog`) |
| **Controller / Dialog** | `UI/desktop_portal/dialogs/edit_member_dialog.py` | Nạp dữ liệu cũ vào input, bắt sự kiện Lưu thay đổi (`save_changes`) |
| **Service Layer (Control Code)** | `UI/services/member_service.py` | **Nơi sửa chính:** Kiểm tra validate SĐT/Email, kiểm tra ID tồn tại, gọi transaction cập nhật |
| **Repository Layer** | `UI/repositories/user_repository.py` | Chạy lệnh `UPDATE users SET full_name=..., phone=... WHERE id=...` |
| **Test Layer** | `flow_test/scenarios/test_part2_seq02_update_member.py` | Đo lường tuần tự từ Dialog -> Service -> Repository |

### 3. Vị trí code mẫu cần chỉnh sửa
- Mở file: `UI/services/member_service.py`, tìm hàm `update_member_profile` (khoảng dòng 346):

```python
# [Vị trí sửa nhanh trong 5 phút]:
full_name = getattr(update_data, "full_name", "").strip()
if len(full_name) < 5 or any(char.isdigit() for char in full_name):
    raise ValueError("Họ và tên không hợp lệ: phải từ 5 ký tự trở lên và không chứa chữ số.")
```

### 4. Lệnh chạy kiểm thử xác nhận
```powershell
# Chạy kiểm thử Part 2
.venv\Scripts\python.exe flow_test\real_flow_runner.py 2 --delay 50
```

---

## CÂU 3: GIA HẠN & NÂNG CẤP GÓI TẬP (SƠ ĐỒ 03)

### 1. Mục tiêu kiểm tra (Thao tác trong 5 - 10 phút)
Kiểm tra thuật toán điều khiển báo giá và chênh lệch phí khi gia hạn hoặc đổi gói tập trong `MemberService.calculate_renew_or_upgrade_quote`:
- **Đề bài yêu cầu:** Sửa đổi chính sách tính giá nâng cấp: *Nếu hội viên nâng cấp gói có giá trị cao hơn, áp dụng chương trình khuyến mãi giảm trực tiếp 5% trên số tiền chênh lệch phải thanh toán (`final_amount = final_amount * 0.95`)*.

### 2. Danh sách file thay đổi & Tầng kiến trúc

| Tầng Kiến Trúc | Đường Dẫn File | Vai Trò & Trách Nhiệm |
| :--- | :--- | :--- |
| **View Layer** | `UI/desktop_portal/views/members_page.py` | Cung cấp ngữ cảnh hội viên đang được chọn |
| **Controller / Dialog** | `UI/desktop_portal/dialogs/renew_upgrade_dialog.py` | Lắng nghe chọn gói mới, kích hoạt tính phí (`submit_payment`, `_persist_operation`) |
| **Service Layer (Control Code)** | `UI/services/member_service.py` | **Nơi sửa chính:** Hàm `calculate_renew_or_upgrade_quote` (tính giá) và `renew_or_upgrade_subscription` (lưu giao dịch) |
| **Repository Layer** | `UI/repositories/subscription_repository.py`<br>`UI/repositories/transaction_repository.py` | Lưu bản ghi gia hạn `member_subscriptions` và hóa đơn thanh toán `transactions` |
| **Test Layer** | `flow_test/scenarios/test_part3_seq03_renew_upgrade.py` | Kiểm thử cả 2 nhánh: Gia hạn gói cũ (Renew) và Nâng cấp gói mới (Upgrade) |

### 3. Vị trí code mẫu cần chỉnh sửa
- Mở file: `UI/services/member_service.py`, tìm hàm `calculate_renew_or_upgrade_quote` (khoảng dòng 552):

```python
# [Vị trí sửa nhanh trong 5 phút]:
# Trong đoạn tính amount_due cho UPGRADE:
if quote.operation_type == "UPGRADE" and quote.amount_due > 0:
    # Áp dụng chiết khấu nâng cấp 5%
    quote.amount_due = int(quote.amount_due * 0.95)
```

### 4. Lệnh chạy kiểm thử xác nhận
```powershell
# Chạy kiểm thử Part 3 (Bao gồm 3.1 Renew và 3.2 Upgrade)
.venv\Scripts\python.exe flow_test\real_flow_runner.py 3 --delay 50
```

---

## CÂU 4: BẢO LƯU GÓI TẬP (SƠ ĐỒ 04)

### 1. Mục tiêu kiểm tra (Thao tác trong 5 - 10 phút)
Kiểm tra logic điều khiển tạm ngừng gói tập và cộng dồn thời hạn bảo lưu trong `MemberService.freeze_subscription`:
- **Đề bài yêu cầu:** Thêm quy tắc điều khiển: *Bắt buộc trường lý do bảo lưu (`reason`) không được rỗng và phải có ít nhất 10 ký tự. Đồng thời thời gian bảo lưu không được vượt quá 60 ngày.*

### 2. Danh sách file thay đổi & Tầng kiến trúc

| Tầng Kiến Trúc | Đường Dẫn File | Vai Trò & Trách Nhiệm |
| :--- | :--- | :--- |
| **View Layer** | `UI/desktop_portal/views/members_page.py` | Nút kích hoạt chức năng Bảo lưu |
| **Controller / Dialog** | `UI/desktop_portal/dialogs/freeze_subscription_dialog.py` | Chọn khoảng thời gian bảo lưu, tính ngày hết hạn mới (`update_projection`), bấm xác nhận (`confirm_freeze`) |
| **Service Layer (Control Code)** | `UI/services/member_service.py` | **Nơi sửa chính:** Kiểm tra gói đang ACTIVE, kiểm tra hợp lệ ngày bắt đầu/kết thúc, ghi nhận đóng băng |
| **Repository Layer** | `UI/repositories/subscription_repository.py` | Chạy `freeze_with_cursor` cập nhật trạng thái `FROZEN` và đẩy lùi `end_date` |
| **Test Layer** | `flow_test/scenarios/test_part4_seq04_freeze_subscription.py` | Kiểm tra luồng gọi hàm tuần tự ăn khớp sơ đồ 04 |

### 3. Vị trí code mẫu cần chỉnh sửa
- Mở file: `UI/services/member_service.py`, tìm hàm `freeze_subscription` (khoảng dòng 398):

```python
# [Vị trí sửa nhanh trong 5 phút]:
if not reason or len(reason.strip()) < 10:
    raise ValueError("Lý do bảo lưu phải có tối thiểu 10 ký tự rõ ràng.")

freeze_days = (end_date - start_date).days
if freeze_days > 60:
    raise ValueError("Thời gian bảo lưu gói tập không được vượt quá 60 ngày.")
```

### 4. Lệnh chạy kiểm thử xác nhận
```powershell
# Chạy kiểm thử Part 4
.venv\Scripts\python.exe flow_test\real_flow_runner.py 4 --delay 50
```

---

## CÂU 5: HỦY ĐĂNG KÝ GÓI TẬP (SƠ ĐỒ 05)

### 1. Mục tiêu kiểm tra (Thao tác trong 5 - 10 phút)
Kiểm tra logic kết thúc hiệu lực gói tập và phát sinh thông báo xác nhận trong `MemberService.cancel_subscription`:
- **Đề bài yêu cầu:** Thêm điều kiện nghiệp vụ: *Không cho phép hủy gói tập nếu gói đang trong trạng thái `FROZEN` (Đang bảo lưu) - yêu cầu mở lại trạng thái hoạt động trước khi làm thủ tục hủy.*

### 2. Danh sách file thay đổi & Tầng kiến trúc

| Tầng Kiến Trúc | Đường Dẫn File | Vai Trò & Trách Nhiệm |
| :--- | :--- | :--- |
| **View Layer** | `UI/desktop_portal/views/members_page.py` | Lựa chọn thành viên và gói tập cần hủy |
| **Controller / Dialog** | `UI/desktop_portal/dialogs/cancel_subscription_dialog.py` | Hiển thị cảnh báo mất quyền lợi, nhận lý do hủy và nút xác nhận (`confirm_cancel`) |
| **Service Layer (Control Code)** | `UI/services/member_service.py` | **Nơi sửa chính:** Kiểm tra điều kiện gói, cập nhật trạng thái `CANCELLED`, gửi thông báo hệ thống |
| **Repository Layer** | `UI/repositories/subscription_repository.py`<br>`UI/repositories/notification_repository.py` | Cập nhật `cancel_with_cursor` và tạo bản ghi thông báo `create_with_cursor` |
| **Test Layer** | `flow_test/scenarios/test_part5_seq05_cancel_subscription.py` | Kiểm chứng xác nhận hủy gói ăn khớp 100% sơ đồ 05 |

### 3. Vị trí code mẫu cần chỉnh sửa
- Mở file: `UI/services/member_service.py`, tìm hàm `cancel_subscription` (khoảng dòng 500):

```python
# [Vị trí sửa nhanh trong 5 phút]:
sub = self.subscription_repo.get_by_id(subscription_id)
if not sub:
    raise ValueError("Không tìm thấy gói tập cần hủy.")

if getattr(sub, "status", "").upper() == "FROZEN":
    raise ValueError("Gói tập đang trong thời gian bảo lưu, vui lòng kích hoạt lại trước khi hủy.")
```

### 4. Lệnh chạy kiểm thử xác nhận
```powershell
# Chạy kiểm thử Part 5
.venv\Scripts\python.exe flow_test\real_flow_runner.py 5 --delay 50
```

---

## BẢNG TỔNG HỢP TRA CỨU NHANH TRỌNG TÂM SỬA ĐỔI

| STT | Tên Luồng Nghiệp Vụ | File Control Chính (Service Layer) | Tên Hàm Trọng Tâm | Lệnh Chạy Kiểm Thử Nhanh |
| :---: | :--- | :--- | :--- | :--- |
| **1** | Đăng ký hội viên mới | `UI/services/member_service.py` | `register_member_with_package()` | `python flow_test/real_flow_runner.py 1` |
| **2** | Cập nhật thông tin hội viên | `UI/services/member_service.py` | `update_member_profile()` | `python flow_test/real_flow_runner.py 2` |
| **3** | Gia hạn & Nâng cấp gói | `UI/services/member_service.py` | `calculate_renew_or_upgrade_quote()` | `python flow_test/real_flow_runner.py 3` |
| **4** | Bảo lưu gói tập | `UI/services/member_service.py` | `freeze_subscription()` | `python flow_test/real_flow_runner.py 4` |
| **5** | Hủy đăng ký gói tập | `UI/services/member_service.py` | `cancel_subscription()` | `python flow_test/real_flow_runner.py 5` |

---
*(Tài liệu này được định dạng chuẩn Markdown, dễ dàng sao chép, chỉnh sửa kịch bản kiểm tra hoặc đưa vào bài thi thực hành code).*
