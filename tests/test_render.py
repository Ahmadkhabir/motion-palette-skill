"""Offline regression tests. Run from the project root with unittest discover."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import render
from scripts import render_checks as qa

ROOT = Path(__file__).resolve().parents[1]


def ffmpeg(*args):
    sp.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', *map(str, args)], check=True)


class IntentTests(unittest.TestCase):
    def test_fail_closed(self):
        for job in ({}, {'audioMode': 'narrated'}, {'audioMode': None},
                    {'audioMode': 'silnt'}, {'audio': ''}, {'audio': '   '},
                    {'audio': False}, {'audio': None}, {'audio': []},
                    {'audio': 'missing.file'}, {'audio': '.'}):
            with self.subTest(job=job), self.assertRaises(ValueError):
                qa.audio_path(job, ROOT)

    def test_explicit_mute_and_unmarked_preview(self):
        self.assertIsNone(qa.audio_path({'audioMode': 'silent'}, ROOT))
        self.assertIsNone(qa.audio_path({}, ROOT, preview=True))
        for example in ('brief', 'timed'):
            job = json.loads((ROOT / 'examples' / (example + '.json')).read_text())
            self.assertIsNone(qa.audio_path(job, ROOT))

    def test_no_silent_fallback(self):
        mute = {'audioMode': 'silent'}
        for entry in ({'voice': 'nader'}, {'narration': 'voiceover'}, {'audio': ''},
                      {'requireAudio': True}, {'audioSha256': '0'*64}, {'audio': 'ok.wav'}):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                qa.audio_path(mute | entry, ROOT)
        for job in (mute, {}, {'audioMode': 'narrated'}):
            with self.assertRaises(ValueError):
                qa.audio_path(job, ROOT, required=True, preview=True)

    def test_empty_and_approved_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'approved.wav'
            path.touch()
            job = {'audio': path.name}
            with self.assertRaisesRegex(ValueError, 'empty'):
                qa.audio_path(job, path.parent)
            path.write_bytes(b'approved bytes')
            self.assertEqual(qa.audio_path(job, path.parent), path.resolve())
            job['audioSha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(qa.audio_path(job, path.parent), path.resolve())
            path.write_bytes(b'different bytes')
            with self.assertRaisesRegex(ValueError, 'digest'):
                qa.audio_path(job, path.parent)

    def test_even_zero_exit_with_errors_fails(self):
        with patch.object(sp, 'run', return_value=sp.CompletedProcess([], 0, b'', b'error')):
            with self.assertRaises(ValueError):
                qa.run_checked(['ffmpeg'])


class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.dir = Path(scratch.name)
        cls.voice = cls.dir / 'source.wav'
        cls.mute = cls.dir / 'mute.wav'
        cls.video = cls.dir / 'picture.mp4'
        cls.good = cls.dir / 'good.mp4'
        # Deterministic non-musical test signal. No personal asset is needed.
        ffmpeg('-f', 'lavfi', '-i', 'anoisesrc=r=24000:d=1:amplitude=0.3:seed=7',
               '-af', 'lowpass=f=2200', cls.voice)
        ffmpeg('-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono:d=1', cls.mute)
        ffmpeg('-f', 'lavfi', '-i', 'color=blue:s=1080x1920:r=24:d=1',
               '-c:v', 'libx264', '-threads', 2, '-preset', 'ultrafast', cls.video)
        ffmpeg('-i', cls.video, '-i', cls.voice, '-map', '0:v', '-map', '1:a',
               '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', 'faststart', cls.good)
        cls.ref = qa.check_source(cls.voice, 1)

    def test_narrated_and_video_source(self):
        qa.check_export(self.good, 24, 24, self.ref)
        self.assertTrue(qa.check_source(self.good, 1))

    def test_preflight_source_and_reuse(self):
        cmd = [sys.executable, str(ROOT / 'scripts/render_checks.py'), str(self.good)]
        first = json.loads(sp.check_output([*cmd, '--audio', self.voice, '--fps', '24', '--frames', '24']))
        self.assertEqual(first['status'], 'passed')
        self.assertEqual(first['sha256'], hashlib.sha256(self.good.read_bytes()).hexdigest())
        self.assertEqual(first['audio_sha256'], hashlib.sha256(self.voice.read_bytes()).hexdigest())
        again = json.loads(sp.check_output([*cmd, '--approved-sha256', first['sha256']]))
        self.assertTrue(again['full_decode'])
        self.assertEqual(again['verification'], 'approved_reel')
        self.assertEqual(again['frames'], 24)

    def test_preflight_rejects_missing_or_mismatched_approval(self):
        for opts in ([], ['--approved-sha256', '0' * 64], ['--audio', self.voice],
                     ['--audio', self.good, '--fps', '24', '--frames', '24']):
            with self.subTest(opts=opts):
                r = sp.run([sys.executable, str(ROOT / 'scripts/render_checks.py'),
                            self.good, *opts], capture_output=True)
                self.assertNotEqual(r.returncode, 0)
                self.assertFalse(r.stdout)

    def test_approved_digest_never_waives_audio_check(self):
        with self.assertRaisesRegex(ValueError, 'layout'):
            qa.verify_upload(self.video, approved_sha256=qa.file_sha256(self.video))
        out = self.dir / 'quiet-approved.mp4'
        ffmpeg('-i', self.video, '-i', self.mute, '-c:v', 'copy', '-c:a', 'aac', out)
        with self.assertRaisesRegex(ValueError, 'silent'):
            qa.verify_upload(out, approved_sha256=qa.file_sha256(out))

    def test_mute_only_by_intent(self):
        qa.check_export(self.video, 24, 24, None)
        with self.assertRaisesRegex(ValueError, 'layout'):
            qa.check_export(self.video, 24, 24, self.ref)
        with self.assertRaisesRegex(ValueError, 'layout'):
            qa.check_export(self.good, 24, 24, None)

    def test_bad_sources(self):
        quiet = self.dir / 'quiet.wav'
        ffmpeg('-i', self.voice, '-af', 'volume=-55dB', quiet)
        for path, seconds, reason in ((self.video, 1, 'No audio'), (self.mute, 1, 'silent'),
                                      (quiet, 1, 'silent'), (self.voice, 1.25, 'Align')):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, reason):
                qa.check_source(path, seconds)

    def test_dc_is_not_speech(self):
        out = self.dir / 'dc.wav'
        ffmpeg('-f', 'lavfi', '-i', 'aevalsrc=0.25:s=24000:d=1', out)
        with self.assertRaisesRegex(ValueError, 'silent'):
            qa.check_source(out, 1)

    def test_missing_frame_count_and_discontinuities(self):
        header = qa.probe(self.good)
        for stream in header['streams']:
            stream.pop('nb_frames', None)
        records = qa.probe(self.good, frames=True)
        with patch.object(qa, 'probe', side_effect=[header, records]), \
             patch.object(qa, 'decode', return_value=self.ref):
            qa.check_export(self.good, 24, 24, self.ref)
        for kind in ('video', 'audio'):
            frame = [f for f in records['frames'] if f['media_type'] == kind][8]
            with self.subTest(kind=kind), patch.dict(frame, best_effort_timestamp_time='0'), \
                 patch.object(qa, 'probe', side_effect=[header, records]), \
                 patch.object(qa, 'decode', return_value=self.ref), \
                 self.assertRaisesRegex(ValueError, 'timestamp|discontinuous'):
                qa.check_export(self.good, 24, 24, self.ref)
        records['frames'] = [f for f in records['frames'] if f['media_type'] != 'video'
                             or float(f['best_effort_timestamp_time']) < 0.95]
        with patch.object(qa, 'probe', side_effect=[header, records]), \
             patch.object(qa, 'decode', return_value=self.ref), \
             self.assertRaisesRegex(ValueError, 'Decoded video frame count'):
            qa.check_export(self.good, 24, 24, self.ref)

    def test_silent_aac(self):
        out = self.dir / 'silent-aac.mp4'
        ffmpeg('-i', self.video, '-i', self.mute, '-c:v', 'copy', '-c:a', 'aac', out)
        with self.assertRaisesRegex(ValueError, 'silent'):
            qa.check_export(out, 24, 24, self.ref)

    def test_second_video_is_not_audio(self):
        out = self.dir / 'two-videos.mp4'
        ffmpeg('-i', self.video, '-map', '0:v', '-map', '0:v', '-c', 'copy', out)
        with self.assertRaisesRegex(ValueError, 'layout'):
            qa.check_export(out, 24, 24, self.ref)

    def test_wrong_fps_count_and_size(self):
        for fps, count in ((30, 30), (24, 23)):
            with self.assertRaises(ValueError):
                qa.check_export(self.video, fps, count, None)
        out = self.dir / 'small.mp4'
        ffmpeg('-i', self.video, '-vf', 'scale=108:192', '-c:v', 'libx264', out)
        with self.assertRaisesRegex(ValueError, 'portrait'):
            qa.check_export(out, 24, 24, None)

    def test_audio_start_and_end(self):
        out = self.dir / 'timing.mp4'
        for extra in (['-itsoffset', '0.12', '-i', self.voice],
                      ['-i', self.voice, '-af', 'atrim=end=0.6']):
            ffmpeg('-i', self.video, *extra, '-c:v', 'copy', '-c:a', 'aac', out)
            with self.assertRaisesRegex(ValueError, 'sync'):
                qa.check_export(out, 24, 24, self.ref)

    def test_same_length_shifted_waveform(self):
        out = self.dir / 'shifted.mp4'
        ffmpeg('-i', self.video, '-i', self.voice, '-af', 'adelay=200,atrim=end=1',
               '-c:v', 'copy', '-c:a', 'aac', out)
        with self.assertRaisesRegex(ValueError, 'shifted'):
            qa.check_export(out, 24, 24, self.ref)

    def test_truncated_faststart_file(self):
        out = self.dir / 'truncated.mp4'
        out.write_bytes(self.good.read_bytes()[:-700])
        with self.assertRaises(ValueError):
            qa.check_export(out, 24, 24, self.ref)

    def test_corrupt_late_packets_with_valid_headers(self):
        for stream in ('v:0', 'a:0'):
            with self.subTest(stream=stream):
                packets = json.loads(sp.check_output([
                    'ffprobe', '-v', 'error', '-select_streams', stream, '-show_packets',
                    '-show_entries', 'packet=pos,size', '-of', 'json', self.good]))['packets']
                packet = packets[-2]
                pos, size = int(packet['pos']), int(packet['size'])
                data = bytearray(self.good.read_bytes())
                data[pos:pos+size] = b'\xff' * size
                out = self.dir / 'broken.mp4'
                out.write_bytes(data)
                self.assertEqual(len(qa.probe(out)['streams']), 2)
                with self.assertRaisesRegex(ValueError, 'ffmpeg failed'):
                    qa.check_export(out, 24, 24, self.ref)


class RenderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.job = self.dir / 'job.json'
        self.out = self.dir / 'export'
        self.spec = json.loads((ROOT / 'examples/timed.json').read_text())
        self.spec.update(duration=1, scenes=[{'start': 0, 'head': 'اختبار'}])
        self.args = [str(ROOT / 'scripts/render.py'), str(self.job), str(self.out)]

    def run_job(self, *opts):
        self.job.write_text(json.dumps(self.spec))
        sp.run([sys.executable, *self.args, *opts], check=True)

    def test_cli_rejects_silent_job_on_narration_lane(self):
        self.job.write_text(json.dumps(self.spec))
        result = sp.run([sys.executable, *self.args, '--require-audio'], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'conflicts', result.stderr)
        self.assertFalse(self.out.exists())

    def test_preview_and_silent_render(self):
        self.run_job('--preview')
        self.assertTrue((self.out / '00.jpg').is_file())
        self.assertFalse((self.out / 'reel.mp4').exists())
        self.assertFalse((self.dir / '.motion-history').exists())
        self.run_job()
        self.assertEqual(len(qa.probe(self.out / 'reel.mp4')['streams']), 1)
        self.assertEqual(len(list((self.dir / '.motion-history').glob('*.json'))), 1)

    def test_narrated_render(self):
        source = self.dir / 'local.wav'
        ffmpeg('-f', 'lavfi', '-i', 'anoisesrc=r=44100:d=1:amplitude=0.2:seed=3',
               '-af', 'lowpass=f=2400', source)
        self.spec.update(audioMode='narrated', audio=source.name)
        self.run_job('--require-audio')
        self.assertEqual(len(qa.probe(self.out / 'reel.mp4')['streams']), 2)

    def test_failed_qa_preserves_existing_delivery(self):
        self.out.mkdir()
        for name in ('cover.jpg', 'timeline.json', 'reel.mp4'):
            (self.out / name).write_bytes(b'previous')
        self.job.write_text(json.dumps(self.spec))
        with patch.object(sys, 'argv', self.args), \
             patch.object(render, 'check_export', side_effect=ValueError('rejected')), \
             self.assertRaisesRegex(ValueError, 'rejected'):
            render.render()
        self.assertEqual(len(list(self.out.iterdir())), 3)
        for file in self.out.iterdir():
            self.assertEqual(file.read_bytes(), b'previous')
        self.assertFalse((self.dir / '.motion-history').exists())
