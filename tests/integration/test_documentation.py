import re
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).parents[2]
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*]\(([^)]+)\)")


@pytest.mark.parametrize("readme_name", ["README.md", "README.zh-CN.md"])
def test_readme_has_complete_release_contract(readme_name: str) -> None:
    content = (ROOT / readme_name).read_text(encoding="utf-8")

    assert "v0.1.0" in content
    assert "docs/assets/dashboard.png" in content
    assert "wifi-weatherglass serve" in content
    assert "94.62" in content
    assert "52.48" in content
    assert "16.59" in content
    assert "MIT" in content
    assert "CI" in content


def test_chinese_readme_is_valid_utf8_chinese() -> None:
    content = (ROOT / "README.zh-CN.md").read_text(encoding="utf-8")

    assert "无线天气" in content
    assert "隐私与安全" in content
    assert "\ufffd" not in content


def test_local_markdown_links_resolve() -> None:
    documents = [
        ROOT / "README.md",
        ROOT / "README.zh-CN.md",
        *sorted((ROOT / "docs").glob("*.md")),
    ]
    missing: list[str] = []
    for document in documents:
        content = document.read_text(encoding="utf-8")
        for target in MARKDOWN_LINK.findall(content):
            target = target.strip().split(maxsplit=1)[0]
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            relative = unquote(target.split("#", maxsplit=1)[0])
            if relative and not (document.parent / relative).resolve().exists():
                missing.append(f"{document.relative_to(ROOT)} -> {relative}")

    assert missing == []
