#!/usr/bin/env python3
"""
fig_provenance.py — Embed, read, scan, and strip scientific figure provenance metadata in PNG and JPG files.

Key properties:
  - PNG: lossless iTXt chunks (machine-readable JSON + Windows-visible Adobe XMP).
  - JPG/JPEG: lossless marker-level APP1 (EXIF) + COM injection (zero re-compression, ~1-2 KB overhead)
    with Windows-visible XPTitle/XPSubject/XPAuthor/XPComment/Software tags.
  - Atomic writes via temporary file + os.replace() to prevent corrupting original figures.
  - Built-in `strip` command to scrub all provenance metadata before external publication/sharing.
  - Automatic secret redaction in --cmd and strict segment-size / XML control-char validation.

Usage:
  python fig_provenance.py stamp <image_path> --script <script_path> [--input <file> ...] [--conv <id>] [--cmd <cmd>] [--notes <text>]
  python fig_provenance.py read <image_path> [--json]
  python fig_provenance.py scan <directory> [--json]
  python fig_provenance.py strip <image_or_directory> [--out <output_image>]
"""

import argparse
import datetime
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple
from xml.sax.saxutils import escape as xml_escape

from PIL import Image, PngImagePlugin

PROVENANCE_KEY = "figure_provenance"
XMP_PNG_KEY = "XML:com.adobe.xmp"
EXIF_IMAGE_DESCRIPTION = 0x010E
EXIF_SOFTWARE = 0x0131
EXIF_XP_TITLE = 0x9C9B
EXIF_XP_COMMENT = 0x9C9C
EXIF_XP_AUTHOR = 0x9C9D
EXIF_XP_SUBJECT = 0x9C9F
MAGIC_PREFIX = "FIG_PROVENANCE:"
MAX_JPEG_SEGMENT_BODY = 65500  # JPEG 2-byte length field max is 65535 (includes 2 length bytes)

# Patterns for redacting accidental secrets in --cmd
_SECRET_PATTERNS = [
    re.compile(r"(?i)(--?(?:api[-_]?key|token|secret|password|passwd|auth)\s*[=\s]\s*)([^\s\"']+)"),
    re.compile(r"(?i)((?:api[-_]?key|token|secret|password|passwd)\s*=\s*)([^\s\"';&]+)"),
    re.compile(r"(?i)(Bearer\s+)([A-Za-z0-9\-._~+/]+=*)"),
]


def _sanitize_xml_text(text: str) -> str:
    # Remove XML 1.0 illegal control characters before escaping
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return xml_escape(cleaned, {'"': "&quot;", "'": "&apos;"})


def _redact_secrets(text: Optional[str]) -> Optional[str]:
    if not text:
        return text
    out = text
    for pat in _SECRET_PATTERNS:
        out = pat.sub(r"\1[REDACTED]", out)
    return out


def get_git_commit(cwd: Optional[str] = None) -> Optional[str]:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=cwd or os.getcwd(),
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        ).strip()
        return out or None
    except Exception:
        return None


CONVERSATION_ID_ENV_VARS = (
    "CONVERSATION_ID",
    "SESSION_ID",
    "AGENT_SESSION_ID",
    "ANTIGRAVITY_CONVERSATION_ID",
    "OPENCODE_SESSION_ID",
    "CLAUDE_SESSION_ID",
    "CODEX_THREAD_ID",
    "CODEX_SESSION_ID",
    "GEMINI_SESSION_ID",
    "CURSOR_SESSION_ID",
)


def detect_conversation_id(conv: Optional[str] = None) -> Optional[str]:
    """Return an explicit conversation ID or the first non-empty known env var."""
    if conv and conv.strip():
        return conv.strip()
    for var in CONVERSATION_ID_ENV_VARS:
        val = os.environ.get(var, "").strip()
        if val:
            return val
    return None


