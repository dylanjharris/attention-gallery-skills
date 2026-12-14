# Security Policy

## Threat model & design guarantees

The runnable tools in this repository (`skills/mastering-room` and `skills/video-comparison`) are strictly **offline local utilities**:

- **Zero network access:** Builders never open sockets, fetch remote URLs, or send telemetry. `ffmpeg` and `ffprobe` are invoked with `-protocol_whitelist file` and explicit container/demuxer allowlists (`-format_whitelist` + forced `-f <demuxer>` for audio, `-f mov` for MP4 video) plus `-i <path>` so crafted playlists, leading-dash flags, or external URIs cannot be interpreted.
- **Zero third-party dependencies:** Only Python 3's standard library (`ast`-verified in CI) plus local `ffmpeg` / `ffprobe` binaries on your `PATH`.
- **No shell interpolation:** All subprocess calls pass explicit argument lists with `stdin=subprocess.DEVNULL` and bounded timeouts.
- **No overwrite / clobber & TOCTOU protection:** Output directories must not already exist (and symlinks are refused); outputs are staged inside a fresh hidden temporary directory beside `--output` (`Compare.html` is written with exclusive `open("x")`), `video-comparison` probes its staged copies rather than re-reading live source paths, and the finished directory is promoted with a single atomic rename.
- **Local browser sandbox:** Generated `Compare.html` files embed `Content-Security-Policy: default-src 'none'; ...; base-uri 'none'; form-action 'none'` and `<meta name="referrer" content="no-referrer">`. Because the review pages are designed to open directly from `file://` without a local server, they use a single self-contained inline `<script>` and `<style>` with zero `innerHTML` or `eval`, and escape `<>&` in embedded JSON configs.

## Supported versions & verification

Only tagged releases (e.g., `v1.0.0`) pinned on [attention.gallery/methods](https://attention.gallery/methods) are supported.

- **Authenticity:** Verify that your local checkout's `git rev-parse HEAD` matches the exact 40-character commit SHA published for that tag on [attention.gallery/methods](https://attention.gallery/methods), and read `scripts/build.py` before running.
- **Integrity:** Run `shasum -a 256 -c SHA256SUMS` (or `sha256sum -c SHA256SUMS` on Linux) to confirm tracked skill and test files match the release manifest without corruption or local modification.

## Reporting a vulnerability

Please report security issues privately via **GitHub Security Advisories** on this repository (`https://github.com/dylanjharris/attention-gallery-skills/security/advisories/new`). Do not open public issues for unpatched security vulnerabilities.
