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
    "bold": {
        "0": "𝟎", "1": "𝟏", "2": "𝟐", "3": "𝟑", "4": "𝟒",
        "5": "𝟓", "6": "𝟔", "7": "𝟕", "8": "𝟖", "9": "𝟗", ":": ":"
    },
    "sans_bold": {
        "0": "𝟬", "1": "𝟭", "2": "𝟮", "3": "𝟯", "4": "𝟰",
        "5": "𝟱", "6": "𝟲", "7": "𝟳", "8": "𝟴", "9": "𝟵", ":": ":"
    },
    "italic_bold": {
        "0": "𝟢", "1": "𝟣", "2": "𝟤", "3": "𝟥", "4": "𝟦",
        "5": "𝟧", "6": "𝟨", "7": "𝟩", "8": "𝟪", "9": "𝟫", ":": ":"
    },
    "gothic": {
        "0": "𝟶", "1": "𝟷", "2": "𝟸", "3": "𝟹", "4": "𝟺",
        "5": "𝟻", "6": "𝟼", "7": "𝟽", "8": "𝟾", "9": "𝟿", ":": ":"
    },
    "monospace": {
        "0": "０", "1": "１", "2": "２", "3": "３", "4": "４",
        "5": "５", "6": "６", "7": "７", "8": "８", "9": "９", ":": "："
    },
    "double_struck": {
        "0": "𝟘", "1": "𝟙", "2": "𝟚", "3": "𝟛", "4": "𝟜",
        "5": "𝟝", "6": "𝟞", "7": "𝟟", "8": "𝟠", "9": "𝟡", ":": ":"
    },
    "subscript": {
        "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄",
        "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉", ":": ":"
    },
    "superscript": {
        "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴",
        "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹", ":": ":"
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
    "dot_matrix": {
        "0": "0⃣", "1": "1⃣", "2": "2⃣", "3": "3⃣", "4": "4⃣",
        "5": "5⃣", "6": "6⃣", "7": "7⃣", "8": "8⃣", "9": "9⃣", ":": ":"
    },
    "full_stop": {
        "0": "🄀", "1": "⒈", "2": "⒉", "3": "⒊", "4": "⒋",
        "5": "⒌", "6": "⒍", "7": "⒎", "8": "⒏", "9": "⒐", ":": ":"
    },
    "brackets": {
        "0": "𝟎", "1": "𝟏", "2": "𝟐", "3": "𝟑", "4": "𝟒",
        "5": "𝟓", "6": "𝟔", "7": "𝟕", "8": "𝟖", "9": "𝟗", ":": ":",
        "_prefix": "『", "_suffix": "』"
    },
    "framed": {
        "0": "𝟬", "1": "𝟭", "2": "𝟮", "3": "𝟯", "4": "𝟰",
        "5": "𝟱", "6": "𝟲", "7": "𝟳", "8": "𝟴", "9": "𝟵", ":": ":",
        "_prefix": "【", "_suffix": "】"
    },
    "sparkle": {
        "0": "𝟎", "1": "𝟏", "2": "𝟐", "3": "𝟑", "4": "𝟒",
        "5": "𝟓", "6": "𝟔", "7": "𝟕", "8": "𝟖", "9": "𝟗", ":": ":",
        "_prefix": "✦ ", "_suffix": " ✦"
    },
    "stars": {
        "0": "𝟬", "1": "𝟭", "2": "𝟮", "3": "𝟯", "4": "𝟰",
        "5": "𝟱", "6": "𝟲", "7": "𝟳", "8": "𝟴", "9": "𝟵", ":": ":",
        "_prefix": "★ ", "_suffix": " ★"
    },
    "wings": {
        "0": "𝟘", "1": "𝟙", "2": "𝟚", "3": "𝟛", "4": "𝟜",
        "5": "𝟝", "6": "𝟞", "7": "𝟟", "8": "𝟠", "9": "𝟡", ":": ":",
        "_prefix": "꧁", "_suffix": "꧂"
    },
    "clock_badge": {
        "0": "𝟎", "1": "𝟏", "2": "𝟐", "3": "𝟑", "4": "𝟒",
        "5": "𝟓", "6": "𝟔", "7": "𝟕", "8": "𝟖", "9": "𝟗", ":": ":",
        "_prefix": "🕒 ", "_suffix": ""
    }
}

