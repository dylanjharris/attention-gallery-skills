---
name: mastering-room
description: Make an offline listening room for an original mix and a proposed master, with measured loudness matching, instant A/B switching, section loops and a randomized blind test. Use when comparing aligned versions of the same audio.
---

# Mastering room

Let the listener judge the same performance at matched loudness. Keep production audio untouched. This tool compares two existing mixes. If only one exists, clarify which other render to use before claiming a comparison.

## Prepare

1. Identify the reference mix and the candidate. Favor lossless exports from the same start and end points. Check a crisp onset near each end. The same length alone does not establish sync.
2. Use mono or stereo files. The generator decodes both to stereo at 48 kHz and requires equal sample counts. Resolve encoder padding, offsets or different edits in separate review files first. Avoid stretching music to force a match.
3. Pick audible landmarks such as a first vocal, bass drop, dense chorus and quiet ending. For long sessions, choose aligned excerpts if the device cannot hold both decoded tracks in memory.

## Build

Run from anywhere with Python 3, FFmpeg and FFprobe on PATH; use absolute paths (or paths relative to your current directory). Use a new output directory. Supply section starts in seconds from zero in ascending order. Each section ends at the next start or the end of the track. Omit all section flags for automatic divisions.

```sh
python3 /path/to/skills/mastering-room/scripts/build.py \
  --original /abs/path/mix.wav --master /abs/path/candidate.wav \
  --title "Track name" --subtitle "Mix review" \
  --section "0=Intro" --section "6.36=Bass drop" --section "22=Hook" \
  --output "$HOME/Music/listening-room"
```

Keep the [generator](scripts/build.py) and [template](assets/player.html) in their respective folders. The generated `Compare.html` embeds both full review tracks. Treat this file like a copy of the music. Keep it and `measurements.json` outside the repository.

## Listen and verify

- Check both input and matched readings in `measurements.json`. The room applies a constant gain per track (and if either decoded source peaks above `0 dBFS` — common with hot MP3 downloads — automatically applies an equal headroom trim to both tracks so 24-bit FLAC review copies never clip while staying loudness-matched). The exported production files retain their original levels. Matching the full tracks preserves real local differences between sections.
- Open the HTML file. Press **L** to enable looping and select a bass-heavy section. Press **A** and **B** as it plays. Both buffers must stay on one clock. Switching should crossfade quickly without restarting the transport. Try a second passage with a clear voice or instrument.
- Pause first to avoid giving away a switch from a known mix. Turn on **Blind test**, play the loop, choose a version by ear, then reveal the labels. Confirm the active sound stays selected. Verify seek, loop wrap, replay and a phone-sized layout. Report playback checks separately from actual listening.
- Return a link to the room and the measured loudness and peak differences. Describe what to listen for. Loudness alone cannot establish quality or loudspeaker safety. Keep the listener's choice, including a preference for the original.
