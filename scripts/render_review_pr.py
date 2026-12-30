#!/usr/bin/env python3
"""Render the review pull request body from one or more entry files.

Usage: python scripts/render_review_pr.py staged_publications/uncertain.json [MORE.json ...]
"""

import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2

    records = [
        record
        for path in sys.argv[1:]
        for record in json.loads(Path(path).read_text(encoding="utf-8"))
    ]

    print(
        "These publications were found automatically but did **not** meet the bar "
        "for committing straight to `main`. Check each one, fix the tags if needed, "
        "then merge."
    )
    print()

    for record in records:
        review = record.get("_review")
        print(f"- **{record['title']}**")
        print(f"  - {record['authors']} ({record['year']}). {record['publication_info']}")
        print(f"  - Tags: {', '.join(record['tags']) or '—'}")
        if not review:
            # Recovered from the review branch, which does not store the reasons.
            print("  - Found by an earlier run")
            continue
        print(
            f"  - Matched member: {review.get('matched_member', '?')} "
            f"(source: {review.get('source', '?')})"
        )
        print(f"  - Needs review because: {'; '.join(review.get('reasons', [])) or '—'}")

    print()
    print(
        "Anything tagged `Uncategorized` needs a real tag from the vocabulary in "
        "`publications/tags-map.json`. To reject a paper, delete its entry and add its "
        "DOI or arXiv ID to `ignore` in `publications/authors.json`, both on this "
        "branch. Without that, a later run will find it again."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
