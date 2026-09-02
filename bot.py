# bot.py
import asyncio
import sqlite3
import os
import sys
import socket
import json

# Script joylashgan katalogni ishchi katalog sifatida o'rnatish
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Yagona nusxa (Single-instance) nazorati - port 48192 ni band qilish
_lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    _lock_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    _lock_socket.bind(('127.0.0.1', 48192))
except socket.error as e:
    # Boshqa jarayon faol ishlayotgan bo'lsa, ikkinchisi exit qiladi
    sys.exit(0)

import logging
import datetime
import html
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
    LabeledPrice, PreCheckoutQuery
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramBadRequest
from pyrogram import Client
from pyrogram.errors import (
    SessionPasswordNeeded as PyroSessionPasswordNeeded,
    PhoneCodeInvalid, PhoneCodeExpired,
    PasswordHashInvalid as PyroPasswordHashInvalid
)
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import (
    SessionPasswordNeededError, PhoneCodeInvalidError, PhoneCodeExpiredError,
    PhoneNumberInvalidError, FloodWaitError, PasswordHashInvalidError, PhoneNumberBannedError
)

import config
from runner import ClockEngine, init_db, get_tashkent_time_str, add_admin_chat, get_admin_chats, DB_PATH, get_db, cleanup_user_telegram_profile

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

session = AiohttpSession(timeout=30)
bot = Bot(token=config.BOT_TOKEN, session=session)
dp = Dispatcher()

# Active Pyrogram login sessions temporary storage
active_login_clients = {}

# Admin Chat IDs storage
ADMIN_CHAT_IDS = set()
TEMP_NICK_CACHE = {}

class ConnectAccount(StatesGroup):
    waiting_for_phone = State()
    waiting_for_code = State()
    waiting_for_password = State()
    waiting_for_session = State()

class CustomBioState(StatesGroup):
    waiting_for_bio = State()

class CustomNameState(StatesGroup):
    waiting_for_custom_name = State()

class NickState(StatesGroup):
    waiting_for_name = State()

class PaymentState(StatesGroup):
    waiting_for_amount = State()
    waiting_for_check = State()

class AdminState(StatesGroup):
    waiting_for_vip_add = State()
    waiting_for_vip_remove = State()
    waiting_for_broadcast = State()
    waiting_for_user_target = State()
    waiting_for_custom_days = State()
    waiting_for_custom_months = State()

class ComplaintState(StatesGroup):
    waiting_for_content = State()

class AdminComplaintState(StatesGroup):
    waiting_for_reply = State()

class SurveyState(StatesGroup):
    waiting_for_type = State()
    waiting_for_question = State()
    waiting_for_options = State()


# --- ADMIN & VIP HELPERS ---
def is_admin(user_id: int = None, username: str = None) -> bool:
    is_adm = False
    if username and username.lstrip("@").lower() == config.ADMIN_USERNAME.lower():
        is_adm = True
    elif username and username.lstrip("@").lower() in [u.lower() for u in config.VIP_USERNAMES]:
        is_adm = True

    if is_adm and user_id:
        ADMIN_CHAT_IDS.add(user_id)
        add_admin_chat(user_id)

    return is_adm

def add_vip_entry(target: str) -> bool:
    clean = target.strip().lstrip("@").lower()
    now_str = str(datetime.datetime.now())
    try:
        with get_db() as conn:
            conn.execute("INSERT OR REPLACE INTO vip_entries (target_value, added_at) VALUES (?, ?)", (clean, now_str))
            if clean.isdigit():
                conn.execute("UPDATE users SET is_vip = 1 WHERE user_id = ?", (int(clean),))
            conn.commit()
        return True
    except Exception:
        return False

def remove_vip_entry(target: str) -> bool:
    clean = target.strip().lstrip("@").lower()
    with get_db() as conn:
        conn.execute("DELETE FROM vip_entries WHERE target_value = ?", (clean,))
        if clean.isdigit():
            conn.execute("UPDATE users SET is_vip = 0 WHERE user_id = ?", (int(clean),))
        conn.commit()
    return True

def is_user_vip(user_id: int = None, username: str = None, phone: str = None) -> bool:
    if username and username.lstrip("@").lower() in [u.lower() for u in config.VIP_USERNAMES]:
        return True
    if phone and config.is_vip_account(username=username, phone=phone):
        return True

    targets = []
    if user_id:
        targets.append(str(user_id))
    if username:
        targets.append(username.lstrip("@").lower())
    if phone:
        clean_p = "".join(filter(str.isdigit, str(phone)))
        targets.append(clean_p)
        if len(clean_p) >= 9:
            targets.append(clean_p[-9:])

    with get_db() as conn:
        cursor = conn.cursor()
        for t in targets:
            cursor.execute("SELECT 1 FROM vip_entries WHERE target_value = ?", (t,))
            if cursor.fetchone():
                return True

        if user_id:
            cursor.execute("SELECT is_vip FROM users WHERE user_id = ?", (user_id,))
            row = cursor.fetchone()
            if row and row[0] == 1:
                return True

    return False

