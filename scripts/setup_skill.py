"""Prepare this checkout for use and print the verified CLI argument prefix as JSON."""

import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    if sys.version_info < (3, 8):
        sys.exit("figure-provenance requires Python 3.8 or newer.")

    scripts = Path(__file__).resolve().parent
    env = scripts.parent / ".venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    cli = scripts / "fig_provenance.py"

    subprocess.run([sys.executable, "-m", "venv", str(env)], stdout=sys.stderr, check=True)
    subprocess.run(
        [str(python), "-m", "pip", "install", "--disable-pip-version-check", "Pillow>=9.1"],
        stdout=sys.stderr, check=True,
    )
    argv = [str(python), str(cli)]
    subprocess.run([*argv, "--help"], stdout=subprocess.DEVNULL, check=True)
    print(json.dumps({"argv": argv}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
