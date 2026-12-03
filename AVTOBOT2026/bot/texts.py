"""
Barcha matnlar — o'zbek tilida.

Bu fayl orqali botdagi har bir xabar matnini bir joydan boshqarish mumkin.
"""

from __future__ import annotations

from config.config import (
    ADMIN_CONTACT_PHONE,
    DEFAULT_DURATION_DAYS,
    DEFAULT_INTERVAL_MIN,
    MAX_ALBUM_FILES,
    MAX_INTERVAL_MIN,
    MIN_INTERVAL_MIN,
    PLAN_DEFS,
    REFERRAL_BONUS_DAYS,
)
from core.utils import format_expires, group_label

# ─────────────────────────────────────────────────────────────────────────
# UMUMIY
# ─────────────────────────────────────────────────────────────────────────
WELCOME_SHORT = (
    "🤖 AVTOBOT\n\n"
    "Telegram guruhlarningizga reklama postlarini avtomatik joylashtiruvchi bot.\n\n"
    "📌 Boshlash (🔑 Login yoki /start):\n"
    "1. Ism va familiyangizni bitta xabarda kiriting\n"
    "2. Telefon raqamingizni kiriting — Telegram kodi darhol so'raladi\n"
    "3. Kodni faqat botdagi RAQAMLI TUGMALAR orqali kiriting (matn qabul "
    "qilinmaydi); kerak bo'lsa 📷 QR Login yoki 2FA ishlatiladi\n"
    "4. Login tugagach so'rov admin tasdig'iga tushadi\n"
    "5. Admin tasdiqlagach sessiya avtomatik faollashadi — kodni qayta "
    "kiritish shart emas\n\n"
    "👥 Jamoa — bir nechta foydalanuvchining bitta guruhi. Jamoa "
    "administratori sizga tarif (muddat) beradi va tasdiqlaydi. Agar sizga "
    "taklif havolasi yuborilgan bo'lsa — avtomatik o'sha jamoaga birikasiz, "
    "alohida tanlash shart emas.\n\n"
    f"📱 Yordam: {ADMIN_CONTACT_PHONE}"
)

ADMIN_CONTACT_LINE = f"📱 Admin: {ADMIN_CONTACT_PHONE}"


# ─────────────────────────────────────────────────────────────────────────
# BLOK
# ─────────────────────────────────────────────────────────────────────────
BLOCKED = f"🚫 Bot to'xtatildi.\n\nAdmin bilan bog'laning: {ADMIN_CONTACT_PHONE}"


# ─────────────────────────────────────────────────────────────────────────
# LOGIN — ISM VA FAMILIYA
# ─────────────────────────────────────────────────────────────────────────
ASK_FULL_NAME = (
    "📋 RO'YXATDAN O'TISH (1/2)\n\n"
    "👤 Ism va familiyangizni bitta xabarda kiriting:\n\n"
    "Masalan: Akmal Karimov\n\n"
    "➡️ Keyingi qadam: telefon raqami va Telegram tasdiq kodi."
)

FULL_NAME_INVALID = (
    "❌ Ism va familiyani to'liq, faqat harflar bilan kiriting.\n\n"
    "Masalan: Akmal Karimov"
)

FULL_NAME_ACCEPTED = (
    "✅ {full_name}\n\n"
    "📋 RO'YXATDAN O'TISH (2/2)\n\n"
    "📱 Telegram telefon raqamingizni yuboring:\n\n"
    "Format: +998XXXXXXXXX"
)

# Telefon qabul qilingach kod darhol so'raladi; admin tasdig'i keyin keladi.
REGISTRATION_CODE_REQUEST = (
    "✅ {phone} qabul qilindi.\n\n"
    "🔑 Endi Telegram tasdiq kodi darhol so'raladi. Kodni botdagi "
    "RAQAMLI TUGMALAR orqali kiriting — matn ko'rinishidagi kod qabul "
    "qilinmaydi.\n\n"
    "⏳ Login tugagach so'rovingiz admin tasdig'iga tushadi. Tasdiqdan keyin "
    "kodni QAYTA kiritish shart emas."
)


# ─────────────────────────────────────────────────────────────────────────
# LOGIN — TELEFON
# ─────────────────────────────────────────────────────────────────────────
PHONE_INVALID = (
    "❌ Telefon raqam noto'g'ri.\n\n"
    "Format: +998XXXXXXXXX\n"
    "Faqat raqamlar, + belgisi bilan boshlanadi."
)

PHONE_ACCEPTED = (
    "📱 {phone} raqami uchun kod so'ralmoqda...\n\n"
    "ℹ️ Telethon login kodi odatda SMSga emas, Telegram ilovasidagi "
    'rasmiy "Telegram" (777000) chatiga keladi.'
)

PHONE_ALREADY_USED = (
    "❌ Bu telefon boshqa AVTOBOT foydalanuvchisiga biriktirilgan.\n\n"
    f"Xato bo'lsa admin bilan bog'laning: {ADMIN_CONTACT_PHONE}"
)


# ─────────────────────────────────────────────────────────────────────────
# LOGIN — TELEGRAM TASDIQ KODI
# ─────────────────────────────────────────────────────────────────────────
def numpad_text(buffer: str, hint: str = "", code_length: int = 5) -> str:
    """Telegram tasdiq kodini kiritish oynasi matni."""
    total = max(5, code_length, len(buffer))
    display = " ".join("●" if i < len(buffer) else "▪" for i in range(total))
    text = (
        "🔑 TASDIQ KODI\n\n"
        "📩 Telegramdan kelgan kodni quyidagi tugmalar orqali kiriting.\n\n"
        f"🔢 Kod:  {display}\n"
    )
    if hint:
        text += f"\n{hint}\n"
    text += (
        "\n💡 Kodni matn sifatida YOZMANG — Telegram xavfsizlik "
        "tizimi bunday kodni bekor qiladi. Faqat tugmalar orqali kiriting."
    )
    return text


def code_hint_sent(destination: str) -> str:
    """Telegram qaytargan haqiqiy yetkazish usulini ko'rsatadi."""
    return (
        "✅ Telegram kod so'rovini qabul qildi.\n"
        f"📍 Yetkazish usuli: {destination}\n\n"
        "Kod 1 daqiqada kelmasa, pastdagi 📷 QR Login tugmasini bosing."
    )


CODE_HINT_WRONG = "❌ Noto'g'ri kod ({count}/{max}). Qaytadan kiriting:"

CODE_HINT_RESENT = (
    "⏰ Yangi kod yuborildi!\nTelegram ilovasidan ENG SO'NGGI kodni oling."
)

CODE_TOO_SHORT = "Kamida 5 ta raqam kiriting!"

CODE_TOO_LONG = "Maksimal 6 ta raqam!"

CODE_MAX_WRONG = (
    "❌ {count} marta noto'g'ri kod kiritildi.\n\n"
    "Qaytadan 🔑 Login bosing.\n\n"
    f"📱 Yordam: {ADMIN_CONTACT_PHONE}"
)

CODE_EXPIRED = "⏰ Kod muddati tugadi.\n\nYangi kod so'ralmoqda..."

CODE_NOT_MATN = (
    "⚠️ Iltimos, kodni MATN sifatida yozmang!\n\n"
    "Telegram xavfsizlik tizimi matnli kodni darhol bekor qiladi.\n"
    "Faqat pastdagi RAQAMLI TUGMALAR orqali kiriting."
)

CODE_CANCELLED = "❌ Login bekor qilindi."

CODE_TIMEOUT = "⏰ Login vaqti tugadi.\n\nQaytadan 🔑 Login bosing."


# ─────────────────────────────────────────────────────────────────────────
# SMS QAYTA SO'RASH LIMITI
# ─────────────────────────────────────────────────────────────────────────
SMS_LIMIT_REACHED = (
    "⚠️ Tasdiq kodini {attempts} marta so'radingiz.\n\n"
    "Iltimos, {minutes} daqiqa kuting va qaytadan urinib ko'ring.\n\n"
    f"📱 Yordam: {ADMIN_CONTACT_PHONE}"
)


# ─────────────────────────────────────────────────────────────────────────
# LOGIN — QR (AWS/VPS UCHUN FALLBACK)
# ─────────────────────────────────────────────────────────────────────────
QR_PREPARING = "⏳ Xavfsiz QR Login tayyorlanmoqda..."

QR_CAPTION = (
    "📷 TELEGRAM QR LOGIN\n\n"
    "1. Pastdagi «Telegramda tasdiqlash» tugmasini bosing; yoki\n"
    "2. QR rasmni boshqa ekranda ochib, Telegram → Settings → Devices → "
    "Link Desktop Device orqali skaner qiling.\n\n"
    "⚠️ Tasdiqlasangiz, AVTOBOT guruhlarga sizning akkauntingiz nomidan "
    "post yuborishi uchun Telegram sessiyasi yaratiladi.\n\n"
    "⏱ QR qisqa vaqt amal qiladi."
)

QR_WAITING = (
    "📷 QR tasdiqlanishi kutilmoqda.\n\n"
    "Rasmdagi tugmani bosing yoki QR kodni Telegram Devices bo'limidan "
    "skaner qiling."
)

QR_EXPIRED = (
    "⏰ QR kod muddati tugadi.\n\nQaytadan 🔑 Login bosing va yangi QR yarating."
)

QR_WRONG_ACCOUNT = (
    "❌ Boshqa Telegram akkaunti tasdiqlandi.\n\n"
    "Bot bilan gaplashayotgan aynan shu akkaunt orqali QR Login qiling."
)

QR_ERROR = (
    "❌ QR Login yakunlanmadi.\n\n"
    "Qaytadan 🔑 Login bosing yoki birozdan keyin urinib ko'ring."
)

API_CREDENTIALS_INVALID = (
    "❌ API_ID yoki API_HASH noto'g'ri.\n\n"
    "Bu qiymatlar BotFather'dan emas, https://my.telegram.org → "
    "API development tools bo'limidan olinishi kerak."
)

CODE_UNAVAILABLE = (
    "❌ Telegram hozir tasdiq kodini bera olmadi.\n\n"
    "Ko'p urinish bo'lgan bo'lsa bir necha soat kuting. AWS/VPS IP manzili "
    "cheklangan bo'lsa, QR Login usulidan foydalaning."
)


# ─────────────────────────────────────────────────────────────────────────
# LOGIN — 2FA PAROL
# ─────────────────────────────────────────────────────────────────────────
ASK_PASSWORD = (
    "🔐 Hisobingizda 2FA (ikki bosqichli himoya) yoqilgan.\n\n"
    "Iltimos, 2FA parolingizni MATN ko'rinishida yuboring.\n\n"
    "✅ Parol DISK-ga saqlanmaydi."
)

PASSWORD_WRONG = "❌ Noto'g'ri parol. Qaytadan kiriting:"


# ─────────────────────────────────────────────────────────────────────────
# LOGIN YAKUNLANGANDA
# ─────────────────────────────────────────────────────────────────────────
REGISTRATION_PENDING = (
    "✅ Ro'yxatdan o'tish so'rovingiz qabul qilindi!\n\n"
    "⏳ Login yakunlandi va sessiya xavfsiz saqlandi. Endi admin tasdig'i "
    "kutilmoqda — kodni qayta kiritish shart emas.\n\n"
    f"📞 Tezroq tasdiqlanish uchun: {ADMIN_CONTACT_PHONE}"
)

