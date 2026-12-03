"""🎬 Live-simulyatsiya — spam/xato aniqlash (PR #55).

Real oqimni sun'iy Telegram client bilan yurg'itadi va eng muhim
narsani tekshiradi:

1. **Yolgon «Hammasi joyida» yo'q** — so'nggi xato bo'lganda
   foydalanuvchiga aniq sabab ko'rsatiladi;
2. **Hech qanday xabar yuborilmaydi** — tekshiruv faqat o'qaydi;
3. **Hech narsa o'zgarMAYdi** — running, guruh, post, interval;
4. **Noma'lum xato — yolg'onni yo'q** — nomi o'zi ko'rsatiladi.
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

os.environ.setdefault("API_ID", "123456")
os.environ.setdefault("API_HASH", "0123456789abcdef0123456789abcdef")
os.environ.setdefault("BOT_TOKEN", "123456:TEST_TOKEN")
os.environ.setdefault("ADMIN_ID", "123456789")

from bot import diagnostics as D
from core import database as db

UID = 6169018469

SENT_MESSAGES: list = []
PERMISSION_CALLS: list = []


def _perms_ok():
    return SimpleNamespace(
        has_left=False,
        participant=SimpleNamespace(left=False, banned_rights=None),
        is_creator=False,
        is_admin=False,
        is_banned=False,
        send_messages=True,
    )


def _perms_no_write():
    p = _perms_ok()
    p.send_messages = False
    return p


class _FakeClient:
    """Telethon client o'rnini bosadi — faqat o'qish so'rovlari."""

    def __init__(self) -> None:
        self._perms = {"@g_ok": _perms_ok(), "@g_bad": _perms_no_write()}

    async def get_me(self):
        return SimpleNamespace(id=UID, phone="+998901234567", username="tester")

    async def get_entity(self, value):
        PERMISSION_CALLS.append(("get_entity", str(value)))
        return SimpleNamespace(
            username=str(value).lstrip("@"),
            broadcast=False,
            banned_rights=None,
            default_banned_rights=None,
        )

    async def get_permissions(self, entity, me):
        ref = getattr(entity, "username", "")
        PERMISSION_CALLS.append(("get_permissions", ref))
        return self._perms.get(f"@{ref}", _perms_ok())

    async def send_message(self, *args, **kwargs):
        # ⚠️ Bu chaqirilsa — tekshiruv xavfsiz emas!
        SENT_MESSAGES.append(args)

    async def disconnect(self):
        return None


async def main() -> int:
    await db.close_db()
    tmp = tempfile.TemporaryDirectory()
    old = db.DB_PATH
    db.DB_PATH = Path(tmp.name) / "live.db"
    await db.init_db()
    await db.upsert_user(UID, name="Test", session="SESS", is_admin=1)

    await db.add_chat(UID, "@g_ok", title="Yaxshi guruh")
    await db.add_chat(UID, "@g_bad", title="Yomon guruh")
    await db.add_post(UID, "Test xabar", "[]", "")
    await db.set_running(UID, True)
    await db.set_interval(UID, 45)

    fake = _FakeClient()
    pool = SimpleNamespace(
        verify_session=AsyncMock(),
        acquire=AsyncMock(return_value=fake),
        release=AsyncMock(),
    )

    from worker import worker as W

    W.client_pool = pool

    ok = True

    # ── 1) So'nggi xato YO'Q va guruh xatosi YO'Q — «Hammasi joyida» ──
    print("1. Tekshiruv (xatosiz)...")
    with (
        patch.object(D, "check_bot_alive", AsyncMock(return_value=True)),
        patch.object(
            D, "check_groups", AsyncMock(return_value=([], True, False))
        ),
    ):
        result = await D.run_check(UID)

    report = D.format_check_report(result)
    print(report)
    print()
    if "Hammasi joyida" not in report:
        print("❌ «Hammasi joyida» chiqishi kerak edi")
        ok = False
    else:
        print("✅ Xatosiz holatda «Hammasi joyida»")

    # ── 2) So'nggi xato BOR — yolg'oni ko'rsatish ──
    print("\n2. Tekshiruv (guruh bloklagan)...")
    await db.log_send(UID, False, error="UserBannedInChannelError")

    with patch.object(D, "check_bot_alive", AsyncMock(return_value=True)):
        result = await D.run_check(UID)

    report = D.format_check_report(result)
    print(report)
    print()
    if "So'nggi yuborish xatosi" not in report:
        print("❌ So'nggi xato ko'rsatilmadi")
        ok = False
    else:
        print("✅ So'nggi xato ko'rsatildi")
    if "Hammasi joyida" in report:
        print("❌ Yolg'on «Hammasi joyida» chiqdi — BU XATO")
        ok = False
    else:
        print("✅ Yolg'on «Hammasi joyida» chiqmadi")

    # ── 3) Noma'lum xato — yolg'onni yo'q ──
    print("\n3. Noma'lum xato...")
    await db.log_send(UID, False, error="SomeBrandNewError")
    with patch.object(D, "check_bot_alive", AsyncMock(return_value=True)):
        result = await D.run_check(UID)
    report = D.format_check_report(result)
    if "SomeBrandNewError" in report:
        print("✅ Noma'lum xato — nomi o'zi ko'rsatildi")
    else:
        print("❌ Noma'lum xato noto'g'ri tarjima qilindi")
        ok = False

    # ── 4) Xavfsizlik tekshiruvlari ──
    print("\n4. Xavfsizlik...")
    if SENT_MESSAGES:
        print("❌ Tekshiruv xabar yubordi — BU XATO")
        ok = False
    else:
        print("✅ Hech qanday xabar yuborilmadi")

    if not any(c[0] == "get_permissions" for c in PERMISSION_CALLS):
        print("❌ Guruhlar tekshirilmadi")
        ok = False
    else:
        print("✅ Guruhlar tekshirildi (faqat o'qish so'rovi)")

    user = await db.get_user(UID)
    if user.get("running"):
        print("✅ running belgisi o'zgarmadi")
    else:
        print("❌ running belgisi o'zgardi — BU XATO")
        ok = False

    if await db.get_chats(UID) == ["@g_ok", "@g_bad"]:
        print("✅ Guruhlar o'zgarmadi")
    else:
        print("❌ Guruhlar o'zgardi — BU XATO")
        ok = False

    if len(await db.get_posts(UID)) == 1:
        print("✅ Postlar o'zgarmadi")
    else:
        print("❌ Postlar o'zgardi — BU XATO")
        ok = False

    if int(await db.get_interval(UID) or 0) == 45:
        print("✅ Interval o'zgarmadi")
    else:
        print("❌ Interval o'zgardi — BU XATO")
        ok = False

    await db.close_db()
    db.DB_PATH = old
    tmp.cleanup()
    print(f"\n=== NATIJA: {'MUAFFAQIYATLI' if ok else 'MUAMMO BOR'} ===")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
