import datetime
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from PIL import Image, PngImagePlugin

from scripts import fig_provenance as fig


class FigureCliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def cli(self, *args, status=0):
        output = io.StringIO()
        with redirect_stdout(output), patch.object(sys, "argv", ["cli", *map(str, args)]):
            self.assertEqual(fig.main(), status)
        return output.getvalue()

    def image(self, name, **kwargs):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        im = Image.new("RGB", (2, 2))
        im.putdata([(1, 7, 11), (127, 0, 255), (9, 30, 202), (244, 251, 7)])
        im.save(path, **kwargs)
        return path

    def test_stamp_read_roundtrip(self):
        script = Path(fig.__file__).resolve()
        commit = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=script.parent, text=True
        ).strip()
        inputs = [self.root / name for name in ("z.csv", "a.csv")]
        for path in inputs:
            path.touch()
        for suffix in ("png", "jpg"):
            with self.subTest(suffix=suffix):
                path = self.image("plot." + suffix)
                with Image.open(path) as im:
                    pixels = im.tobytes()
                stamped = json.loads(self.cli(
                    "stamp", path, "--script", script, "--input", inputs[0], "--input", inputs[1],
                    "--cwd", self.root, "--notes", "two series", "--conv", "test-id",
                    "--cmd", "python plot.py",
                ))
                record = json.loads(self.cli("read", path, "--json"))
                self.assertEqual(record, stamped)
                timestamp = datetime.datetime.fromisoformat(record.pop("created_at"))
                self.assertIsNotNone(timestamp.utcoffset())
                self.assertEqual(record, {
                    "schema": "figure-provenance/v1", "script": str(script),
                    "inputs": [str(p.resolve()) for p in inputs], "git_commit": commit,
                    "cwd": str(self.root.resolve()), "notes": "two series",
                    "conversation_id": "test-id", "command": "python plot.py",
                })
                with Image.open(path) as im:
                    self.assertEqual(im.tobytes(), pixels)
                    if suffix == "png":
                        xmp = ElementTree.fromstring(im.text[fig.XMP_PNG_KEY])
                        dc = "{http://purl.org/dc/elements/1.1/}"
                        for tag, value in (("title", str(script)), ("creator", "conv:test-id"),
                                           ("subject", "two series"), ("description", "z.csv")):
                            self.assertIn(value, "".join(xmp.find(".//" + dc + tag).itertext()))
                        self.assertEqual(xmp.find(".//{http://ns.adobe.com/xap/1.0/}CreatorTool").text,
                                         f"{script.name} (git:{commit})")
                    else:
                        exif = im.getexif()
                        self.assertEqual(exif[fig.EXIF_SOFTWARE], script.name)
                        # EXIF ImageDescription uses ASCII; XPTitle carries the full path.
                        self.assertTrue(exif[fig.EXIF_IMAGE_DESCRIPTION].endswith(script.name))
                        for tag, value in ((fig.EXIF_XP_TITLE, str(script)),
                                           (fig.EXIF_XP_SUBJECT, "two series"),
                                           (fig.EXIF_XP_AUTHOR, "conv:test-id"),
                                           (fig.EXIF_XP_COMMENT, "inputs: z.csv; a.csv")):
                            self.assertIn(value, exif[tag].decode("utf-16le"))

    def test_command_secret_redaction(self):
        path = self.image("redact.png")
        self.cli("stamp", path, "--cmd", "plot --api-key aaa --token=bbb password=ccc Bearer ddd")
        command = json.loads(self.cli("read", path, "--json"))["command"]
        self.assertEqual(command, "plot --api-key [REDACTED] --token=[REDACTED] password=[REDACTED] Bearer [REDACTED]")

    def test_png_xmp_sanitizes_xml_controls(self):
        path = self.image("controls.png")
        self.cli("stamp", path, "--notes", "x\x01<&\x0by")
        with Image.open(path) as im:
            xml = ElementTree.fromstring(im.text[fig.XMP_PNG_KEY])
            self.assertIn("x<&y", list(xml.itertext()))

    def test_png_text_with_unrepresentable_keyword(self):
        info = PngImagePlugin.PngInfo()
        fig._add_png_text(info, "圖說", "caption")
        fig._add_png_text(info, "Caption", "繁體中文")
        with Image.open(self.image("text.png", pnginfo=info)) as im:
            self.assertEqual(im.text, {"Caption": "繁體中文"})

    def test_oversized_jpeg_segments_leave_image_intact(self):
        path = self.image("size.jpg")
        original = path.read_bytes()
        for option, marker in (("--notes", "E1"), ("--cmd", "FE")):
            with self.subTest(option=option):
                # A script keeps the full JSON out of EXIF ImageDescription.
                with self.assertRaisesRegex(ValueError, "0x" + marker + ".*too large.*65500"):
                    self.cli("stamp", path, "--script", "plot.py", option, "x" * 65501)
                self.assertEqual(path.read_bytes(), original)

    def test_read_fallbacks(self):
        exif = Image.Exif()
        exif[fig.EXIF_XP_TITLE] = "plot.py\0".encode("utf-16le")
        jpeg = self.image("legacy.jpg", exif=exif)
        self.assertEqual(json.loads(self.cli("read", jpeg, "--json")),
                         {"schema": "exif-fallback", "script": "plot.py"})
        info = PngImagePlugin.PngInfo()
        info.add_text("Software", "Matplotlib")
        png = self.image("legacy.png", pnginfo=info)
        self.assertEqual(json.loads(self.cli("read", png, "--json")),
                         {"schema": "generic-metadata", "Software": "Matplotlib"})

    def test_transcript_hints(self):
        path = self.image("hint.png")
        with patch.object(Path, "home", return_value=self.root), patch.dict(os.environ):
            os.environ.pop("ANTIGRAVITY_CONVERSATION_ID", None)
            record = json.loads(self.cli("stamp", path, "--conv", "cid"))
            self.assertNotIn("transcript_hint", self.cli("read", path))
            for host in ("antigravity-acp", "antigravity"):
                brain = self.root / ".gemini" / host / "brain" / "cid"
                brain.mkdir(parents=True)
                hint = brain / ".system_generated" / "logs" / "transcript.jsonl"
                self.assertIn("transcript_hint: " + str(hint), self.cli("read", path))
                self.assertEqual(json.loads(self.cli("read", path, "--json")), record)
                brain.rmdir()
            os.environ["ANTIGRAVITY_CONVERSATION_ID"] = "session"
            self.assertIn("transcript_hint: " + str(hint), self.cli("read", path))

    def test_scan_recursive_skips_unreadable_and_unstamped(self):
        png = self.image("plot.png")
        jpg = self.image("nested/deeper/plot.jpg")
        self.image("nested/plain.jpeg")
        (self.root / "broken.png").write_bytes(b"invalid")
        expected = {str(p): json.loads(self.cli("stamp", p, "--conv", "abc", "--input", "a.csv"))
                    for p in (png, jpg)}
        self.assertEqual(json.loads(self.cli("scan", self.root, "--json")), expected)
        output = self.cli("scan", self.root)
        for path in expected:
            self.assertIn(path, output)
        self.assertEqual(output.count("conv:   abc"), 2)
        self.assertIn("inputs: ['a.csv']", output)
        self.assertNotIn("broken.png", output)
        self.assertNotIn("plain.jpeg", output)

    def test_scan_empty_directory(self):
        self.assertEqual(json.loads(self.cli("scan", self.root, "--json")), {})
        self.assertIn("No provenance metadata", self.cli("scan", self.root, status=1))

    def test_conversation_id_env_detection(self):
        clean_env = {k: v for k, v in os.environ.items() if k not in fig.CONVERSATION_ID_ENV_VARS}
        with patch.dict(os.environ, clean_env, clear=True):
            path = self.image("env-none.png")
            payload = json.loads(self.cli("stamp", path))
            self.assertNotIn("conversation_id", payload)

            for var in ("CONVERSATION_ID", "OPENCODE_SESSION_ID", "CLAUDE_SESSION_ID", "CODEX_THREAD_ID"):
                with self.subTest(var=var):
                    with patch.dict(os.environ, {var: f"id-{var}"}):
                        img = self.image(f"env-{var}.png")
                        stamped = json.loads(self.cli("stamp", img))
                        self.assertEqual(stamped["conversation_id"], f"id-{var}")

            with patch.dict(os.environ, {"CONVERSATION_ID": "generic-id", "ANTIGRAVITY_CONVERSATION_ID": "ag-id"}):
                img = self.image("env-priority.png")
                self.assertEqual(json.loads(self.cli("stamp", img))["conversation_id"], "generic-id")
                self.assertEqual(json.loads(self.cli("stamp", img, "--conv", "explicit-id"))["conversation_id"], "explicit-id")

            with patch.dict(os.environ, {"SESSION_ID": "   ", "OPENCODE_SESSION_ID": "oc-123"}):
                img = self.image("env-blank.png")
                self.assertEqual(json.loads(self.cli("stamp", img))["conversation_id"], "oc-123")
