#!/usr/bin/env python3
"""只读核对逐镜帧区间的连续性、三秒时长和转场标记。"""
import argparse
import csv
import json
import re
import sys
from fractions import Fraction
from pathlib import Path


REQUIRED = {"start", "end", "transition"}
TRANSITIONS = {"start", "cut", "fade", "unknown"}


def nonnegative_frame(value, row_number, field):
    text = (value or "").strip()
    if not re.fullmatch(r"\d+", text):
        raise ValueError(f"第 {row_number} 行 {field} 必须是非负整数帧")
    return int(text)


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            raise ValueError("CSV 缺少表头")
        missing = REQUIRED - set(reader.fieldnames)
        if missing:
            raise ValueError("CSV 缺少必需列：" + ", ".join(sorted(missing)))
        rows = []
        for line, raw in enumerate(reader, 2):
            if None in raw:
                raise ValueError(f"第 {line} 行字段数多于表头，请在表头列中命名额外字段")
            values = [raw.get(field) or "" for field in reader.fieldnames]
            if not raw or all(not value.strip() for value in values):
                continue
            start = nonnegative_frame(raw.get("start"), line, "start")
            end = nonnegative_frame(raw.get("end"), line, "end")
            transition = (raw.get("transition") or "").strip().lower()
            if transition not in TRANSITIONS:
                raise ValueError(
                    f"第 {line} 行 transition 必须是 start、cut、fade 或 unknown"
                )
            rows.append({
                "row": len(rows) + 1,
                "line": line,
                "start": start,
                "end": end,
                "frames": end - start,
                "transition": transition,
            })
    if not rows:
        raise ValueError("CSV 没有镜头记录")
    return rows


def inspect(rows, fps, total_frames):
    issues = []
    transitions = []
    if rows[0]["transition"] != "start":
        issues.append({
            "type": "first_transition",
            "row": 1,
            "frame": rows[0]["start"],
            "message": "首行 transition 必须为 start",
        })
    if rows[0]["start"] != 0:
        issues.append({
            "type": "first_frame",
            "row": 1,
            "frame": rows[0]["start"],
            "message": "首个镜头必须从第 0 帧开始",
        })

    for row in rows:
        if row["frames"] <= 0:
            issues.append({
                "type": "non_positive_duration",
                "row": row["row"],
                "frame": row["start"],
                "frames": row["frames"],
                "message": "镜头时长必须大于 0 帧",
            })
        if row["end"] > total_frames:
            issues.append({
                "type": "out_of_range",
                "row": row["row"],
                "frame": row["end"],
                "message": "镜头结束帧超出预期总帧数",
            })
        if row["transition"] in {"cut", "fade", "unknown"}:
            transitions.append({
                "row": row["row"],
                "frame": row["start"],
                "type": row["transition"],
            })
        if row["row"] > 1 and row["transition"] == "start":
            issues.append({
                "type": "unexpected_start",
                "row": row["row"],
                "frame": row["start"],
                "message": "只有首行可使用 start",
            })

    for previous, current in zip(rows, rows[1:]):
        if current["start"] < previous["start"]:
            issues.append({
                "type": "reverse_order",
                "row": current["row"],
                "frame": current["start"],
                "message": "起始帧倒序",
            })
        if current["start"] < previous["end"]:
            issues.append({
                "type": "overlap",
                "row": current["row"],
                "frame": current["start"],
                "previous_end": previous["end"],
                "message": "镜头区间重叠",
            })
        elif current["start"] > previous["end"]:
            issues.append({
                "type": "gap",
                "row": current["row"],
                "frame": previous["end"],
                "gap_end": current["start"],
                "message": "镜头之间存在未覆盖区间",
            })

    if rows[-1]["end"] != total_frames:
        issues.append({
            "type": "last_frame",
            "row": rows[-1]["row"],
            "frame": rows[-1]["end"],
            "expected": total_frames,
            "message": "最后一个镜头结束帧与预期总帧数不符",
        })

    positive = [row for row in rows if row["frames"] > 0]
    short = [
        {
            "row": row["row"],
            "start": row["start"],
            "end": row["end"],
            "frames": row["frames"],
            "seconds": float(Fraction(row["frames"], 1) / fps),
            "transition": row["transition"],
        }
        for row in positive
        if Fraction(row["frames"], 1) / fps < 3
    ]
    durations = [Fraction(row["frames"], 1) / fps for row in positive]
    mean_duration = sum(durations, Fraction()) / len(durations) if durations else None
    for short_row in short:
        issues.append({
            "type": "shorter_than_3_seconds",
            "row": short_row["row"],
            "frame": short_row["start"],
            "frames": short_row["frames"],
            "seconds": short_row["seconds"],
            "message": "镜头组短于 3 秒",
        })
    if mean_duration is not None and mean_duration < 3:
        issues.append({
            "type": "mean_shorter_than_3_seconds",
            "message": "平均镜头组时长短于 3 秒",
        })
    unknown = [point for point in transitions if point["type"] == "unknown"]
    fade_count = sum(point["type"] == "fade" for point in transitions)
    if fade_count > 3:
        issues.append({
            "type": "fade_limit",
            "count": fade_count,
            "limit": 3,
            "message": "淡入淡出次数超过现有上限 3 次",
        })
    passed = not issues and not unknown

    return {
        "ok": passed,
        "status": "incomplete" if unknown else "passed" if passed else "failed",
        "fps": str(fps),
        "expected_frames": total_frames,
        "shot_count": len(rows),
        "mean_seconds": float(mean_duration) if mean_duration is not None else None,
        "shortest_seconds": float(min(durations)) if durations else None,
        "shots_under_3_seconds": short,
        "known_fade_count": fade_count,
        "unknown_transition_count": len(unknown),
        "unknown_transitions": unknown,
        "issues": issues,
        "note": "按主对象和实际画面切点填写。工具只核对 CSV，不识别画面切点；unknown 会阻止转场检查通过。",
    }


def positive_fraction(value, label):
    try:
        result = Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError(f"{label} 须为正整数或分数") from error
    if result <= 0:
        raise argparse.ArgumentTypeError(f"{label} 须大于 0")
    return result


def positive_integer(value):
    try:
        result = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("--frames 须为正整数") from error
    if result <= 0:
        raise argparse.ArgumentTypeError("--frames 须为正整数")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="UTF-8 CSV，至少包含 start,end,transition 列")
    parser.add_argument("--fps", required=True, type=lambda value: positive_fraction(value, "--fps"))
    parser.add_argument("--frames", required=True, type=positive_integer, help="预期总帧数")
    args = parser.parse_args(argv)
    try:
        report = inspect(read_csv(args.csv), args.fps, args.frames)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        print(json.dumps({"ok": False, "status": "failed", "error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
