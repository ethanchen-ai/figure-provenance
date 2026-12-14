import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import call, patch

from scripts import setup_skill


class SetupSkillTests(unittest.TestCase):
    def test_requires_python_38_before_creating_environment(self):
        with patch.object(sys, "version_info", (3, 7, 17)), patch.object(subprocess, "run") as run:
            with self.assertRaisesRegex(SystemExit, "Python 3.8 or newer"):
                setup_skill.main()
            run.assert_not_called()

    def test_verified_command_on_stdout_and_progress_on_stderr(self):
        scripts = Path(setup_skill.__file__).resolve().parent
        env = scripts.parent / ".venv"
        python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        argv = [str(python), str(scripts / "fig_provenance.py")]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch.object(subprocess, "run") as run:
            self.assertEqual(setup_skill.main(), 0)
            self.assertEqual(run.call_args_list, [
                call([sys.executable, "-m", "venv", str(env)], stdout=err, check=True),
                call([str(python), "-m", "pip", "install", "--disable-pip-version-check", "Pillow>=9.1"],
                     stdout=err, check=True),
                call([*argv, "--help"], stdout=subprocess.DEVNULL, check=True),
            ])
        self.assertEqual(json.loads(out.getvalue()), {"argv": argv})
