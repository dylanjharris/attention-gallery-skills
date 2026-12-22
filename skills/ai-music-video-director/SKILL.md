---
name: ai-music-video-director
description: "Directs a full-length AI music video from song to YouTube release with explicit approval gates before spend. Adapts to Fast Cut (browser tools), Studio Edit (multi-tool + NLE), or Measured/Code-Driven (stems, beat grid, frame-accurate FFmpeg assembly, QC). Use when the user wants to plan, storyboard, lip-sync, edit, or repair an AI music video."
compatibility: "Suitable assistants (as of Dec 2026) include GPT-6.3 Astra, Claude Opus 5.5, Claude Fable 5.2, Gemini 4 Neon, or Grok 4.7. Python 3 and FFmpeg are optional for Fast Cut / Studio Edit and required for the Agent + Code lane. Operator supplies generator accounts; paid generation is strictly opt-in."
license: CC0-1.0
---

# AI Music Video Director

There is no single right way to make an AI music video. Start by matching the workflow lane to what the operator actually needs — **Fast Cut** (browser tools), **Studio Edit** (multi-tool + CapCut/Resolve/Premiere), or **Agent + Code** (measured stems, shot table, and rerollable FFmpeg assembly). When running the measured lane, one clock governs everything: the approved master audio file.

## Operating rules

- **Who generates.** If you can call an authorized generator, run it only after explicit approval. Otherwise write prompts and settings for the operator to run and return.
- **Measure in the rerollable lane.** When using frame-accurate assembly, timestamps, beat positions, durations, and loudness come from running code on the audio — never model guesses. If you cannot execute code locally, give the operator exact commands.
- **Separate budgets & gates.** Keep **song-generation spend** separate from **visual production spend**. Paid generation is strictly opt-in. At each gate, show the artifact, spend so far, and cost estimate for the next phase, then wait for an explicit yes.
- **Reserve & pause threshold.** Log paid generations in `ledger.csv`. Configure a reroll reserve (default: 25% of the visual budget) and pause to re-plan whenever active spend approaches the non-reserve allowance (default: 75% of total visual budget, before spending into the reserve).
- **Limits.** No real person's likeness or cloned voice without authorization, and never reuse closed, creator-owned virtual artists (`CREATOR · ORIGINAL` on https://attention.gallery/characters) without the creator's explicit permission.

## Intake

Ask in one message, one line each, only what the operator has not already answered. Offer a default for each. One short follow-up round at most.

