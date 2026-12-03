"""
Posting worker — asosiy sikl.

Har bir foydalanuvchi uchun:
1. Guruhlarni oladi
2. Postlarni oladi (rotation bilan)
3. Har bir guruhga yuboradi
4. Xatolarni kuzatadi
5. Har bir guruhning navbatdagi vaqtini kutadi
"""

from __future__ import annotations

import asyncio
import contextlib
import random
import time

from telethon import TelegramClient
from telethon.errors import (
    AuthKeyUnregisteredError,
    ChannelPrivateError,
    ChatGuestSendForbiddenError,
    ChatRestrictedError,
    ChatWriteForbiddenError,
    FloodWaitError,
    PeerFloodError,
    PeerIdInvalidError,
    SlowModeWaitError,
    UserBannedInChannelError,
    UserDeactivatedBanError,
    UsernameInvalidError,
    UsernameNotOccupiedError,
    UserRestrictedError,
)
from telethon.tl.types import (
    MessageEntityBold,
    MessageEntityBotCommand,
    MessageEntityCashtag,
    MessageEntityCode,
    MessageEntityCustomEmoji,
    MessageEntityEmail,
    MessageEntityHashtag,
    MessageEntityItalic,
    MessageEntityMention,
    MessageEntityMentionName,
    MessageEntityPhone,
    MessageEntityPre,
    MessageEntitySpoiler,
    MessageEntityStrike,
    MessageEntityTextUrl,
    MessageEntityUnderline,
    MessageEntityUrl,
)

from config.config import (
    JITTER_S,
    MAX_ALBUM_FILES,
    MAX_GROUP_FAILS,
    PEER_FLOOD_PAUSE_S,
    REFERRAL_QUALIFY_MIN_SENDS,
    SEND_DELAY_S,
    START_JITTER_S,
    SUPER_ADMIN,
)
from core import database as db
from core.logger import log
from worker.client_pool import ClientPool, PoolBusyError, SessionInvalidError

# ─────────────────────────────────────────────────────────────────────────
# GLOBAL (main.py da o'rnatiladi)
# ─────────────────────────────────────────────────────────────────────────
client_pool: ClientPool | None = None
application = None

# Jarayon butunlay to'xtayotganmi (SIGTERM/SIGINT). Shu bayroq True bo'lsa,
# worker'lar "running" holatini o'zgartirmaydi — shunda yangi process
# ishga tushganda ular avtomatik tiklanadi.
_process_shutting_down = False


def set_process_shutting_down(value: bool = True) -> None:
    """Jarayon to'xtayotganini belgilaydi (main.py dan chaqiriladi)."""
    global _process_shutting_down
    _process_shutting_down = value


def _is_process_shutdown() -> bool:
    """Jarayon to'xtayotgan bo'lsa ``True``."""
    return _process_shutting_down


def set_deps(pool: ClientPool, app) -> None:
    """main.py dan chaqiriladi."""
    global client_pool, application
    client_pool = pool
    application = app


# ─────────────────────────────────────────────────────────────────────────
# ENTITY KONVERTOR (dict → Telethon)
# ─────────────────────────────────────────────────────────────────────────
def dicts_to_entities(items: list[dict]) -> list:
    """JSON'dan Telethon entity'larga."""
    out = []
    for d in items or []:
        t = d.get("type")
        off = int(d.get("offset", 0))
        ln = int(d.get("length", 0))
        try:
            if t == "bold":
                out.append(MessageEntityBold(off, ln))
            elif t == "italic":
                out.append(MessageEntityItalic(off, ln))
            elif t == "underline":
                out.append(MessageEntityUnderline(off, ln))
            elif t == "strikethrough":
                out.append(MessageEntityStrike(off, ln))
            elif t == "spoiler":
                out.append(MessageEntitySpoiler(off, ln))
            elif t == "code":
                out.append(MessageEntityCode(off, ln))
            elif t == "pre":
                out.append(
                    MessageEntityPre(off, ln, language=d.get("language", "") or "")
                )
            elif t == "text_link":
                out.append(MessageEntityTextUrl(off, ln, url=d.get("url", "")))
            elif t == "text_mention":
                uid = d.get("user_id")
                if uid:
                    out.append(MessageEntityMentionName(off, ln, user_id=int(uid)))
            elif t == "url":
                out.append(MessageEntityUrl(off, ln))
            elif t == "mention":
                out.append(MessageEntityMention(off, ln))
            elif t == "hashtag":
                out.append(MessageEntityHashtag(off, ln))
            elif t == "cashtag":
                out.append(MessageEntityCashtag(off, ln))
            elif t == "bot_command":
                out.append(MessageEntityBotCommand(off, ln))
            elif t == "email":
                out.append(MessageEntityEmail(off, ln))
            elif t == "phone_number":
                out.append(MessageEntityPhone(off, ln))
            elif t == "custom_emoji":
                cid = d.get("custom_emoji_id")
                if cid:
                    out.append(MessageEntityCustomEmoji(off, ln, document_id=int(cid)))
        except Exception:
            continue
    return out


