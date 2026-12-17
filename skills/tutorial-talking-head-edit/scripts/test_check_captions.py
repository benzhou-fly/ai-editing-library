"""Run from the skill root with python3 -B scripts/test_check_captions.py."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from check_captions import han


class HanCount(unittest.TestCase):
    def test_limit_with_extensions_and_compatibility(self):
        for cp in (0x3007, 0x3021, 0x303A, 0x3400, 0xF900, 0x20000, 0x2A700, 0x2B740,
                   0x2B820, 0x2CEB0, 0x2EBF0, 0x2F800, 0x30000, 0x31350, 0x323B0, 0x33479):
            with self.subTest(codepoint=hex(cp)):
                self.assertEqual(han("汉" * 13 + chr(cp)), 14)

    def test_punctuation_repeat_radicals_and_reserved(self):
        self.assertEqual(han("汉" * 13 + "々、，。〻⼀A2" + chr(0x3347A)), 13)


class CaptionSplitTests(unittest.TestCase):
    # 脱敏样段。混排满 13 个汉字，末句 13 帧。可读性仍需在手机尺寸实看。
    first = "现在让 AI 帮你挑出最清晰的照片"
    old = f"1\n00:00:00,000 --> 00:00:02,720\n{first}\n只留四张"
    split = (f"1\n00:00:00,000 --> 00:00:02,200\n{first}\n\n"
             "2\n00:00:02,200 --> 00:00:02,720\n只留四张")

    def check(self, text, expected_code):
        with tempfile.TemporaryDirectory() as directory:
            old, new = (Path(directory) / name for name in ("old.srt", "new.srt"))
            old.write_text(self.old, encoding="utf-8")
            new.write_text(text, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", Path(__file__).with_name("check_captions.py"),
                 new, "--fps", "25", "--frames", "68", "--baseline", old],
                capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, expected_code, result.stderr or result.stdout)
            report = json.loads(result.stdout)
            self.assertEqual(report["ok"], expected_code == 0)
            return report

    def test_reject_two_lines_then_preserve_words_and_frames(self):
        self.assertIn("第 1 条出现换行", self.check(self.old, 1)["issues"])
        report = self.check(self.split, 0)
        self.assertTrue(report["same_text"] and report["same_coverage"])
        self.assertEqual((report["max_han"], report["min_frames"]), (13, 13))
        # 将末句首字移到上句。文案和覆盖不变，仍应拦下 14 字。
        long = self.split.replace(self.first, self.first + "只").replace("只留", "留")
        self.assertIn("第 1 条含 14 个汉字", self.check(long, 1)["issues"])

    def test_changed_word_and_one_frame_gap_are_distinct(self):
        changed = self.check(self.split.replace("四张", "三张"), 1)
        self.assertFalse(changed["same_text"])
        self.assertTrue(changed["same_coverage"])
        gap = self.check(self.split.replace("02,200 -->", "02,240 -->"), 1)
        self.assertTrue(gap["same_text"])
        self.assertFalse(gap["same_coverage"])


if __name__ == "__main__":
    unittest.main()
