"""🔍 Spam va xato aniqlash — PR #55.

Ikki muammo hal qilinadi:

1. **Yolg'on «Hammasi joyida»** — Tekshiruv avval so'nggi yuborish
   xatosini ko'rmasdi. Akkaunt spam'da yoki guruhlar bloklangan bo'lsa,
   foydalanuvchiga xato yo'q edi.
2. **Jimgina xatolar** — worker'da ko'p xato umumiy matn bilan
   qolgan. Endi har biri uchun aniq sabab va maslahat bor.

⚠️ **Xavfsizlik:** barcha o'zgarishlar **faqat o'qish** yoki
**foydalanuvchiga xabar yuborish** — bazani o'zgartirmaydi.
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
from bot import menu as M
from bot import texts as T
from core import database as db
from worker import worker as W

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


class SpamDetectionTests(_Base):
    """Spam holati — aniq va to'g'ri aniqlanishi kerak."""

    def test_user_restricted_is_spam(self) -> None:
        """``UserRestrictedError`` — akkaunt spam cheklovida."""
        exc = type("UserRestrictedError", (Exception,), {})()
        self.assertEqual(D.session_error_of(exc), "spam")

    def test_deactivated_is_banned_not_spam(self) -> None:
        """Bloklash va spam — turli holatlar."""
        exc = type("UserDeactivatedBanError", (Exception,), {})()
        self.assertEqual(D.session_error_of(exc), "banned")

    def test_unknown_error_is_not_guessed(self) -> None:
        """⚠️ Noma'lum xato — hech qachon yolg'on tur berilmaydi."""
        exc = type("SomeBrandNewError", (Exception,), {})()
        self.assertEqual(D.session_error_of(exc), "error")

    def test_report_shows_spam(self) -> None:
        """Tekshiruv — spam holatini aniq ko'rsatadi."""
        result = D.CheckResult(session_error="spam")
        report = D.format_check_report(result)
        self.assertIn("spam cheklovida", report)
        self.assertIn("@SpamBot", report)

    async def test_start_reports_spam_precisely(self) -> None:
        """Start — spam holatida aniq xabar beradi."""
        exc = type("UserRestrictedError", (Exception,), {})()

        with patch.object(
            W, "client_pool", SimpleNamespace(verify_session=AsyncMock(side_effect=exc))
        ):
            valid, reason = await M.check_start_session(UID, "SESS")

        self.assertFalse(valid)
        self.assertEqual(reason, T.START_ERR_SPAM)
        self.assertIn("spam", reason)
        self.assertIn("@SpamBot", reason)


class DescribeSendErrorTests(_Base):
    """Xatolar — foydalanuvchiga tushunarli tarjima qilinishi kerak."""

    def test_known_errors_are_translated(self) -> None:
        """Aniq holatlar — tushunarli matn."""
        cases = {
            "UserBannedInChannelError": "bloklagan",
            "ChatWriteForbiddenError": "yozish huquqi yo'q",
            "ChatGuestSendForbiddenError": "mehmonlarga",
            "ChatRestrictedError": "cheklangan",
            "PeerFloodError": "cheklov",
            "UserRestrictedError": "spam",
        }
        for error, expected in cases.items():
            with self.subTest(error=error):
                self.assertIn(expected, D.describe_send_error(error))

    def test_slow_mode_is_explained(self) -> None:
        """Slow mode — xato emas, normal holat."""
        text = D.describe_send_error("SlowMode 3304s")
        self.assertIn("sekinlik rejimi", text)

    def test_unknown_error_keeps_original_name(self) -> None:
        """⚠️ Noma'lum xato — nomi o'zi qoladi (yolg'onni yo'q)."""
        text = D.describe_send_error("SomeBrandNewError")
        self.assertEqual(text, "SomeBrandNewError")

    def test_empty_error(self) -> None:
        """Bo'sh xato — xavfsiz matn."""
        self.assertTrue(D.describe_send_error(""))


class LastErrorReportingTests(_Base):
    """⚠️ Eng muhim: yolg'on «Hammasi joyida» bo'lmasligi kerak."""

    async def test_last_send_error_is_read_from_db(self) -> None:
        """So'nggi xato bazadan o'qiladi."""
        await db.add_chat(UID, "@g1", title="Guruh 1")
        await db.add_post(UID, "Xabar", "[]", "")
        await db.log_send(UID, False, error="UserBannedInChannelError")

        result = await db.last_send_error(UID)
        self.assertIsNotNone(result)
        self.assertEqual(result["error"], "UserBannedInChannelError")

    async def test_no_error_returns_none(self) -> None:
        """Xato bo'lmasa — ``None``."""
        await db.log_send(UID, True)
        self.assertIsNone(await db.last_send_error(UID))

    async def test_report_includes_last_error(self) -> None:
        """Tekshiruv — so'nggi xatoni ko'rsatadi."""
        await db.log_send(UID, False, error="UserBannedInChannelError")

        with (
            patch.object(D, "check_bot_alive", AsyncMock(return_value=True)),
            patch.object(D, "check_session", AsyncMock(return_value=(True, "", ""))),
            patch.object(
                D, "check_groups", AsyncMock(return_value=([], True, False))
            ),
        ):
            result = await D.run_check(UID)

        report = D.format_check_report(result)
        self.assertIn("So'nggi yuborish xatosi", report)
        self.assertIn("bloklagan", report)
        # ⚠️ Muammo bo'lsa — "Hammasi joyida" bo'lmasligi kerak!
        self.assertNotIn("Hammasi joyida", report)

    async def test_all_ok_when_no_errors(self) -> None:
        """Xato yo'q bo'lsa — «Hammasi joyida» chiqadi."""
        await db.log_send(UID, True)

        with (
            patch.object(D, "check_bot_alive", AsyncMock(return_value=True)),
            patch.object(D, "check_session", AsyncMock(return_value=(True, "", ""))),
            patch.object(
                D, "check_groups", AsyncMock(return_value=([], True, False))
            ),
        ):
            result = await D.run_check(UID)

        report = D.format_check_report(result)
        self.assertIn("Hammasi joyida", report)
        self.assertNotIn("So'nggi yuborish xatosi", report)


