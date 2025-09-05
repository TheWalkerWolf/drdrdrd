#!/usr/bin/env python3
"""
ProtonVPN Connector - автоматическое подключение к ProtonVPN серверам
"""
import os
import sys
import json
import subprocess
import requests
import time
from pathlib import Path


class ProtonVPNConnector:
    def __init__(self):
        self.config_dir = Path(__file__).parent / "protonvpn_configs"
        self.config_dir.mkdir(exist_ok=True)
        
        # ProtonVPN API endpoints
        self.api_base = "https://api.protonvpn.ch/vpn/logicals"
        self.servers_cache = None
        
    def get_servers(self):
        """Получить список доступных серверов"""
        try:
            response = requests.get(self.api_base, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"❌ Ошибка получения серверов: {e}")
            return None
    
    def filter_servers(self, servers, country="US", tier=0):
        """Фильтровать серверы по стране и тарифу"""
        if not servers:
            return []
        
        filtered = []
        for server in servers:
            if (server.get("Tier") == tier and 
                server.get("ExitCountry") == country and
                server.get("Status") == 1):  # Только активные серверы
                filtered.append(server)
        
        return filtered
    
    def download_config(self, server_id, username, password):
        """Скачать OpenVPN конфигурацию для сервера"""
        config_url = f"https://api.protonvpn.ch/vpn/config?ServerID={server_id}"
        
        try:
            response = requests.get(config_url, timeout=10)
            response.raise_for_status()
            
            config_content = response.text
            
            # Добавить аутентификацию
            auth_content = f"""auth-user-pass auth.txt
{config_content}"""
            
            # Сохранить конфигурацию
            config_file = self.config_dir / f"protonvpn_{server_id}.ovpn"
            with open(config_file, 'w') as f:
                f.write(auth_content)
            
            # Создать файл аутентификации
            auth_file = self.config_dir / "auth.txt"
            with open(auth_file, 'w') as f:
                f.write(f"{username}\n{password}")
            
            return config_file
            
        except Exception as e:
            print(f"❌ Ошибка скачивания конфигурации: {e}")
            return None
    
    def connect_openvpn(self, config_file):
        """Подключиться через OpenVPN"""
        try:
            # Проверить наличие OpenVPN
            result = subprocess.run(["where", "openvpn"], 
                                  capture_output=True, text=True)
            if result.returncode != 0:
                print("❌ OpenVPN не найден. Установите OpenVPN GUI")
                return False
            
            openvpn_path = result.stdout.strip().split('\n')[0]
            
            # Запустить OpenVPN
            cmd = [openvpn_path, "--config", str(config_file)]
            process = subprocess.Popen(cmd, 
                                     stdout=subprocess.PIPE, 
                                     stderr=subprocess.PIPE)
            
            print("🚀 Подключение к ProtonVPN...")
            print("📡 Для остановки нажмите Ctrl+C")
            
            # Ждать подключения
            time.sleep(5)
            
            # Проверить статус
            if process.poll() is None:
                print("✅ Подключение установлено!")
                return process
            else:
                stdout, stderr = process.communicate()
                print(f"❌ Ошибка подключения: {stderr.decode()}")
                return False
                
        except Exception as e:
            print(f"❌ Ошибка запуска OpenVPN: {e}")
            return False
    
    def get_best_server(self, country="US"):
        """Получить лучший сервер для страны"""
        servers = self.get_servers()
        if not servers:
            return None
        
        # Фильтровать бесплатные серверы
        free_servers = self.filter_servers(servers, country, tier=0)
        
        if not free_servers:
            print(f"❌ Нет бесплатных серверов в {country}")
            return None
        
        # Выбрать сервер с наименьшей нагрузкой
        best_server = min(free_servers, key=lambda x: x.get("Load", 100))
        return best_server
    
    def show_servers(self, country="US"):
        """Показать доступные серверы"""
        servers = self.get_servers()
        if not servers:
            return
        
        free_servers = self.filter_servers(servers, country, tier=0)
        
        print(f"🌍 Доступные серверы в {country}:")
        print("=" * 50)
        
        for server in free_servers[:10]:  # Показать первые 10
            name = server.get("Name", "Unknown")
            load = server.get("Load", 0)
            city = server.get("City", "Unknown")
            print(f"📍 {name} ({city}) - Нагрузка: {load}%")
    
    def setup_credentials(self):
        """Настройка учетных данных"""
        print("🔐 Настройка учетных данных ProtonVPN")
        print("=" * 40)
        
        username = input("Введите email: ").strip()
        password = input("Введите пароль: ").strip()
        
        if not username or not password:
            print("❌ Необходимо указать email и пароль")
            return None, None
        
        return username, password


def main():
    connector = ProtonVPNConnector()
    
    if len(sys.argv) < 2:
        print("ProtonVPN Connector")
        print("=" * 20)
        print("Использование:")
        print("  python protonvpn_connector.py list [страна]  - Показать серверы")
        print("  python protonvpn_connector.py connect [страна] - Подключиться")
        print("  python protonvpn_connector.py setup - Настроить учетные данные")
        print("\nПримеры:")
        print("  python protonvpn_connector.py list US")
        print("  python protonvpn_connector.py connect US")
        return
    
    command = sys.argv[1].lower()
    country = sys.argv[2] if len(sys.argv) > 2 else "US"
    
    if command == "list":
        connector.show_servers(country)
    
    elif command == "connect":
        # Настроить учетные данные
        username, password = connector.setup_credentials()
        if not username:
            return
        
        # Получить лучший сервер
        server = connector.get_best_server(country)
        if not server:
            return
        
        print(f"🎯 Выбран сервер: {server.get('Name')} ({server.get('City')})")
        
        # Скачать конфигурацию
        config_file = connector.download_config(
            server.get("ID"), username, password
        )
        if not config_file:
            return
        
        # Подключиться
        connector.connect_openvpn(config_file)
    
    elif command == "setup":
        connector.setup_credentials()
    
    else:
        print(f"❌ Неизвестная команда: {command}")


if __name__ == "__main__":
    main()
