"""Capture the real Streamlit report with a locally installed Chromium browser."""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WINDOWS_BROWSERS = (
    Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
    Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
)


def find_browser() -> Path:
    configured = os.environ.get("WIFI_WEATHERGLASS_BROWSER")
    candidates = ([Path(configured)] if configured else []) + [
        Path(executable)
        for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge")
        if (executable := shutil.which(name))
    ]
    candidates.extend(WINDOWS_BROWSERS)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise RuntimeError(
        "No Chromium browser found. Set WIFI_WEATHERGLASS_BROWSER to Chrome or Edge."
    )


def available_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def wait_until_ready(url: str, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Streamlit exited before capture with code {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            time.sleep(0.2)
    raise RuntimeError("Streamlit did not become ready within 30 seconds")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("docs/assets/dashboard.png"))
    parser.add_argument(
        "--scenario",
        choices=("stable", "congested", "roaming"),
        default="congested",
    )
    parser.add_argument("--period", choices=("all", "daily", "weekly"), default="all")
    args = parser.parse_args()

    browser_executable = find_browser()
    output = (ROOT / args.output).resolve() if not args.output.is_absolute() else args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    port = available_port()
    base_url = f"http://127.0.0.1:{port}"
    app_url = f"{base_url}/?sample={args.scenario}&period={args.period}&autorun=1"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(ROOT / "src" / "wifi_weatherglass" / "app.py"),
            "--server.headless",
            "true",
            "--server.address",
            "127.0.0.1",
            "--server.port",
            str(port),
        ],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_until_ready(base_url, server)
        expected_weather = {
            "stable": "Clear",
            "congested": "Cloudy",
            "roaming": "Storm",
        }[args.scenario]
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=str(browser_executable),
                headless=True,
                args=["--force-device-scale-factor=1"],
            )
            page = browser.new_page(
                viewport={"width": 1600, "height": 1050},
                device_scale_factor=1,
                color_scheme="light",
            )
            page.goto(app_url, wait_until="domcontentloaded", timeout=30_000)
            page.get_by_text(expected_weather, exact=True).wait_for(
                state="visible",
                timeout=30_000,
            )
            page.locator(".js-plotly-plot").first.wait_for(
                state="visible",
                timeout=30_000,
            )
            page.screenshot(path=str(output), full_page=False)
            browser.close()
        if not output.is_file() or output.stat().st_size < 25_000:
            raise RuntimeError("browser did not produce a usable screenshot")
        print(f"Wrote real application screenshot to {output}")
        return 0
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


if __name__ == "__main__":
    sys.exit(main())