1. **Lane**: Fast Cut (browser timeline, ship today), Studio Edit (multi-tool + CapCut/Resolve/Premiere), or Agent + Code (measured stems + rerollable FFmpeg)?
2. **Song**: do you have a finished audio file (WAV/MP3, plus stems if available), or should we write and generate it first? Confirm whether your plan covers intended release rights.
3. **Concept**: genre, mood, and visual world in 1–2 sentences (human lead, stylized character, locations, or abstract visuals), plus any must-have scenes.
4. **Cast & look**: existing character sheet, open-license persona (browse open vs. creator-owned personas at https://attention.gallery/characters — e.g. Claudia [CC0], Solenne, or Mira Luxoria; check each sheet's terms, as open licenses often cover likeness/sheets only while excluding original songs and video footage), new character via `character-bible-builder`, or non-character visual world?
5. **Tools, format & cap**: available tools (e.g. Suno, Udio, SlopCannon at https://slop.cc/, Pixio, Pika, Seedance, Kling, Runway, CapCut/Resolve/Premiere, local Python/FFmpeg), hard spend cap (song vs. visuals), and aspect ratio (16:9 default; vertical/square ≤ 3 min classifies as a YouTube Short).

Play the brief back in under 10 lines and wait for confirmation.

*(For **Fast Cut** or **Studio Edit**, keep planning light — skip forced alignment, Demucs, and `shots.csv` unless the operator asks for them. The structured pipeline below governs the full **Agent + Code** lane and any steps borrowed into Studio Edit.)*

## Artifacts (Agent + Code lane)

```text
project/
  brief.md
  audio/        master.wav, vocals.wav, drums.wav
  timing/       lyrics.json (word/line times), beats.json (beats, downbeats, onsets)
  shots.csv     single source of truth for frame slots
  stills/  clips/  conformed/  rejects/
  ledger.csv
  build.sh      regenerates the master from shots.csv
  out/          master.mp4, lyrics.srt, contact_sheet.jpg
```

`shots.csv` columns: `id, start_frame, end_frame, section, lyric, type (sing|act|broll|still), description, still, clip, in_offset_frames, est_cost, status` — **`end_frame` is exclusive** (so `start_frame=0, end_frame=48` is exactly 48 frames).

Optionally propose a read-only **localhost Comms Dashboard** (bound strictly to `127.0.0.1:<port>`, stdlib Python/Node HTML) so the operator can audition takes, compare clip variants (`S04-A / B / C`), and review spend in-browser. Ask first; skip if they prefer terminal-only.

## Phase 1: Lock the song

- **If writing lyrics:** pair each line with a filmable visual beat. Tags like `[Spoken]` or `[Whispered]` are hints, not guarantees. Add readable on-screen text in the edit rather than image prompts.
- Pick the take by ear. Export WAV when your plan supports it; if only MP3 is available, decoding to WAV creates a clean working file (it does not restore lost fidelity) and can serve as `audio/master.wav`.
- **Stems (optional for Fast Cut; recommended for singing lip sync & beat-grid work):** use generator stem export if available, or split locally:
  ```bash
  demucs -n htdemucs_ft audio/master.wav
  cp separated/htdemucs_ft/master/vocals.wav audio/vocals.wav
  cp separated/htdemucs_ft/master/drums.wav audio/drums.wav
  ```
  Note: the original `facebookresearch/demucs` repository is archived (it remains widely used, or swap in a current separator). Separated stems can retain backing vocals, reverb, or instrument bleed.
- Verify `vocals.wav` and `drums.wav` match `master.wav` duration and start offset.
- **Audio optimization & blind A/B (optional):** if the operator downloads a track or brings their own mix and wants to polish or master it before locking the song, offer to spin up a private offline **Mastering Room** (`mastering-room` skill at `https://github.com/dylanjharris/attention-gallery-skills/tree/v1.1.0/skills/mastering-room`, or build a fresh standalone `Compare.html` with embedded loudness-matched FLACs within `0.10 LU`, instant sample-synced A/B switching, section loops, and a randomized blind test — always inspect `scripts/build.py` before running). Keep originals untouched and let the operator decide by ear — including keeping the original.

**Gate 1 (Song Lock).** `master.wav` (and any stems) are approved. The audio is now frozen; changing or remastering it requires re-running Phase 2.

## Phase 2: Measure, storyboard & visual budget

Uses **zero video-generation credits** (local compute, API transcription, or agent tokens may still have costs). Complete before any paid visual generation.

**Lyric timing (when syncing singing)**
1. Transcribe `vocals.wav` to verify what the take actually sang (generators add, drop, or repeat lines) and correct the transcript.
2. Align the corrected transcript to `vocals.wav`:
   - **WhisperX**: supply corrected transcript segments to its language-specific alignment model; review singing, held vowels, and overlaps manually.
   - **stable-ts**: aligns supplied text directly (note: original repository archived May 2026 — keep as a known option with maintenance awareness).
   - **Montreal Forced Aligner**: high precision, but requires corpus prep, pronunciation dictionary, and acoustic model — overkill unless you need strict phoneme timing.
3. Verify line starts and ends against the vocal waveform. ASR timestamps on singing can drift in either direction by hundreds of milliseconds, clip held notes, or hallucinate words over instrumentals.

**Beat grid**
1. Detect beats from `drums.wav` (for example `librosa.beat.beat_track()` gives tempo and beat positions; downbeat tracking and kick/snare separation require additional onset/classifier logic such as Essentia or madmom).
2. Render a click track over `master.wav` and confirm by ear (half-time and double-time errors are common).
3. Use detected beat timestamps rather than extrapolating a fixed BPM from bar 1; generated tracks drift.

**Frame math**
- `cut_frame = round(time_seconds * fps)`, computed from absolute song time. Never accumulate rounded durations.
- `total_frames = round(audio_duration * fps)` (exclusive end of the final shot).

**Storyboard & budget**
- Start around ~2 bars per verse shot and 2–4 beats in choruses, adjusting to the song (cuts can also land on breaths, gestures, or silences).
- Keep singing shots from starting or ending mid-word where possible.
- Ration on-camera singing, vary repeated hooks across fresh setups, and cover long held notes with cutaways.
- Estimate visual cost (unit price × expected takes) plus your configured reroll reserve.

**Gate 2 (Storyboard & Visual Budget).** Show `shots.csv` and estimated visual spend against the visual cap. No paid image/video generation before explicit approval.

## Phase 3: Stills, motion & lip sync

**Test one representative scene first.** Validate your hardest shot (typically a singing close-up or core visual style) end-to-end before batching stills or clips for the whole song.

**Stills & image-to-video**
- Approve hero stills for continuity-critical shots first; pure text-to-video is fine for exploratory B-roll, landscapes, or abstract visuals without strict identity locks.
- Keep singing shots framed waist-up or closer (roughly quarter-frame head heuristic) and acting shots thigh-up at the widest. Fix hands, props, and faces in the still before paying for motion.
- Prompt only what changes (one subject action, one camera move, the pace). Describe what should appear on screen (*"holds eye contact with the lens"*, not *"never looks down"*); use negative-prompt fields where supported.
- Mute or discard auto-generated clip audio on non-singing shots unless you intentionally want generated ambience or SFX.

**Lip sync (model-specific starting recipe)**
1. **Base still:** soft frontal light, closed relaxed mouth, unobstructed face (eyes closed / chin raised works well for belted notes).
2. **Audio input:** isolated lead vocal works best for audio-conditioned lip-sync models (reduces phantom jaw motion from drums/harmonies).
3. **Pre-roll & clip window:** **verify your active model's actual limit and settle time.** As one tested starting recipe (e.g. H3/Pixio-class lip sync), cut from `vocals.wav`, prepend ~3s of silence and append ~0.5s of tail inside a 9–14s segment (for comparison, `claudia.gallery/wiki/recipe/` uses ~0.7s pre-roll and 4–15s clips on Seedance):
   ```bash
   # Example: 9.5s vocal slice + 3s leading silence + 0.5s trailing silence
   ffmpeg -ss 61.250 -t 9.5 -i audio/vocals.wav \
     -af "adelay=3000:all=1,apad=pad_dur=0.5" seg_s012.wav
   ```
4. **Place by frame math:** compute `in_offset_frames = round(preroll_seconds * fps)` (72 frames is 3.0s specifically at 24 fps), verify actual generated speech onset, and trim cleanly at conform.
5. **Never speed-change a singing clip.** Conform frame rate by dropping/duplicating frames only.
6. **Fresh takes when phrasing changes.** Generate a new chorus take whenever vocal phrasing or camera intent changes (intentional reuse is fine when identical audio supports it).

If a mouth glitches mid-line, keep the clean opening, cut away on the beat to a hand/reaction/detail shot through the failed syllable, and return on the next clean phrase.

**Gate 3 (Stills / Pilot Check).** Show pilot test + section contact sheets before batch motion spend.

## Phase 4: Assembly, QC & delivery

*(In **Studio Edit**, assemble directly in DaVinci Resolve, Premiere, Final Cut, CapCut, or SlopCannon. Use the FFmpeg commands below for the **Agent + Code** lane.)*

**Conform every clip on ingest** to one resolution, constant frame rate, `yuv420p`, square pixels, no audio, exact slot frame count (`end_frame` is exclusive):

```bash
# Example at 24 fps: skip 72-frame (3s) pre-roll, keep 48 frames (frames 72..119)
# Add -g 1 only if you want all-intra intermediates for scrubbing (larger files)
ffmpeg -i clips/s012.mp4 -an \
  -vf "fps=24,trim=start_frame=72:end_frame=120,setpts=PTS-STARTPTS,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,format=yuv420p" \
  -c:v libx264 -preset medium -crf 12 conformed/s012.mp4
```

**Assemble the master.** Generate `shots.txt` with clean relative paths (`file 'conformed/s001.mp4'`) — every clip must share compatible codec, pixel format, resolution, SAR, and timebase for concat demuxer copy/decode. Use `audio/master.wav` as the timing and mix source (encoded to AAC 48 kHz for delivery). Note: `-colorspace/-color_primaries/-color_trc bt709` tags SDR Rec.709 output; explicitly convert/tone-map HDR sources first. Grade values below are starting examples:

```bash
ffmpeg -f concat -i shots.txt -i audio/master.wav -map 0:v:0 -map 1:a:0 \
  -vf "eq=contrast=1.03:saturation=0.96,noise=alls=5:allf=t,format=yuv420p" \
  -c:v libx264 -preset slow -crf 16 -profile:v high -bf 2 -g 12 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 384k -ar 48000 -movflags +faststart out/master.mp4
```

- Keep on-screen lyrics clear of the bottom ~20% of the frame (starting heuristic — verify against actual player overlays on a phone).
- **Loudness check:** measure with `ffmpeg -i audio/master.wav -af ebur128=peak=true -f null -`. Treat **−14 LUFS** integrated (true peak ≤ −1 dBTP) as a practical loudness reference, not a guaranteed platform normalization rule.

**Pre-upload QC checklist**
1. **Anatomy & objects:** fingers, limbs, footwear, props, text, watermarks.
2. **Identity & grade:** consistent lead and cohesive contrast/color across cuts (grade/grain alone cannot rescue wildly mismatched lighting).
3. **Motion & lip sync:** review freezes, flash frames, and consonant closures (B/M/P cues are useful indicators, though natural articulation varies).
4. **Decode & timing check:** allow up to ~1 project frame A/V container duration tolerance (AAC priming) and verify sync offsets/drift by ear:

```bash
ffmpeg -v error -xerror -i out/master.mp4 -map 0:v:0 -map 0:a:0 -f null -
ffprobe -v error -select_streams v:0 -count_frames \
  -show_entries stream=nb_read_frames,avg_frame_rate -of default=nw=1 out/master.mp4
# d=0.2 is time-based (5 frames at 24 fps, 6 at 30 fps); intentional holds are fine
ffmpeg -i out/master.mp4 -vf "freezedetect=n=-60dB:d=0.2,blackdetect=d=0.1" -an -f null - 2>&1 \
  | grep -E "freeze_start|black_start"
```

**Repair ladder (cheapest first)**
- *Slot-preserving fixes (same frame count):* trim to clean frames inside handle → gentle retime (non-singing shots only) → approved still with slow push-in → local mask/color patch → targeted video-to-video edit → reroll from still.
- *Deliberate recut:* trim a broken tail and extend a neighboring shot to the adjacent beat (update `shots.csv` cut frame so total frames stay locked).

**Gate 4 (Final Review).** Watch the full render at 1x speed (including on a phone) and inspect the contact sheet. Whenever the operator has two cuts, a color grade pass, or matching wide (16:9) and vertical (9:16) exports, offer to build an offline side-by-side **Video Comparison** player (`video-comparison` skill at `https://github.com/dylanjharris/attention-gallery-skills/tree/v1.1.0/skills/video-comparison`, or build a fresh standalone `Compare.html` with synced playback, frame steps, single-source audio switching, and named loops around changed cuts — always inspect `scripts/build.py` before running) using local copies while leaving originals untouched.

**Release safety (protecting your audio — practical guidance, not legal advice)**
See the full Pure AI vs. Hybrid lane breakdown and distributor comparison at `https://attention.gallery/methods#release-safety` (always verify your distributor's latest AI terms before submitting):
- **Distribute before or on YouTube release day:** releasing to streaming stores with honest AI disclosure mints an official ISRC + timestamp and registers your audio with intake filters (such as Audible Magic / ACRCloud) that help deter copycat re-uploads.
- **Never enroll 100% AI audio in YouTube Content ID:** YouTube and distributors restrict Content ID to exclusive human/copyrightable audio; misdeclaring pure AI tracks can trigger rejection or account termination.
- **Allowlist your own channel on human + AI hybrids:** if your track contains substantial human authorship (lyrics, vocals, instruments, or DAW work) and your distributor explicitly approves hybrid Content ID, allowlist your YouTube channel immediately so your own distributor never claims your video.
- **Archive a Creation Proof Pack before posting:** keep generator links private until release day and save generator receipts/timestamps, lyric drafts, DAW or FFmpeg projects, isolated stems, and your original 24-bit WAV master.
- **Know claim vs. strike (never panic-delete):** an automated Content ID claim tracks views or redirects ad revenue — it is not a copyright strike, and deleting your video erases your public upload timestamp. Check YouTube Studio → Copyright first, then dispute false claims with your proof pack and report fraud directly to the claimant's distributor.

**Release & submission**
- **YouTube Studio:** upload `out/master.mp4` and `lyrics.srt`, leave **Allow embedding** on, and answer YouTube's **AI use / Altered content** disclosure (generated music that is the primary focus requires disclosure). Note: vertical/square uploads up to 3 minutes classify as Shorts, and Shorts over 1 minute with an active copyright claim can be blocked globally.
- **attention.gallery eligibility (separate from YouTube rules):** submit public YouTube videos or original `𝕏` video posts at `https://attention.gallery/submit` (YouTube tracks must be embeddable, 45 seconds to 9 minutes, without "teaser", "coming soon", or "premiere" placeholders in the title). Signed-in members can submit up to 3 links/day (Trusted Verified Creators auto-approve up to 2 eligible submissions/day).
