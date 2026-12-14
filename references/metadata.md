# Metadata reference

**English** | [繁體中文](./metadata.zh-TW.md)

## Metadata fields

| Field | Definition |
| --- | --- |
| `schema` | Payload schema identifier (`figure-provenance/v1`). |
| `created_at` | ISO 8601 timestamp with local timezone offset recorded when `stamp` runs. |
| `cwd` | Resolved working directory where `stamp` ran (also the fallback directory for Git lookup). |
| `script` | Resolved path to the generating script passed via `--script` (omitted if not provided). |
| `inputs` | Ordered list of input file paths passed via `--input` (omitted if not provided). |
| `git_commit` | Short `HEAD` commit hash from a read-only `git rev-parse --short HEAD` lookup (omitted outside a Git repo). |
| `conversation_id` | Session/conversation ID from `--conv` or auto-detected from environment variables (omitted if unavailable). |
| `command` | Generating command passed via `--cmd` with common secret patterns redacted (omitted if not provided). |
| `notes` | Free-form text passed via `--notes` (omitted if not provided). |

### Capture details

- **Git lookup (`git_commit`)**: Read-only `git rev-parse --short HEAD` checked in the `--script` parent directory first, falling back to `--cwd` (or the process working directory). Never runs `git init` or modifies Git state.
- **Conversation ID (`conversation_id`)**: Checked in priority order: `--conv` argument, generic env vars (`CONVERSATION_ID`, `SESSION_ID`, `AGENT_SESSION_ID`), then agent-host env vars (`ANTIGRAVITY_CONVERSATION_ID`, `OPENCODE_SESSION_ID`, `CLAUDE_SESSION_ID`, `CODEX_THREAD_ID`, `CODEX_SESSION_ID`, `GEMINI_SESSION_ID`, `CURSOR_SESSION_ID`).
- **Secret redaction (`command`)**: Redacts values matching `api_key`, `token`, `password`, and `Bearer` patterns. Always keep secrets out of `--notes` and `--cmd`.

## Metadata storage

`stamp` preserves image pixels verbatim (lossless marker injection for JPEG; lossless PNG re-save). `strip` removes all provenance entries listed below while preserving pixels and unrelated pre-existing metadata (such as `License` or Matplotlib's `Software` tag, which `read` may report as `generic-metadata` or `exif-fallback`).

| Format | Storage layer | Written data |
| --- | --- | --- |
| PNG | `iTXt` chunk (`figure_provenance`) | Full provenance JSON (`schema`, `created_at`, `cwd`, `script`, `inputs`, `git_commit`, `conversation_id`, `command`, `notes`) |
| PNG | `iTXt` chunk (`XML:com.adobe.xmp`) | Adobe XMP packet (`dc:title`, `dc:description`, `dc:creator`, `dc:subject`, `xmp:CreatorTool` with `script` and `git_commit`) |
| PNG | `iTXt` chunks (`source_script`, `conversation_id`) | Individual text chunks for `script` and `conversation_id` (when present) |
| JPEG | `COM` marker (`0xFFFE`) | `FIG_PROVENANCE:` followed by the full provenance JSON |
| JPEG | `APP1` EXIF marker (`0xFFE1`) | `ImageDescription`, `Software`, plus Windows-visible `XPTitle`, `XPSubject`, `XPAuthor`, and `XPComment` summaries (`script`, `inputs`, `conversation_id`, `notes`) |
