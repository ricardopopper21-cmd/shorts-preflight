"""Offline video and subtitle checks for short-form exports."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys

__version__ = "0.1.0"


def probe(path):
    if not path.is_file():
        raise ValueError("Video file does not exist.")
    entries = (
        "stream=width,height,time_base,duration_ts,sample_aspect_ratio:"
        "stream_side_data=rotation:frame=best_effort_timestamp:format=duration"
    )
    command = [
        "ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-select_streams", "V:0", "-show_entries", entries,
        "-of", "json", str(path.resolve()),
    ]
    try:
        result = subprocess.run(command, capture_output=True, timeout=120, check=True)
    except FileNotFoundError as exc:
        raise ValueError("Install FFmpeg and add ffprobe to PATH.") from exc
    except subprocess.SubprocessError as exc:
        raise ValueError("ffprobe could not finish. Check the file or try a shorter clip.") from exc
    if result.stderr.strip():
        raise ValueError("ffprobe reported decoding errors. Check the source file.")
    return json.loads(result.stdout)


def check_video(data, width, height, fps, seconds):
    """Compare every frame's presentation time against the requested timeline."""
    if not data.get("streams"):
        raise ValueError("No video track found.")
    track = data["streams"][0]
    try:
        w, h = track["width"], track["height"]
        tick = Fraction(track["time_base"])
        duration = int(track["duration_ts"]) * tick
        runtime = Fraction(data["format"]["duration"])
        frames = [int(f["best_effort_timestamp"]) for f in data["frames"]]
    except (KeyError, ValueError, ZeroDivisionError, TypeError) as exc:
        raise ValueError("Missing video timing data. Try an MP4 export.") from exc
    if not frames or tick <= 0 or duration <= 0 or runtime <= 0:
        raise ValueError("No usable frames or duration.")
    rotation = next((s["rotation"] for s in track.get("side_data_list", [])
                     if "rotation" in s), 0) % 360
    problems = []
    if rotation in (90, 270):
        w, h = h, w
    elif rotation not in (0, 180):
        problems.append("Unsupported rotation. Bake the rotation into your export.")
    if (w, h) != (width, height):
        problems.append(f"Display size is {w}x{h}. Export at {width}x{height}.")
    if track.get("sample_aspect_ratio", "1:1") not in ("1:1", "N/A"):
        problems.append("Use square pixels for the requested display size.")
    for name, actual in (("Video", duration), ("Container", runtime)):
        if abs(actual - seconds) > Fraction(1, 1_000_000):
            problems.append(f"{name} lasts {float(actual):.6f}s. Target is {float(seconds):g}s.")
    expected = seconds * fps
    if expected.denominator == 1 and len(frames) != expected:
        problems.append(f"Found {len(frames)} frames. Expected {expected}.")
    if tick > 1 / fps:
        problems.append("Time base is too coarse to confirm the requested frame rate.")
    else:
        for i, pts in enumerate(frames):
            drift = abs((pts - frames[0]) * tick - i / fps)
            if (i and pts <= frames[i - 1]) or drift > tick:
                problems.append(f"Frame {i + 1} is off the {fps} fps grid. Check for variable frame rate.")
                break
    return {
        "width": w, "height": h, "frames": len(frames),
        "video_seconds": float(duration), "container_seconds": float(runtime),
    }, problems, min(duration, runtime, seconds)


STAMP = r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})"
TIMING = re.compile(STAMP + r"[ \t]+-->[ \t]+" + STAMP, re.ASCII)


def milliseconds(parts):
    hour, minute, second, ms = map(int, parts)
    return ((hour * 60 + minute) * 60 + second) * 1000 + ms


def check_srt(text, limit):
    """Return block count and issues without copying caption text into reports."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return 0, ["Empty subtitle file."]
    blocks = re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", text)
    problems = []
    latest_end = 0
    for number, block in enumerate(blocks, 1):
        lines = block.splitlines()
        label = f"SRT block {number}"
        if len(lines) < 2 or not lines[0].strip().isascii() or not lines[0].strip().isdigit():
            problems.append(f"{label} needs a numeric index and timing line.")
            continue
        match = TIMING.fullmatch(lines[1].strip())
        if not match:
            problems.append(f"{label} needs HH:MM:SS,mmm --> HH:MM:SS,mmm.")
            continue
        if not any(line.strip() for line in lines[2:]):
            problems.append(f"{label} has no caption text.")
        if any("-->" in line for line in lines[2:]):
            problems.append(f"{label} may need a blank line before the next cue.")
        start = milliseconds(match.groups()[:4])
        end = milliseconds(match.groups()[4:])
        if start >= end:
            problems.append(f"{label} must end after it starts.")
            continue
        if start < latest_end:
            problems.append(f"{label} overlaps an earlier cue or is out of order.")
        if end > limit * 1000:
            problems.append(f"{label} ends beyond {float(limit):g}s.")
        latest_end = max(latest_end, end)
    return len(blocks), problems


def positive(value):
    try:
        result = Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("Use a number or fraction.") from exc
    if result <= 0:
        raise argparse.ArgumentTypeError("Value must be positive.")
    return result


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", nargs="?", type=Path, help="Local short video, preferably MP4")
    parser.add_argument("--srt", type=Path, help="UTF-8 SubRip file, also works alone")
    parser.add_argument("--size", default="1080x1920", help="Display size (default 1080x1920)")
    parser.add_argument("--fps", type=positive, default=Fraction(60), help="Target rate (default 60)")
    parser.add_argument("--seconds", type=positive, default=Fraction(60), help="Target runtime (default 60)")
    parser.add_argument("--json", action="store_true", help="Print a machine-readable report")
    parser.add_argument("--version", action="version", version=__version__)
    options = parser.parse_args(args)
    if not options.video and not options.srt:
        parser.error("Provide a video, --srt, or both.")
    if not re.fullmatch(r"[1-9][0-9]{0,5}x[1-9][0-9]{0,5}", options.size):
        parser.error("Use a size such as 1080x1920.")
    width, height = map(int, options.size.split("x"))
    limit = options.seconds
    stats, problems = {}, []
    try:
        if options.video:
            stats, problems, limit = check_video(
                probe(options.video), width, height, options.fps, options.seconds
            )
        if options.srt:
            text = options.srt.read_text(encoding="utf-8-sig")
            stats["subtitle_blocks"], issues = check_srt(text, limit)
            problems.extend(issues)
        code = int(bool(problems))
    except (OSError, UnicodeError):
        problems.append("Cannot read input. Check file permissions and UTF-8 subtitle encoding.")
        code = 2
    except (ValueError, OverflowError) as exc:
        problems.append(str(exc))
        code = 2
    status = ("PASS", "FAIL", "ERROR")[code]
    if options.json:
        print(json.dumps({"status": status, "observed": stats, "issues": problems}, indent=2))
    else:
        print(status, *(f"{key}={value}" for key, value in stats.items()))
        for issue in problems:
            print(" -", issue)
    return code


if __name__ == "__main__":
    sys.exit(main())
