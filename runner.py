# runner.py
import asyncio
import sqlite3
import datetime
import logging
import os
from typing import Dict, List, Tuple

# Script joylashgan katalogni ishchi katalog sifatida o'rnatish
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.errors import (
    AuthKeyUnregisteredError, UserDeactivatedError, SessionRevokedError,
    SessionExpiredError, UnauthorizedError, FloodWaitError
)
from pyrogram import Client as PyrogramClient
from pyrogram.errors import AuthKeyUnregistered, UserDeactivated, SessionRevoked, SessionExpired, Unauthorized, FloodWait

import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

DB_PATH = "users.db"

def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn

def init_db():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                session_string TEXT,
                is_vip INTEGER DEFAULT 0,
                custom_name TEXT,
                font_style TEXT DEFAULT 'bold',
                is_active INTEGER DEFAULT 1,
                custom_bio TEXT,
                balance INTEGER DEFAULT 0,
                referral_count INTEGER DEFAULT 0,
                referred_by INTEGER,
                vip_expiry TEXT,
                is_blocked INTEGER DEFAULT 0,
                username TEXT,
                full_name TEXT
            )
        """)
        
        cursor.execute("PRAGMA table_info(users)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if "font_style" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN font_style TEXT DEFAULT 'bold'")
        if "is_active" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 1")
        if "custom_bio" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN custom_bio TEXT")
        if "balance" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN balance INTEGER DEFAULT 0")
        if "referral_count" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN referral_count INTEGER DEFAULT 0")
        if "referred_by" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN referred_by INTEGER")
        if "vip_expiry" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN vip_expiry TEXT")
        if "is_blocked" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN is_blocked INTEGER DEFAULT 0")
        if "username" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN username TEXT")
        if "full_name" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN full_name TEXT")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS admin_chats (
                user_id INTEGER PRIMARY KEY
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vip_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_value TEXT UNIQUE,
                added_at TEXT
            )
        """)

        # Shikoyat va takliflar jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                full_name TEXT,
                content TEXT,
                media_type TEXT,
                media_id TEXT,
                status TEXT DEFAULT 'pending',
                admin_reply TEXT,
                created_at TEXT
            )
        """)

        # So'rovnomalar (Polls & Surveys) jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS surveys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                question TEXT,
                options TEXT,
                poll_id TEXT,
                created_at TEXT,
                is_active INTEGER DEFAULT 1
            )
        """)

        # So'rovnoma ovozlari jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS survey_votes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                survey_id INTEGER,
                user_id INTEGER,
                option_index INTEGER,
                created_at TEXT,
                UNIQUE(survey_id, user_id)
            )
        """)

        # Dinamik tariflar jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tariffs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price INTEGER NOT NULL,
                duration_type TEXT NOT NULL DEFAULT 'month',
                duration_value INTEGER NOT NULL DEFAULT 1,
                description TEXT DEFAULT '',
                is_active INTEGER DEFAULT 1,
                created_at TEXT
            )
        """)

        # Qo'lda to'lov so'rovlari jadvali
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payment_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                tariff_id INTEGER,
                tariff_name TEXT,
                amount INTEGER NOT NULL DEFAULT 0,
                duration_days INTEGER NOT NULL DEFAULT 30,
                status TEXT DEFAULT 'pending',
                admin_id INTEGER,
                created_at TEXT,
                processed_at TEXT
            )
        """)

        cursor.execute("SELECT COUNT(*) FROM tariffs")
        if cursor.fetchone()[0] == 0:
            now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            default_tariffs = [
                ("Standard ⏰", 1000, "month", 1, "Reklamasiz avto-soat", 1, now_str),
                ("Plus ✨", 3000, "month", 1, "Bioga soat va chiroyli fontlar", 1, now_str),
                ("Premium VIP ⭐", 7000, "month", 1, "Barcha 20 ta font + Reklamasiz + VIP", 1, now_str),
                ("Umrbod VIP 👑", 15000, "year", 15, "15 yillik cheksiz VIP imkoniyatlar", 1, now_str),
            ]
            cursor.executemany("""
                INSERT INTO tariffs (name, price, duration_type, duration_value, description, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, default_tariffs)

        conn.commit()

def add_admin_chat(user_id: int):
    init_db()
    with get_db() as conn:
        conn.execute("INSERT OR IGNORE INTO admin_chats (user_id) VALUES (?)", (user_id,))
        conn.commit()

