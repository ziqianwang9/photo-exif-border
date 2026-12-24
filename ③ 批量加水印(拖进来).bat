@echo off
chcp 65001 >nul
title 照片加信息边框
cd /d "%~dp0"
if "%~1"=="" (
  "照片加水印.exe"
) else (
  :loop
  if "%~1"=="" goto :done
  "照片加水印.exe" "%~1"
  shift
  goto :loop
  :done
)
pause