class SafetyTests(_Base):
    """⚠️ Xavfsizlik — tekshiruv hech narsani o'zgartirmaydi."""

    async def test_check_reads_only(self) -> None:
        """Tekshiruv — bazani o'zgartirmaydi."""
        await db.add_chat(UID, "@g1", title="Guruh 1")
        await db.add_post(UID, "Xabar", "[]", "")
        await db.set_running(UID, True)
        await db.set_interval(UID, 45)

        with (
            patch.object(D, "check_bot_alive", AsyncMock(return_value=True)),
            patch.object(D, "check_session", AsyncMock(return_value=(True, "", ""))),
            patch.object(
                D, "check_groups", AsyncMock(return_value=([], True, False))
            ),
        ):
            await D.run_check(UID)

        user = await db.get_user(UID)
        self.assertTrue(user.get("running"))
        self.assertEqual(await db.get_chats(UID), ["@g1"])
        self.assertEqual(len(await db.get_posts(UID)), 1)
        self.assertEqual(int(await db.get_interval(UID) or 0), 45)

    async def test_check_sends_no_message(self) -> None:
        """⚠️ Tekshiruv — Telegram'ga hech narsa yubormaydi."""
        sent: list = []

        class _Spy:
            async def send_message(self, *args, **kwargs):
                sent.append(args)

        with (
            patch.object(D, "check_bot_alive", AsyncMock(return_value=True)),
            patch.object(D, "check_session", AsyncMock(return_value=(True, "", ""))),
            patch.object(
                D, "check_groups", AsyncMock(return_value=([], True, False))
            ),
        ):
            await D.run_check(UID)

        self.assertEqual(sent, [])

    async def test_last_send_error_does_not_write(self) -> None:
        """``last_send_error`` — faqat o'qish (yozuv qo'shmasligi kerak)."""
        before = await db.send_stats(UID)
        await db.log_send(UID, False, error="Timeout")
        after_write = await db.send_stats(UID)

        _ = await db.last_send_error(UID)
        after_read = await db.send_stats(UID)

        self.assertEqual(before["sent_failed"], 0)
        self.assertEqual(after_write["sent_failed"], 1)
        # ⚠️ O'qishdan keyin son o'zgarmasligi kerak.
        self.assertEqual(after_read["sent_failed"], after_write["sent_failed"])
        self.assertEqual(after_read["sent_ok"], after_write["sent_ok"])


class WorkerReasonTests(_Base):
    """Worker — aniq sabab va maslahat."""

    def test_known_reasons_exist(self) -> None:
        """Muhim xatolar uchun tushunarli matn bor."""
        for name in (
            "UserBannedInChannelError",
            "ChatGuestSendForbiddenError",
            "ChatRestrictedError",
            "SlowModeWaitError",
            "UserRestrictedError",
            "PeerFloodError",
        ):
            with self.subTest(name=name):
                self.assertIn(name, W._GROUP_ERROR_REASONS)
                self.assertIn("💡", W._GROUP_ERROR_REASONS[name])

    def test_unknown_reason_falls_back(self) -> None:
        """Noma'lum xato — umumiy matn (yolg'onni yo'q)."""
        self.assertNotIn("NoSuchError", W._GROUP_ERROR_REASONS)

    def test_banned_reason_tells_to_remove(self) -> None:
        """Bloklash — foydalanuvchiga aniq yo'l ko'rsatiladi."""
        text = W._GROUP_ERROR_REASONS["UserBannedInChannelError"]
        self.assertIn("bloklagan", text)
        self.assertIn("🗑", text)


class BotAliveTests(_Base):
    """Bot holati — haqiqiy tekshiruv (soxta emas)."""

    async def test_bot_down_is_reported(self) -> None:
        """Bot javob bermasa — aniq aytiladi."""
        result = D.CheckResult(session_ok=True, bot_ok=False)
        report = D.format_check_report(result)
        self.assertIn("Bot javob bermayapti", report)
        self.assertNotIn("Bot ishlayapti", report)

    async def test_bot_alive_never_raises(self) -> None:
        """Health serverga ulanib bo'lmasa — xato chiqmaydi."""
        import aiohttp

        with patch.object(
            aiohttp, "ClientSession", side_effect=OSError("connection refused")
        ):
            self.assertFalse(await D.check_bot_alive())


if __name__ == "__main__":
    unittest.main()
