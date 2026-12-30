#!/usr/bin/env python3
"""Optional Blood Browser lane behind a flag (Blood Browser Phase 2, #264).

Routes extraction, screenshot, and form tasks to the pinned Blood Browser
binary when ``browser_lane.enabled`` is set in the deployment config.
Extraction and screenshot tasks fall back to headless Chromium on any
Blood failure. Scripted form tasks have no Chromium fallback: the script
targets the Blood page API, which Chromium cannot run, so a Blood failure
there is reported as-is rather than retried. When the flag is off (the
default), every task goes straight to Chromium and behavior is unchanged.

Operating rules carried from the Phase 0/1 spikes (#262, #263):
- Blood does not read http_proxy from the environment, so the lane passes
  the proxy explicitly (--proxy for Blood, --proxy-server for Chromium).
- Prefer wait-for-content over networkidle waits; the lane never requests
  networkidle.
- Login flows stay on Chromium during the trial: callers pass
  ``force_chromium=True`` for them.

The runner is injectable so tests never execute a real browser.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, field

BLOOD_VERSION_PIN = "0.1.1"


def _env_proxy() -> str | None:
    for name in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"):
        value = os.environ.get(name)
        if value:
            return value
    return None


def _env_no_proxy() -> str | None:
    # Blood does not read the environment at all, and a proxy cannot reach
    # the caller's localhost: without an explicit bypass, local pages fail
    # through the proxy (caught in the Phase 2 smoke test, Dec 25, 2026).
    for name in ("no_proxy", "NO_PROXY"):
        value = os.environ.get(name)
        if value:
            return value
    return "localhost,127.0.0.1"


@dataclass
class LaneConfig:
    enabled: bool = False
    blood_binary: str = "blood-browser"
    chromium_binary: str | None = None
    proxy: str | None = field(default_factory=_env_proxy)
    no_proxy: str | None = field(default_factory=_env_no_proxy)
    timeout_s: int = 60

    @classmethod
    def from_deployment(cls, deployment: dict) -> "LaneConfig":
        section = deployment.get("browser_lane") or {}
        proxy = section.get("proxy")
        if proxy is None:
            proxy = _env_proxy()
        no_proxy = section.get("no_proxy")
        if no_proxy is None:
            no_proxy = _env_no_proxy()
        return cls(
            enabled=bool(section.get("enabled", False)),
            blood_binary=section.get("blood_binary", "blood-browser"),
            chromium_binary=section.get("chromium_binary"),
            proxy=proxy,
            no_proxy=no_proxy,
            timeout_s=int(section.get("timeout_s", 60)),
        )


@dataclass
class LaneResult:
    ok: bool
    engine: str  # "blood" or "chromium"
    output: str = ""
    error: str = ""
    fell_back: bool = False


def _subprocess_runner(cmd: list[str], timeout_s: int) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd, check=False, capture_output=True, text=True, timeout=timeout_s
        )
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except (OSError, subprocess.SubprocessError) as exc:  # missing binary, timeout
        return 127, f"{type(exc).__name__}: {exc}"


class BrowserLane:
    def __init__(self, config: LaneConfig, runner=None):
        self.config = config
        self.runner = runner or _subprocess_runner

    # -- engine commands -------------------------------------------------
    def _blood_proxy_args(self) -> list[str]:
        if not self.config.proxy:
            return []
        args = ["--proxy", self.config.proxy]
        if self.config.no_proxy:
            args += ["--no-proxy", self.config.no_proxy]
        return args

    def _blood_cmd(self, command: str, url: str, extra: list[str]) -> list[str]:
        cmd = [self.config.blood_binary, command]
        cmd += self._blood_proxy_args()
        return cmd + extra + [url]

    def _chromium_cmd(self, url: str, mode: str, out_path: str | None) -> list[str]:
        binary = self.config.chromium_binary or "chromium"
        cmd = [binary, "--headless", "--no-sandbox", "--disable-gpu"]
        if self.config.proxy:
            cmd += [f"--proxy-server={self.config.proxy}"]
            if self.config.no_proxy:
                bypass = self.config.no_proxy.replace(",", ";")
                cmd += [f"--proxy-bypass-list={bypass}"]
        if mode == "screenshot":
            cmd += [f"--screenshot={out_path}", "--window-size=1280,720"]
        else:
            cmd += ["--dump-dom", "--virtual-time-budget=5000"]
        return cmd + [url]

    def _blood(self, command: str, url: str, extra: list[str] | None = None) -> LaneResult:
        code, out = self.runner(
            self._blood_cmd(command, url, extra or []), self.config.timeout_s
        )
        if code == 0:
            return LaneResult(ok=True, engine="blood", output=out)
        return LaneResult(ok=False, engine="blood", error=out.strip()[-500:])

    def _chromium(self, url: str, mode: str, out_path: str | None = None,
                  marker: str | None = None) -> LaneResult:
        code, out = self.runner(
            self._chromium_cmd(url, mode, out_path), self.config.timeout_s
        )
        if code != 0:
            return LaneResult(ok=False, engine="chromium", error=out.strip()[-500:])
        if mode == "screenshot":
            return LaneResult(ok=True, engine="chromium", output=out_path or "")
        if marker and marker not in out:
            return LaneResult(ok=False, engine="chromium",
                              error=f"marker not found in DOM: {marker}")
        return LaneResult(ok=True, engine="chromium", output=out)

    def _route(self, blood_fn, chromium_fn, force_chromium: bool) -> LaneResult:
        if force_chromium or not self.config.enabled:
            return chromium_fn()
        result = blood_fn()
        if result.ok:
            return result
        fallback = chromium_fn()
        fallback.fell_back = True
        if not fallback.ok:
            fallback.error = (
                f"blood failed ({result.error}); "
                f"chromium fallback failed ({fallback.error})"
            )
        return fallback

    # -- public tasks ----------------------------------------------------
    def markdown(self, url: str, force_chromium: bool = False) -> LaneResult:
        return self._route(
            lambda: self._blood("markdown", url),
            lambda: self._chromium(url, "dom"),
            force_chromium,
        )

    def text(self, url: str, force_chromium: bool = False) -> LaneResult:
        return self._route(
            lambda: self._blood("text", url),
            lambda: self._chromium(url, "dom"),
            force_chromium,
        )

    def screenshot(self, url: str, out_path: str,
                   force_chromium: bool = False) -> LaneResult:
        return self._route(
            lambda: self._blood("screenshot", url, ["-o", out_path]),
            lambda: self._chromium(url, "screenshot", out_path),
            force_chromium,
        )

    def form_script(self, script_path: str,
                    force_chromium: bool = False) -> LaneResult:
        """Run a Blood page script (page.goto/fill/click) for a form flow.

        Two limits of the pinned Blood version shape this task, both
        verified against the v0.1.1 binary on Dec 29, 2026:
        - ``blood-browser run`` has no proxy option in v0.1.1 (the fetch
          commands take --proxy and the CDP server takes --proxy-server;
          run takes neither, in any position). Scripted forms therefore
          reach only localhost and direct-egress targets; on a proxied
          network a public form fails, and the failure result says so
          when a proxy is configured. Public forms on such networks go
          through the CDP server with a Playwright client instead.
        - There is no Chromium fallback for scripted forms: the script
          uses the Blood page API, which Chromium cannot run. A Blood
          failure is reported with that absence stated, never silently
          retried or silently dropped.
        """
        def blood() -> LaneResult:
            cmd = [self.config.blood_binary, "run", script_path,
                   "--allow-private-networks"]
            code, out = self.runner(cmd, self.config.timeout_s)
            if code == 0:
                return LaneResult(ok=True, engine="blood", output=out)
            error = out.strip()[-500:]
            if self.config.proxy:
                error += (
                    " [note: a proxy is configured, but blood-browser run "
                    "has no proxy option in v0.1.1, so public targets are "
                    "unreachable from proxied networks]"
                )
            return LaneResult(ok=False, engine="blood", error=error)

        def chromium() -> LaneResult:
            return LaneResult(
                ok=False, engine="chromium",
                error=("scripted form tasks have no Chromium fallback: the "
                       "script targets the Blood page API, which Chromium "
                       "cannot run; drive the form through Playwright over "
                       "CDP instead"),
            )

        return self._route(blood, chromium, force_chromium)


def load_lane(config_path: str | None = None) -> BrowserLane:
    deployment: dict = {}
    path = config_path or os.environ.get("PLAN_CODER_CONFIG")
    if path and os.path.exists(path):
        with open(path) as fh:
            deployment = json.load(fh)
    return BrowserLane(LaneConfig.from_deployment(deployment))


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[1] not in ("markdown", "text", "screenshot"):
        print("usage: browser_lane.py <markdown|text|screenshot> <url> [out]",
              file=sys.stderr)
        return 2
    lane = load_lane()
    command, url = argv[1], argv[2]
    if command == "markdown":
        result = lane.markdown(url)
    elif command == "text":
        result = lane.text(url)
    else:
        result = lane.screenshot(url, argv[3] if len(argv) > 3 else "shot.png")
    if result.ok:
        print(result.output)
        return 0
    print(f"browser_lane: {result.error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
