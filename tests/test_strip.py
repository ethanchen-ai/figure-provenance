import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, PngImagePlugin

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import fig_provenance as fig


class StripOutputTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def stamped_image(self, ext):
        path = self.root / ("source." + ext)
        Image.new("RGB", (3, 2), (20, 40, 60)).save(path)
        fig.stamp_image(str(path), script="plot.py", conv="test-conversation")
        return path

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "fig_provenance.py"), *map(str, args)],
            capture_output=True, text=True,
        )

    def test_rejects_mismatched_or_missing_extension_before_creating_directory(self):
        for source_ext, dest_name in (("png", "copy.jpg"), ("jpg", "copy.png"), ("jpg", "copy")):
            with self.subTest(source_ext=source_ext, dest=dest_name):
                src = self.stamped_image(source_ext)
                original = src.read_bytes()
                dest = self.root / "publish" / dest_name
                result = self.cli("strip", src, "--out", dest)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("extension", result.stderr)
                self.assertFalse(dest.parent.exists())
                self.assertEqual(src.read_bytes(), original)

    def test_jpeg_alias_extension_allowed(self):
        src = self.stamped_image("jpg")
        dest = self.root / "copy.JPEG"
        result = self.cli("strip", src, "--out", dest)
        self.assertEqual(result.returncode, 0, result.stderr)
        with Image.open(dest) as im:
            self.assertEqual(im.format, "JPEG")
        self.assertIsNone(fig.read_provenance(str(dest)))

    def test_in_place_strip_preserves_international_png_text(self):
        path = self.root / "figure.png"
        info = PngImagePlugin.PngInfo()
        info.add_itxt("Caption", "臺灣海峽", lang="zh-TW", tkey="圖說")
        Image.new("RGB", (3, 2)).save(path, pnginfo=info)
        for operation in ("stamp", "strip"):
            result = self.cli(operation, path)
            self.assertEqual(result.returncode, 0, result.stderr)
            with Image.open(path) as im:
                value = im.text["Caption"]
                self.assertEqual((value, value.lang, value.tkey), ("臺灣海峽", "zh-TW", "圖說"))
                self.assertEqual(fig.PROVENANCE_KEY in im.text, operation == "stamp")

    def test_recursive_in_place_strip(self):
        nested = self.root / "nested"
        nested.mkdir()
        stamped = [self.stamped_image(ext) for ext in ("jpg", "png")]
        stamped[0] = stamped[0].rename(nested / "stamped.jpg")
        plain = {}
        for ext in ("jpeg", "png"):
            path = nested / ("plain." + ext)
            Image.new("RGB", (3, 2)).save(path)
            plain[path] = path.read_bytes()
        result = self.cli("strip", self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("from 2 file(s)", result.stdout)
        for path in stamped:
            self.assertIsNone(fig.read_provenance(str(path)))
        for path, original in plain.items():
            self.assertEqual(path.read_bytes(), original)

    def test_same_path_and_hard_link_preserve_source(self):
        for ext in ("png", "jpg"):
            with self.subTest(ext=ext):
                src = self.stamped_image(ext)
                original = src.read_bytes()
                alias = self.root / ("alias." + ext)
                os.link(src, alias)
                for dest in (src, alias):
                    result = self.cli("strip", src, "--out", dest)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(src.read_bytes(), original)
                    self.assertTrue(src.samefile(dest))

    def test_directory_output_keeps_directory_empty(self):
        dest = self.root / "publish"
        dest.mkdir()
        result = self.cli("strip", self.stamped_image("jpg"), "--out", dest)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(dest.iterdir()), [])

    def test_symbolic_link_to_source_is_rejected(self):
        src = self.stamped_image("png")
        alias = self.root / "link.png"
        try:
            alias.symlink_to(src)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Creating file symlinks requires Windows symlink privileges")
            raise
        original = src.read_bytes()
        self.assertNotEqual(self.cli("strip", src, "--out", alias).returncode, 0)
        self.assertEqual(src.read_bytes(), original)
        self.assertTrue(alias.is_symlink())

    def test_failed_jpeg_publish_preserves_existing_output(self):
        src = self.stamped_image("jpg")
        dest = self.root / "public.jpg"
        Image.new("RGB", (2, 2)).save(dest)
        previous = dest.read_bytes()
        original = src.read_bytes()
        with patch.object(os, "replace", side_effect=OSError("publish failed")):
            with self.assertRaises(OSError):
                fig.strip_provenance(str(src), str(dest))
        self.assertEqual(dest.read_bytes(), previous)
        self.assertEqual(src.read_bytes(), original)
        self.assertEqual(set(self.root.iterdir()), {src, dest})

    def test_public_copy_and_read_modes(self):
        for ext in ("png", "jpg"):
            with self.subTest(ext=ext):
                src = self.stamped_image(ext)
                original = src.read_bytes()
                dest = self.root / "publish" / src.name
                stripped = self.cli("strip", src, "-o", dest)
                self.assertEqual(stripped.returncode, 0, stripped.stderr)
                self.assertEqual(src.read_bytes(), original)
                with Image.open(src) as before, Image.open(dest) as after:
                    self.assertEqual(before.size, after.size)
                    self.assertEqual(before.convert("RGBA").tobytes(), after.convert("RGBA").tobytes())
                human = self.cli("read", dest)
                self.assertEqual(human.returncode, 1)
                self.assertIn("No provenance metadata", human.stdout)
                machine = self.cli("read", dest, "--json")
                self.assertEqual(machine.returncode, 0)
                self.assertIsNone(json.loads(machine.stdout))
                copy = self.root / ("another." + ext)
                fig.strip_provenance(str(dest), str(copy))
                self.assertEqual(copy.read_bytes(), dest.read_bytes())


if __name__ == "__main__":
    unittest.main()
