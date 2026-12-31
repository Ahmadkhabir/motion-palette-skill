import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from render import HERE, audio_path, prepare, render


class TestV5(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.job = json.loads((HERE / "scipy.json").read_text())
        self.job["composition"] = str(HERE / "scipy.html")
        self.out = self.base / "out.mp4"

    def run_job(self, required=False):
        path = self.base / "job.json"
        path.write_text(json.dumps(self.job))
        render(path, self.out, self.base / "font.ttf", required)

    def test_intentional_silence(self):
        self.assertIsNone(audio_path(self.job, self.base))

    def test_required_overrides_silence(self):
        with self.assertRaisesRegex(ValueError, "conflicts"):
            self.run_job(True)

    def test_missing_narration(self):
        self.job["audioMode"] = "narrated"
        with self.assertRaisesRegex(ValueError, "Supply narration"):
            self.run_job()

    def test_replaced_source(self):
        (self.base / "take.wav").write_bytes(b"other")
        self.job.update(audioMode="narrated", audio="take.wav", audioSha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.run_job()

    def test_no_digest(self):
        (self.base / "take.wav").write_bytes(b"other")
        self.job.update(audioMode="narrated", audio="take.wav")
        with self.assertRaisesRegex(ValueError, "Pin the approved"):
            self.run_job()

    def test_palette_swap(self):
        self.job["brand"]["colors"].update(primary="#ECE6D8", ink="#C8A43F")
        self.assertEqual(prepare("#C8A43F #ECE6D8", self.job), "#ECE6D8 #C8A43F")

    def test_company(self):
        self.job["company"] = "Other"
        with self.assertRaisesRegex(ValueError, "Brand mismatch"):
            self.run_job()

    def test_qa_failure_keeps_output_absent(self):
        (self.base / "font.ttf").touch()
        with patch("render.subprocess.run"), patch(
            "render.check_export", side_effect=ValueError("bad video")
        ):
            with self.assertRaisesRegex(ValueError, "bad video"):
                self.run_job()
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
