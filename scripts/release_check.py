"""Final release gate: repository, artifacts, authors, and clean installation."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE_DIR = ROOT / "dist-release"


def output(command: list[str]) -> str:
    return subprocess.run(
        command,
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    ).stdout.strip()


def check_clean() -> None:
    status = output(["git", "status", "--porcelain=v1", "--untracked-files=all"])
    if status:
        raise RuntimeError(f"worktree is not clean:\n{status}")


def check_versions() -> str:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        version = str(tomllib.load(handle)["project"]["version"])
    namespace: dict[str, object] = {}
    exec((ROOT / "src" / "wifi_weatherglass" / "__init__.py").read_text(), namespace)
    package_version = str(namespace["__version__"])
    if version != package_version:
        raise RuntimeError(f"version mismatch: pyproject={version}, package={package_version}")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    if f"## [{version}]" not in changelog:
        raise RuntimeError(f"CHANGELOG has no [{version}] release section")
    return version


def check_authors() -> None:
    expected_name = output(["git", "config", "--local", "--get", "user.name"])
    expected_email = output(["git", "config", "--local", "--get", "user.email"])
    records = output(
        [
            "git",
            "log",
            "--format=%an%x00%ae%x00%cn%x00%ce%x00%B%x1e",
        ]
    )
    for record in records.split("\x1e"):
        record = record.strip()
        if not record:
            continue
        author_name, author_email, committer_name, committer_email, body = record.split(
            "\x00",
            maxsplit=4,
        )
        if (author_name, author_email) != (expected_name, expected_email):
            raise RuntimeError(f"unexpected author: {author_name} <{author_email}>")
        if (committer_name, committer_email) != (expected_name, expected_email):
            raise RuntimeError(f"unexpected committer: {committer_name} <{committer_email}>")
        if "co-authored-by:" in body.casefold():
            raise RuntimeError("Co-authored-by trailer found")


def check_forbidden_markers() -> None:
    marker_names = (
        "TO_DO",
        "FIX_ME",
        "Not_Implemented",
        "place_holder",
        "coming_soon",
        "lorem_ipsum",
    )
    compact = [marker.replace("_", "") for marker in marker_names[:4]]
    phrases = [marker.replace("_", " ") for marker in marker_names[4:]]
    marker_pattern = "|".join([*compact, *phrases])
    completed = subprocess.run(
        [
            "git",
            "grep",
            "-nE",
            marker_pattern,
            "--",
            ".",
            ":(exclude)docs/ROADMAP.md",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if completed.returncode not in (0, 1):
        raise RuntimeError("forbidden-marker scan failed")
    if completed.returncode == 0:
        raise RuntimeError(f"forbidden markers found:\n{completed.stdout.strip()}")


def check_artifacts(version: str) -> Path:
    expected = {
        f"wifi_weatherglass-{version}-py3-none-any.whl",
        f"wifi_weatherglass-{version}.tar.gz",
        f"wifi-weatherglass-{version}-any-demo-reports.zip",
        f"wifi-weatherglass-{version}-any-collectors.zip",
        f"wifi-weatherglass-{version}-any-static-demo.zip",
        "SHA256SUMS.txt",
    }
    if not RELEASE_DIR.is_dir():
        raise RuntimeError("dist-release does not exist")
    actual = {path.name for path in RELEASE_DIR.iterdir() if path.is_file()}
    if actual != expected:
        raise RuntimeError(
            f"release artifact mismatch; missing={sorted(expected - actual)}, "
            f"unexpected={sorted(actual - expected)}"
        )
    checksum_lines = (RELEASE_DIR / "SHA256SUMS.txt").read_text().splitlines()
    if len(checksum_lines) != len(expected) - 1:
        raise RuntimeError("checksum manifest has the wrong number of entries")
    for line in checksum_lines:
        digest, name = line.split("  ", maxsplit=1)
        artifact = RELEASE_DIR / name
        actual_digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        if digest != actual_digest:
            raise RuntimeError(f"checksum mismatch for {name}")
    return RELEASE_DIR / f"wifi_weatherglass-{version}-py3-none-any.whl"


def safe_extract_sdist(version: str, destination: Path) -> None:
    archive_path = RELEASE_DIR / f"wifi_weatherglass-{version}.tar.gz"
    with tarfile.open(archive_path, "r:gz") as archive:
        for member in archive.getmembers():
            target = (destination / member.name).resolve()
            if destination.resolve() not in target.parents and target != destination.resolve():
                raise RuntimeError(f"unsafe sdist member: {member.name}")
        archive.extractall(destination, filter="data")
    root = destination / f"wifi_weatherglass-{version}"
    for required in ("pyproject.toml", "README.md", "src/wifi_weatherglass/cli.py"):
        if not (root / required).is_file():
            raise RuntimeError(f"sdist is missing {required}")


def clean_install_smoke(wheel: Path, version: str) -> None:
    with tempfile.TemporaryDirectory(prefix="wifi-weatherglass-release-") as temp:
        temporary = Path(temp)
        environment = temporary / "venv"
        venv.EnvBuilder(with_pip=True, clear=True).create(environment)
        python = (
            environment / "Scripts" / "python.exe"
            if sys.platform == "win32"
            else environment / "bin" / "python"
        )
        subprocess.run(
            [str(python), "-m", "pip", "install", "--disable-pip-version-check", str(wheel)],
            check=True,
        )
        completed = subprocess.run(
            [
                str(python),
                "-m",
                "wifi_weatherglass.cli",
                "samples",
                "--format",
                "json",
            ],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        rows = json.loads(completed.stdout)
        if [row["weather"] for row in rows] != ["clear", "cloudy", "storm"]:
            raise RuntimeError("installed wheel returned unexpected fixture outcomes")
        safe_extract_sdist(version, temporary / "source")


def main() -> int:
    check_clean()
    version = check_versions()
    check_authors()
    check_forbidden_markers()
    subprocess.run([sys.executable, "scripts/scan_secrets.py"], cwd=ROOT, check=True)
    subprocess.run(
        [sys.executable, "scripts/verify.py", "--skip-build"],
        cwd=ROOT,
        check=True,
    )
    wheel = check_artifacts(version)
    clean_install_smoke(wheel, version)
    if shutil.which("git") is None:
        raise RuntimeError("git disappeared during release check")
    print("Release check passed: clean tree, versions, tests, secrets, authors, artifacts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
