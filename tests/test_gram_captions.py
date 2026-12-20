import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from continuous_subtitles import build
from verify_delivery import subtitles


class GramCaptions(unittest.TestCase):
    def test_both_caption_sources_and_formats(self):
        cues = [
            {"start": 0, "subtitle": "ADD 15 G OIL AND 4\u00a0g SALT"},
            {"start": 1, "text": "120 GRAMS OF WATER AND 1.5 grams OF YEAST"},
            {"start": 2, "subtitle": r"300G FLOUR\NAND 1\NGRAM OF SALT"},
            {"start": 3, "subtitle": "15g OIL, 2 KG, 4 MG, 10 GARLIC CLOVES"},
        ]
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "cues.json"
            source.write_text(json.dumps(cues), encoding="utf-8")
            build(SimpleNamespace(cues=source, out_dir=folder, video_duration=4))
            ass, srt = [folder / ("en_subtitles." + ext) for ext in ("ass", "srt")]
            self.assertEqual(subtitles(ass, srt, 4)["cues"], 4)
            for path in (ass, srt):
                text = path.read_text(encoding="utf-8").replace(r"\N", "\n")
                self.assertIn("ADD 15g OIL AND 4g SALT", text)
                self.assertIn("120g OF WATER AND 1.5g OF YEAST", text)
                self.assertIn("300g FLOUR\nAND 1g OF SALT", text)
                self.assertIn("15g OIL, 2 KG, 4 MG, 10 GARLIC CLOVES", text)
                path.write_text(path.read_text(encoding="utf-8").replace("15g", "15 G"), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "15g"):
                subtitles(ass, srt, 4)
