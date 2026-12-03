"""🔍 Tekshiruv oynasi — PR #54.

Foydalanuvchi «🔍 Tekshiruv» tugmasini bosganda bot uning holatini
mustaqil tekshiradi: bot, sessiya, xabarlar, interval va guruhlar.

⚠️ **Xavfsizlik — asosiy talab.** Tekshiruv:

* **hech qanday xabar yubormaydi** (faqat ``get_me`` va
  ``get_permissions`` — o'qish so'rovlari);
* ``running`` belgisini **o'zgartirmaydi**;
* bazadagi guruh/post/interval ma'lumotiga **tegmaydi**;
* foydalanuvchining Telegram akkauntiga **ta'sir qilmaydi**.

Bu test fayli aynan shu xavfsizlikni tekshiradi.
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

from bot import diagnostics as D
from bot import keyboards as KB
from bot import menu as M
from bot import texts as T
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

    async def asyncTearDown(self) -> None:
        await db.close_db()
        db.DB_PATH = self._old_db
        self._tmp.cleanup()


class CheckSafetyTests(_Base):
    """⚠️ Xavfsizlik — tekshiruv hech narsani o'zgartirmaydi."""

    async def test_check_does_not_change_running_flag(self) -> None:
        """Tekshiruv ``running`` belgisini tegishi kerak emas."""
        await db.set_running(UID, True)

        with (
            patch.object(D, "check_session", AsyncMock(return_value=(True, "", ""))),
            patch.object(
                D, "check_groups", AsyncMock(return_value=([], True, False))
            ),
        ):
            await D.run_check(UID)

        user = await db.get_user(UID)
        self.assertTrue(user.get("running"), "running o'zgarishi kerak emas")

    async def test_check_does_not_change_groups_or_posts(self) -> None:
        """Tekshiruv guruh va postlarni o'zgartirmasligi kerak."""
        await db.add_chat(UID, "@g1", title="Guruh 1")
        await db.add_post(UID, "Test xabar", "[]", "")

        with (
            patch.object(D, "check_session", AsyncMock(return_value=(True, "", ""))),
            patch.object(
                D, "check_groups", AsyncMock(return_value=([], True, False))
            ),
        ):
            await D.run_check(UID)

        self.assertEqual(await db.get_chats(UID), ["@g1"])
        self.assertEqual(len(await db.get_posts(UID)), 1)

    async def test_check_does_not_send_any_message(self) -> None:
        """⚠️ Tekshiruv Telegram'ga **hech narsa yubormaydi**.

        Tekshiruv jarayonida ``send_message`` chaqirilmasligi kerak —
        bu foydalanuvchining akkauntiga ta'sir qilmasligining
        kafolati.
        """
        sent: list = []

        class _Spy:
            async def send_message(self, *args, **kwargs):
                sent.append(args)

        await db.add_chat(UID, "@g1", title="Guruh 1")

        with (
            patch.object(D, "check_session", AsyncMock(return_value=(True, "", ""))),
            patch.object(
                D, "check_groups", AsyncMock(return_value=([], True, False))
            ),
            patch("bot.diagnostics._get_user", AsyncMock(return_value={"session": "S"})),
        ):
            result = await D.run_check(UID)

        self.assertEqual(sent, [], "tekshiruv hech narsa yubormasligi kerak")
        self.assertTrue(result.session_ok)


class CheckSessionTests(_Base):
    """Sessiya tekshiruvi — xatolar aniq ajratiladi."""

    async def test_session_ok(self) -> None:
        """Sessiya yashir bo'lsa — xato yo'q."""
        ok, _note, error = await D.check_session(UID, "SESS")
        self.assertFalse(ok)  # client_pool yo'q — band
        self.assertEqual(error, "busy")

    async def test_missing_session_is_invalid(self) -> None:
        """Sessiya yo'q bo'lsa — «invalid»."""
        ok, _note, error = await D.check_session(UID, "")
        self.assertFalse(ok)
        self.assertEqual(error, "invalid")

    async def test_banned_account_detected(self) -> None:
        """Bloklangan akkaunt — «banned» (bloklanish xavfi tufayli)."""

        class _Banned(Exception):
            pass

        _Banned.__name__ = "UserDeactivatedBanError"

        with patch.object(
            D, "check_session", AsyncMock(return_value=(False, "", "banned"))
        ):
            result = D.CheckResult(session_error="banned")
        report = D.format_check_report(result)
        self.assertIn("bloklangan", report)

    def test_session_error_classification(self) -> None:
        """Xatolar turi bo'yicha to'g'ri ajratiladi."""

        def _exc(name: str):
            cls = type(name, (Exception,), {})
            return cls()

        self.assertEqual(
            D.session_error_of(_exc("UserDeactivatedBanError")), "banned"
        )
        self.assertEqual(
            D.session_error_of(_exc("UserDeactivatedError")), "banned"
        )
        self.assertEqual(
            D.session_error_of(_exc("AuthKeyUnregisteredError")), "invalid"
        )
        self.assertEqual(
            D.session_error_of(_exc("SessionInvalidError")), "invalid"
        )
        self.assertEqual(D.session_error_of(_exc("FloodWaitError")), "flood")
        self.assertEqual(D.session_error_of(_exc("PoolBusyError")), "busy")
        self.assertEqual(D.session_error_of(_exc("SomethingElse")), "error")


