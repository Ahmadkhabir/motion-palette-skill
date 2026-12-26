# Render a Motion Palette job

Install Python 3.10+, Node 18+, npm, FFmpeg and ffprobe with H.264/AAC support. Install Noto Sans Arabic regular and bold for Arabic. Run from the repository root. The included jobs use fictional brands and require no network after installation.

```sh
npm install
npm test
python3 scripts/render.py examples/brief.json output/preview --preview
python3 scripts/render.py examples/brief.json output/arabic
python3 scripts/render.py examples/timed.json output/english
```

Use python instead of python3 on Windows if appropriate. The output folder is for one job. Reusing it replaces files of the same name. Keep previews and private work outside version control.

## From a post to a job

The host verifies the account and reads its approved palette. Pass matching company and brand.company IDs plus brand.id. Use short alphanumeric IDs with underscores or hyphens. The local check is an extra guard. The host remains responsible for access control. Pass five resolved six-digit hex roles. Roles may repeat. Text is checked against its surface. Use series for a short brand label and rtl for progress direction. Supply font only when the family is installed.

Use script with one beat per line. Separate headline, lower caption and optional visual labels with vertical bars. The director estimates the silent duration and selects cards per beat. Review timeline.json, then move its entries into scenes for editorial control. Set duration to the last end time. Select a new mode or card when the suggested artwork cannot show the idea.

For narration use scenes instead, starting at zero in increasing seconds. Supply duration in seconds and audio as a local file path relative to the job, including a video file with an audio stream if appropriate. The track should already match the duration within 0.15 seconds. Use start, head, sub, up to four items, optional intent, card ID and mode. For title, quote and type use cues as pairs of seconds relative to this beat and the text to show. See the timed example. fps defaults to 30 and accepts 24, 25, 30 or 60. Limit jobs to ten minutes. Align cuts to the frame grid where possible.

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

Preview renders midpoint stills plus cover.jpg and timeline.json. A full run exports reel.mp4 at 1080 × 1920 with optional audio, checks stream presence and frame count, then updates .motion-history beside the output folder. Keep jobs for one workspace under a common parent and serialize simultaneous runs for one brand. The file stores card IDs and opener modes for the latest five runs. Explicit modes override variation. Never publish these records. Delete the corresponding local history file to reset recommendations.

The renderer does not fetch brand settings, generate speech, transcribe, call external effects or post to social platforms. Those steps require the host. The optional effects adapter remains separate. Preview the actual export on a phone for safe areas, captions and speech alignment.
