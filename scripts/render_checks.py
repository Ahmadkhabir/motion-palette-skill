"""Local export checks for trusted Motion Palette jobs. No speech generation."""
import argparse
from array import array
from fractions import Fraction
import hashlib
import json
import math
import operator
from pathlib import Path
import re
import subprocess as sp
import sys

SYNC = 0.150  # seconds, as in V4's input contract
QA_RATE = 8000  # analysis only; never written back to the reel


def check(ok, message):
    if not ok:
        raise ValueError(message)


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def audio_path(job, folder, *, required=False, preview=False):
    mode = job.get('audioMode', 'narrated' if 'audio' in job else None)
    if 'audioMode' in job:
        check(mode in ('narrated', 'silent'), 'Invalid audioMode')
    if 'requireAudio' in job:
        check(type(job['requireAudio']) is bool, 'requireAudio must be boolean')
    requires_track = (required or job.get('requireAudio') or 'audioSha256' in job
                      or any(job.get(k) for k in ('narration', 'voice', 'voice_id', 'narrator')))
    if mode == 'silent':
        check(not requires_track and 'audio' not in job,
              'Silent job conflicts with narration or audio')
        return None
    if mode is None and preview and not requires_track:
        return None  # unmarked storyboard, stills only
    name = job.get('audio')
    check(isinstance(name, str) and name.strip(),
          'Supply narration in audio, or set audioMode to silent for an intentional mute')
    path = (folder / name).resolve()
    check(path.is_file() and path.stat().st_size, 'Missing or empty audio file')
    if 'audioSha256' in job:
        expected = job['audioSha256']
        check(isinstance(expected, str) and re.fullmatch('[0-9a-fA-F]{64}', expected),
              'Invalid approved audio digest')
        check(file_sha256(path) == expected.lower(), 'Approved audio digest mismatch')
    return path


def run_checked(args):
    result = sp.run(args, stdout=sp.PIPE, stderr=sp.PIPE)
    # Both tools log only errors. Some damaged packets still yield exit code 0.
    if result.returncode or result.stderr.strip():
        detail = result.stderr.decode(errors='replace').strip()[-1000:]
        raise ValueError(f'{args[0]} failed ({result.returncode}): {detail}')
    return result.stdout


def probe(path, *, frames=False):
    fields = (['-show_frames', '-show_entries',
               'frame=media_type,best_effort_timestamp_time,width,height,pix_fmt,nb_samples']
              if frames else ['-show_format', '-show_streams'])
    return json.loads(run_checked(['ffprobe', '-v', 'error', *fields, '-of', 'json',
                                   str(Path(path).resolve())]))


def seconds(data, key='duration'):
    try:
        value = float(data[key])
    except (ValueError, TypeError, KeyError):
        raise ValueError(f'Missing or invalid {key}') from None
    check(math.isfinite(value), f'Non-finite {key}')
    return value


