@echo off 
title Yamato Bot - Dependency Installer 
color 0A 
echo Installing all required dependencies... 
echo. 
pip install --upgrade pip 
pip install -r requirements.txt 
echo. 
echo ✅ Dependencies installed! 
echo Now you can run start_yamato.bat 
pause 
