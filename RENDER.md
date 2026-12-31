# Render a Motion Palette job

Install Python 3.10+, Node 18+, npm, FFmpeg 5.1+ and matching ffprobe with H.264/AAC support. Install Noto Sans Arabic regular and bold for Arabic. Run from the repository root. The included jobs use fictional brands and require no network after installation.

```sh
npm install
npm test
python3 -m unittest discover -s tests -v
python3 scripts/render.py examples/brief.json output/preview --preview
python3 scripts/render.py examples/brief.json output/arabic
python3 scripts/render.py examples/timed.json output/english
```

Use python instead of python3 on Windows if appropriate. The output folder is for one job. Reusing it replaces files of the same name. Keep previews and private work outside version control.

## From a post to a job

The host verifies the account and reads its approved palette. Pass matching company and brand.company IDs plus brand.id. Use short alphanumeric IDs with underscores or hyphens. The local check is an extra guard. The host remains responsible for access control. Pass five resolved six-digit hex roles. Roles may repeat. Text is checked against its surface. Use series for a short brand label and rtl for progress direction. Supply font only when the family is installed.

Use script with one beat per line. Separate headline, lower caption and optional visual labels with vertical bars. The director estimates the silent duration and selects cards per beat. Review timeline.json, then move its entries into scenes for editorial control. Set duration to the last end time. Select a new mode or card when the suggested artwork cannot show the idea.

For narration use scenes instead, starting at zero in increasing seconds. Supply duration in seconds and audio as a local file path relative to the job, including a video file with an audio stream if appropriate. The track should already match the duration within 0.15 seconds. Use start, head, sub, up to four items, optional intent, card ID and mode. For title, quote and type use cues as pairs of seconds relative to this beat and the text to show. See the timed example. fps defaults to 30 and accepts 24, 25, 30 or 60. Limit jobs to ten minutes. Align cuts to the frame grid where possible.

## Choose audio intent before rendering

- For a spoken episode set `"audioMode": "narrated"` and `"audio": "narration.wav"` in the job. The first audio stream is used. Always pass `--require-audio` on the narration queue, including retries. This independent requirement overrides a mistaken silent job. A strict JSON boolean `"requireAudio": true` is also supported. Jobs that already supply audio still work without a mode.
- For an intentionally silent full export set `"audioMode": "silent"` and omit the audio key and voice settings. Migrate older unmarked silent jobs once. Both included examples are silent, even the one with timed cues. Missing intent and missing audio together are allowed only for still previews. Explicitly narrated previews require audio.
- Supply the approved recording for this episode. For a fixed narrator such as Nader, the host must select the approved voice upstream. Optionally pin the exact input with `audioSha256`, the 64-character SHA-256 of that episode's approved source file from a trusted approval record. Never use the digest of a different reference clip. Keep the source immutable throughout rendering. The renderer uses no speech service, other voice, time stretch, trimming or silence padding. AAC encoding is lossy.
- Example invocation from a narration queue is `python3 scripts/render.py episode.json output/episode --require-audio`. Treat any nonzero exit as a block. Never publish from file existence alone. Use a separate output directory per run. A failed validation retains any previous successful reel. No output of a preview qualifies as a finished video.

### Validation

The renderer decodes the supplied audio before rendering. It stages the MP4, timeline and cover under the output directory. Strict FFmpeg decoding maps every expected stream through EOF. Errors on stderr also fail the run. ffprobe enumerates decoded frames separately to check video dimensions, pixel format, frame count, frame times and audio sample continuity. A silent job requires exactly one video stream. Narration requires one H.264 video and one AAC audio stream. The reel is replaced atomically after validation. Cover and timeline are separate file replacements. History advances after delivery.

Video length follows the rounded frame count at the requested frame rate. Each frame must be within 1 ms of its position. Audio must start within one video frame. Its duration and end must match the video within 150 ms. The decoded count allows the final partial AAC block. Audio is never cut to hide a mismatch. To avoid edge cases, align source length to the rounded timeline.

The analysis copy is mono at 8 kHz. At least five 20 ms windows must exceed −55 dBFS RMS after removing DC. The encoded waveform must correlate with the source at zero lag by at least 0.90. These checks target audible content, track substitution and offsets. They cannot authenticate a speaker, prove that the audio contains speech or match individual words to scene cues. Very quiet, phase-cancelling or unusual recordings may need review. Check the final playback and cue alignment manually.

### Recheck a narrated file before upload

Run `python3 scripts/render_checks.py` on the exact upload candidate. This standalone script needs Python and FFmpeg with ffprobe. It never renders, generates speech or publishes. A nonzero exit blocks the upload. Accept only a successful exit and JSON with `status` equal to `passed` and `full_decode` true.

For a new file, supply the separate approved recording, planned frame rate and expected frame count from the timeline. For example, a 10-second job at 30 fps uses the following command.

```sh
python3 scripts/render_checks.py reel.mp4 --audio narration.wav --fps 30 --frames 300
```

Store the returned JSON with the episode ID and verified voice provenance in a private record. Check that `audio_sha256` matches the approved source. For reuse or retries pass `--approved-sha256` with the saved `sha256` of the approved MP4 instead of the audio and timeline. Never take that value from the unverified candidate itself. This repeats the stream, signal, timing and decode checks. It relies on the prior approval for source identity. If the record is missing, return to the original recording and timeline. Compare the file digest again after transfer and before submitting it. Keep source audio and private records out of the repository.

## Visual modes

| Mode | How to use it |
| --- | --- |
| title, type, quote | Place a keyword in items. Use cues for timed phrases and orbit for a projected wireframe. |
| chat, guide | First item is the speech bubble, second is an optional tag. Add thumbnail true for a source inset. |
| flow, focus, layers | Supply two to four ordered labels for handoff, selective dimming or an exploded stack. |
| compare | Supply two option labels. Use delivery true only for a source-file versus video decision. |
| timer | Counts down actual beat seconds. Do not use it for artificial urgency. |
| product, spot | Use local footage for the main view or a tracked close-up. The spot marker uses from and to between 0 and 1. |

Media accepts file, optional still true for an image, and optional crop in pixel order width, height, x, y. Supply a local still or an aligned video spanning the entire edit. It is sampled at timeline time. The renderer crops and pans existing footage. It does not reconstruct a 3D product. Provide real angle changes in the source. Allow temporary disk space for decoded frames. Only use trusted local media.

Use light true or false per beat to control background polarity. Set cover with head, sub, optional items, tag and time in seconds. Without a cover the renderer drafts one from the first beat. Review before sharing.

## Review and memory

Preview renders midpoint stills plus cover.jpg and timeline.json. A full run exports reel.mp4 at 1080 × 1920 with the declared audio policy, validates the entire result, then updates .motion-history beside the output folder. Keep jobs for one workspace under a common parent and serialize simultaneous runs for one brand. The file stores card IDs and opener modes for the latest five runs. Explicit modes override variation. Never publish these records. Delete the corresponding local history file to reset recommendations.

The renderer does not fetch brand settings, generate speech, transcribe, call external effects or post to social platforms. Those steps require the host. The optional effects adapter remains separate. Preview the actual export on a phone for safe areas, captions and speech alignment.
