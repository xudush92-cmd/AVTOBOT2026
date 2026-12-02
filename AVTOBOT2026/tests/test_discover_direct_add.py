"""➕ Guruh ustiga bosish — to'g'ridan-to'g'ri qo'shish.

⚠️ **Yangi oqim** (PR #53).

Eski oqim (3 qadam):
1. Skanerda guruhni ✅ bilan belgilash;
2. «💾 Tanlanganlarni saqlash» tugmasini bosish;
3. «✅ Ha, saqla» tasdig'i.

Bu — foydalanuvchi uchun chalkash edi: belgilash, saqlash va
tasdiqlash — uchta alohida qadam, va eng ko'p uchraydigan xato —
ikkinchi qadamni bosib qo'yish (guruhlar «yo'qoldi»).

Yangi oqim (1 qadam):
* Guruh ustiga bosish → guruh **darhol** bazaga qo'shiladi;
* Yana bosish → guruh **olib tashlanadi**;
* Qo'shish natijasi foydalanuvchiga **darhol** ko'rsatiladi.

Xavfsizlik:
* mavjud (eski tartibda qo'shilgan) guruhlar **joyida qoladi**;
* guruh limiti nazorat qilinadi;
* xato bo'lsa foydalanuvchi javobsiz qolmaydi.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

os.environ.setdefault("API_ID", "123456")
os.environ.setdefault("API_HASH", "0123456789abcdef0123456789abcdef")
os.environ.setdefault("BOT_TOKEN", "123456:TEST_TOKEN")
os.environ.setdefault("ADMIN_ID", "123456789")

from bot import discover_sessions as DS
from bot import groups as G
from bot import keyboards as KB
from bot import my_groups as MG
from core import database as db

UID = 6169018469


class _Base(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        await db.close_db()
        self._tmp = tempfile.TemporaryDirectory()
        self._old_db = db.DB_PATH
        db.DB_PATH = Path(self._tmp.name) / "t.db"
        await db.init_db()
        await db.upsert_user(UID, name="Test", session="SESS", is_admin=1)
        DS.reset()

    async def asyncTearDown(self) -> None:
        await db.close_db()
        db.DB_PATH = self._old_db
        self._tmp.cleanup()
        DS.reset()

    @staticmethod
    def _session(count: int = 3) -> DS.DiscoverSession:
        groups = [
            DS.DiscoveredGroup(
                reference=f"@g{i}",
                title=f"Guruh {i}",
                key=DS.build_key(f"@g{i}"),
            )
            for i in range(count)
        ]
        return DS.start_session(UID, groups)

    @staticmethod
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


class DirectAddTests(_Base):
    async def test_toggle_adds_group_immediately(self) -> None:
        """Guruh ustiga bosish — darhol bazaga qo'shiladi."""
        session = self._session(3)

        update, q = self._callback("disc:toggle:1")
        await G.handle_discover_callback(update, UID, "disc:toggle:1")

        self.assertEqual(await db.get_chats(UID), ["@g1"])
        self.assertTrue(session.is_added(session.groups[1].key))
        # Foydalanuvchi darhol xabar oladi.
        alert = q.answer.await_args.args[0]
        self.assertIn("qo'shildi", alert)
        self.assertIn("Guruh 1", alert)

    async def test_toggle_twice_removes_group(self) -> None:
        """Ikkinchi bosish — guruh bazadan olib tashlanadi."""
        session = self._session(3)

        update, q = self._callback("disc:toggle:1")
        await G.handle_discover_callback(update, UID, "disc:toggle:1")
        await G.handle_discover_callback(update, UID, "disc:toggle:1")

        self.assertEqual(await db.get_chats(UID), [])
        self.assertFalse(session.is_added(session.groups[1].key))
        alert = q.answer.await_args.args[0]
        self.assertIn("olib tashlandi", alert)

    async def test_toggle_only_affects_one_group(self) -> None:
        """Bitta guruhni bosish — boshqalariga tegilmaydi."""
        self._session(3)

        update, _q = self._callback("disc:toggle:0")
        await G.handle_discover_callback(update, UID, "disc:toggle:0")

        self.assertEqual(await db.get_chats(UID), ["@g0"])

    async def test_no_save_confirmation_step(self) -> None:
        """⚠️ Alohida tasdiqlash bosqichi **yo'q**."""
        self._session(3)

        update, q = self._callback("disc:toggle:0")
        await G.handle_discover_callback(update, UID, "disc:toggle:0")

        # Hech qanday tasdiqlash oynasi ochilmagan.
        q.edit_message_text.assert_not_awaited()
        # Guruh esa darhol qo'shilgan.
        self.assertEqual(await db.get_chats(UID), ["@g0"])

    async def test_existing_groups_are_not_removed(self) -> None:
        """⚠️ Eski tartibda qo'shilgan guruhlar joyida qoladi."""
        # Eski tartibda qo'shilgan guruh (baza shundan).
        await db.add_chat(UID, "@eski", title="Eski guruh")
        self._session(3)

        # Yangi guruhni bosish — eski guruhga tegilmasin.
        update, _q = self._callback("disc:toggle:0")
        await G.handle_discover_callback(update, UID, "disc:toggle:0")

        values = await db.get_chats(UID)
        self.assertIn("@eski", values)
        self.assertIn("@g0", values)

    async def test_markup_shows_added_state(self) -> None:
        """Tugma belgisi holatni ko'rsatadi: ➕ (yo'q) / ✅ (bor)."""
        session = self._session(3)

        markup = KB.kb_discover_groups(
            session.groups, session.selected, added=session.added
        )
        texts = [b.text for row in markup.inline_keyboard for b in row]
        self.assertTrue(any(t.startswith("➕") for t in texts), texts)
        self.assertFalse(any(t.startswith("✅") for t in texts), texts)

        session.mark_added(session.groups[0].key)
        markup = KB.kb_discover_groups(
            session.groups, session.selected, added=session.added
        )
        texts = [b.text for row in markup.inline_keyboard for b in row]
        self.assertTrue(any(t.startswith("✅") for t in texts), texts)

    async def test_legacy_save_button_removed(self) -> None:
        """Eski «Tanlanganlarni saqlash» tugmasi yo'q."""
        session = self._session(3)

        markup = KB.kb_discover_groups(
            session.groups, session.selected, added=session.added
        )
        texts = [b.text for row in markup.inline_keyboard for b in row]
        self.assertFalse(any("Tanlanganlarni saqlash" in t for t in texts), texts)

    async def test_add_all_button_adds_pending_groups(self) -> None:
        """«Hammasini qo'shish» — barcha qo'shilmagan guruhlarni qo'shadi."""
        self._session(3)

        update, q = self._callback("disc:apply")
        await G.handle_discover_callback(update, UID, "disc:apply")

        self.assertEqual(sorted(await db.get_chats(UID)), ["@g0", "@g1", "@g2"])
        alert = q.answer.await_args.args[0]
        self.assertIn("3 ta guruh qo'shildi", alert)

    async def test_add_all_skips_already_added(self) -> None:
        """«Hammasini qo'shish» — allaqachon qo'shilganlarni qayta qo'shmaydi."""
        # Birinchi guruh haqiqatan bazada (eski tartibda qo'shilgan).
        await db.add_chat(UID, "@g0", title="Guruh 0")
        session = self._session(3)
        session.set_added({session.groups[0].key})

        update, q = self._callback("disc:apply")
        await G.handle_discover_callback(update, UID, "disc:apply")

        self.assertEqual(sorted(await db.get_chats(UID)), ["@g0", "@g1", "@g2"])
        alert = q.answer.await_args.args[0]
        # Faqat **yangi** qo'shilgan 2 ta guruh hisoblanadi.
        self.assertIn("2 ta guruh qo'shildi", alert)

    async def test_add_all_when_none_pending(self) -> None:
        """Hammasi qo'shilgan — hech narsa qo'shilmaydi, xabar beriladi."""
        session = self._session(2)
        session.set_added({g.key for g in session.groups})

        update, q = self._callback("disc:apply")
        await G.handle_discover_callback(update, UID, "disc:apply")

        self.assertEqual(await db.get_chats(UID), [])
        alert = q.answer.await_args.args[0]
        self.assertIn("topilmadi", alert)

    async def test_group_title_is_saved(self) -> None:
        """Guruh nomi bazaga saqlanadi (ro'yxatda nom ko'rinsin)."""
        self._session(2)

        update, _q = self._callback("disc:toggle:0")
        await G.handle_discover_callback(update, UID, "disc:toggle:0")

        records = await db.get_chat_records(UID)
        self.assertEqual(records[0]["title"], "Guruh 0")

    async def test_database_error_does_not_hang(self) -> None:
        """⚠️ Baza xatosida foydalanuvchi javobsiz qolmasin."""
        self._session(2)

        update, q = self._callback("disc:toggle:0")

        with patch.object(
            db, "add_chat", side_effect=RuntimeError("db gone")
        ):
            await G.handle_discover_callback(update, UID, "disc:toggle:0")

        # Foydalanuvchiga xabar berilgan.
        q.answer.assert_awaited()
        self.assertIn("Xatolik", q.answer.await_args.args[0])

    async def test_limit_is_respected(self) -> None:
        """Guruh limiti — oshganda qo'shilmaydi, foydalanuvchiga xabar."""
        # Limit = 1 guruh. Birinchi guruh qo'shiladi, ikkinchisi — yo'q.
        await db.upsert_user(UID, name="Test", session="SESS", is_admin=1)
        await db._execute_write(
            "UPDATE users SET max_groups = 1 WHERE uid = ?", (UID,)
        )
        self._session(3)

        # Birinchi guruh — limit ichida.
        update, q = self._callback("disc:toggle:0")
        await G.handle_discover_callback(update, UID, "disc:toggle:0")
        self.assertEqual(await db.get_chats(UID), ["@g0"])

        # Ikkinchi guruh — limit to'ldi.
        update, q = self._callback("disc:toggle:1")
        await G.handle_discover_callback(update, UID, "disc:toggle:1")

        self.assertEqual(await db.get_chats(UID), ["@g0"])
        alert = q.answer.await_args.args[0]
        self.assertIn("chegarasi", alert.lower())


