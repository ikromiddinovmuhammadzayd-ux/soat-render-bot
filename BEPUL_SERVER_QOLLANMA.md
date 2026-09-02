# 🚀 BOTNI BEPUL SERVERGA JOYLASHTIRISH VA 24/7 UZLUKSIZ ISHLATISH QO'LLANMASI

Ushbu qo'llanma orqali siz **Telegram Avto-Soat Boti**ni mutlaqo **BEPUL** va kompyuteringizni o'chirsangiz ham **24/7/365 uzluksiz** ishlaydigan serverlarga joylashtirishingiz mumkin.

---

## 🌟 3 TA ENG YAXSHI BEPUL VARIANT:

1. **Render.com (Eng oson, 100% Bepul + UptimeRobot bilan)**
2. **Koyeb.com (Tezkor va 24/7 uxlamaydigan free container)**
3. **Oracle Cloud Free VPS (100% Bepul Umrbod Linux VPS)**

---

## 1️⃣-USUL: RENDER.COM (TAVSIYA ETILADI 🌟)

Render.com har oy **750 soat BEPUL** server beradi. Bot har doim online turishi uchun UptimeRobot bilan birga ishlatiladi.

### Qadamlar:
1. **GitHub-ga yuklash:**
   - [GitHub.com](https://github.com) ga kiring va yangi repository (`soat_bot`) yarating.
   - Kompyuteringizdagi ushbu loyiha fayllarini GitHub-ga yuklang (`git push`).

2. **Render.com ga ulash:**
   - [Render.com](https://render.com) saytida ro'yxatdan o'ting (GitHub orqali kirish oson).
   - **New +** -> **Web Service** ni tanlang.
   - GitHub'dagi `soat_bot` respozitoriysini tanlang va `Connect` tugmasini bosing.

3. **Sozlamalar:**
   - **Name:** `soat-bot`
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python bot.py`
   - **Plan:** `Free` (0$/month)
   - **Create Web Service** tugmasini bosing.

4. **24/7 Uzluksiz Ishlatish (UptimeRobot):**
   - Render o'zining bepul xizmatini 15 daqiqa murojaat bo'lmasa uyqu rejimiga o'tkazadi.
   - Buni oldini olish uchun [UptimeRobot.com](https://uptimerobot.com) saytiga kiring (bepul).
   - **Add New Monitor** tugmasini bosing:
     - **Monitor Type:** `HTTP(s)`
     - **Friendly Name:** `Soat Bot`
     - **URL:** Render bergan havola (masalan: `https://soat-bot.onrender.com`)
     - **Monitoring Interval:** `5 minutes`
   - **Create Monitor** ni bosing. Bot endi **hech qachon o'chmaydi!**

---

## 2️⃣-USUL: KOYEB.COM (100% FREE 24/7 CONTAINTER)

Koyeb tekin Micro instance beradi va uxlash rejimisiz 24/7 ishlaydi.

### Qadamlar:
1. [Koyeb.com](https://koyeb.com) saytidan ro'yxatdan o'ting.
2. **Create App** tugmasini bosing.
3. Deploy usulini **GitHub** deb tanlang.
4. Repozitoriyangizni tanlang (`soat_bot`).
5. Koyeb loyihadagi `Dockerfile` ni avtomatik aniqlaydi va botni **24/7 bepul** ishga tushiradi.

---

## 3️⃣-USUL: ORACLE CLOUD ALWAYS FREE VPS (UMRBOD BEPUL VPS)

Oracle Cloud foydalanuvchilarga umrbod bepul 2 ta Linux VPS server ajratadi.

### Qadamlar:
1. [Oracle Cloud Free Tier](https://www.oracle.com/cloud/free/) saytiga kiring va akkount yarating.
2. **Ubuntu 22.04 LTS** VPS serverini (Always Free) yarating.
3. SSH orqali (MobaXterm/PuTTY) serverga bog'laning.
4. Server terminalida quyidagi buyruqni bosing:
```bash
cd /root && git clone YOUR_GITHUB_URL soat_bot && cd soat_bot && bash deploy_vps.sh
```
5. Tayyor! Bot Linux VPS serveringizda 24/7 uzluksiz rejimda ishlaydi.

---

## 🛠 TAYYORLANGAN FAYLLAR:
Loyiha jildida siz uchun barcha kerakli fayllar yaratildi va sozlangan:
- `requirements.txt` — Server uchun barcha kutubxonalar ro'yxati.
- `Dockerfile` — Docker va Koyeb serverlari uchun.
- `Procfile` — Render va PaaS platformalari uchun.
- `bot.py` — Health-check web serveri (port 8080) qo'shildi.
- `deploy_vps.sh` — Linux VPS uchun avtomatik o'rnatgich.
