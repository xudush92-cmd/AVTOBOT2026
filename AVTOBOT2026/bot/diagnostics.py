"""🔍 Tekshiruv — foydalanuvchi holatini mustaqil tekshirish oynasi.

⚠️ **Xavfsizlik (eng muhim qoida):**

Bu modul **hech qanday xabar yubormaydi** va **hech qanday holatni
o'zgartirmaydi**:

* Telegram'ga xabar yuborilmaydi — faqat **o'qish** so'rovlari
  (``get_me``, ``get_permissions``);
* ``running`` belgisi tegilmaydi;
* post navbati, interval, guruhlar, postlar — **o'zgarmaydi**;
* foydalanuvchining Telegram akkauntiga **ta'sir qilinmaydi**
  (bloklanish xavfi yo'q).

Tekshiruv faqat foydalanuvchi **o'zi** «🔍 Tekshiruv» tugmasini
bosgan paytda ishlaydi — avtomatik emas.

Tekshiriladigan holatlar:

1. **Bot ishlayapti** — health server javob beradimi;
2. **Sessiya** — Telegram akkauntiga ulanish mumkinmi
   (``get_me`` — haqiqiy so'rov, faqat o'qish);
3. **Xabarlar** — bazada qancha xabar bor;
4. **Interval** — hozirgi sozlama;
5. **Guruhlar** — har biriga yozish huquqi bormi
   (``get_permissions`` — o'qish, xabar yubormaydi).
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from dataclasses import dataclass, field

from core.logger import log

# Guruhlarni tekshirishda bitta guruhga beriladigan vaqt (soniya).
GROUP_CHECK_TIMEOUT_S = 12

# Barcha guruhlarni tekshirishning umumiy chegarasi (soniya).
# Juda ko'p guruh bo'lsa foydalanuvchi uzoq kutmasin.
GROUPS_CHECK_TOTAL_TIMEOUT_S = 90

# Bir vaqtda tekshiriladigan guruhlar soni.
GROUPS_CHECK_CONCURRENCY = 5


@dataclass
class CheckResult:
    """Tekshiruv natijasi — bir foydalanuvchi uchun."""

    session_ok: bool = False
    session_note: str = ""
    """Sessiya holati uchun qisqa izoh (masalan, telefon raqami)."""

    session_error: str = ""
    """Sessiya xatosi turi.

    ``invalid`` / ``banned`` / ``spam`` / ``flood`` / ``busy`` / ``error``
    """

    posts_count: int = 0
    groups_count: int = 0
    interval: int = 0

    group_errors: list[tuple[str, str]] = field(default_factory=list)
    """Muammoli guruhlar: ``(guruh nomi, sabab)``."""

    last_send_error: str = ""
    """Oxirgi muvaffaqiyatsiz yuborish xatosi (bo'sh bo'lsa muammo yo'q)."""

    last_send_error_at: float = 0.0
    """Oxirgi xatoning yuzaga kelgan vaqti (Unix timestamp)."""

    groups_checked: bool = False
    """Guruhlar haqiqatan tekshirildimi (Telegram'dan so'rov yuborildimi)."""

    groups_timeout: bool = False
    """Guruhlar tekshiruvi vaqt chegarasiga tegdi."""

    bot_ok: bool = True
    """Bot o'zi ishlayaptimi (health javobi)."""

    def has_problems(self) -> bool:
        """Muammo bormi (foydalanuvchiga ogohlantirish kerakmi).

        ⚠️ **Aniqlik:** so'nggi yuborish xatosi ham muammo hisoblanadi.
        Aks holda foydalanuvchiga «Hammasi joyida» degan **yolg'on**
        xabar berilardi.
        """
        return bool(
            self.session_error or self.group_errors or self.last_send_error
        )


def session_error_of(exc: BaseException) -> str:
    """Xatodan sessiya holatini aniqlaydi.

    Qaytaradi: ``invalid`` / ``banned`` / ``spam`` / ``flood`` / ``busy``
    / ``error``.

    ⚠️ **Aniqlik:** tur faqat **Telethon aniq xato turi** bo'lganda
    qo'yiladi. Noma'lum xato uchun ``error`` qaytariladi — hech qachon
    "spam" yoki "bloklangan" **dedik** bo'lmaydi. Bu foydalanuvchiga
    yolg'on xabar berishning oldini oladi.
    """
    # Telethon xatolari turi bo'yicha tekshiriladi (nomi bilan ham,
    # sinxron import muammosi bo'lmasligi uchun).
    name = type(exc).__name__
    if name in ("UserDeactivatedBanError", "UserDeactivatedError"):
        return "banned"
    # ⚠️ Spam ro'yxatiga tushgan akkaunt. Telethon o'zi aytadi:
    # "You're spamreported, you can't create channels or chats."
    # Bu akkaunt darajasidagi cheklov — guruh bloklashidan farqli.
    if name in ("UserRestrictedError",):
        return "spam"
    if name in ("AuthKeyUnregisteredError", "SessionInvalidError"):
        return "invalid"
    if name in ("FloodWaitError",):
        return "flood"
    if name in ("PoolBusyError",):
        return "busy"
    if name in ("AuthKeyError",):
        return "invalid"
    return "error"


async def check_bot_alive() -> bool:
    """Bot o'zi ishlayaptimi — health server orqali.

    Health server — lokal HTTP endpoint. So'rov **faqat o'qish** va
    Telegram'ga tegmaydi.

    ``aiohttp`` ishlatiladi (Telegram kutubxonasi ham shuni ishlatadi) —
    yangi paket qo'shish kerak emas.

    Returns: ``True`` — bot javob berdi; ``False`` — javob bermadi
    (yoki health server umuman yo'q).
    """
    try:
        import aiohttp

        from config.config import HEALTH_HOST, HEALTH_PORT

        # Health server localhost'da ishlaydi (HEALTH_HOST = 0.0.0.0).
        host = "127.0.0.1" if HEALTH_HOST in ("0.0.0.0", "::") else HEALTH_HOST
        url = f"http://{host}:{HEALTH_PORT}/health"

        timeout = aiohttp.ClientTimeout(total=5.0)
        async with (
            aiohttp.ClientSession(timeout=timeout) as session,
            session.get(url) as resp,
        ):
            return resp.status == 200
    except Exception:  # noqa: BLE001 — tekshiruv hech qachon uzilmasin
        return False


async def check_session(uid: int, session_str: str) -> tuple[bool, str, str]:
    """Telegram sessiyasini tekshiradi — **faqat o'qish**.

    ``get_me`` chaqiriladi: bu akkauntni tekshirish, hech qanday xabar
    yubormaydi va akkauntga ta'sir qilmaydi.

    Returns: ``(ok, note, error)``:
    * ``ok`` — sessiya ishlaydi;
    * ``note`` — qisqa izoh (telefon raqami yoki xabar);
    * ``error`` — xato turi (bo'sh bo'lsa muammo yo'q).
    """
    from worker.worker import client_pool

    # Sessiya yo'q bo'lsa — bu alohida holat (client_pool band emas).
    if not session_str:
        return False, "", "invalid"
    if not client_pool:
        return False, "", "busy"

    try:
        await client_pool.verify_session(uid, session_str)
    except Exception as exc:  # noqa: BLE001 — barcha xatolar aniqlanadi
        error = session_error_of(exc)
        log(
            f"🔍 Tekshiruv: sessiya tekshirilmadi "
            f"(uid={uid}, xato={type(exc).__name__})",
            "warning",
        )
        return False, "", error

    return True, "", ""


async def check_groups(uid: int, groups: list[dict]) -> tuple[list[tuple[str, str]], bool, bool]:
    """Guruhlarning yozish huquqini tekshiradi — **faqat o'qish**.

    ``get_permissions`` chaqiriladi: bu guruhga xabar yubormaydi.

    Returns: ``(muammoli_guruhlar, tekshirildi, vaqt_chezarasi)``.
    """
    from worker.worker import client_pool

    if not groups:
        return [], True, False
    if not client_pool:
        return [], False, False

    user = await _get_user(uid)
    session_str = str(user.get("session") or "") if user else ""
    if not session_str:
        return [], False, False

    client = None
    try:
        client = await client_pool.acquire(uid, session_str)
    except Exception as exc:  # noqa: BLE001
        log(
            f"🔍 Tekshiruv: guruhlar tekshirilmadi (uid={uid}, "
            f"xato={type(exc).__name__})",
            "warning",
        )
        return [], False, False

    try:
        me = await asyncio.wait_for(client.get_me(), timeout=15)
    except Exception as exc:  # noqa: BLE001
        log(
            f"🔍 Tekshiruv: get_me xatosi (uid={uid}, xato={type(exc).__name__})",
            "warning",
        )
        return [], False, False

    errors: list[tuple[str, str]] = []
    semaphore = asyncio.Semaphore(GROUPS_CHECK_CONCURRENCY)
    timeout_hit = False

    async def _check_one(item: dict) -> tuple[str, str] | None:
        nonlocal timeout_hit
        title = str(item.get("title") or item.get("value") or "?")
        value = str(item.get("value") or "")
        async with semaphore:
            try:
                entity = await asyncio.wait_for(
                    client.get_entity(value), timeout=GROUP_CHECK_TIMEOUT_S
                )
            except Exception as exc:  # noqa: BLE001
                name = type(exc).__name__
                if name in ("FloodWaitError",):
                    timeout_hit = True
                    return (title, "Telegram vaqtincha javob bermayapti")
                if name in ("UsernameNotOccupiedError", "UsernameInvalidError"):
                    return (title, "guruh mavjud emas")
                if name in ("ChannelPrivateError", "PeerIdInvalidError"):
                    return (title, "guruh topilmadi yoki yopiq")
                return (title, "tekshirib bo'lmadi")

            try:
                permissions = await asyncio.wait_for(
                    client.get_permissions(entity, me), timeout=GROUP_CHECK_TIMEOUT_S
                )
            except Exception as exc:  # noqa: BLE001
                name = type(exc).__name__
                if name in ("FloodWaitError",):
                    timeout_hit = True
                    return (title, "Telegram vaqtincha javob bermayapti")
                return (title, "tekshirib bo'lmadi")

            rejection = _posting_rejection(entity, permissions)
            if rejection == "no_write":
                return (title, "yozish huquqi yo'q")
            if rejection == "not_member":
                return (title, "guruhdan chiqib ketgansiz")
            return None

    try:
        results = await asyncio.wait_for(
            asyncio.gather(*(_check_one(item) for item in groups)),
            timeout=GROUPS_CHECK_TOTAL_TIMEOUT_S,
        )
    except TimeoutError:
        timeout_hit = True
        results = []
    except Exception as exc:  # noqa: BLE001
        log(
            f"🔍 Tekshiruv: guruhlar yig'ilishida xato "
            f"(uid={uid}, xato={type(exc).__name__})",
            "warning",
        )
        results = []

    for item in results:
        if item is not None:
            errors.append(item)

    with contextlib.suppress(Exception):
        await client_pool.release(uid)

    return errors, True, timeout_hit


async def _get_user(uid: int) -> dict | None:
    """Foydalanuvchini bazadan oladi."""
    from core import database as db

    return await db.get_user(uid)


def _posting_rejection(entity, permissions) -> str | None:
    """Guruhga yozish mumkinligini tekshiradi.

    Bu — skanerda ishlatiladigan (``bot/groups.py``) xuddi shu qoida.
    Bu yerda nusxa ko'chiriladi, chunki skaner moduli import zanjiri
    bilan bog'liq (``bot.groups`` → ``bot.groups`` → ``bot.groups``).
    """
    if not permissions or bool(getattr(permissions, "has_left", False)):
        return "not_member"

    participant = getattr(permissions, "participant", None)
    participant_rights = getattr(participant, "banned_rights", None)
    if bool(getattr(participant, "left", False)) or bool(
        getattr(participant_rights, "view_messages", False)
    ):
        return "not_member"

    is_creator = bool(getattr(permissions, "is_creator", False))
    is_admin = bool(getattr(permissions, "is_admin", False) or is_creator)
    if bool(getattr(entity, "broadcast", False)):
        can_post = bool(getattr(permissions, "post_messages", False))
        return None if is_creator or can_post else "no_write"

    if is_admin:
        return None

    if getattr(permissions, "send_messages", None) is False:
        return "no_write"
    if bool(getattr(permissions, "is_banned", False)) and not participant_rights:
        return "no_write"
    if any(
        _message_sending_is_banned(rights)
        for rights in (
            participant_rights,
            getattr(entity, "banned_rights", None),
            getattr(entity, "default_banned_rights", None),
        )
    ):
        return "no_write"
    return None


def _message_sending_is_banned(rights) -> bool:
    """``send_messages`` taqiqlanganmi."""
    if rights is None:
        return False
    return bool(getattr(rights, "send_messages", False))


# ─────────────────────────────────────────────────────────────────────────
# FOYALANUVCHIGA KO'RSATISH
# ─────────────────────────────────────────────────────────────────────────
# Yuborish xatolarining foydalanuvchiga tushunarli izohlari.
#
# ⚠️ **Aniqlik qoida:** bu lug'at faqat **aniq ma'lum** holatlarni
# tarjima qiladi. Noma'lum xato uchun **xato nomi o'zi** ko'rsatiladi —
# hech qachon "spam" yoki "bloklangan" **dedik** bo'lmaydi.
_SEND_ERROR_REASONS: dict[str, str] = {
    "UserBannedInChannelError": (
        "guruh sizni bloklagan — u yerga yozib bo'lmaydi"
    ),
    "ChatWriteForbiddenError": (
        "guruhda yozish huquqi yo'q"
    ),
    "ChatGuestSendForbiddenError": (
        "guruhda mehmonlarga yozish taqiqlangan"
    ),
    "ChatRestrictedError": "guruh cheklangan",
    "ChannelPrivateError": "guruh yopiq — bot kirmaydi",
    "PeerIdInvalidError": "guruh mavjud emas yoki bot undan chiqarilgan",
    "UsernameNotOccupiedError": "bunday guruh mavjud emas",
    "UsernameInvalidError": "havola noto'g'ri",
    "UserRestrictedError": "akkauntingiz spam cheklovida",
    "PeerFloodError": "akkauntingizga cheklov qo'yilgan (juda ko'p so'rov)",
    "UserDeactivatedBanError": "akkauntingiz bloklangan",
    "AuthKeyUnregisteredError": "sessiya yaroqsiz",
    "FloodWaitError": "Telegram vaqtincha javob bermayapti",
    "Timeout": "tarmoq javob bermadi (timeout)",
}


def describe_send_error(error: str) -> str:
    """Yuborish xatosini foydalanuvchiga tushunarli qilib beradi.

    Noma'lum xato uchun xato nomi o'zi qaytariladi — hech qachon
    yolg'on tushuntirish berilmaydi.
    """
    name = (error or "").strip()
    if not name:
        return "noma'lum xato"
    # "SlowMode 3304s" kabi maxsus holatlar.
    if name.startswith("SlowMode"):
        return "guruhda sekinlik rejimi (slow mode) — e'lon kechikadi"
    if name.startswith("FloodWait"):
        return "Telegram vaqtincha javob bermayapti (FloodWait)"
    if name.startswith("PeerFlood"):
        return "akkauntingizga cheklov qo'yilgan (juda ko'p so'rov)"
    if name in _SEND_ERROR_REASONS:
        return _SEND_ERROR_REASONS[name]
    return name


def _ago_text(timestamp: float | None) -> str:
    """Sekundlik farqni qisqa matnga aylantiradi ('3 daqiqa oldin')."""
    if not timestamp:
        return "—"
    delta = max(0, int(time.time() - float(timestamp)))
    if delta < 90:
        return f"{delta} soniya oldin"
    if delta < 5400:
        return f"{delta // 60} daqiqa oldin"
    if delta < 172800:
        return f"{delta // 3600} soat oldin"
    return f"{delta // 86400} kun oldin"


def _session_line(result: CheckResult) -> str:
    """Sessiya qatori — matn."""
    from bot import texts as T

    if result.session_error == "invalid":
        return T.CHECK_SESSION_INVALID
    if result.session_error == "banned":
        return T.CHECK_SESSION_BANNED
    if result.session_error == "spam":
        return T.CHECK_SESSION_SPAM
    if result.session_error == "flood":
        return T.CHECK_SESSION_FLOOD
    if result.session_error == "busy":
        return T.CHECK_SESSION_BUSY
    if result.session_error:
        return T.CHECK_SESSION_ERROR
    if result.session_ok:
        return T.CHECK_SESSION_OK
    return T.CHECK_SESSION_MISSING


def format_check_report(result: CheckResult) -> str:
    """Tekshiruv natijasini foydalanuvchiga ko'rsatadigan matn qiladi."""
    from bot import texts as T

    lines = [T.CHECK_HEADER]

    lines.append(
        T.CHECK_BOT_OK if result.bot_ok else T.CHECK_BOT_BAD
    )
    lines.append(_session_line(result))

    if result.posts_count:
        lines.append(T.CHECK_POSTS_OK.format(count=result.posts_count))
    else:
        lines.append(T.CHECK_POSTS_NONE)

    if result.groups_count:
        lines.append(T.CHECK_GROUPS_OK.format(count=result.groups_count))
    else:
        lines.append(T.CHECK_GROUPS_NONE)

    lines.append(T.CHECK_INTERVAL.format(interval=result.interval))

    if result.groups_timeout:
        lines.append(T.CHECK_GROUPS_TIMEOUT)
    elif result.group_errors:
        lines.append(
            T.CHECK_GROUPS_HEADER.format(count=len(result.group_errors))
        )
        for title, reason in result.group_errors[:12]:
            lines.append(T.CHECK_GROUP_LINE.format(title=title, reason=reason))
        if len(result.group_errors) > 12:
            lines.append(f"   • … va yana {len(result.group_errors) - 12} ta")
        lines.append(T.CHECK_HINT)

    # ⚠️ So'nggi yuborish xatosi — yolgonni oldini oladi.
    # Foydalanuvchiga "hammasi joyida" deyishdan oldin tekshiriladi:
    # agar oxirgi urinish muvaffaqiyatsiz bo'lsa, sababi ko'rsatiladi.
    if result.last_send_error:
        lines.append(
            T.CHECK_LAST_ERROR.format(
                error=describe_send_error(result.last_send_error),
                when=_ago_text(result.last_send_error_at),
            )
        )

    if not result.has_problems() and result.session_ok:
        lines.append(T.CHECK_ALL_OK)

    lines.append(T.CHECK_SAFE_NOTE)
    return "\n".join(lines)


async def run_check(uid: int) -> CheckResult:
    """To'liq tekshiruvni bajaradi va natijani qaytaradi.

    ⚠️ **Hech narsani o'zgartirmaydi** — faqat o'qaydi.
    """
    from core import database as db

    result = CheckResult()

    # 0) Bot o'zi ishlayaptimi — health server orqali (faqat o'qish).
    result.bot_ok = await check_bot_alive()

    user = await _get_user(uid)
    if not user:
        return result

    result.posts_count = len(await db.get_posts(uid))
    groups = await db.get_chat_records(uid)
    result.groups_count = len(groups)
    result.interval = int(await db.get_interval(uid) or 0)

    # 0.5) So'nggi yuborish xatosi — **faqat o'qish** (``send_logs`` dan).
    # ⚠️ Bu foydalanuvchiga yolg'on "hammasi joyida" aytmaslik uchun:
    # agar oxirgi urinish muvaffaqiyatsiz bo'lsa, sabab ko'rsatiladi.
    with contextlib.suppress(Exception):
        last_err = await db.last_send_error(uid)
        if last_err:
            result.last_send_error = last_err.get("error", "")
            result.last_send_error_at = float(last_err.get("sent_at") or 0.0)

    # 1) Sessiya — haqiqiy `get_me` (faqat o'qish).
    session_str = str(user.get("session") or "")
    if not session_str:
        result.session_error = "invalid"
        return result

    ok, _note, error = await check_session(uid, session_str)
    result.session_ok = ok
    result.session_error = error
    if not ok:
        # Sessiya ishlamasa — guruhlarni tekshirish ham mumkin emas.
        return result

    # 2) Guruhlar — `get_permissions` (faqat o'qish).
    errors, checked, timeout_hit = await check_groups(uid, groups)
    result.group_errors = errors
    result.groups_checked = checked
    result.groups_timeout = timeout_hit

    return result
