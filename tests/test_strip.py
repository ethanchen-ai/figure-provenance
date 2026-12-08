import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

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
