@echo off
echo 🔒 ProtonVPN Quick Connect
echo =========================
echo.
echo Выберите действие:
echo 1. Показать серверы в США
echo 2. Подключиться к серверу в США
echo 3. Показать серверы в других странах
echo 4. Настроить учетные данные
echo.
set /p choice="Введите номер (1-4): "

if "%choice%"=="1" (
    python protonvpn_connector.py list US
    pause
) else if "%choice%"=="2" (
    python protonvpn_connector.py connect US
) else if "%choice%"=="3" (
    set /p country="Введите код страны (US, UK, DE, etc.): "
    python protonvpn_connector.py list %country%
    pause
) else if "%choice%"=="4" (
    python protonvpn_connector.py setup
    pause
) else (
    echo ❌ Неверный выбор
    pause
)
