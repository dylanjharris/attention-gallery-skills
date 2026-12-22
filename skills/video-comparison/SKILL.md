---
name: video-comparison
description: Build an offline, synchronized side-by-side player for two video cuts, alternate crops or color grades. Use for shared seeking, looped scene review, audio selection and widescreen or vertical checks before choosing an edit.
---

# Video comparison

Deliver a working local review folder. Preserve both source files. The reviewer can compare the same moment without juggling two players.

## Pick the pair

- Use the user's baseline on the left and the revision on the right. Label each cut by its real name or version. For a crop check, the pair can be the wide and vertical versions of a single cut.
- Check a shared event near the start and another near the end. Playback uses elapsed time from zero. If one file has a slate or extra lead-in, prepare aligned review copies first. If the edit changes timing, explain where the content diverges.
- For two versions in two formats, use both primary files for the first format. Pass the matching alternates in the same left/right order. The common review window ends at the shortest clip across all supplied files. Flag any extra ending the reviewer should watch separately.
- Use local H.264 MP4s with AAC or no audio. If necessary, export compatible review copies (for phone HEVC or ProRes clips: `ffmpeg -i input.mov -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -b:a 192k -movflags +faststart review.mp4`) and preserve the originals. Leave the cache, media and generated reviews outside source control.

## Build

Run from anywhere with Python 3 and FFprobe on PATH; use absolute paths (or paths relative to your current directory). Choose a new output folder. Replace sample times with the shots that matter. Each optional `--loop` takes start and end in seconds followed by a label.

```sh
python3 /path/to/skills/video-comparison/scripts/build.py \
  --left /abs/path/cut-a.mp4 --right /abs/path/cut-b.mp4 \
  --left-label "First cut" --right-label "New cut" --title "Opening review" \
  --loop "0-6.5=Opening" --loop "12-17=First transition" --output "$HOME/Movies/cut-review"
```

For the four-file layout, add `--left-alt cut-a-vertical.mp4 --right-alt cut-b-vertical.mp4`. Omit loops for the full common range. Keep [the player template](assets/player.html) beside [the generator](scripts/build.py) in the skill folder structure.

## Review

Open `Compare.html` in the new folder. Keep the copied MP4s beside it. The entire folder contains the supplied media.

1. Play and scrub across a cut. Pause and step through the transition. Select a named loop and watch it wrap twice. Check that either side stays on the intended beat. With mixed frame rates, frame steps use the first video's average rate. For an exact frame decision, inspect decoded frames separately.
2. Confirm a single audible track or silence. Switch sound sources and check mute. For a judgment about sound quality, compare level-matched audio separately.
3. When alternates exist, switch formats mid-shot and compare the right cut in both crops. Check for clipped captions and faces at phone size. Check the console for playback errors when available.
4. Return a local link to the page, identify the two cuts and suggest the most useful loop. Say which checks ran. The reviewer chooses the final edit.
