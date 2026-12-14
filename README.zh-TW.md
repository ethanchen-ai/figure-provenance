# figure-provenance

Agent 可用這項技能與 CLI，從科學圖表（PNG、JPEG）追溯繪圖腳本、輸入資料與 Git commit。寫入或移除溯源資訊時會保留圖片像素。

## 安裝

需要 Git 和 Python 3.8 以上版本。

1. 依宿主選擇安裝目錄。直接將引數傳給程序時，請先將 `<SKILLS_DIR>` 解析為絕對路徑。在 POSIX shell 或 PowerShell 中，也可以在雙引號內使用 `$HOME/...`。請勿將未展開的 `~` 傳給 Git 或 Python。

   | 宿主 | 技能目錄 |
   | --- | --- |
   | Antigravity | `$HOME/.gemini/config/skills` |
   | Claude Code | `$HOME/.claude/skills` |
   | Codex／`.agents` 慣例 | `$HOME/.agents/skills` |
   | 其他 agent 宿主 | 宿主設定的技能目錄 |
   | 獨立 CLI | 任意目錄 |

2. 將以下兩行的 `<SKILLS_DIR>` 換成步驟 1 選定的目錄。這些指令適用於 POSIX shell 和 PowerShell。需要時可改用 `python3`。若使用 `cmd.exe`，請用 `%USERPROFILE%` 表示家目錄。

   ```sh
   git clone https://github.com/ethanchen-ai/figure-provenance.git "<SKILLS_DIR>/figure-provenance"
   python "<SKILLS_DIR>/figure-provenance/scripts/setup_skill.py"
   ```

   若要更新現有的乾淨工作副本，請在該目錄內執行 `git pull --ff-only`，再重新執行安裝腳本。

3. 安裝腳本結束且退出碼為 0 時，讀取標準輸出（stdout）。腳本會將 Pillow 安裝到工作副本的 `.venv`，將進度寫入標準錯誤（stderr），並在 stdout 印出一個格式為 `{"argv":["PYTHON","CLI"]}` 的 JSON 物件。兩個字串都是絕對路徑。以此陣列作為指令前綴，再逐項附加 CLI 引數。使用下方範例時，將這兩個路徑代入 `PYTHON` 和 `CLI`。POSIX shell 使用 `"PYTHON" "CLI" ...`，PowerShell 使用 `& "PYTHON" "CLI" ...`。若宿主尚未找到這項技能，請開啟新的工作階段。

## Agent 入口

依 [SKILL.md](./SKILL.md) 選擇操作並判讀各指令的 JSON 結果。請在繪圖專案目錄內執行 CLI，讓相對路徑以該目錄為基準。

```sh
"PYTHON" "CLI" read "output/plot.png" --json
```

## 人類快速參考

記錄圖表的產生方式、讀取溯源資訊，再建立供分享的副本。

```sh
"PYTHON" "CLI" stamp "output/plot.png" --script "scripts/plot.py" --input "data/results.csv"
"PYTHON" "CLI" read "output/plot.png"
"PYTHON" "CLI" strip "output/plot.png" --out "public/plot.png"
```

溯源資訊可能包含本機路徑與對話 ID。分享副本前，請執行 `read "public/plot.png" --json`，檢查是否還有需要保密的中繼資料。中繼資料格式及 Python／R 範例見 [CLI 參考](./references/cli.md)。

[English](./README.md) · [CLI 參考與 Python／R 範例](./references/cli.md) · [MIT 授權](./LICENSE)