# ─────────────────────────────────────────────────────────────────────────
# GURUHNI TOPISH
# ─────────────────────────────────────────────────────────────────────────
async def resolve_chat(client: TelegramClient, chat: str):
    """Saqlangan public URL, private invite yoki ID'dan entity topadi."""
    from bot.groups import resolve_group_entity

    return await resolve_group_entity(client, chat)


# ─────────────────────────────────────────────────────────────────────────
# POST YUBORISH
# ─────────────────────────────────────────────────────────────────────────
def post_media_paths(post: dict) -> list[str]:
    """Postdagi mavjud media fayllar yo'llari (albom tartibi saqlanadi)."""
    import os

    from core.utils import normalize_media

    paths: list[str] = []
    for item in normalize_media(post):
        path = item.get("path")
        if path and os.path.exists(path) and path not in paths:
            paths.append(path)
    return paths


async def send_post(client: TelegramClient, chat: str, post: dict) -> None:
    """Bitta postni bitta guruhga yuboradi (matn, bitta media yoki albom).

    Shablon belgilari ({sana}, {vaqt}, {kun}, {A|B}) har bir yuborishda
    qayta hisoblanadi — shu sabab bir xil post har safar biroz boshqacha
    chiqadi va formatlash buzilmaydi.
    """
    from core.utils import render_template

    text, entities_raw = render_template(
        post.get("text") or "", post.get("entities") or []
    )
    entities = dicts_to_entities(entities_raw)
    target = await resolve_chat(client, chat)

    paths = post_media_paths(post)
    if paths:
        caption = text or None
        if len(paths) > 1:
            # Telethon ro'yxatni BITTA albom qilib yuboradi (10 tagacha).
            await client.send_file(
                entity=target,
                file=paths[:MAX_ALBUM_FILES],
                caption=caption,
                formatting_entities=entities or None,
                supports_streaming=True,
            )
            return
        await client.send_file(
            entity=target,
            file=paths[0],
            caption=caption,
            formatting_entities=entities or None,
            supports_streaming=True,
        )
        return

    if not text.strip():
        # Matn ham, fayl ham yo'q (fayl o'chib ketgan bo'lishi mumkin).
        return

    await client.send_message(
        entity=target,
        message=text,
        formatting_entities=entities or None,
        link_preview=bool(post.get("link_preview", True)),
    )


# ─────────────────────────────────────────────────────────────────────────
# YORDAMCHI — SLEEP YOKI STOP
# ─────────────────────────────────────────────────────────────────────────
async def _maybe_grant_referral_bonus(uid: int) -> None:
    """Birinchi muvaffaqiyatli yuborishdan keyin referal bonusini berish.

    Mukofot faqat HAQIQI foydalanuvchi uchun: kamida 1 ta guruh, 1 ta post va
    REFERRAL_QUALIFY_MIN_SENDS ta muvaffaqiyatli yuborish talab qilinadi.
    """
    try:
        from bot.referral import maybe_grant_referral_bonus

        await maybe_grant_referral_bonus(uid, REFERRAL_QUALIFY_MIN_SENDS)
    except Exception as exc:  # mukofot yuborish siklini buzmasligi kerak
        log(f"referal bonusi xatosi {uid}: {type(exc).__name__}", "warning")


async def sleep_or_stop(stop: asyncio.Event, seconds: float) -> bool:
    """
    Berilgan vaqt kutadi. Stop signali kelsa — True qaytaradi.
    """
    try:
        await asyncio.wait_for(stop.wait(), timeout=seconds)
        return True
    except asyncio.TimeoutError:
        return False


