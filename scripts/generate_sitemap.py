#!/usr/bin/env python3
"""Regenerate sitemap.xml from the pages actually present in the repo.

Only directory-style pages (``<dir>/index.html``) are listed. The bare
``people/<name>.html`` files are meta-refresh redirect stubs, so including them
would advertise two URLs for one profile.

``lastmod`` comes from the file's last commit date rather than its mtime, which
would otherwise be "now" for every file on a fresh CI checkout.
"""

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

BASE = "https://nus-nadia.github.io"

# Directories that exist in the repo but are deliberately not advertised.
#   individual_profile_template — scaffolding, not a real person
#   jobs                        — currently commented out of the site nav
EXCLUDE_DIRS = {
    "people/individual_profile_template",
    "jobs",
}

# Hand-tuned priorities; anything unlisted falls back to DEFAULT_PRIORITY.
PRIORITY = {
    "/": ("1.0", "monthly"),
    "/publications/": ("0.9", "weekly"),   # the fetcher updates this weekly
    "/people/": ("0.8", "monthly"),
    "/about/": ("0.8", "yearly"),
    "/outreach/": ("0.7", "monthly"),
}
DEFAULT_PRIORITY = ("0.6", "yearly")


def last_commit_date(path: Path, root: Path) -> str:
    """ISO date of the file's most recent commit, or today if it has none."""
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cI", "--", str(path)],
            cwd=root, capture_output=True, text=True, check=True,
        ).stdout.strip()
        if out:
            return out[:10]
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def discover(root: Path) -> list[tuple[str, str]]:
    """Every published page, as (url_path, lastmod), homepage first."""
    pages: list[tuple[str, str]] = []

    root_index = root / "index.html"
    if root_index.exists():
        pages.append(("/", last_commit_date(root_index, root)))

    for index in sorted(root.glob("*/index.html")) + sorted(root.glob("*/*/index.html")):
        rel = index.parent.relative_to(root).as_posix()
        if rel in EXCLUDE_DIRS or any(rel.startswith(f"{d}/") for d in EXCLUDE_DIRS):
            continue
        if rel.startswith((".", "scripts", "node_modules")):
            continue
        pages.append((f"/{rel}/", last_commit_date(index, root)))

    return pages


def build(pages: list[tuple[str, str]]) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, lastmod in pages:
        priority, changefreq = PRIORITY.get(path, DEFAULT_PRIORITY)
        lines += [
            "  <url>",
            f"    <loc>{escape(BASE + path)}</loc>",
            f"    <lastmod>{lastmod}</lastmod>",
            f"    <changefreq>{changefreq}</changefreq>",
            f"    <priority>{priority}</priority>",
            "  </url>",
        ]
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    pages = discover(root)
    xml = build(pages)
    target = root / "sitemap.xml"

    if "--check" in sys.argv:
        current = target.read_text() if target.exists() else ""
        if current != xml:
            print("sitemap.xml is out of date; run scripts/generate_sitemap.py")
            return 1
        print(f"sitemap.xml is up to date ({len(pages)} URLs)")
        return 0

    target.write_text(xml)
    print(f"Wrote {target.relative_to(root)} with {len(pages)} URLs:")
    for path, lastmod in pages:
        print(f"  {lastmod}  {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
