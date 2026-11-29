"""Tests for the cargo semaphore (issue #197, Phase 1).

Hermetic: slot dirs and a fake cargo binary live in temp dirs,
no network, no real cargo invocation. Run with the full suite:
python3 -m pytest tests/ -q
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "bin"))

import agent  # noqa: E402

_real_expanduser = os.path.expanduser


def _no_real_cargo_bin(path):
    # Worker._exec prepends ~/.cargo/bin to PATH, which would shadow the
    # fake cargo these tests install. Point that one lookup nowhere.
    if path == "~/.cargo/bin":
        return "/nonexistent-cargo-bin"
    return _real_expanduser(path)


class _FakeCargoPathMixin:
    def _exec(self, worker, command, timeout=10):
        from unittest import mock
        with mock.patch.object(os.path, "expanduser", _no_real_cargo_bin):
            return worker._exec(command, timeout)


class ClassifierTests(unittest.TestCase):
    HEAVY = [
        "cargo check",
        "cargo check --message-format=json",
        "cargo test -q",
        "cargo test --test integration 2>&1 | tail -5",
        "cargo build --release",
        "cargo clippy -- -D warnings",
        "cargo run --bin server",
        "cargo bench",
        "cargo +nightly check",
        "~/.cargo/bin/cargo test",
        "cd crates && cargo test",
        "cargo check && cargo test",
        "make setup; cargo build",
        "FOO=1 cargo test",
        "env cargo check",
        "cargo fetch && cargo check",
        "cargo check\ncargo test -q",
    ]
    LIGHT = [
        "cargo fetch",
        "cargo fmt",
        "cargo fmt --check && cargo metadata",
        "cargo --version",
        "cargo metadata --format-version 1",
        "cargo doc",
        "cargo +nightly fetch",
        "pytest tests/ -q",
        "echo cargo test",
        "grep -r cargo Cargo.toml",
        "mycargo test",
        "ls && echo done",
        "",
    ]

    def test_heavy_commands(self):
        for cmd in self.HEAVY:
            with self.subTest(cmd=cmd):
                self.assertTrue(agent.is_heavy_cargo_command(cmd))

    def test_light_and_non_cargo_commands(self):
        for cmd in self.LIGHT:
            with self.subTest(cmd=cmd):
                self.assertFalse(agent.is_heavy_cargo_command(cmd))


class SlotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cfg = {"enabled": True, "max_concurrent": 1,
                    "wait_timeout_seconds": 0.6, "slot_dir": self.tmp}

    def test_acquire_and_release(self):
        slot = agent.acquire_cargo_slot(self.cfg, poll_seconds=0.05)
        self.assertTrue(slot.acquired)
        self.assertLess(slot.wait_seconds, 0.5)
        slot.release()
        again = agent.acquire_cargo_slot(self.cfg, poll_seconds=0.05)
        self.assertTrue(again.acquired)
        again.release()

    def test_exhaustion_fails_open_after_cap(self):
        held = agent.acquire_cargo_slot(self.cfg, poll_seconds=0.05)
        self.assertTrue(held.acquired)
        start = time.monotonic()
        second = agent.acquire_cargo_slot(self.cfg, poll_seconds=0.05)
        elapsed = time.monotonic() - start
        self.assertFalse(second.acquired)
        self.assertTrue(second.gave_up)
        self.assertGreaterEqual(elapsed, 0.5)
        held.release()

    def test_slot_frees_when_holder_dies(self):
        # A child process takes the only slot and sleeps; while it lives
        # acquisition fails open, once it is killed the OS releases the
        # flock and acquisition succeeds with no cleanup of any kind.
        child_code = (
            "import sys, time; sys.path.insert(0, %r); import agent; "
            "s = agent.acquire_cargo_slot({'enabled': True, "
            "'max_concurrent': 1, 'wait_timeout_seconds': 5, "
            "'slot_dir': %r}); print('acquired' if s.acquired else 'no', "
            "flush=True); time.sleep(60)" % (str(REPO / "bin"), self.tmp))
        child = subprocess.Popen([sys.executable, "-c", child_code],
                                 stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(child.stdout.readline().strip(), "acquired")
            blocked = agent.acquire_cargo_slot(self.cfg, poll_seconds=0.05)
            self.assertTrue(blocked.gave_up)
        finally:
            child.kill()
            child.wait(timeout=10)
        freed = agent.acquire_cargo_slot(self.cfg, poll_seconds=0.05)
        self.assertTrue(freed.acquired)
        freed.release()

    def test_broken_slot_dir_fails_open(self):
        blocker = os.path.join(self.tmp, "a-file")
        Path(blocker).write_text("not a dir")
        cfg = {"enabled": True, "max_concurrent": 2,
               "wait_timeout_seconds": 0.2,
               "slot_dir": os.path.join(blocker, "slots")}
        slot = agent.acquire_cargo_slot(cfg, poll_seconds=0.05)
        self.assertFalse(slot.acquired)
        self.assertTrue(slot.gave_up)

    def test_disabled_never_acquires(self):
        slot = agent.acquire_cargo_slot({"enabled": False,
                                         "slot_dir": self.tmp})
        self.assertFalse(slot.acquired)
        self.assertEqual(os.listdir(self.tmp), [])


class WorkerIntegrationTests(_FakeCargoPathMixin, unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.bindir = self.tmp / "bin"
        self.bindir.mkdir()
        fake = self.bindir / "cargo"
        fake.write_text("#!/bin/sh\necho \"fake cargo: $* wrapper=$RUSTC_WRAPPER\"\n")
        fake.chmod(0o755)
        self.workdir = self.tmp / "wt"
        self.workdir.mkdir()
        self.slot_dir = self.tmp / "slots"
        self._old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = str(self.bindir) + os.pathsep + self._old_path

    def tearDown(self):
        os.environ["PATH"] = self._old_path

    def _worker(self, **kw):
        return agent.Worker(str(self.workdir), 30, **kw)

    def test_disabled_config_identity_no_slot_files(self):
        w = self._worker(cargo_semaphore={
            "enabled": False, "max_concurrent": 1,
            "slot_dir": str(self.slot_dir)})
        out = self._exec(w, "cargo check", 10)
        self.assertTrue(out.startswith("exit=0\n"), out)
        self.assertIn("fake cargo: check", out)
        self.assertNotIn("[cargo-semaphore]", out)
        self.assertFalse(self.slot_dir.exists())

    def test_enabled_uncontended_runs_without_note(self):
        w = self._worker(cargo_semaphore={
            "enabled": True, "max_concurrent": 2,
            "wait_timeout_seconds": 5, "slot_dir": str(self.slot_dir)})
        out = self._exec(w, "cargo check", 10)
        self.assertTrue(out.startswith("exit=0\n"), out)
        self.assertIn("fake cargo: check", out)

    def test_enabled_light_command_not_throttled(self):
        w = self._worker(cargo_semaphore={
            "enabled": True, "max_concurrent": 1,
            "wait_timeout_seconds": 0.2, "slot_dir": str(self.slot_dir)})
        out = self._exec(w, "cargo fetch", 10)
        self.assertTrue(out.startswith("exit=0\n"), out)
        self.assertFalse(self.slot_dir.exists())

    def test_wait_note_after_exit_line_and_wait_recorded(self):
        cfg = {"enabled": True, "max_concurrent": 1,
               "wait_timeout_seconds": 10, "slot_dir": str(self.slot_dir)}
        held = agent.acquire_cargo_slot(cfg)
        self.assertTrue(held.acquired)

        def release_soon():
            time.sleep(1.2)
            held.release()

        threading.Thread(target=release_soon).start()
        w = self._worker(cargo_semaphore=cfg)
        out = self._exec(w, "cargo check", 20)
        self.assertTrue(out.startswith("exit=0\n"), out)
        self.assertIn("[cargo-semaphore] waited", out)
        self.assertGreater(w.cargo_semaphore_wait_seconds, 0.5)
        self.assertEqual(w.cargo_semaphore_waits, 1)

    def test_wait_cap_runs_anyway_fail_open(self):
        cfg = {"enabled": True, "max_concurrent": 1,
               "wait_timeout_seconds": 0.3, "slot_dir": str(self.slot_dir)}
        held = agent.acquire_cargo_slot(cfg)
        self.assertTrue(held.acquired)
        try:
            w = self._worker(cargo_semaphore=cfg)
            out = self._exec(w, "cargo check", 10)
        finally:
            held.release()
        self.assertTrue(out.startswith("exit=0\n"), out)
        self.assertIn("fake cargo: check", out)
        self.assertIn("ran without a slot (fail open)", out)


if __name__ == "__main__":
    unittest.main()
