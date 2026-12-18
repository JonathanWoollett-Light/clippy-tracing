#!/usr/bin/env python3
"""Run cargo-deny, failing only on errors a change adds.

    python scripts/deny_diff.py BASE_DIR

Runs `cargo deny check` here and in BASE_DIR, a checkout of the commit the
change is based on, and exits non-zero only if this checkout has an error the
base doesn't: a dependency update that brings in a yanked crate, an advisory
or a disallowed licence, say. Errors the base has already, most often an
advisory or a yank published since, are listed but don't fail: they aren't
the change's doing, and a release waits for them to be fixed instead (CI runs
the full check on release pull requests, and release-plz.yml before it
publishes). Dependabot's daily update brings the fix.

An error is identified by its kind (`yanked`, `vulnerability`, ...), its
advisory, if any, and the crates it names with their versions.

Needs cargo-deny and the standard library.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

Key = tuple[str, str, tuple[str, ...]]


def errors(directory: Path) -> dict[Key, str] | None:
    """cargo-deny's errors in `directory`, each with its message, or None if
    cargo-deny couldn't check it (a broken deny.toml, say)."""
    run = subprocess.run(
        ["cargo", "deny", "--format", "json", "check"],
        cwd=directory,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    found: dict[Key, str] = {}
    summarised = False
    for line in run.stderr.splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if entry.get("type") == "summary":
            summarised = True
        fields = entry.get("fields", {})
        if entry.get("type") != "diagnostic" or fields.get("severity") != "error":
            continue
        advisory = (fields.get("advisory") or {}).get("id", "")
        spans = tuple(sorted(label.get("span", "") for label in fields.get("labels", [])))
        crates = ", ".join(" ".join(span.split()[:2]) for span in spans)
        found[(fields.get("code", ""), advisory, spans)] = f"{fields.get('message', '')} ({crates})"
    if not summarised:
        print(run.stderr, file=sys.stderr)
        return None
    return found


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    head = errors(REPO)
    if head is None:
        print("cargo-deny couldn't check this checkout", file=sys.stderr)
        return 2
    base = errors(Path(sys.argv[1]))
    if base is None:
        print("cargo-deny couldn't check the base, so every error counts as new", file=sys.stderr)
        base = {}
    new = {key: message for key, message in head.items() if key not in base}
    known = {key: message for key, message in head.items() if key in base}
    if known:
        print(f"{len(known)} cargo-deny error(s) the base has too, which hold back releases until fixed:")
        for message in known.values():
            print(f"- {message}")
    if new:
        print(f"{len(new)} cargo-deny error(s) this change adds:", file=sys.stderr)
        for message in new.values():
            print(f"- {message}", file=sys.stderr)
        print("Run `cargo deny check` for the details.", file=sys.stderr)
        return 1
    print("This change adds no cargo-deny errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
