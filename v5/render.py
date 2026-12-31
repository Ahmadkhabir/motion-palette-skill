"""Render trusted local HyperFrames compositions with Motion Palette audio QA."""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from render_checks import audio_path, check, check_export, check_source

TOKENS = dict(
    background="#0A0A05",
    primary="#C8A43F",
    ink="#ECE6D8",
    highlight="#97702E",
    card="#261F18",
)


def prepare(html, job):
    brand = job["brand"]
    check(
        job.get("company") and brand["company"] == job["company"] and brand.get("id"),
        "Brand mismatch",
    )
    colors = brand["colors"]
    for name in TOKENS:
        check(re.fullmatch("#[0-9A-Fa-f]{6}", colors[name]), "Bad color " + name)
    mapping = {v: colors[k] for k, v in TOKENS.items()}
    return re.sub("|".join(mapping), lambda m: mapping[m[0]], html)


def add_effects(src, dest, cues, duration):
    import numpy as np

    with wave.open(str(src)) as f:
        sr = f.getframerate()
        check(
            f.getnchannels() == 1 and f.getsampwidth() == 2 and sr >= 16000,
            "Effects need mono PCM16 WAV, 16 kHz or higher",
        )
        voice = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float) / 32768
    fx = np.zeros_like(voice)
    rng = np.random.default_rng(18)
    for a, kind in cues:
        check(kind in ("tap", "swish") and 0 <= a < duration, "Invalid effect cue")
        i = int(a * sr)
        t = np.arange(round(0.2 * sr)) / sr
        if kind == "swish":
            s = (
                np.convolve(rng.normal(size=len(t)), np.hanning(32) / 25, "same")
                * np.sin(np.pi * t / 0.2) ** 3
            )
        else:
            s = (
                (
                    0.75 * np.sin(2 * np.pi * t * (640 - 1300 * t))
                    + 0.25 * rng.normal(size=len(t))
                )
                * np.exp(-85 * t)
                * np.minimum(1, t * 1500)
            )
        chunk = fx[i : i + len(t)]
        chunk += s[: len(chunk)] / max(abs(s)) * 0.037
    mix = voice + fx
    with wave.open(str(dest), "wb") as f:
        f.setparams((1, 2, sr, 0, "NONE", "NONE"))
        f.writeframes(
            (mix / max(1, max(abs(mix)) / 0.97) * 32767).astype("<i2").tobytes()
        )


def render(job_path, output, font, required=False):
    job = json.loads(job_path.read_text(encoding="utf8"))
    fps, frames = job["fps"], job["frames"]
    check(
        type(fps) == int
        and fps in (24, 25, 30, 50, 60)
        and type(frames) == int
        and 0 < frames <= 600 * fps,
        "Invalid timeline",
    )
    duration = frames / fps
    src = audio_path(job, job_path.parent, required=required)
    if src:
        check("audioSha256" in job, "Pin the approved narration digest")
        check(src != output.resolve(), "Keep the recording separate")
    reference = check_source(src, duration) if src else None
    html = prepare(
        (job_path.parent / job["composition"]).read_text(encoding="utf8"), job
    )
    check(
        output.suffix.lower() == ".mp4" and not output.exists(), "Choose a new MP4 path"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root = Path(tmp).resolve()
        film = root / "film"
        film.mkdir()
        (film / "index.html").write_text(html, encoding="utf8")
        shutil.copyfile(font, film / "NotoSansArabic-Bold.ttf")
        shutil.copyfile(
            HERE / "node_modules/gsap/dist/gsap.min.js", film / "gsap.min.js"
        )
        visual = root / "visual.mp4"
        reel = root / "reel.mp4"
        if src and job.get("effects"):
            mix = root / "mix.wav"
            add_effects(src, mix, job["effects"], duration)
            src = mix
        subprocess.run(
            [
                str(HERE / "node_modules/.bin/hyperframes"),
                "render",
                str(film),
                "-f",
                str(fps),
                "-o",
                str(visual),
                "--strict",
            ],
            check=True,
        )
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(visual)]
        if src:
            cmd += [
                "-i",
                str(src),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
            ]
        else:
            cmd += ["-map", "0:v:0", "-an"]
        subprocess.run(
            cmd + ["-c:v", "copy", "-movflags", "+faststart", str(reel)], check=True
        )
        check_export(reel, fps, frames, reference, require_audio=required)
        reel.replace(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("job", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--font", type=Path, required=True)
    p.add_argument("--require-audio", action="store_true")
    a = p.parse_args()
    render(a.job, a.output, a.font, a.require_audio)
