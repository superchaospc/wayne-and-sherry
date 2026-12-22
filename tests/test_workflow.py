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
            self.assertEqual(row["music"], "~/Music/Wayne Cooking/Sunday Kitchen.mp3")
            self.assertEqual(row["dynamic_watermark_tool"], "Watermark Remover")
            expected = ("Wayne challenged me to" if voice == "sherry"
                        else "Sherry challenged me to")
            self.assertEqual(row["opening_prefix"], expected)
            self.assertEqual(row["opening_subject"], "Wayne" if voice == "sherry" else "Sherry")
            self.assertIn(f"Speak as {voice.title()}", row["opening_brief"])
            self.assertIn(expected, row["opening_brief"])
            self.assertIn("Wayne challenged Sherry to" if voice == "sherry" else "Sherry challenged Wayne to",
                          row["description_brief"])
            self.assertEqual(row["ending"], ["Done and dusted.", "Out of this world!"])

    def test_shot_review_applies_to_both_narrators(self):
        for options in ([], ["--voice", "wayne"], ["--voice", "sherry", "--mirror"]):
            review = episode(options)["shot_review"]
            self.assertIn("entire shots showing faces", review)
            self.assertIn("all advertising shots", review)
            self.assertIn("rough cut and final MP4", review)

    def test_serving_shot_opens_every_cut(self):
        for options in ([], ["--voice", "wayne"], ["--voice", "sherry", "--mirror"],
                        ["--hands", "male"], ["--hands", "female"], ["--hands", "unclear"]):
            with self.subTest(options=options):
                brief = episode(options)["opening_brief"]
                self.assertTrue(brief.startswith("Open on the finished dish being brought to the table"))
                self.assertIn("frame zero, before any detail shots", brief)
                self.assertIn("If no serving shot exists", brief)
                self.assertIn("moving shot of the whole finished dish", brief)
                self.assertIn("Check the first shot in the final video", brief)

    def test_short_opening_for_either_narrator(self):
        for voice in ("sherry", "wayne"):
            brief = episode(["--voice", voice])["opening_brief"]
            self.assertIn("one short remark", brief)
            self.assertIn("straight to the first cooking step", brief)

    def test_revision_instructions_survive_voice_selection(self):
        for args in ([], ["--hands", "male"], ["--voice", "sherry", "--mirror"]):
            row = episode(args)
            self.assertEqual(row["hard_subtitle_provider"], "HitPaw")
            brief = row["revision_brief"]
            self.assertIn("latest delivery for this episode", brief)
            self.assertIn("SHA-256 manifest on every delivery drive before removing", brief)
            self.assertIn("Preserve sources, project files", brief)
            self.assertIn("versions requested side by side", brief)

    def test_humor_follows_the_actual_narrator(self):
        self.assertIsNone(episode([])["humor_brief"])
        for voice, hands, style in [("sherry", "female", "with a smile"),
                                    ("wayne", "male", "deadpan")]:
            direction = episode(["--voice", voice])["humor_brief"]
            self.assertIn("double entendre", direction)
            self.assertIn("real cooking action", direction)
            self.assertIn(style, direction)
            self.assertEqual(episode(["--hands", hands])["humor_brief"], direction)
            other = "male" if hands == "female" else "female"
            self.assertEqual(episode(["--voice", voice, "--hands", other])["humor_brief"], direction)
        self.assertIn("only in the opening", episode(["--hands", "unclear"])["humor_brief"])

    def test_voice_review(self):
        pending = episode(["--mirror"])
        self.assertIsNone(pending["voice"])
        self.assertIsNone(pending["opening_prefix"])
        self.assertIsNone(pending["description_brief"])
        self.assertEqual(pending["voice_source"], "review_required")
        self.assertEqual(episode(["--hands", "male"])["voice_source"], "hands")
        self.assertEqual(episode(["--hands", "unclear"])["voice_source"], "fallback")
        self.assertEqual(episode(["--voice", "wayne", "--hands", "female"])["voice_source"], "explicit")
        with TemporaryDirectory() as temp:
            order = Path(temp) / "episode.json"
            for invalid in (pending, dict(episode(["--hands", "male"]), opening_prefix="Wayne challenged me to")):
                order.write_text(json.dumps(invalid))
                with self.assertRaises(ValueError):
                    dialogue_voice(order)

    def test_partner_matches_work_order(self):
        with self.assertRaises(ValueError):
            dialogue_voice()
        self.assertEqual(dialogue_voice(voice="wayne"), "wayne")
        with TemporaryDirectory() as temp:
            order = Path(temp) / "episode.json"
            intros = {"sherry": "WAYNE CHALLENGED ME", "wayne": "SHERRY CHALLENGED ME"}
            for voice in intros:
                order.write_text(json.dumps(episode(["--voice", voice])))
                narrator = dialogue_voice(order)
                self.assertEqual(narrator, voice)
                for speaker, intro in intros.items():
                    lines = [intro, "TO MAKE NOODLES",
                             "DONE AND DUSTED", "OUT OF THIS WORLD"]
                    cues = [(i, i + 1, line) for i, line in enumerate(lines)]
                    if speaker == voice:
                        self.assertEqual(check_dialogue(cues, narrator)["voice"], voice)
                    else:
                        with self.assertRaises(ValueError):
                            check_dialogue(cues, narrator)
            order.write_text("{}")
            with self.assertRaises(ValueError):
                dialogue_voice(order)

    def test_reject_today_for_both_narrators(self):
        for voice, partner in (("sherry", "Wayne"), ("wayne", "Sherry")):
            with self.subTest(voice=voice), TemporaryDirectory() as temp:
                row = episode(["--voice", voice])
                self.assertNotIn("today", row["opening_brief"].lower())
                row["opening_prefix"] = f"Today, {partner} challenged me to"
                order = Path(temp) / "episode.json"
                order.write_text(json.dumps(row))
                with self.assertRaises(ValueError):
                    dialogue_voice(order)
                self.assertEqual(dialogue_voice(order, legacy=True), voice)
                for lead in ("TODAY,", "TODAY"):
                    lines = [lead, f"{partner} challenged me to make bao",
                             "DONE AND DUSTED", "OUT OF THIS WORLD"]
                    with self.assertRaises(ValueError):
                        check_dialogue([(i, i + 1, text) for i, text in enumerate(lines)], voice)

    def test_fixed_dialogue(self):
        ending = ["DONE AND DUSTED", "OUT OF THIS WORLD"]
        def check(lines):
            return check_dialogue([(i, i + 1, line) for i, line in enumerate(lines)], "sherry")

        for intro in [["WAYNE CHALLENGED ME TO MAKE TOFU"],
                      ["WAYNE", "CHALLENGED ME", "TO MAKE NOODLES"],
                      ["WAYNE\nCHALLENGED ME TO MAKE BAO"]]:
            self.assertEqual(check(intro + ending)["ending"], ending)
        for intro in ["WAYNE ASKED ME TO MAKE BAO", "SHERRY CHALLENGED ME TO MAKE BAO",
                      "WAYNE CHALLENGED ME TO MAKE BAO. WAYNE LOVES THESE",
                      "WAYNE CHALLENGED ME TO", "HEY, WAYNE ASKED ME", "WAYNE AND I ARE MAKING TOFU",
                      "WAYNE AND I ARE MAKING BAO", "WAYNETTE ASKED ME"]:
            with self.assertRaises(ValueError):
                check([intro] + ending)
        for tail in [ending[::-1], ending[:1], [" ".join(ending)], ending + ["ENJOY"],
                     ["DONE AND DUSTED", "OUT OF THIS WORLD ENJOY"]]:
            with self.assertRaises(ValueError):
                check(["WAYNE CHALLENGED ME TO MAKE TOFU"] + tail)

    def test_music_overrides(self):
        self.assertIsNone(episode(["--no-music"])["music"])
        self.assertEqual(episode(["--music", "custom.wav"])["music"], "custom.wav")
        self.assertTrue(episode([])["music"].endswith("Sunday Kitchen.mp3"))

    def test_music_length(self):
        from array import array
        from unittest.mock import patch
        import prepare_music as music
        # Use a small synthetic stereo track so tests require no private audio.
        with patch.object(music, "RATE", 360), patch.object(music, "CROSSFADE", 20):
            source = array("f", [0.25, -0.25]) * (69 * music.RATE)
            at = round(music.FINAL_BAR * music.BAR * music.RATE)
            source[2 * at] = 1.0  # unique last chord
            for seconds in (0.01, 15.5, 62.2, 64, 68.45, 80, 178, 180, 241):
                bed = music.arrange(source, music.samples(seconds))
                self.assertEqual(len(bed), 2 * round(seconds * music.RATE))
                self.assertEqual(list(bed[-2:]), [0, 0])
                self.assertEqual(list(bed[:2]), [0.25, -0.25])
                if seconds == 68.45:
                    self.assertEqual(bed.index(1.0), 2 * round(30 * music.BAR * music.RATE))
                if seconds >= 68.45:
                    self.assertLessEqual(bed.count(1.0), 1)
        for seconds in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                music.samples(seconds)

    def test_wrong_master_is_rejected(self):
        from unittest.mock import patch
        import prepare_music as music
        with TemporaryDirectory() as folder:
            path = Path(folder) / "Sunday Kitchen.mp3"
            dest = Path(folder) / "music.wav"
            with patch.object(music, "MASTER", str(path)):
                with self.assertRaises(SystemExit):
                    music.prepare(15, dest)
                path.write_bytes(b"wrong track")
                with self.assertRaises(SystemExit):
                    music.prepare(15, dest)
                self.assertFalse(dest.exists())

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

    def test_cover_branding(self):
        from covers import poster
        from PIL import ImageDraw
        from unittest.mock import patch
        for voice, height in (("wayne", 1920), ("sherry", 1440)):
            row = episode(["--voice", voice])
            self.assertEqual(row["cover_subtitle"], "CHINESE COOKING CHALLENGE")
            with patch.object(ImageDraw.ImageDraw, "text") as text:
                cover = poster(Image.new("RGB", (1080, 1920)), height, .5)
            self.assertEqual(cover.size, (720, height * 2 // 3))
            parts = [call.args[1] for call in text.call_args_list]
            self.assertEqual(parts[:2], ["WAYNE &", "SHERRY"])
            self.assertEqual("".join(parts[2:]), row["cover_subtitle"])

    def test_signature(self):
        import subprocess
        root = Path(__file__).resolve().parents[1]
        row = episode([])
        self.assertEqual(row["brand"], "Wayne & Sherry")
        self.assertEqual(row["watermark_text"], "Wayne & Sherry Chinese Cooking Challenge")
        self.assertEqual(row["watermark_font_px"], 31)
        with TemporaryDirectory() as folder:
            output = Path(folder) / "signature.png"
            subprocess.run([sys.executable, str(root/"scripts/make_watermark.py"),
                            "--output", str(output)], check=True)
            with Image.open(root/"assets/wayne-and-sherry.png") as logo, Image.open(output) as rebuilt:
                self.assertEqual(logo.mode, "RGBA")
                self.assertLess(logo.width, 1080 * 0.5)
                self.assertEqual(logo.getchannel("A").getextrema(), (0, 128))
                self.assertLess(abs(logo.width - rebuilt.width), 4)
                self.assertLess(abs(logo.height - rebuilt.height), 4)
                ink = logo.getchannel("A").point(lambda a: 255 if a >= 90 else 0).getbbox()
                self.assertTrue(0.42 <= (ink[2] - ink[0]) / 1080 <= 0.44)
                self.assertAlmostEqual((ink[0] + ink[2]) / 2, logo.width / 2, delta=2)

    def test_signature_matches_cover_for_both_narrators(self):
        for voice in ("wayne", "sherry"):
            row = episode(["--voice", voice])
            expected = row["brand"] + " " + row["cover_subtitle"].title()
            self.assertEqual(row["watermark_text"], expected)

    def test_copy(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "copy.txt"
            template = "Sugar Cakes | Wayne & Sherry\n\n{}\n\n#chinesefood #cooking #recipe"
            for text in ["Wayne challenged Sherry to make flaky sugar cakes. Look at those layers!",
                         "Wayne’s challenge for Sherry? Make sugar cakes in a skillet.",
                         "Today, Wayne challenged\nSherry to make sugar cakes."]:
                path.write_text(template.format(text))
                self.assertTrue(copy_txt(path))
            for text in ["We made this in a skillet.", "Sherry challenged Wayne to make sugar cakes.",
                         "Wayne challenged Sherry to ...", "Wayne challenged Sherry to cook alone."]:
                path.write_text(template.format(text))
                with self.assertRaises(ValueError):
                    copy_txt(path, voice="sherry")

    def test_challenge_follows_narrator(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "copy.txt"
            for voice, opposite, text in [
                ("wayne", "sherry", "Sherry challenged Wayne to make bao."),
                ("wayne", "sherry", "Sherry’s challenge for Wayne? Make bao."),
                ("sherry", "wayne", "Wayne challenged Sherry to make bao."),
            ]:
                path.write_text(f"Bao | Wayne & Sherry\n\n{text}\n\n#chinesefood #cooking #recipe")
                self.assertTrue(copy_txt(path, voice=voice))
                with self.assertRaises(ValueError):
                    copy_txt(path, voice=opposite)
        with self.assertRaises(ValueError):
            check_dialogue([(0, 1, "I CHALLENGED SHERRY TO MAKE BAO"),
                            (1, 2, "DONE AND DUSTED"), (2, 3, "OUT OF THIS WORLD")], "wayne")

    def test_preserve_original_copy(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "copy.txt"
            path.write_text("Bao | Wayne & Sherry\n\nWe steamed these.\n\n#chinesefood #cooking #recipe")
            self.assertTrue(copy_txt(path, legacy=True))
            path.write_text("Bao | Wayne & Sherry\n\nWe steamed these.\n\n#recipe")
            with self.assertRaises(ValueError):
                copy_txt(path, legacy=True)
