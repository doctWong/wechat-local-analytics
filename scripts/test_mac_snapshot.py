import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import mac_snapshot as mac


class SnapshotTest(unittest.TestCase):
    @patch("mac_snapshot.check_closed")
    def test_copy(self, check):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "模拟 账号"
            db = src / "db_storage"
            db.mkdir(parents=True)
            dest = Path(tmp) / "副本"
            (db / "test.db").write_bytes(b"test")
            with self.assertRaises(ValueError):
                mac.snapshot(src, src / "nested")
            check.side_effect = [None, ValueError("reopened")]
            with self.assertRaises(ValueError):
                mac.snapshot(src, dest)
            self.assertFalse(dest.exists())
            check.side_effect = None
            mac.snapshot(src, dest)
            self.assertTrue((dest / mac.MARK).exists())
            self.assertEqual((dest / "db_storage/test.db").read_bytes(), b"test")
            with self.assertRaises(ValueError):
                mac.snapshot(src, dest)

    @patch("mac_snapshot.sys.stdin.isatty", return_value=True)
    @patch("builtins.input", side_effect=["2", ""])
    def test_select(self, prompt, tty):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with self.assertRaises(ValueError):
                mac.choose_account(base)
            a, b = base / "a_1111", base / "b_2222"
            (a / "db_storage").mkdir(parents=True)
            self.assertEqual(mac.choose_account(base), a)
            (b / "db_storage").mkdir(parents=True)
            self.assertEqual(mac.choose_account(base), b)
            with self.assertRaises(ValueError):
                mac.choose_account(base)
            self.assertEqual(mac.choose_account(base, "1111"), a)
            with self.assertRaises(ValueError):
                mac.choose_account(base, "9999")
