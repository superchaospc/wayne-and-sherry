import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from episode import episode
from regions import convert
from verify_delivery import copy_txt


class Workflow(unittest.TestCase):
    def test_options_are_independent(self):
        for options, voice, mirror in [([], "sherry", False), (["--mirror"], "sherry", True),
                (["--voice","wayne"], "wayne", False), (["--voice","wayne","--mirror"], "wayne", True)]:
            row = episode(options)
            self.assertEqual((row["voice"],row["mirror"]), (voice,mirror))
            self.assertEqual(row["clean_plate_filter"], "hflip" if mirror else "null")
            self.assertEqual(row["dynamic_watermark_tool"], "Watermark Remover")
            self.assertEqual(row["ending"], ["Done and dusted.", "Out of this world!"])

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

    def test_copy(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "copy.txt"
            template = "Sugar Cakes | Wayne & Sherry\n\n{}\n\n#chinesefood #cooking #recipe"
            path.write_text(template.format("We made this in a skillet."))
            self.assertTrue(copy_txt(path))
            path.write_text(template.format("I cook alone."))
            with self.assertRaises(ValueError):
                copy_txt(path)