def get_admin_chats() -> list:
    init_db()
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM admin_chats")
        rows = cursor.fetchall()
        return [r[0] for r in rows]

def check_user_vip_status(user_id: int, is_vip: int, vip_expiry: str) -> bool:
    if is_vip == 1:
        if vip_expiry:
            try:
                exp_dt = datetime.datetime.strptime(vip_expiry, "%Y-%m-%d %H:%M:%S")
                if datetime.datetime.now() > exp_dt:
                    with get_db() as conn:
                        conn.execute("UPDATE users SET is_vip = 0 WHERE user_id = ?", (user_id,))
                        conn.commit()
                    return False
            except Exception:
                pass
        return True
    return False

def get_active_users() -> List[Tuple]:
    init_db()
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT user_id, session_string, font_style, custom_bio, custom_name, is_vip, vip_expiry FROM users WHERE session_string IS NOT NULL AND is_active = 1"
        )
        rows = cursor.fetchall()

    sanitized_rows = []
    for uid, sess, font_st, bio, name, is_vip, vip_exp in rows:
        user_is_vip = check_user_vip_status(uid, is_vip, vip_exp)
        if not user_is_vip:
            font_st = "standard"
            bio = config.DEFAULT_BIO
        sanitized_rows.append((uid, sess, font_st, bio, name))
    return sanitized_rows

def calculate_tariff_days(duration_type: str, duration_value: int) -> int:
    val = max(1, int(duration_value))
    if duration_type == "day":
        return val
    if duration_type == "year":
        return val * 365
    return val * 30

def format_duration_uz(duration_type: str, duration_value: int) -> str:
    if duration_type == "day":
        return f"{duration_value} kun"
    if duration_type == "year":
        return f"{duration_value} yil"
    return f"{duration_value} oy"

def _row_to_tariff(row) -> dict:
    return {
        "id": row[0],
        "name": row[1],
        "price": row[2],
        "duration_type": row[3],
        "duration_value": row[4],
        "description": row[5] or "",
        "is_active": row[6],
        "days": calculate_tariff_days(row[3], row[4]),
    }

def get_all_tariffs(only_active: bool = True) -> List[dict]:
    init_db()
    with get_db() as conn:
        cursor = conn.cursor()
        if only_active:
            cursor.execute(
                "SELECT id, name, price, duration_type, duration_value, description, is_active FROM tariffs WHERE is_active = 1 ORDER BY price ASC, id ASC"
            )
        else:
            cursor.execute(
                "SELECT id, name, price, duration_type, duration_value, description, is_active FROM tariffs ORDER BY id ASC"
            )
        return [_row_to_tariff(r) for r in cursor.fetchall()]

def get_tariff_by_id(tariff_id: int):
    init_db()
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, name, price, duration_type, duration_value, description, is_active FROM tariffs WHERE id = ?",
            (tariff_id,)
        )
        row = cursor.fetchone()
        return _row_to_tariff(row) if row else None

