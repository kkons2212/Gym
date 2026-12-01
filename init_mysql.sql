-- ====================================================================
-- HỆ THỐNG QUẢN LÝ PHÒNG TẬP THỂ THAO (GYM MANAGEMENT SYSTEM)
-- SCRIPT KHỞI TẠO CƠ SỞ DỮ LIỆU DOCKER MYSQL 8.0
-- Chuẩn hóa: 10 bảng vật lý DDL + Foreign Keys + Dữ liệu nền tảng
-- ====================================================================

SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

-- 1. TẠO CƠ SỞ DỮ LIỆU NẾU CHƯA TỒN TẠI
CREATE DATABASE IF NOT EXISTS `gym_management_db`
    DEFAULT CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE `gym_management_db`;

-- 2. TẠO CẤU TRÚC 10 BẢNG VẬT LÝ & RÀNG BUỘC KHÓA NGOẠI (MYSQL 8.0)

-- 2.1. Bảng Role (Phân quyền)
CREATE TABLE IF NOT EXISTS `Role` (
    `RoleID` VARCHAR(10) NOT NULL,
    `RoleName` VARCHAR(50) NULL,
    CONSTRAINT `PK_Role` PRIMARY KEY (`RoleID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2.2. Bảng User (Người dùng: Admin, PT, Member)
CREATE TABLE IF NOT EXISTS `User` (
    `UserName` VARCHAR(10) NOT NULL,
    `RoleID` VARCHAR(10) NOT NULL,
    `FullName` VARCHAR(50) NULL,
    `Phone` VARCHAR(20) NULL,
    `Email` VARCHAR(255) NULL,
    `PasswordHash` VARCHAR(255) NULL,
    `Gender` TINYINT NULL,
    `Status` VARCHAR(20) NULL,
    `created_at` DATE NULL,
    CONSTRAINT `PK_User` PRIMARY KEY (`UserName`),
    UNIQUE KEY `UQ_User_Phone` (`Phone`),
    CONSTRAINT `FK_User_Role` FOREIGN KEY (`RoleID`) REFERENCES `Role` (`RoleID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2.3. Bảng PackagePlan (Danh mục gói tập)
CREATE TABLE IF NOT EXISTS `PackagePlan` (
    `PlanId` VARCHAR(10) NOT NULL,
    `Name` VARCHAR(50) NULL,
    `Description` VARCHAR(255) NULL,
    `DurationDays` INT NULL,
    `Price` DECIMAL(19, 0) NULL,
    `MaxCheckInSessions` INT NULL,
    `is_PtIncluded` TINYINT NULL,
    `TotalPtSessions` INT NULL,
    `is_Active` TINYINT NULL,
    CONSTRAINT `PK_PackagePlan` PRIMARY KEY (`PlanId`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2.4. Bảng PTAvailability (Lịch rảnh của Huấn luyện viên)
CREATE TABLE IF NOT EXISTS `PTAvailability` (
    `AvailabilityId` VARCHAR(10) NOT NULL,
    `AvailableDate` DATE NULL,
    `StartTime` TIME NULL,
    `EndTime` TIME NULL,
    `is_Booked` TINYINT NULL,
    `PtID` VARCHAR(10) NOT NULL,
    CONSTRAINT `PK_PTAvailability` PRIMARY KEY (`AvailabilityId`),
    CONSTRAINT `FK_PTAvailability_User` FOREIGN KEY (`PtID`) REFERENCES `User` (`UserName`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2.5. Bảng PTTrainingSession (Ca huấn luyện 1-1 giữa Hội viên và PT)
CREATE TABLE IF NOT EXISTS `PTTrainingSession` (
    `PTSessionId` VARCHAR(10) NOT NULL,
    `SessionStartTime` DATE NULL,
    `SessionEndTime` DATE NULL,
    `Status` VARCHAR(20) NULL,
    `WorkoutNotes` VARCHAR(255) NULL,
    `RatingStars` TINYINT NULL,
    `ReviewComment` VARCHAR(255) NULL,
    `completed_at` DATE NULL,
    `MemberID` VARCHAR(10) NOT NULL,
    `PtID` VARCHAR(10) NOT NULL,
    `AvailabilityId` VARCHAR(10) NULL,
    CONSTRAINT `PK_PTTrainingSession` PRIMARY KEY (`PTSessionId`),
    CONSTRAINT `FK_PTTrainingSession_Member` FOREIGN KEY (`MemberID`) REFERENCES `User` (`UserName`) ON UPDATE CASCADE,
    CONSTRAINT `FK_PTTrainingSession_PT` FOREIGN KEY (`PtID`) REFERENCES `User` (`UserName`),
    CONSTRAINT `FK_PTTrainingSession_Availability` FOREIGN KEY (`AvailabilityId`) REFERENCES `PTAvailability` (`AvailabilityId`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2.6. Bảng MemberSubscription (Hợp đồng gói tập của Hội viên)
CREATE TABLE IF NOT EXISTS `MemberSubscription` (
    `SubscriptionId` VARCHAR(10) NOT NULL,
    `QrCode` VARCHAR(255) NULL,
    `StartDate` DATE NULL,
    `EndDate` DATE NULL,
    `RemainingCheckInSessions` INT NULL,
    `RemainingPtSessions` INT NULL,
    `FreezeStartDate` DATE NULL,
    `FreezeEndDate` DATE NULL,
    `Status` VARCHAR(20) NULL,
    `created_at` DATE NULL,
    `UserName` VARCHAR(10) NOT NULL,
    `AssignedPtId` VARCHAR(10) NULL,
    `PlanId` VARCHAR(10) NOT NULL,
    CONSTRAINT `PK_MemberSubscription` PRIMARY KEY (`SubscriptionId`),
    UNIQUE KEY `UQ_MemberSubscription_QrCode` (`QrCode`),
    CONSTRAINT `FK_MemberSubscription_User` FOREIGN KEY (`UserName`) REFERENCES `User` (`UserName`) ON UPDATE CASCADE,
    CONSTRAINT `FK_MemberSubscription_AssignedPt` FOREIGN KEY (`AssignedPtId`) REFERENCES `User` (`UserName`),
    CONSTRAINT `FK_MemberSubscription_PackagePlan` FOREIGN KEY (`PlanId`) REFERENCES `PackagePlan` (`PlanId`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2.7. Bảng CheckInLog (Nhật ký quét mã vào phòng tập)
CREATE TABLE IF NOT EXISTS `CheckInLog` (
    `CheckInId` VARCHAR(10) NOT NULL,
    `check_in_at` DATETIME NULL,
    `Status` VARCHAR(20) NULL,
    `DenialReason` VARCHAR(100) NULL,
    `SubscriptionId` VARCHAR(10) NOT NULL,
    `VerifiedByAdminId` VARCHAR(10) NULL,
    `UserName` VARCHAR(10) NOT NULL,
    CONSTRAINT `PK_CheckInLog` PRIMARY KEY (`CheckInId`),
    CONSTRAINT `FK_CheckInLog_Subscription` FOREIGN KEY (`SubscriptionId`) REFERENCES `MemberSubscription` (`SubscriptionId`),
    CONSTRAINT `FK_CheckInLog_User` FOREIGN KEY (`UserName`) REFERENCES `User` (`UserName`) ON UPDATE CASCADE,
    CONSTRAINT `FK_CheckInLog_Admin` FOREIGN KEY (`VerifiedByAdminId`) REFERENCES `User` (`UserName`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2.8. Bảng Invoice (Hóa đơn thanh toán POS & VietQR)
CREATE TABLE IF NOT EXISTS `Invoice` (
    `InvoiceId` VARCHAR(10) NOT NULL,
    `InvoiceCode` VARCHAR(255) NULL,
    `TransactionType` VARCHAR(50) NULL,
    `TotalAmount` DECIMAL(19, 0) NULL,
    `PaymentMethod` VARCHAR(100) NULL,
    `Status` VARCHAR(20) NULL,
    `RefundAmount` DECIMAL(19, 0) NULL,
    `RefundReason` VARCHAR(255) NULL,
    `paid_at` DATE NULL,
    `UserName` VARCHAR(10) NOT NULL,
    `SubscriptionId` VARCHAR(10) NOT NULL,
    `CreatedByAdminId` VARCHAR(10) NULL,
    CONSTRAINT `PK_Invoice` PRIMARY KEY (`InvoiceId`),
    UNIQUE KEY `UQ_Invoice_InvoiceCode` (`InvoiceCode`),
    CONSTRAINT `FK_Invoice_User` FOREIGN KEY (`UserName`) REFERENCES `User` (`UserName`) ON UPDATE CASCADE,
    CONSTRAINT `FK_Invoice_Subscription` FOREIGN KEY (`SubscriptionId`) REFERENCES `MemberSubscription` (`SubscriptionId`),
    CONSTRAINT `FK_Invoice_Admin` FOREIGN KEY (`CreatedByAdminId`) REFERENCES `User` (`UserName`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2.9. Bảng MemberBodyMetric (Chỉ số thể hình InBody của Hội viên)
CREATE TABLE IF NOT EXISTS `MemberBodyMetric` (
    `BodyMetricId` VARCHAR(10) NOT NULL,
    `WeightKg` DECIMAL(19, 0) NULL,
    `HeightCm` DECIMAL(19, 0) NULL,
    `SkeletalMuscleMass` DECIMAL(19, 0) NULL,
    `BodyFatPercentage` DECIMAL(19, 0) NULL,
    `Bmi` DECIMAL(19, 0) NULL,
    `Notes` VARCHAR(255) NULL,
    `measured_at` DATE NULL,
    `UserName` VARCHAR(10) NOT NULL,
    `PTSessionId` VARCHAR(10) NULL,
    `RecordedByPtId` VARCHAR(10) NULL,
    CONSTRAINT `PK_MemberBodyMetric` PRIMARY KEY (`BodyMetricId`),
    CONSTRAINT `FK_MemberBodyMetric_User` FOREIGN KEY (`UserName`) REFERENCES `User` (`UserName`) ON UPDATE CASCADE,
    CONSTRAINT `FK_MemberBodyMetric_PTSession` FOREIGN KEY (`PTSessionId`) REFERENCES `PTTrainingSession` (`PTSessionId`),
    CONSTRAINT `FK_MemberBodyMetric_RecordedByPt` FOREIGN KEY (`RecordedByPtId`) REFERENCES `User` (`UserName`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2.10. Bảng Notification (Hệ thống thông báo trong ứng dụng)
CREATE TABLE IF NOT EXISTS `Notification` (
    `NotificationId` VARCHAR(10) NOT NULL,
    `Title` VARCHAR(255) NOT NULL,
    `Message` VARCHAR(2000) NOT NULL,
    `IsRead` TINYINT(1) NOT NULL DEFAULT 0,
    `CreatedAt` DATE NOT NULL DEFAULT (CURRENT_DATE),
    `UserName` VARCHAR(10) NOT NULL,
    CONSTRAINT `PK_Notification` PRIMARY KEY (`NotificationId`),
    INDEX `IX_Notification_UserName_IsRead` (`UserName`, `IsRead`),
    CONSTRAINT `FK_Notification_User` FOREIGN KEY (`UserName`) REFERENCES `User` (`UserName`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. NẠP DỮ LIỆU NỀN TẢNG (SEED DATA)

-- 3.1. Nạp danh mục vai trò (Roles)
INSERT INTO `Role` (`RoleID`, `RoleName`) VALUES
('SUPERADMIN', 'Quản trị viên cấp cao'),
('ADMIN', 'Quản trị viên'),
('PT', 'Huấn luyện viên'),
('MEMBER', 'Hội viên')
ON DUPLICATE KEY UPDATE `RoleName` = VALUES(`RoleName`);

-- 3.2. Nạp người dùng mặc định (khớp User.verify_password)
INSERT INTO `User` (`UserName`, `RoleID`, `FullName`, `Phone`, `Email`, `PasswordHash`, `Gender`, `Status`, `created_at`) VALUES
('admin', 'ADMIN', 'Quản Trị Hệ Thống', '0901234567', 'admin@gymsystem.vn', 'admin123', 1, 'ACTIVE', CURDATE()),
('pt01', 'PT', 'Nguyễn Văn Thành (PT)', '0912345678', 'thanh.pt@gymsystem.vn', 'trainer123', 1, 'ACTIVE', CURDATE()),
('member01', 'MEMBER', 'Trần Văn An', '0987654322', 'an.tran@example.com', 'member123', 1, 'ACTIVE', CURDATE()),
('nam.nguyen', 'MEMBER', 'Nguyễn Hoàng Nam', '0987654321', 'nam.nguyen@gmail.com', 'member123', 1, 'ACTIVE', '2026-01-15')
ON DUPLICATE KEY UPDATE
    `RoleID` = VALUES(`RoleID`),
    `FullName` = VALUES(`FullName`),
    `PasswordHash` = VALUES(`PasswordHash`);

-- 3.3. Nạp danh mục gói tập chuẩn (Package Plans)
INSERT INTO `PackagePlan` (`PlanId`, `Name`, `Description`, `DurationDays`, `Price`, `MaxCheckInSessions`, `is_PtIncluded`, `TotalPtSessions`, `is_Active`) VALUES
('PLAN01', 'Gói 1 Tháng Tiêu Chuẩn', 'Tập gym không giới hạn giờ trong 30 ngày', 30, 500000, 30, 0, 0, 1),
('PLAN02', 'Gói 3 Tháng Thể Thao', 'Gồm 90 ngày tập gym kèm 5 buổi PT định hướng', 90, 1350000, 90, 1, 5, 1),
('PLAN03', 'Gói 6 Tháng Platinum', 'Tập gym 180 ngày kèm 10 buổi PT và tủ locker riêng', 180, 2500000, 180, 1, 10, 1),
('PLAN04', 'Gói 1 Năm VIP', 'Tập gym 365 ngày kèm 20 buổi PT và phòng xông hơi', 365, 4500000, 365, 1, 20, 1),
('PKG01', 'Gym Standard 1 Tháng', 'Tập luyện không giới hạn khung giờ, phòng tắm nóng lạnh, tủ locker tiêu chuẩn.', 30, 450000, 30, 0, 0, 1),
('PKG02', 'Gym Standard 3 Tháng', 'Tiết kiệm 150K, tặng 01 bình lắc GymPro, miễn phí đo InBody định kỳ.', 90, 1200000, 90, 0, 0, 1),
('PKG03', 'VIP Platinum 12 Tháng', 'Toàn quyền sử dụng Gym + Yoga + Xông hơi Sauna, tặng 02 buổi định hướng cùng PT.', 365, 4500000, 365, 0, 2, 1),
('PKG04', 'Gói HLV Kèm Riêng PT 1-1 (12 Buổi)', '1 kèm 1 giáo án cá nhân hóa, đo chỉ số InBody mỗi tuần, cam kết form chuẩn.', 60, 3600000, 12, 1, 12, 1),
('PKG05', 'Gói HLV Kèm Riêng PT 1-1 (24 Buổi)', 'Thực đơn dinh dưỡng chi tiết, theo dõi 24/7, cam kết tăng cơ giảm mỡ rõ rệt.', 90, 6800000, 24, 1, 24, 1)
ON DUPLICATE KEY UPDATE
    `Name` = VALUES(`Name`),
    `Description` = VALUES(`Description`);

-- 3.4. Nạp hợp đồng gói tập, hóa đơn và thông báo mẫu
INSERT IGNORE INTO `MemberSubscription` (
    `SubscriptionId`, `QrCode`, `StartDate`, `EndDate`,
    `RemainingCheckInSessions`, `RemainingPtSessions`,
    `Status`, `created_at`, `UserName`, `AssignedPtId`, `PlanId`
) VALUES
(
    'SUB-MEM01', 'GYM-member01-3D37D0F092E04571',
    CURDATE(), DATE_ADD(CURDATE(), INTERVAL 90 DAY),
    30, 5,
    'ACTIVE', CURDATE(), 'member01', 'pt01', 'PLAN02'
),
(
    'SUB001', 'QR-HV1001-PKG03-ACTIVE',
    '2026-01-15', '2027-01-15',
    350, 2,
    'ACTIVE', '2026-01-15', 'nam.nguyen', 'pt01', 'PKG03'
);

INSERT IGNORE INTO `Invoice` (`InvoiceId`, `InvoiceCode`, `TransactionType`, `TotalAmount`, `PaymentMethod`, `Status`, `paid_at`, `UserName`, `SubscriptionId`, `CreatedByAdminId`) VALUES
('INV001', 'INV-20260115-001', 'PACKAGE_REGISTRATION', 4500000, 'VIETQR', 'PAID', '2026-01-15', 'nam.nguyen', 'SUB001', 'admin');

INSERT IGNORE INTO `Notification` (`NotificationId`, `Title`, `Message`, `IsRead`, `CreatedAt`, `UserName`) VALUES
('NOTIF001', 'Chào mừng bạn đến với Gym Master!', 'Tài khoản của bạn đã được kích hoạt thành công. Thẻ hội viên và mã QR điểm danh đã sẵn sàng sử dụng.', 0, CURDATE(), 'member01'),
('NOTIF002', 'Nhắc lịch tập cá nhân', 'Bạn đã được phân công đồng hành cùng Huấn luyện viên Nguyễn Văn Thành (pt01). Hãy đặt lịch tập ngay trên hệ thống!', 0, CURDATE(), 'member01'),
('NOTIF003', 'Phân công học viên mới', 'Bạn vừa được chỉ định hướng dẫn cho hội viên Trần Văn An (member01). Vui lòng cập nhật lịch rảnh để học viên đặt lịch tập.', 0, CURDATE(), 'pt01');
