@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在安装 USB 通信依赖 pymobiledevice3 ...
python -m pip install -U pymobiledevice3
echo.
echo 完成后请确保已安装 iTunes（Apple USB 驱动），然后运行 启动电脑端.bat
pause
