# Motion Palette V5 · HyperFrames

Use a trusted, self-contained HTML composition for a custom vertical reel. The included SciPy example follows six parcels from a misleading delivery average to two clusters. Its Arabic captions, chart and effect cues were timed by hand. The public demo intentionally runs silently. No private recordings, generated voice, browser or font binaries are included.

## Run the example

From the repository root on Linux, use Node 24, Python 3.10+, FFmpeg with ffprobe, Chromium and a local Noto Sans Arabic Bold TTF. Set HYPERFRAMES_BROWSER_PATH to the Chromium executable if needed. Adjust the font path for your installation.

```bash
npm ci --prefix v5
python3 v5/test_v5.py
python3 v5/render.py v5/scipy.json demo.mp4 --font /usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf
```

Choose a fresh output name. The renderer validates the staged MP4 with the existing Motion Palette checks before moving it into place. V5 produces video only. Keep using the existing cover workflow and review crops separately. The V4 renderer, history and card selector remain available.

## Use approved narration

Copy scipy.json to episode.local.json beside it. Set audioMode to narrated, audio to the approved local path and audioSha256 to the digest from the approval record. File paths resolve relative to the job. Keep the recording outside the repository. Run with the additional audio requirement.

```bash
python3 -m pip install numpy
python3 v5/render.py v5/episode.local.json episode.mp4 --require-audio --font /usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf
```

Effects use NumPy and mono 16-bit PCM WAV at 16 kHz or above. Supply pairs of seconds and tap or swish. Omit effects for an unmodified track. The renderer checks the final decoded audio against the original voice. Check speech clarity, cue placement and pronunciation by ear before approval.

## Adapt a scene

1. Copy the HTML and job together. Set composition to your trusted HTML filename. Scripts execute in Chromium. Keep assets inline except for the local GSAP and font files staged by the renderer.
2. Replace the example footer, headings, chart and captions. Keep complete Arabic words together. The demo animates individual numerals only. Use the five example hex values as palette tokens. Set company and brand.company to the same active brand owner and provide the approved brand.colors values.
3. Set frames and fps to match the HTML duration and paused GSAP timeline. At 24 fps the demo uses 904 frames. Update every cue for a new recording. A new script needs new scene design and timing.
4. Review the preview with the intended mobile crop. Validate each narrated delivery again with scripts/render_checks.py before upload. No command here publishes anything.
