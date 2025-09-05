@echo off
echo 🔒 ProtonVPN + TLS Tunnel Launcher
echo ==================================
echo.

echo 1. Запуск ProtonVPN...
start "" "C:\Program Files\Proton Technologies\ProtonVPN\ProtonVPN.exe"
timeout /t 5 /nobreak >nul

echo 2. Ожидание подключения к ProtonVPN...
echo    Подключитесь к серверу в приложении ProtonVPN
echo    Нажмите Enter когда подключитесь...
pause

echo 3. Запуск TLS туннеля...
python service_manager.py start

echo.
echo ✅ Готово! Настройте приложение на SOCKS5: 127.0.0.1:1081
pause