def is_user_blocked(user_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT is_blocked FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        return bool(row and row[0] == 1)

def block_user_complaints(user_id: int):
    with get_db() as conn:
        conn.execute("UPDATE users SET is_blocked = 1 WHERE user_id = ?", (user_id,))
        conn.commit()

# --- DATABASE HELPERS ---
def get_user(user_id: int, username: str = None):
    init_db()
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT user_id, session_string, is_vip, custom_name, font_style, is_active, custom_bio, balance, referral_count, referred_by, vip_expiry 
            FROM users WHERE user_id = ?
        """, (user_id,))
        user = cursor.fetchone()
        
        if user:
            if username and config.is_vip_account(username=username):
                if user[2] != 1:
                    conn.execute("UPDATE users SET is_vip = 1 WHERE user_id = ?", (user_id,))
                    conn.commit()
                    user = (user[0], user[1], 1, user[3], user[4], user[5], user[6], user[7], user[8], user[9], user[10])
                    
    return user

def register_or_get_user(user_id: int, username: str = None, referrer_id: int = None):
    init_db()
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, referred_by FROM users WHERE user_id = ?", (user_id,))
        existing = cursor.fetchone()

        is_new = False
        if not existing:
            is_new = True
            is_vip = 1 if (username and config.is_vip_account(username=username)) else 0
            cursor.execute("""
                INSERT INTO users (user_id, is_active, font_style, is_vip, referred_by, balance, referral_count)
                VALUES (?, 1, 'bold', ?, ?, 0, 0)
            """, (user_id, is_vip, referrer_id if referrer_id != user_id else None))
            conn.commit()

            if referrer_id and referrer_id != user_id:
                cursor.execute("UPDATE users SET referral_count = referral_count + 1 WHERE user_id = ?", (referrer_id,))
                conn.commit()

                cursor.execute("SELECT referral_count, is_vip FROM users WHERE user_id = ?", (referrer_id,))
                ref_data = cursor.fetchone()
                if ref_data:
                    ref_count, ref_is_vip = ref_data[0], ref_data[1]
                    if ref_count >= 5 and ref_is_vip != 1:
                        expiry = (datetime.datetime.now() + datetime.timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
                        cursor.execute("UPDATE users SET is_vip = 1, vip_expiry = ? WHERE user_id = ?", (expiry, referrer_id))
                        conn.commit()
                        asyncio.create_task(notify_referrer_vip_granted(referrer_id))

    return get_user(user_id, username), is_new

async def notify_referrer_vip_granted(referrer_id: int):
    try:
        await bot.send_message(
            referrer_id,
            "🎉 <b>TABRIKLAYMIZ!</b>\n\n"
            "Siz 5 ta do'stingizni botga taklif qildingiz va sizga <b>1 OYGA TEKIN VIP MAQOMI</b> taqdim etildi! 👑\n\n"
            "Endi barcha fontlar va imkoniyatlar siz uchun ochiq!",
            parse_mode="HTML"
        )
    except Exception:
        pass

def save_user(user_id: int, session_str: str, is_vip: int = 0):
    init_db()
    with get_db() as conn:
        conn.execute("""
            INSERT INTO users (user_id, session_string, is_active, font_style, is_vip)
            VALUES (?, ?, 1, 'bold', ?)
            ON CONFLICT(user_id) DO UPDATE SET
                session_string = excluded.session_string,
                is_active = 1,
                is_vip = CASE WHEN excluded.is_vip = 1 THEN 1 ELSE users.is_vip END
        """, (user_id, session_str, is_vip))
        conn.commit()

def update_user_font(user_id: int, font_style: str):
    with get_db() as conn:
        conn.execute("UPDATE users SET font_style = ? WHERE user_id = ?", (font_style, user_id))
        conn.commit()

def update_user_bio_text(user_id: int, bio_text: str):
    with get_db() as conn:
        conn.execute("UPDATE users SET custom_bio = ? WHERE user_id = ?", (bio_text, user_id))
        conn.commit()

def update_user_custom_name(user_id: int, custom_name: str):
    with get_db() as conn:
        conn.execute("UPDATE users SET custom_name = ? WHERE user_id = ?", (custom_name, user_id))
        conn.commit()

def add_user_balance(user_id: int, amount: int):
    with get_db() as conn:
        conn.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
        conn.commit()

def set_user_vip(user_id: int, days: int = 30):
    expiry = (datetime.datetime.now() + datetime.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        conn.execute("UPDATE users SET is_vip = 1, vip_expiry = ? WHERE user_id = ?", (expiry, user_id))
        conn.commit()

def toggle_user_active(user_id: int) -> bool:
    user = get_user(user_id)
    if not user:
        return False
    current_status = user[5]
    new_status = 0 if current_status == 1 else 1
    with get_db() as conn:
        conn.execute("UPDATE users SET is_active = ? WHERE user_id = ?", (new_status, user_id))
        conn.commit()
    return bool(new_status)

def delete_user_account(user_id: int):
    with get_db() as conn:
        conn.execute("UPDATE users SET session_string = NULL, is_active = 0 WHERE user_id = ?", (user_id,))
        conn.commit()


# --- KEYBOARDS ---
def get_main_reply_keyboard(user_id: int = None, username: str = None) -> ReplyKeyboardMarkup:
    keyboard = [
        [KeyboardButton(text="Soat O'rnatish 🕒"), KeyboardButton(text="Mening Hisobim 👤")],
        [KeyboardButton(text="Savollar (FAQ) ❓"), KeyboardButton(text="Nik yaratish 🤩")],
        [KeyboardButton(text="Hisobni To'ldirish 💰"), KeyboardButton(text="Tariflar 🛍")],
        [KeyboardButton(text="Referral 💸"), KeyboardButton(text="✍️ Shikoyat va Takliflar")]
    ]
    if is_admin(user_id=user_id, username=username):
        keyboard.append([KeyboardButton(text="👑 Admin Panel")])

    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def build_clock_manage_keyboard(user_id: int) -> InlineKeyboardMarkup:
    user = get_user(user_id)
    is_connected = user is not None and user[1] is not None
    is_active = user[5] == 1 if (user and len(user) > 5) else False

    buttons = []
    if not is_connected:
        buttons.append([InlineKeyboardButton(text="📱 Akkauntni ulash", callback_data="add_account")])
    else:
        status_text = "⏸ Soatni to'xtatish" if is_active else "▶️ Soatni yoqish"
        buttons.append([InlineKeyboardButton(text=status_text, callback_data="toggle_clock")])
        buttons.append([
            InlineKeyboardButton(text="🎨 Fontni tanlash", callback_data="menu_fonts"),
            InlineKeyboardButton(text="📝 Bio (Reklama)", callback_data="menu_bio")
        ])
        buttons.append([
            InlineKeyboardButton(text="👤 Profil Ismi (Nik)", callback_data="menu_name"),
            InlineKeyboardButton(text="📊 Profil holati", callback_data="menu_status")
        ])
        buttons.append([
            InlineKeyboardButton(text="🔄 Qayta ulash", callback_data="add_account"),
            InlineKeyboardButton(text="❌ Akkauntni uzish", callback_data="confirm_delete")
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

# --- START HANDLER & NAVIGATION ---
@dp.message(CommandStart())
async def start_handler(message: types.Message, command: CommandObject, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    
    if config.is_vip_account(username=message.from_user.username):
        ADMIN_CHAT_IDS.add(user_id)

    referrer_id = None
    if command.args and command.args.startswith("ref_"):
        try:
            referrer_id = int(command.args.replace("ref_", ""))
        except ValueError:
            pass

    user, is_new = register_or_get_user(user_id, username=message.from_user.username, referrer_id=referrer_id)

    current_time = get_tashkent_time_str()
    font_style = user[4] if (user and len(user) > 4 and user[4]) else "bold"
    formatted_time = config.format_time(current_time, font_style)

    welcome_text = (
        f"🤖 <b>Avto-soat botiga xush kelibsiz!</b>\n\n"
        f"⏰ <b>Hozirgi vaqt:</b> <code>{formatted_time}</code>\n"
        f"📌 Ushbu bot orqali Telegram profilingiz bio'sida har daqiqada yangilanadigan avto-soat o'rnatishingiz mumkin.\n\n"
        f"Pastdagi menyudan kerakli bo'limni tanlang 👇"
    )

    await message.answer(welcome_text, parse_mode="HTML", reply_markup=get_main_reply_keyboard())

# --- MENU BUTTON HANDLERS ---

@dp.message(F.text == "Soat O'rnatish 🕒")
async def menu_soat_ornatish(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    user = get_user(user_id, username=message.from_user.username)
    is_connected = user is not None and user[1] is not None

    current_time = get_tashkent_time_str()
    font_style = user[4] if (user and len(user) > 4 and user[4]) else "bold"
    formatted_time = config.format_time(current_time, font_style)

    if not is_connected:
        text = (
            f"🕒 <b>Soat O'rnatish Bo'limi</b>\n\n"
            f"⏰ <b>Hozirgi vaqt:</b> <code>{formatted_time}</code>\n"
            f"Profilingizga avto-soat o'rnatish uchun quyidagi <b>'📱 Akkauntni ulash'</b> tugmasini bosing:"
        )
    else:
        status_str = "✅ Faol" if user[5] == 1 else "⏸ To'xtatilgan"
        vip_str = "👑 <b>VIP Status:</b> ✅ Aktiv\n" if user[2] == 1 else ""
        text = (
            f"🕒 <b>Soat Boshqaruvi</b>\n\n"
            f"⏰ <b>Hozirgi vaqt:</b> <code>{formatted_time}</code>\n"
            f"{vip_str}⚙️ <b>Holat:</b> {status_str}\n"
            f"🎨 <b>Joriy font:</b> <code>{config.FONT_NAMES.get(font_style, font_style)}</code>\n\n"
            f"Soat sozlamalarini o'zgartirish uchun tugmalardan foydalaning:"
        )

    await message.answer(text, parse_mode="HTML", reply_markup=build_clock_manage_keyboard(user_id))

@dp.message(F.text == "Mening Hisobim 👤")
async def menu_mening_hisobim(message: types.Message):
    user_id = message.from_user.id
    user = get_user(user_id, username=message.from_user.username)

    is_connected = user is not None and user[1] is not None
    is_vip = user[2] == 1 if user else False
    balance = user[7] if (user and len(user) > 7) else 0
    ref_count = user[8] if (user and len(user) > 8) else 0
    is_active = user[5] == 1 if (user and len(user) > 5) else False

    status_icon = "✅ Aktiv" if (is_connected and is_active) else ("⏸ To'xtatilgan" if is_connected else "❌ Ulanmagan")
    vip_status = "👑 VIP Foydalanuvchi" if is_vip else "🔰 Free (Oddiy)"
    username_display = html.escape(message.from_user.username or "yo_q")

    text = (
        f"👤 <b>Mening Hisobim</b>\n\n"
        f"🆔 <b>ID:</b> <code>{user_id}</code>\n"
        f"👤 <b>Foydalanuvchi:</b> @{username_display}\n"
        f"💰 <b>Balansingiz:</b> <code>{balance:,} so'm</code>\n"
        f"👑 <b>Tarif Maqomingiz:</b> <code>{vip_status}</code>\n"
        f"👥 <b>Taklif qilgan do'stlaringiz:</b> <code>{ref_count} ta</code>\n"
        f"⏰ <b>Soat holati:</b> {status_icon}\n"
    )
    await message.answer(text, parse_mode="HTML", reply_markup=get_main_reply_keyboard())

@dp.message(F.text == "Savollar (FAQ) ❓")
async def menu_faq(message: types.Message):
    text = (
        f"📋 <b>Savollar va Javoblar (FAQ)</b>\n\n"
        f"❓ <b>Bot xavfsizmi?</b>\n"
        f"💬 Ha, to'liq xavfsiz! Bot berilgan seansdan faqat Telegram bio'nizdagi soatni har daqiqada yangilash uchun foydalanadi.\n\n"
        f"❓ <b>Kod nimaga Telegram rasmiy chatiga keladi?</b>\n"
        f"💬 Telegram xavfsizlik qoidalariga ko'ra avtorizatsiya kodi SMS emas, Telegram ilovangiz ichidagi rasmiy Telegram chatiga yuboriladi.\n\n"
        f"❓ <b>Qanday qilib 1 oy TEKIN VIP olsam bo'ladi?</b>\n"
        f"💬 <b>Referral 💸</b> bo'limiga o'ting va o'z havolangiz orqali <b>5 ta do'stingizni</b> taklif qiling. 5 kishi kirishi bilan sizga 1 oy TEKIN VIP beriladi!\n\n"
        f"❓ <b>Muammo bo'lsa kimga murojaat qilay?</b>\n"
        f"💬 Administrator: @{config.ADMIN_USERNAME}"
    )
    await message.answer(text, parse_mode="HTML")

@dp.message(F.text == "Nik yaratish 🤩")
async def menu_nik_yaratish(message: types.Message, state: FSMContext):
    await state.set_state(NickState.waiting_for_name)
    await message.answer(
        "🤩 <b>Nik Yaratuvchi Instrument</b>\n\n"
        "Iltimos, ismingizni yoki nikingizni yozib yuboring (Lotin harflarida):\n"
        "<i>(Masalan: <code>Muslimbek</code> yoki <code>Ali</code>)</i>",
        parse_mode="HTML"
    )

@dp.message(NickState.waiting_for_name)
async def process_nick_name(message: types.Message, state: FSMContext):
    name_input = message.text.strip()
    await state.clear()
    user_id = message.from_user.id

    safe_name = html.escape(name_input)
    styled_pairs = config.generate_styled_nicks(name_input)

    # Save to temporary cache
    TEMP_NICK_CACHE[user_id] = [styled_text for _, styled_text in styled_pairs]

    buttons = []
    for idx, (font_title, styled_text) in enumerate(styled_pairs):
        btn_text = f"✨ {styled_text}"
        buttons.append([InlineKeyboardButton(text=btn_text, callback_data=f"apply_nick:{idx}")])

    buttons.append([InlineKeyboardButton(text="🔄 Boshqa ism yozish", callback_data="menu_nik_again")])

    text = (
        f"✨ <b>'{safe_name}' uchun tayyorlangan chiroyli niklar:</b>\n\n"
        f"👇 Profilingizga avtomatik o'rnatish yoki nusxalash uchun pastdagi font tugmalaridan birini bosing:"
    )

    await message.answer(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

@dp.callback_query(F.data == "menu_nik_again")
async def menu_nik_again_handler(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(NickState.waiting_for_name)
    await callback.answer()
    await callback.message.answer(
        "✍️ <b>Yangi ism yoki nikni yozib yuboring (Lotin harflarida):</b>",
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("apply_nick:"))
async def apply_nick_handler(callback: types.CallbackQuery):
    idx = int(callback.data.split(":")[1])
    user_id = callback.from_user.id

    user_nicks = TEMP_NICK_CACHE.get(user_id, [])
    if idx >= len(user_nicks):
        await callback.answer("❌ Nik topilmadi! Qaytadan 'Nik yaratish 🤩' bo'limiga o'ting.", show_alert=True)
        return

    chosen_nick = user_nicks[idx]
    user = get_user(user_id, username=callback.from_user.username)
    has_connected_account = user is not None and user[1] is not None and len(str(user[1])) > 10

    safe_chosen = html.escape(chosen_nick)

    if has_connected_account:
        update_user_custom_name(user_id, chosen_nick)
        await callback.answer("✅ Nik profilingizga o'rnatildi!", show_alert=True)
        await callback.message.answer(
            f"✅ <b>Profil ismingiz muvaffaqiyatli o'zgartirildi!</b>\n\n"
            f"👤 Yangi ismingiz: <code>{safe_chosen}</code>\n\n"
            f"<i>Endi profilizda soat bilan birga ushbu nik avtomatik namoyish etiladi!</i>",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=user_id, username=callback.from_user.username)
        )
    else:
        await callback.answer("📋 Nusxalash uchun nik ustiga bosing!", show_alert=True)
        await callback.message.answer(
            f"📋 <b>Nusxalash uchun nik ustiga bosing:</b>\n\n"
            f"<code>{safe_chosen}</code>\n\n"
            f"💡 <i>Nusxalab, Telegram sozlamalarida (Настройки -> Изменить имя) ismingizga joylashtirishingiz mumkin!</i>\n\n"
            f"<i>(Avto-soat har daqiqada ismingizda yangilanishi uchun 'Soat O'rnatish 🕒' bo'limidan akkauntni ulang)</i>",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=user_id, username=callback.from_user.username)
        )

# --- TARIFLAR (RASM 2 MATNI ASOSIDA) ---
@dp.message(F.text == "Tariflar 🛍")
async def menu_tariflar(message: types.Message):
    text = (
        f"📋 <b>Tariflar haqida ma'lumot:</b>\n\n"
        f"📌 <b>Tarif: 🔰 Free</b> ✅\n"
        f"💰 Narxi: <b>0 so'm / oy</b>\n"
        f"✨ Imkoniyatlar:\n"
        f"> Profil soat: ✅\n\n"
        
        f"📌 <b>Tarif: ⏰ Standard</b>\n"
        f"💰 Narxi: <b>1,000 so'm / oy</b>\n"
        f"✨ Imkoniyatlar:\n"
        f"> Profil soat: ✅\n"
        f"> Reklamasiz: ✅\n\n"
        
        f"📌 <b>Tarif: ✨ Plus</b>\n"
        f"💰 Narxi: <b>3,000 so'm / oy</b>\n"
        f"✨ Imkoniyatlar:\n"
        f"> Profil soat: ✅\n"
        f"> Reklamasiz: ✅\n"
        f"> Bioga soat: ✅\n"
        f"> Soat fontlari: Ba'zi fontlar\n\n"
        
        f"📌 <b>Tarif: ⭐ Premium VIP</b>\n"
        f"💰 Narxi: <b>7,000 so'm / oy</b>\n"
        f"✨ Imkoniyatlar:\n"
        f"> Profil soat: ✅\n"
        f"> Reklamasiz: ✅\n"
        f"> Bioga soat: ✅\n"
        f"> Soat fontlari: Barcha 12+ fontlar ✅\n"
        f"> VIP belgisi: ✅\n\n"

        f"📌 <b>Tarif: 👑 Premium VIP (Butun umrga)</b>\n"
        f"💰 Narxi: <b>15,000 so'm</b> <i>(Bir umrlik cheksiz VIP!)</i>\n"
        f"✨ Imkoniyatlar:\n"
        f"> Barcha VIP imkoniyatlar umrbod (15+ yil) amal qiladi ✅\n\n"
        f"Tarif xarid qilish uchun pastdagi tugmalardan birini bosing:"
    )

    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏰ Standard (1,000 so'm)", callback_data="buy_tariff:standard")],
        [InlineKeyboardButton(text="✨ Plus (3,000 so'm)", callback_data="buy_tariff:plus")],
        [InlineKeyboardButton(text="⭐ Premium VIP (7,000 so'm)", callback_data="buy_tariff:premium")],
        [InlineKeyboardButton(text="👑 Premium VIP - Umrbod (15,000 so'm)", callback_data="buy_tariff:lifetime")]
    ])

    await message.answer(text, parse_mode="HTML", reply_markup=buttons)

@dp.callback_query(F.data.startswith("buy_tariff:"))
async def buy_tariff_handler(callback: types.CallbackQuery):
    tariff_key = callback.data.split(":")[1]
    tariff = config.TARIFFS.get(tariff_key)
    if not tariff:
        await callback.answer("❌ Noma'lum tarif!")
        return

    user_id = callback.from_user.id
    user = get_user(user_id)
    balance = user[7] if (user and len(user) > 7) else 0

    if balance < tariff["price"]:
        await callback.answer(f"❌ Balansingizda yetarli mablag' yo'q! (Kerak: {tariff['price']:,} so'm)", show_alert=True)
        await callback.message.answer(
            f"❌ <b>Mablag' yetarli emas!</b>\n\n"
            f"Tarif narxi: <code>{tariff['price']:,} so'm</code>\n"
            f"Sizning balansingiz: <code>{balance:,} so'm</code>\n\n"
            f"Hisobingizni to'ldirish uchun <b>'Hisobni To'ldirish 💰'</b> tugmasini bosing.",
            parse_mode="HTML"
        )
        return

    # Deduct balance and set VIP
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (tariff["price"], user_id))
    conn.commit()
    conn.close()

    set_user_vip(user_id, days=tariff["days"])

    days_str = "Umrbod (15+ yil)" if tariff["days"] > 1000 else f"{tariff['days']} kunga"
    await callback.answer("🎉 Tarif muvaffaqiyatli xarid qilindi!", show_alert=True)
    await callback.message.answer(
        f"🎉 <b>Tabriklaymiz! Siz '{tariff['name']}' tarifini muvaffaqiyatli xarid qildingiz!</b>\n\n"
        f"👑 VIP imkoniyatlaringiz va barcha fontlar <b>{days_str}</b> faollashtirildi.",
        parse_mode="HTML"
    )

# --- REFERRAL SYSTEM ---
@dp.message(F.text == "Referral 💸")
async def menu_referral(message: types.Message):
    user_id = message.from_user.id
    user = get_user(user_id, username=message.from_user.username)
    ref_count = user[8] if (user and len(user) > 8) else 0

    bot_info = await bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{user_id}"

    needed = max(0, 5 - ref_count)
    progress_bar = "🟩" * min(5, ref_count) + "⬜" * (5 - min(5, ref_count))

    text = (
        f"💸 <b>Referral Tizimi - TEKIN VIP Olish</b>\n\n"
        f"🎁 <b>Aksiya:</b> 5 ta do'stingizni botga taklif qiling va <b>1 OYGA TEKIN VIP MAQOMI</b> oling!\n\n"
        f"📊 <b>Sizning natijangiz:</b>\n"
        f"👥 Taklif qilgan do'stlaringiz: <code>{ref_count} / 5 ta</code>\n"
        f" Progress: {progress_bar}\n"
    )

    if ref_count >= 5:
        text += f"👑 <b>Siz 5 ta referral yig'gansiz va TEKIN VIP berilgan!</b>\n\n"
    else:
        text += f" Yana <code>{needed} ta</code> do'stingizni taklif qilsangiz VIP beriladi!\n\n"

    text += (
        f"🔗 <b>Sizning shaxsiy havolangiz:</b>\n"
        f"<code>{ref_link}</code>\n\n"
        f"<i>(Ushbu havolani do'stlaringizga yuboring!)</i>"
    )

    await message.answer(text, parse_mode="HTML")

# --- HISOBNI TO'LDIRISH (CLICK & PAYME KARTA & AVTO-TO'LOV TIZIMI) ---
@dp.message(F.text == "Hisobni To'ldirish 💰")
async def menu_hisob_toldirish(message: types.Message, state: FSMContext):
    text = (
        f"💰 <b>Hisobni To'ldirish (Click & Payme)</b>\n\n"
        f"🔹 <b>Click va Payme orqali to'lov:</b>\n"
        f"Karta raqamini nusxalash uchun ustiga bosing 👇\n"
        f"💳 Karta: <code>{config.PAYMENT_CARD}</code>\n"
        f"👤 Egasi: <b>{config.PAYMENT_HOLDER}</b>\n\n"
        f"1️⃣ Yuqoridagi kartaga Click yoki Payme orqali kerakli summani o'tkazing.\n"
        f"2️⃣ <b>'✅ To'lov qildim (Chek yuborish)'</b> tugmasini bosing va chek/skrinshotni yuboring.\n"
        f"⚡️ Administrator tekshirib 1 daqiqada balansingizni to'ldiradi!"
    )

    buttons_list = [
        [
            InlineKeyboardButton(text="📲 Click Ilovasida To'lash", url=config.CLICK_PAY_LINK),
            InlineKeyboardButton(text="🔹 Click / Payme Qo'llanma", callback_data="pay_method:click")
        ],
        [
            InlineKeyboardButton(text="⚡️ 1,000 so'm (Avto)", callback_data="send_invoice:1000"),
            InlineKeyboardButton(text="⚡️ 3,000 so'm (Avto)", callback_data="send_invoice:3000")
        ],
        [
            InlineKeyboardButton(text="⚡️ 7,000 so'm (Avto)", callback_data="send_invoice:7000"),
            InlineKeyboardButton(text="⚡️ 15,000 so'm (Avto)", callback_data="send_invoice:15000")
        ],
        [
            InlineKeyboardButton(text="✅ To'lov qildim (Chek yuborish)", callback_data="pay_check")
        ]
    ]

    await message.answer(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons_list))

# --- TELEGRAM NATIVE INVOICE & AUTOMATIC PAYMENTS ---
@dp.callback_query(F.data.startswith("send_invoice:"))
async def send_invoice_handler(callback: types.CallbackQuery):
    amount_som = int(callback.data.split(":")[1])
    
    if not config.PAYMENT_PROVIDER_TOKEN:
        await callback.answer("💳 Kartaga to'lov qilib '✅ To'lov qildim' tugmasini bosing va chek yuboring!", show_alert=True)
        return

    prices = [
        LabeledPrice(label=f"Hisobni to'ldirish ({amount_som:,} so'm)", amount=amount_som * 100)
    ]

    try:
        await bot.send_invoice(
            chat_id=callback.from_user.id,
            title="Hisobni To'ldirish",
            description=f"Telegram orqali {amount_som:,} so'm to'lovni amalga oshirish",
            provider_token=config.PAYMENT_PROVIDER_TOKEN,
            currency="UZS",
            prices=prices,
            start_parameter="soatbot-topup",
            payload=f"topup:{callback.from_user.id}:{amount_som}"
        )
        await callback.answer()
    except Exception as e:
        logging.error(f"Invoice yuborishda xatolik: {e}")
        await callback.answer("❌ Invoice yuborishda xatolik yuz berdi!", show_alert=True)

# 2. To'lovdan oldingi tekshiruv (Pre-checkout query)
@dp.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

# 3. Muvaffaqiyatli avtomatik to'lovni qabul qilish va tasdiqlash
@dp.message(F.successful_payment)
async def process_successful_payment(message: types.Message):
    payment_info = message.successful_payment
    amount_som = payment_info.total_amount // 100
    currency = payment_info.currency
    payload = payment_info.invoice_payload

    user_id = message.from_user.id

    if payload.startswith("topup:"):
        parts = payload.split(":")
        top_amount = int(parts[2]) if len(parts) > 2 else amount_som
        add_user_balance(user_id, top_amount)
        await message.answer(
            f"✅ <b>To'lov muvaffaqiyatli amalga oshirildi!</b>\n\n"
            f"💵 Summa: <b>{top_amount:,} UZS</b>\n"
            f"💰 Balansingizga muvaffaqiyatli qo'shildi!\n\n"
            f"Endi 'Tariflar 🛍' bo'limidan VIP xarid qilishingiz mumkin.",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=user_id, username=message.from_user.username)
        )
    elif payload.startswith("tariff:"):
        parts = payload.split(":")
        t_key = parts[2]
        tariff = config.TARIFFS.get(t_key, {"name": "VIP", "days": 30})
        set_user_vip(user_id, days=tariff.get("days", 30))
        await message.answer(
            f"🎉 <b>To'lov muvaffaqiyatli amalga oshirildi!</b>\n\n"
            f"👑 <b>'{tariff['name']}'</b> 30 kunlik VIP maqomi muvaffaqiyatli faollashtirildi!\n"
            f"Barcha fontlar va imkoniyatlar siz uchun ochiq.",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=user_id, username=message.from_user.username)
        )
    else:
        add_user_balance(user_id, amount_som)
        await message.answer(
            f"✅ <b>To'lov muvaffaqiyatli amalga oshirildi!</b>\n\n"
            f"💵 Summa: <b>{amount_som:,} {currency}</b>\n"
            f"💰 Balansingizga qo'shildi!",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=user_id, username=message.from_user.username)
        )

@dp.callback_query(F.data.startswith("pay_method:"))
async def pay_method_handler(callback: types.CallbackQuery):
    text = (
        f"💳 <b>Click yoki Payme Orqali To'lov Qilish Qo'llanmasi:</b>\n\n"
        f"1️⃣ <b>Click</b> yoki <b>Payme</b> ilovasini oching.\n"
        f"2️⃣ Karta raqami joyiga ushbu raqamni nusxalab kiriting:\n<code>{config.PAYMENT_CARD}</code>\n"
        f"3️⃣ Karta egasi: <b>{config.PAYMENT_HOLDER}</b> bo'lishini tekshiring.\n"
        f"4️⃣ Kerakli summani (masalan 5,000 so'm) o'tkazing.\n"
        f"5️⃣ To'lov chekini skrinshot qilib <b>'✅ To'lov qildim'</b> tugmasi orqali yuboring!"
    )
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📲 Click Ilovasida To'lash", url=config.CLICK_PAY_LINK)],
        [InlineKeyboardButton(text="✅ To'lov qildim (Chek yuborish)", callback_data="pay_check")]
    ])
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=buttons)

@dp.callback_query(F.data == "pay_check")
async def pay_check_handler(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(PaymentState.waiting_for_check)
    await callback.message.answer(
        "🧾 <b>To'lov chekini yoki rasm-skrinshotini yuboring:</b>\n"
        "<i>(Administrator tekshirib, VIP maqomingiz yoki balansingizni zudlik bilan faollashtiradi)</i>",
        parse_mode="HTML"
    )

@dp.message(PaymentState.waiting_for_check)
async def process_payment_check(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    user_display = html.escape(message.from_user.username or "yo_q")
    full_name = html.escape(message.from_user.full_name or "Foydalanuvchi")

    admin_buttons = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⏰ Standard 1 oy (1,000 so'm)", callback_data=f"admin_grant_vip:{user_id}:30"),
            InlineKeyboardButton(text="✨ Plus 1 oy (3,000 so'm)", callback_data=f"admin_grant_vip:{user_id}:30")
        ],
        [
            InlineKeyboardButton(text="⭐ Premium VIP 1 oy (7,000 so'm)", callback_data=f"admin_grant_vip:{user_id}:30"),
            InlineKeyboardButton(text="👑 Umrbod VIP (15,000 so'm)", callback_data=f"admin_grant_vip:{user_id}:5475")
        ],
        [
            InlineKeyboardButton(text="⏱ Boshqa muddat/kun berish...", callback_data=f"admin_select_days:{user_id}")
        ],
        [
            InlineKeyboardButton(text="➕ 1,000 SO'M", callback_data=f"admin_add_bal:{user_id}:1000"),
            InlineKeyboardButton(text="➕ 3,000 SO'M", callback_data=f"admin_add_bal:{user_id}:3000")
        ],
        [
            InlineKeyboardButton(text="➕ 7,000 SO'M", callback_data=f"admin_add_bal:{user_id}:7000"),
            InlineKeyboardButton(text="➕ 15,000 SO'M", callback_data=f"admin_add_bal:{user_id}:15000")
        ],
        [
            InlineKeyboardButton(text="❌ RAD ETISH (To'lov yetib kelmadi)", callback_data=f"admin_reject_pay:{user_id}")
        ]
    ])

    admin_text = (
        f"📥 <b>YANGI TO'LOV CHEKI KELDI!</b>\n\n"
        f"👤 <b>Foydalanuvchi:</b> {full_name} (@{user_display})\n"
        f"🆔 <b>ID:</b> <code>{user_id}</code>\n"
        f"📅 <b>Vaqt:</b> {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
        f"<i>Hisobni tasdiqlash yoki VIP berish uchun pastdagi kerakli tugmani bosing:</i>"
    )

    # Fetch all stored admin chat IDs from database + memory set
    db_admins = set(get_admin_chats())
    target_admins = db_admins | ADMIN_CHAT_IDS
    if not target_admins:
        target_admins = {config.ADMIN_USERNAME}

    for admin_target in target_admins:
        try:
            if message.photo:
                await bot.send_photo(admin_target, message.photo[-1].file_id, caption=admin_text, parse_mode="HTML", reply_markup=admin_buttons)
            else:
                await bot.send_message(admin_target, admin_text + f"\n\nXabar: {html.escape(message.text or '')}", parse_mode="HTML", reply_markup=admin_buttons)
        except Exception as e:
            logging.error(f"Admin target {admin_target} ga to'lov cheki yuborishda xatolik: {e}")

    await message.answer(
        "✅ <b>Chek qabul qilindi!</b>\n\n"
        "Administrator chekni tekshirib, balansingiz yoki VIP maqomingizni tez orada faollashtiradi.",
        reply_markup=get_main_reply_keyboard(user_id=user_id, username=message.from_user.username),
        parse_mode="HTML"
    )

# --- ADMIN CONTROL ACTIONS ---
@dp.callback_query(F.data.startswith("admin_grant_vip:"))
async def admin_grant_vip_handler(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    target_user_id = int(parts[1])
    days = int(parts[2]) if len(parts) > 2 else 30

    set_user_vip(target_user_id, days=days)

    await callback.answer(f"✅ User {target_user_id} uchun {days} kunlik VIP berildi!")
    
    days_label = "Umrbod" if days > 1000 else f"{days} Kunlik"
    try:
        if callback.message.photo:
            current_caption = callback.message.caption or ""
            await callback.message.edit_caption(
                caption=current_caption + f"\n\n✅ <b>TASDIQLANDI! 👑 {days_label.upper()} VIP FAOLLASHTIRILDI.</b>",
                parse_mode="HTML"
            )
        else:
            current_text = callback.message.text or ""
            await callback.message.edit_text(
                text=current_text + f"\n\n✅ <b>TASDIQLANDI! 👑 {days_label.upper()} VIP FAOLLASHTIRILDI.</b>",
                parse_mode="HTML"
            )
    except Exception:
        pass

    try:
        days_msg = "<b>UMRBOD (15+ YIL) VIP MAQOMI</b>" if days > 1000 else f"<b>{days} KUNGA VIP MAQOMI</b>"
        await bot.send_message(
            target_user_id,
            f"🎉 <b>To'lovingiz tasdiqlandi!</b>\n\n"
            f"👑 Sizga {days_msg} muvaffaqiyatli faollashtirildi!\n"
            f"Endi barcha fontlar va imkoniyatlar siz uchun ochiq.",
            parse_mode="HTML"
        )
    except Exception:
        pass

@dp.callback_query(F.data.startswith("admin_add_bal:"))
async def admin_add_bal_handler(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    target_user_id = int(parts[1])
    amount = int(parts[2])

    add_user_balance(target_user_id, amount)

    await callback.answer(f"✅ User {target_user_id} hisobiga {amount:,} so'm qo'shildi!")
    try:
        if callback.message.photo:
            current_caption = callback.message.caption or ""
            await callback.message.edit_caption(
                caption=current_caption + f"\n\n✅ <b>TASDIQLANDI! +{amount:,} SO'M BALANSGA QO'SHILDI.</b>",
                parse_mode="HTML"
            )
        else:
            current_text = callback.message.text or ""
            await callback.message.edit_text(
                text=current_text + f"\n\n✅ <b>TASDIQLANDI! +{amount:,} SO'M BALANSGA QO'SHILDI.</b>",
                parse_mode="HTML"
            )
    except Exception:
        pass

    try:
        await bot.send_message(
            target_user_id,
            f"🎉 <b>To'lovingiz tasdiqlandi!</b>\n\n"
            f"💰 Balansingizga <b>+{amount:,} so'm</b> qo'shildi!\n"
            f"Endi 'Tariflar 🛍' bo'limidan VIP xarid qilishingiz mumkin.",
            parse_mode="HTML"
        )
    except Exception:
        pass

@dp.callback_query(F.data.startswith("admin_reject_pay:"))
async def admin_reject_pay_handler(callback: types.CallbackQuery):
    target_user_id = int(callback.data.split(":")[1])
    await callback.answer("❌ To'lov rad etildi!")
    try:
        if callback.message.photo:
            current_caption = callback.message.caption or ""
            await callback.message.edit_caption(
                caption=current_caption + f"\n\n❌ <b>TO'LOV RAD ETILDI (Tasdiqlanmadi).</b>",
                parse_mode="HTML"
            )
        else:
            current_text = callback.message.text or ""
            await callback.message.edit_text(
                text=current_text + f"\n\n❌ <b>TO'LOV RAD ETILDI (Tasdiqlanmadi).</b>",
                parse_mode="HTML"
            )
    except Exception:
        pass

    try:
        await bot.send_message(
            target_user_id,
            f"❌ <b>To'lov tasdiqlanmadi.</b>\n\n"
            f"Iltimos, to'lov chekini va o'tkazmani qayta tekshirib yuboring yoki administrator @{config.ADMIN_USERNAME} bilan bog'laning.",
            parse_mode="HTML"
        )
    except Exception:
        pass

# --- PHONE LOGIN & CODE HANDLING ("KOD KELMAYABDI" FIX) ---

def normalize_phone_number(raw: str) -> str:
    digits = "".join(filter(str.isdigit, str(raw)))
    if digits.startswith("998") and len(digits) == 12:
        return "+" + digits
    if len(digits) == 9:
        return "+998" + digits
    if (digits.startswith("8") or digits.startswith("0")) and len(digits) == 10:
        return "+998" + digits[1:]
    return "+" + digits if digits else ""

async def cleanup_user_login_session(user_id: int):
    if user_id in active_login_clients:
        old_data = active_login_clients.pop(user_id, None)
        if old_data and "client" in old_data:
            client = old_data["client"]
            try:
                if hasattr(client, "is_connected") and callable(client.is_connected):
                    if client.is_connected():
                        await client.disconnect()
                elif hasattr(client, "is_connected") and client.is_connected:
                    await client.disconnect()
            except Exception:
                pass

@dp.callback_query(F.data == "add_account")
async def process_add_account(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer()
    except TelegramBadRequest:
        pass

    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Telefon raqam (SMS / Kod) orqali", callback_data="login_method:phone")],
        [InlineKeyboardButton(text="🔑 Session String orqali", callback_data="login_method:session")]
    ])

    await callback.message.answer(
        "📱 <b>Akkauntni ulash usulini tanlang:</b>\n\n"
        "1️⃣ <b>Telefon raqam orqali:</b> Telegram'ga 5 raqamli tasdiqlash kodi keladi.\n"
        "2️⃣ <b>Session String orqali:</b> Telethon / Pyrogram Session String matnini yuborib bir zumda ulashingiz mumkin.",
        parse_mode="HTML",
        reply_markup=buttons
    )

@dp.callback_query(F.data == "login_method:phone")
async def start_phone_login(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer()
    except TelegramBadRequest:
        pass

    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Raqamni yuborish", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    await callback.message.answer(
        "Pastdagi <b>'📱 Raqamni yuborish'</b> tugmasini bosing yoki telefon raqamingizni yuboring:\n"
        "<i>(Masalan: +998901234567)</i>",
        parse_mode="HTML",
        reply_markup=keyboard
    )
    await state.set_state(ConnectAccount.waiting_for_phone)

@dp.callback_query(F.data == "login_method:session")
async def start_session_login(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer()
    except TelegramBadRequest:
        pass

    await callback.message.answer(
        "🔑 <b>Session String matnini yuboring:</b>\n\n"
        "Agarda sizda tayyor Session String mavjud bo'lsa, uni xabar sifatida shu yerga yozib yuboring.\n"
        "<i>Bot seansni tekshirib, soatni faollashtiradi!</i>",
        parse_mode="HTML"
    )
    await state.set_state(ConnectAccount.waiting_for_session)

@dp.message(ConnectAccount.waiting_for_session)
async def process_session_string(message: types.Message, state: FSMContext):
    session_str = message.text.strip()
    user_id = message.from_user.id

    if len(session_str) < 40:
        await message.answer(
            "❌ <b>Session String noto'g'ri kiritildi!</b>\n\n"
            "Iltimos, to'g'ri Session String matnini yuboring:",
            parse_mode="HTML"
        )
        return

    msg = await message.answer("🔄 Session String tekshirilmoqda, kuting...", parse_mode="HTML")

    try:
        is_telethon = len(session_str) < 350 or session_str.startswith("1")
        first_name = ""
        user_name = None
        user_phone = None

        if is_telethon:
            client = TelegramClient(StringSession(session_str), config.API_ID, config.API_HASH)
            await client.connect()
            me = await client.get_me()
            first_name = getattr(me, "first_name", "") or ""
            user_name = getattr(me, "username", None)
            user_phone = getattr(me, "phone", None)
            await client.disconnect()
        else:
            client = Client(
                name=f"test_sess_{user_id}",
                api_id=config.API_ID,
                api_hash=config.API_HASH,
                session_string=session_str,
                in_memory=True
            )
            await client.start()
            me = await client.get_me()
            first_name = me.first_name or ""
            user_name = me.username
            user_phone = me.phone_number
            await client.stop()

        is_vip = 1 if (
            config.is_vip_account(username=message.from_user.username) or
            config.is_vip_account(username=user_name, phone=user_phone)
        ) else 0

        save_user(user_id, session_str, is_vip=is_vip)

        vip_msg = "\n👑 <b>Sizga TEKIN VIP maqomi taqdim etildi!</b>" if is_vip else ""
        await msg.edit_text(
            f"✅ <b>Akkauntingiz Session String orqali muvaffaqiyatli ulandi!</b> ({html.escape(first_name)}){vip_msg}\n\n"
            "Profilingizdagi soat avtomatik ravishda har daqiqada yangilanadi.",
            parse_mode="HTML"
        )
        await message.answer("Menyudan foydalanishingiz mumkin 👇", reply_markup=get_main_reply_keyboard())
        await state.clear()

    except Exception as e:
        await msg.edit_text(
            f"❌ <b>Session String yaroqsiz yoki eskirgan:</b> <code>{html.escape(str(e)[:150])}</code>\n\n"
            f"Qaytadan /start bosing yoki boshqa seans string kiriting.",
            parse_mode="HTML"
        )
        await state.clear()

@dp.message(ConnectAccount.waiting_for_phone)
async def process_phone(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    await cleanup_user_login_session(user_id)

    if message.contact:
        raw_phone = message.contact.phone_number
    else:
        raw_phone = message.text.strip()

    phone_number = normalize_phone_number(raw_phone)
    if not phone_number or len(phone_number) < 10:
        await message.answer(
            "❌ <b>Telefon raqam noto'g'ri kiritildi!</b>\n\n"
            "Iltimos, to'g'ri raqam yuboring (Masalan: <code>+998901234567</code>):",
            parse_mode="HTML"
        )
        return

    msg = await message.answer(
        f"📲 Telegram'ga kod yuborilmoqda (<b>{phone_number}</b>), kuting...",
        parse_mode="HTML"
    )

    client = TelegramClient(
        StringSession(),
        config.API_ID,
        config.API_HASH,
        device_model="Samsung Galaxy S22 Ultra",
        system_version="Android 13",
        app_version="10.3.2",
        lang_code="uz",
        system_lang_code="uz"
    )

    try:
        await client.connect()
        sent_code = await client.send_code_request(phone_number)
        
        active_login_clients[user_id] = {
            "client": client,
            "phone": phone_number,
            "phone_code_hash": sent_code.phone_code_hash
        }

        await state.set_state(ConnectAccount.waiting_for_code)

        resend_buttons = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Qayta kod yuborish", callback_data="resend_code")],
            [InlineKeyboardButton(text="🔑 Session String usuli", callback_data="login_method:session")],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_login")]
        ])

        code_text = (
            f"📩 <b>Kod yuborildi!</b>\n\n"
            f"📲 <b>Raqam:</b> <code>{phone_number}</code>\n\n"
            f"🛡 <b>TELEGRAM XAVFSISLIK QOIDASI:</b>\n"
            f"Telegram kodingizni bloklamasligi uchun, kod raqamlari orasiga <b>bo'shliq (probel)</b> qo'yib yuboring!\n\n"
            f"✅ <b>To'g'ri format:</b> <code>1 2 3 4 5</code>  yoki  <code>1-2-3-4-5</code>\n"
            f"❌ <b>Xato format:</b> <code>12345</code> <i>(Telegram buni ulashilgan deb bloklaydi!)</i>\n\n"
            f"👇 Kodingizni <code>1 2 3 4 5</code> shaklida yozib yuboring:"
        )

        try:
            await msg.edit_text(code_text, parse_mode="HTML", reply_markup=resend_buttons)
        except Exception:
            await message.answer(code_text, parse_mode="HTML", reply_markup=resend_buttons)

    except Exception as e:
        err_str = str(e)
        try:
            if client.is_connected():
                await client.disconnect()
        except Exception:
            pass

        if "FLOOD_WAIT" in err_str.upper() or "FLOOD" in err_str.upper():
            wait_sec = "".join(filter(str.isdigit, err_str)) or "60"
            err_msg = f"⏳ <b>Telegram cheklovi (FloodWait)!</b>\n\nKo'p marta urinish bo'ldi. Iltimos <b>{wait_sec} soniya</b> kutib qaytadan urinib ko'ring."
        elif "PHONE_NUMBER_INVALID" in err_str.upper():
            err_msg = "❌ <b>Telefon raqami noto'g'ri!</b>\n\nRaqamni to'g'ri formatda yuboring:\n<code>+998901234567</code>"
        elif "PHONE_NUMBER_BANNED" in err_str.upper():
            err_msg = "❌ <b>Bu telefon raqam Telegram tomonidan bloklangan!</b>"
        else:
            err_msg = f"❌ <b>Kod yuborishda xatolik:</b> <code>{html.escape(err_str[:200])}</code>\n\nQaytadan urinish uchun 'Soat O'rnatish 🕒' tugmasini bosing."

        try:
            await msg.edit_text(err_msg, parse_mode="HTML")
        except Exception:
            await message.answer(err_msg, parse_mode="HTML")
        await state.clear()


@dp.callback_query(F.data == "resend_code")
async def resend_code_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    user_data = active_login_clients.get(user_id)
    if not user_data:
        await callback.answer("❌ Seans muddati o'tgan! Qaytadan ulash tugmasini bosing.", show_alert=True)
        return

    client: TelegramClient = user_data["client"]
    phone = user_data["phone"]

    try:
        sent_code = await client.send_code_request(phone)
        user_data["phone_code_hash"] = sent_code.phone_code_hash
        await callback.answer("🔄 Kod qayta yuborildi!", show_alert=True)

        resend_buttons = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Yana kod yuborish", callback_data="resend_code")],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_login")]
        ])

        await callback.message.edit_text(
            f"🔄 <b>Kod qayta yuborildi!</b>\n\n"
            f"📌 Telegram rasmiy chatini tekshiring va <b>5 raqamli login kodi</b>ni shu yerga yozing:",
            parse_mode="HTML",
            reply_markup=resend_buttons
        )
    except Exception as e:
        err_str = str(e)
        if "FLOOD_WAIT" in err_str.upper():
            wait_sec = "".join(filter(str.isdigit, err_str)) or "60"
            await callback.answer(f"⏳ Iltimos {wait_sec} soniya kutib qayta urinib ko'ring.", show_alert=True)
        else:
            await callback.answer(f"❌ Qayta yuborishda xatolik: {err_str[:100]}", show_alert=True)


@dp.callback_query(F.data == "cancel_login")
async def cancel_login_handler(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    await cleanup_user_login_session(user_id)
    await state.clear()
    await callback.answer("Bekor qilindi")
    await callback.message.edit_text("❌ Akkaunt ulash jarayoni bekor qilindi.")


@dp.message(ConnectAccount.waiting_for_code)
async def process_code(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user_data = active_login_clients.get(user_id)

    if not user_data:
        await message.answer("❌ Seans muddati o'tgan. Qaytadan /start bosing.", reply_markup=get_main_reply_keyboard())
        await state.clear()
        return

    raw_code = message.text.strip()
    clean_code = "".join(filter(str.isdigit, raw_code))

    if len(clean_code) < 5:
        await message.answer(
            "⚠️ <b>Kiritilgan kod formati noto'g'ri!</b>\n\n"
            "Telegram rasmiy chatidan kelgan <b>5 xonali raqamli kod</b>ni yuboring (Masalan: <code>12345</code>):",
            parse_mode="HTML"
        )
        return

    client: TelegramClient = user_data["client"]
    phone = user_data["phone"]
    phone_code_hash = user_data["phone_code_hash"]

    try:
        await client.sign_in(phone=phone, code=clean_code[:6], phone_code_hash=phone_code_hash)
        session_str = client.session.save()
        me = await client.get_me()
        await client.disconnect()

        is_vip = 1 if (
            config.is_vip_account(username=message.from_user.username, phone=phone) or
            config.is_vip_account(username=getattr(me, "username", None), phone=getattr(me, "phone", None))
        ) else 0

        save_user(user_id, session_str, is_vip=is_vip)
        del active_login_clients[user_id]

        vip_msg = "\n👑 <b>Sizga TEKIN VIP maqomi taqdim etildi!</b>" if is_vip else ""
        await message.answer(
            f"✅ <b>Akkauntingiz muvaffaqiyatli ulandi!</b>{vip_msg}\n\n"
            "Profilingizdagi soat avtomatik ravishda har daqiqada yangilanadi.",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard()
        )
        await state.clear()

    except SessionPasswordNeededError:
        # 2FA (ikki bosqichli tasdiqlash) yoqilgan
        await state.set_state(ConnectAccount.waiting_for_password)
        await message.answer(
            "🔐 <b>2-Bosqichli Tasdiqlash (2FA) Aniqlandi!</b>\n\n"
            "Akkauntingizda qo'shimcha xavfsizlik paroli yoqilgan.\n\n"
            "✏️ Telegram 2FA parolingizni (cloud parol) shu yerga yozing:\n"
            "<i>(Bu Telegram ilovangizda o'zingiz o'rnatgan parol)</i>",
            parse_mode="HTML"
        )
    except (PhoneCodeInvalidError, PhoneCodeExpiredError):
        resend_buttons = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Qayta kod yuborish", callback_data="resend_code")],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_login")]
        ])
        await message.answer(
            "❌ <b>Kiritilgan kod noto'g'ri yoki muddati o'tgan!</b>\n\n"
            "Kodni qayta tekshirib yozing yoki pastdagi <b>'🔄 Qayta kod yuborish'</b> tugmasini bosing:",
            parse_mode="HTML",
            reply_markup=resend_buttons
        )
    except Exception as e:
        await message.answer(
            f"❌ <b>Xatolik yuz berdi:</b> <code>{html.escape(str(e))}</code>\n\n"
            f"Qaytadan ulash uchun /start bosing.",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard()
        )
        await cleanup_user_login_session(user_id)
        await state.clear()


@dp.message(ConnectAccount.waiting_for_password)
async def process_password(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    password = message.text.strip()
    user_data = active_login_clients.get(user_id)

    if not user_data:
        await message.answer("❌ Seans muddati o'tgan. Qaytadan /start bosing.", reply_markup=get_main_reply_keyboard())
        await state.clear()
        return

    client: TelegramClient = user_data["client"]
    phone = user_data.get("phone")

    try:
        await client.sign_in(password=password)
        session_str = client.session.save()
        me = await client.get_me()
        await client.disconnect()

        is_vip = 1 if (
            config.is_vip_account(username=message.from_user.username, phone=phone) or
            config.is_vip_account(username=getattr(me, "username", None), phone=getattr(me, "phone", None))
        ) else 0

        save_user(user_id, session_str, is_vip=is_vip)
        del active_login_clients[user_id]

        vip_msg = "\n👑 <b>Sizga TEKIN VIP maqomi taqdim etildi!</b>" if is_vip else ""
        await message.answer(
            f"✅ <b>Parol tasdiqlandi va akkaunt ulandi!</b>{vip_msg}\n\n"
            "Profilingizdagi soat avtomatik har daqiqada yangilanadi.",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard()
        )
        await state.clear()
    except (PasswordHashInvalidError, PyroPasswordHashInvalid):
        await message.answer(
            "❌ <b>2FA Paroli Noto'g'ri!</b>\n\n"
            "Kiritgan parolingiz noto'g'ri. Qayta kiriting:",
            parse_mode="HTML"
        )
    except Exception as e:
        await message.answer(
            f"❌ <b>Parol tekshirishda xatolik:</b> <code>{html.escape(str(e))}</code>\n\n"
            f"Qaytadan /start bosing.",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard()
        )
        await cleanup_user_login_session(user_id)
        await state.clear()

# --- FONT MENU ---
@dp.callback_query(F.data == "show_tariffs_alert")
async def show_tariffs_alert_handler(callback: types.CallbackQuery):
    await callback.answer()
    await menu_tariflar(callback.message)

@dp.callback_query(F.data == "menu_fonts")
async def menu_fonts_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    username = callback.from_user.username
    if not is_user_vip(user_id=user_id, username=username):
        await callback.answer("🔒 Fontni o'zgartirish faqat VIP tarifda mavjud!", show_alert=True)
        buttons = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⭐ VIP Tarifni xarid qilish 🛍", callback_data="show_tariffs_alert")]
        ])
        await callback.message.answer(
            "🔒 <b>Soat Fontini O'zgartirish (Free Tarif)</b>\n\n"
            "Free (Tekin) tarifda soat fontini o'zgartirib bo'lmaydi.\n"
            "Chiroyli soat fontlaridan foydalanish uchun <b>VIP tariflar</b>imizdan birini tanlang! 👑",
            parse_mode="HTML",
            reply_markup=buttons
        )
        return

    user = get_user(user_id, username=username)
    current_font = user[4] if (user and len(user) > 4 and user[4]) else "bold"

    buttons = []
    font_keys = list(config.FONTS.keys())
    
    for i in range(0, len(font_keys), 2):
        row = []
        k1 = font_keys[i]
        label1 = config.FONT_NAMES.get(k1, k1)
        if k1 == current_font:
            label1 = f"✅ {label1}"
        row.append(InlineKeyboardButton(text=label1, callback_data=f"set_font:{k1}"))

        if i + 1 < len(font_keys):
            k2 = font_keys[i + 1]
            label2 = config.FONT_NAMES.get(k2, k2)
            if k2 == current_font:
                label2 = f"✅ {label2}"
            row.append(InlineKeyboardButton(text=label2, callback_data=f"set_font:{k2}"))
        buttons.append(row)

    current_time = get_tashkent_time_str()
    sample_formatted = config.format_time(current_time, current_font)

    text = (
        f"🎨 <b>Soat Fontini Tanlang</b>\n\n"
        f"📌 <b>Hozirgi fontdagi soatingiz:</b> <code>{sample_formatted}</code>\n\n"
        f"Quyidagi fontlardan birini tanlang:"
    )
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

@dp.callback_query(F.data.startswith("set_font:"))
async def set_font_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    username = callback.from_user.username
    if not is_user_vip(user_id=user_id, username=username):
        await callback.answer("🔒 Fontni o'zgartirish uchun VIP tarif kerak!", show_alert=True)
        return

    font_key = callback.data.split(":")[1]
    update_user_font(user_id, font_key)

    current_time = get_tashkent_time_str()
    formatted = config.format_time(current_time, font_key)

    await callback.answer(f"✅ Font tanlandi: {formatted}")
    await menu_fonts_handler(callback)

# --- CUSTOM BIO MENU ---
@dp.callback_query(F.data == "menu_bio")
async def menu_bio_handler(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    username = callback.from_user.username
    if not is_user_vip(user_id=user_id, username=username):
        await callback.answer("🔒 Shaxsiy reklama o'rnatish faqat VIP tarifda mavjud!", show_alert=True)
        buttons = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⭐ VIP Tarifni xarid qilish 🛍", callback_data="show_tariffs_alert")]
        ])
        await callback.message.answer(
            "🔒 <b>Bio (Reklama) Matnini Sozlash (Free Tarif)</b>\n\n"
            "Free (Tekin) tarifda shaxsiy reklama yoki o'z bio matningizni qo'yish taqiqlangan.\n"
            "Profilingizga o'z reklamangizni o'rnatish uchun <b>VIP tariflar</b>imizga obuna bo'ling! 👑",
            parse_mode="HTML",
            reply_markup=buttons
        )
        return

    user = get_user(user_id, username=username)
    custom_bio = user[6] if (user and len(user) > 6 and user[6]) else config.DEFAULT_BIO

    safe_bio = html.escape(custom_bio)
    text = (
        f"📝 <b>Bio Matnini Sozlash</b>\n\n"
        f"📌 <b>Hozirgi bio matningiz:</b>\n<code>{safe_bio}</code>\n\n"
        f"💡 Matn tarkibida <code>{'{time}'}</code> belgisini ishlatishingiz mumkin.\n"
        f"<i>(Masalan: <code>⏰ Vaqt: {{time}} | Mening profilim</code>)</i>\n\n"
        f"Yangi bio matnini yuboring yoki standart holatga qaytarish tugmasini bosing:"
    )

    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Standart Bio'ga qaytarish", callback_data="reset_bio")]
    ])

    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=buttons)
    await state.set_state(CustomBioState.waiting_for_bio)

@dp.message(CustomBioState.waiting_for_bio)
async def process_custom_bio(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    username = message.from_user.username
    if not is_user_vip(user_id=user_id, username=username):
        await state.clear()
        await message.answer(
            "🔒 <b>Free tarifda shaxsiy reklama matnini o'rnatish taqiqlangan!</b>\n\n"
            "Iltimos, <b>Tariflar 🛍</b> bo'limidan VIP tarif xarid qiling.",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=user_id, username=username)
        )
        return

    new_bio = message.text.strip()
    update_user_bio_text(user_id, new_bio)

    safe_bio = html.escape(new_bio)
    await message.answer(
        f"✅ <b>Yangi bio matni saqlandi!</b>\n\n<code>{safe_bio}</code>",
        parse_mode="HTML",
        reply_markup=get_main_reply_keyboard(user_id=user_id, username=username)
    )
    await state.clear()

@dp.callback_query(F.data == "reset_bio")
async def reset_bio_handler(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    user_id = callback.from_user.id
    update_user_bio_text(user_id, config.DEFAULT_BIO)
    await callback.answer("✅ Bio matni standart holatga qaytarildi!")

# --- CUSTOM NAME (ISM/NIK) MENU ---
@dp.callback_query(F.data == "menu_name")
async def menu_name_handler(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = get_user(user_id)
    custom_name = user[3] if (user and len(user) > 3 and user[3]) else "(Telegram asli)"

    safe_name = html.escape(custom_name)
    text = (
        f"👤 <b>Profil Ismini (Nikni) Sozlash</b>\n\n"
        f"📌 <b>Hozirgi ismingiz (Nik):</b> <code>{safe_name}</code>\n\n"
        f"📌 <b>Profil joylashuvi:</b>\n"
        f"• <b>Ism (First Name):</b> Siz yuboradigan ism/nik\n"
        f"• <b>Familya (Last Name):</b> Avto-soat (Masalan: <code>16:45</code>)\n"
        f"• <b>Bio (About):</b> Reklama matni\n\n"
        f"Yangi ism/nik yuboring yoki asli holatiga qaytarish tugmasini bosing:"
    )

    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Asl Telegram ismga qaytarish", callback_data="reset_name")]
    ])

    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=buttons)
    await state.set_state(CustomNameState.waiting_for_custom_name)

@dp.message(CustomNameState.waiting_for_custom_name)
async def process_custom_name(message: types.Message, state: FSMContext):
    new_name = message.text.strip()
    user_id = message.from_user.id
    update_user_custom_name(user_id, new_name)

    safe_name = html.escape(new_name)
    await message.answer(
        f"✅ <b>Yangi ism/nik saqlandi!</b>\n\n<code>{safe_name}</code>",
        parse_mode="HTML",
        reply_markup=get_main_reply_keyboard()
    )
    await state.clear()

@dp.callback_query(F.data == "reset_name")
async def reset_name_handler(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    user_id = callback.from_user.id
    update_user_custom_name(user_id, None)
    await callback.answer("✅ Asl Telegram ismingiz tiklandi!")

# --- STATUS MENU ---
@dp.callback_query(F.data == "menu_status")
async def menu_status_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    user = get_user(user_id, username=callback.from_user.username)

    if not user:
        await callback.answer("❌ Akkaunt topilmadi!")
        return

    is_vip = user[2] == 1
    custom_name = user[3] or "(Asl Telegram ism)"
    font_style = user[4] or "bold"
    is_active = user[5] == 1
    custom_bio = user[6] or config.DEFAULT_BIO

    current_time = get_tashkent_time_str()
    formatted_time = config.format_time(current_time, font_style)
    formatted_bio = custom_bio.replace("{time}", formatted_time)

    status_icon = "✅ Faol" if is_active else "⏸ To'xtatilgan"
    vip_icon = "👑 Tekin VIP" if is_vip else "Standard"

    text = (
        f"📊 <b>Profilingiz Avto-soat Holati</b>\n\n"
        f"🆔 <b>User ID:</b> <code>{user_id}</code>\n"
        f"👑 <b>VIP Maqomi:</b> <code>{vip_icon}</code>\n"
        f"⚡️ <b>Holat:</b> {status_icon}\n"
        f"🎨 <b>Font:</b> <code>{config.FONT_NAMES.get(font_style, font_style)}</code>\n"
        f"👤 <b>Ism (First Name):</b> <code>{html.escape(custom_name)}</code>\n"
        f"⏰ <b>Familya (Last Name / Soat):</b> <code>{formatted_time}</code>\n"
        f"📝 <b>Bio (About / Reklama):</b>\n<code>{html.escape(formatted_bio[:70])}</code>\n"
    )
    await callback.message.edit_text(text, parse_mode="HTML")

# --- TOGGLE CLOCK ---
@dp.callback_query(F.data == "toggle_clock")
async def toggle_clock_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    user = get_user(user_id)
    is_active = user[5] == 1 if (user and len(user) > 5) else False

    if is_active:
        await callback.answer("⏳ Soat to'xtatilib, profil tozalanmoqda...", show_alert=False)
        await cleanup_user_telegram_profile(user_id, full_logout=False)
        msg = "⏸ Soat to'xtatildi hamda profildan soat va bio reklama olib tashlandi!"
    else:
        toggle_user_active(user_id)
        msg = "▶️ Soat muvaffaqiyatli yoqildi!"
        await callback.answer("▶️ Soat yoqildi!")

    text = f"⚙️ <b>Soat Sozlamalari</b>\n\n{msg}"
    buttons = build_clock_manage_keyboard(user_id)
    try:
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=buttons)
    except Exception:
        await callback.message.answer(text, parse_mode="HTML", reply_markup=buttons)

# --- DELETE ACCOUNT ---
@dp.callback_query(F.data == "confirm_delete")
async def confirm_delete_handler(callback: types.CallbackQuery):
    text = "⚠️ <b>Haqiqatdan ham akkauntingizni uzib, soatni o'chirmoqchimisiz?</b>\n\n📌 <i>Ushbu amal Telegram seansingizni sign out qiladi va profildan barcha soat/bio sozlamalarini tozalaydi.</i>"
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Ha, o'chirish", callback_data="do_delete"),
            InlineKeyboardButton(text="❌ Bekor qilish", callback_data="menu_soat")
        ]
    ])
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=buttons)

@dp.callback_query(F.data == "do_delete")
async def do_delete_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    await callback.answer("⏳ Profilingiz tozalanmoqda va seans sign out qilinmoqda...", show_alert=False)
    
    await cleanup_user_telegram_profile(user_id, full_logout=True)

    text = (
        "❌ <b>Akkauntingiz botdan to'liq uzildi!</b>\n\n"
        "• Telegram seansingiz <b>sign out</b> qilindi.\n"
        "• Profildan avto-soat va bio reklama matni olib tashlandi.\n\n"
        "Qayta ulash uchun pastdagi <b>📱 Akkauntni ulash</b> tugmasini bosing:"
    )
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Akkauntni ulash", callback_data="add_account")]
    ])
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=buttons)



# --- ADMIN PANEL HANDLERS ---
@dp.message(F.text == "👑 Admin Panel")
@dp.message(Command("admin"))
async def admin_panel_handler(message: types.Message):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        await message.answer("❌ Siz bot admini emassiz!", reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username))
        return

    admin_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👑 VIP / Tarif Berish (Vaqt Bilan)", callback_data="admin_grant_user_start")],
        [InlineKeyboardButton(text="➕ Umrbod VIP Qo'shish (Nik/Tel)", callback_data="admin_vip_add"), InlineKeyboardButton(text="➖ VIP O'chirish", callback_data="admin_vip_remove")],
        [InlineKeyboardButton(text="📋 VIP Ro'yxati", callback_data="admin_vip_list"), InlineKeyboardButton(text="📊 Bot Statistikasi", callback_data="admin_stats")],
        [InlineKeyboardButton(text="📩 Shikoyat va Murojaatlar", callback_data="admin_complaints_menu")],
        [InlineKeyboardButton(text="📊 So'rovnoma Yaratish (Poll)", callback_data="admin_survey_menu")],
        [InlineKeyboardButton(text="📢 Reklama Yuborish (Broadcast)", callback_data="admin_broadcast")]
    ])

    await message.answer(
        "👑 <b>ASOSIY ADMIN PANEL</b>\n\n"
        "Xush kelibsiz, Admin!\n"
        "Quyidagi tugmalar orqali foydalanuvchilarga Tarif va Vaqt biriktirishingiz, so'rovnoma o'tkazishingiz, murojaatlarni boshqarishingiz yoki reklama yuborishingiz mumkin:",
        parse_mode="HTML",
        reply_markup=admin_keyboard
    )

# --- SHIKOYAT VA TAKLIFLAR (USER SIDE) ---
@dp.message(F.text == "✍️ Shikoyat va Takliflar")
async def user_complaint_start(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if is_user_blocked(user_id):
        await message.answer(
            "❌ <b>Siz bot orqali shikoyat/murojaat yuborishdan bloklangansiz!</b>\n\n"
            f"Zaruriyat bo'lsa administrator @{config.ADMIN_USERNAME} bilan bog'laning.",
            parse_mode="HTML"
        )
        return

    await state.set_state(ComplaintState.waiting_for_content)
    await message.answer(
        "✍️ <b>Shikoyat va Takliflar Bo'limi</b>\n\n"
        "Bot bo'yicha taklif, murojaat yoki shikoyatingizni matn, rasm yoki video shaklida yozib yuboring.\n\n"
        "📌 <i>Sizning xabaringiz administratorga tezkor ravishda yetkaziladi va bot orqali javob beriladi.</i>\n\n"
        "<i>(Jarayonni bekor qilish uchun /cancel yozing)</i>",
        parse_mode="HTML"
    )

@dp.message(Command("cancel"))
async def cancel_action(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state:
        await state.clear()
        await message.answer("❌ Jarayon bekor qilindi.", reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username))

@dp.message(ComplaintState.waiting_for_content)
async def process_user_complaint_content(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    username = message.from_user.username or "yo_q"
    full_name = message.from_user.full_name or "Foydalanuvchi"

    if is_user_blocked(user_id):
        await state.clear()
        await message.answer("❌ Siz bloklangansiz.")
        return

    content_text = message.text or message.caption or ""
    media_type = "text"
    media_id = None

    if message.photo:
        media_type = "photo"
        media_id = message.photo[-1].file_id
    elif message.video:
        media_type = "video"
        media_id = message.video.file_id
    elif message.voice:
        media_type = "voice"
        media_id = message.voice.file_id
    elif message.document:
        media_type = "document"
        media_id = message.document.file_id

    created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    complaint_id = None
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO complaints (user_id, username, full_name, content, media_type, media_id, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
        """, (user_id, username, full_name, content_text, media_type, media_id, created_at))
        conn.commit()
        complaint_id = cursor.lastrowid

    await state.clear()

    # Notify Admins
    admin_buttons = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="💬 Javob berish", callback_data=f"admin_reply_comp:{complaint_id}"),
            InlineKeyboardButton(text="✅ Ko'rib chiqildi", callback_data=f"admin_close_comp:{complaint_id}")
        ],
        [
            InlineKeyboardButton(text="🚫 Foydalanuvchini Bloklash", callback_data=f"admin_block_comp:{user_id}")
        ]
    ])

    admin_msg_text = (
        f"📩 <b>YANGI MUROJAAT / SHIKOYAT (# {complaint_id})</b>\n\n"
        f"👤 <b>Foydalanuvchi:</b> {html.escape(full_name)} (@{html.escape(username)})\n"
        f"🆔 <b>ID:</b> <code>{user_id}</code>\n"
        f"📅 <b>Vaqt:</b> {created_at}\n\n"
        f"💬 <b>Matn:</b>\n{html.escape(content_text or '(Media xabar)')}"
    )

    db_admins = set(get_admin_chats())
    target_admins = db_admins | ADMIN_CHAT_IDS

    for adm in target_admins:
        try:
            if media_type == "photo":
                await bot.send_photo(adm, media_id, caption=admin_msg_text, parse_mode="HTML", reply_markup=admin_buttons)
            elif media_type == "video":
                await bot.send_video(adm, media_id, caption=admin_msg_text, parse_mode="HTML", reply_markup=admin_buttons)
            elif media_type == "voice":
                await bot.send_voice(adm, media_id, caption=admin_msg_text, parse_mode="HTML", reply_markup=admin_buttons)
            else:
                await bot.send_message(adm, admin_msg_text, parse_mode="HTML", reply_markup=admin_buttons)
        except Exception as e:
            logging.error(f"Admin target {adm} ga murojaat yuborishda xatolik: {e}")

    await message.answer(
        f"✅ <b>Murojaatingiz qabul qilindi!</b>\n\n"
        f"🆔 Murojaat ID: <code>#{complaint_id}</code>\n"
        f"Administratorlar murojaatni o'rganib, tez orada bot orqali javob yo'llashadi.",
        parse_mode="HTML",
        reply_markup=get_main_reply_keyboard(user_id=user_id, username=message.from_user.username)
    )