class GroupsWindowTests(_Base):
    async def test_groups_window_shows_add_all_button(self) -> None:
        """«Guruhlar» oynasida «Hammasini qo'shish» tugmasi chiqadi."""
        session = self._session(3)

        with patch.object(DS, "get_session", return_value=session):
            _text, markup = await MG.build_groups_window(UID)

        buttons = [
            btn
            for row in markup.inline_keyboard
            for btn in row
            if "Hammasini qo'shish" in btn.text
        ]
        self.assertEqual(len(buttons), 1)
        self.assertEqual(buttons[0].callback_data, "mg:apply")

    async def test_groups_window_apply_adds_groups(self) -> None:
        """«Guruhlar» oynasidan ham to'g'ridan-to'g'ri qo'shish ishlaydi."""
        session = self._session(2)

        update, _q = self._callback("mg:apply")
        with patch.object(DS, "get_session", return_value=session):
            await MG.handle_my_groups_callback(update, UID, "mg:apply")

        self.assertEqual(sorted(await db.get_chats(UID)), ["@g0", "@g1"])

    async def test_deleting_group_updates_scanner_state(self) -> None:
        """⚠️ «Guruhlar» oynasida o'chirilgan guruh skanerda ham
        qo'shilmagan holatga qaytadi (tugma belgisi to'g'ri bo'lsin)."""
        await db.add_chat(UID, "@g0", title="Guruh 0")
        session = self._session(2)
        session.set_added({session.groups[0].key})

        records = await db.get_chat_records(UID)
        group_id = int(records[0]["id"])

        update, _q = self._callback(f"mg:del:{group_id}")
        await MG.handle_my_groups_callback(update, UID, f"mg:del:{group_id}")

        self.assertFalse(session.is_added(session.groups[0].key))


if __name__ == "__main__":
    unittest.main()
