# CLI reference

**English** | [繁體中文](./cli.zh-TW.md)

The setup script returns the Python executable and an absolute path to `fig_provenance.py` in `argv`. Append a subcommand and arguments. Subcommand help is available with `COMMAND --help`.

## Results and metadata

- `read IMAGE --json` returns a JSON object or `null` on exit 0. Without `--json`, an image with no readable metadata returns exit 1. For an embedded conversation ID, human-readable output shows a transcript path hint if its directory exists under `~/.gemini/antigravity/brain` or `~/.gemini/antigravity-acp/brain`, or if `ANTIGRAVITY_CONVERSATION_ID` is set.
- `scan DIRECTORY --json` recursively reports images with readable metadata as an object keyed by path. It skips unreadable images and returns `{}` when it finds no entries. Human-readable scan returns exit 1 when it finds no entries.
- `stamp IMAGE` writes metadata in place and returns the payload on stdout. Its schema is `figure-provenance/v1`. The payload includes `created_at` and `cwd`, plus `script`, ordered `inputs`, `git_commit`, `conversation_id`, `command`, and `notes` when available. `conversation_id` is taken from `--conv` or auto-detected from generic (`CONVERSATION_ID`, `SESSION_ID`, `AGENT_SESSION_ID`) and supported agent environment variables (`ANTIGRAVITY_CONVERSATION_ID`, `OPENCODE_SESSION_ID`, `CLAUDE_SESSION_ID`, `CODEX_THREAD_ID`, `CODEX_SESSION_ID`, `GEMINI_SESSION_ID`, `CURSOR_SESSION_ID`). Existing relative input paths and the script path resolve against the working directory of the CLI. `--cwd` records the generation directory and provides a fallback Git lookup directory. `--cmd` records the generating command with pattern-based secret redaction. Pass a command string with any secrets already removed.
- `strip IMAGE --out PUBLIC_IMAGE` creates or replaces a distinct output file, including when the source has no removable metadata. Its extension must match the source format (`.png` for PNG, `.jpg` or `.jpeg` for JPEG, case-insensitive). `strip IMAGE_OR_DIRECTORY` cleans in place and recurses through directories. Strip reports the files written in human-readable form.

PNG stores the JSON in an iTXt chunk with a companion Adobe XMP packet. JPEG stores provenance in COM and EXIF markers without recompressing the pixels. Strip removes the PNG provenance keys and the XMP packet, or the JPEG provenance comment and associated EXIF fields. Other metadata can remain. For example, a PNG with a Matplotlib `Software` field can still return a `generic-metadata` object after stripping. The reader can also return `exif-fallback` when only recognized EXIF tags are available. Check the returned fields for information you intend to keep private.

## Plotting integration

Unlike the default workflow where an agent invokes `stamp` externally after a run, embedding `stamp` after `savefig()`, `ggsave()`, or `dev.off()` ensures standalone script runs automatically record fresh provenance on every figure export. Use the two absolute paths from setup in the examples below, with the working directory set to the figure project.

### Python

```python
import subprocess

# Call after savefig(), using argv from setup.
subprocess.run(
    [*argv, "stamp", str(output_path), "--script", __file__, "--input", str(data_path)],
    check=True,
)
```

### R

```r
# Call after ggsave() or dev.off(). Use the paths from setup.
status <- system2(prov_python, shQuote(c(prov_cli, "stamp", output_path,
                                       "--script", script_path, "--input", data_path)))
if (status != 0L) stop("Figure provenance stamp failed")
```

## Troubleshooting

- Missing `PIL` or an import failure at startup. Rerun setup and use the Python path it returns. On distributions that package `venv` separately, install the matching Python venv package first.
- Missing provenance in a screenshot or pasted image. Request the original PNG or JPEG. If a figure needs to be regenerated, stamp it after saving it with verified inputs.
- JPEG segment size error. Shorten notes or pass a manifest as an input to track a long list of files.