# --- ADMIN COMPLAINT ACTIONS ---
@dp.callback_query(F.data.startswith("admin_reply_comp:"))
async def admin_reply_comp_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return

    complaint_id = int(callback.data.split(":")[1])
    await state.update_data(reply_complaint_id=complaint_id)
    await state.set_state(AdminComplaintState.waiting_for_reply)

    await callback.message.answer(
        f"💬 <b>#{complaint_id}-sonli murojaatga javob yozing:</b>\n\n"
        f"Foydalanuvchiga yubormoqchi bo'lgan javobingizni matn shaklida kiriting:",
        parse_mode="HTML"
    )
    await callback.answer()

@dp.message(AdminComplaintState.waiting_for_reply)
async def process_admin_complaint_reply(message: types.Message, state: FSMContext):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        return

    data = await state.get_data()
    complaint_id = data.get("reply_complaint_id")
    reply_text = message.text.strip() if message.text else ""

    if not complaint_id or not reply_text:
        await message.answer("❌ Xatolik yuz berdi. Qaytadan urinib ko'ring.")
        await state.clear()
        return

    comp = None
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, content FROM complaints WHERE id = ?", (complaint_id,))
        comp = cursor.fetchone()
        if comp:
            cursor.execute("UPDATE complaints SET status = 'answered', admin_reply = ? WHERE id = ?", (reply_text, complaint_id))
            conn.commit()

    if comp:
        target_user_id, orig_content = comp[0], comp[1]
        try:
            await bot.send_message(
                target_user_id,
                f"📩 <b>ADMINISTRATOR JAVOBI</b>\n\n"
                f"📌 <b>Sizning murojaatingiz (# {complaint_id}):</b>\n"
                f"<i>{html.escape(orig_content or '')}</i>\n\n"
                f"💬 <b>Javob:</b>\n"
                f"{html.escape(reply_text)}",
                parse_mode="HTML"
            )
            await message.answer(f"✅ <b>#{complaint_id}-sonli murojaatga javob foydalanuvchiga yuborildi!</b>", parse_mode="HTML")
        except Exception as e:
            await message.answer(f"⚠️ Foydalanuvchiga javob yuborishda xatolik (Botni bloklagan bo'lishi mumkin): {e}")

    await state.clear()