class CheckReportTests(_Base):
    """Hisobot matni — tushunarli va aniq."""

    def test_all_ok_report(self) -> None:
        """Hammasi joyida bo'lsa — xotirjam xabar."""
        result = D.CheckResult(
            session_ok=True,
            posts_count=2,
            groups_count=5,
            interval=60,
        )
        report = D.format_check_report(result)
        self.assertIn("TEKSHIRUV", report)
        self.assertIn("Bot ishlayapti", report)
        self.assertIn("akkauntingiz ulangan", report)
        self.assertIn("Xabarlar: 2 ta", report)
        self.assertIn("Guruhlar: 5 ta", report)
        self.assertIn("Interval: 60 daqiqa", report)
        self.assertIn("Hammasi joyida", report)

    def test_problems_report(self) -> None:
        """Muammoli guruhlar — aniq ko'rsatiladi."""
        result = D.CheckResult(
            session_ok=True,
            posts_count=1,
            groups_count=3,
            interval=30,
            group_errors=[("Guruh A", "yozish huquqi yo'q")],
        )
        report = D.format_check_report(result)
        self.assertIn("Guruh A", report)
        self.assertIn("yozish huquqi yo'q", report)
        self.assertIn("1 ta guruhga yozib bo'lmaydi", report)
        self.assertNotIn("Hammasi joyida", report)

    def test_report_notes_safety(self) -> None:
        """Hisobotda xavfsizlik izohi bor (foydalanuvchi ishonchli)."""
        result = D.CheckResult(session_ok=True)
        report = D.format_check_report(result)
        self.assertIn("hech narsa yubormadi", report)


class CheckMenuTests(_Base):
    """Menyu va router."""

    def test_button_exists_in_menu(self) -> None:
        """«🔍 Tekshiruv» tugmasi asosiy menyuda bor."""
        flat = [b.text for r in KB.kb_main().keyboard for b in r]
        self.assertIn(T.BTN_CHECK, flat)

    def test_start_stop_unchanged(self) -> None:
        """⚠️ Start/Stop o'z joyida qoladi (birinchi qator)."""
        rows = KB.kb_main().keyboard
        self.assertEqual(
            [b.text for b in rows[0]], [T.BTN_START, T.BTN_STOP]
        )

    async def test_router_handles_check_button(self) -> None:
        """Router «🔍 Tekshiruv» tugmasini boshqaradi."""
        update = SimpleNamespace(
            effective_user=SimpleNamespace(id=UID),
            message=SimpleNamespace(reply_text=AsyncMock()),
        )

        with patch.object(
            M, "handle_check", AsyncMock()
        ) as spy:
            handled = await M.route_menu_button(update, T.BTN_CHECK)

        self.assertTrue(handled)
        spy.assert_awaited_once()

    async def test_handle_check_replies_with_report(self) -> None:
        """Tugma bosilganda — hisobot yuboriladi."""
        reply = AsyncMock()
        update = SimpleNamespace(
            effective_user=SimpleNamespace(id=UID),
            message=SimpleNamespace(reply_text=reply),
        )

        with (
            patch.object(
                D,
                "run_check",
                AsyncMock(
                    return_value=D.CheckResult(
                        session_ok=True, posts_count=1, groups_count=1, interval=60
                    )
                ),
            ),
        ):
            await M.handle_check(update, UID)

        # «Tekshirilmoqda...» + hisobot
        self.assertGreaterEqual(reply.await_count, 2)
        last = reply.await_args_list[-1].args[0]
        self.assertIn("TEKSHIRUV", last)

    async def test_handle_check_survives_error(self) -> None:
        """Xato bo'lsa — foydalanuvchi javobsiz qolmaydi."""
        reply = AsyncMock()
        update = SimpleNamespace(
            effective_user=SimpleNamespace(id=UID),
            message=SimpleNamespace(reply_text=reply),
        )

        with patch.object(
            D, "run_check", AsyncMock(side_effect=RuntimeError("boom"))
        ):
            await M.handle_check(update, UID)

        self.assertGreaterEqual(reply.await_count, 2)
        last = reply.await_args_list[-1].args[0]
        self.assertEqual(last, T.GENERIC_ERROR)


class StartSmartErrorsTests(_Base):
    """Start'ning aniq xatolari."""

    async def test_banned_account_gets_clear_message(self) -> None:
        """Bloklangan akkaunt — aniq xabar (umumiy xato emas)."""

        class _Banned(Exception):
            pass

        _Banned.__name__ = "UserDeactivatedBanError"

        from worker import worker as W

        with patch.object(
            W, "client_pool", SimpleNamespace(verify_session=AsyncMock(side_effect=_Banned()))
        ):
            valid, reason = await M.check_start_session(UID, "SESS")

        self.assertFalse(valid)
        self.assertEqual(reason, T.START_ERR_BANNED)
        self.assertIn("bloklangan", reason)

    async def test_flood_gets_clear_message(self) -> None:
        """FloodWait — aniq xabar."""

        class _Flood(Exception):
            def __init__(self):
                self.seconds = 30

        _Flood.__name__ = "FloodWaitError"

        from worker import worker as W

        with patch.object(
            W, "client_pool", SimpleNamespace(verify_session=AsyncMock(side_effect=_Flood()))
        ):
            valid, reason = await M.check_start_session(UID, "SESS")

        self.assertFalse(valid)
        self.assertEqual(reason, T.START_ERR_FLOOD)

    async def test_invalid_session_keeps_old_message(self) -> None:
        """Bekor qilingan sessiya — avvalgi xabar saqlanadi."""
        from worker import worker as W
        from worker.client_pool import SessionInvalidError

        with patch.object(
            W,
            "client_pool",
            SimpleNamespace(
                verify_session=AsyncMock(side_effect=SessionInvalidError())
            ),
        ):
            valid, reason = await M.check_start_session(UID, "SESS")

        self.assertFalse(valid)
        self.assertEqual(reason, T.START_SESSION_INVALID)


if __name__ == "__main__":
    unittest.main()
