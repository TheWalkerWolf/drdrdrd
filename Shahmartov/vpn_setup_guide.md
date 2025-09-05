# 🌐 Настройка собственного VPN сервера

## 📋 Варианты развертывания

### 1. **VPS провайдеры (рекомендуется):**
- **DigitalOcean** - $5/месяц
- **Linode** - $5/месяц  
- **Vultr** - $3.50/месяц
- **AWS EC2** - бесплатный тариф на 12 месяцев
- **Google Cloud** - $300 кредитов

### 2. **Готовые VPN решения:**

#### WireGuard (быстрый и современный):
```bash
# На сервере (Ubuntu/Debian)
sudo apt update
sudo apt install wireguard

# Генерация ключей
wg genkey | tee privatekey | wg pubkey > publickey
```

#### OpenVPN (проверенный):
```bash
# Установка OpenVPN
sudo apt install openvpn easy-rsa

# Настройка CA
make-cadir ~/openvpn-ca
cd ~/openvpn-ca
```

### 3. **Автоматические скрипты:**
- **PiVPN** - для Raspberry Pi
- **Algo VPN** - автоматическая настройка
- **Streisand** - множественные протоколы

## 🚀 Быстрая настройка WireGuard

### На сервере:
```bash
# 1. Установка
sudo apt update && sudo apt install wireguard

# 2. Генерация ключей
cd /etc/wireguard
sudo wg genkey | sudo tee server_private_key | sudo wg pubkey | sudo tee server_public_key

# 3. Создание конфигурации
sudo nano /etc/wireguard/wg0.conf
```

### Конфигурация сервера (wg0.conf):
```ini
[Interface]
PrivateKey = <server_private_key>
Address = 10.0.0.1/24
ListenPort = 51820
PostUp = iptables -A FORWARD -i %i -j ACCEPT; iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
PostDown = iptables -D FORWARD -i %i -j ACCEPT; iptables -t nat -D POSTROUTING -o eth0 -j MASQUERADE

[Peer]
PublicKey = <client_public_key>
AllowedIPs = 10.0.0.2/32
```

### На клиенте:
```ini
[Interface]
PrivateKey = <client_private_key>
Address = 10.0.0.2/24
DNS = 8.8.8.8

[Peer]
PublicKey = <server_public_key>
Endpoint = <server_ip>:51820
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 25
```

## 🔧 Настройка файрвола

```bash
# UFW (Ubuntu)
sudo ufw allow 51820/udp
sudo ufw allow ssh
sudo ufw enable

# iptables
sudo iptables -A INPUT -p udp --dport 51820 -j ACCEPT
sudo iptables -A FORWARD -i wg0 -j ACCEPT
sudo iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
```

## 📱 Подключение клиентов

### Windows:
1. Скачать WireGuard клиент
2. Импортировать конфигурацию
3. Подключиться

### Android/iOS:
1. Установить WireGuard app
2. Добавить туннель
3. Активировать

## 🛡️ Безопасность

### Рекомендации:
- Используйте сильные ключи (256-bit)
- Регулярно обновляйте сервер
- Настройте fail2ban
- Используйте нестандартные порты
- Включите логирование

### Дополнительная защита:
```bash
# fail2ban для защиты от брутфорса
sudo apt install fail2ban
sudo systemctl enable fail2ban

# Настройка автоматических обновлений
sudo apt install unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
```

## 💰 Стоимость

### Минимальная конфигурация:
- **VPS**: $3-5/месяц
- **Домен**: $10-15/год (опционально)
- **SSL сертификат**: Бесплатно (Let's Encrypt)

### Итого: ~$4-6/месяц

## 🎯 Преимущества собственного VPN:

✅ **Полный контроль** над сервером  
✅ **Нет логов** трафика  
✅ **Высокая скорость** (зависит от VPS)  
✅ **Неограниченный трафик**  
✅ **Множественные устройства**  
✅ **Кастомные настройки**  

## ⚠️ Важные моменты:

- Соблюдайте законы страны сервера
- Не используйте для незаконной деятельности
- Регулярно делайте бэкапы конфигураций
- Мониторьте использование ресурсов
