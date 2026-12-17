#!/usr/bin/env python3
"""离线检查 UTF-8 SRT 的单行、汉字数和时序。不会改写文件，字数不能证明实际排版合格。"""
import argparse
import html
import json
import re
import sys
import unicodedata
from fractions import Fraction
from pathlib import Path


def stamp(value):
    match = re.fullmatch(r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})", value.strip())
    if not match:
        raise ValueError(f"时间码格式有误 {value!r}")
    h, m, s, ms = map(int, match.groups())
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def read(path):
    data = path.read_text(encoding="utf-8-sig").strip()
    if not data:
        raise ValueError("字幕文件为空")
    for n, block in enumerate(re.split(r"\n(?:[ \t]*\n)+", data), 1):
        lines = block.split("\n")
        if len(lines) < 2 or not lines[0].strip().isdigit() or lines[1].count("-->") != 1:
            raise ValueError(f"第 {n} 段缺少序号或时间码，请检查空行分隔")
        start, end = map(stamp, lines[1].split("-->"))
        raw = re.sub(r"<br\s*/?>|\\N", "\n", "\n".join(lines[2:]), flags=re.I)
        yield start, end, html.unescape(re.sub(r"</?(?:b|u|i|font)(?:\s[^>]*)?>", "", raw, flags=re.I))


# Unicode 17.0, same assigned ranges as components/motion.js, independent of Python's UCD.
HAN = re.compile(
    r"[\u3007\u3021-\u3029\u3038-\u303A\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFA6D\uFA70-\uFAD9"
    r"\U00020000-\U0002A6DF\U0002A700-\U0002B81D\U0002B820-\U0002CEAD\U0002CEB0-\U0002EBE0"
    r"\U0002EBF0-\U0002EE5D\U0002F800-\U0002FA1D\U00030000-\U0003134A\U00031350-\U00033479]"
)


def han(text):
    return len(HAN.findall(text))


def inspect(path, args, issues, baseline=False):
    intervals, words, counts, lengths = [], [], [], []
    prev_start = prev_end = prev_frame = 0

    def frame(ms):
        return int(ms * args.fps / 1000 + Fraction(1, 2))

    for n, (start, end, text) in enumerate(read(path), 1):
        a, b = frame(start), frame(end)
        label = ("基线" if baseline else "") + f"第 {n} 条"
        if end <= start:
            issues.append(label + "时长非正")
        if b <= a:
            issues.append(label + "取整后不足一帧")
        if start < prev_start:
            issues.append(label + "时间倒序")
        if start < prev_end or a < prev_frame:
            issues.append(label + "时间或取整后帧区间重叠")
        if args.frames is not None and b > args.frames:
            issues.append(label + "超出成片总帧数")
        if not text.strip():
            issues.append(label + "为空")
        count = han(text)
        if not baseline:
            if len(text.splitlines()) > 1 or text.endswith(("\n", "\r")):
                issues.append(label + "出现换行")
            if count > args.max_han:
                issues.append(label + f"含 {count} 个汉字")
        if a < b:
            intervals.append((a, b))
        words.append(text)
        counts.append(count)
        lengths.append(b-a)
        prev_start, prev_end, prev_frame = start, end, b
    coverage = []
    for a, b in sorted(intervals):
        if coverage and a <= coverage[-1][1]:
            coverage[-1] = (coverage[-1][0], max(b, coverage[-1][1]))
        else:
            coverage.append((a, b))
    stats = dict(cues=len(counts), max_han=max(counts), min_frames=min(lengths),
                 covered_frames=sum(b-a for a, b in coverage))
    return stats, re.sub(r"\s+", "", unicodedata.normalize("NFC", "".join(words))), coverage


def fps(value):
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as err:
        raise argparse.ArgumentTypeError("帧率必须是有效数字或分数") from err


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("srt", type=Path)
    parser.add_argument("--fps", type=fps, required=True, help="成片帧率，支持分数")
    parser.add_argument("--frames", type=int, help="成片总帧数")
    parser.add_argument("--max-han", type=int, default=13, help="单条汉字上限，默认 13")
    parser.add_argument("--baseline", type=Path, help="仅拆句时对比旧 SRT 文案和有字幕帧区间")
    args = parser.parse_args()
    if args.fps <= 0 or args.max_han <= 0 or (args.frames is not None and args.frames <= 0):
        parser.error("帧率、总帧数和字数上限须为正")
    issues = []
    try:
        stats, words, intervals = inspect(args.srt, args, issues)
        if args.baseline:
            old, before, previous = inspect(args.baseline, args, issues, True)
            stats.update(baseline_cues=old["cues"], same_text=words == before,
                         same_coverage=intervals == previous)
            if words != before:
                issues.append("与基线文案有差异")
            if intervals != previous:
                issues.append("与基线有字幕帧区间不同")
    except (OSError, ValueError) as err:
        print(json.dumps(dict(ok=False, error=str(err)), ensure_ascii=False))
        return 2
    print(json.dumps(dict(ok=not issues, fps=str(args.fps), **stats, issues=issues), ensure_ascii=False))
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
