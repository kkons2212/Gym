"""OOP mock repository wrappers around UI/mock_data.py and SettingsPage.STAFF_LIST.

Preserves exact existing mock portal datasets and mutation behaviors without
introducing new features.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from mock_data import INVOICES, MEMBERS, PACKAGES, SCHEDULE_SLOTS, TRAINERS

STAFF_LIST: List[Dict[str, Any]] = [
    {
        "username": "admin",
        "name": "Nguyễn Quản Trị",
        "email": "admin@gymsystem.vn",
        "phone": "0900000001",
        "role": "ADMIN",
        "status": "Hoạt động",
    },
    {
        "username": "admin02",
        "name": "Lê Thị Thu Ngân",
        "email": "ngan.le@gymsystem.vn",
        "phone": "0901234567",
        "role": "STAFF",
        "status": "Hoạt động",
    },
    {
        "username": "pt_hung",
        "name": "Nguyễn Văn Hưng",
        "email": "hung.pt@gymsystem.vn",
        "phone": "0900000002",
        "role": "PT",
        "status": "Hoạt động",
    },
    {
        "username": "pt_mai",
        "name": "Trần Thị Mai",
        "email": "mai.pt@gymsystem.vn",
        "phone": "0903344556",
        "role": "PT",
        "status": "Hoạt động",
    },
]


class MockPackagePlanRepository:
    """Mock repository wrapping UI.mock_data.PACKAGES."""

    def __init__(
        self, packages: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        self._packages: List[Dict[str, Any]] = (
            packages if packages is not None else deepcopy(PACKAGES)
        )

    def get_all(self) -> List[Dict[str, Any]]:
        """Return all mock package plan dictionaries."""
        return [dict(pkg) for pkg in self._packages]

    def get_by_id(self, plan_id: str) -> Optional[Dict[str, Any]]:
        """Find a mock package plan by its id."""
        for pkg in self._packages:
            if pkg.get("id") == plan_id:
                return dict(pkg)
        return None


class MockInvoiceRepository:
    """Mock repository wrapping UI.mock_data.INVOICES."""

    def __init__(
        self, invoices: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        self._invoices: List[Dict[str, Any]] = (
            invoices if invoices is not None else deepcopy(INVOICES)
        )

    def get_all(self) -> List[Dict[str, Any]]:
        """Return all mock invoice dictionaries."""
        return list(self._invoices)

    def get_by_code(self, code: str) -> Optional[Dict[str, Any]]:
        """Return a mock invoice matching the given code."""
        for inv in self._invoices:
            if inv.get("code") == code:
                return inv
        return None

    def filter_invoices(
        self, status_filter: str = "ALL", query: str = ""
    ) -> List[Dict[str, Any]]:
        """Filter invoices by status tag (ALL/PAID/REFUNDED) and search query."""
        q = (query or "").lower()
        filtered: List[Dict[str, Any]] = []
        for inv in self._invoices:
            status_text = inv.get("status", "Đã thanh toán")
            is_paid = status_text in ("Đã thanh toán", "PAID")

            if status_filter == "PAID" and not is_paid:
                continue
            if status_filter == "REFUNDED" and is_paid:
                continue

            matches_query = (
                q in str(inv.get("code", "")).lower()
                or q in str(inv.get("member_name", "")).lower()
                or q in str(inv.get("package_name", "")).lower()
            )
            if matches_query:
                filtered.append(inv)
        return filtered

    def mark_refunded(self, code: str) -> Optional[Dict[str, Any]]:
        """Mark a mock invoice as refunded, preserving InvoiceHistoryPage behavior."""
        invoice = self.get_by_code(code)
        if invoice is None:
            return None
        invoice["status"] = "Đã hoàn tiền"
        return invoice


class MockPtScheduleRepository:
    """Mock repository wrapping TRAINERS, MEMBERS, and SCHEDULE_SLOTS."""

    def __init__(
        self,
        slots: Optional[List[Dict[str, Any]]] = None,
        trainers: Optional[List[Dict[str, Any]]] = None,
        members: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        self._slots: List[Dict[str, Any]] = (
            slots if slots is not None else deepcopy(SCHEDULE_SLOTS)
        )
        self._trainers: List[Dict[str, Any]] = (
            trainers if trainers is not None else deepcopy(TRAINERS)
        )
        self._members: List[Dict[str, Any]] = (
            members if members is not None else deepcopy(MEMBERS)
        )

    def get_trainers(self) -> List[Dict[str, Any]]:
        """Return mock personal trainers."""
        return [dict(pt) for pt in self._trainers]

    def get_members(self) -> List[Dict[str, Any]]:
        """Return mock gym members."""
        return [dict(m) for m in self._members]

    def get_all_slots(self) -> List[Dict[str, Any]]:
        """Return all mock schedule slots."""
        return list(self._slots)

    def get_slots_by_trainer(self, trainer_name: str) -> List[Dict[str, Any]]:
        """Return schedule slots filtered by trainer name."""
        return [
            slot for slot in self._slots if slot.get("pt") == trainer_name
        ]

    def add_slot(
        self,
        pt_name: str,
        time_range: str,
        member_name: str,
        status: str = "Đã xác nhận",
        slot_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Append a newly booked slot matching PtSchedulePage.book_schedule_slot."""
        entry: Dict[str, Any] = {
            "pt": pt_name,
            "time": time_range,
            "member": member_name,
            "status": status,
        }
        if slot_date is not None:
            entry["date"] = slot_date
        self._slots.append(entry)
        return entry

    def confirm_slot(
        self,
        pt_name: str,
        time_range: str,
        member_name: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Confirm a matching slot by setting status to 'Đã xác nhận'."""
        for slot in self._slots:
            if slot.get("pt") != pt_name or slot.get("time") != time_range:
                continue
            if member_name is not None and slot.get("member") != member_name:
                continue
            slot["status"] = "Đã xác nhận"
            return slot
        return None


class MockReportRepository:
    """Mock repository providing DashboardPage KPI, chart, and summary datasets."""

    _KPI_CARDS: List[Dict[str, Any]] = [
        {
            "title": "Doanh Thu Tháng Này",
            "value": "184,500,000 đ",
            "subtitle": "Tăng 18.2% so với tháng trước",
            "delta": "+18.2%",
            "positive": True,
        },
        {
            "title": "Hội Viên Đang Hoạt Động",
            "value": "1,248",
            "subtitle": "64 hội viên đăng ký mới tuần này",
            "delta": "+5.4%",
            "positive": True,
        },
        {
            "title": "Buổi PT Hoàn Tất",
            "value": "382 buổi",
            "subtitle": "Tỷ lệ tham gia đúng hẹn 98.4%",
            "delta": "+3.1%",
            "positive": True,
        },
        {
            "title": "Lượt Check-in Hôm Nay",
            "value": "142 lượt",
            "subtitle": "Đạt 85% công suất tối đa phòng tập",
            "delta": "Ổn định",
            "positive": True,
        },
    ]

    _PEAK_HOURS: Dict[str, List[Any]] = {
        "hours": [f"{h:02d}h" for h in range(6, 22)],
        "checkins": [
            12, 28, 45, 30, 18, 15, 20, 22, 35, 58, 82, 95, 70, 48, 25, 10
        ],
    }

    _REVENUE_BREAKDOWN: Dict[str, List[Any]] = {
        "packages": [
            "VIP Platinum", "PT 1-1", "Standard 3M", "Standard 1M", "Khác"
        ],
        "shares": [42, 28, 16, 10, 4],
    }

    _OPERATIONAL_SUMMARY: List[Tuple[str, str]] = [
        ("Tổng số hóa đơn giao dịch:", "342 hóa đơn"),
        ("Giá trị đơn hàng trung bình (AOV):", "1,850,000 đ"),
        ("Tỷ lệ gia hạn hợp đồng (Renewal rate):", "78.6%"),
        (
            "Đánh giá trung bình từ học viên PT:",
            "4.92 / 5.0 ⭐ (186 lượt đánh giá)",
        ),
    ]

    def get_kpi_cards(self) -> List[Dict[str, Any]]:
        """Return the 4 KPI card definitions for DashboardPage."""
        return deepcopy(self._KPI_CARDS)

    def get_peak_hours(self) -> Dict[str, List[Any]]:
        """Return hourly check-in volume data for the peak-hours bar chart."""
        return deepcopy(self._PEAK_HOURS)

    def get_revenue_breakdown(self) -> Dict[str, List[Any]]:
        """Return revenue distribution shares for the breakdown pie chart."""
        return deepcopy(self._REVENUE_BREAKDOWN)

    def get_operational_summary(self) -> List[Tuple[str, str]]:
        """Return monthly operational summary key-value rows."""
        return list(self._OPERATIONAL_SUMMARY)


class MockStaffRepository:
    """Mock repository wrapping SettingsPage.STAFF_LIST."""

    def __init__(
        self, staff_store: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        self._staff: List[Dict[str, Any]] = (
            staff_store if staff_store is not None else deepcopy(STAFF_LIST)
        )

    def get_all(self) -> List[Dict[str, Any]]:
        """Return all staff records."""
        return list(self._staff)

    def get_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Return a staff record matching username."""
        for staff in self._staff:
            if staff.get("username") == username:
                return staff
        return None

    def add_staff(self, staff_data: Dict[str, Any]) -> Dict[str, Any]:
        """Append a new staff dictionary to the mock store."""
        record = dict(staff_data)
        self._staff.append(record)
        return record

    def toggle_status(self, username: str) -> Optional[Dict[str, Any]]:
        """Toggle staff status between 'Hoạt động' and 'Tạm khóa'."""
        staff = self.get_by_username(username)
        if staff is None:
            return None
        new_status = (
            "Tạm khóa" if staff.get("status") == "Hoạt động" else "Hoạt động"
        )
        staff["status"] = new_status
        return staff


class MockPtPortalRepository:
    """Mock repository wrapping PtPortalWindow weekly schedule, students, and availability."""

    def __init__(
        self,
        trainers: Optional[List[Dict[str, Any]]] = None,
        members: Optional[List[Dict[str, Any]]] = None,
        base_date: Optional[date] = None,
        schedule_sessions: Optional[List[Dict[str, Any]]] = None,
        availability_slots: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        self._today = base_date or datetime.today().date()
        monday = self._today - timedelta(days=self._today.weekday())
        self._week_days = [monday + timedelta(days=i) for i in range(7)]
        self._trainers = (
            trainers if trainers is not None else deepcopy(TRAINERS)
        )
        self._members = (
            members if members is not None else deepcopy(MEMBERS)
        )
        self._schedule_sessions = (
            schedule_sessions
            if schedule_sessions is not None
            else self._build_default_schedule_sessions(self._week_days)
        )
        self._availability_slots = (
            availability_slots
            if availability_slots is not None
            else self._build_default_availability_slots(self._week_days)
        )

    @staticmethod
    def _build_default_schedule_sessions(
        week_days: List[date],
    ) -> List[Dict[str, Any]]:
        return [
            {
                "date": week_days[0],
                "time": "08:00 - 09:00",
                "member": "Trần Thị Thu Thảo",
                "topic": "Khởi động & Cardio sức bền",
                "status": "Đã hoàn thành",
            },
            {
                "date": week_days[1],
                "time": "09:00 - 10:00",
                "member": "Lê Anh Tuấn",
                "topic": "Tăng cơ lưng xô & tay trước",
                "status": "Đã hoàn thành",
            },
            {
                "date": week_days[2],
                "time": "07:00 - 08:00",
                "member": "Nguyễn Hoàng Nam",
                "topic": "Tăng cơ ngực & tay sau",
                "status": "Đã xác nhận",
            },
            {
                "date": week_days[2],
                "time": "09:00 - 10:00",
                "member": "Hoàng Văn Đạt",
                "topic": "Cardio HIIT & giảm mỡ",
                "status": "Đã xác nhận",
            },
            {
                "date": week_days[2],
                "time": "15:00 - 16:00",
                "member": "",
                "topic": "Sẵn sàng nhận học viên",
                "status": "Còn trống",
            },
            {
                "date": week_days[2],
                "time": "18:00 - 19:00",
                "member": "Lê Quốc Thịnh",
                "topic": "Chân đùi & Squat chuyên sâu",
                "status": "Đã xác nhận",
            },
            {
                "date": week_days[3],
                "time": "08:00 - 09:00",
                "member": "Vũ Mai Phương",
                "topic": "Giáo án mông đùi nữ",
                "status": "Đã xác nhận",
            },
            {
                "date": week_days[3],
                "time": "17:30 - 18:30",
                "member": "Đỗ Bích Ngọc",
                "topic": "Thể lực & Core bụng",
                "status": "Đã xác nhận",
            },
            {
                "date": week_days[4],
                "time": "07:00 - 08:00",
                "member": "Phạm Quốc Dũng",
                "topic": "Phục hồi chức năng cơ",
                "status": "Đã xác nhận",
            },
            {
                "date": week_days[4],
                "time": "18:00 - 19:00",
                "member": "Nguyễn Hoàng Nam",
                "topic": "Kiểm tra form Deadlift",
                "status": "Đã xác nhận",
            },
            {
                "date": week_days[5],
                "time": "09:00 - 10:00",
                "member": "Hoàng Văn Đạt",
                "topic": "Tổng hợp toàn thân",
                "status": "Đã xác nhận",
            },
            {
                "date": week_days[6],
                "time": "15:00 - 16:00",
                "member": "",
                "topic": "Ca trống cuối tuần",
                "status": "Còn trống",
            },
        ]

    @staticmethod
    def _build_default_availability_slots(
        week_days: List[date],
    ) -> List[Dict[str, Any]]:
        return [
            {
                "date": week_days[0],
                "time": "08:00 - 09:00",
                "status": "BOOKED",
                "member": "Trần Thị Thu Thảo",
            },
            {
                "date": week_days[1],
                "time": "09:00 - 10:00",
                "status": "BOOKED",
                "member": "Lê Anh Tuấn",
            },
            {
                "date": week_days[2],
                "time": "07:00 - 08:00",
                "status": "BOOKED",
                "member": "Nguyễn Hoàng Nam",
            },
            {
                "date": week_days[2],
                "time": "09:00 - 10:00",
                "status": "BOOKED",
                "member": "Hoàng Văn Đạt",
            },
            {
                "date": week_days[2],
                "time": "15:00 - 16:00",
                "status": "OPEN",
                "member": "",
            },
            {
                "date": week_days[2],
                "time": "18:00 - 19:00",
                "status": "BOOKED",
                "member": "Lê Quốc Thịnh",
            },
            {
                "date": week_days[3],
                "time": "08:00 - 09:00",
                "status": "BOOKED",
                "member": "Vũ Mai Phương",
            },
            {
                "date": week_days[3],
                "time": "16:00 - 17:00",
                "status": "OPEN",
                "member": "",
            },
            {
                "date": week_days[4],
                "time": "07:00 - 08:00",
                "status": "OPEN",
                "member": "",
            },
            {
                "date": week_days[4],
                "time": "17:30 - 18:30",
                "status": "OPEN",
                "member": "",
            },
            {
                "date": week_days[5],
                "time": "09:00 - 10:00",
                "status": "OPEN",
                "member": "",
            },
            {
                "date": week_days[6],
                "time": "15:00 - 16:00",
                "status": "OPEN",
                "member": "",
            },
        ]

    def get_today(self) -> date:
        return self._today

    def get_week_days(self) -> List[date]:
        return list(self._week_days)

    def get_default_pt(self) -> Dict[str, Any]:
        return dict(self._trainers[0])

    def get_students(self, keyword: str = "") -> List[Dict[str, Any]]:
        """Filter mock students by name, phone, or member code."""
        kw = (keyword or "").strip().lower()
        if not kw:
            return [dict(m) for m in self._members]
        return [
            dict(m)
            for m in self._members
            if kw in str(m.get("name", "")).lower()
            or kw in str(m.get("phone", ""))
            or kw in str(m.get("code", "")).lower()
        ]

    def get_schedule_sessions(
        self, target_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """Return weekly schedule sessions, optionally filtered to a single date."""
        if target_date is None:
            return list(self._schedule_sessions)
        return [
            s for s in self._schedule_sessions if s.get("date") == target_date
        ]

    def complete_session(
        self, slot_date: date, time_range: str, member_name: str
    ) -> Optional[Dict[str, Any]]:
        """Mark a scheduled session as completed."""
        for session in self._schedule_sessions:
            if (
                session.get("date") == slot_date
                and session.get("time") == time_range
                and session.get("member") == member_name
            ):
                session["status"] = "Đã hoàn thành"
                return session
        return None

    def get_availability_slots(
        self, target_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """Return availability slots, optionally filtered to a single date."""
        if target_date is None:
            return list(self._availability_slots)
        return [
            s for s in self._availability_slots if s.get("date") == target_date
        ]

    def add_availability_slot(
        self, slot_date: date, time_range: str
    ) -> Dict[str, Any]:
        """Add an OPEN availability slot for the given date and time range."""
        slot = {
            "date": slot_date,
            "time": time_range,
            "status": "OPEN",
            "member": "",
        }
        self._availability_slots.append(slot)
        return slot

    def remove_availability_slot(
        self, slot_date: date, time_range: str
    ) -> bool:
        """Remove an availability slot matching date and time range."""
        for idx, slot in enumerate(self._availability_slots):
            if (
                slot.get("date") == slot_date
                and slot.get("time") == time_range
            ):
                del self._availability_slots[idx]
                return True
        return False