def create_tariff(name: str, price: int, duration_type: str, duration_value: int, description: str = "") -> int:
    init_db()
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tariffs (name, price, duration_type, duration_value, description, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 1, ?)
        """, (name, price, duration_type, duration_value, description, now_str))
        conn.commit()
        return cursor.lastrowid

def update_tariff(tariff_id: int, **fields):
    allowed = {"name", "price", "duration_type", "duration_value", "description", "is_active"}
    updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
    if not updates:
        return
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [tariff_id]
    with get_db() as conn:
        conn.execute(f"UPDATE tariffs SET {set_clause} WHERE id = ?", values)
        conn.commit()

def delete_tariff(tariff_id: int):
    with get_db() as conn:
        conn.execute("DELETE FROM tariffs WHERE id = ?", (tariff_id,))
        conn.commit()

def deactivate_user(user_id: int):
    with get_db() as conn:
        conn.execute("UPDATE users SET is_active = 0 WHERE user_id = ?", (user_id,))
        conn.commit()

async def cleanup_user_telegram_profile(user_id: int, full_logout: bool = False):
    """
    User soatni to'xtatganda yoki akkauntni uzganda:
    1. Telegram profildan last_name (soat) va bio (reklama) matnlarini to'liq olib tashlaydi.
    2. original first_name (yoki custom_name) ni tiklaydi.
    3. Agar full_logout = True bo'lsa, Telegram seansini log_out (sign out) qiladi.
    4. Ma'lumotlar bazasida is_active=0 va (full_logout bo'lsa) session_string=NULL qiladi.
    """
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT session_string, custom_name FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()

    if not row or not row[0]:
        with get_db() as conn:
            if full_logout:
                conn.execute("UPDATE users SET session_string = NULL, is_active = 0 WHERE user_id = ?", (user_id,))
            else:
                conn.execute("UPDATE users SET is_active = 0 WHERE user_id = ?", (user_id,))
            conn.commit()
        return

    session_str = row[0]
    custom_name = row[1] or ""
    is_telethon = len(session_str) < 350 or session_str.startswith("1")

    try:
        if is_telethon:
            client = TelegramClient(
                StringSession(session_str),
                config.API_ID,
                config.API_HASH,
                device_model="Samsung Galaxy S22 Ultra",
                system_version="Android 13",
                app_version="10.3.2",
                lang_code="uz"
            )
            await client.connect()
            if await client.is_user_authorized():
                me = await client.get_me()
                fname = custom_name.strip() if custom_name.strip() else (getattr(me, "first_name", "") or "User")
                
                await client(UpdateProfileRequest(
                    first_name=fname,
                    last_name="",
                    about=""
                ))
                logging.info(f"User {user_id} soati va bionosi tozalandi!")
                
                if full_logout:
                    try:
                        await client.log_out()
                        logging.info(f"User {user_id} Telegram seansi log_out (sign out) qilindi!")
                    except Exception as e:
                        logging.warning(f"Telethon log_out error for user {user_id}: {e}")
            
            try:
                await client.disconnect()
            except Exception:
                pass
        else:
            client = PyrogramClient(
                name=f"clock_clean_{user_id}",
                api_id=config.API_ID,
                api_hash=config.API_HASH,
                session_string=session_str,
                in_memory=True
            )
            await client.start()
            me = await client.get_me()
            fname = custom_name.strip() if custom_name.strip() else (me.first_name or "User")

            await client.update_profile(
                first_name=fname,
                last_name="",
                bio=""
            )
            logging.info(f"User {user_id} soati va bionosi tozalandi!")

            if full_logout:
                try:
                    await client.log_out()
                    logging.info(f"User {user_id} Telegram seansi log_out (sign out) qilindi!")
                except Exception as e:
                    logging.warning(f"Pyrogram log_out error for user {user_id}: {e}")

            try:
                await client.stop()
            except Exception:
                pass

    except Exception as e:
        logging.error(f"User {user_id} profilini tozalashda xatolik: {e}")
    finally:
        with get_db() as conn:
            if full_logout:
                conn.execute("UPDATE users SET session_string = NULL, is_active = 0 WHERE user_id = ?", (user_id,))
            else:
                conn.execute("UPDATE users SET is_active = 0 WHERE user_id = ?", (user_id,))
            conn.commit()


def get_tashkent_time_str() -> str:
    tashkent_tz = datetime.timezone(datetime.timedelta(hours=5))
    now = datetime.datetime.now(tashkent_tz)
    return now.strftime("%H:%M")

class ClockEngine:
    def __init__(self):
        self.active_telethon: Dict[int, TelegramClient] = {}
        self.active_pyrogram: Dict[int, PyrogramClient] = {}
        self.last_updates: Dict[int, str] = {}
        self.user_first_names: Dict[int, str] = {}

    async def stop_user_client(self, user_id: int):
        if user_id in self.active_telethon:
            client = self.active_telethon.pop(user_id)
            try:
                if client.is_connected():
                    await client.disconnect()
            except Exception:
                pass
        if user_id in self.active_pyrogram:
            client = self.active_pyrogram.pop(user_id)
            try:
                if client.is_connected:
                    await client.stop()
            except Exception:
                pass

    async def update_user_clock(self, user_id: int, session_str: str, font_style: str, custom_bio: str, custom_name: str):
        try:
            current_time = get_tashkent_time_str()
            font_key = font_style if font_style in config.FONTS else "bold"
            formatted_time = config.format_time(current_time, font_key)

            last_name_to_set = formatted_time

            if custom_bio and custom_bio.strip():
                if "{time}" in custom_bio:
                    bio_text = custom_bio.replace("{time}", formatted_time)
                else:
                    bio_text = custom_bio
            else:
                bio_text = config.DEFAULT_BIO.replace("{time}", formatted_time)
            bio_text = bio_text[:70]

            is_telethon = len(session_str) < 350 or session_str.startswith("1")

            if is_telethon:
                if user_id in self.active_telethon:
                    client = self.active_telethon[user_id]
                    if not client.is_connected():
                        await client.connect()
                else:
                    client = TelegramClient(
                        StringSession(session_str),
                        config.API_ID,
                        config.API_HASH,
                        device_model="Samsung Galaxy S22 Ultra",
                        system_version="Android 13",
                        app_version="10.3.2",
                        lang_code="uz"
                    )
                    await client.connect()
                    self.active_telethon[user_id] = client

                if user_id not in self.user_first_names or not self.user_first_names[user_id]:
                    me = await client.get_me()
                    self.user_first_names[user_id] = getattr(me, "first_name", "") or "User"

                first_name_to_set = custom_name.strip() if (custom_name and custom_name.strip()) else self.user_first_names.get(user_id, "User")

                update_key = f"{first_name_to_set}|{last_name_to_set}|{bio_text}"
                if self.last_updates.get(user_id) == update_key:
                    return

                await client(UpdateProfileRequest(
                    first_name=first_name_to_set,
                    last_name=last_name_to_set,
                    about=bio_text
                ))
            else:
                if user_id in self.active_pyrogram:
                    client = self.active_pyrogram[user_id]
                else:
                    client = PyrogramClient(
                        name=f"clock_user_{user_id}",
                        api_id=config.API_ID,
                        api_hash=config.API_HASH,
                        session_string=session_str,
                        in_memory=True
                    )
                    await client.start()
                    self.active_pyrogram[user_id] = client

                if user_id not in self.user_first_names or not self.user_first_names[user_id]:
                    me = await client.get_me()
                    self.user_first_names[user_id] = me.first_name or "User"

                first_name_to_set = custom_name.strip() if (custom_name and custom_name.strip()) else self.user_first_names.get(user_id, "User")

                update_key = f"{first_name_to_set}|{last_name_to_set}|{bio_text}"
                if self.last_updates.get(user_id) == update_key:
                    return

                await client.update_profile(
                    first_name=first_name_to_set,
                    last_name=last_name_to_set,
                    bio=bio_text
                )

            self.last_updates[user_id] = update_key
            logging.info(f"User {user_id} profili yangilandi: Ism='{first_name_to_set}', Familya='{last_name_to_set}', Bio='{bio_text}'")

        except (AuthKeyUnregisteredError, UserDeactivatedError, SessionRevokedError, SessionExpiredError, UnauthorizedError, AuthKeyUnregistered, UserDeactivated, SessionRevoked, SessionExpired, Unauthorized) as e:
            logging.warning(f"User {user_id} seansi yaroqsiz bo'lib qoldi: {e}")
            await self.stop_user_client(user_id)
            deactivate_user(user_id)
        except (FloodWaitError, FloodWait) as e:
            wait_seconds = getattr(e, "seconds", getattr(e, "value", 30))
            logging.warning(f"User {user_id} FloodWait oldi ({wait_seconds} soniya)")
            await asyncio.sleep(wait_seconds)
        except Exception as e:
            logging.error(f"User {user_id} soatini yangilashda xatolik: {e}")

    async def run(self):
        init_db()
        logging.info("⏰ Avto-soat dasturi (Runner Engine Telethon/Pyrogram) muvaffaqiyatli ishga tushdi...")
        while True:
            try:
                active_users = get_active_users()
                if active_users:
                    tasks = [
                        self.update_user_clock(user_id, session_str, font_style, custom_bio, custom_name)
                        for user_id, session_str, font_style, custom_bio, custom_name in active_users
                    ]
                    await asyncio.gather(*tasks, return_exceptions=True)
                    logging.info(f"✅ {len(active_users)} ta foydalanuvchi profili yangilandi.")

                await asyncio.sleep(20)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logging.error(f"Runner siklida kutilmagan xatolik: {e}")
                await asyncio.sleep(10)

async def main():
    engine = ClockEngine()
    await engine.run()

if __name__ == "__main__":
    asyncio.run(main())