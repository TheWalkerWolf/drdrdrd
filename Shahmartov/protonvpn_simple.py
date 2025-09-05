#!/usr/bin/env python3
"""
ProtonVPN Simple Setup - упрощенная настройка ProtonVPN
"""
import os
import sys
import subprocess
import time
from pathlib import Path


class ProtonVPNSimple:
    def __init__(self):
        self.project_dir = Path(__file__).parent
        
    def check_protonvpn_installed(self):
        """Проверить, установлен ли ProtonVPN"""
        try:
            # Проверить в Program Files
            protonvpn_paths = [
                r"C:\Program Files\Proton Technologies\ProtonVPN\ProtonVPN.exe",
                r"C:\Program Files (x86)\Proton Technologies\ProtonVPN\ProtonVPN.exe",
                r"C:\Users\{}\AppData\Local\Programs\ProtonVPN\ProtonVPN.exe".format(os.getenv('USERNAME'))
            ]
            
            for path in protonvpn_paths:
                if os.path.exists(path):
                    return path
            
            return None
        except:
            return None
    
    def download_protonvpn(self):
        """Скачать ProtonVPN"""
        print("📥 Скачивание ProtonVPN...")
        print("=" * 30)
        print("1. Перейдите на https://protonvpn.com")
        print("2. Нажмите 'Download' → 'Windows'")
        print("3. Скачайте и установите приложение")
        print("4. Запустите установщик")
        print("\nПосле установки нажмите Enter...")
        input()
    
    def setup_account(self):
        """Настройка аккаунта ProtonVPN"""
        print("🔐 Настройка аккаунта ProtonVPN")
        print("=" * 35)
        print("1. Перейдите на https://protonvpn.com")
        print("2. Нажмите 'Get ProtonVPN Free'")
        print("3. Создайте аккаунт (email + пароль)")
        print("4. Подтвердите email")
        print("\nПосле регистрации нажмите Enter...")
        input()
    
    def launch_protonvpn(self):
        """Запустить ProtonVPN"""
        protonvpn_path = self.check_protonvpn_installed()
        
        if not protonvpn_path:
            print("❌ ProtonVPN не найден")
            print("Сначала установите ProtonVPN")
            return False
        
        try:
            print("🚀 Запуск ProtonVPN...")
            subprocess.Popen([protonvpn_path])
            time.sleep(3)
            print("✅ ProtonVPN запущен")
            return True
        except Exception as e:
            print(f"❌ Ошибка запуска: {e}")
            return False
    
    def show_instructions(self):
        """Показать инструкции по использованию"""
        print("\n📋 Инструкции по использованию")
        print("=" * 40)
        print("1. В приложении ProtonVPN:")
        print("   - Войдите в аккаунт")
        print("   - Выберите сервер в США")
        print("   - Нажмите 'Connect'")
        print()
        print("2. После подключения к ProtonVPN:")
        print("   - Запустите наш туннель:")
        print("     python service_manager.py start")
        print()
        print("3. Настройте приложение на SOCKS5:")
        print("   - Адрес: 127.0.0.1")
        print("   - Порт: 1081")
        print("   - Тип: SOCKS5")
        print()
        print("4. Теперь ваш трафик идет:")
        print("   Приложение → SOCKS5 → TLS туннель → ProtonVPN → Интернет")
    
    def create_launcher_script(self):
        """Создать скрипт для быстрого запуска"""
        script_content = '''@echo off
echo 🔒 ProtonVPN + TLS Tunnel Launcher
echo ==================================
echo.

echo 1. Запуск ProtonVPN...
start "" "C:\\Program Files\\Proton Technologies\\ProtonVPN\\ProtonVPN.exe"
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
'''
        
        script_path = self.project_dir / "launch_protonvpn.bat"
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(script_content)
        
        print(f"✅ Создан скрипт запуска: {script_path}")
    
    def main_menu(self):
        """Главное меню"""
        while True:
            print("\n🔒 ProtonVPN Simple Setup")
            print("=" * 25)
            print("1. Проверить установку ProtonVPN")
            print("2. Скачать ProtonVPN")
            print("3. Настроить аккаунт")
            print("4. Запустить ProtonVPN")
            print("5. Показать инструкции")
            print("6. Создать скрипт запуска")
            print("7. Выход")
            print()
            
            choice = input("Выберите действие (1-7): ").strip()
            
            if choice == "1":
                path = self.check_protonvpn_installed()
                if path:
                    print(f"✅ ProtonVPN найден: {path}")
                else:
                    print("❌ ProtonVPN не установлен")
            
            elif choice == "2":
                self.download_protonvpn()
            
            elif choice == "3":
                self.setup_account()
            
            elif choice == "4":
                self.launch_protonvpn()
            
            elif choice == "5":
                self.show_instructions()
            
            elif choice == "6":
                self.create_launcher_script()
            
            elif choice == "7":
                print("👋 До свидания!")
                break
            
            else:
                print("❌ Неверный выбор")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "quick":
        # Быстрый режим
        setup = ProtonVPNSimple()
        setup.create_launcher_script()
        print("\n🚀 Быстрый запуск:")
        print("1. Запустите: launch_protonvpn.bat")
        print("2. Подключитесь к ProtonVPN")
        print("3. Настройте приложение на SOCKS5: 127.0.0.1:1081")
    else:
        # Интерактивный режим
        setup = ProtonVPNSimple()
        setup.main_menu()


if __name__ == "__main__":
    main()
