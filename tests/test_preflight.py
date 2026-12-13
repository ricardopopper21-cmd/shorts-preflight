from contextlib import redirect_stdout
from fractions import Fraction
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import shorts_preflight as sp


ROOT = Path(__file__).resolve().parents[1]
CUE = "1\n00:00:00,000 --> 00:00:01,000\nHello"


def sample():
    return {
        "streams": [{"width": 90, "height": 160, "time_base": "1/600",
                     "duration_ts": 600}],
        "frames": [{"best_effort_timestamp": i * 10} for i in range(60)],
        "format": {"duration": "1.000000"},
    }


def issues(data):
    return sp.check_video(data, 90, 160, Fraction(60), Fraction(1))[1]


class TimingTests(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(issues(sample()), [])

    def test_rotation(self):
        data = sample()
        data["streams"][0].update(width=160, height=90, side_data_list=[{"rotation": -90}])
        self.assertEqual(issues(data), [])

    def test_drift_with_correct_average(self):
        data = sample()
        data["frames"][3]["best_effort_timestamp"] += 4
        self.assertIn("Frame 4", issues(data)[0])

    def test_duplicate(self):
        data = sample()
        data["frames"][5] = data["frames"][4]
        self.assertIn("Frame 6", issues(data)[0])

    def test_missing_last_frame(self):
        data = sample()
        data["frames"].pop()
        self.assertIn("59 frames", issues(data)[0])

    def test_extra_audio_tail(self):
        data = sample()
        data["format"]["duration"] = "1.05"
        self.assertIn("Container", issues(data)[0])

    def test_wrong_size_and_non_square_pixels(self):
        data = sample()
        data["streams"][0].update(width=180, sample_aspect_ratio="1:2")
        self.assertEqual(len(issues(data)), 2)

    def test_missing_timing(self):
        with self.assertRaises(ValueError):
            issues({"streams": [{}]})

    def test_no_video(self):
        with self.assertRaises(ValueError):
            issues({"streams": []})


class SubtitleTests(unittest.TestCase):
    def test_windows_bom(self):
        self.assertEqual(sp.check_srt("\ufeff" + CUE.replace("\n", "\r\n"), 1), (1, []))

    def test_touching(self):
        cue = "2\n00:00:01,000 --> 00:00:02,000\nWorld"
        self.assertEqual(sp.check_srt(CUE + "\n\n" + cue, 2), (2, []))

    def test_missing_separator(self):
        self.assertIn("blank line", sp.check_srt(CUE + "\n" + CUE, 2)[1][0])

    def test_invalid_blocks(self):
        for text in ("", "Hello", CUE.replace("01,000", "60,000"),
                     CUE.replace("01,000", "00,000"), CUE.replace("Hello", "")):
            with self.subTest(text=text):
                self.assertTrue(sp.check_srt(text, 60)[1])

    def test_short_video_limits_captions(self):
        data = sample()
        data["streams"][0]["duration_ts"] = 540
        limit = sp.check_video(data, 90, 160, Fraction(60), Fraction(1))[2]
        self.assertIn("beyond", sp.check_srt(CUE, limit)[1][0])


class CommandTests(unittest.TestCase):
    def run_json(self, *args):
        with redirect_stdout(io.StringIO()) as output:
            result = sp.main([*map(str, args), "--json"])
        return result, json.loads(output.getvalue())

    def test_no_caption_text_in_json(self):
        result, report = self.run_json("--srt", ROOT / "examples/overlap.srt")
        self.assertEqual(result, 1)
        self.assertEqual(len(report["issues"]), 2)
        self.assertNotIn("Too late", str(report))

    def test_no_probe_for_srt(self):
        with patch.object(sp, "probe", side_effect=AssertionError):
            self.assertEqual(self.run_json("--srt", ROOT / "examples/clean.srt")[0], 0)

    def test_missing_input(self):
        self.assertEqual(self.run_json("missing-file.mp4")[0], 2)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
    def test_real_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "short test.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "color=size=90x160:rate=60:duration=1",
                            "-c:v", "mpeg4", str(path)], check=True)
            result, report = self.run_json(path, "--size", "90x160", "--seconds", "1")
            self.assertEqual(result, 0, report)
            self.assertEqual(report["observed"]["frames"], 60)
            self.assertEqual(self.run_json(path)[0], 1)
