#!/usr/bin/env python3
"""Make a portable, offline side-by-side MP4 comparison with one audio source."""
import argparse
import json
import math
import os
from fractions import Fraction
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata


def label(value):
    if (any(unicodedata.category(c) in ("Cc", "Cs", "Zl", "Zp") for c in value)
            or not any(c.isprintable() and not c.isspace() for c in value)):
        raise argparse.ArgumentTypeError("Use a visible, single-line label.")
    return value.strip()


def parse_sar(value):
    text = str(value or "").strip()
    if not text or text.upper() == "N/A":
        return Fraction(1, 1)
    try:
        parsed = Fraction(text.replace(":", "/"))
    except (ValueError, ZeroDivisionError):
        return Fraction(1, 1)
    return parsed if parsed > 0 else Fraction(1, 1)


def probe(path, key):
    if not path.is_file() or path.suffix.lower() != ".mp4":
        raise ValueError(f"{key} must be a local MP4 file.")
    fields = ("stream=codec_type,codec_name,width,height,sample_aspect_ratio,"
              "avg_frame_rate,r_frame_rate,duration:stream_disposition=attached_pic:"
              "stream_side_data=rotation:format=duration")
    run = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                          "-f", "mov", "-show_entries", fields, "-of", "json", "-i", str(path)],
                         stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    if run.returncode:
        raise ValueError(f"ffprobe could not read {key}. Check the file or re-export it.")
    try:
        data = json.loads(run.stdout)
        video = next(s for s in data["streams"] if s.get("codec_type") == "video"
                     and not (s.get("disposition") or {}).get("attached_pic"))
        audio = [s for s in data["streams"] if s.get("codec_type") == "audio"]
        width, height = int(video["width"]), int(video["height"])
        if width <= 0 or height <= 0:
            raise ValueError
        ratio = width * parse_sar(video.get("sample_aspect_ratio")) / height
        if any((s.get("rotation") or 0) % 180 == 90 for s in (video.get("side_data_list") or [])):
            ratio = 1 / ratio
            width, height = height, width
        duration = float(video.get("duration") or (data.get("format") or {})["duration"])
        fps = float(Fraction(video["avg_frame_rate"] if video.get("avg_frame_rate")
                            not in (None, "0/0") else video["r_frame_rate"]))
        if not (math.isfinite(duration) and duration > 0 and fps > 0 and ratio > 0):
            raise ValueError
    except (KeyError, StopIteration, TypeError, AttributeError, ArithmeticError, ValueError) as error:
        raise ValueError(f"{key} needs a video track with usable dimensions, frame rate and duration.") from error
    if video.get("codec_name") != "h264" or any(s.get("codec_name") != "aac" for s in audio):
        raise ValueError(f"Export {key} as H.264 MP4 with AAC audio or no audio.")
    return dict(file=key + ".mp4", width=width, height=height, ratio=float(ratio),
                duration=duration, fps=fps, audio=bool(audio))


def intervals(values, end):
    loops = []
    for entry in values:
        match = re.fullmatch(r"\s*(\d*\.?\d+)\s*-\s*(\d*\.?\d+)\s*=(.+)", entry)
        if not match:
            raise ValueError("Specify each loop as START-END=Name with times in seconds.")
        start, stop = map(float, match.group(1, 2))
        if not 0 <= start < stop <= end:
            raise ValueError(f"Loop times must increase within 0 to {end:g} seconds.")
        loops.append(dict(start=start, end=stop, name=label(match.group(3))))
    return loops or [dict(start=0, end=end, name="Full comparison")]


def build(args):
    dest = Path(os.path.abspath(args.output.expanduser()))
    if dest.exists() or dest.is_symlink():
        raise ValueError("Choose a new output folder. The requested path exists.")
    if bool(args.left_alt) != bool(args.right_alt):
        raise ValueError("Use --left-alt and --right-alt together.")
    paths = {"left": args.left, "right": args.right}
    if args.left_alt:
        paths.update({"left-alt": args.left_alt, "right-alt": args.right_alt})
    paths = {key: path.expanduser().resolve() for key, path in paths.items()}
    for key, source in paths.items():
        if not source.is_file() or source.suffix.lower() != ".mp4":
            raise ValueError(f"{key} must be a local MP4 file.")
    if not shutil.which("ffprobe"):
        raise ValueError("Install FFmpeg with ffprobe on PATH.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".video-review-", dir=dest.parent) as temp:
        out_stage = Path(temp) / "out"
        out_stage.mkdir()
        # Copy first, then probe the staged copies so inspected metadata always matches shipped bytes.
        staged = {}
        for key, source in paths.items():
            target = out_stage / (key + ".mp4")
            with source.open("rb") as original, target.open("xb") as copy:
                shutil.copyfileobj(original, copy, length=1024 * 1024)
            staged[key] = target
        clips = {key: probe(target, key) for key, target in staged.items()}
        durations = [c["duration"] for c in clips.values()]
        end = min(durations)
        config = dict(title=args.title, labels=[args.left_label, args.right_label],
                      clips=clips, end=end, loops=intervals(args.loop, end))
        template = (Path(__file__).resolve().parents[1] / "assets/player.html").read_text(encoding="utf-8")
        # Keep labels in inert JSON and prevent a label from closing the script tag.
        content = json.dumps(config, allow_nan=False).replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
        if template.count("__PLAYER_DATA__") != 1:
            raise ValueError("Missing player configuration slot.")
        html = template.replace("__PLAYER_DATA__", content)
        with (out_stage / "Compare.html").open("x", encoding="utf-8") as page:
            page.write(html)
        if dest.exists() or dest.is_symlink():
            raise ValueError("Choose a new output folder. The requested path exists.")
        out_stage.rename(dest)
    for key, c in clips.items():
        print(f"{key}   {c['width']} × {c['height']}   {c['fps']:g} fps   "
              f"{c['duration']:g} s   {'AAC' if c['audio'] else 'silent'}")
    if max(durations) != end:
        print(f"Different durations. All views stop at the shared limit of {end:g} seconds.")
    print(dest / "Compare.html")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("left", "right"):
        p.add_argument("--" + key, type=Path, required=True, help="Local H.264 MP4 with optional AAC")
        p.add_argument("--" + key + "-label", type=label, default=key.title())
        p.add_argument("--" + key + "-alt", type=Path, help="Matching alternate format")
    p.add_argument("--title", type=label, default="Video review")
    p.add_argument("--output", type=Path, required=True, help="New folder for the player and media copies")
    p.add_argument("--loop", action="append", default=[], metavar="START-END=Name",
                   help="Loop interval in seconds. Repeat to add more.")
    try:
        build(p.parse_args())
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError, argparse.ArgumentTypeError) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