# Guruhga yetib borib bo'lmagan xatolar — sababi bo'yicha tushuntiriladi.
#
# ⚠️ **Aniqlik qoida:** bu lug'at faqat **aniq ma'lum** holatlarni
# tarjima qiladi. Noma'lum xato uchun umumiy matn ishlatiladi —
# hech qachon yolg'on sabab aytilmaydi.
_GROUP_ERROR_REASONS: dict[str, str] = {
    "ChatWriteForbiddenError": (
        "Bot guruhdan chiqarilgan yoki yozish huquqi cheklangan.\n"
        "💡 Guruhda botni admin qilib qo'ying va yana urinib ko'ring."
    ),
    "ChannelPrivateError": (
        "Guruh yopiq (private) — bot kirmaydi.\n"
        "💡 Guruhga ochiq havola kerak yoki botni admin qilib qo'ying."
    ),
    "PeerIdInvalidError": (
        "Guruh mavjud emas yoki bot o'sha guruhda yo'q.\n"
        "💡 Balki guruh o'chirilgan yoki bot undan chiqarilgan."
    ),
    "UsernameNotOccupiedError": (
        "Bunday foydalanuvchi yoki guruh mavjud emas.\n"
        "💡 Havolani tekshirib ko'ring."
    ),
    "UsernameInvalidError": (
        "Havola noto'g'ri shaklda.\n"
        "💡 To'g'ri havolani qayta kiritib ko'ring."
    ),
    # ── Yangi: aniq aniqlangan holatlar ──
    "UserBannedInChannelError": (
        "Guruh sizni bloklagan — bu yerga yozish taqiqlangan.\n"
        "💡 Bu guruhni «💬 Guruhlar» oynasidan 🗑 bilan o'chiring, "
        "aks holda e'lon yuborilmaydi."
    ),
    "ChatGuestSendForbiddenError": (
        "Guruhda mehmonlarga (guest) yozish taqiqlangan.\n"
        "💡 Guruh qoidalarini tekshiring — yozish faqat "
        "muvaffaqiyatli a'zolar uchun."
    ),
    "ChatRestrictedError": (
        "Guruh cheklangan — yozish vaqtincha yoki butunlay taqiqlangan.\n"
        "💡 Guruh qoidalarini tekshiring yoki boshqa guruh tanlang."
    ),
    "UserRestrictedError": (
        "Telegram akkauntingizni spam chekloviga solgan.\n"
        "💡 @SpamBot orqali holatni tekshiring. E'lon yuborish "
        "cheklov olib tashlangach tiklanadi."
    ),
    "PeerFloodError": (
        "Telegram akkauntingizga cheklov qo'ydi (juda ko'p so'rov).\n"
        "💡 Guruhlar sonini kamaytiring yoki intervalni uzaytiring."
    ),
    "UserDeactivatedBanError": (
        "Telegram akkauntingiz bloklangan.\n"
        "💡 Admin bilan bog'laning — akkauntni tiklash kerak."
    ),
    "AuthKeyUnregisteredError": (
        "Telegram sessiyasi yaroqsiz bo'lib qoldi.\n"
        "💡 Qaytadan 🔑 Login qiling."
    ),
    "SlowModeWaitError": (
        "Guruhda sekinlik rejimi (slow mode) — xabar tez yuborilmaydi.\n"
        "💡 Bu normal. E'lon kechikadi, xato emas."
    ),
    "Timeout": (
        "Tarmoq javob bermadi (timeout).\n"
        "💡 Keyinroq avtomatik qayta urinish bilan."
    ),
}


async def _notify_group_unreachable(uid: int, chat: str, error_name: str) -> None:
    """Guruhga yetib borib bo'lmagani haqida foydalanuvchini ogohlantiradi.

    Birinchi urinishda chaqiriladi — foydalanuvchi guruhni o'z vaqtida
    qayta qo'shishi (yoki admin qilib qo'yishi) mumkin bo'ladi.
    """
    import contextlib

    reason = _GROUP_ERROR_REASONS.get(
        error_name, "Guruhga xabar yuborib bo'lmadi."
    )
    text = (
        "⚠️ <b>Guruga xabar yuborib bo'lmadi</b>\n\n"
        f"📛 {chat}\n\n"
        f"{reason}\n\n"
        "ℹ️ Guruh hali ro'yxatdan o'chirilmadi — bir necha urinishdan "
        "keyin avtomatik o'chiriladi.\n"
        "💡 Yordam: botni guruhda admin qilib qo'ying."
    )
    with contextlib.suppress(Exception):
        await application.bot.send_message(uid, text, parse_mode="HTML")


