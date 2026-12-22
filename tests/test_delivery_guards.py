import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from continuous_subtitles import check_layout
from mix_episode import check_mix, placement, MASTER, RATE
from narration_gaps import analyze
from verify_delivery import check_pixels, delivery_video, file_digest


class DeliveryGuards(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "测试菜20261222"
        self.folder.mkdir()

    def test_film_name_and_old_extra_copy(self):
        placeholder = self.folder / "final.mp4"
        placeholder.touch()
        with self.assertRaises(ValueError):
            delivery_video(self.folder, "final.mp4")
        expected = self.folder / (self.folder.name + ".mp4")
        placeholder.rename(expected)
        self.assertEqual(delivery_video(self.folder), expected)
        placeholder.touch()
        with self.assertRaises(ValueError):
            delivery_video(self.folder)

    def test_changed_ass_cannot_pass_by_moving_the_review_band(self):
        path = self.folder / "captions.ass"
        text = (r"Dialogue: 0,0,1,Default,,0,0,0,,{\an5\pos(540,1388)\blur0.35}TEST" + "\n"
                r"Dialogue: 1,0,1,Ingredients,,0,0,0,,{\an4\pos(60,435)\blur0.35}RICE")
        path.write_text(text)
        check_layout(path)
        for value, bad in [("1388","715"), ("1388","1000"), ("60,435","180,435"),
                           ("TEST",r"{\pos(540,715)}TEST")]:
            path.write_text(text.replace(value,bad))
            with self.assertRaises(ValueError):
                check_layout(path)
        path.write_text(text.splitlines()[0].replace("1388","423"))
        check_layout(path)

    def test_pixel_check_requires_same_video_and_ass(self):
        path = self.folder / "captions.ass"
        path.write_text(r"Dialogue: 0,0,1,Default,,0,0,0,,{\an5\pos(540,423)}TEST")
        video = self.folder / "test.mp4"
        video.write_bytes(b"one")
        report = self.root / "pixels.json"
        report.write_text(json.dumps({"pass": True, "video_sha256": file_digest(video),
                                     "ass_sha256": file_digest(path), "total_frames": 30, "covered_frames": 30}))
        self.assertEqual(check_pixels(video,path,report)["verified_frames"],30)
        video.write_bytes(b"two")
        with self.assertRaises(ValueError):
            check_pixels(video,path,report)

    def test_voice_gaps_measure_real_audio(self):
        from array import array
        for n, count in [(1,0),(2,1)]:
            audio = array("f", [0, 0.1] + [0, 0] * (n * RATE) + [0.1, 0])
            report = analyze(audio, [{"start":0},{"start":n}])
            self.assertEqual(report["review_count"], count)
            self.assertEqual(report["max_seconds"], n)

    def test_reject_renamed_stem_and_unheard_or_changed_clip(self):
        path = self.root / "kitchen.wav"
        path.write_bytes(b"test")
        cue = dict(file=path.name, action="pour", start=0, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        with patch("mix_episode.decode", return_value=[0]*10):
            with self.assertRaises(ValueError):
                placement(cue,self.root,100,effect=True)
            cue["solo_clean"] = True
            with self.assertRaises(ValueError):
                placement(cue,self.root,10,effect=True)
            self.assertEqual(placement(cue,self.root,100,effect=True)[0],0)
            path.write_bytes(b"another clip")
            with self.assertRaises(ValueError):
                placement(cue,self.root,100,effect=True)

    def test_final_audio_bound_to_review_and_work_order(self):
        receipt = self.root / "mix-review.json"
        receipt.write_text(json.dumps(dict(music=MASTER,effects=[],aac_sha256="approved",
                                           gaps=dict(lines=24,review_count=0,max_seconds=0.66))))
        with patch("mix_episode.audio_hash",return_value="another mix"):
            with self.assertRaises(ValueError):
                check_mix("video",receipt)
        with patch("mix_episode.audio_hash",return_value="approved"):
            self.assertTrue(check_mix("video",receipt)["aac_match"])
            with self.assertRaises(ValueError):
                check_mix("video",receipt,music=None)