FONT_NAMES = {
    "standard": "1️⃣ Oddiy (12:45)",
    "bold": "2️⃣ Qalin (𝟏𝟐:𝟒𝟓)",
    "sans_bold": "3️⃣ Sans Qalin (𝟭𝟮:𝟰𝟱)",
    "italic_bold": "4️⃣ Sans Oddiy (𝟣𝟤:𝟦𝟧)",
    "gothic": "5️⃣ Futuristik (𝟷𝟸:𝟺𝟻)",
    "monospace": "6️⃣ Keng (１２：４５)",
    "double_struck": "7️⃣ Matematik (𝟙𝟚:𝟜𝟝)",
    "subscript": "8️⃣ Pastki (₁₂:₄₅)",
    "superscript": "9️⃣ Yuqori (¹²:⁴⁵)",
    "circled": "🔟 Doira (①②:④⑤)",
    "circled_black": "1️⃣1️⃣ Qora Doira (❶❷:❹❺)",
    "squared": "1️⃣2️⃣ Sans Doira (🄌➊:➍➎)",
    "dot_matrix": "1️⃣3️⃣ Neon (1⃣2⃣:4⃣5⃣)",
    "full_stop": "1️⃣4️⃣ Nuqtali (⒈⒉:⒋⒌)",
    "brackets": "1️⃣5️⃣ Qavsli (『𝟏𝟐:𝟒𝟓』)",
    "framed": "1️⃣6️⃣ Ramkali (【𝟭𝟮:𝟰𝟱】)",
    "sparkle": "1️⃣7️⃣ Yulduzcha (✦ 𝟏𝟐:𝟒𝟓 ✦)",
    "stars": "1️⃣8️⃣ Yulduzli (★ 𝟭𝟮:𝟰𝟱 ★)",
    "wings": "1️⃣9️⃣ Qanotli (꧁𝟙𝟚:𝟜𝟝꧂)",
    "clock_badge": "2️⃣0️⃣ Soatli (🕒 𝟏𝟐:𝟒𝟓)"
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

# Qo'lda to'lov tizimi (Manual Payment)
# To'lov cheklari admin panel/chat orqali tasdiqlanadi.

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

def format_time(time_str: str, font_key: str = "standard") -> str:
    font_map = FONTS.get(font_key, FONTS.get("standard", {}))
    prefix = font_map.get("_prefix", "")
    suffix = font_map.get("_suffix", "")
    body = "".join(font_map.get(char, char) for char in time_str)
    return f"{prefix}{body}{suffix}"

_ASCII_ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
_ASCII_ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

NICK_FONTS = {
    "Bold Math": (
        _ASCII_ALNUM,
        "𝐀𝐁𝐂𝐃𝐄𝐅𝐆𝐇𝐈𝐉𝐊𝐋𝐌𝐍𝐎𝐏𝐐𝐑𝐒𝐓𝐔𝐕𝐖𝐗𝐘𝐙𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗"
    ),
    "Sans Bold": (
        _ASCII_ALNUM,
        "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵"
    ),
    "Bold Italic": (
        _ASCII_ALPHA,
        "𝑨𝑩𝑪𝑫𝑬𝑭𝑮𝑯𝑰𝑱𝑲𝑳𝑴𝑵𝑶𝑷𝑸𝑹𝑺𝑻𝑼𝑽𝑾𝑿𝒀𝒁𝒂𝒃𝒄𝒅𝒆𝒇𝒈𝒉𝒊𝒋𝒌𝒍𝒎𝒏𝒐𝒑𝒒𝒓𝒔𝒕𝒖𝒗𝒘𝒙𝒚𝒛"
    ),
    "Sans Bold Italic": (
        _ASCII_ALPHA,
        "𝘼𝘽𝘾𝘿𝙀𝙁𝙂𝙃𝙄𝙅𝙆𝙇𝙈𝙉𝙊𝙋𝙌𝙍𝙎𝙏𝙐𝙑𝙒𝙓𝙔𝙕𝙖𝙗𝙘𝙙𝙚𝙛𝙜𝙝𝙞𝙟𝙠𝙡𝙢𝙣𝙤𝙥𝙦𝙧𝙨𝙩𝙪𝙫𝙬𝙭𝙮𝙯"
    ),
    "Script Bold": (
        _ASCII_ALPHA,
        "𝓐𝓑𝓒𝓓𝓔𝓕𝓖𝓗𝓘𝓙𝓚𝓛𝓜𝓝𝓞𝓟𝓠𝓡𝓢𝓣𝓤𝓥𝓦𝓧𝓨𝓩𝓪𝓫𝓬𝓭𝓮𝓯𝓰𝓱𝓲𝓳𝓴𝓵𝓶𝓷𝓸𝓹𝓺𝓻𝓼𝓽𝓾𝓿𝔀𝔁𝔂𝔃"
    ),
    "Gothic Bold": (
        _ASCII_ALPHA,
        "𝕬𝕭𝕮𝕯𝕰𝕱𝕲𝕳𝕴𝕵𝕶𝕷𝕸𝕹𝕺𝕻𝕼𝕽𝕾𝕿𝖀𝖁𝖂𝖃𝖄𝖅𝖆𝖇𝖈𝖉𝖊𝖋𝖌𝖍𝖎𝖏𝖐𝖑𝖒𝖓𝖔𝖕𝖖𝖗𝖘𝖙𝖚𝖛𝖜𝖝𝖞𝖟"
    ),
    "Monospace": (
        _ASCII_ALNUM,
        "𝙰𝙱𝙲𝙳𝙴𝙵𝙶𝙷𝙸𝙹𝙺𝙻𝙼𝙽𝙾𝙿𝚀𝚁𝚂𝚃𝚄𝚅𝚆𝚇𝚈𝚉𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿"
    ),
    "Double Struck": (
        _ASCII_ALNUM,
        "𝔸𝔹ℂ𝔻𝔼𝔽𝔾ℍ𝕀𝕁𝕂𝕃𝕄ℕ𝕆ℙℚℝ𝕊𝕋𝕌𝕍𝕎𝕏𝕐ℤ𝕒𝕓𝕔𝕕𝕖𝕗𝕘𝕙𝕚𝕛𝕜𝕝𝕞𝕟𝕠𝕡𝕢𝕣𝕤𝕥𝕦𝕧𝕨𝕩𝕪𝕫𝟘𝟙𝟚𝟛𝟜𝟝𝟞𝟟𝟠𝟡"
    ),
    "Small Caps": (
        "abcdefghijklmnopqrstuvwxyz",
        "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"
    ),
    "Fullwidth": (
        _ASCII_ALNUM,
        "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ０１２３４５６７８９"
    ),
    "Circled": (
        _ASCII_ALNUM,
        "ⒶⒷⒸⒹⒺⒻⒼⒽⒾⒿⓀⓁⓂⓃⓄⓅⓆⓇⓈⓉⓊⓋⓌⓍⓎⓏⓐⓑⓒⓓⓔⓕⓖⓗⓘⓙⓚⓛⓜⓝⓞⓟⓠⓡⓢⓣⓤⓥⓦⓧⓨⓩ⓪①②③④⑤⑥⑦⑧⑨"
    ),
    "Negative Circled": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "🅐🅑🅒🅓🅔🅕🅖🅗🅘🅙🅚🅛🅜🅝🅞🅟🅠🅡🅢🅣🅤🅥🅦🅧🅨🅩"
    ),
    "Squared": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "🄰🄱🄲🄳🄴🄵🄶🄷🄸🄹🄺🄻🄼🄽🄾🄿🅀🅁🅂🅃🅄🅅🅆🅇🅈🅉"
    ),
    "Negative Squared": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "🅰🅱🅲🅳🅴🅵🅶🅷🅸🅹🅺🅻🅼🅽🅾🅿🆀🆁🆂🆃🆄🆅🆆🆇🆈🆉"
    ),
}

