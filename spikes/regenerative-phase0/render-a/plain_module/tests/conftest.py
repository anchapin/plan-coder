"""Shared fixtures for the :ConformanceTests: of the taskman module.

Every conformance test drives the :TaskManagerApp: through its command-line
interface, with the working directory set to a temporary directory, so a real
tasks.json is never touched and no network access is ever needed.
"""

import os
import shutil
import subprocess
import sys

import pytest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
CODE_DIR = os.path.join(os.path.dirname(TESTS_DIR), "code")
APP_SCRIPT = os.path.join(CODE_DIR, "taskman.py")


class Result(object):
    """The outcome of one :TaskManagerApp: invocation."""

    def __init__(self, returncode, stdout, stderr):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr

    @property
    def out_lines(self):
        return self.stdout.splitlines()

    def __repr__(self):
        return "Result(returncode=%r, stdout=%r, stderr=%r)" % (
            self.returncode,
            self.stdout,
            self.stderr,
        )


@pytest.fixture()
def workdir(tmp_path):
    """A temporary working directory holding a copy of the app entry point."""
    shutil.copyfile(APP_SCRIPT, os.path.join(str(tmp_path), "taskman.py"))
    return tmp_path


@pytest.fixture()
def run(workdir):
    """Run the app with the given arguments inside the temporary directory."""

    def _run(*args):
        completed = subprocess.run(
            [sys.executable, "taskman.py"] + [str(arg) for arg in args],
            cwd=str(workdir),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        return Result(completed.returncode, completed.stdout, completed.stderr)

    return _run


@pytest.fixture()
def store(workdir):
    """Path of the :TaskStore: file inside the temporary working directory."""
    return os.path.join(str(workdir), "tasks.json")
