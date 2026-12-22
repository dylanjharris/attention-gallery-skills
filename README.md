# attention.gallery Creator Skills

Public, inspectable agent skills and offline local review utilities for [attention.gallery/methods](https://attention.gallery/methods) — maintained by [dylanjharris](https://github.com/dylanjharris).

Everything here is designed to be **read before you run it**:
- **Zero third-party Python packages** (Python 3 standard library + your local `ffmpeg` / `ffprobe` only).
- **Zero network calls, zero telemetry, zero servers, zero accounts.** Both offline HTML review players enforce `default-src 'none'`, `base-uri 'none'`, `form-action 'none'`, and `<meta name="referrer" content="no-referrer">` (using a self-contained inline script/style strictly for local `file://` playback, with zero `innerHTML` or `eval`).
- **Originals stay untouched.** Generators refuse to overwrite existing output paths and never modify your source media.

## Included skills

| Skill | Type | What it does |
| --- | --- | --- |
| [`skills/character-bible-builder`](skills/character-bible-builder/SKILL.md) | Prose playbook (`SKILL.md`) | Builds a consistent recurring AI character from one hero plate, a frozen identity card, and an optional inspected turnaround sheet behind explicit spend gates. |
| [`skills/ai-music-video-director`](skills/ai-music-video-director/SKILL.md) | Prose playbook (`SKILL.md`) | Directs a full-length AI music video across Fast Cut, Studio Edit, or Agent + Code lanes with separate song/visual spend gates. |
| [`skills/mastering-room`](skills/mastering-room/SKILL.md) | Runnable local tool (`Python 3` + `FFmpeg`) | Builds an offline `Compare.html` with loudness-matched lossless FLACs (`<= 0.10 LU`), instant sample-synced A/B crossfading on one Web Audio clock, section loops, and a randomized blind test. |
| [`skills/video-comparison`](skills/video-comparison/SKILL.md) | Runnable local tool (`Python 3` + `FFprobe`) | Builds an offline `Compare.html` review folder with synchronized side-by-side playback, shared scrubbing, frame stepping, single-source audio switching, and named loops for two edits or wide/vertical crops. |

## Safe usage (inspect before running)

Always pin to a release tag (never a floating branch), confirm the checked-out commit SHA matches the 40-character commit SHA printed on [attention.gallery/methods](https://attention.gallery/methods), and read `scripts/build.py` and `assets/player.html` before executing locally:

```sh
git clone --branch v1.1.0 --depth 1 https://github.com/dylanjharris/attention-gallery-skills.git
cd attention-gallery-skills
git rev-parse HEAD
shasum -a 256 -c SHA256SUMS
```

> **Integrity vs. authenticity:** `SHA256SUMS` checks file integrity against corruption or accidental local edits; authenticity comes from confirming `git rev-parse HEAD` matches the pinned release tag and commit SHA listed on [attention.gallery/methods](https://attention.gallery/methods) and reading the source directly.

Never pipe remote scripts directly into `sh` or `python3`, and never install third-party packages to run these utilities.

## Running the local test suite

Requires Python 3.10+ and `ffmpeg` / `ffprobe` on `PATH`:

```sh
python3 scripts/test-review-tools.py -v
```

The test suite generates disposable synthetic media in a temporary directory, tests both builders end to end, verifies rejection of malformed, clobber, Unicode control, leading-dash, and playlist (`ffconcat`) inputs, verifies offline CSP + `no-referrer` headers, and parses each `build.py` AST to confirm **zero non-stdlib imports**.

## Notes on temporary staging

- `mastering-room/scripts/build.py` stages temporary 48 kHz stereo float PCM (~23 MB per minute per track) in a hidden `.mastering-*` temp directory beside `--output`, renames the finished directory atomically on success, and cleans up automatically on error.
- `video-comparison/scripts/build.py` copies supplied MP4s into a hidden `.video-review-*` temp directory beside `--output`, probes the staged copies (preventing probe/copy TOCTOU races), and renames the finished directory atomically on success.
- Both builders resolve `ffmpeg` and `ffprobe` from your local `PATH`.

## Support

[attention.gallery](https://attention.gallery) is **100% fan-supported · zero ads · zero re-uploads · all views go straight to creators**. If these skills help your workflow, you can support the project at [attention.gallery/contribute](https://attention.gallery/contribute).

## License

- Repository code, Python builders, and HTML player templates: **MIT License** (see [`LICENSE`](LICENSE)).
- Prompt-only prose playbooks (`character-bible-builder/SKILL.md` and `ai-music-video-director/SKILL.md`) may also be reused under `CC0-1.0`.
