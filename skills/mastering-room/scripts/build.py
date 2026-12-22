#!/usr/bin/env python3
"""Build a self-contained, loudness-matched listening room for aligned mixes."""

import argparse
import base64
import html
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unicodedata

RATE = 48000
TIMEOUT_SECONDS = 300
TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "player.html"
RAW = ["-f", "f32le", "-ar", str(RATE), "-ac", "2"]
AUDIO_FORMATS = "wav,flac,aiff,mp3,ogg,caf,matroska,webm,mov,mp4,m4a,3gp,3g2,mj2"
ALLOWED_DEMUXERS = {
    "wav": "wav",
    "flac": "flac",
    "aiff": "aiff",
    "mp3": "mp3",
    "ogg": "ogg",
    "caf": "caf",
    "matroska,webm": "matroska",
    "mov,mp4,m4a,3gp,3g2,mj2": "mov",
}


def run(command):
    result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True,
                            text=True, errors="replace", timeout=TIMEOUT_SECONDS)
    if result.returncode:
        raise ValueError(f"{command[0]} failed. {result.stderr.strip()[-900:]}")
    return result


def probe(path):
    result = run(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                  "-format_whitelist", AUDIO_FORMATS,
                  "-select_streams", "a:0", "-show_entries",
                  "stream=channels,sample_rate,time_base,duration_ts:format=format_name",
                  "-of", "json", "-i", str(path)])
    try:
        parsed = json.loads(result.stdout)
    except ValueError as error:
        raise ValueError(f"ffprobe returned unreadable metadata for {path.name}") from error
    fmt = (parsed.get("format") or {}).get("format_name", "")
    demuxer = ALLOWED_DEMUXERS.get(fmt)
    if not demuxer:
        raise ValueError(
            f"Unsupported audio container for {path.name}. Use WAV, FLAC, AIFF, MP3, M4A/MP4, OGG, or CAF."
        )
    streams = parsed.get("streams")
    if not streams or not isinstance(streams[0], dict):
        raise ValueError(f"No audio stream in {path.name}")
    stream = dict(streams[0])
    stream["demuxer"] = demuxer
    return stream


def ffmpeg(path, *args, raw=False, meter=False, demuxer=None):
    input_opts = RAW if raw else (["-format_whitelist", AUDIO_FORMATS, *(["-f", demuxer] if demuxer else [])])
    return run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror",
                "-loglevel", "info" if meter else "error", "-protocol_whitelist",
                "file", *input_opts, "-i", str(path), "-map", "0:a:0",
                "-map_metadata", "-1", *args])


def decode(source, pcm):
    info = probe(source)
    channels = info.get("channels")
    if channels not in (1, 2):
        raise ValueError(f"Use a mono or stereo source for {source.name}")
    mono = "pan=stereo|c0=c0|c1=c0," if channels == 1 else ""
    ffmpeg(source, "-af", mono + f"aresample={RATE}:osf=flt", "-c:a",
           "pcm_f32le", *RAW, str(pcm), demuxer=info["demuxer"])
    return pcm.stat().st_size // 8  # Two channels of 32-bit float.


def measure(path, raw=False, demuxer=None):
    # Only use loudnorm's input meter. Discard the filter output completely.
    filters = "astats=measure_perchannel=none:measure_overall=Peak_level,loudnorm=print_format=json"
    log = ffmpeg(path, "-af", filters, "-f", "null", "-", raw=raw, meter=True, demuxer=demuxer).stderr
    stats = re.search(r'\{\s*"input_i"\s*:.*?\}', log, re.DOTALL)
    peak = re.search(r"Peak level dB:\s*(\S+)", log)
    if not stats or not peak:
        raise ValueError(f"FFmpeg could not measure {path.stem}")
    try:
        data = json.loads(stats.group())
        values = float(data["input_i"]), float(data["input_tp"]), float(peak[1])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"FFmpeg returned unreadable loudness readings for {path.stem}") from error
    if not all(map(math.isfinite, values)):
        raise ValueError(f"{path.stem} is silent, too short, or below the loudness gate")
    return values


def encode(pcm, flac, gain, frames):
    # Apply only a constant gain to the actual listening files.
    ffmpeg(pcm, "-af", f"volume={gain:.2f}dB:precision=double", "-c:a", "flac",
           "-sample_fmt", "s32", "-bits_per_raw_sample", "24", str(flac), raw=True)
    stream = probe(flac)
    try:
        sample_rate = int(stream.get("sample_rate"))
    except (TypeError, ValueError):
        sample_rate = -1
    if (stream.get("channels") != 2 or sample_rate != RATE
            or stream.get("time_base") != f"1/{RATE}" or stream.get("duration_ts") != frames):
        raise ValueError(f"Unexpected channel count, rate or duration in {flac.name}")


def label(text, field):
    if (any(unicodedata.category(c) in ("Cc", "Cs", "Zl", "Zp") for c in text)
            or not any(c.isprintable() and not c.isspace() for c in text)):
        raise ValueError(f"Use a visible, single-line {field}")
    return text.strip()