LOGIN_SUCCESS_PENDING = (
    "✅ Login muvaffaqiyatli!\n\n"
    "🔐 Sessiya xavfsiz (shifrlangan) holatda saqlandi.\n"
    "⏳ Endi so'rovingiz admin tasdiqini kutmoqda.\n\n"
    "ℹ️ Admin tasdiqlagach sessiya avtomatik faollashadi — qayta Login "
    "bosish yoki kod kiritish shart emas.\n\n"
    f"📞 Tezroq tasdiqlanish uchun: {ADMIN_CONTACT_PHONE}"
)

# Jamoa a'zosi: tasdiqlash jamoa adminida — uning telefonini ko'rsatamiz.
LOGIN_SUCCESS_PENDING_TEAM = (
    "✅ Login muvaffaqiyatli!\n\n"
    "🔐 Sessiya xavfsiz (shifrlangan) holatda saqlandi.\n"
    "⏳ Endi jamoa adminingiz sizni tasdiqlashni kutilmoqda.\n\n"
    "ℹ️ Admin tasdiqlagach sessiya avtomatik faollashadi — qayta Login "
    "bosish yoki kod kiritish shart emas.\n\n"
    "📞 Tezroq tasdiqlanish uchun jamoa adminingiz: {contact}"
)

# Jamoa asosi (jamoa admini) — u allaqachon tasdiqlangan, super admin
# raqamiga murojaat qilishga hojat yo'q.
TEAM_ADMIN_READY = (
    "👑 Siz jamoa admini bo'ldingiz!\n\n"
    "📋 Jamoangiz: {name}\n"
    "✅ Siz allaqachon tasdiqdansiz — qo'shimcha kutilish shart emas.\n\n"
    "🔗 Jamoa havolasi: {link}\n\n"
    "Endi «👥 Jamoam» orqali do'stlarni qo'shing va ularni tasdiqlang."
)

# Admin tasdiqlagan sessiya boshqa akkauntga tegishli chiqsa.
PENDING_SESSION_MISMATCH = (
    "⚠️ Xavfsizlik tekshiruvi: so'ralgan sessiya boshqa Telegram akkauntiga "
    "tegishli bo'lgani uchun u bekor qilindi.\n\n"
    "🔑 Iltimos, qaytadan Login qiling va kodni botdagi raqamli tugmalar "
    "orqali kiriting.\n\n"
    f"📱 Yordam: {ADMIN_CONTACT_PHONE}"
)

LOGIN_SUCCESS_APPROVED = (
    "✅ Tizimga muvaffaqiyatli kirdingiz!\n\n"
    "Endi guruh va post qo'shib, ▶️ Start bosishingiz mumkin."
)

LOGIN_ALREADY_PENDING = (
    f"⏳ So'rovingiz admin tasdiqini kutmoqda.\n\n📱 Admin: {ADMIN_CONTACT_PHONE}"
)

LOGIN_NOT_APPROVED = (
    "⛔ Siz hali tasdiqlanmagansiz.\n\n"
    f"📱 Admin bilan bog'laning: {ADMIN_CONTACT_PHONE}"
)


# ─────────────────────────────────────────────────────────────────────────
# ADMINGA XABAR (yangi user)
# ─────────────────────────────────────────────────────────────────────────
def new_user_notification(name: str, phone: str, username: str, uid: int) -> str:
    """Adminga yangi foydalanuvchi haqida xabar.

    Login allaqachon tugagan: sessiya ``pending_session`` sifatida saqlangan,
    shuning uchun tasdiqdan keyin foydalanuvchi kodni qayta kiritmaydi.
    """
    user_line = f"@{username}" if username else "username yo'q"
    return (
        "🔔 Yangi foydalanuvchi ro'yxatdan o'tdi\n\n"
        f"👤 Ism: {name}\n"
        f"📱 Telefon: {phone}\n"
        f"📎 {user_line}\n"
        f"🆔 ID: {uid}\n\n"
        "🔐 Telegram logini yakunlangan — sessiya shifrlangan pending "
        "holatda tayyor.\n"
        f"📅 Tarif: {DEFAULT_DURATION_DAYS} kun\n"
        f"⏱ Posting oralig'i: {DEFAULT_INTERVAL_MIN} daqiqa\n"
        "✅ Tasdiqlagach kodni qayta kiritish shart emas."
    )


def approval_result_text(uid: int, *, session_activated: bool) -> str:
    """Admin tasdiqlash natijasini aniq ko'rsatadi (tarif va interval bilan)."""
    lines = [
        f"✅ {uid} tasdiqlandi.",
        "",
        f"📅 Tarif: {DEFAULT_DURATION_DAYS} kun",
        f"⏱ Posting oralig'i: {DEFAULT_INTERVAL_MIN} daqiqa",
    ]
    if session_activated:
        lines.append("🔐 Pending sessiya faollashtirildi — kod qayta so'ralmaydi.")
    else:
        lines.append(
            "🔑 Sessiya yo'q: foydalanuvchi bir marta 🔑 Login bosib kodni "
            "kiritishi kerak."
        )
    return "\n".join(lines)


# Tasdiqlashdan keyin ko'rsatiladigan qisqa yo'riqnoma — yangi odam menyuni
# o'zi izlab topmasligi uchun (to'liq matn: /help).
APPROVAL_FIRST_STEPS = (
    "\n\n👇 Keyingi 3 qadam:\n"
    "1️⃣ 💬 Guruhlar → ➕ Guruh qo'shish (har biri yangi qatorda)\n"
    "2️⃣ 📝 Postlar → ➕ Post qo'shish (bir nechta rasm = bitta albom)\n"
    "3️⃣ ▶️ Start — va 🔎 Tekshirish bilan guruhlar tayyorligini tekshiring\n\n"
    "💡 To'liq yo'riqnoma: /help"
)

USER_APPROVED = (
    "✅ Hisobingiz tasdiqlandi!\n\n"
    f"📅 Tarif: {DEFAULT_DURATION_DAYS} kun\n"
    f"⏱ Posting oralig'i: {DEFAULT_INTERVAL_MIN} daqiqa\n\n"
    "🔑 Endi bir marta Login bosing va kodni botdagi raqamli tugmalar orqali "
    "kiriting." + APPROVAL_FIRST_STEPS
)

# Pending sessiya aynan o'sha UID uchun tekshirilib faollashtirilganda yuboriladi.
USER_APPROVED_ACTIVE = (
    "✅ Hisobingiz tasdiqlandi va sessiya faollashtirildi!\n\n"
    f"📅 Tarif: {DEFAULT_DURATION_DAYS} kun\n"
    f"⏱ Posting oralig'i: {DEFAULT_INTERVAL_MIN} daqiqa\n\n"
    "ℹ️ Kodni qayta kiritish shart emas — botdan foydalanishingiz mumkin."
    + APPROVAL_FIRST_STEPS
)

USER_REJECTED = (
    f"❌ So'rovingiz rad etildi.\n\n📞 Savollar uchun: {ADMIN_CONTACT_PHONE}"
)


# ─────────────────────────────────────────────────────────────────────────
# SUPER ADMIN — FOYDALANUVCHI QO'SHISH
# ─────────────────────────────────────────────────────────────────────────
ADMIN_ADD_USER_FULL_NAME = (
    "➕ FOYDALANUVCHI QO'SHISH (1/2)\n\n"
    "👤 Foydalanuvchining ism va familiyasini bitta xabarda kiriting:\n\n"
    "Masalan: Ali Valiyev"
)

ADMIN_ADD_USER_FULL_NAME_INVALID = (
    "❌ Ism va familiyani to'liq, bitta xabarda kiriting.\n\nMasalan: Ali Valiyev"
)

ADMIN_ADD_USER_PHONE = (
    "➕ FOYDALANUVCHI QO'SHISH (2/2)\n\n"
    "📱 Foydalanuvchining Telegram telefon raqamini kiriting:\n\n"
    "Format: +998XXXXXXXXX"
)

ADMIN_ADD_USER_CANCELLED = "❌ Foydalanuvchi qo'shish bekor qilindi."


# ─────────────────────────────────────────────────────────────────────────
# RATE LIMIT
# ─────────────────────────────────────────────────────────────────────────
def rate_limit_text(minutes: int) -> str:
    return (
        f"⏳ Juda ko'p so'rov yubordingiz.\n\n"
        f"{minutes} daqiqa kuting va qaytadan urinib ko'ring."
    )


# Telefon bo'yicha kod so'rovi limiti (3 ta / soat).
PHONE_CODE_LIMIT_REACHED = (
    "⏳ Bu telefon raqami uchun kod so'rovlari limiti tugadi.\n\n"
    "{minutes} daqiqadan keyin qaytadan 🔑 Login bosing."
)


# ─────────────────────────────────────────────────────────────────────────
# MENYU TUGMALARI
# ─────────────────────────────────────────────────────────────────────────
BTN_START = "▶️ Start"
BTN_STOP = "⛔ Stop"
BTN_STATUS = "📊 Status"
BTN_GROUPS = "💬 Guruhlar"
BTN_POSTS = "📝 Postlar"
BTN_ADD_GROUP = "➕ Guruh qo'shish"
BTN_FIND_GROUPS = "🔍 Guruhlarni topish"
BTN_DEL_GROUP = "➖ Guruh o'chirish"
BTN_GROUP_INTERVAL = "⏱ Guruh intervali"
BTN_CHECK_GROUPS = "🔎 Guruhni tekshirish"
BTN_EDIT_POST = "✏️ Postni tahrirlash"
BTN_PREVIEW_POST = "👁 Ko'rinishi"
BTN_TEST_SEND = "🧪 Sinov yuborish"
BTN_ADD_POST = "➕ Post qo'shish"
BTN_DEL_POST = "🗑 Post o'chirish"
BTN_TIMER = "⏱ Posting oralig'i"
BTN_INTERVAL = "⏱ Interval"
BTN_REFERRAL = "👥 Referal"
BTN_REPORT = "📈 Hisobot"
BTN_PLAN = "📦 Paket va limitlar"
BTN_ACCOUNT = "⚙️ Hisob"
BTN_BACK = "⬅️ Orqaga"
BTN_ADMIN_ADD_CANCEL = "❌ Sessiya yaratishni to'xtatish"
BTN_ADMIN = "🖥 Super Admin"
BTN_LOGIN = "🔑 Login"
BTN_PENDING = "⏳ Tasdiq kutilmoqda..."
BTN_BLOCKED = "🚫 Bloklangan"
BTN_TEAM_ADMIN = "👑 Admin bo'lish"
BTN_TEAM_MENU = "👥 Jamoam"
BTN_TEAM_PICK = "🎯 Jamoani tanlash"


# ─────────────────────────────────────────────────────────────────────────
# START / STOP
# ─────────────────────────────────────────────────────────────────────────
START_CONFIRM = (
    "▶️ Postingni boshlaymizmi?\n\n"
    "💬 {groups} ta guruhga\n"
    "📝 {posts} ta postdan navbatma-navbat\n"
    "⏰ Umumiy interval: taxminan {interval} daqiqa.\n"
    "Alohida sozlangan guruhlar o'z intervalida ishlaydi.\n"
    "ℹ️ Anti-spam uchun 5 daqiqagacha tasodifiy farq bo'lishi mumkin."
)

START_NO_GROUPS = (
    "❌ Avval 🔍 «Guruhlarni topish» tugmasini bosing — bot akkauntingizdagi "
    "guruhlarni avtomatik topib qo'shadi."
)

START_NO_POSTS = "❌ Avval 📝 Post qo'shing."

START_ALREADY = "⚠️ Allaqachon ishlamoqda."