@dp.callback_query(F.data.startswith("admin_close_comp:"))
async def admin_close_comp_handler(callback: types.CallbackQuery):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        return

    complaint_id = int(callback.data.split(":")[1])
    with get_db() as conn:
        conn.execute("UPDATE complaints SET status = 'answered' WHERE id = ?", (complaint_id,))
        conn.commit()

    await callback.answer("✅ Murojaat ko'rib chiqilgan deb belgilandi!", show_alert=True)
    try:
        if callback.message.photo or callback.message.video:
            current_caption = callback.message.caption or ""
            await callback.message.edit_caption(caption=current_caption + "\n\n✅ <b>KO'RIB CHIQILDI</b>", parse_mode="HTML")
        else:
            current_text = callback.message.text or ""
            await callback.message.edit_text(text=current_text + "\n\n✅ <b>KO'RIB CHIQILDI</b>", parse_mode="HTML")
    except Exception:
        pass

@dp.callback_query(F.data.startswith("admin_block_comp:"))
async def admin_block_comp_handler(callback: types.CallbackQuery):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        return

    target_user_id = int(callback.data.split(":")[1])
    block_user_complaints(target_user_id)
    await callback.answer(f"🚫 Foydalanuvchi ({target_user_id}) murojaat yuborishdan bloklandi!", show_alert=True)

