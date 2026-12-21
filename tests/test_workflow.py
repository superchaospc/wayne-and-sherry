import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from episode import episode
from regions import convert
from verify_delivery import check_dialogue, copy_txt, dialogue_voice


class Workflow(unittest.TestCase):
    def test_options_are_independent(self):
        for options, voice, mirror in [
                (["--hands", "female"], "sherry", False),
                (["--hands", "male"], "wayne", False),
                (["--hands", "male", "--mirror"], "wayne", True),
                (["--hands", "unclear"], "sherry", False),
                (["--voice", "wayne", "--hands", "female"], "wayne", False),
                (["--voice", "sherry", "--hands", "male", "--mirror"], "sherry", True),
                (["--voice", "wayne", "--mirror"], "wayne", True)]:
            row = episode(options)
            self.assertEqual((row["voice"],row["mirror"]), (voice,mirror))
            self.assertEqual(row["clean_plate_filter"], "hflip" if mirror else "null")
            self.assertEqual(row["music"], "~/Music/Wayne Cooking/Wok and Roll.mp3")
            self.assertEqual(row["dynamic_watermark_tool"], "Watermark Remover")
            partner = "Sherry" if voice == "wayne" else "Wayne"
            self.assertEqual(row["opening_prefix"], f"Today, {partner}")
            self.assertEqual(row["opening_subject"], partner)
            self.assertIn(f"Speak as {voice.title()}", row["opening_brief"])
            self.assertIn(f"{partner} asked or challenged", row["opening_brief"])
            self.assertEqual(row["ending"], ["Done and dusted.", "Out of this world!"])

    def test_voice_review(self):
        pending = episode(["--mirror"])
        self.assertIsNone(pending["voice"])
        self.assertIsNone(pending["opening_prefix"])
        self.assertEqual(pending["voice_source"], "review_required")
        self.assertEqual(episode(["--hands", "male"])["voice_source"], "hands")
        self.assertEqual(episode(["--hands", "unclear"])["voice_source"], "fallback")
        self.assertEqual(episode(["--voice", "wayne", "--hands", "female"])["voice_source"], "explicit")
        with TemporaryDirectory() as temp:
            order = Path(temp) / "episode.json"
            for invalid in (pending, dict(episode(["--hands", "male"]), opening_prefix="Today, Wayne")):
                order.write_text(json.dumps(invalid))
                with self.assertRaises(ValueError):
                    dialogue_voice(order)

    def test_partner_matches_work_order(self):
        with self.assertRaises(ValueError):
            dialogue_voice()
        self.assertEqual(dialogue_voice(voice="wayne"), "wayne")
        with TemporaryDirectory() as temp:
            order = Path(temp) / "episode.json"
            for voice, partner in (("sherry", "WAYNE"), ("wayne", "SHERRY")):
                order.write_text(json.dumps(episode(["--voice", voice])))
                narrator = dialogue_voice(order)
                self.assertEqual(narrator, voice)
                for name in ("WAYNE", "SHERRY"):
                    lines = ["TODAY,", f"{name} CHALLENGED ME", "TO MAKE NOODLES",
                             "DONE AND DUSTED", "OUT OF THIS WORLD"]
                    cues = [(i, i + 1, line) for i, line in enumerate(lines)]
                    if name == partner:
                        self.assertEqual(check_dialogue(cues, narrator)["voice"], voice)
                    else:
                        with self.assertRaises(ValueError):
                            check_dialogue(cues, narrator)
            order.write_text("{}")
            with self.assertRaises(ValueError):
                dialogue_voice(order)

    def test_fixed_dialogue(self):
        ending = ["DONE AND DUSTED", "OUT OF THIS WORLD"]
        def check(lines):
            return check_dialogue([(i, i + 1, line) for i, line in enumerate(lines)], "sherry")

        for intro in [["TODAY, WAYNE ASKED ME TO MAKE TOFU"],
                      ["TODAY,", "WAYNE CHALLENGED ME", "TO MAKE NOODLES"],
                      ["TODAY,\nWAYNE WANTED TO SEE IF I COULD MAKE BAO"]]:
            self.assertEqual(check(intro + ending)["ending"], ending)
        for intro in ["HEY, TODAY, WAYNE ASKED ME", "WAYNE AND I ARE MAKING TOFU",
                      "TODAY, WAYNE AND I ARE MAKING BAO", "TODAY, WAYNETTE ASKED ME"]:
            with self.assertRaises(ValueError):
                check([intro] + ending)
        for tail in [ending[::-1], ending[:1], [" ".join(ending)], ending + ["ENJOY"],
                     ["DONE AND DUSTED", "OUT OF THIS WORLD ENJOY"]]:
            with self.assertRaises(ValueError):
                check(["TODAY, WAYNE ASKED ME TO MAKE TOFU"] + tail)

    def test_music_overrides(self):
        self.assertIsNone(episode(["--no-music"])["music"])
        self.assertEqual(episode(["--music", "custom.wav"])["music"], "custom.wav")
        self.assertTrue(episode([])["music"].endswith("Wok and Roll.mp3"))

    def test_music_length(self):
        from prepare_music import filters
        for seconds in (15.5, 80, 178, 180, 241):
            self.assertIn(f"atrim=end_sample={round(seconds * 48000)},", filters(seconds))
        for seconds in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                filters(seconds)

    def test_track_preserves_unmasked_pixels_and_orientation(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            mask = Image.new("L", (4,2))
            mask.paste(255, (0,0,2,2))
            mask.save(root / "mask.png")
            src = bytes(range(48))
            for x in (0,2,4):
                r = dict(x=x, y=2, w=4, h=2, u=0, v=0, mask="mask.png")
                args = (src, (8,4), (4,2), [r], root)
                packed = convert(*args)
                self.assertEqual(packed[:4], src[16+x:20+x])
                self.assertEqual(convert(*args,packed), src)
                changed = convert(*args, bytes([255])*12)
                self.assertEqual([i for i,b in enumerate(changed) if b==255],
                                 [16+x,17+x,24+x,25+x,36+x//2,44+x//2])
                with self.assertRaises(ValueError):
                    convert(src, (8,4), (4,2), [r,r], root)

    def test_signature(self):
        import subprocess
        root = Path(__file__).resolve().parents[1]
        row = episode([])
        self.assertEqual(row["brand"], "Wayne & Sherry")
        self.assertEqual(row["watermark_text"], "Wayne & Sherry | Chinese Home Cooking")
        self.assertEqual(row["watermark_font_px"], 31)
        with TemporaryDirectory() as folder:
            output = Path(folder) / "signature.png"
            subprocess.run([sys.executable, str(root/"scripts/make_watermark.py"),
                            "--text", row["watermark_text"], "--size", str(2*row["watermark_font_px"]),
                            "--output", str(output)], check=True)
            with Image.open(root/"assets/wayne-and-sherry.png") as logo, Image.open(output) as rebuilt:
                self.assertEqual(logo.mode, "RGBA")
                self.assertLess(logo.width, 1080 * 0.45)
                self.assertLess(abs(logo.width - rebuilt.width), 4)
                self.assertLess(abs(logo.height - rebuilt.height), 4)
                ink = logo.getchannel("A").point(lambda a: 255 if a >= 90 else 0).getbbox()
                self.assertTrue(400 <= ink[2] - ink[0] <= 455)

    def test_copy(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "copy.txt"
            template = "Sugar Cakes | Wayne & Sherry\n\n{}\n\n#chinesefood #cooking #recipe"
            path.write_text(template.format("We made this in a skillet."))
            self.assertTrue(copy_txt(path))
            path.write_text(template.format("I cook alone."))
            with self.assertRaises(ValueError):
                copy_txt(path)