def build_payload(
    script: Optional[str] = None,
    inputs: Optional[List[str]] = None,
    conv: Optional[str] = None,
    cmd: Optional[str] = None,
    notes: Optional[str] = None,
    cwd: Optional[str] = None,
) -> Dict[str, Any]:
    resolved_cwd = str(Path(cwd).resolve()) if cwd else os.getcwd()
    resolved_script = str(Path(script).resolve()) if script else None
    resolved_inputs = [str(Path(p).resolve()) if Path(p).exists() else p for p in (inputs or [])]
    conv_id = detect_conversation_id(conv)
    git_commit = get_git_commit(
        str(Path(resolved_script).parent) if resolved_script and Path(resolved_script).exists() else resolved_cwd
    )

    payload: Dict[str, Any] = {
        "schema": "figure-provenance/v1",
        "created_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "cwd": resolved_cwd,
    }
    if resolved_script:
        payload["script"] = resolved_script
    if resolved_inputs:
        payload["inputs"] = resolved_inputs
    if conv_id:
        payload["conversation_id"] = conv_id
    if git_commit:
        payload["git_commit"] = git_commit
    if cmd:
        payload["command"] = _redact_secrets(cmd)
    if notes:
        payload["notes"] = notes
    return payload


def _utf16le_bytes(text: str) -> bytes:
    return text.encode("utf-16le") + b"\x00\x00"


def _build_xmp_packet(payload: Dict[str, Any]) -> str:
    script = payload.get("script", "")
    script_name = Path(script).name if script else "figure-provenance"
    conv_id = payload.get("conversation_id", "")
    inputs = payload.get("inputs", [])
    notes = payload.get("notes", "")
    git_commit = payload.get("git_commit", "")

    title = script or notes or "figure-provenance"
    creator = f"conv:{conv_id}" if conv_id else "figure-provenance"
    tool = f"{script_name} (git:{git_commit})" if git_commit else script_name

    desc_parts = []
    if script:
        desc_parts.append(f"script: {script}")
    if inputs:
        desc_parts.append("inputs: " + "; ".join(inputs))
    if conv_id:
        desc_parts.append(f"conv: {conv_id}")
    if notes:
        desc_parts.append(f"notes: {notes}")
    description = " | ".join(desc_parts)

    tags = []
    if script:
        tags.append(script_name)
    for inp in inputs[:6]:
        tags.append(Path(inp).name)
    if notes:
        tags.append(notes)
    tags.append("figure-provenance")
    tags_xml = "".join(f"<rdf:li>{_sanitize_xml_text(t)}</rdf:li>" for t in tags if t)

    return (
        '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:xmp="http://ns.adobe.com/xap/1.0/">'
        f'<dc:title><rdf:Alt><rdf:li xml:lang="x-default">{_sanitize_xml_text(title)}</rdf:li></rdf:Alt></dc:title>'
        f'<dc:description><rdf:Alt><rdf:li xml:lang="x-default">{_sanitize_xml_text(description)}</rdf:li></rdf:Alt></dc:description>'
        f'<dc:creator><rdf:Seq><rdf:li>{_sanitize_xml_text(creator)}</rdf:li></rdf:Seq></dc:creator>'
        f'<dc:subject><rdf:Bag>{tags_xml}</rdf:Bag></dc:subject>'
        f'<xmp:CreatorTool>{_sanitize_xml_text(tool)}</xmp:CreatorTool>'
        '</rdf:Description>'
        '</rdf:RDF>'
        '</x:xmpmeta>'
        '<?xpacket end="w"?>'
    )


def _build_exif_bytes(base_exif: Image.Exif, payload: Dict[str, Any], json_str: str) -> bytes:
    script = payload.get("script", "")
    conv_id = payload.get("conversation_id", "")
    notes = payload.get("notes", "")
    inputs = payload.get("inputs", [])

    summary_comment = " | ".join(
        p for p in [
            f"script: {script}" if script else "",
            f"inputs: {'; '.join(Path(x).name for x in inputs)}" if inputs else "",
            f"conv: {conv_id}" if conv_id else "",
            f"notes: {notes}" if notes else "",
        ] if p
    )
    base_exif[EXIF_IMAGE_DESCRIPTION] = script or (MAGIC_PREFIX + json_str)
    base_exif[EXIF_SOFTWARE] = Path(script).name if script else "figure-provenance/v1"
    base_exif[EXIF_XP_TITLE] = _utf16le_bytes(script or "figure-provenance")
    base_exif[EXIF_XP_SUBJECT] = _utf16le_bytes(notes or (Path(script).name if script else "figure-provenance"))
    base_exif[EXIF_XP_AUTHOR] = _utf16le_bytes(f"conv:{conv_id}" if conv_id else "figure-provenance")
    base_exif[EXIF_XP_COMMENT] = _utf16le_bytes(summary_comment or json_str)
    return base_exif.tobytes()


