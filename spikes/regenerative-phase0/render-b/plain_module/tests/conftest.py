"""Shared fixtures for the taskman conformance tests.

The conformance tests invoke the application through its command line interface
in a temporary working directory, so a real ``tasks.json`` is never touched and
the network is never used.
"""

import os
import subprocess
import sys

import pytest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
CODE_DIR = os.path.join(os.path.dirname(TESTS_DIR), "code")
TASKMAN_SCRIPT = os.path.join(CODE_DIR, "taskman.py")

if CODE_DIR not in sys.path:
    sys.path.insert(0, CODE_DIR)


class Result:
    """The outcome of one application invocation."""

    def __init__(self, completed):
        self.returncode = completed.returncode
        self.stdout = completed.stdout
        self.stderr = completed.stderr

    @property
    def out_lines(self):
        return self.stdout.splitlines()

    @property
    def err_lines(self):
        return self.stderr.splitlines()


@pytest.fixture
def workdir(tmp_path):
    """An empty temporary working directory."""
    return tmp_path


@pytest.fixture
def run(workdir):
    """Run the taskman command line application in the temporary directory."""

    def _run(*args):
        completed = subprocess.run(
            [sys.executable, TASKMAN_SCRIPT] + [str(arg) for arg in args],
            cwd=str(workdir),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        return Result(completed)

    return _run
