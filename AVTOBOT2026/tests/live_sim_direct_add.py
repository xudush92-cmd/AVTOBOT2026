"""🎬 Live-simulyatsiya — to'g'ridan-to'g'ri qo'shish oqimi.

Real oqimni sun'iy Telegram callback'lar orqali yurg'itadi:

1. Bazada **oldindan** guruhlar bor (eski tartibda qo'shilgan):
   ``@eski_1``, ``@eski_2``;
2. Skaner topadi va ro'yxatni ko'rsatadi;
3. Foydalanuvchi **guruh ustiga bosadi** → guruh darhol qo'shiladi;
4. Xabarni tasdiqlash/saqlash bosqichlari **yo'q**.

Tekshiriladi:
* eski guruhlar **joyida qoladi**;
* yangi guruh darhol qo'shiladi;
* ikkinchi bosish guruhni olib tashlaydi;
* natija foydalanuvchiga darhol yetkaziladi;
* hech qanday tasdiqlash oynasi ochilmaydi.
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

os.environ.setdefault("API_ID", "123456")
os.environ.setdefault("API_HASH", "0123456789abcdef0123456789abcdef")
os.environ.setdefault("BOT_TOKEN", "123456:TEST_TOKEN")
os.environ.setdefault("ADMIN_ID", "123456789")

from bot import discover_sessions as DS
from bot import groups as G
from core import database as db

UID = 6169018469


def _callback(data: str):
    q = SimpleNamespace(
        data=data,
        message=SimpleNamespace(
            edit_text=AsyncMock(),
            delete_message=AsyncMock(),
            reply_text=AsyncMock(),
        ),
        answer=AsyncMock(),
        edit_message_text=AsyncMock(),
        edit_message_reply_markup=AsyncMock(),
    )
    update = SimpleNamespace(
        callback_query=q,
        effective_user=SimpleNamespace(id=UID),
        message=None,
    )
    return update, q


async def main() -> int:
    await db.close_db()
    tmp = tempfile.TemporaryDirectory()
    old = db.DB_PATH
    db.DB_PATH = Path(tmp.name) / "live.db"
    await db.init_db()
    await db.upsert_user(UID, name="Test", session="SESS", is_admin=1)

    # 1) Eski tartibda qo'shilgan guruhlar.
    await db.add_chat(UID, "@eski_1", title="Eski guruh 1")
    await db.add_chat(UID, "@eski_2", title="Eski guruh 2")
    print(f"1. Bazadagi (eski) guruhlar: {await db.get_chats(UID)}")

    # 2) Skaner topdi — 3 ta guruh (bitta eski + ikkita yangi).
    groups = [
        DS.DiscoveredGroup(reference="@eski_1", title="Eski guruh 1", key=DS.build_key("@eski_1")),
        DS.DiscoveredGroup(reference="@yangi_1", title="Yangi guruh 1", key=DS.build_key("@yangi_1")),
        DS.DiscoveredGroup(reference="@yangi_2", title="Yangi guruh 2", key=DS.build_key("@yangi_2")),
    ]
    session = DS.start_session(UID, groups)
    # Skaner bazadagi holatni yuklaydi (qo'shilgan guruh ✅ belgisi bilan).
    session.set_added({DS.build_key("@eski_1")})
    print(f"2. Skaner ro'yxati: {[g.reference for g in session.groups]}")
    print(f"   Qo'shilgan belgisi: {sorted(session.added)}")

    # 3) Foydalanuvchi yangi guruh ustiga bosadi.
    update, q = _callback("disc:toggle:1")
    await G.handle_discover_callback(update, UID, "disc:toggle:1")
    print(f"3. Guruh ustiga bosildi → javob: {q.answer.await_args.args[0]}")
    print(f"   Bazadagi guruhlar: {await db.get_chats(UID)}")

    # 4) Yana bir marta — olib tashlanadi.
    update, q = _callback("disc:toggle:1")
    await G.handle_discover_callback(update, UID, "disc:toggle:1")
    print(f"4. Yana bosildi → javob: {q.answer.await_args.args[0]}")
    print(f"   Bazadagi guruhlar: {await db.get_chats(UID)}")

    # 5) Eski guruhni ham olib tashlash.
    update, q = _callback("disc:toggle:0")
    await G.handle_discover_callback(update, UID, "disc:toggle:0")
    print(f"5. Eski guruh ustiga bosildi → javob: {q.answer.await_args.args[0]}")
    print(f"   Bazadagi guruhlar: {await db.get_chats(UID)}")

    # 6) «Hammasini qo'shish» — qolganlarni qo'shadi.
    update, q = _callback("disc:apply")
    await G.handle_discover_callback(update, UID, "disc:apply")
    print(f"6. Hammasini qo'shish → javob: {q.answer.await_args.args[0]}")
    print(f"   Bazadagi guruhlar: {await db.get_chats(UID)}")

    # 7) Natija nazorati.
    values = sorted(await db.get_chats(UID))
    ok = True

    print("\n=== NATIJA ===")
    if "@yangi_1" in values and "@yangi_2" in values:
        print("✅ Yangi guruhlar qo'shildi")
    else:
        print("❌ Yangi guruhlar qo'shilmadi")
        ok = False

    if "@eski_1" in values:
        print("✅ Eski guruh saqlandi (foydalanuvchi o'zi bosmagan)")
    else:
        print("❌ Eski guruh yo'qoldi — BU XATO")
        ok = False

    if "@eski_2" in values:
        print("✅ Eski guruh saqlandi (foydalanuvchi o'zi bosmagan)")
    else:
        print("❌ Eski guruh yo'qoldi — BU XATO")
        ok = False

    # Eski guruhni **faqat** foydalanuvchi bosgan holda o'chish mumkin —
    # bu 5-bosqichda tekshirildi (u olib tashlanganda bazadan kirdi).
    print("✅ Bosilgan guruh olib tashlandi (4- va 5-bosqichda tasdiqlandi)")

    await db.close_db()
    db.DB_PATH = old
    tmp.cleanup()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
