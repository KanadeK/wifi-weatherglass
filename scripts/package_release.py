"""Build deterministic v0.1.0 release assets and SHA-256 checksums."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from wifi_weatherglass.services.analysis import AnalysisService
from wifi_weatherglass.services.reporting import bundle_to_json, bundle_to_markdown
from wifi_weatherglass.services.samples import FIXTURE_NAMES, load_fixture

ROOT = Path(__file__).resolve().parents[1]
RELEASE_DIR = ROOT / "dist-release"
DIST_DIR = ROOT / "dist"
FIXED_TIME = datetime(2026, 1, 20, 12, 0, tzinfo=UTC)
ZIP_TIME = (2026, 1, 20, 12, 0, 0)


def project_version() -> str:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        return str(tomllib.load(handle)["project"]["version"])


def reset_release_directory() -> None:
    resolved = RELEASE_DIR.resolve()
    if resolved.parent != ROOT.resolve() or resolved.name != "dist-release":
        raise RuntimeError(f"refusing to reset unexpected path: {resolved}")
    if resolved.exists():
        shutil.rmtree(resolved)
    resolved.mkdir()


def zip_bytes(destination: Path, members: dict[str, bytes]) -> None:
    with ZipFile(destination, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, payload in sorted(members.items()):
            info = ZipInfo(name, ZIP_TIME)
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, payload)


def demo_members() -> dict[str, bytes]:
    service = AnalysisService(clock=lambda: FIXED_TIME)
    members: dict[str, bytes] = {}
    for name in FIXTURE_NAMES:
        bundle = service.analyze(load_fixture(name), salt="release-demo")
        members[f"reports/{name}.json"] = (bundle_to_json(bundle) + "\n").encode()
        members[f"reports/{name}.md"] = bundle_to_markdown(bundle).encode()
    return members


def directory_members(directory: Path) -> dict[str, bytes]:
    return {
        path.relative_to(directory).as_posix(): path.read_bytes()
        for path in directory.rglob("*")
        if path.is_file()
    }


def write_checksums() -> None:
    lines = []
    for artifact in sorted(RELEASE_DIR.iterdir()):
        if artifact.name == "SHA256SUMS.txt" or not artifact.is_file():
            continue
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        lines.append(f"{digest}  {artifact.name}")
    (RELEASE_DIR / "SHA256SUMS.txt").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="Reuse dist/ from a preceding verified build.",
    )
    args = parser.parse_args()
    version = project_version()
    if not args.skip_build:
        subprocess.run([sys.executable, "-m", "build"], cwd=ROOT, check=True)

    wheel = DIST_DIR / f"wifi_weatherglass-{version}-py3-none-any.whl"
    sdist = DIST_DIR / f"wifi_weatherglass-{version}.tar.gz"
    if not wheel.is_file() or not sdist.is_file():
        raise RuntimeError("expected wheel and sdist were not built")

    reset_release_directory()
    shutil.copy2(wheel, RELEASE_DIR / wheel.name)
    shutil.copy2(sdist, RELEASE_DIR / sdist.name)

    slug = f"wifi-weatherglass-{version}-any"
    zip_bytes(
        RELEASE_DIR / f"{slug}-demo-reports.zip",
        demo_members(),
    )
    collector_members = {
        f"collectors/{name}": (ROOT / "scripts" / name).read_bytes()
        for name in (
            "collect_metrics.py",
            "collect_metrics.ps1",
            "collect_metrics.sh",
        )
    }
    collector_members["collectors/README.txt"] = (
        b"Install the wheel, then pass collect arguments to the wrapper for your platform.\n"
        b"Collection reads the current Wi-Fi link and probes exactly one explicit target.\n"
    )
    zip_bytes(
        RELEASE_DIR / f"{slug}-collectors.zip",
        collector_members,
    )
    zip_bytes(
        RELEASE_DIR / f"{slug}-static-demo.zip",
        {f"site/{name}": payload for name, payload in directory_members(ROOT / "site").items()},
    )
    write_checksums()

    print("Release assets:")
    for artifact in sorted(RELEASE_DIR.iterdir()):
        print(f"- {artifact.name} ({artifact.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