def decode(path, *, video, audio):
    # Decode through EOF, with no seeking, time limit, frame cap or optional maps.
    args = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-err_detect', 'explode',
            '-i', str(path.resolve())]
    if video:
        args += ['-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'null', '-']
    if audio:
        args += ['-map', '0:a:0', '-ac', '1', '-ar', str(QA_RATE), '-f', 's16le', 'pipe:1']
    pcm = array('h', run_checked(args))
    if sys.byteorder != 'little':
        pcm.byteswap()
    if audio:
        # Require at least 100 ms of active 20 ms windows above -55 dBFS RMS.
        step = QA_RATE // 50
        threshold = step * (32768 * 10 ** (-55 / 20)) ** 2
        active = 0
        for i in range(0, len(pcm) - step + 1, step):
            block = pcm[i:i + step]
            # Remove the DC component. A constant nonzero signal is also silent.
            energy = sum(map(operator.mul, block, block)) - sum(block) ** 2 / step
            if energy > threshold:
                active += 1
                if active >= 5:
                    break
        check(active >= 5, 'Silent or near-silent narration')
    return pcm


def check_source(path, duration):
    meta = probe(path)
    track = next((s for s in meta['streams'] if s['codec_type'] == 'audio'), None)
    check(track is not None, 'No audio stream in narration source')
    rate = int(track['sample_rate'])
    check(rate > 0 and int(track['channels']) > 0, 'Invalid narration stream')
    if 'start_time' in track and 'start_time' in meta['format']:
        offset = seconds(track, 'start_time') - seconds(meta['format'], 'start_time')
        check(abs(offset) <= SYNC, 'Late narration stream in source')
    declared = track.get('duration') not in (None, 'N/A')
    length = seconds(track) if declared else duration
    check(0 < length and abs(length - duration) <= SYNC, 'Align narration and timeline')
    pcm = decode(path, video=False, audio=True)
    # A decoded AAC tail can include the remainder of its last access unit.
    padding = 1024 / rate if declared and track['codec_name'] == 'aac' else 0
    actual = len(pcm) / QA_RATE
    check(length - SYNC <= actual <= length + padding + SYNC
          and duration - SYNC <= actual <= duration + padding + SYNC,
          'Decoded narration duration mismatch')
    return pcm


def compare_audio(reference, result, rate):
    check(abs(len(reference) - len(result)) <= math.ceil(1024 * QA_RATE / rate) + 8,
          'Decoded audio length changed')
    # Compare the supplied waveform at zero lag after lossy AAC coding.
    n = min(len(reference), len(result))
    a, b = reference[:n], result[:n]
    energy = sum(map(operator.mul, a, a)) * sum(map(operator.mul, b, b))
    check(energy and sum(map(operator.mul, a, b)) >= 0.90 * math.sqrt(energy),
          'Decoded audio differs from the supplied track or has shifted')


def check_export(path, fps, count, reference, *, require_audio=False):
    check(path.is_file() and path.stat().st_size > 0, 'Missing or empty reel')
    report = probe(path)
    streams = report['streams']
    videos = [s for s in streams if s['codec_type'] == 'video']
    audios = [s for s in streams if s['codec_type'] == 'audio']
    narrated = require_audio or reference is not None
    check(len(videos) == 1 and len(audios) == int(narrated)
          and len(streams) == 1 + int(narrated), 'Unexpected video/audio stream layout')
    v = videos[0]
    expected = count / fps
    check('mp4' in report['format']['format_name'].split(',')
          and abs(seconds(report['format']) - expected) <= SYNC + 0.001,
          'Invalid container or reel duration')
    check(v['codec_name'] == 'h264' and not v.get('disposition', {}).get('attached_pic')
          and (v['width'], v['height'], v['pix_fmt']) == (1080, 1920, 'yuv420p'),
          'Expected portrait H.264 1080x1920 yuv420p')
    check(Fraction(v['avg_frame_rate']) == fps and abs(seconds(v) - expected) <= 0.001
          and abs(seconds(v, 'start_time')) <= 0.001, 'Video timing mismatch')
    if v.get('nb_frames') not in (None, 'N/A'):
        check(int(v['nb_frames']) == count, 'Video frame count mismatch')
    if narrated:
        a = audios[0]
        rate = int(a['sample_rate'])
        check(a['codec_name'] == 'aac' and rate > 0 and int(a['channels']) > 0,
              'Invalid AAC stream')
        start, length = seconds(a, 'start_time'), seconds(a)
        check(abs(start) <= 1 / fps and length > 0 and abs(length - expected) <= SYNC
              and abs(start + length - expected) <= SYNC, 'Audio/video sync mismatch')

    result = decode(path, video=True, audio=narrated)
    if reference is not None:
        compare_audio(reference, result, rate)

    # Independently count presented frames and check for gaps inside the timeline.
    pictures = samples = 0
    for frame in probe(path, frames=True)['frames']:
        pts = seconds(frame, 'best_effort_timestamp_time')
        if frame['media_type'] == 'video':
            check((frame['width'], frame['height'], frame['pix_fmt']) == (1080, 1920, 'yuv420p')
                  and abs(pts - pictures / fps) <= 0.001, 'Bad decoded video frame or timestamp')
            pictures += 1
        elif narrated and frame['media_type'] == 'audio':
            check(frame['nb_samples'] > 0
                  and abs(pts - start - samples / rate) <= 0.001,
                  'Missing or discontinuous audio samples')
            samples += frame['nb_samples']
        else:
            raise ValueError('Unexpected decoded frame')
    check(pictures == count, 'Decoded video frame count mismatch')
    if narrated:
        check(samples > 0 and -0.001 <= samples / rate - length <= 1024 / rate + 0.001,
              'Decoded AAC sample count mismatch')
    return {'fps': fps, 'frames': pictures, 'video_seconds': seconds(v),
            'audio_seconds': length if narrated else None,
            'audio_start': start if narrated else None,
            'end_delta_ms': round(1000 * (start + length - expected), 3) if narrated else None}


def verify_upload(path, *, audio=None, approved_sha256=None, fps=None, frames=None):
    """Validate a narrated upload against its source or a previously approved reel."""
    check((audio is None) != (approved_sha256 is None), 'Choose one approval source')
    digest = file_sha256(path)
    if approved_sha256 is not None:
        check(digest == approved_sha256.lower(), 'Approved reel digest mismatch')
    if fps is None and frames is None:
        check(approved_sha256 is not None, 'Supply timeline fps and frames for new exports')
        v = next((s for s in probe(path)['streams'] if s['codec_type'] == 'video'), None)
        check(v is not None, 'No video stream')
        fps = int(Fraction(v['avg_frame_rate']))
        frames = round(seconds(v) * fps)
    check(fps in (24, 25, 30, 60) and frames is not None and 0 < frames <= 600 * fps,
          'Invalid expected timeline')
    reference = None
    if audio is not None:
        check(not path.samefile(audio), 'Use the separate approved narration source')
        source_digest = file_sha256(audio)
        reference = check_source(audio, frames / fps)
    report = check_export(path, fps, frames, reference, require_audio=True)
    check(file_sha256(path) == digest, 'Reel changed during validation')
    if audio is not None:
        check(file_sha256(audio) == source_digest, 'Source changed during validation')
        report['audio_sha256'] = source_digest
    return dict(report, status='passed', sha256=digest, full_decode=True,
                verification='source' if audio is not None else 'approved_reel')


def main():
    parser = argparse.ArgumentParser(description='Preflight a narrated reel before upload')
    parser.add_argument('reel', type=Path)
    approval = parser.add_mutually_exclusive_group(required=True)
    approval.add_argument('--audio', type=Path, help='Separate approved episode recording')
    approval.add_argument('--approved-sha256', help='Reel digest from a prior approval')
    parser.add_argument('--fps', type=int)
    parser.add_argument('--frames', type=int)
    args = parser.parse_args()
    try:
        result = verify_upload(args.reel, audio=args.audio, approved_sha256=args.approved_sha256,
                               fps=args.fps, frames=args.frames)
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    sys.exit(main())
