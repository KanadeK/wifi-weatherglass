import hashlib
from pathlib import Path
from zipfile import ZipFile

from scripts import package_release, scan_secrets


def test_release_zip_is_deterministic(tmp_path: Path) -> None:
    first = tmp_path / "first.zip"
    second = tmp_path / "second.zip"
    members = {"b.txt": b"second", "a.txt": b"first"}

    package_release.zip_bytes(first, members)
    package_release.zip_bytes(second, members)

    assert first.read_bytes() == second.read_bytes()
    with ZipFile(first) as archive:
        assert archive.namelist() == ["a.txt", "b.txt"]
        assert archive.read("a.txt") == b"first"


def test_release_demo_members_are_real_and_pseudonymous() -> None:
    members = package_release.demo_members()

    assert sorted(members) == [
        "reports/congested.json",
        "reports/congested.md",
        "reports/roaming.json",
        "reports/roaming.md",
        "reports/stable.json",
        "reports/stable.md",
    ]
    assert b'"score": 94.62' in members["reports/stable.json"]
    assert b"Synthetic Stable Lab" not in members["reports/stable.json"]


def test_checksum_manifest_matches_artifacts(
    tmp_path: Path,
    monkeypatch: object,
) -> None:
    release = tmp_path / "dist-release"
    release.mkdir()
    (release / "one.bin").write_bytes(b"one")
    (release / "two.bin").write_bytes(b"two")
    monkeypatch.setattr(package_release, "RELEASE_DIR", release)  # type: ignore[attr-defined]

    package_release.write_checksums()

    lines = (release / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    assert lines == [
        f"{hashlib.sha256(b'one').hexdigest()}  one.bin",
        f"{hashlib.sha256(b'two').hexdigest()}  two.bin",
    ]


def test_secret_patterns_match_high_confidence_examples() -> None:
    examples = {
        "GitHub token": b"ghp_" + b"A" * 40,
        "GitHub fine-grained token": b"github_pat_" + b"A" * 60,
        "AWS access key": b"AKIA" + b"A" * 16,
        "OpenAI-style key": b"sk-proj-" + b"A" * 40,
        "private key": b"-----BEGIN " + b"PRIVATE KEY-----",
    }

    for label, payload in examples.items():
        assert scan_secrets.PATTERNS[label].search(payload)