NICK_DECORATIONS = [
    ("Qanotli", "꧁", "꧂", "Bold Math"),
    ("Yulduzli", "★彡 ", " 彡★", "Sans Bold"),
    ("Qavsli", "『 ", " 』", "Script Bold"),
    ("Ramkali", "【 ", " 】", "Gothic Bold"),
    ("Tojli", "👑 ", " 👑", "Bold Italic"),
    ("Almazli", "❖ ", " ❖", "Small Caps"),
    ("Chaqmoqli", "⚡ ", " ⚡", "Sans Bold Italic"),
    ("Gulli", "✿ ", " ✿", "Double Struck"),
]

def _apply_nick_font(text: str, font_title: str) -> str:
    src, dest = NICK_FONTS[font_title]
    target_text = text.upper() if src == "ABCDEFGHIJKLMNOPQRSTUVWXYZ" else text
    if src == "abcdefghijklmnopqrstuvwxyz":
        target_text = text.lower()
    return target_text.translate(str.maketrans(src, dest))

def generate_styled_nicks(name_str: str) -> list:
    results = []
    for font_title in NICK_FONTS:
        results.append((font_title, _apply_nick_font(name_str, font_title)))
    for deco_title, prefix, suffix, base_font in NICK_DECORATIONS:
        styled_core = _apply_nick_font(name_str, base_font)
        results.append((deco_title, f"{prefix}{styled_core}{suffix}"))
    return results