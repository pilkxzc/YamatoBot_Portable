@echo off
chcp 65001 >nul
title 🚀 YAMATO BOT LAUNCHER
color 0B

echo.
echo ════════════════════════════════════════════════════════════
echo    🚀 YAMATO BOT ECOSYSTEM LAUNCHER
echo ════════════════════════════════════════════════════════════
echo.

REM Перевірка Python
echo 🔍 Checking Python installation...
python --version
if %ERRORLEVEL% neq 0 (
    echo.
    echo ❌ Python not found!
    echo 📥 Download Python 3.10+ from: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo.
echo ✅ Python OK
echo.
echo 🚀 Starting Yamato Launcher...
echo ════════════════════════════════════════════════════════════
echo.

REM Запуск launcher
python launcher.py

REM Якщо виникла помилка
if errorlevel 1 (
    echo.
    echo ════════════════════════════════════════════════════════════
    echo    ⚠️  ERROR OCCURRED
    echo ════════════════════════════════════════════════════════════
    echo.
    pause
)

echo.
echo 👋 Launcher closed.
pause