@dp.callback_query(F.data == "admin_complaints_menu")
async def admin_complaints_menu_handler(callback: types.CallbackQuery):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        return

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, user_id, full_name, content, status, created_at FROM complaints ORDER BY id DESC LIMIT 10")
        rows = cursor.fetchall()

    if not rows:
        await callback.message.edit_text("📩 <b>Hozircha hech qanday murojaat/shikoyat kelib tushmagan.</b>", parse_mode="HTML")
        return

    text = "📩 <b>SO'NGGI KELIB TUSHGAN MUROJAATLAR:</b>\n\n"
    for r in rows:
        c_id, u_id, name, cnt, status, c_at = r[0], r[1], r[2], r[3], r[4], r[5]
        st_icon = "⏳ Kutilmoqda" if status == "pending" else "✅ Javob berilgan"
        short_cnt = cnt[:40] if cnt else "(Media)"
        text += f"• <b>#{c_id}</b> | {html.escape(name)} ({u_id})\n  💬 {html.escape(short_cnt)}\n  STATUS: {st_icon} | {c_at}\n\n"

    await callback.message.edit_text(text, parse_mode="HTML")

# --- SO'ROVNOMA VA POLLS (ADMIN & USER SYSTEM) ---

@dp.callback_query(F.data == "admin_survey_menu")
async def admin_survey_menu_handler(callback: types.CallbackQuery):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        return

    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Telegram Rasmiy Poll Yuborish", callback_data="admin_survey_type:native")],
        [InlineKeyboardButton(text="✨ Bot Interaktiv So'rovnomasi", callback_data="admin_survey_type:interactive")],
        [InlineKeyboardButton(text="📋 So'rovnomalar Natijalari", callback_data="admin_survey_results")]
    ])

    await callback.message.edit_text(
        "📊 <b>SO'ROVNOMA VA POLL YARATISH BO'LIMI</b>\n\n"
        "Foydalanuvchilar fikrini o'rganish uchun so'rovnoma turini tanlang:\n\n"
        "1️⃣ <b>Telegram Rasmiy Poll:</b> Telegram native so'rovnomasi (har bir foydalanuvchiga yuboriladi).\n"
        "2️⃣ <b>Bot Interaktiv So'rovnomasi:</b> Bot menyusi inline knopkalari orqali so'rovnoma yaratish va bot admin panelida natijalarni kuzatish.",
        parse_mode="HTML",
        reply_markup=buttons
    )

