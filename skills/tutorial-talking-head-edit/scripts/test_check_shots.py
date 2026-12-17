#!/usr/bin/env python3
"""独立测试切点 CSV 检查器的通过、短镜头和区间错误。"""
import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("check_shots.py")
SPEC = importlib.util.spec_from_file_location("check_shots", SCRIPT)
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


def rows(items):
    return [
        {"row": index, "line": index + 1, "start": start, "end": end,
         "frames": end - start, "transition": transition}
        for index, (start, end, transition) in enumerate(items, 1)
    ]


class ShotCheckTests(unittest.TestCase):
    def test_complete_timeline_passes_and_counts_fades(self):
        report = CHECK.inspect(rows([(0, 90, "start"), (90, 180, "fade")]), 30, 180)
        self.assertTrue(report["ok"])
        self.assertEqual(report["shot_count"], 2)
        self.assertEqual(report["known_fade_count"], 1)
        self.assertEqual(report["shots_under_3_seconds"], [])

    def test_short_group_is_reported(self):
        report = CHECK.inspect(rows([(0, 40, "start"), (40, 120, "cut")]), 25, 120)
        self.assertFalse(report["ok"])
        self.assertEqual([(row["row"], row["frames"]) for row in report["shots_under_3_seconds"]], [(1, 40)])
        self.assertEqual(report["shots_under_3_seconds"][0]["seconds"], 1.6)
        self.assertIn("shorter_than_3_seconds", {issue["type"] for issue in report["issues"]})

    def test_unknown_prevents_transition_pass(self):
        report = CHECK.inspect(rows([(0, 90, "start"), (90, 180, "unknown")]), 30, 180)
        self.assertFalse(report["ok"])
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["unknown_transition_count"], 1)
        self.assertEqual(report["unknown_transitions"][0]["frame"], 90)

    def test_more_than_three_known_fades_exceeds_existing_limit(self):
        report = CHECK.inspect(
            rows([
                (0, 100, "start"), (100, 200, "fade"), (200, 300, "fade"),
                (300, 400, "fade"), (400, 500, "fade"),
            ]),
            25,
            500,
        )
        self.assertFalse(report["ok"])
        self.assertEqual(report["known_fade_count"], 4)
        self.assertIn("fade_limit", {issue["type"] for issue in report["issues"]})

    def test_unknown_does_not_mask_failures_then_recheck(self):
        # 脱敏压缩样段。25 fps 下，长组拉高均值，仍有 63 帧短组和超额淡变。
        def check(cut, transition, ending):
            return CHECK.inspect(rows([
                (0, cut, "start"), (cut, 162, "fade"), (162, 237, "fade"),
                (237, 312, "fade"), (312, 387, transition), (387, 462, ending),
            ]), 25, 462)

        for ending, status in (("unknown", "incomplete"), ("cut", "failed")):
            with self.subTest(ending=ending):
                report = check(99, "fade", ending)
                self.assertFalse(report["ok"])
                self.assertEqual(report["status"], status)
                self.assertEqual({issue["type"] for issue in report["issues"]},
                                 {"shorter_than_3_seconds", "fade_limit"})
        # 模拟修片后的新切点。只验证表内 75 帧和 3 处淡变的边界。
        corrected = check(87, "cut", "cut")
        self.assertTrue(corrected["ok"])
        self.assertEqual((corrected["shortest_seconds"], corrected["known_fade_count"]), (3, 3))

    def test_fractional_fps_is_exact(self):
        fps = CHECK.Fraction(30000, 1001)
        report = CHECK.inspect(rows([(0, 90_000, "start")]), fps, 90_000)
        self.assertTrue(report["ok"])
        self.assertEqual(report["mean_seconds"], 3003.0)

    def test_gaps_overlaps_reverse_order_and_wrong_ends_fail(self):
        cases = [
            ([(0, 90, "start"), (100, 180, "cut")], 180, "gap"),
            ([(0, 100, "start"), (90, 180, "cut")], 180, "overlap"),
            ([(90, 120, "start"), (0, 180, "cut")], 180, "reverse_order"),
            ([(0, 90, "start"), (90, 170, "cut")], 180, "last_frame"),
            ([(0, 90, "start"), (90, 90, "cut")], 90, "non_positive_duration"),
        ]
        for items, total, expected in cases:
            with self.subTest(expected=expected):
                report = CHECK.inspect(rows(items), 30, total)
                self.assertFalse(report["ok"])
                self.assertIn(expected, {issue["type"] for issue in report["issues"]})

    def test_csv_allows_extra_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "shots.csv"
            with path.open("w", encoding="utf-8", newline="") as output:
                writer = csv.writer(output)
                writer.writerow(["start", "end", "transition", "note"])
                writer.writerow([0, 90, "start", "opening"])
            self.assertEqual(CHECK.read_csv(path)[0]["end"], 90)


if __name__ == "__main__":
    unittest.main()