# ─────────────────────────────────────────────────────────────────────────
# XAVFSIZ YUBORISH OYNASI (kunlik limit + tungi tanaffus)
# ─────────────────────────────────────────────────────────────────────────
async def posting_window_state(uid: int, user: dict) -> tuple[bool, int, str]:
    """Hozir yuborish mumkinmi + qancha vaqt kutish kerak.

    Returns:
        (ruxsat, kutish_sekund, sabab_matni)
    """
    from core.utils import (
        in_active_window,
        seconds_until_window_open,
        start_of_local_day_ts,
    )

    active_hours = (user.get("active_hours") or "").strip()
    if not in_active_window(active_hours):
        wait_s = min(3600, max(60, seconds_until_window_open(active_hours)))
        return False, wait_s, f"Ish vaqti tashqarisida ({active_hours})"

    daily_limit = int(user.get("daily_limit") or 0)
    if daily_limit > 0:
        sent_today = await db.count_sent_ok(uid, start_of_local_day_ts())
        if sent_today >= daily_limit:
            # Ertaga yarim tunga qadar kutish (maks 1 soatlik qadamlar bilan,
            # shunda admin limiti o'zgartirsa worker darhol sezadi).
            from datetime import timedelta

            from core.utils import now_local

            midnight = (now_local() + timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            wait_s = min(3600, max(60, int((midnight - now_local()).total_seconds())))
            return (
                False,
                wait_s,
                f"Kunlik limit tugadi ({sent_today}/{daily_limit})",
            )
    return True, 0, ""


# ─────────────────────────────────────────────────────────────────────────
# POSTING SIKL (har bir worker uchun)
# ─────────────────────────────────────────────────────────────────────────
async def posting_loop(uid: int, stop: asyncio.Event) -> None:
    """Guruhlarning umumiy va alohida intervaliga ko'ra navbat bilan post yuboradi.

    ``groups.interval_min`` bo'sh bo'lsa foydalanuvchining umumiy intervali
    ishlatiladi. ``next_send_at`` restartdan keyin ham navbatni saqlaydi.
    """
    log(f"🟢 Worker:{uid} ishga tushdi")

    post_index = 0
    group_fails: dict[str, int] = {}
    scheduler_poll_s = 60

    try:
        # Jitter — worker boshlanishidan oldin kichik kutish.
        # Bu `try` ichida bo'lishi shart: agar foydalanuvchi shu vaqtda
        # "Stop" bossa, `finally` bloki ishga tushib "running" holatini
        # tozalashi kerak (aks holda to'xtagan foydalanuvchi restartda
        # avtomatik tiklanib ketardi).
        first_delay = random.randint(0, START_JITTER_S)
        if first_delay:
            log(f"⏳ Worker:{uid} start jitter {first_delay}s")
            if await sleep_or_stop(stop, first_delay):
                return

        while not stop.is_set():
            # Uzoq ishlayotgan worker ham ruxsat/tarif o'zgarishini tekshiradi.
            user = await db.get_user(uid)
            if (
                not user
                or not user.get("is_admin")
                or user.get("is_blocked")
                or await db.is_tariff_expired(uid)
            ):
                await db.set_running(uid, False)
                log(f"⛔ Worker:{uid} ruxsat/tarif sabab to'xtadi", "warning")
                break

            # Jamoa admini muddati tugagan bo'lsa — uning jamoasi ham to'xtaydi.
            if await db.team_admin_expired(uid):
                await db.set_running(uid, False)
                log(
                    f"⛔ Worker:{uid} jamoa admini muddati tugagani uchun to'xtadi",
                    "warning",
                )
                with contextlib.suppress(Exception):
                    await application.bot.send_message(
                        uid,
                        "⛔️ Jamoangiz adminining muddati tugadi — "
                        "e'lon yuborish to'xtatildi.\n\n"
                        "💡 Administratoringiz super admin bilan bog'lanib, "
                        "muddatni uzaytirishi kerak.",
                    )
                break

            # Jamoa a'zosi — jamoa adminining muddati tugagan bo'lsa to'xtaydi.
            if await db.team_owner_expired(uid):
                await db.set_running(uid, False)
                log(
                    f"⛔ Worker:{uid} jamoa admini muddati tugagani uchun to'xtadi",
                    "warning",
                )
                with contextlib.suppress(Exception):
                    await application.bot.send_message(
                        uid,
                        "⛔️ Jamoangiz adminining muddati tugadi — "
                        "e'lon yuborish to'xtatildi.\n\n"
                        "💡 Administratoringiz super admin bilan bog'lanib, "
                        "muddatni uzaytirishi kerak.",
                    )
                break

            # Jamoa a'zosi — jamoa admini bloklangan bo'lsa to'xtaydi.
            if await db.team_owner_disabled(uid):
                await db.set_running(uid, False)
                log(
                    f"⛔ Worker:{uid} jamoa admini bloklangani uchun to'xtadi",
                    "warning",
                )
                with contextlib.suppress(Exception):
                    await application.bot.send_message(
                        uid,
                        "⛔️ Jamoangiz administratori bloklandi — "
                        "e'lon yuborish to'xtatildi.",
                    )
                break

            session = await db.get_session(uid)
            if not session:
                await db.set_running(uid, False)
                log(f"❌ Worker:{uid} sessiya yo'q — to'xtaydi", "warning")
                break

            chats = await db.get_chat_records(uid)
            posts = await db.get_posts(uid)

            if not chats or not posts:
                if await sleep_or_stop(stop, 30):
                    break
                continue

            now = time.time()
            due_chats: list[dict] = []
            next_times: list[float] = []
            for chat_record in chats:
                next_at = chat_record.get("next_send_at")
                try:
                    next_at = float(next_at) if next_at is not None else None
                except (TypeError, ValueError):
                    next_at = None
                if next_at is None or next_at <= now:
                    due_chats.append(chat_record)
                else:
                    next_times.append(next_at)

            if not due_chats:
                wait_s = (
                    min(scheduler_poll_s, max(1.0, min(next_times) - now))
                    if next_times
                    else scheduler_poll_s
                )
                if await sleep_or_stop(stop, wait_s):
                    break
                continue

            try:
                client = await client_pool.acquire(uid, session)
            except SessionInvalidError:
                log(f"🚫 Worker:{uid} — sessiyani tasdiqlab bo'lmadi", "warning")
                await db.set_running(uid, False)
                await client_pool.remove(uid)
                with contextlib.suppress(Exception):
                    await application.bot.send_message(
                        uid,
                        "🚫 Telegram sessiyasini tasdiqlab bo'lmadi. "
                        "Qaytadan 🔑 Login qiling yoki admin bilan bog'laning.",
                    )
                break
            except PoolBusyError as exc:
                cause = exc.__cause__
                wait_s = (
                    int(getattr(cause, "seconds", 30)) + 5
                    if isinstance(cause, FloodWaitError)
                    else 30
                )
                log(
                    f"⏳ Worker:{uid} — pool/Telegram vaqtincha band, {wait_s}s kutadi",
                    "warning",
                )
                if await sleep_or_stop(stop, wait_s):
                    break
                continue

            # Kunlik limit va tungi tanaffus — guruhlar navbati buzilmaydi,
            # shunchaki kutadi (next_send_at o'sha holicha qoladi).
            allowed, wait_s, pause_reason = await posting_window_state(uid, user)
            if not allowed:
                log(f"⏸ Worker:{uid} — {pause_reason}, {wait_s}s kutadi", "warning")
                # ✅ Client olindi va yuborilmadi — pool'ni bo'shatamiz.
                # Aks holda ``references`` osib qoladi, client heq qachon
                # "idle" bo'lmaydi va pool to'lganda yangi user Start
                # bosolmay qoladi.
                with contextlib.suppress(Exception):
                    await client_pool.release(uid)
                if await sleep_or_stop(stop, wait_s):
                    break
                continue

            try:
                ok, fail = 0, 0
                removed_groups: list[str] = []
                last_error_by_chat: dict[str, str] = {}
                post_by_group: dict[int, dict] = {}
                for index, chat_record in enumerate(due_chats):
                    # Post rotatsiyasi GURUHBO'YICA: bir siklda navbatdagi
                    # guruhlarga turli e'lonlar chiqadi — bir xil matn bir
                    # vaqtda o'nlab guruhda ko'rinishi spamga o'xshaydi.
                    post_by_group[int(chat_record["id"])] = posts[
                        (post_index + index) % len(posts)
                    ]
                post_index += len(due_chats)

                for chat_record in due_chats:
                    if stop.is_set():
                        break

                    chat = str(chat_record["value"])
                    group_id = int(chat_record["id"])
                    post = post_by_group[group_id]
                    jitter_s = random.randint(-JITTER_S, JITTER_S)
                    flood_wait_until: float | None = None
                    attempted_at: float | None = None
                    # Slow mode faqat shu guruhni bloklaydi — siklni to'xtatmaydi.
                    slow_mode_hit = False
                    # PeerFlood — akkaunt darajasidagi cheklov. Butun siklni
                    # to'xtatadi va pauza qo'yadi (loop tashqarisida).
                    peer_flood_hit = False

                    try:
                        await asyncio.wait_for(
                            send_post(client, chat, post), timeout=20
                        )
                        ok += 1
                        group_fails[chat] = 0
                        log(f"✅ {uid} → {chat}")
                        await db.log_send(
                            uid, True, group_id=group_id, post_id=post.get("id")
                        )
                        await db.touch_last_active(uid)
                        await _maybe_grant_referral_bonus(uid)

                    except SlowModeWaitError as exc:
                        # Guruh "sekin rejim" (slow mode) da: Telegram bu
                        # guruhga navbatdagidan oldin yuborishni taqiqlaydi.
                        # `.seconds` — qancha sekund kutish kerakligi.
                        # Muhim: bu FloodWait emas! FloodWait butun akkauntga
                        # ta'sir qiladi, slow mode esa faqat shu guruhga.
                        # Shuning uchun boshqa guruhlarga yuborish davom etadi.
                        wait_s = int(getattr(exc, "seconds", 30)) + 5
                        attempted_at = time.time()
                        # Keyingi urinish aniq shu vaqtdan keyin bo'lishi
                        # shart — darhol qayta urinish qilinmaydi.
                        flood_wait_until = attempted_at + wait_s
                        slow_mode_hit = True
                        log(
                            f"🐢 {uid} → {chat} sekin rejim (slow mode) {wait_s}s",
                            "warning",
                        )
                        # Foydalanuvchiga faqat **birinchi** marta xabar
                        # beriladi (keyin har siklda takrorlanmasin) —
                        # aks holda spam-rejimidagi guruh uchun xabar
                        # spami yuborilgan bo'lardi.
                        group_fails[chat] = group_fails.get(chat, 0) + 1
                        if group_fails[chat] == 1:
                            with contextlib.suppress(Exception):
                                await application.bot.send_message(
                                    uid,
                                    "🐢 <b>Guruhda sekinlik rejimi</b>\n\n"
                                    f"📛 {chat}\n\n"
                                    "Guruhda xabarlar tez yuborilmaydi — "
                                    "e'lon kechikadi. Bu xato emas, "
                                    "oddiy guruh qoidasi.\n\n"
                                    "💡 Davomiylik uchun intervalni "
                                    "uzaytirishingiz mumkin.",
                                )
                        await db.log_send(
                            uid,
                            False,
                            group_id=group_id,
                            post_id=post.get("id"),
                            error=f"SlowMode {wait_s}s",
                        )

                    except FloodWaitError as exc:
                        wait_s = int(getattr(exc, "seconds", 30)) + 5
                        attempted_at = time.time()
                        flood_wait_until = attempted_at + wait_s
                        log(f"⏳ {uid} → {chat} FloodWait {wait_s}s", "warning")
                        await db.log_send(
                            uid,
                            False,
                            group_id=group_id,
                            post_id=post.get("id"),
                            error=f"FloodWait {wait_s}s",
                        )

                    except PeerFloodError:
                        # ⚠️ AKKAUNT DARAJASIDAGI CHEKLOV. Telegram akkauntni
                        # "juda ko'p so'rov" deb belgilagan — bu **barcha**
                        # guruhlarga tegadi, shuning uchun yuborish butunlay
                        # to'xtatiladi. Aks holda akkaunt tez **butunlay ban**
                        # bo'ladi (PostFlood).
                        #
                        # Akkauntni o'chirmaymiz — faqat uzoq kutamiz va
                        # foydalanuvchiga xabar beramiz.
                        peer_flood_until = time.time() + PEER_FLOOD_PAUSE_S
                        attempted_at = time.time()
                        flood_wait_until = peer_flood_until
                        peer_flood_hit = True
                        log(
                            f"🚨 {uid} → {chat} PeerFlood — akkaunt "
                            f"{PEER_FLOOD_PAUSE_S}s to'xtatildi",
                            "error",
                        )
                        await db.log_send(
                            uid,
                            False,
                            group_id=group_id,
                            post_id=post.get("id"),
                            error=f"PeerFlood {PEER_FLOOD_PAUSE_S}s",
                        )
                        with contextlib.suppress(Exception):
                            await application.bot.send_message(
                                uid,
                                "🚨 Telegram akkauntingizga cheklov qo'ydi "
                                f"(juda ko'p so'rov). E'lonlar {PEER_FLOOD_PAUSE_S // 60} "
                                "daqiqa to'xtatildi.\n\n"
                                "Guruhlar sonini kamaytirish yoki intervalni "
                                "uzaytirish tavsiya etiladi — aks holda "
                                "akkaunt butunlay bloklanishi mumkin.",
                            )
                        break  # butun siklni to'xtatamiz — boshqa guruh ham yubormaydi

                    except (
                        ChatWriteForbiddenError,
                        ChannelPrivateError,
                        ChatGuestSendForbiddenError,
                        ChatRestrictedError,
                        PeerIdInvalidError,
                        UsernameNotOccupiedError,
                        UsernameInvalidError,
                        UserBannedInChannelError,
                        ValueError,
                    ) as exc:
                        fail += 1
                        group_fails[chat] = group_fails.get(chat, 0) + 1
                        last_error_by_chat[chat] = type(exc).__name__
                        log(
                            f"❌ {uid} → {chat}: {type(exc).__name__} "
                            f"({group_fails[chat]}/{MAX_GROUP_FAILS})",
                            "warning",
                        )
                        if group_fails[chat] >= MAX_GROUP_FAILS:
                            removed_groups.append(chat)
                        elif group_fails[chat] == 1:
                            # Birinchi urinishda darhol ogohlantiramiz — foydalanuvchi
                            # guruhni o'z vaqtida qayta qo'shishi mumkin.
                            await _notify_group_unreachable(
                                uid, chat, type(exc).__name__
                            )
                        await db.log_send(
                            uid,
                            False,
                            group_id=group_id,
                            post_id=post.get("id"),
                            error=type(exc).__name__,
                        )

                    except asyncio.TimeoutError:
                        # Tarmoq uzilishi guruh yoki sessiya yaroqsizligini
                        # anglatmaydi; navbatdagi urinishgacha interval saqlanadi.
                        fail += 1
                        log(f"⏱ {uid} → {chat} vaqtincha timeout", "warning")
                        await db.log_send(
                            uid,
                            False,
                            group_id=group_id,
                            post_id=post.get("id"),
                            error="Timeout",
                        )

                    except UserRestrictedError as exc:
                        # ⚠️ Akkaunt spam chekloviga tushgan — butun akkaunt
                        # ishlamaydi (yuborish umuman bloklangan). Bu guruh
                        # muammosi EMAS, akkaunt muammosi — boshqa guruhga
                        # urinish ham foyda bermaydi, shuning uchun to'xtaymiz.
                        log(
                            f"🚫 {uid} akkaunt spam cheklovida: "
                            f"{type(exc).__name__}",
                            "error",
                        )
                        await db.set_running(uid, False)
                        await client_pool.remove(uid)
                        with contextlib.suppress(Exception):
                            await application.bot.send_message(
                                uid,
                                "🚫 Telegram akkauntingiz spam cheklovida — "
                                "e'lon yuborish to'xtatildi.\n\n"
                                "💡 @SpamBot orqali holatni tekshiring va "
                                "shikoyat qiling.\n"
                                "   Cheklov olib tashlangach «▶️ Start» "
                                "ni qayta bosing.",
                            )
                        return

                    except (AuthKeyUnregisteredError, UserDeactivatedBanError) as exc:
                        log(f"🚫 {uid} sessiya yaroqsiz: {type(exc).__name__}", "error")
                        await db.set_running(uid, False)
                        await client_pool.remove(uid)
                        with contextlib.suppress(Exception):
                            await application.bot.send_message(
                                uid,
                                "🚫 Telegram sessiyasi ishlamayapti. "
                                "Qaytadan 🔑 Login qiling yoki admin bilan bog'laning.",
                            )
                        return

                    except Exception as exc:
                        fail += 1
                        log(f"❌ {uid} → {chat}: {type(exc).__name__}", "error")
                        await db.log_send(
                            uid,
                            False,
                            group_id=group_id,
                            post_id=post.get("id"),
                            error=type(exc).__name__,
                        )

                    if attempted_at is None:
                        attempted_at = time.time()
                    next_send_at = await db.record_chat_attempt(
                        uid,
                        group_id,
                        attempted_at,
                        jitter_s,
                        flood_wait_until,
                    )
                    if next_send_at is not None:
                        wait_s = max(0, int(next_send_at - time.time()))
                        log(f"⏳ {uid} → {chat} navbat: {wait_s}s")

                    if flood_wait_until is not None and not slow_mode_hit:
                        # Faqat FloodWait butun akkauntni bloklaydi — shu
                        # sababli sikl to'xtatiladi.
                        #
                        # Slow mode esa faqat shu guruhga tegarli: boshqa
                        # guruhlarga yuborish davom etishi kerak, shuning uchun
                        # u yerda kutish qilinmaydi (navbat allaqachon
                        # ``next_send_at`` orqali saqlangan).
                        if await sleep_or_stop(
                            stop, max(0, flood_wait_until - time.time())
                        ):
                            break

                    if peer_flood_hit:
                        # ⚠️ PeerFlood — akkaunt darajasidagi cheklov.
                        # Butun sikl to'xtatildi; endi pauza qilib turamiz
                        # (keyingi sikl yana urinish qilmasin).
                        log(
                            f"🚨 {uid} PeerFlood pauzasi — "
                            f"{PEER_FLOOD_PAUSE_S}s kutamiz",
                            "warning",
                        )
                        if await sleep_or_stop(stop, PEER_FLOOD_PAUSE_S):
                            break
                        break

                    if not stop.is_set():
                        await sleep_or_stop(stop, SEND_DELAY_S)

                # Ketma-ket muvaffaqiyatsiz yuborilgan guruhlar eski qoidadagidek
                # MAX_GROUP_FAILS urinishdan keyin ro'yxatdan olib tashlanadi.
                for bad in removed_groups:
                    await db.remove_chat_by_value(uid, bad)
                    group_fails.pop(bad, None)
                    log(f"🗑 {uid} guruh o'chirildi (avto): {bad}")
                    reason = _GROUP_ERROR_REASONS.get(
                        last_error_by_chat.get(bad, ""),
                        "Bot chiqarilgan, yozish taqiqlangan yoki guruh mavjud emas.",
                    )
                    with contextlib.suppress(Exception):
                        await application.bot.send_message(
                            uid,
                            f"🗑 <b>Guruh ro'yxatdan o'chirildi</b>\n\n"
                            f"📛 {bad}\n\n"
                            f"Sabab: {reason}\n\n"
                            f"🔄 {MAX_GROUP_FAILS} marta urinishdan keyin "
                            "avtomatik o'chirildi.\n\n"
                            "💡 Qayta qo'shish uchun 🔍 «Guruhlarni topish» "
                            "tugmasini qaytadan bosing — bot yozish huquqingiz "
                            "bor guruhlarni qayta yig'ib beradi.",
                            parse_mode="HTML",
                        )

                log(f"📊 {uid} ✅{ok} ❌{fail} / {len(due_chats)} navbatda")

            finally:
                await client_pool.release(uid)

    except asyncio.CancelledError:
        pass
    except Exception as exc:
        log(f"💥 Worker:{uid} kutilmagan xato: {type(exc).__name__}", "error")
        with contextlib.suppress(Exception):
            await application.bot.send_message(
                SUPER_ADMIN,
                f"⚠️ Worker xato\nUID: {uid}\n{type(exc).__name__}",
            )
    finally:
        # "running" bayrog'i faqat foydalanuvchi **o'zi** to'xtatgan
        # holda o'chiriladi.
        #
        # Jarayon to'xtayotganda (SIGTERM — masalan VPS da kod yangilandi)
        # `running` saqlanib qoladi, shunda `restore_running_workers()`
        # yangi process'da worker'ni avtomatik tiklaydi. Aks holda har bir
        # kod yangilanishida foydalanuvchi qaytadan "Start" bosishi
        # kerak bo'lardi va uning e'lonlari to'xtab qolardi.
        if stop.is_set() and not _is_process_shutdown():
            await db.set_running(uid, False)
            log(f"🔴 Worker:{uid} to'xtadi (foydalanuvchi to'xtatdi)")
        else:
            log(
                f"🔄 Worker:{uid} jarayon to'xtayotgani uchun to'xtadi — "
                "'running' saqlanadi (restartda tiklanadi)"
            )


# ─────────────────────────────────────────────────────────────────────────
# WORKER MANAGER
# ─────────────────────────────────────────────────────────────────────────
class WorkerManager:
    """
    Workerlarni boshqaradi.

    - Har bir foydalanuvchi uchun worker task yaratadi
    - Limitga rioya qiladi (MAX_CONCURRENT_WORKERS)
    - Graceful shutdown (SIGTERM/SIGINT)
    """

    def __init__(self, max_workers: int | None = None):
        from config.config import MAX_CONCURRENT_WORKERS

        self.max_workers = max_workers or MAX_CONCURRENT_WORKERS
        self._workers: dict[int, dict] = {}  # uid -> {task, stop_event}
        self._shutdown_event = asyncio.Event()
        self._worker_factory = None
        self._lock = asyncio.Lock()

    # ─────────────────────────────────────────────────────────────
    # SOZLASH
    # ─────────────────────────────────────────────────────────────
    def set_worker_factory(self, factory) -> None:
        """Worker factory'ni o'rnatish (posting_loop)."""
        self._worker_factory = factory

    def setup_signals(self) -> None:
        """SIGTERM/SIGINT uchun handler."""
        import signal

        def _handler(signum, frame):
            log(f"🛑 Signal {signum} qabul qilindi")
            # Jarayon butunlay to'xtayotganini belgilaymiz — worker'lar
            # "running" holatini o'zgartirmaydi va yangi process'da
            # avtomatik tiklanadi.
            set_process_shutting_down(True)
            self._shutdown_event.set()

        with contextlib.suppress(Exception):
            signal.signal(signal.SIGTERM, _handler)
        with contextlib.suppress(Exception):
            signal.signal(signal.SIGINT, _handler)

    # ─────────────────────────────────────────────────────────────
    # HOLAT
    # ─────────────────────────────────────────────────────────────
    def is_running(self, uid: int) -> bool:
        """Foydalanuvchi workeri ishlayaptimi?"""
        info = self._workers.get(uid)
        if not info:
            return False
        task = info.get("task")
        return bool(task and not task.done())

    # ─────────────────────────────────────────────────────────────
    # ISHGA TUSHIRISH
    # ─────────────────────────────────────────────────────────────
    async def start_worker(self, uid: int) -> bool:
        """Worker'ni atomar ravishda ishga tushiradi."""
        async with self._lock:
            if self.is_running(uid):
                return False
            for stale_uid, info in list(self._workers.items()):
                if info["task"].done():
                    self._workers.pop(stale_uid, None)
            if len(self._workers) >= self.max_workers:
                log(f"⚠️ Worker limiti to'la ({self.max_workers})", "warning")
                return False
            if not self._worker_factory:
                log("❌ Worker factory o'rnatilmagan", "error")
                return False

            stop_event = asyncio.Event()
            task = asyncio.create_task(
                self._worker_factory(uid, stop_event),
                name=f"worker-{uid}",
            )
            self._workers[uid] = {"task": task, "stop_event": stop_event}
            task.add_done_callback(
                lambda finished, worker_uid=uid: self._remove_finished(
                    worker_uid, finished
                )
            )
            total = len(self._workers)
        log(f"✅ Worker:{uid} boshlandi (jami {total})")
        return True

    def _remove_finished(self, uid: int, task: asyncio.Task) -> None:
        info = self._workers.get(uid)
        if info and info.get("task") is task:
            self._workers.pop(uid, None)

    # ─────────────────────────────────────────────────────────────
    # TO'XTATISH
    # ─────────────────────────────────────────────────────────────
    async def stop_worker(self, uid: int, timeout: float = 10.0) -> bool:
        """Worker'ni to'xtatish (graceful)."""
        async with self._lock:
            info = self._workers.pop(uid, None)
        if not info:
            return False

        stop_event = info["stop_event"]
        task = info["task"]

        stop_event.set()

        try:
            await asyncio.wait_for(task, timeout=timeout)
        except asyncio.TimeoutError:
            log(f"⚠️ Worker:{uid} timeout, cancel qilinadi", "warning")
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
        except Exception:
            pass

        log(f"🔴 Worker:{uid} to'xtatildi (jami {len(self._workers)})")
        return True

    async def stop_all(self) -> None:
        """Barcha workerlarni to'xtatish (jarayon yopilayotgan paytda)."""
        # Jarayon butunlay to'xtayotgan — worker'lar "running" holatini
        # o'zgartirmasligi kerak, shunda yangi process'da tiklanadi.
        set_process_shutting_down(True)
        uids = list(self._workers.keys())
        log(f"🛑 Barcha workerlar to'xtatilmoqda ({len(uids)} ta)")
        await asyncio.gather(
            *[self.stop_worker(u) for u in uids],
            return_exceptions=True,
        )

    # ─────────────────────────────────────────────────────────────
    # SHUTDOWN
    # ─────────────────────────────────────────────────────────────
    async def wait_shutdown(self) -> None:
        """Shutdown signalini kutadi."""
        await self._shutdown_event.wait()

    # ─────────────────────────────────────────────────────────────
    # STATISTIKA
    # ─────────────────────────────────────────────────────────────
    def stats(self) -> dict:
        """Workerlarning holati."""
        running = sum(
            1
            for info in self._workers.values()
            if info["task"] and not info["task"].done()
        )
        return {
            "active_workers": running,
            "total_workers": len(self._workers),
            "max": self.max_workers,
        }

    def get_running_uids(self) -> list[int]:
        """Ishlayotgan worker uidlari."""
        return [
            uid
            for uid, info in self._workers.items()
            if info["task"] and not info["task"].done()
        ]
