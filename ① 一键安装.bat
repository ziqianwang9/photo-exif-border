@echo off
chcp 65001 >nul
title 照片 EXIF 信息边框 - 安装
cd /d "%~dp0"
echo.
echo  正在安装右键菜单，请稍候...
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0安装右键菜单.ps1"
echo.
echo  安装窗口已关闭。装好后选中照片右键即可看到「照片加信息边框」。
echo  首次使用请先双击「打开设置.bat」放好签名 PNG、选好要显示的字段。
echo.
pause
