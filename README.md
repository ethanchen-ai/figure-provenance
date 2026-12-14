# figure-provenance

An agent skill and CLI for embedding, reading, scanning, and removing reproducibility metadata in scientific PNG and JPEG figures without changing their pixels.

## Install

Requires Git and Python 3.8 or newer. Choose the parent directory for your host and clone the repository as a folder named `figure-provenance`.

| Host | Per-user skills directory |
| --- | --- |
| Codex | `~/.agents/skills` |
| Claude Code | `~/.claude/skills` |
| Antigravity | `~/.gemini/config/skills` |
| Standalone CLI | Any directory |

To install for Codex in a POSIX shell, run

```sh
git clone https://github.com/ethanchen-ai/figure-provenance.git ~/.agents/skills/figure-provenance
python ~/.agents/skills/figure-provenance/scripts/setup_skill.py
```

In Windows PowerShell, use `$HOME` so Python receives the expanded path.

```powershell
git clone https://github.com/ethanchen-ai/figure-provenance.git "$HOME/.agents/skills/figure-provenance"
python "$HOME/.agents/skills/figure-provenance/scripts/setup_skill.py"
```

Use `python3` if that is the Python 3 executable on your system. For an existing checkout, run the setup command using its actual path. To update a clean checkout, run `git pull --ff-only` inside it and rerun setup.

Setup installs Pillow in the checkout's `.venv`. On exit code 0, stdout contains one JSON object with an `argv` array. Its two strings are the absolute paths to the Python executable and the CLI script. Pass them as separate arguments, then append the operation and its arguments. Installation progress goes to stderr. If the host does not discover the skill, open a new session and check again.

## Agent entry point

Read [SKILL.md](./SKILL.md) for task routing, JSON results, and how to verify a clean copy. Run the CLI from the figure project so relative paths resolve there. For shell usage, substitute the two paths from setup for `PYTHON` and `CLI`.

```sh
"PYTHON" "CLI" read "output/plot.png" --json
```

In PowerShell, invoke a quoted command using `& "PYTHON" "CLI" ...`.

## Human quick start

A stamped figure carries the script path, input file paths, and Git commit when available. Use it to find the original plotting inputs when a figure returns for revision.

```sh
"PYTHON" "CLI" stamp "output/plot.png" --script "scripts/plot.py" --input "data/results.csv"
"PYTHON" "CLI" read "output/plot.png"
"PYTHON" "CLI" strip "output/plot.png" --out "public/plot.png"
```

The public copy removes figure provenance, which may include local paths and a conversation ID. See the [CLI reference](./references/cli.md) for metadata formats and Python/R integration.

[繁體中文](./README.zh-TW.md) · [MIT license](./LICENSE)
