#!/usr/bin/env python3
"""Dependency-light markdown guardrails for the spec repo (stdlib only).

Checks every *.md file: relative link targets exist, files end with a
newline, and no stale pre-rebrand `github.com/axonwall/` URLs remain.
External links are not fetched (no network dependency in CI).
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
STALE_RE = re.compile(r"github\.com[:/]axonwall/", re.IGNORECASE)


def main() -> int:
    errors = []
    for md in sorted(ROOT.rglob("*.md")):
        if ".git" in md.parts:
            continue
        text = md.read_text(encoding="utf-8")
        rel = md.relative_to(ROOT)
        if text and not text.endswith("\n"):
            errors.append(f"{rel}: missing trailing newline")
        for m in STALE_RE.finditer(text):
            line = text[: m.start()].count("\n") + 1
            errors.append(f"{rel}:{line}: stale pre-rebrand URL {m.group(0)!r}")
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = target.split("#", 1)[0]
            if path_part and not (md.parent / path_part).exists():
                errors.append(f"{rel}: broken relative link {target!r}")
    if errors:
        print("\n".join(errors))
        return 1
    print("markdown checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
