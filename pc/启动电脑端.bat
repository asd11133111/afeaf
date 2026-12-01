@echo off
chcp 65001 >nul
cd /d "%~dp0"
python ota_pc.py
if errorlevel 1 (
  echo.
  echo [错误] 启动失败，请确认已安装 Python 3 并加入 PATH。
  pause
)
