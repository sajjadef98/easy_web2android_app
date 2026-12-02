@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 easy_web2android_app_v2_6_1.py
) else (
  python easy_web2android_app_v2_6_1.py
)
if errorlevel 1 pause
