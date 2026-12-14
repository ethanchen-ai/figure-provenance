# figure-provenance

讓 AI agent 從科學圖表找到原始腳本、輸入資料與 Git commit。工具可在 PNG、JPG、JPEG 圖片中寫入、讀取、掃描及移除溯源資訊，保留圖片像素。

## 安裝

需要 Git 和 Python 3.8 以上版本。下方以 Codex 為例，其他 agent 的技能目錄見[安裝表](./README.md#install)。

使用 POSIX shell 時，執行下列指令。

```sh
git clone https://github.com/ethanchen-ai/figure-provenance.git ~/.agents/skills/figure-provenance
python ~/.agents/skills/figure-provenance/scripts/setup_skill.py
```

使用 Windows PowerShell 時，請用 `$HOME`，讓 Python 收到展開後的路徑。

```powershell
git clone https://github.com/ethanchen-ai/figure-provenance.git "$HOME/.agents/skills/figure-provenance"
python "$HOME/.agents/skills/figure-provenance/scripts/setup_skill.py"
```

安裝程式會在 skill 目錄內建立 `.venv` 並安裝 Pillow。成功後輸出的 JSON 包含 `argv`，依序是 Python 執行檔與 CLI 腳本的絕對路徑。Agent 可依 [SKILL.md](./SKILL.md) 選擇操作。若 agent 尚未發現 skill，請開啟新工作階段後再確認。

## 快速使用

在繪圖專案內執行下列指令。用安裝輸出的兩個路徑代入 `PYTHON` 和 `CLI`。若使用 PowerShell，每行指令開頭加上 `& `。

```sh
"PYTHON" "CLI" stamp "output/plot.png" --script "scripts/plot.py" --input "data/results.csv"
"PYTHON" "CLI" read "output/plot.png"
"PYTHON" "CLI" scan "output/"
"PYTHON" "CLI" strip "output/plot.png" --out "public/plot.png"
```

溯源資訊可能含有本機路徑與對話 ID。公開分享時可交付 `strip --out` 產生的副本，並保留有溯源資訊的原圖。

[English](./README.md) · [CLI 參考與 Python／R 範例](./references/cli.md) · [MIT 授權](./LICENSE)