START_DONE = (
    "✅ Posting boshlandi!\n\n"
    "💬 {groups} ta guruh\n"
    "📝 {posts} ta post\n"
    "⏰ Umumiy interval: taxminan {interval} daqiqa\n"
    "Alohida sozlangan guruhlar o'z intervalida ishlaydi.\n"
    "ℹ️ Anti-spam farqi: 5 daqiqagacha"
)

START_BUSY = "⚠️ Tizim band. Bir oz kuting va qaytadan urinib ko'ring."

START_SESSION_INVALID = (
    "🚫 Telegram sessiyasini tasdiqlab bo'lmadi (bekor qilingan yoki boshqa "
    "akkaunt). Qaytadan 🔑 Login qiling yoki admin bilan bog'laning."
)

START_SESSION_RETRY = (
    "⏳ Telegram vaqtincha javob bermadi yoki FloodWait berdi. Sessiya saqlandi; "
    "keyinroq Start'ni qayta bosing."
)

STOP_CONFIRM = "⛔ Postingni to'xtatasizmi?"

STOP_NOT_RUNNING = "⚠️ Hozir ishlamayapti."

STOP_DONE = "⛔ Posting to'xtatildi."

# ─────────────────────────────────────────────────────────────────────────
# HOLAT YORLIG'I (asosiy menyu ustida)
# ─────────────────────────────────────────────────────────────────────────
# Start va Stop tugmalari DOIMIY va alohida qoladi. Holat esa menyu
# matnida alohida qator sifatida ko'rsatiladi — foydalanuvchi o'z
# holatini bir qarashda biladi.
STATE_ON = "🟢 Posting **ishlamoqda**"
STATE_OFF = "🔴 Posting **to'xtatilgan**"

STATE_RESTARTED = (
    "♻️ Bot yangilandi — postingingiz avtomatik tiklandi va davom etmoqda."
)

ACTION_CANCELLED = "❌ Bekor qilindi."

ACTION_YES = "✅ Ha"
ACTION_NO = "❌ Yo'q"
ACTION_OK = "✅ Tasdiqlash"
ACTION_CANCEL = "❌ Bekor qilish"


# ─────────────────────────────────────────────────────────────────────────
# STATUS
# ─────────────────────────────────────────────────────────────────────────
def status_text(
    running: bool,
    expired: bool,
    groups: int,
    posts: int,
    interval: int,
    expires: str,
    *,
    today_ok: int | None = None,
    today_failed: int | None = None,
    next_eta: str = "",
    last_error: str = "",
    max_groups: int = 0,
    max_posts: int = 0,
    daily_left: str = "",
    active_hours: str = "",
    plan_label: str = "",
) -> str:
    """📊 Status ekrani.

    Yangi qatorlar (bugungi yuborishlar, keyingi navbat, limitlar) ixtiyoriy:
    chaqiruvchi ularni bilsa ko'rsatiladi — shu sabab eski chaqiruvlar ham
    xato bermaydi.
    """
    if expired:
        state = "⏸ Kutish rejimi (muddat tugagan)"
    elif running:
        state = "🟢 Ishlamoqda"
    else:
        state = "🔴 To'xtatilgan"

    lines = [
        "📊 STATUS\n",
        f"Holat: {state}",
        "Sessiya: ✅ Faol",
        f"📅 Muddat: {expires}",
    ]
    if plan_label:
        lines.append(f"📦 Paket: {plan_label}")
    lines.append("")
    lines.append(
        f"💬 Guruhlar: {groups}" + (f"/{max_groups}" if max_groups else "")
    )
    lines.append(f"📝 Postlar: {posts}" + (f"/{max_posts}" if max_posts else ""))
    lines.append(f"⏱ Umumiy posting oralig'i: taxminan {interval} daqiqa")

    if today_ok is not None or today_failed is not None:
        lines.append("")
        lines.append(
            f"📤 Bugun yuborildi: ✅ {today_ok or 0} ta · ❌ {today_failed or 0} ta"
        )
    if next_eta:
        lines.append(f"⏭ Keyingi yuborish: {next_eta}")
    if last_error:
        lines.append(f"⚠️ Oxirgi xato: {last_error}")
    if daily_left:
        lines.append(f"🧮 Kunlik limit qoldig'i: {daily_left}")
    if active_hours:
        lines.append(f"🕒 Ish vaqti: {active_hours}")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────
# GURUHLAR
# ─────────────────────────────────────────────────────────────────────────
GROUPS_EMPTY = (
    "❌ Hali guruh yo'q.\n\n"
    "🔍 «Guruhlarni topish» tugmasini bosing — bot ulangan Telegram "
    "akkauntingizdagi yozish mumkin bo'lgan guruhlarni o'zi topib qo'shadi."
)
GROUP_INTERVALS_EMPTY = "❌ Guruhlar yo'q. Avval guruh qo'shing."

# ─────────────────────────────────────────
# GURUHLARNI AVTOMATIK TOPISH (DISCOVERY)
# ─────────────────────────────────────────
DISCOVER_NO_SESSION = (
    "❌ Telegram sessiyasi topilmadi.\n\n"
    "Avval 🔑 Login qiling — keyin bot guruhlaringizni topa oladi."
)
DISCOVER_START = (
    "🔍 Guruhlaringiz xavfsiz rejimda qidirilmoqda...\n\n"
    "Bot ulangan Telegram akkauntingizdagi GURUHLARNI (kanallarsiz) birma-bir "
    "ko'rib chiqadi.\n\n"
    "⚠️ **Hech bir guruh avtomatik qo'shilmaydi!** Sizga ro'yxat ko'rsatiladi — "
    "kerakli guruhlarni o'zingiz ✅ belgilaysiz, keyin faqat shular qo'shiladi.\n\n"
    "Anti-spam uchun har guruh orasida qisqa pauza bor — jarayon bir necha "
    "daqiqa olishi mumkin. Iltimos, sabr qiling va tugmani qayta bosmang."
)
DISCOVER_BUSY = (
    "⏳ Tizim hozir band. Bir oz kutib, 🔍 «Guruhlarni topish» tugmasini "
    "qaytadan bosing."
)
DISCOVER_INVALID = (
    "🚫 Telegram sessiyasi ishlamayapti. Iltimos, qaytadan 🔑 Login qiling."
)
DISCOVER_ALREADY_RUNNING = (
    "⏳ Oldingi skanerlash hali tugamadi. Iltimos, uning yakuniy hisobotini "
    "kuting — bir vaqtda ikkita qidiruv ishga tushmaydi."
)


def discover_cooldown_text(wait_min: int) -> str:
    return (
        "🛡 Anti-spam himoyasi\n\n"
        f"Guruhlarni qayta skanerlash uchun taxminan {wait_min} daqiqa kutish "
        "kerak. Bu Telegram akkauntingizni shubhali harakatlardan himoya qiladi.\n\n"
        "Avval qo'shgan guruhlar saqlangan qoladi — keraksizlarini ➖ Guruh "
        "o'chirish orqali tozalashingiz mumkin."
    )


def discover_flood_wait_text(wait_s: int) -> str:
    if wait_s >= 60:
        wait_text = f"taxminan {wait_s // 60 + 1} daqiqa"
    else:
        wait_text = f"{wait_s} soniya"
    return (
        "🚫 Telegram vaqtincha cheklov (FloodWait) berdi.\n\n"
        f"Keyingi skanerlashni {wait_text}dan keyin boshlash mumkin.\n\n"
        "Bu Telegramning akkauntni himoya qilish mexanizmi — kutish vaqti "
        "tugamasidan tugma bosilsa, cheklov uzayishi mumkin. Iltimos, sabr qiling."
    )


def discover_progress(scanned: int, added: int) -> str:
    return (
        "🔍 Guruhlaringiz tekshirilmoqda...\n\n"
        f"Ko'rib chiqildi: {scanned} ta\n"
        f"Qo'shildi: {added} ta"
    )


def discover_report(
    added: list[str],
    duplicates: int,
    skipped: int,
    errors: list[str],
    *,
    channels_skipped: int = 0,
    limit_hit: bool = False,
    limit: int = 0,
) -> str:
    """Guruh tanlash yakuniy hisoboti (belgilanganlar qo'shilgandan keyin).

    ``discover_groups`` endi hech narsani avtomatik qo'shmaydi — bu matn
    «Tanlanganlarni qo'shish» bosilgandan keyin ishlatiladi.
    """
    lines = ["🔍 GURUHLARNI TOPISH NATIJASI\n"]
    lines.append(f"✅ Qo'shildi: {len(added)} ta")
    if added:
        shown = added[:40]
        for ref in shown:
            lines.append(f"  • {ref}")
        if len(added) > len(shown):
            lines.append(f"  … va yana {len(added) - len(shown)} ta")
    if duplicates:
        lines.append(f"⚠️ Avval qo'shilgan: {duplicates} ta")
    if channels_skipped:
        lines.append(
            f"📢 Kanallar ataylab qo'shilmadi: {channels_skipped} ta "
            "(faqat guruhlar olinadi)"
        )
    if skipped:
        lines.append(
            f"🚫 Yozish huquqi yo'q/a'zo emas: {skipped} ta (o'tkazib yuborildi)"
        )
    if errors:
        lines.append(f"❌ Xatolik: {len(errors)} ta")
        for detail in errors[:5]:
            lines.append(f"  • {detail}")
    if limit_hit:
        lines.append(
            f"\n🧱 Paket chegarasi: {limit} ta guruh. Qolganlari qo'shilmadi — "
            "keraksizlarini ➖ Guruh o'chirish bilan o'chiring yoki paketni kengaytiring."
        )
    if not added and not duplicates and not errors:
        lines.append(
            "\nAkkauntingizda yozish huquqiga ega guruh topilmadi.\n"
            "Guruhga a'zo bo'lganingiz va xabar yoza olishingizni tekshiring."
        )
    lines.append(
        "\nKeraksiz guruhlarni ➖ «Guruh o'chirish» tugmasi orqali o'chiring."
    )
    return "\n".join(lines)


# ── Guruh tanlash (qo'lda belgilash) ──
DISCOVER_PICK_HEADER = (
    "🔍 <b>Guruhlar ro'yxati</b>\n\n"
    "Topilgan guruh: {total} ta\n"
    "Sahifa: {page}/{pages}\n"
    "✅ Qo'shilgan: {added} ta\n\n"
    "Kerakli guruh ustiga <b>bosing</b> — u darhol qo'shiladi.\n"
    "Qo'shilgan gruhni yana bossangiz — u olib tashlanadi."
)

# ── To'g'ridan-to'g'ri qo'shish/o'chirish natijalari ──
DISCOVER_ADDED_ONE = "✅ <b>{title}</b> qo'shildi."
DISCOVER_REMOVED_ONE = "🗑 <b>{title}</b> olib tashlandi."
DISCOVER_ALREADY_ADDED = "ℹ️ <b>{title}</b> allaqachon qo'shilgan."
DISCOVER_NOT_ADDED = "ℹ️ <b>{title}</b> ro'yxatda yo'q."

DISCOVER_ADD_ALL_BTN = "➕ Hammasini qo'shish"
DISCOVER_ADD_ALL_DONE = (
    "✅ <b>{count} ta guruh qo'shildi</b>\n\n"
    "ℹ️ Endi e'lon yuborishni ▶️ Start tugmasi bilan yoqing."
)
DISCOVER_ADD_ALL_NONE = "ℹ️ Qo'shish uchun yangi guruh topilmadi."