def sections(entries, frames):
    if not entries:
        n = min(6, max(1, frames // RATE))
        return [(f"Part {i+1}" if n > 1 else "Full track", (frames * i // n) / RATE)
                for i in range(n)]
    result = []
    previous = -1
    for entry in entries:
        start, sep, name = entry.partition("=")
        if not sep or not re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)", start.strip()):
            raise ValueError("Use --section 'start_seconds=Label' with nonnegative seconds")
        name = label(name, "section label")
        seconds = float(start)
        if not result and seconds != 0:
            raise ValueError("Start the first section at 0 seconds")
        if seconds >= frames / RATE or round(seconds * RATE) >= frames:
            raise ValueError(f"Section {name!r} must start before the track ends")
        at = round(seconds * RATE)
        if at <= previous:
            raise ValueError("Section times must increase by at least one sample")
        result.append((name, at / RATE))
        previous = at
    return result


def render(destination, files, title, subtitle, cues, frames):
    # One pass keeps user text literal even when it contains placeholder names.
    data = json.dumps(cues, ensure_ascii=True, separators=(",", ":"))
    for char in "<>&":
        data = data.replace(char, f"\\u{ord(char):04x}")
    values = {"TITLE": html.escape(title), "SUBTITLE": html.escape(subtitle),
              "SECTIONS": data, "SAMPLES": str(frames)}
    template = TEMPLATE.read_text(encoding="utf-8")
    with destination.open("x", encoding="utf-8") as out:
        pos = 0
        for token in re.finditer(r"__([A-Z]+)__", template):
            out.write(template[pos:token.start()])
            key = token[1]
            if key.lower() in files:
                with files[key.lower()].open("rb") as audio:
                    # Full blocks are a multiple of three to avoid internal padding.
                    for block in iter(lambda: audio.read(3 * 65536), b""):
                        out.write(base64.b64encode(block).decode("ascii"))
            elif key in values:
                out.write(values[key])
            else:
                raise ValueError(f"Unexpected template placeholder: __{key}__")
            pos = token.end()
        out.write(template[pos:])


def build(args):
    output = Path(os.path.abspath(args.output.expanduser()))
    if output.exists() or output.is_symlink():
        raise ValueError("Output already exists. Choose a new directory.")
    title = label(args.title, "title")
    subtitle = label(args.subtitle, "subtitle")
    sources = {
        "original": args.original.expanduser().resolve(),
        "master": args.master.expanduser().resolve(),
    }
    for key, source in sources.items():
        if not source.is_file():
            raise ValueError(f"Missing {key} file. Check {source}")
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise ValueError(f"Install {tool} and put it on PATH")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".mastering-", dir=output.parent) as temp:
        root = Path(temp)
        pcm = {k: root / (k + ".f32") for k in sources}
        flacs = {k: root / (k + ".flac") for k in sources}
        lengths = {k: decode(source, pcm[k]) for k, source in sources.items()}
        frames = lengths["original"]
        if not frames or frames != lengths["master"]:
            raise ValueError("Decoded lengths must match exactly at 48 kHz. "
                             f"Original {frames} samples, master {lengths['master']} samples.")
        cues = sections(args.section, frames)
        readings = {k: measure(v, raw=True) for k, v in pcm.items()}
        target = min(r[0] for r in readings.values())
        base_gains = {k: round(target - r[0], 2) for k, r in readings.items()}
        max_post_peak = max(r[2] + base_gains[k] for k, r in readings.items())
        headroom_trim = math.ceil((max_post_peak + 0.1) * 100) / 100 if max_post_peak > 0 else 0.0
        effective_target = target - headroom_trim
        strategy = (
            "Attenuate the louder mix with constant gain, plus equal headroom trim on both tracks to avoid FLAC clipping."
            if headroom_trim > 0
            else "Attenuate only the louder mix with constant gain."
        )
        report = {"sample_rate": RATE, "channels": 2, "samples_per_channel": frames,
                  "duration_seconds": frames / RATE,
                  "strategy": strategy,
                  "target_lufs": effective_target,
                  "headroom_trim_db": 0.0 if headroom_trim == 0 else -headroom_trim,
                  "sections": [{"label": name, "start_seconds": t} for name, t in cues]}
        for key, (lufs, dbtp, peak) in readings.items():
            gain = round(base_gains[key] - headroom_trim, 2)
            if gain == 0:
                gain = 0.0
            if peak + gain > 0:
                raise ValueError(f"{key} would clip in FLAC. Supply sources with more headroom.")
            encode(pcm[key], flacs[key], gain, frames)
            matched, matched_peak, _ = measure(flacs[key], demuxer="flac")
            report[key] = {"input_lufs": lufs, "input_dbtp": dbtp, "gain_db": gain,
                           "matched_lufs": matched, "matched_dbtp": matched_peak,
                           "duration_seconds": frames / RATE}
        if abs(report["original"]["matched_lufs"] - report["master"]["matched_lufs"]) > 0.10001:
            raise ValueError("Encoded mixes differ by more than 0.10 LU. Check source dynamics and silence.")
        out_stage = root / "out"
        out_stage.mkdir()
        render(out_stage / "Compare.html", flacs, title, subtitle, cues, frames)
        (out_stage / "measurements.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if output.exists() or output.is_symlink():
            raise ValueError("Output already exists. Choose a new directory.")
        out_stage.rename(output)
    print(output / "Compare.html")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, required=True, help="Original audio file")
    parser.add_argument("--master", type=Path, required=True, help="Aligned master audio file")
    parser.add_argument("--output", type=Path, required=True, help="New output directory")
    parser.add_argument("--title", default="Listening test")
    parser.add_argument("--subtitle", default="Original and master")
    parser.add_argument("--section", action="append", metavar="SECONDS=LABEL",
                        help="Repeat in timestamp order, starting at 0. Default is up to six equal parts.")
    args = parser.parse_args()
    try:
        build(args)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
