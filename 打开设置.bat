@echo off
chcp 65001 >nul
title 编辑水印设置
cd /d "%~dp0"
echo.
echo  正在打开 config.json，用记事本编辑后保存即可生效：
echo    signature_png : 签名 PNG 路径（放 signature 文件夹，留空则不显示）
echo    fields        : 各字段开关 true/false，location 填自定义地点
echo    style         : 字体、白边高度、颜色、字号等
echo.
start notepad "%~dp0config.json"
timeout /t 2 >nul