def _parse_jpeg_segments(data: bytes) -> Tuple[List[Tuple[int, bytes]], bytes]:
    """Split a JPEG byte stream into header marker segments and the entropy-coded SOS..EOI tail."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError("Not a valid JPEG file (missing SOI marker).")

    pos = 2
    n = len(data)
    segments: List[Tuple[int, bytes]] = []

    while pos < n:
        if data[pos] != 0xFF:
            raise ValueError(f"Malformed JPEG marker at offset {pos}.")
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = data[pos]
        pos += 1

        # Start of Scan (0xDA) or EOI (0xD9): keep remainder intact verbatim
        if marker in (0xDA, 0xD9):
            return segments, b"\xff" + bytes([marker]) + data[pos:]

        # Standalone markers without length field (RST0..RST7, TEM)
        if marker == 0x01 or (0xD0 <= marker <= 0xD7):
            segments.append((marker, b""))
            continue

        if pos + 2 > n:
            raise ValueError(f"Truncated JPEG segment length at offset {pos}.")
        seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
        if seg_len < 2 or pos + seg_len > n:
            raise ValueError(f"Invalid JPEG segment length {seg_len} at offset {pos}.")
        body = data[pos + 2 : pos + seg_len]
        segments.append((marker, body))
        pos += seg_len

    return segments, b""


def _pack_jpeg_segment(marker: int, body: bytes) -> bytes:
    if len(body) > MAX_JPEG_SEGMENT_BODY:
        raise ValueError(f"JPEG segment 0x{marker:02X} payload too large ({len(body)} bytes > {MAX_JPEG_SEGMENT_BODY}).")
    return b"\xff" + bytes([marker]) + struct.pack(">H", len(body) + 2) + body


def _inject_jpeg_lossless(source: Path, dest: Path, exif_bytes: Optional[bytes], com_bytes: Optional[bytes]) -> None:
    """Losslessly inject or replace EXIF APP1 and FIG_PROVENANCE COM segments without re-encoding pixels."""
    raw = source.read_bytes()
    segments, tail = _parse_jpeg_segments(raw)

    # Filter out old Exif APP1 (when replacing/stripping) and old FIG_PROVENANCE COM segments
    kept_prefix: List[Tuple[int, bytes]] = []
    kept_rest: List[Tuple[int, bytes]] = []
    for marker, body in segments:
        if marker == 0xE0 and not kept_rest:
            # Keep JFIF APP0 right after SOI for maximum viewer compatibility
            kept_prefix.append((marker, body))
            continue
        if marker == 0xE1 and body.startswith(b"Exif\x00\x00"):
            continue
        if marker == 0xFE and body.startswith(MAGIC_PREFIX.encode("utf-8")):
            continue
        kept_rest.append((marker, body))

    out_parts = [b"\xff\xd8"]
    for marker, body in kept_prefix:
        out_parts.append(_pack_jpeg_segment(marker, body))
    if exif_bytes:
        # Pillow's exif.tobytes() already starts with b"Exif\x00\x00"
        app1_body = exif_bytes if exif_bytes.startswith(b"Exif\x00\x00") else (b"Exif\x00\x00" + exif_bytes)
        out_parts.append(_pack_jpeg_segment(0xE1, app1_body))
    if com_bytes:
        out_parts.append(_pack_jpeg_segment(0xFE, com_bytes))
    for marker, body in kept_rest:
        if marker == 0x01 or (0xD0 <= marker <= 0xD7):
            out_parts.append(b"\xff" + bytes([marker]))
        else:
            out_parts.append(_pack_jpeg_segment(marker, body))
    out_parts.append(tail)

    _atomic_write_bytes(dest, b"".join(out_parts))


def _atomic_write_bytes(target_path: Path, data: bytes) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=".figprov_", suffix=target_path.suffix, dir=str(target_path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, target_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


@contextmanager
def _staged_output(target_path: Path) -> Iterator[str]:
    fd, tmp_name = tempfile.mkstemp(prefix=".figprov_", suffix=target_path.suffix, dir=str(target_path.parent))
    os.close(fd)
    try:
        yield tmp_name
        os.replace(tmp_name, target_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _atomic_save_pil(img: Image.Image, target_path: Path, **save_kwargs: Any) -> None:
    with _staged_output(target_path) as tmp_name:
        img.save(tmp_name, **save_kwargs)


def _atomic_copy(source: Path, dest: Path) -> None:
    with _staged_output(dest) as tmp_name:
        shutil.copy2(source, tmp_name)


def _add_png_text(pnginfo: PngImagePlugin.PngInfo, key: str, value: str) -> None:
    try:
        key.encode("latin-1")
    except UnicodeEncodeError:
        return  # Both tEXt and iTXt require Latin-1 keywords.
    if isinstance(value, PngImagePlugin.iTXt):
        pnginfo.add_itxt(key, value, lang=value.lang or "", tkey=value.tkey or "")
        return
    try:
        value.encode("latin-1")
    except UnicodeEncodeError:
        pnginfo.add_itxt(key, value)
    else:
        pnginfo.add_text(key, value)


def _save_png_with_metadata(img: Image.Image, target_path: Path, payload: Dict[str, Any], orig_info: Dict[str, Any]) -> None:
    json_str = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    pnginfo = PngImagePlugin.PngInfo()
    for k, v in orig_info.items():
        if isinstance(k, str) and isinstance(v, str) and k not in (PROVENANCE_KEY, XMP_PNG_KEY, "source_script", "conversation_id"):
            _add_png_text(pnginfo, k, v)
    pnginfo.add_itxt(PROVENANCE_KEY, json_str)
    pnginfo.add_itxt(XMP_PNG_KEY, _build_xmp_packet(payload))
    if payload.get("script"):
        pnginfo.add_itxt("source_script", payload["script"])
    if payload.get("conversation_id"):
        pnginfo.add_itxt("conversation_id", payload["conversation_id"])
    _atomic_save_pil(img, target_path, format="PNG", pnginfo=pnginfo)


def stamp_image(
    image_path: str,
    script: Optional[str] = None,
    inputs: Optional[List[str]] = None,
    conv: Optional[str] = None,
    cmd: Optional[str] = None,
    notes: Optional[str] = None,
    cwd: Optional[str] = None,
) -> Dict[str, Any]:
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")

    ext = path.suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg"):
        raise ValueError(f"Unsupported image extension: {ext} (supported: .png, .jpg, .jpeg)")

    payload = build_payload(script=script, inputs=inputs, conv=conv, cmd=cmd, notes=notes, cwd=cwd)
    json_str = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    com_bytes = (MAGIC_PREFIX + json_str).encode("utf-8")

    with Image.open(path) as im:
        im.load()
        orig_info = dict(im.info)
        base_exif = im.getexif()

    if ext == ".png":
        _save_png_with_metadata(im, path, payload, orig_info)
    else:
        exif_bytes = _build_exif_bytes(base_exif, payload, json_str)
        # Lossless marker-level injection (zero re-compression)
        _inject_jpeg_lossless(path, path, exif_bytes, com_bytes)

    return payload


def strip_provenance(target: str, out_path: Optional[str] = None) -> List[str]:
    """Remove all figure-provenance metadata (and Windows XMP/EXIF provenance tags) before external sharing."""
    p = Path(target)
    if not p.exists():
        raise FileNotFoundError(f"Path not found: {p}")
    output = Path(out_path) if out_path is not None else None
    if output is not None:
        if not p.is_file() or p.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            raise ValueError("--out requires a single PNG or JPEG source file.")
        if output.is_dir():
            raise ValueError("--out must name an output file, not a directory.")
        if output.exists() and p.samefile(output):
            raise ValueError("--out must be a different file from the source.")
        allowed = (".png",) if p.suffix.lower() == ".png" else (".jpg", ".jpeg")
        if output.suffix.lower() not in allowed:
            raise ValueError("--out extension must match the source image format.")
        output.parent.mkdir(parents=True, exist_ok=True)

    files = [p] if p.is_file() else [
        f for ext in ("*.png", "*.jpg", "*.jpeg") for f in sorted(p.rglob(ext))
    ]
    stripped: List[str] = []

    for f in files:
        dest = output if output is not None else f
        ext = f.suffix.lower()
        if ext == ".png":
            with Image.open(f) as im:
                im.load()
                pnginfo = PngImagePlugin.PngInfo()
                removed = False
                for k, v in im.info.items():
                    if k in (PROVENANCE_KEY, XMP_PNG_KEY, "source_script", "conversation_id"):
                        removed = True
                        continue
                    if isinstance(k, str) and isinstance(v, str):
                        _add_png_text(pnginfo, k, v)
                if removed:
                    _atomic_save_pil(im, dest, format="PNG", pnginfo=pnginfo)
                    stripped.append(str(dest))
                elif output is not None:
                    _atomic_copy(f, dest)
                    stripped.append(str(dest))
        elif ext in (".jpg", ".jpeg"):
            with Image.open(f) as im:
                exif = im.getexif()
                had_prov = (
                    ("comment" in im.info and MAGIC_PREFIX.encode("utf-8") in (im.info["comment"] if isinstance(im.info["comment"], bytes) else str(im.info["comment"]).encode("utf-8")))
                    or any(tag in exif for tag in (EXIF_IMAGE_DESCRIPTION, EXIF_XP_TITLE, EXIF_XP_COMMENT, EXIF_XP_AUTHOR, EXIF_XP_SUBJECT))
                )
                if not had_prov:
                    if output is not None:
                        _atomic_copy(f, dest)
                        stripped.append(str(dest))
                    continue
                for tag in (EXIF_IMAGE_DESCRIPTION, EXIF_SOFTWARE, EXIF_XP_TITLE, EXIF_XP_COMMENT, EXIF_XP_AUTHOR, EXIF_XP_SUBJECT):
                    exif.pop(tag, None)
                remaining_exif = exif.tobytes() if len(exif) > 0 else None
            _inject_jpeg_lossless(f, dest, remaining_exif, None)
            stripped.append(str(dest))

    return stripped


def _parse_magic_json(raw: Any) -> Optional[Dict[str, Any]]:
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="ignore")
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if text.startswith(MAGIC_PREFIX):
        text = text[len(MAGIC_PREFIX):]
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
    except Exception:
        return None
    return None


def read_provenance(image_path: str) -> Optional[Dict[str, Any]]:
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")

    with Image.open(path) as im:
        # 1. PNG iTXt/tEXt
        if PROVENANCE_KEY in im.info:
            parsed = _parse_magic_json(im.info[PROVENANCE_KEY])
            if parsed:
                return parsed

        # 2. JPEG COM segment
        if "comment" in im.info:
            parsed = _parse_magic_json(im.info["comment"])
            if parsed:
                return parsed

        # 3. EXIF ImageDescription / XP* tags
        exif = im.getexif()
        if exif:
            if EXIF_IMAGE_DESCRIPTION in exif:
                parsed = _parse_magic_json(exif[EXIF_IMAGE_DESCRIPTION])
                if parsed:
                    return parsed
            xp_fallback = {}
            for label, tag in (
                ("script", EXIF_XP_TITLE),
                ("notes", EXIF_XP_SUBJECT),
                ("author", EXIF_XP_AUTHOR),
                ("comment", EXIF_XP_COMMENT),
            ):
                if tag in exif and isinstance(exif[tag], bytes):
                    val = exif[tag].decode("utf-16le", errors="ignore").rstrip("\x00").strip()
                    if val:
                        xp_fallback[label] = val
            if xp_fallback:
                return {"schema": "exif-fallback", **xp_fallback}

        # 4. Fallback: Matplotlib / generic PNG metadata keys
        fallback_keys = ("source_script", "Script", "script_path", "Author", "Source", "Software", "Description")
        fallback = {k: im.info[k] for k in fallback_keys if k in im.info}
        if fallback:
            return {"schema": "generic-metadata", **fallback}

    return None


def _transcript_hint(cid: Any) -> Optional[Path]:
    # The embedded ID must name a single local directory.
    if not isinstance(cid, str) or not cid or cid in (".", "..") or re.search(r"[/\\:\x00-\x1f]", cid):
        return None
    base = Path.home() / ".gemini"
    for host in ("antigravity", "antigravity-acp"):
        brain = base / host / "brain" / cid
        if brain.is_dir():
            break
    else:
        if not os.environ.get("ANTIGRAVITY_CONVERSATION_ID"):
            return None
        brain = base / "antigravity" / "brain" / cid
    return brain / ".system_generated" / "logs" / "transcript.jsonl"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Embed, read, scan, or strip scientific figure provenance metadata.")
    sub = parser.add_subparsers(dest="action", required=True)

    p_stamp = sub.add_parser("stamp", help="Embed provenance metadata into a PNG or JPG image.")
    p_stamp.add_argument("image", help="Path to the output PNG or JPG image.")
    p_stamp.add_argument("--script", "-s", help="Path to the generating script (.py, .R, .jl, etc.).")
    p_stamp.add_argument("--input", "-i", action="append", default=[], help="Input data file path (repeatable).")
    p_stamp.add_argument(
        "--conv",
        "-c",
        help=(
            "Conversation or session ID (auto-detected from CONVERSATION_ID, SESSION_ID, "
            "ANTIGRAVITY_CONVERSATION_ID, OPENCODE_SESSION_ID, and other supported agent env vars when set)."
        ),
    )
    p_stamp.add_argument("--cmd", help="Command line used to generate the image (secrets auto-redacted).")
    p_stamp.add_argument("--notes", "-n", help="Short note about this figure.")
    p_stamp.add_argument("--cwd", help="Working directory when generated.")

    p_read = sub.add_parser("read", help="Read provenance metadata from a PNG or JPG image.")
    p_read.add_argument("image", help="Path to the image.")
    p_read.add_argument("--json", action="store_true", help="Output raw JSON.")

    p_scan = sub.add_parser("scan", help="Scan a directory of PNG/JPG images and list their provenance.")
    p_scan.add_argument("directory", help="Directory to scan.")
    p_scan.add_argument("--json", action="store_true", help="Output raw JSON.")

    p_strip = sub.add_parser("strip", help="Losslessly strip provenance metadata before external publication/sharing.")
    p_strip.add_argument("target", help="Image file or directory to strip.")
    p_strip.add_argument("--out", "-o", help="Optional output file path (single-file target only; keeps original untouched).")

    args = parser.parse_args()

    if args.action == "stamp":
        payload = stamp_image(
            image_path=args.image,
            script=args.script,
            inputs=args.input,
            conv=args.conv,
            cmd=args.cmd,
            notes=args.notes,
            cwd=args.cwd,
        )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if args.action == "read":
        data = read_provenance(args.image)
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        elif data is None:
            print(f"[No provenance metadata found in {args.image}]")
            return 1
        else:
            print(f"Image: {args.image}")
            for k, v in data.items():
                print(f"  {k}: {v}")
            hint = _transcript_hint(data.get("conversation_id"))
            if hint is not None:
                print(f"  transcript_hint: {hint}")
        return 0

    if args.action == "scan":
        root = Path(args.directory)
        results = {}
        for ext in ("*.png", "*.jpg", "*.jpeg"):
            for img_path in sorted(root.rglob(ext)):
                try:
                    info = read_provenance(str(img_path))
                    if info:
                        results[str(img_path)] = info
                except Exception:
                    continue
        if args.json:
            print(json.dumps(results, ensure_ascii=False, indent=2))
        else:
            if not results:
                print(f"[No provenance metadata found under {root}]")
                return 1
            for img_path, info in results.items():
                print(f"{img_path}")
                print(f"  script: {info.get('script', '(none)')}")
                if info.get("inputs"):
                    print(f"  inputs: {info['inputs']}")
                if info.get("conversation_id"):
                    print(f"  conv:   {info['conversation_id']}")
        return 0

    if args.action == "strip":
        try:
            stripped = strip_provenance(args.target, out_path=args.out)
        except (OSError, ValueError) as exc:
            p_strip.exit(1, f"strip: {exc}\n")
        print(f"Stripped provenance from {len(stripped)} file(s).")
        for s in stripped:
            print(f"  - {s}")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
