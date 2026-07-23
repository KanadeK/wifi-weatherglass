import re
from pathlib import Path

ROOT = Path(__file__).parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def test_workflows_use_only_official_versioned_actions() -> None:
    expected_majors = {
        "actions/checkout": "v7",
        "actions/setup-python": "v7",
        "actions/upload-artifact": "v7",
        "actions/configure-pages": "v6",
        "actions/upload-pages-artifact": "v5",
        "actions/deploy-pages": "v5",
    }

    for workflow in WORKFLOWS.glob("*.yml"):
        content = workflow.read_text(encoding="utf-8")
        assert "continue-on-error" not in content
        for action, version in re.findall(r"uses:\s*([^@\s]+)@([^\s]+)", content):
            assert action in expected_majors
            assert version == expected_majors[action]


def test_required_workflow_gates_are_wired() -> None:
    ci = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
    security = (WORKFLOWS / "security.yml").read_text(encoding="utf-8")
    pages = (WORKFLOWS / "pages.yml").read_text(encoding="utf-8")
    release = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")

    assert "python scripts/verify.py" in ci
    assert "scripts/capture_screenshot.py" in ci
    assert "scripts/scan_secrets.py" in security
    assert "scripts/audit_dependencies.py" in security
    assert "git diff --exit-code -- site" in pages
    assert "actions/deploy-pages@v5" in pages
    assert "scripts/package_release.py --skip-build" in release
    assert "scripts/release_check.py" in release
    assert "gh release create" in release


def test_makefile_exposes_required_cross_platform_tasks() -> None:
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")

    for target in ("verify:", "demo:", "package:", "release-check:"):
        assert target in makefile
