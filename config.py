# config.py
import os
from dotenv import load_dotenv

# .env faylidan maxfiy kalitlarni o'qish
load_dotenv()

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")


DEFAULT_BIO = "🤖 @soat_ornatuv_bot | Avto-soat"

FONTS = {
    "standard": {
        "0": "0", "1": "1", "2": "2", "3": "3", "4": "4",
        "5": "5", "6": "6", "7": "7", "8": "8", "9": "9", ":": ":"
    },
    "subscript": {
        "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄",
        "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉", ":": ":"
    },
    "superscript": {
        "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴",
        "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹", ":": ":"
    },
    "bold": {
        "0": "𝟎", "1": "𝟏", "2": "𝟐", "3": "𝟑", "4": "𝟒",
        "5": "𝟓", "6": "𝟔", "7": "𝟕", "8": "𝟖", "9": "𝟗", ":": ":"
    },
    "circled": {
        "0": "⓪", "1": "①", "2": "②", "3": "③", "4": "④",
        "5": "⑤", "6": "⑥", "7": "⑦", "8": "⑧", "9": "⑨", ":": ":"
    },
    "circled_black": {
        "0": "⓿", "1": "❶", "2": "❷", "3": "❸", "4": "❹",
        "5": "❺", "6": "❻", "7": "❼", "8": "❽", "9": "❾", ":": ":"
    },
    "squared": {
        "0": "🄌", "1": "➊", "2": "➋", "3": "➌", "4": "➍",
        "5": "➎", "6": "➏", "7": "➐", "8": "➑", "9": "➒", ":": ":"
    },
    "monospace": {
        "0": "０", "1": "１", "2": "２", "3": "３", "4": "４",
        "5": "５", "6": "６", "7": "７", "8": "８", "9": "９", ":": "："
    },
    "double_struck": {
        "0": "𝟘", "1": "𝟙", "2": "𝟚", "3": "𝟛", "4": "𝟜",
        "5": "𝟝", "6": "𝟞", "7": "𝟟", "8": "𝟠", "9": "𝟡", ":": ":"
    },
    "gothic": {
        "0": "𝟶", "1": "𝟷", "2": "𝟸", "3": "𝟹", "4": "𝟺",
        "5": "𝟻", "6": "𝟼", "7": "𝟽", "8": "𝟾", "9": "𝟿", ":": ":"
    },
    "italic_bold": {
        "0": "𝟢", "1": "𝟣", "2": "𝟤", "3": "𝟥", "4": "𝟦",
        "5": "𝟧", "6": "𝟨", "7": "𝟩", "8": "𝟪", "9": "𝟫", ":": ":"
    },
    "dot_matrix": {
        "0": "0⃣", "1": "1⃣", "2": "2⃣", "3": "3⃣", "4": "4⃣",
        "5": "5⃣", "6": "6⃣", "7": "7⃣", "8": "8⃣", "9": "9⃣", ":": ":"
    }
}

FONT_NAMES = {
    "standard": "1️⃣ Oddiy (12:45)",
    "subscript": "2️⃣ Pastki (₁₂:₄₅)",
    "superscript": "3️⃣ Yuqori (¹²:⁴⁵)",
    "bold": "4️⃣ Qalin (𝟏𝟐:𝟒𝟓)",
    "circled": "5️⃣ Doira (①②:④⑤)",
    "circled_black": "6️⃣ Qora Doira (❶❷:❹❺)",
    "squared": "7️⃣ Kvadrat (🄌➊:➍➎)",
    "monospace": "8️⃣ Monospace (１２：４５)",
    "double_struck": "9️⃣ Matematik (𝟙𝟚:𝟜𝟝)",
    "gothic": "🔟 Futuristik (𝟷𝟸:𝟺𝟻)",
    "italic_bold": "1️⃣1️⃣ Qalin Kursiv (𝟣𝟤:𝟦𝟧)",
    "dot_matrix": "1️⃣2️⃣ Neon (1⃣2⃣:4⃣5⃣)"
}

TARIFFS = {
    "standard": {"name": "Standard ⏰", "price": 1000, "days": 30},
    "plus": {"name": "Plus ✨", "price": 3000, "days": 30},
    "premium": {"name": "Premium VIP ⭐", "price": 7000, "days": 30},
    "lifetime": {"name": "Premium VIP (Butun umrga) 👑", "price": 15000, "days": 5475}
}