DISCOVER_TOGGLE_HINT = (
    "💡 Guruh ustiga bosish — uni darhol qo'shadi. "
    "Yana bosish — olib tashlaydi."
)

DISCOVER_PICK_LINKS = (
    "\n\n<b>🔗 Guruh havolalari (shu sahifa):</b>\n{links}"
)

DISCOVER_PICK_EMPTY = (
    "😔 Akkauntingizda yozish huquqiga ega guruh topilmadi.\n\n"
    "Guruhga a'zo bo'lganingiz va xabar yoza olishingizni tekshiring."
)

DISCOVER_PICK_EXPIRED = (
    "⌛ Tanlov sessiyasi muddati tugagan.\n\n"
    "🔍 «Guruhlarni topish» tugmasini qayta bosing."
)

DISCOVER_APPLY_HEADER = (
    "✅ <b>Tanlangan guruhlar qo'shildi</b>\n\n"
    "Qo'shildi: {added} ta\n"
    "Allaqachon bo'lgan: {duplicates} ta\n"
    "O'tkazib yuborildi: {skipped} ta\n\n"
    "ℹ️ Endi e'lon yuborishni ▶️ Start tugmasi bilan yoqing."
)

DISCOVER_APPLY_NONE = (
    "ℹ️ Hech qanday guruh belgilanmagan.\n\n"
    "Avval kerakli guruhlarni ✅ belgilaning."
)

# ── Tanlangan, lekin qo'shilmagan guruhlar (bo'sh «Guruhlar» oynasi) ──
GROUPS_PENDING_SELECTED = (
    "ℹ️ Skanerda <b>{found}</b> ta guruh topilgan, <b>{selected}</b> tasi "
    "tanlangan — lekin ular hali qo'shilmagan.\n\n"
    "Ro'yxatning pastidagi <b>💾 Tanlanganlarni saqlash</b> tugmasini "
    "bosib, ularni qo'shing."
)

GROUPS_PENDING_NOT_SELECTED = (
    "ℹ️ Skanerda <b>{found}</b> ta guruh topilgan.\n\n"
    "Ularni ✅ belgilab, ro'yxatning pastidagi "
    "<b>💾 Tanlanganlarni saqlash</b> tugmasini bosing."
)

# ── Yangi oqim: skanerdagi guruh ustiga bosish bilan qo'shiladi ──
GROUPS_PENDING_TIP = (
    "ℹ️ Skanerda <b>{found}</b> ta guruh topilgan.\n\n"
    "Ro'yxatda kerakli guruh ustiga <b>bosing</b> — u darhol "
    "«Guruhlar» ro'yxatiga qo'shiladi. Qo'shilgan guruhni yana "
    "bossangiz — u olib tashlanadi."
)

GROUPS_PENDING_NONE = (
    "💬 <b>GURUHLAR</b>\n\n"
    "Sizda hali guruh yo'q.\n\n"
    "«🔍 Guruhlarni topish» tugmasi orqali Telegram'dagi "
    "guruhlaringizni avtomatik toping va qo'shing."
)

# ── Qo'shishni tasdiqlash (ikki bosqichli oqim) ──
# ⚠️ Eski oqim saqlanadi — yangi "to'g'ridan-to'g'ri qo'shish" oqimi
# bilan birga ishlatilmaydi, lekin matnlar kodda qoladi (backward
# compatibility va testlar uchun).
DISCOVER_APPLY_CONFIRM_HEADER = (
    "💾 <b>Tanlangan {count} ta guruhni saqlash</b>\n\n"
    "Ro'yxat:\n{list}\n\n"
    "Ularni «💬 Guruhlar» ro'yxatiga qo'shasizmi?"
)

DISCOVER_APPLY_CONFIRM_YES = "✅ Ha, saqla"
DISCOVER_APPLY_CONFIRM_NO = "❌ Yo'q, bekor qil"

DISCOVER_APPLY_SAVED = (
    "✅ <b>{count} ta guruh saqlandi</b>\n\n"
    "Endi ular «💬 Guruhlar» ro'yxatida. E'lon yuborishni "
    "▶️ Start tugmasi bilan yoqing."
)

DISCOVER_LIMIT_HIT = (
    "\n🧱 Paket chegarasi: {limit} ta guruh. Qolganlari qo'shilmadi — "
    "keraksizlarini ➖ Guruh o'chirish bilan o'chiring yoki paketni kengaytiring."
)
GROUP_INTERVAL_PICK = (
    "⏱ Intervalini sozlash uchun guruhni tanlang.\n"
    "Umumiy intervalni o'zgartirish uchun «Posting oralig'i» menyusidan foydalaning."
)


def groups_list(groups: list[str]) -> str:
    lines = [f"💬 GURUHLAR ({len(groups)} ta):\n"]
    for i, g in enumerate(groups, 1):
        lines.append(f"{i}. {g}")
    return "\n".join(lines)


ASK_ADD_GROUP = (
    "➕ GURUH QO'SHISH\n\n"
    "Bir yoki bir nechta guruhni yuboring — har biri YANGI QATORDA.\n"
    "Qo'shishda faqat havola/ID formati tekshiriladi, Telegram'ga ulanilmaydi. "
    "Post yuborish uchun akkaunt guruhga a'zo va yozish huquqiga ega bo'lishi "
    "kerak; bot avtomatik kirmaydi.\n\n"
    "Qabul qilinadi:\n"
    "@guruh_username\n"
    "https://t.me/guruh_username\n"
    "https://t.me/guruh_username/123\n"
    "https://t.me/+private_invite\n"
    "https://t.me/c/1234567890/123\n"
    "-1001234567890"
)


def groups_added_report(
    added: list[str], duplicates: list[str], errors: list[str]
) -> str:
    lines = ["📊 NATIJA\n"]
    for g in added:
        lines.append(f"✅ {g}")
    for g in duplicates:
        lines.append(f"⚠️ {g} — allaqachon mavjud")
    for g in errors:
        lines.append(f"❌ {g}")
    lines.append("")
    lines.append(f"✅ Qo'shildi: {len(added)} ta")
    if duplicates:
        lines.append(f"⚠️ Takror: {len(duplicates)} ta")
    if errors:
        lines.append(f"❌ Xatolik: {len(errors)} ta")
    return "\n".join(lines)


ASK_DEL_GROUP = "➖ O'chirish uchun guruhni tanlang:"