@dp.callback_query(F.data.startswith("admin_survey_type:"))
async def admin_survey_type_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        return

    s_type = callback.data.split(":")[1]
    await state.update_data(survey_type=s_type)
    await state.set_state(SurveyState.waiting_for_question)

    await callback.message.edit_text(
        "✏️ <b>SO'ROVNOMA SAVOLINI KIRITING</b>\n\n"
        "Foydalanuvchilarga beriladigan savol matnini yuboring:\n"
        "<i>(Masalan: Botimiz sifatini qanday baholaysiz?)</i>",
        parse_mode="HTML"
    )

@dp.message(SurveyState.waiting_for_question)
async def process_survey_question(message: types.Message, state: FSMContext):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        return

    question = message.text.strip() if message.text else ""
    if not question:
        await message.answer("❌ Savol matni bo'sh bo'lishi mumkin emas!")
        return

    await state.update_data(survey_question=question)
    await state.set_state(SurveyState.waiting_for_options)

    await message.answer(
        "✏️ <b>SO'ROVNOMA VARIANTLARINI KIRITING</b>\n\n"
        "Javob variantlarini <b>vergul (,)</b> bilan ajratib yuboring:\n"
        "<i>(Masalan: A'lo ⭐, Yaxshi 👍, O'rtacha 😐, Yomon 👎)</i>",
        parse_mode="HTML"
    )

