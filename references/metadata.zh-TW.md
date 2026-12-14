# 中繼資料參考（Metadata reference）

[English](./metadata.md) | **繁體中文**

## 中繼資料欄位

| 欄位 | 定義 |
| --- | --- |
| `schema` | Payload 結構版本識別碼（`figure-provenance/v1`）。 |
| `created_at` | 執行 `stamp` 時記錄的 ISO 8601 時間戳記（含本地時區位移）。 |
| `cwd` | 執行 `stamp` 時的工作目錄（同時作為 Git 查詢的備援目錄）。 |
| `script` | 透過 `--script` 傳入的繪圖腳本解析後路徑（未提供則省略）。 |
| `inputs` | 透過 `--input` 傳入的輸入資料路徑有序清單（未提供則省略）。 |
| `git_commit` | 唯讀執行 `git rev-parse --short HEAD` 取得的短 `HEAD` commit hash（非 Git 儲存庫則省略）。 |
| `conversation_id` | 來自 `--conv` 或環境變數自動偵測的對話／工作階段 ID（無法取得則省略）。 |
| `command` | 透過 `--cmd` 傳入的執行指令，會自動遮罩常見機密格式（未提供則省略）。 |
| `notes` | 透過 `--notes` 傳入的自由備註文字（未提供則省略）。 |

### 擷取細節

- **Git 查詢（`git_commit`）**：先在 `--script` 所在目錄唯讀執行 `git rev-parse --short HEAD`，若無結果則退回 `--cwd`（或目前工作目錄）。絕不會執行 `git init` 或更動 Git 狀態。
- **對話 ID（`conversation_id`）**：依序檢查：`--conv` 參數 → 通用環境變數（`CONVERSATION_ID`、`SESSION_ID`、`AGENT_SESSION_ID`）→ Agent 平台環境變數（`ANTIGRAVITY_CONVERSATION_ID`、`OPENCODE_SESSION_ID`、`CLAUDE_SESSION_ID`、`CODEX_THREAD_ID`、`CODEX_SESSION_ID`、`GEMINI_SESSION_ID`、`CURSOR_SESSION_ID`）。
- **機密遮罩（`command`）**：會自動遮罩符合 `api_key`、`token`、`password` 與 `Bearer` 模式的數值。切勿在 `--notes` 與 `--cmd` 中放入機密資訊。

## 中繼資料儲存層級

`stamp` 會完整保留圖片像素（JPEG 為無損 marker 注入；PNG 為無損重新儲存）。`strip` 會移除下表列出的所有溯源項目，同時保留像素與無關的既有中繼資料（例如 `License` 或 Matplotlib 的 `Software` 標籤；若保留了這類標籤，`read` 仍可能回傳 `generic-metadata` 或 `exif-fallback`）。

| 格式 | 儲存層級 | 寫入資料 |
| --- | --- | --- |
| PNG | `iTXt` chunk（`figure_provenance`） | 完整溯源 JSON（`schema`、`created_at`、`cwd`、`script`、`inputs`、`git_commit`、`conversation_id`、`command`、`notes`） |
| PNG | `iTXt` chunk（`XML:com.adobe.xmp`） | Adobe XMP 封包（`dc:title`、`dc:description`、`dc:creator`、`dc:subject`、`xmp:CreatorTool`，含 `script` 與 `git_commit`） |
| PNG | `iTXt` chunks（`source_script`、`conversation_id`） | 當有值時，額外寫入的 `script` 與 `conversation_id` 獨立文字 chunk |
| JPEG | `COM` marker（`0xFFFE`） | `FIG_PROVENANCE:` 加上完整溯源 JSON |
| JPEG | `APP1` EXIF marker（`0xFFE1`） | `ImageDescription`、`Software`，以及 Windows 可見的 `XPTitle`、`XPSubject`、`XPAuthor`、`XPComment` 摘要（`script`、`inputs`、`conversation_id`、`notes`） |
