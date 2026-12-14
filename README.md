# figure-provenance

Use this agent skill and CLI to trace scientific PNG and JPEG figures to their generating scripts, inputs, and Git commits. Stamping and stripping provenance preserve the image pixels.

## Install

Requires Git and Python 3.8 or newer.

1. Choose the installation directory for your host. Resolve `<SKILLS_DIR>` to an absolute path when passing arguments directly to a process. In a POSIX shell or PowerShell, you can also use `$HOME/...` inside double quotes. Avoid passing a literal `~` to Git or Python.

   | Host | Skills directory |
   | --- | --- |
   | Antigravity | `$HOME/.gemini/config/skills` |
   | Claude Code | `$HOME/.claude/skills` |
   | Codex / `.agents` convention | `$HOME/.agents/skills` |
   | Other agent hosts | Your host's configured skills directory |
   | Standalone CLI | Any directory |

2. Replace `<SKILLS_DIR>` in both commands with the directory from step 1. The commands work in POSIX shells and PowerShell. Use `python3` if needed. In `cmd.exe`, use `%USERPROFILE%` for the home directory.

   ```sh
   git clone https://github.com/ethanchen-ai/figure-provenance.git "<SKILLS_DIR>/figure-provenance"
   python "<SKILLS_DIR>/figure-provenance/scripts/setup_skill.py"
   ```

   To update an existing clean checkout, run `git pull --ff-only` inside it and rerun setup.

3. Read setup's stdout after exit code 0. Setup installs Pillow in the checkout's `.venv`, writes progress to stderr, and prints one JSON object of the form `{"argv":["PYTHON","CLI"]}`. The two strings are absolute paths. Use the array as the command prefix and append each CLI argument separately. In the shell examples, substitute those paths for `PYTHON` and `CLI`. Invoke `"PYTHON" "CLI" ...` in a POSIX shell or `& "PYTHON" "CLI" ...` in PowerShell. If the host has yet to discover the skill, open a new session.

## Agent entry point

Read [SKILL.md](./SKILL.md) for task routing and JSON result contracts. Run the CLI from the figure project directory so relative paths resolve there.

```sh
"PYTHON" "CLI" read "output/plot.png" --json
```

## Human quick start

Record how a figure was generated, read its provenance, then make a copy for sharing.

```sh
"PYTHON" "CLI" stamp "output/plot.png" --script "scripts/plot.py" --input "data/results.csv"
"PYTHON" "CLI" read "output/plot.png"
"PYTHON" "CLI" strip "output/plot.png" --out "public/plot.png"
```

Provenance can include local paths and a conversation ID. Before sharing the copy, run `read "public/plot.png" --json` and inspect any remaining metadata. For metadata formats and Python/R examples, see the [CLI reference](./references/cli.md).

[繁體中文](./README.zh-TW.md) · [MIT license](./LICENSE)
