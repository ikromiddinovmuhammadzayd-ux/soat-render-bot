#!/bin/bash
echo "====================================================="
echo "   SOAT BOT - LINUX VPS AUTOMATIC INSTALLER (24/7)"
echo "====================================================="

apt update && apt upgrade -y
apt install -y python3 python3-pip python3-venv git

mkdir -p /root/soat_bot
cd /root/soat_bot

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install aiogram telethon pyrogram tgcrypto

cp /root/soat_bot/soatbot.service /etc/systemd/system/soatbot.service
systemctl daemon-reload
systemctl enable soatbot
systemctl restart soatbot

echo "====================================================="
echo " ✅ BOT VPS SERVERDA 24/7 REJIMDA ISHGA TUSHDIRILDI!"
echo " Status: systemctl status soatbot"
echo " Loglar: journalctl -u soatbot -f"
echo "====================================================="