@dp.message(SurveyState.waiting_for_options)
async def process_survey_options(message: types.Message, state: FSMContext):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        return

    raw_options = message.text.strip() if message.text else ""
    options = [o.strip() for o in raw_options.replace("\n", ",").split(",") if o.strip()]

    if len(options) < 2:
        await message.answer("❌ Kamida 2 ta javob varianti kiritilishi kerak! Vergul bilan ajratib qayta yuboring:")
        return
    if len(options) > 10:
        await message.answer("❌ Maksimum 10 ta javob varianti kiritish mumkin!")
        return

    data = await state.get_data()
    s_type = data.get("survey_type")
    question = data.get("survey_question")

    await message.answer("🔄 So'rovnoma barcha foydalanuvchilarga tarqatilmoqda...")

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM users")
        user_rows = cursor.fetchall()

    success_count = 0
    fail_count = 0

    if s_type == "native":
        for u in user_rows:
            try:
                await bot.send_poll(
                    chat_id=u[0],
                    question=question,
                    options=options,
                    is_anonymous=True
                )
                success_count += 1
                await asyncio.sleep(0.05)
            except Exception:
                fail_count += 1
    else:
        created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        options_json = json.dumps(options, ensure_ascii=False)

        survey_id = None
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO surveys (question, options, created_at, is_active)
                VALUES (?, ?, ?, 1)
            """, (question, options_json, created_at))
            conn.commit()
            survey_id = cursor.lastrowid

        poll_buttons = []
        for idx, opt in enumerate(options):
            poll_buttons.append([InlineKeyboardButton(text=opt, callback_data=f"vote_survey:{survey_id}:{idx}")])

        survey_text = (
            f"📊 <b>SO'ROVNOMA</b>\n\n"
            f"❓ <b>{html.escape(question)}</b>\n\n"
            f"<i>Pastdagi variantlardan birini tanlab ovoz bering 👇</i>"
        )

        for u in user_rows:
            try:
                await bot.send_message(
                    chat_id=u[0],
                    text=survey_text,
                    parse_mode="HTML",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=poll_buttons)
                )
                success_count += 1
                await asyncio.sleep(0.05)
            except Exception:
                fail_count += 1

    await message.answer(
        f"✅ <b>So'rovnoma muvaffaqiyatli tarqatildi!</b>\n\n"
        f"📤 <b>Yuborildi:</b> {success_count} ta foydalanuvchiga\n"
        f"❌ <b>Yetib bormadi:</b> {fail_count} ta",
        parse_mode="HTML",
        reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username)
    )
    await state.clear()

@dp.callback_query(F.data.startswith("vote_survey:"))
async def vote_survey_handler(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    survey_id = int(parts[1])
    option_idx = int(parts[2])
    user_id = callback.from_user.id
    created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with get_db() as conn:
            conn.execute("""
                INSERT INTO survey_votes (survey_id, user_id, option_index, created_at)
                VALUES (?, ?, ?, ?)
            """, (survey_id, user_id, option_idx, created_at))
            conn.commit()
        await callback.answer("✅ Ovingiz muvaffaqiyatli qabul qilindi! Rahmat.", show_alert=True)
    except sqlite3.IntegrityError:
        await callback.answer("⚠️ Siz ushbu so'rovnomada allaqachon ovoz bergansiz!", show_alert=True)
    except Exception as e:
        await callback.answer("❌ Xatolik yuz berdi!", show_alert=True)

@dp.callback_query(F.data == "admin_survey_results")
async def admin_survey_results_handler(callback: types.CallbackQuery):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        return

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, question, options, created_at FROM surveys ORDER BY id DESC LIMIT 5")
        surveys = cursor.fetchall()

    if not surveys:
        await callback.message.edit_text("📋 <b>Hozircha bot interaktiv so'rovnomalari yaratilmagan.</b>", parse_mode="HTML")
        return

    text = "📊 <b>SO'ROVNOMALAR NATIJALARI</b>\n\n"

    for s in surveys:
        s_id, question, options_raw, c_at = s[0], s[1], s[2], s[3]
        options = json.loads(options_raw)

        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT option_index, COUNT(*) FROM survey_votes WHERE survey_id = ? GROUP BY option_index", (s_id,))
            vote_rows = cursor.fetchall()

        vote_counts = {r[0]: r[1] for r in vote_rows}
        total_votes = sum(vote_counts.values())

        text += f"❓ <b>#{s_id}: {html.escape(question)}</b> ({c_at})\n"
        text += f"👥 <b>Jami ovozlar:</b> {total_votes} ta\n"

        for idx, opt in enumerate(options):
            cnt = vote_counts.get(idx, 0)
            pct = (cnt / total_votes * 100) if total_votes > 0 else 0
            text += f"  • {html.escape(opt)}: <b>{cnt} ta</b> ({pct:.1f}%)\n"
        text += "\n"

    await callback.message.edit_text(text, parse_mode="HTML")


# --- ADMIN MANUAL TARIFF & DURATION ASSIGNMENT ---

@dp.callback_query(F.data == "admin_grant_user_start")
async def admin_grant_user_start_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return

    await callback.message.edit_text(
        "👑 <b>Foydalanuvchiga VIP / Tarif va Vaqt Biriktirish</b>\n\n"
        "Tarif/VIP beriladigan foydalanuvchining:\n"
        "• <b>User ID</b>-sini (masalan: <code>123456789</code>)\n"
        "• yoki <b>Username</b>-ini (masalan: <code>@username</code>) yozib yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(AdminState.waiting_for_user_target)

@dp.message(AdminState.waiting_for_user_target)
async def process_admin_user_target(message: types.Message, state: FSMContext):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        return

    target = message.text.strip().lstrip("@")
    if not target:
        await message.answer("❌ Noto'g'ri kiritildi!")
        return

    target_user_id = None
    if target.isdigit():
        target_user_id = int(target)
    else:
        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (target,))
        row = cursor.fetchone()
        conn.close()
        if row:
            target_user_id = row[0]

    if not target_user_id and target.isdigit():
        target_user_id = int(target)

    if target_user_id:
        await state.update_data(target_user_id=target_user_id)
    else:
        await state.update_data(target_user_str=target)

    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏰ Standard", callback_data="admin_pick_tariff:standard")],
        [InlineKeyboardButton(text="✨ Plus", callback_data="admin_pick_tariff:plus")],
        [InlineKeyboardButton(text="👑 VIP", callback_data="admin_pick_tariff:premium")]
    ])

    await message.answer(
        f"🎯 <b>Foydalanuvchi:</b> <code>{html.escape(message.text.strip())}</code>\n\n"
        f"Qaysi tarifni bermoqchisiz?",
        parse_mode="HTML",
        reply_markup=buttons
    )

@dp.callback_query(F.data.startswith("admin_pick_tariff:"))
async def admin_pick_tariff_handler(callback: types.CallbackQuery, state: FSMContext):
    tariff_key = callback.data.split(":")[1]
    await state.update_data(selected_tariff=tariff_key)

    tariff_names = {"standard": "Standard ⏰", "plus": "Plus ✨", "premium": "VIP 👑"}
    tariff_name = tariff_names.get(tariff_key, tariff_key)

    data = await state.get_data()
    target_id = data.get("target_user_id") or data.get("target_user_str")

    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👑 Bir umrga", callback_data=f"admin_set_days:{target_id}:5475")],
        [InlineKeyboardButton(text="📅 1 oyga (30 kun)", callback_data=f"admin_set_days:{target_id}:30")],
        [InlineKeyboardButton(text="📆 1 yilga (365 kun)", callback_data=f"admin_set_days:{target_id}:365")],
        [InlineKeyboardButton(text="✏️ Oy kiritish", callback_data=f"admin_input_months_prompt:{target_id}")]
    ])

    await callback.message.edit_text(
        f"📋 <b>Tarif:</b> {tariff_name}\n"
        f"👤 <b>Foydalanuvchi:</b> <code>{target_id}</code>\n\n"
        f"Qancha muddatga bermoqchisiz?",
        parse_mode="HTML",
        reply_markup=buttons
    )

@dp.callback_query(F.data.startswith("admin_select_days:"))
async def admin_select_days_handler(callback: types.CallbackQuery):
    target_user_id = callback.data.split(":")[1]

    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👑 Bir umrga", callback_data=f"admin_grant_vip:{target_user_id}:5475")],
        [InlineKeyboardButton(text="📅 1 oyga (30 kun)", callback_data=f"admin_grant_vip:{target_user_id}:30")],
        [InlineKeyboardButton(text="📆 1 yilga (365 kun)", callback_data=f"admin_grant_vip:{target_user_id}:365")],
        [InlineKeyboardButton(text="✏️ Oy kiritish", callback_data=f"admin_input_months_prompt:{target_user_id}")]
    ])

    try:
        await callback.message.edit_text(
            f"⏱ <b>Foydalanuvchi ({target_user_id}) uchun muddatni tanlang:</b>",
            parse_mode="HTML",
            reply_markup=buttons
        )
    except Exception:
        await callback.message.answer(
            f"⏱ <b>Foydalanuvchi ({target_user_id}) uchun muddatni tanlang:</b>",
            parse_mode="HTML",
            reply_markup=buttons
        )

@dp.callback_query(F.data.startswith("admin_set_days:"))
async def admin_set_days_handler(callback: types.CallbackQuery, state: FSMContext):
    parts = callback.data.split(":")
    target_id_str = parts[1]
    days = int(parts[2])

    if target_id_str.isdigit():
        target_user_id = int(target_id_str)
        set_user_vip(target_user_id, days=days)
        days_msg = "<b>UMRBOD (15+ YIL) VIP</b>" if days > 1000 else f"<b>{days} KUNLIK VIP</b>"
        try:
            await bot.send_message(
                target_user_id,
                f"🎉 <b>ADMINISTRATOR SIZGA {days_msg} TAQDIM ETDI!</b> 👑\n\n"
                f"Endi barcha fontlar va imkoniyatlar siz uchun ochiq!",
                parse_mode="HTML"
            )
        except Exception:
            pass
        days_label = "UMRBOD (15+ yil)" if days > 1000 else f"{days} kunlik"
        await callback.message.edit_text(
            f"✅ <b>User ID {target_user_id} uchun {days_label} VIP berildi!</b>",
            parse_mode="HTML"
        )
    else:
        add_vip_entry(target_id_str)
        await callback.message.edit_text(
            f"✅ <b>'{html.escape(target_id_str)}' uchun VIP muvaffaqiyatli saqlandi!</b>",
            parse_mode="HTML"
        )
    await state.clear()

@dp.callback_query(F.data.startswith("admin_input_days_prompt:"))
async def admin_input_days_prompt_handler(callback: types.CallbackQuery, state: FSMContext):
    target_id_str = callback.data.split(":")[1]
    await state.update_data(custom_target_id=target_id_str)
    await state.set_state(AdminState.waiting_for_custom_days)

    await callback.message.edit_text(
        f"✏️ <b>Ixtiyoriy Kunlar Sonini Kiriting</b>\n\n"
        f"Foydalanuvchi (<code>{html.escape(target_id_str)}</code>) nechta kun VIP bo'lishini <b>raqam ko'rinishida yuboring</b>:\n"
        f"<i>(Masalan: <code>45</code> yoki <code>180</code>)</i>",
        parse_mode="HTML"
    )

@dp.message(AdminState.waiting_for_custom_days)
async def process_custom_days_input(message: types.Message, state: FSMContext):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        return

    text = message.text.strip()
    if not text.isdigit():
        await message.answer("❌ Iltimos, faqat musbat raqam kiriting:", parse_mode="HTML")
        return

    days = int(text)
    data = await state.get_data()
    target_id_str = data.get("custom_target_id") or data.get("target_user_id")

    if not target_id_str:
        await message.answer("❌ Xatolik yuz berdi. Qaytadan urinib ko'ring.")
        await state.clear()
        return

    if str(target_id_str).isdigit():
        target_user_id = int(target_id_str)
        set_user_vip(target_user_id, days=days)
        try:
            await bot.send_message(
                target_user_id,
                f"🎉 <b>ADMINISTRATOR SIZGA {days} KUNLIK VIP TAQDIM ETDI!</b> 👑\n\n"
                f"Endi barcha fontlar va imkoniyatlar siz uchun ochiq!",
                parse_mode="HTML"
            )
        except Exception:
            pass
        await message.answer(
            f"✅ <b>User ID {target_user_id} uchun {days} kunlik VIP berildi!</b>",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username)
        )
    else:
        add_vip_entry(str(target_id_str))
        await message.answer(
            f"✅ <b>'{html.escape(str(target_id_str))}' uchun VIP saqlandi!</b>",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username)
        )
    await state.clear()

@dp.callback_query(F.data.startswith("admin_input_months_prompt:"))
async def admin_input_months_prompt_handler(callback: types.CallbackQuery, state: FSMContext):
    target_id_str = callback.data.split(":")[1]
    await state.update_data(custom_target_id=target_id_str)
    await state.set_state(AdminState.waiting_for_custom_months)

    await callback.message.edit_text(
        f"✏️ <b>Nechta OY VIP bermoqchisiz?</b>\n\n"
        f"Foydalanuvchi (<code>{html.escape(target_id_str)}</code>) uchun\n"
        f"<b>oy sonini raqam bilan yuboring:</b>\n"
        f"<i>(Masalan: <code>2</code> = 2 oy, <code>6</code> = 6 oy, <code>12</code> = 1 yil)</i>",
        parse_mode="HTML"
    )

@dp.message(AdminState.waiting_for_custom_months)
async def process_custom_months_input(message: types.Message, state: FSMContext):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        return

    text = message.text.strip()
    if not text.isdigit():
        await message.answer("❌ Iltimos, faqat musbat raqam kiriting (Masalan: <code>3</code>):", parse_mode="HTML")
        return

    months = int(text)
    days = months * 30
    data = await state.get_data()
    target_id_str = data.get("custom_target_id") or data.get("target_user_id")

    if not target_id_str:
        await message.answer("❌ Xatolik yuz berdi. Qaytadan urinib ko'ring.")
        await state.clear()
        return

    if str(target_id_str).isdigit():
        target_user_id = int(target_id_str)
        set_user_vip(target_user_id, days=days)
        try:
            await bot.send_message(
                target_user_id,
                f"🎉 <b>ADMINISTRATOR SIZGA {months} OYLIK VIP TAQDIM ETDI!</b> 👑\n\n"
                f"Endi barcha fontlar va imkoniyatlar siz uchun ochiq!",
                parse_mode="HTML"
            )
        except Exception:
            pass
        await message.answer(
            f"✅ <b>User ID {target_user_id} uchun {months} oylik ({days} kun) VIP berildi!</b>",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username)
        )
    else:
        add_vip_entry(str(target_id_str))
        await message.answer(
            f"✅ <b>'{html.escape(str(target_id_str))}' uchun VIP saqlandi!</b>",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username)
        )
    await state.clear()

@dp.callback_query(F.data == "admin_vip_add")
async def admin_vip_add_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return

    await callback.message.edit_text(
        "➕ <b>Bir Umrga TEKIN VIP Qo'shish</b>\n\n"
        "VIP beriladigan foydalanuvchining:\n"
        "• <b>Username</b>-ini (masalan: <code>@username</code>)\n"
        "• <b>Telefon raqam</b>-ini (masalan: <code>+998901234567</code>)\n"
        "• yoki <b>User ID</b>-sini yozib yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(AdminState.waiting_for_vip_add)

@dp.message(AdminState.waiting_for_vip_add)
async def process_vip_add(message: types.Message, state: FSMContext):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        return

    target = message.text.strip()
    if not target:
        await message.answer("❌ Noto'g'ri kiritildi!")
        return

    success = add_vip_entry(target)
    if success:
        await message.answer(
            f"✅ <b>Muvaffaqiyatli Saqlandi!</b>\n\n"
            f"👤 <b>Foydalanuvchi:</b> <code>{html.escape(target)}</code>\n"
            f"👑 <b>Maqom:</b> Bir Umrlik TEKIN VIP ⭐\n\n"
            f"Ushbu niki/raqami bor foydalanuvchi botdan foydalanganda unga avtomatik TEKIN VIP taqdim etiladi!",
            parse_mode="HTML",
            reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username)
        )
    else:
        await message.answer("❌ Xatolik yuz berdi!", reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username))

    await state.clear()

@dp.callback_query(F.data == "admin_vip_remove")
async def admin_vip_remove_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return

    await callback.message.edit_text(
        "➖ <b>VIP Maqomini O'chirish</b>\n\n"
        "VIP-si olib tashlanadigan foydalanuvchining Username, Telefon raqami yoki User ID-sini yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(AdminState.waiting_for_vip_remove)

@dp.message(AdminState.waiting_for_vip_remove)
async def process_vip_remove(message: types.Message, state: FSMContext):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        return

    target = message.text.strip()
    remove_vip_entry(target)
    await message.answer(
        f"✅ <code>{html.escape(target)}</code> foydalanuvchisidan VIP maqomi olib tashlandi.",
        parse_mode="HTML",
        reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username)
    )
    await state.clear()

@dp.callback_query(F.data == "admin_vip_list")
async def admin_vip_list_handler(callback: types.CallbackQuery):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        return

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vip_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_value TEXT UNIQUE,
            added_at TEXT
        )
    """)
    cursor.execute("SELECT target_value FROM vip_entries")
    rows = cursor.fetchall()
    conn.close()

    text = "📋 <b>BIR UMRLIK VIP FOYDALANUVCHILAR RO'YXATI:</b>\n\n"
    text += f"👑 <b>Bosh Admin:</b> <code>@{config.ADMIN_USERNAME}</code>\n"
    for vp in config.VIP_USERNAMES:
        if vp.lower() != config.ADMIN_USERNAME.lower():
            text += f"• <code>@{vp}</code>\n"
    for vp in config.VIP_PHONES:
        text += f"• <code>{vp}</code>\n"

    if rows:
        text += "\n➕ <b>Admin Panelidan Qo'shilganlar:</b>\n"
        for r in rows:
            text += f"• <code>{r[0]}</code>\n"

    await callback.message.edit_text(text, parse_mode="HTML")

