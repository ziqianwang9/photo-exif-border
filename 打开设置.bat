@echo off
chcp 65001 >nul
cd /d "%~dp0"
start "" "%~dp0照片加水印.exe" --settings
