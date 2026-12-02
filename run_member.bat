@echo off
chcp 65001 >nul
title He Thong Gym - Cong Hoi Vien (Member Web)
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONPATH=%~dp0;%~dp0SourceCode;%PYTHONPATH%

echo ========================================================
echo  KHOI CHAY: CONG HOI VIEN THE THAO (MEMBER WEB)
echo ========================================================

rem 1. Tu dong kiem tra va thiet lap day du moi truong (Python, .venv, .env, pip, Docker)
call setup_env.bat
if errorlevel 1 (
    echo [LOI] Thiet lap moi truong that bai. Khong the khoi chay.
    pause
    exit /b 1
)

rem 2. Khoi chay ung dung giao dien
echo [RUN] Dang khoi chay giao dien...
".venv\Scripts\python.exe" SourceCode\main_member.py
if errorlevel 1 (
    echo.
    echo ========================================================
    echo [CANH BAO] Chuong trinh da ket thuc voi ma loi.
    echo ========================================================
    pause
)
