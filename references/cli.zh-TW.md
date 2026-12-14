# CLI 參考（CLI reference）

[English](./cli.md) | **繁體中文**

安裝腳本會在 `argv` 中回傳 Python 執行檔與 `fig_provenance.py` 的絕對路徑。請在後方接上子指令與引數；各子指令說明可透過 `COMMAND --help` 查看。

## 回傳結果與中繼資料

- `read IMAGE --json` 成功時以 exit code 0 回傳 JSON 物件或 `null`。不加 `--json` 時，若圖片沒有可讀取的中繼資料會回傳 exit code 1。若圖片內嵌了對話 ID，且 `~/.gemini/antigravity/brain` 或 `~/.gemini/antigravity-acp/brain` 下存在對應目錄（或已設定 `ANTIGRAVITY_CONVERSATION_ID`），人類可讀輸出會顯示對話紀錄路徑提示（`transcript_hint`）。
- `scan DIRECTORY --json` 會遞迴回報包含可讀取中繼資料的圖片（以檔案路徑為鍵的 JSON 物件）。它會略過無法讀取的圖片，找不到任何紀錄時回傳 `{}`。人類可讀模式的 `scan` 在找不到紀錄時會回傳 exit code 1。
- `stamp IMAGE` 會就地寫入中繼資料並將 payload 輸出至 stdout，結構為 `figure-provenance/v1`。當資訊可用時，payload 包含 `created_at`、`cwd`，以及 `script`、有序 `inputs`、`git_commit`、`conversation_id`、`command` 與 `notes`。`conversation_id` 取自 `--conv`，或自動從通用變數（`CONVERSATION_ID`、`SESSION_ID`、`AGENT_SESSION_ID`）與支援的 Agent 環境變數（`ANTIGRAVITY_CONVERSATION_ID`、`OPENCODE_SESSION_ID`、`CLAUDE_SESSION_ID`、`CODEX_THREAD_ID`、`CODEX_SESSION_ID`、`GEMINI_SESSION_ID`、`CURSOR_SESSION_ID`）偵測。既有的相對輸入路徑與腳本路徑會以 CLI 執行的工作目錄解析。`--cwd` 會記錄產圖目錄並作為 Git 查詢的備援目錄。`--cmd` 會記錄產圖指令並進行模式比對的機密遮罩；傳入前仍請先移除任何機密資訊。
- `strip IMAGE --out PUBLIC_IMAGE` 會建立或覆寫一個不同路徑的輸出檔（即使來源圖片沒有可移除的中繼資料也會輸出）。副檔名必須與來源格式相符（PNG 為 `.png`，JPEG 為 `.jpg` 或 `.jpeg`，不分大小寫）。`strip IMAGE_OR_DIRECTORY` 會就地清理並遞迴處理目錄；人類可讀輸出會列出寫入的檔案。

PNG 會將 JSON 儲存在 `iTXt` chunk 中，並搭配一份 Adobe XMP 封包；JPEG 則在無損不重新壓縮像素的情況下將溯源資訊寫入 `COM` 與 EXIF marker。`strip` 會移除 PNG 的溯源鍵與 XMP 封包，或 JPEG 的溯源註解與相關 EXIF 欄位，但其他中繼資料仍可能保留（例如原本帶有 Matplotlib `Software` 欄位的 PNG 在清理後仍可能回傳 `generic-metadata` 物件；若僅剩可辨識的 EXIF 標籤也可能回傳 `exif-fallback`）。分享前請務必檢查回傳欄位中是否有你想保密的資訊。

## 繪圖程式整合

相較於預設由 Agent 在外部呼叫 `stamp` 的流程，將 `stamp` 嵌入 `savefig()`、`ggsave()` 或 `dev.off()` 之後，能確保之後單獨手動執行腳本時也會自動寫入最新溯源資訊。請將安裝設定取得的兩個絕對路徑套用至以下範例，並在工作目錄位於圖表專案時呼叫。

### Python

```python
import subprocess

# 在 savefig() 之後呼叫，使用 setup 回傳的 argv。
subprocess.run(
    [*argv, "stamp", str(output_path), "--script", __file__, "--input", str(data_path)],
    check=True,
)
```

### R

```r
# 在 ggsave() 或 dev.off() 之後呼叫，使用 setup 取得的路徑。
status <- system2(prov_python, shQuote(c(prov_cli, "stamp", output_path,
                                       "--script", script_path, "--input", data_path)))
if (status != 0L) stop("Figure provenance stamp failed")
```

## 疑難排解

- **啟動時缺少 `PIL` 或匯入失敗**：重新執行安裝腳本並使用它回傳的 Python 路徑。在將 `venv` 獨立分包的發行版上，請先安裝對應的 Python `venv` 套件。
- **截圖或貼上的圖片找不到溯源資訊**：請改提供原始的 PNG 或 JPEG 檔案。若需要重新產圖，請在儲存後使用已驗證的輸入檔執行 `stamp`。
- **JPEG segment 大小錯誤**：請縮短 `--notes` 內容，或改傳入一份 manifest 檔案作為 `--input` 來追蹤大量輸入檔。