ADMIN_USERNAME = "dasturchi_8"
PAYMENT_CARD = "5440810311492044"  # Click va Payme to'lovi uchun karta raqami (bo'shliqsiz, nusxalash oson bo'lishi uchun)
PAYMENT_CARD_DISPLAY = "5440 8103 1149 2044"
PAYMENT_HOLDER = "Muslima Qurbonova"   # Karta egasining ismi
CLICK_PAY_LINK = "https://my.click.uz/transfer/5440810311492044"  # Click ilovasida to'lash havolasi

# Telegram BotFather -> /mybots -> Payments -> Click / Payme provider token:
# Masalan: "388365944:LIVE:5440810311492044" yoki "373702696:LIVE:..."
PAYMENT_PROVIDER_TOKEN = ""

VIP_USERNAMES = ["dasturchi_8"]
VIP_PHONES = []

def is_vip_account(username: str = None, phone: str = None) -> bool:
    if username:
        clean_username = username.lstrip("@").lower()
        if clean_username in [u.lower() for u in VIP_USERNAMES]:
            return True
    if phone:
        clean_phone = "".join(filter(str.isdigit, str(phone)))
        for vp in VIP_PHONES:
            clean_vp = "".join(filter(str.isdigit, vp))
            if clean_phone.endswith(clean_vp) or clean_vp.endswith(clean_phone):
                return True
    return False

def format_time(time_str: str, font_key: str = "bold") -> str:
    font_map = FONTS.get(font_key, FONTS.get("bold", {}))
    return "".join(font_map.get(char, char) for char in time_str)

NICK_FONTS = {
    "Bold Math": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
        "𝐀𝐁𝐂𝐃𝐄𝐅𝐆𝐇𝐈𝐉𝐊𝐋𝐌𝐍𝐎𝐏𝐐𝐑𝐒𝐓𝐔𝐕𝐖𝐗𝐘𝐙𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗"
    ),
    "Sans Bold": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
        "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵"
    ),
    "Monospace": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
        "𝙰𝙱𝙲𝙳𝙴𝙵𝙶𝙷𝙸𝙹𝙺𝙻𝙼𝙽𝙾𝙿𝙌𝚁𝚂𝚃𝚄𝚅𝚆𝚇𝚈𝚀𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿"
    ),
    "Double Struck": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
        "𝔸𝔹ℂ𝔻𝔼𝔽𝔾ℍ𝕀𝕁𝕂𝕃𝕄ℕ𝕆ℙℚℝ𝕊𝕋𝕌𝕍𝕎𝕏𝕐ℤ𝕒𝕓𝕔𝕕𝕖𝕗𝕘𝕙𝕚𝕛𝕜𝕝𝕞𝕟𝕠𝕡𝕢𝕣𝕤𝕥𝕦𝕧𝕨𝕩𝕪𝕫𝟘𝟙𝟚𝟛𝟜𝟝𝟞𝟟𝟠𝟡"
    ),
    "Gothic": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
        "𝕬𝕭𝕮𝕯𝕰𝕱𝕲𝕳𝕴𝕵𝕶𝕷𝕸𝕹𝕺𝕻𝕼𝕽𝕾𝕿𝖀𝖁𝖂𝖃𝖄𝖅𝖆𝖇𝖈𝖉𝖊𝖋𝖌𝖍𝖎𝖏𝖐𝖑𝖒𝖓𝖔𝖕𝖖𝖗𝖘𝖙𝖚𝖛𝖜𝖝𝖞𝖟0123456789"
    ),
    "Circled": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
        "ⒶⒷⒸⒹⒺⒻⒼⒽⒾⒿⓀⓁⓂⓃⓄⓅⓆⓇⓈⓉⓊⓋⓌⓍⓎⓏⓐⓑⓒⓓⓔ╖ⓖⓗⓘⓙⓚⓛⓜⓝⓞⓟⓠⓡⓢⓣⓤⓥⓦⓧⓨⓩ⓪①②③④⑤⑥⑦⑧⑨"
    )
}

def generate_styled_nicks(name_str: str) -> list:
    results = []
    for font_title, (src, dest) in NICK_FONTS.items():
        trans_table = str.maketrans(src, dest)
        styled_text = name_str.translate(trans_table)
        results.append((font_title, styled_text))
    return results