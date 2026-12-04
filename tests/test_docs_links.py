"""Every relative link of every Markdown file in the repository must point to a file that exists (README, docs, deploy)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")


def _markdown_files():
    for p in ROOT.rglob("*.md"):
        if any(part in {".git", "node_modules", ".pytest_cache", "__pycache__"} for part in p.parts):
            continue
        yield p


def test_no_relative_link_is_broken():
    broken = []
    for md in _markdown_files():
        text = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
        for m in LINK.finditer(text):
            link = m.group(1)
            if link.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = link.split("#")[0]
            if target and not (md.parent / target).resolve().exists():
                broken.append(f"{md.relative_to(ROOT)} -> {link}")
    assert broken == [], broken


def test_readme_is_short_and_has_status_run_and_links():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert len(text.split()) < 900 and "## Status" in text and "pip install" in text and "docs/status.md" in text
    assert (ROOT / "docs" / "status.md").exists() and (ROOT / "docs" / "LIVE-DEMO.md").exists()
