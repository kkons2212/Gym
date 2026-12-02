# Hướng Dẫn Cài Đặt và Chạy Hệ Thống Quản Lý Phòng Tập Gym (`source_code`)

Tài liệu này hướng dẫn cài đặt và khởi chạy dự án từ đầu (from scratch) trên thư mục `source_code`.

---

## 1. Yêu cầu hệ thống

Trước khi bắt đầu, máy tính cần có:

1. **Hệ điều hành:** Windows 10 hoặc Windows 11.
2. **Python 3.10:**
   - Tải tại: https://www.python.org/downloads/
   - **Quan trọng:** Khi cài đặt, nhớ tick chọn **"Add Python to PATH"**.
3. **Docker Desktop:**
   - Tải tại: https://www.docker.com/products/docker-desktop/
   - Dùng để chạy cơ sở dữ liệu **MySQL 8.0** tự động và nạp sẵn dữ liệu mẫu từ `Database/S3_Nhom05_DB.sql`.

---

## 2. Cấu trúc thư mục `source_code`

```text
source_code/
├── Database/
│   └── S3_Nhom05_DB.sql        # Script tạo bảng MySQL 8.0 và dữ liệu mẫu
├── SourceCode/                 # Mã nguồn ứng dụng Python (PyQt6)
│   ├── main_admin.py           # Cổng Quản trị viên (Admin)
│   ├── main_member.py          # Cổng Hội viên (Member)
│   ├── main_pt.py              # Cổng Huấn luyện viên (PT)
│   └── tests/                  # Bộ kiểm thử pytest
├── .env.example                # File mẫu cấu hình biến môi trường
├── docker-compose.yml          # Cấu hình container MySQL 8.0 (gym_mysql_server)
├── requirements.txt            # Danh sách thư viện Python cần cài
├── setup_env.bat               # Script tự động thiết lập môi trường
├── run_admin.bat               # Chạy nhanh Cổng Quản trị viên
├── run_member.bat              # Chạy nhanh Cổng Hội viên
└── run_pt.bat                  # Chạy nhanh Cổng Huấn luyện viên
```

---

## 3. Cách 1: Cài đặt & chạy nhanh tự động (Khuyên dùng)

### Bước 1: Bật Docker Desktop
Mở **Docker Desktop** và chờ đến khi trạng thái hiển thị **Engine running**.

### Bước 2: Chạy ứng dụng bằng file `.bat`
Mở thư mục `source_code` và nhấp đúp (double-click) vào cổng bạn muốn sử dụng:
- **`run_admin.bat`** — Mở **Cổng Quản trị viên (Admin)**
- **`run_member.bat`** — Mở **Cổng Hội viên (Member)**
- **`run_pt.bat`** — Mở **Cổng Huấn luyện viên (PT)**

Khi chạy lần đầu, hệ thống sẽ tự động gọi `setup_env.bat` để thực hiện toàn bộ các bước sau:
1. Tạo file `.env` từ `.env.example` (nếu chưa có).
2. Kiểm tra Python 3.10 trên máy.
3. Tạo môi trường ảo `.venv`.
4. Cài đặt toàn bộ thư viện trong `requirements.txt` (mất khoảng 1–2 phút ở lần đầu).
5. Khởi động container MySQL (`gym_mysql_server`) qua `docker compose up -d mysql` và tự động nạp schema + dữ liệu mẫu từ `Database/S3_Nhom05_DB.sql`.

---

## 4. Cách 2: Cài đặt & chạy thủ công bằng dòng lệnh (PowerShell)

Nếu muốn tự thao tác từng bước qua terminal:

### Bước 1: Di chuyển vào thư mục `source_code`
```powershell
cd path\to\source_code
```

### Bước 2: Tạo file cấu hình `.env`
```powershell
copy .env.example .env
```
*(Cấu hình mặc định kết nối MySQL ở `127.0.0.1:3306`, database `gym_management_db`, user `gym_user`, password `gym_password@2026`.)*

### Bước 3: Khởi động MySQL bằng Docker
```powershell
docker compose up -d mysql
```
Kiểm tra container `gym_mysql_server` đã chạy và ở trạng thái `healthy`:
```powershell
docker ps
```

### Bước 4: Tạo môi trường ảo `.venv` và cài thư viện
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Bước 5: Chạy từng cổng giao diện
Chạy ứng dụng tương ứng:
```powershell
# Chọn 1 trong 3 lệnh sau:
python SourceCode\main_admin.py
python SourceCode\main_member.py
python SourceCode\main_pt.py
```

---

## 5. Tài khoản đăng nhập mẫu

Dữ liệu mẫu trong `Database/S3_Nhom05_DB.sql` đã tạo sẵn các tài khoản sau để đăng nhập ngay:

| Vai trò | Tên đăng nhập (`UserName`) | Mật khẩu | Cổng chạy |
| :--- | :--- | :--- | :--- |
| Quản trị viên (Admin) | `admin` | `admin123` | `run_admin.bat` |
| Huấn luyện viên (PT) | `pt01` | `trainer123` | `run_pt.bat` |
| Hội viên (Member) | `member01` | `member123` | `run_member.bat` |
| Hội viên (Member) | `nam.nguyen` | `member123` | `run_member.bat` |

---

## 6. Chạy kiểm thử (Unit & Integration Tests)

Sau khi môi trường `.venv` đã được cài đặt, chạy bộ test từ `source_code` bằng lệnh:
```powershell
.venv\Scripts\python.exe -m pytest SourceCode\tests -v
```

---

## 7. Xử lý sự cố thường gặp

- **Lỗi không tìm thấy Python (`Khong tim thay Python tren he thong`):**
  - Cài đặt lại Python 3.10 và chắc chắn đã tick **"Add Python to PATH"**, sau đó mở lại terminal / chạy lại file `.bat`.
- **Không kết nối được cơ sở dữ liệu MySQL:**
  - Đảm bảo **Docker Desktop** đang mở.
  - Chạy `docker ps` để kiểm tra container `gym_mysql_server` có đang chạy ở cổng `3306` hay không. Nếu chưa, chạy `docker compose up -d mysql` trong `source_code`.
- **Muốn xóa sạch dữ liệu cũ và nạp lại từ `Database/S3_Nhom05_DB.sql`:**
  ```powershell
  docker compose down -v
  docker compose up -d mysql
  ```
