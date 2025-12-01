@echo off 
title Yamato Bot - Portable Version 
color 0A 
echo ========================================== 
echo         🤖 YAMATO BOT PORTABLE 🤖 
echo ========================================== 
echo. 
echo 🔍 Checking Python installation... 
python --version 
if %ERRORLEVEL% neq 0 ( 
    echo ❌ Python not found! 
    echo Please install Python 3.10+ or higher 
    echo Download from: https://www.python.org/downloads/ 
    pause 
    exit /b 1 
) 
 
echo 📦 Installing dependencies... 
pip install -r requirements.txt --user --quiet 
if %ERRORLEVEL% neq 0 ( 
    echo ⚠️ Some dependencies failed to install, continuing anyway... 
) 
 
echo 🚀 Starting Yamato Bot Ecosystem... 
echo. 
python main.py 
echo. 
echo 👋 Bot stopped. 
pause 