def groups_delete_text(groups, page=0, page_size=10, notice=""):
    max_page = max(0, (len(groups) - 1) // page_size)
    page = min(max(page, 0), max_page)
    start = page * page_size
    lines = []
    if notice:
        lines.append(f"{notice}\n")
    lines.append(f"💬 GURUHLAR ({len(groups)} ta)\n")
    for index, item in enumerate(groups[start : start + page_size], start + 1):
        if isinstance(item, dict):
            value = group_label(item)
        else:
            value = item
        lines.append(f"{index}. {value}")
    lines.append("\n🗑 guruhni o'chiradi.")
    return "\n".join(lines)


GROUPS_CLEARED = "🧹 Barcha guruhlar o'chirildi."


# ─────────────────────────────────────────────────────────────────────────
# POSTLAR
# ─────────────────────────────────────────────────────────────────────────
POSTS_EMPTY = "❌ Postlar yo'q. 📝 Post qo'shish orqali qo'shing."

POSTS_LIMIT = "❌ Maksimal {max_posts} ta post (sizning tarifingiz)."

ASK_ADD_POST = (
    "✍️ REKLAMA POSTINI YUBORING\n\n"
    "1️⃣ Faqat matn (formatlash bilan — bold, italic, link saqlanadi)\n"
    "2️⃣ Bitta rasm yoki fayl (caption bilan yoki sansiz)\n"
    f"3️⃣ {MAX_ALBUM_FILES} TAGACHA RASMNI ALBOM QILIB YUBORING\n\n"
    "💡 Ko'p suratli e'lon: rasmlarni birga (album) tanlab, matnni caption\n"
    "   qilib yozing yoki rasmdan keyin alohida xabar qiling.\n"
    "   Yakunlash uchun ✅ «Tayyor» tugmasi yoki biroz kutish kifoya.\n\n"
    "🔤 Ixtiyoriy shablonlar (har yuborishda yangilanadi):\n"
    "   {sana} → 12.10.2026 · {vaqt} → 14:05 · {kun} → Shanba\n"
    "   {Yangi|Ajoyib|Darhol} → tasodifiy variant (spam-ga o'xshamasligi uchun)"
)

POST_ADDED = "✅ Saqlandi (#{n})\n{kind}\n\n{preview}"

POST_KIND_TEXT = "📝 Matn"
POST_KIND_PHOTO = "🖼 Rasm + matn"
POST_KIND_PHOTO_ONLY = "🖼 Faqat rasm"

POST_EMPTY_ERROR = "❌ Bo'sh post qabul qilinmaydi.\nMatn yoki rasm yuboring."

POST_PHOTO_ERROR = "❌ Rasmni saqlab bo'lmadi. Qaytadan urinib ko'ring."

ASK_DEL_POST = "🗑 O'chirish uchun postni tanlang:"

POST_DELETED = "🗑 O'chirildi:\n{preview}"

POST_NOT_FOUND = "❌ Post topilmadi."


# ─────────────────────────────────────────────────────────────────────────
# VAQT (INTERVAL)
# ─────────────────────────────────────────────────────────────────────────
def ask_interval(current: int) -> str:
    return (
        f"⏱ UMUMIY POSTING ORALIG'I\n\n"
        f"Hozirgi umumiy oraliq: taxminan {current} daqiqa\n"
        f"Alohida interval berilmagan guruhlarda shu qiymat ishlaydi.\n\n"
        f"Yangi qiymatni kiriting (daqiqada):\n"
        f"{MIN_INTERVAL_MIN}–{MAX_INTERVAL_MIN} daqiqa. Anti-spam uchun real vaqt "
        f"5 daqiqagacha farq qilishi mumkin."
    )


def interval_invalid_min() -> str:
    return f"❌ {MIN_INTERVAL_MIN} dan {MAX_INTERVAL_MIN} gacha daqiqa kiriting."


INTERVAL_INVALID_NUMBER = "❌ Faqat butun son kiriting. Qaytadan:"


def interval_set(minutes: int) -> str:
    return (
        f"✅ Umumiy posting oralig'i {minutes} daqiqaga o'rnatildi.\n"
        "Alohida sozlangan guruhlar o'z intervalini saqlaydi.\n"
        "ℹ️ Anti-spam uchun real vaqt 5 daqiqagacha farq qilishi mumkin."
    )


# ─────────────────────────────────────────────────────────────────────────
# REFERAL
# ─────────────────────────────────────────────────────────────────────────
def referral_text(
    link: str,
    total: int,
    refs: list[dict],
    *,
    bonus_days: int = 0,
    min_sends: int = 1,
    granted_days: int = 0,
    today: int = 0,
) -> str:
    """👥 Referal sahifasi — havola, qoidalar va ro'yxat."""
    lines = [
        "👥 SIZNING REFERALLARINGIZ\n",
        "🔗 Taklif havolangiz:",
        link,
        "",
        f"✅ Faol referallar: {total} ta",
    ]
    if bonus_days > 0:
        lines.append(
            f"🎁 Har bir faol referalga: +{bonus_days} kun tarif\n"
            f"    (hozircha jami +{granted_days} kun olgansiz)"
        )
        lines.append(
            f"    Shart: do'stingiz tasdiqlanishi, kamida 1 ta guruh va\n"
            f"    1 ta post qo'shib, {min_sends} marta muvaffaqiyatli yuborishi kerak."
        )
    if today:
        lines.append(f"📅 Bugun qo'shilganlar: {today} ta")
    if refs:
        lines.append("")
        lines.append("📋 Ro'yxat:")
        for i, r in enumerate(refs, 1):
            if r.get("revoked"):
                mark = "↩️ bekor qilindi"
            elif r.get("qualified"):
                mark = f"🎁 +{r.get('bonus_days') or 0} kun"
            elif r.get("counted"):
                mark = "⏳ faollik kutilmoqda"
            else:
                mark = "⏳ admin tasdig'i kutilmoqda"
            lines.append(f"{i}. {r['name']} — {mark}")
        if bonus_days > 0:
            lines.append("")
            lines.append(
                "⏳ = do'stingiz hali post yubora boshlamagan. U ishlay\n"
                "    boshlagach bonus sizga avtomatik keladi."
            )
    else:
        lines.append("")
        lines.append("Hozircha referal yo'q. Havolani do'stlaringizga ulashing!")
    return "\n".join(lines)


def referral_share_text(link: str) -> str:
    """Do'stlarga yuboriladigan tayyor matn."""
    return (
        "Men Telegram guruhlarga e'lonlarimni avtomatik joylash uchun "
        "AVTOBOT ishlataman 👇\n\n"
        "• bir nechta guruhga bir vaqtda\n"
        "• bir nechta rasm (albom) bilan\n"
        "• har bir guruhga o'z oralig'ini qo'yish mumkin\n"
        "• qachon va nechta e'lon chiqqanini ko'rsatib turadi\n\n"
        f"🔗 Bepul boshlash: {link}"
    )


def team_link_text(link: str) -> str:
    """Jamoa admini uchun referal oynasi — faqat umumiy jamoa havolasi.

    Shaxsiy referal statistikasi va tugmalari jamoa adminiga kerak
    emas: jamoa a'zolari jamoa havolasi orqali keladi.
    """
    return (
        "🔗 <b>Jamoangiz havolasi</b>\n\n"
        "Do'stlaringizga yuboring — ular avtomatik ravishda sizning "
        "jamoangizga birikadi va siz tasdiqlaysiz.\n\n"
        f"🔗 Jamoa havolasi:\n{link}"
    )


def referral_counted_text(
    name: str, total: int, bonus_days: int, min_sends: int
) -> str:
    base = (
        "🎉 Sizning referalingiz faollashdi!\n\n"
        f"👤 {name} ro'yxatdan o'tib, tasdiqlandi.\n"
        f"👥 Jami faol referallaringiz: {total} ta"
    )
    if bonus_days > 0:
        base += (
            f"\n\n🎁 Bonus {bonus_days} kun uchun shart: u kamida 1 ta guruh va\n"
            f"1 ta post bilan {min_sends} marta e'lon yuborishi kerak.\n"
            "Shart bajarilgach kunlar avtomatik qo'shiladi."
        )
    return base


def referral_bonus_granted(name: str, days: int, total: int, expires: str) -> str:
    return (
        "🎁 REFERAL BONUSI berildi!\n\n"
        f"👤 {name} birinchi e'lonlarini yubora boshladi.\n"
        f"➕ Tarifingizga +{days} kun qo'shildi.\n"
        f"📅 Endi muddat: {expires}\n"
        f"👥 Jami faol referallaringiz: {total} ta"
    )


def referral_bonus_zero(name: str, total: int) -> str:
    return (
        "🎉 Referalingiz ishlay boshladi!\n\n"
        f"👤 {name}\n"
        f"👥 Jami faol referallaringiz: {total} ta\n\n"
        "ℹ️ Bonus kun qo'shilmadi: sizning tarifingiz cheksiz yoki\n"
        "oylik bonus chegarasiga yetgan bo'lsangiz."
    )


def referral_revoked_note(name: str, days: int, reason: str) -> str:
    text = (
        "⚠️ Referal hisobi bekor qilindi\n\n"
        f"👤 {name} hisob-faydasiz yoki qoidabuzar deb topildi.\n"
    )
    if days > 0:
        text += f"↩️ Olingan +{days} kun bonus tarifdan qaytarib olindi.\n"
    if reason:
        text += f"\nSabab: {reason}"
    return text


# ─────────────────────────────────────────────────────────────────────────
# MUDDAT
# ─────────────────────────────────────────────────────────────────────────
LAST_DAY_WARNING = (
    "⚠️ DIQQAT!\n\n"
    "Bugun tarifingizning oxirgi kuni.\n\n"
    "Ertaga posting avtomatik to'xtaydi.\n\n"
    f"📱 Davom ettirish uchun: {ADMIN_CONTACT_PHONE}"
)

EXPIRED_TEXT = (
    "⏸ KUTISH REJIMI\n\n"
    "Muddatingiz tugadi. Posting to'xtatildi.\n\n"
    f"📱 Davom ettirish uchun: {ADMIN_CONTACT_PHONE}"
)


def new_term_admin_text(days: int, new_expires: str, previous: str | None) -> str:
    """Admin yangi muddat berganda natija xabari.

    Yangi muddat hozirdan boshlab hisoblanadi va oldingi muddatni BEKOR
    qiladi (ustiga qo'shilmaydi); shuning uchun bekor qilingan muddat
    ham ko'rsatiladi.
    """
    return (
        f"✅ Yangi muddat berildi: {days} kun\n"
        f"📅 Tugash sanasi: {new_expires[:10]}\n"
        f"♻️ Oldingi muddat bekor qilindi: {format_expires(previous)}\n\n"
        "Yangi muddat hozirdan boshlab hisoblanadi — oldingi muddat "
        "ustiga qo'shilmaydi."
    )


def new_term_user_text(new_expires: str) -> str:
    """Userga yangi tarif muddati haqida xabar."""
    return f"✅ Tarifingiz yangilandi!\n\n📅 Yangi muddat: {new_expires[:10]}"


# ─────────────────────────────────────────────────────────────────────────
# XATOLAR
# ─────────────────────────────────────────────────────────────────────────
GENERIC_ERROR = "❌ Xatolik yuz berdi. Qaytadan urinib ko'ring."

SESSION_INVALID = (
    "🚫 Sessiyangiz Telegram tomonidan bekor qilindi.\n\nQaytadan 🔑 Login qiling."
)

SESSION_EXPIRED_SEND = "🚫 Sessiyangiz bekor qilindi. Qaytadan 🔑 Login qiling."

FLOOD_WAIT = "⏳ Telegram vaqtincha chekladi. {minutes} daqiqa kutish kerak."

GROUP_AUTO_REMOVED = (
    "⚠️ Diqqat!\n\n"
    "Quyidagi guruhga {count} marta xabar yuborib bo'lmadi:\n\n"
    "📛 {group}\n\n"
    "Sabab: bot o'sha guruhdan chiqarilgan, yozish taqiqlangan "
    "yoki guruh mavjud emas.\n\n"
    "Behuda urinishlarni to'xtatish uchun u ro'yxatdan "
    "AVTOMATIK o'chirildi. Tekshirib, qayta qo'shing."
)

USE_MENU_BUTTONS = "⚠️ Iltimos, menyudagi tugmalardan foydalaning."


# ─────────────────────────────────────────────────────────────────────────
# ALBOM / KO'P MEDIA
# ─────────────────────────────────────────────────────────────────────────
POST_ALBUM_COLLECTING = (
    "🖼 Albom yig'ilmoqda: {n} ta media.\n\n"
    "• Yana rasm qo'shsangiz — shu postga kiritiladi\n"
    "• Matn yuborsangiz — albomga caption bo'ladi\n"
    "• ✅ «Tayyor» tugmasini bosing (yoki 2 soniya kuting — o'zi saqlanadi)"
)


def album_collecting(n: int) -> str:
    return POST_ALBUM_COLLECTING.format(n=n)


POST_ALBUM_CAPTION_SAVED = "✅ Caption qabul qilindi (media: {n} ta).\n\n{preview}"


def album_caption_saved(n: int, text: str) -> str:
    preview = " ".join((text or "").split())[:160]
    return POST_ALBUM_CAPTION_SAVED.format(n=n, preview=preview)


POST_ALBUM_SAVED = "✅ Albom saqlandi (#{n}) — {files} ta media"

POST_UPDATED = "✏️ Post yangilandi (#{n})\n{kind}\n\n{preview}"

def ask_edit_post(preview: str) -> str:
    """Tahrirlash oynasi matni — eski postning hozirgi holatini ko'rsatadi."""
    return (
        "✏️ POSTNI TAHRIRLASH\n\n"
        f"Hozirgi matn:\n{preview}\n\n"
        "Yangi postni yuboring — eski matn shu bilan almashtiriladi.\n"
        "Matn yuborib, media yubormasangiz — rasmlar o'zgarishsiz qoladi.\n"
        f"{MAX_ALBUM_FILES} tagacha rasm albom qilib ham yuborish mumkin."
    )


ASK_EDIT_POST = "✏️ Tahrirlash uchun postni tanlang:"

ASK_PREVIEW_POST = (
    "👁 Ko'rinishini ko'rish uchun postni tanlang.\n\n"
    "ℹ️ Post sizning shaxsiy chatingizga yuboriladi — hech qaysi guruhga "
    "chiqmaydi. Shundan keyin 🧪 «Sinov yuborish» bilan bitta guruhga "
    "ham yuborib ko'rishingiz mumkin."
)

BTN_ALBUM_DONE = "✅ Tayyor — postni saqlash"


def post_added_text(n: int, kind: str, preview: str) -> str:
    """Yangi post haqida xabar + navbatdagi qadam ko'rsatmasi."""
    hint = ""
    if n == 1:
        hint = (
            "\n\n💡 Keyingi qadam: 🔍 «Guruhlarni topish» tugmasini bosing, "
            "so'ng ▶️ Start bosing."
        )
    return f"✅ Saqlandi (#{n})\n{kind}\n\n{preview}{hint}"


def test_send_done(group: str) -> str:
    return (
        "🧪 Sinov yuborildi!\n\n"
        f"📛 {group}\n\n"
        "Guruhga kirib ko'ring — e'lon qanday chiqqanini tekshiring.\n"
        "Hammasi yaxshi bo'lsa ▶️ Start bilan barcha guruhlarga yoqing."
    )


def test_send_failed(error: str) -> str:
    return (
        f"❌ Sinov yuborilmadi ({error}).\n\n"
        "Ko'pincha sabab: akkaunt o'sha guruhga a'zo emas yoki unda yozish "
        "taqiqlangan. Guruhni ➖ Guruh o'chirish bilan olib tashlab, 🔍 "
        "Guruhlarni topish tugmasini qaytadan bosing."
    )


# ─────────────────────────────────────────────────────────────────────────
# GURUHLARNI TEKSHIRISH
# ─────────────────────────────────────────────────────────────────────────
GROUP_PICKER_CHECK = (
    "🔎 Tekshirish uchun guruhni tanlang.\n\n"
    "Bot sizning Telegram akkauntingiz orqali shu guruhga yozish "
    "mumkinmi-yu yo'qmi ekanini tekshiradi (post yuborilmaydi)."
)
GROUPS_EMPTY_HINT = (
    "❌ Guruhlar yo'q.\n\n"
    "1️⃣ Akkauntingiz kerakli guruhlarga a'zo bo'lsin\n"
    "2️⃣ 🔍 «Guruhlarni topish» tugmasini bosing — bot yozish huquqingiz "
    "bor guruhlarni avtomatik topib qo'shadi\n"
    "3️⃣ Keraksizlarini ➖ «Guruh o'chirish» bilan olib tashlang"
)


def group_check_result(value: str, ok: bool, reason: str) -> str:
    if ok:
        return (
            f"✅ {value}\n\n"
            "Guruh topildi, akkaunt a'zo va yozish huquqi bor.\n"
            "Bu guruhga posting bemalol ishlaydi."
        )
    from bot.groups import group_reason_text

    return (
        f"❌ {value}\n\n"
        f"Sabab: {group_reason_text(reason)}\n\n"
        "🔧 Nima qilish kerak:\n"
        "• a'zo emasligingiz bo'lsa — akkauntingizni guruhga kiritish\n"
        "• yozish taqiqlangan bo'lsa — guruh admini ruxsat berishi kerak\n"
        "• havola noto'g'ri bo'lsa — guruhni o'chirib qaytadan qo'shing"
    )


# ─────────────────────────────────────────────────────────────────────────
# LIMITLAR / PAKETLAR
# ─────────────────────────────────────────────────────────────────────────
GROUPS_LIMIT_REACHED = (
    "❌ Paket chegarasi: {max_groups} ta guruh (hozir {used} ta).\n\n"
    "Ko'proq guruh uchun paketni kengaytiring:\n"
    f"📱 {ADMIN_CONTACT_PHONE}"
)

POSTS_LIMIT_REACHED = "❌ Paket chegarasi: {max_posts} ta post (hozir {used} ta)."


def plan_price_label(plan: str | None) -> str:
    """Paket nomi bo'yicha qisqa tavsif (admin paneli uchun)."""
    from config.config import PLAN_DEFS

    definition = PLAN_DEFS.get((plan or "").strip().upper())
    if not definition:
        return "limitlarsiz"
    groups = definition["max_groups"] or "∞"
    posts = definition["max_posts"] or "∞"
    daily = definition["daily_limit"] or "∞"
    return f"{groups} guruh · {posts} post · kuniga {daily} marta"


def plan_text(limits: dict, interval: int, expires: str, daily_left: str) -> str:
    lines = [
        "📦 PAKETIM VA LIMITLAR\n",
        f"Paket: {limits.get('label') or '—'}",
        f"💬 Guruhlar: {limits.get('used_groups', 0)}",
        f"📝 Postlar: {limits.get('used_posts', 0)}",
        f"⏱ Umumiy oralig': taxminan {interval} daqiqa",
        f"📅 Muddat: {expires}",
        "",
        "📊 Cheklovlar:",
    ]
    max_groups = int(limits.get("max_groups") or 0)
    max_posts = int(limits.get("max_posts") or 0)
    daily = int(limits.get("daily_limit") or 0)
    lines.append(
        f"• Guruhlar: {limits.get('used_groups', 0)}/{max_groups or '∞'}"
        if max_groups
        else "• Guruhlar: cheksiz"
    )
    lines.append(
        f"• Postlar: {limits.get('used_posts', 0)}/{max_posts or '∞'}"
        if max_posts
        else "• Postlar: cheksiz"
    )
    lines.append(f"• Kunlik yuborish: {daily_left}" if daily else "• Kunlik yuborish: cheksiz")
    hours = (limits.get("active_hours") or "").strip()
    lines.append(f"• Ish vaqti: {hours}" if hours else "• Ish vaqti: 24/7")
    lines.append("")
    lines.append("🚀 Paketni kengaytirish: " + ADMIN_CONTACT_PHONE)
    return "\n".join(lines)


def group_limit_message(max_groups: int, used: int) -> str:
    return GROUPS_LIMIT_REACHED.format(max_groups=max_groups, used=used)


def post_limit_message(max_posts: int, used: int) -> str:
    return POSTS_LIMIT_REACHED.format(max_posts=max_posts, used=used)


def plans_overview() -> str:
    """Yordam matnida ko'rsatiladigan paketlar ro'yxati."""
    lines = []
    for name, definition in PLAN_DEFS.items():
        groups = definition["max_groups"] or "∞"
        posts = definition["max_posts"] or "∞"
        daily = definition["daily_limit"] or "∞"
        lines.append(
            f"{definition['label']} — 💬 {groups} guruh · 📝 {posts} post · "
            f"📤 kuniga {daily}"
        )
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────
# YUBORISH HISOBOTI
# ─────────────────────────────────────────────────────────────────────────
def report_text(
    today_ok: int,
    today_failed: int,
    week_ok: int,
    groups_total: int,
    groups_failed: int,
    next_eta: str,
    last_error: str,
    daily_left: str,
    active_hours: str,
    running: bool,
    expired_users: list | None = None,
    global_today: dict | None = None,
) -> str:
    lines = [
        "📈 YUBORISH HISOBOTI\n",
        f"Bugun: ✅ {today_ok} ta · ❌ {today_failed} ta",
        f"So'nggi 7 kun: ✅ {week_ok} ta",
        f"💬 Guruhlar: {groups_total} ta faol"
        + (f" · ⚠️ {groups_failed} ta guruhda oxirgi urinish xato" if groups_failed else ""),
        f"⏭ Keyingi yuborish: {next_eta}",
    ]
    if last_error:
        lines.append(f"⚠️ Oxirgi xato: {last_error}")
    if daily_left:
        lines.append(f"📤 Kunlik limit: {daily_left}")
    if active_hours:
        lines.append(f"🕒 Ish vaqti: {active_hours}")
    lines.append("")
    lines.append("🟢 Posting ishlamoqda" if running else "🔴 Posting to'xtatilgan")
    if global_today and (global_today.get("ok") or global_today.get("failed")):
        ok_today = int(global_today.get("ok") or 0)
        failed_today = int(global_today.get("failed") or 0)
        rate = global_today.get("success_rate")
        lines += [
            "",
            "🌍 Butun bot bo'yicha bugun: "
            f"✅ {ok_today} ta · ❌ {failed_today} ta"
            + (f" ({float(rate):.0f}% muvaffaqiyat)" if rate is not None else ""),
        ]
    if expired_users:
        lines += [
            "",
            f"⛔ Muddati tugagan akkauntlar: {len(expired_users)} ta. "
            "Yana 30 kun ishlatishni xohlasangiz admin bilan bog'laning: "
            f"{ADMIN_CONTACT_PHONE}",
        ]
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────
# /help — QISQA YO'RIQNOMA
# ─────────────────────────────────────────────────────────────────────────
HELP_TEXT = (
    "🤖 AVTOBOT — QISQA YO'RIQNOMA\n\n"
    "Bot sizning Telegram akkauntingiz orqali reklama e'lonlaringizni "
    "guruhlariga avtomatik joylashtiradi.\n\n"
    "4 QADAM:\n"
    "1️⃣ 🔍 Guruhlarni topish — bot ulangan akkauntingizdagi yozish "
    "huquqingiz bor guruhlarni o'zi topib qo'shadi. Keraksizlarini ➖ Guruh "
    "o'chirish bilan olib tashlang.\n"
    f"2️⃣ ➕ Post qo'shish — matn, rasm yoki {MAX_ALBUM_FILES} "
    "tagacha rasmni albom qilib yuboring.\n"
    "3️⃣ ⏱ Posting oralig'i — nechada bir yuborilsin (daqiqada, masalan 5 yoki 30).\n"
    "4️⃣ ▶️ Start — shundan so'ng e'lonlar navbat bilan guruhlarga chiqadi.\n\n"
    "💬 Guruhlar — o'z guruhlaringizni ko'rish va o'chirish.\n"
    "👥 Referal — do'stingizni taklif qiling: har bir faol do'st "
    f"+{REFERRAL_BONUS_DAYS} kun tarif.\n\n"
    "⚠️ Muhim:\n"
    "• Bot guruhga o'zi kirmaydi — avval akkauntingiz a'zo bo'lsin.\n"
    "• Juda tez oraliq + ko'p guruh Telegram tomonidan cheklovga olib keladi; "
    "kunlik limit va tungi tanaffus sizni himoya qiladi.\n"
    "• Sessiyangiz faqat shifrlangan holda saqlanadi, hech kimga ko'rsatilmaydi.\n\n"
    f"📱 Yordam: {ADMIN_CONTACT_PHONE}"
)

WELCOME_GUIDE = (
    "👋 Xush kelibsiz! 30 soniyada tayyor bo'lasiz:\n\n"
    "1️⃣ 🔍 Guruhlarni topish — bot guruhlaringizni avtomatik qo'shadi\n"
    "2️⃣ ➕ Post qo'shish — e'loningizni yuboring (bir nechta rasm ham bo'ladi)\n"
    "3️⃣ ▶️ Start — e'lonlar navbat bilan chiqadi\n\n"
    "Istalgan payt 📊 Status yoki /help deb yozing."
)


# ─────────────────────────────────────────────────────────────────────────
# KO'RINISH VA SINOVDAN YUBORISH
# ─────────────────────────────────────────────────────────────────────────
def preview_sent_text(kind: str) -> str:
    labels = {
        "text": "📝 matnli post",
        "media": "🖼 media + matn",
        "album": f"🖼 albom ({MAX_ALBUM_FILES} tagacha rasm)",
        "fallback": "⚠️ media yuborilmadi — faqat matn ko'rsatildi",
    }
    return (
        "👁 KO'RINISH yuborildi\n\n"
        f"Post turi: {labels.get(kind, kind)}\n\n"
        "ℹ️ Bu xabar faqat sizga keldi — hech qaysi guruhga chiqmadi.\n"
        "Guruhda barcha rasmlar va matn BITTA albom bo'lib chiqadi."
    )


def link_preview_changed(enabled: bool) -> str:
    return (
        "🔗 Link preview "
        + ("yoqildi — havoladan keyin kartochka ko'rinadi."
           if enabled
           else "o'chirildi — faqat matn ko'rinadi.")
    )


ASK_TEST_PICK = (
    "🧪 SINOVDAN YUBORISH\n\n"
    "Avval postni tanlang — keyin bitta guruhni tanlaysiz.\n"
    "ℹ️ Bu postingni ishga tushirmaydi: faqat TANLANGAN guruhga bir marta "
    "yuboriladi."
)


def ask_test_group() -> str:
    return (
        "🧪 Qaysi guruhga sinovdan yuborilsin?\n\n"
        "⚠️ E'lon o'sha guruhda HAMMA ko'rishi uchun chiqadi.\n"
        "O'z guruhingiz yoki test uchun qulay guruhni tanlang."
    )


def test_send_ask(group: str, preview: str) -> str:
    return (
        "🧪 SINOVDAN YUBORISH TASDIQI\n\n"
        f"📛 Guruh: {group}\n"
        f"📝 Post: {preview}\n\n"
        "Bu e'lon guruhda ko'rinadigan bo'ladi. Davom etamizmi?"
    )


def status_next_step(groups: int, posts: int) -> str:
    """Bo'sh status uchun yo'riqnoma — keyingi qadamni aniq ko'rsatadi."""
    if not groups and not posts:
        return (
            "👇 Boshlash uchun:\n"
            "1️⃣ 🔍 Guruhlarni topish — bot guruhlaringizni avtomatik qo'shadi\n"
            "2️⃣ ➕ Post qo'shish\n"
            "3️⃣ ▶️ Start"
        )
    if not groups:
        return "👇 Keyingi qadam: 🔍 «Guruhlarni topish» tugmasini bosing"
    if not posts:
        return "👇 Keyingi qadam: ➕ «Post qo'shish» tugmasini bosing"
    return ""


# ─────────────────────────────────────────────────────────────────────────
# JAMOALAR (TEAMS) — jamoa admini va uning foydalanuvchilari
# ─────────────────────────────────────────────────────────────────────────
TEAM_PICK_TITLE = (
    "🎯 JAMOA TANLANG\n\n"
    "Jamoa — bir nechta foydalanuvchining bitta guruhi. Jamoa "
    "administratori sizga tarif (muddat) beradi va tasdiqlaydi.\n\n"
    "🔎 Taklif havolasi bilan kelgan bo'lsangiz — jamoangiz allaqachon "
    "tanlangan, bu oyna umuman chiqmaydi.\n\n"
    "👥 Guruh bilan ishlash uchun — jamoani tanlang.\n"
    "🙋 Jamoasiz ishlash uchun — «Jamoasiz davom etish» tugmasini bosing."
)

TEAM_PICK_EMPTY = (
    "😔 Hozircha mavjud jamoa yo'q.\n\n"
    "📱 Yordam uchun admin bilan bog'laning."
)

TEAM_PICK_SKIPPED = (
    "🙋 Jamoasiz davom etasiz.\n\n"
    "Ro'yxatdan o'tish uchun quyidagi qadamlarni bajarib o'ting."
)

TEAM_PICK_FULL = (
    "🚫 Bu jamoada joy to'ldi.\n\n"
    "Boshqa jamoani tanlang yoki admin bilan bog'laning."
)

TEAM_PICK_PAGE = (
    "🎯 JAMOA TANLANG\n\n"
    "Ro'yxatdan o'tish uchun jamoangizni tanlang:\n"
    "Jamoa egasi sizga tarif (muddat) beradi.\n\n"
    "📄 Sahifa {page}/{pages}"
)

TEAM_SELECTED = (
    "✅ Jamoa tanlandi: {name}\n\n"
    "⏳ Endi ro'yxatdan o'tishni davom ettiring — admin tasdiqlagach bot "
    "ishga tushadi."
)

TEAM_PENDING_APPROVAL = (
    "⏳ Jamoa admini sizni tasdiqlashni kutilmoqda.\n\n"
    "📋 Jamoa: {name}\n"
    "Tasdiqlanach botdan foydalanib bo'lmaydi."
)

# Jamoa a'zosi — tasdiqlash jamoa adminida, uning telefon raqami bilan.
TEAM_PENDING_APPROVAL_CONTACT = (
    "⏳ Jamoa admini sizni tasdiqlashni kutilmoqda.\n\n"
    "📋 Jamoa: {name}\n"
    "Tasdiqlanach botdan foydalanib bo'lmaydi.\n\n"
    "📞 Tezroq tasdiqlanish uchun jamoa adminingiz: {contact}"
)

TEAM_APPROVED = (
    "✅ Jamoa admini sizni tasdiqladi!\n\n"
    "📋 Jamoa: {name}\n"
    "📅 Muddat: {expires}\n\n"
    "Endi botdan to'liq foydalanishingiz mumkin."
)

TEAM_ADMIN_REGISTERED = (
    "✅ Jamoangiz yaratildi!\n\n"
    "📋 Jamoa: {name}\n"
    "👥 Sig'im: {max_users} ta foydalanuvchi\n"
    "📅 Muddat: {expires}\n\n"
    "📤 Do'stlaringizni qo'shish uchun ikkita yo'l bor:\n\n"
    "1️⃣ Telefon raqam qo'shish — «👥 Jamoam» → «➕ Do'st qo'shish».\n"
    "   Do'st ro'yxatdan o'tganda avtomatik sizning jamoangizga birikadi.\n\n"
    "2️⃣ Havola yuborish — pastdagi havolani do'stlaringizga yuboring.\n"
    "   Ular shu havoladan kirsa ham, avtomatik sizning jamoangizga "
    "birikadi.\n\n"
    "🔗 Jamoa havolasi:\n{link}\n\n"
    "Har bir do'stni tasdiqlash va muddat berish sizning vazifangiz "
    "(maksimal 60 kun).\n\n"
    "Boshqarish uchun «👥 Jamoam» tugmasini bosing."
)

TEAM_ADMIN_ASK_SIZE = (
    "👑 JAMOA ADMINI\n\n"
    "🔢 Jamoangizda qancha foydalanuvchi bo'ladi?\n\n"
    "Raqam kiriting (masalan: 5).\n"
    "Super admin keyinroq bu raqamni oshira yoki kamaytira oladi."
)

TEAM_ADMIN_SIZE_INVALID = (
    "❌ Iltimos raqam kiriting (masalan: 5).\n\n"
    "Minimal {min_users} ta foydalanuvchi."
)

TEAM_ADMIN_ASK_NAME = (
    "📋 Jamoa nomini kiriting:\n\n"
    "Masalan: Avtoelon Toshkent\n\n"
    "Bu nom foydalanuvchilarga ko'rinadi."
)

TEAM_ADMIN_NAME_INVALID = (
    "❌ Jamoa nomi 2–40 ta belgidan iborat bo'lishi kerak."
)

TEAM_ADMIN_NAME_TAKEN = (
    "❌ Bu nom sizning boshqa jamoangizda allaqachon bor.\n\n"
    "Boshqa nom kiriting."
)

TEAM_ADMIN_MENU = (
    "👥 JAMOA ADMINI PANELI\n\n"
    "📋 Jamoa: {name}\n"
    "👥 Foydalanuvchilar: {members}/{limit}\n"
    "📅 Muddat: {expires}\n\n"
    "Kerakli bo'limni tanlang:"
)

TEAM_ADMIN_NO_TEAM = (
    "😔 Sizning jamoangiz hali yaratilmagan.\n\n"
    "Jamoangizni o'zingiz shakllantiring — nomini va sig'imini kiriting."
)

# Super admin tayyorlagan admin uchun (jamoa avtomatik yaratilgan holat).
TEAM_ADMIN_CREATED_NOTICE = (
    "✅ Siz uchun jamoa tayyorlandi.\n\n"
    "👥 <b>{name}</b>\n"
    "👤 Sig'imi: {limit}\n\n"
    "Endi jamoangizga do'stlarni telefon orqali qo'sha olasiz."
)

# ── Oddiy jamoa a'zosi uchun (jamoadan chiqish) ──
TEAM_MEMBER_INFO = (
    "👥 <b>{name}</b>\n\n"
    "Siz ushbu jamoaga biriktirilgansiz.\n"
    "📅 Muddat: {expires}\n\n"
    "ℹ️ Muddatni jamoa administratori beradi. Uni faqat super admin "
    "o'zgartirishi mumkin.\n\n"
    "🚪 Jamoadan chiqsangiz — berilgan muddat ham tugaydi."
)

TEAM_MEMBER_LEAVE_CONFIRM = (
    "🚪 <b>Jamoadan chiqish</b>\n\n"
    "Siz <b>{name}</b> jamoasidan chiqmoqchisiz.\n\n"
    "⚠️ Jamoa administratori bergan muddat ham tugaydi va siz botning "
    "imkoniyatlaridan foydalanishni to'xtatasiz.\n\n"
    "Chiqishni tasdiqlaysizmi?"
)

TEAM_MEMBER_LEFT = (
    "✅ Siz <b>{name}</b> jamoasidan chiqdingiz.\n\n"
    "📅 Jamoa muddati tugadi.\n"
    "ℹ️ Yana foydalanish uchun super admin bilan bog'laning."
)

TEAM_MEMBER_LEAVE_CANCELLED = "ℹ️ Chiqish bekor qilindi."

# ── Do'st qo'shish (telefon raqam bilan) ──
TEAM_ADD_FRIEND_ASK = (
    "➕ <b>Do'st qo'shish</b>\n\n"
    "Do'stingizning <b>telefon raqamini</b> yozing.\n\n"
    "📱 Format: <code>+998123456789</code>\n\n"
    "Shu raqam bilan ro'yxatdan o'tsa — u avtomatik sizning jamoangizga "
    "biriktiriladi va siz tasdiqlaysiz."
)

TEAM_ADD_FRIEND_INVALID = (
    "❌ Telefon raqam noto'g'ri.\n\n"
    "📱 To'g'ri format: <code>+998123456789</code>\n\n"
    "Qayta urinib ko'ring."
)

TEAM_ADD_FRIEND_DONE = (
    "✅ Do'st qo'shildi!\n\n"
    "📱 {phone}\n"
    "📋 Jamoa: {team}\n\n"
    "Endi do'stingizga ushbu havolani yuboring:\n"
    "{link}\n\n"
    "Shu havoladan kirsa — u avtomatik sizning jamoangizga biriktiriladi "
    "va siz tasdiqlaysiz."
)

TEAM_ADD_FRIEND_DONE = (
    "✅ Do'st qo'shildi!\n\n"
    "📱 {phone}\n"
    "📋 Jamoa: {team}\n\n"
    "📤 Do'stingizga yuboring:\n"
    "🔗 Jamoa havolasi: {link}\n\n"
    "Foydalanuvchi avtomatik sizning jamoangizga biriktiriladi va siz "
    "tasdiqlaysiz."
)

TEAM_ADMIN_RENAME_ASK = (
    "✏️ Jamoangizning yangi nomini kiriting:\n\n"
    "Masalan: Avtoelon Toshkent\n\n"
    "Bu nom foydalanuvchilarga va a'zolarizga ko'rinadi."
)

TEAM_ADMIN_RENAME_INVALID = (
    "❌ Jamoa nomi 2–40 ta belgidan iborat bo'lishi kerak."
)

TEAM_ADMIN_RENAME_TAKEN = (
    "❌ Bu nom sizning boshqa jamoangizda allaqachon bor.\n\n"
    "Boshqa nom kiriting."
)

TEAM_ADMIN_RENAME_DONE = (
    "✅ Jamoa nomi yangilandi:\n\n📋 {name}"
)

TEAM_ADMIN_RENAME_NO_TEAM = (
    "🚫 Sizning jamoangiz topilmadi — avval jamoa yarating."
)

ADMIN_TEAMBIND_CHOOSE = (
    "👥 Foydalanuvchini qaysi jamoaga biriktiramiz?\n\n"
    "Jamoa admini a'zoni tasdiqlaydi — siz faqat yo'naltirasiz."
)

ADMIN_TEAMBIND_NO_ADMINS = (
    "👑 Hozircha jamoa admini yo'q.\n\n"
    "Avval «👑 Jamoa adminlari» bo'limidan jamoa adminini tayyorlang."
)

ADMIN_TEAMBIND_DONE = (
    "✅ Foydalanuvchi jamoaga yo'naltirildi.\n\n"
    "👤 {name}\n"
    "📋 Jamoa: {team}\n\n"
    "ℹ️ Endi **jamoa admini** uni tasdiqlashi kerak — ariza unga yuborildi."
)

ADMIN_TEAMBIND_ALREADY = (
    "ℹ️ Bu foydalanuvchi allaqachon jamoaga biriktirilgan.\n\n"
    "📋 Jamoa: {team}"
)

ADMIN_TEAMBIND_NO_SLOT = (
    "🚫 {team} jamoasi sig'imi to'lgan.\n\n"
    "Super admin limitni oshirishi kerak."
)

TEAM_ADD_FRIEND_EXISTS = (
    "ℹ️ Bu raqam allaqachon qo'shilgan:\n\n"
    "📱 {phone}\n"
    "📋 Jamoa: {team}\n\n"
    "Uni taklif qilib yuboring — ro'yxatdan o'tganda avtomatik "
    "biriktiriladi."
)

TEAM_INVITES_EMPTY = "📋 Hali do'st qo'shmadingiz."

TEAM_INVITES_TEXT = (
    "📋 <b>Qo'shilgan do'stlar</b> ({total} ta)\n\n"
    "⏳ — ro'yxatdan o'tmagan | ✅ — jamoaga biriktirilgan\n\n"
    "Ularga havolani yuboring — ular avtomatik sizning jamoangizga "
    "kiradi."
)

# ── Super admin: yangi jamoa admini qo'shish ──
ADMIN_ADD_ADMIN_ASK = (
    "👑 <b>Yangi jamoa admini qo'shish</b>\n\n"
    "Yangi adminning <b>telefon raqamini</b> yozing.\n\n"
    "📱 Format: <code>+998123456789</code>\n\n"
    "U shu raqam bilan ro'yxatdan o'tsa — avtomatik jamoa admini "
    "bo'ladi."
)

ADMIN_ADD_ADMIN_INVALID = (
    "❌ Telefon raqam noto'g'ri.\n\n"
    "📱 To'g'ri format: <code>+998123456789</code>\n\n"
    "Qayta urinib ko'ring."
)

ADMIN_ADD_ADMIN_DONE = (
    "✅ Admin qo'shildi!\n\n"
    "📱 {phone}\n\n"
    "U ro'yxatdan o'tsa — avtomatik jamoa admini bo'ladi.\n"
    "Uni jamoa yaratish uchun yuboring."
)

ADMIN_ADD_ADMIN_ALREADY = (
    "ℹ️ Bu raqam allaqachon ro'yxatdan o'tgan:\n\n"
    "📱 {phone}\n"
    "👤 Ism: {name}\n\n"
    "Uni jamoa admini qilish uchun quyidagi tugmalardan foydalaning."
)



TEAM_ADMIN_MEMBERS = (
    "👥 JAMOA A'ZOLARI ({total} ta)\n\n"
    "Har bir a'zoga tarif (muddat) berish uchun tanlang:\n\n"
    "🟢 — faol | ⚪ — to'xtatilgan | ⏳ — tasdiq kutilmoqda"
)

TEAM_ADMIN_EMPTY = "👥 Jamoada hali foydalanuvchi yo'q."

TEAM_ADMIN_GIVE_TERM = (
    "📅 Muddat berish\n\n"
    "👤 Foydalanuvchi: {name}\n"
    "🆔 {uid}\n\n"
    "Yangi muddatni (kun) tanlang:"
)

TEAM_ADMIN_TERM_SET = (
    "✅ Muddat berildi: {name}\n\n"
    "📅 Yangi muddat: {expires}\n"
    "📋 Jamoa: {team}"
)

TEAM_ADMIN_MEMBER_INFO = (
    "👤 {name}\n\n"
    "🆔 {uid}\n"
    "📋 Jamoa: {team}\n"
    "📅 Muddat: {expires}\n"
    "🟢 Holat: {status}\n\n"
    "Kerakli amalni tanlang:"
)

TEAM_ADMIN_STATS = (
    "📊 JAMOA STATISTIKASI\n\n"
    "👥 Foydalanuvchilar: {total} ta\n"
    "🟢 Faol: {running} ta\n"
    "⏳ Tasdiq kutilmoqda: {waiting} ta\n"
    "🚫 Bloklangan: {blocked} ta\n"
    "💬 Jami guruhlar: {groups} ta\n"
    "📝 Jami postlar: {posts} ta"
)

TEAM_ADMIN_MESSAGE = (
    "📨 Jamoangizga xabar yuboring:\n\n"
    "Matnni yuboring."
)

TEAM_ADMIN_MESSAGE_SENT = (
    "✅ Xabar {count} ta foydalanuvchiga yuborildi."
)

TEAM_ADMIN_LIMIT_NOTE = (
    "ℹ️ Jamoa sig'imi {limit} ta foydalanuvchi bilan cheklangan.\n"
    "Ko'proq foydalanuvchi qo'shish uchun super admin bilan bog'laning."
)

TEAM_ADMIN_EXPIRED = (
    "⌛ Jamoangizning muddati tugadi.\n\n"
    "📅 Muddati: {expires}\n\n"
    "Muddatni uzaytirish uchun super admin bilan bog'laning."
)

TEAM_ADMIN_EXPIRED_SHORT = "⌛ Muddattingiz tugagan — jamoa vaqtincha to'xtatilgan."


def team_pick_text(teams: list[dict], page: int = 0, page_size: int = 10) -> str:
    """Jamoalar ro'yxati matni (sahifalash bilan)."""
    if not teams:
        return TEAM_PICK_EMPTY
    total_pages = max(1, (len(teams) + page_size - 1) // page_size)
    page = min(max(0, page), total_pages - 1)
    start = page * page_size
    window = teams[start : start + page_size]
    lines = [
        "🎯 JAMOA TANLANG",
        "",
        "Jamoa — bir nechta foydalanuvchining bitta guruhi.",
        "Jamoa administratori sizga tarif (muddat) beradi va tasdiqlaydi.",
        "",
    ]
    for team in window:
        name = team.get("name") or "Noma'lum"
        limit = int(team.get("max_users") or 0)
        lines.append(f"• {name}" + (f" (joy: {limit})" if limit else ""))
    lines.append("")
    lines.append(f"📄 Sahifa {page + 1}/{total_pages}")
    return "\n".join(lines)


def team_admin_menu_text(
    team: dict | None,
    members: int = 0,
    expires: str = "—",
) -> str:
    """Jamoa admini paneli asosiy matni."""
    if not team:
        return TEAM_ADMIN_NO_TEAM
    limit = int(team.get("max_users") or 0)
    limit_text = f"{limit} ta" if limit else "cheksiz"
    return TEAM_ADMIN_MENU.format(
        name=team.get("name") or "Noma'lum",
        members=members,
        limit=limit_text,
        expires=expires,
    )


def team_members_text(members: list[dict]) -> str:
    """Jamoa a'zolari ro'yxati matni."""
    if not members:
        return TEAM_ADMIN_EMPTY
    lines = [f"👥 JAMOA A'ZOLARI ({len(members)} ta)", ""]
    expired_count = 0
    for user in members:
        if user.get("awaiting_approval"):
            icon = "⏳"
        elif user.get("is_blocked"):
            icon = "🚫"
        elif member_expired(user):
            icon = "⌛"
            expired_count += 1
        elif user.get("running"):
            icon = "🟢"
        else:
            icon = "⚪"
        name = user.get("name") or "Noma'lum"
        lines.append(f"{icon} {name}")
    lines.append("")
    lines.append(
        "🟢 — faol | ⚪ — to'xtatilgan | ⏳ — tasdiq kutilmoqda | "
        "⌛ — muddati tugagan | 🚫 — bloklangan"
    )
    if expired_count:
        lines.append("")
        lines.append(
            f"⌛ {expired_count} ta a'zoning muddati tugagan — ularga muddat "
            "berish uchun tanlang."
        )
    lines.append("")
    lines.append("Tarif berish uchun a'zoni tanlang:")
    return "\n".join(lines)


def member_expired(user: dict) -> bool:
    """A'zoning tarif muddati tugaganmi."""
    expires = user.get("tariff_expires_at")
    if not expires:
        return False
    from core.utils import is_expired

    return is_expired(expires)


# ─────────────────────────────────────────────────────────────────────────
# 🔍 TEKSHIRUV (PR #54) — foydalanuvchi holatini mustaqil tekshirish
# ─────────────────────────────────────────────────────────────────────────
BTN_CHECK = "🔍 Tekshiruv"

CHECK_HEADER = "🔍 <b>TEKSHIRUV</b>\n"

CHECK_BOT_OK = "✅ Bot ishlayapti"
CHECK_BOT_BAD = "❌ Bot javob bermayapti"

CHECK_SESSION_OK = "✅ Telegram akkauntingiz ulangan"
CHECK_SESSION_MISSING = "❌ Telegram sessiyangiz yo'q"
CHECK_SESSION_INVALID = (
    "❌ Telegram sessiyangiz yaroqsiz (bekor qilingan yoki boshqa akkaunt)\n"
    "   💡 Qaytadan 🔑 Login qiling"
)
CHECK_SESSION_BANNED = (
    "❌ Telegram akkauntingiz bloklangan\n"
    "   💡 Admin bilan bog'laning — akkauntni tiklash kerak"
)
CHECK_SESSION_SPAM = (
    "🚫 Telegram akkauntingiz spam cheklovida\n"
    "   💡 @SpamBot orqali holatni tekshiring va shikoyat qiling"
)
CHECK_SESSION_FLOOD = (
    "⏳ Telegram vaqtincha javob bermayapti (FloodWait)\n"
    "   💡 Bir necha daqiqadan keyin qayta tekshiring"
)
CHECK_SESSION_BUSY = "⏳ Tizim band — bir oz kuting va qayta urinib ko'ring"
CHECK_SESSION_ERROR = "❌ Sessiyani tekshirib bo'lmadi"

CHECK_POSTS_OK = "✅ Xabarlar: {count} ta"
CHECK_POSTS_NONE = "⚠️ Xabar yo'q — e'lon yuborish uchun post qo'shing"
CHECK_GROUPS_OK = "✅ Guruhlar: {count} ta"
CHECK_GROUPS_NONE = "⚠️ Guruh yo'q — «🔍 Guruhlarni topish» orqali qo'shing"
CHECK_INTERVAL = "✅ Interval: {interval} daqiqa"

CHECK_GROUPS_HEADER = "\n⚠️ <b>{count} ta guruhga yozib bo'lmaydi:</b>"
CHECK_GROUP_LINE = "   • {title} — {reason}"
CHECK_GROUPS_TIMEOUT = (
    "\n⚠️ Guruhlar tekshirilmadi (Telegram sekin javob berdi). "
    "Keyinroq qayta tekshiring."
)
CHECK_GROUPS_SKIPPED = (
    "\nℹ️ Guruhlar tekshirilmadi (Telegram bilan bog'lanib bo'lmadi)."
)

CHECK_ALL_OK = (
    "\n✅ Hammasi joyida. E'lon yuborish tayyor."
)
CHECK_HINT = (
    "\n💡 Muammoli guruhni «💬 Guruhlar» oynasidan 🗑 bilan o'chirib, "
    "qayta qo'shing."
)
CHECK_LAST_ERROR = (
    "\n⚠️ <b>So'nggi yuborish xatosi</b> ({when}):\n"
    "   {error}"
)
CHECK_SAFE_NOTE = (
    "\n\n<i>ℹ️ Tekshiruv hech narsa yubormadi — faqat o'qidi.</i>"
)

# ── Start'ni aqlli qilish: aniq xato sabablari ──
START_ERR_BANNED = (
    "🚫 Telegram akkauntingiz bloklangan.\n\n"
    "💡 Admin bilan bog'laning — akkauntni tiklash kerak."
)
START_ERR_SPAM = (
    "🚫 Telegram akkauntingiz spam cheklovida.\n\n"
    "💡 @SpamBot orqali holatni tekshiring va shikoyat qiling.\n"
    "   Cheklov olib tashlangach e'lon yuborish tiklanadi."
)
START_ERR_FLOOD = (
    "⏳ Telegram vaqtincha javob bermayapti (FloodWait).\n\n"
    "💡 Sessiya saqlandi. Bir necha daqiqadan keyin Start'ni qayta bosing."
)