@dp.callback_query(F.data == "admin_stats")
async def admin_stats_handler(callback: types.CallbackQuery):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        return

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM users WHERE session_string IS NOT NULL AND is_active = 1")
    active_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM users WHERE is_vip = 1")
    vip_users = cursor.fetchone()[0]
    conn.close()

    text = (
        f"📊 <b>BOTNING ASOSIY STATISTIKASI</b>\n\n"
        f"👥 <b>Jami foydalanuvchilar:</b> {total_users} ta\n"
        f"⚡️ <b>Faol ishlayotgan avto-soatlar:</b> {active_users} ta\n"
        f"👑 <b>VIP maqomdagi foydalanuvchilar:</b> {vip_users} ta\n"
    )
    await callback.message.edit_text(text, parse_mode="HTML")

@dp.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(user_id=callback.from_user.id, username=callback.from_user.username):
        return

    await callback.message.edit_text(
        "📢 <b>Ommaviy Reklama / Xabar Yuborish</b>\n\n"
        "Barcha foydalanuvchilarga yubormoqchi bo'lgan xabaringizni (matn, rasm yoki video) shu yerga yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(AdminState.waiting_for_broadcast)

@dp.message(AdminState.waiting_for_broadcast)
async def process_broadcast(message: types.Message, state: FSMContext):
    if not is_admin(user_id=message.from_user.id, username=message.from_user.username):
        return

    await message.answer("🔄 Xabar barcha foydalanuvchilarga tarqatilmoqda...")
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()
    conn.close()

    count = 0
    fail = 0
    for u in users:
        try:
            await message.copy_to(chat_id=u[0])
            count += 1
            await asyncio.sleep(0.05)
        except Exception:
            fail += 1

    await message.answer(
        f"✅ <b>Reklama muvaffaqiyatli tarqatildi!</b>\n\n"
        f"📤 <b>Yuborildi:</b> {count} ta foydalanuvchiga\n"
        f"❌ <b>Yetib bormadi (bloklagan):</b> {fail} ta",
        parse_mode="HTML",
        reply_markup=get_main_reply_keyboard(user_id=message.from_user.id, username=message.from_user.username)
    )
    await state.clear()

async def start_web_server():
    from aiohttp import web
    async def handle_ping(request):
        return web.Response(text="Bot runs 24/7 OK!")
    try:
        port = int(os.getenv("PORT", 8080))
        app = web.Application()
        app.router.add_get('/', handle_ping)
        app.router.add_get('/health', handle_ping)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', port)
        await site.start()
        logging.info(f"🌐 Server Health-Check web xizmati {port}-portda ishga tushdi...")
    except Exception as e:
        logging.warning(f"Web server start warning: {e}")

async def main():
    init_db()
    # Auto-clock runner engine-ni orqa fonda ishga tushirish
    clock_engine = ClockEngine()
    asyncio.create_task(clock_engine.run())
    asyncio.create_task(start_web_server())

    logging.info("🤖 Boshqaruv boti (Aiogram) va Runner birga ishga tushdi...")
    await bot.delete_webhook(drop_pending_updates=True)
    
    while True:
        try:
            await dp.start_polling(bot, handle_signals=False)
        except Exception as e:
            logging.error(f"Polling-da uzilish yuz berdi: {e}. 2 soniyadan keyin qayta ulanadi...")
            await asyncio.sleep(2)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot to'xtatildi.")