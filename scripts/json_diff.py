"""Diff two JSON files and report every change as a JSON path.

Recursively compares two JSON values: dicts by key, lists by index
(reporting length changes and per-index diffs), scalars by equality.
Each change is one finding with a JSON path ($.user.name,
$.items[2]), a kind (added/removed/changed), and the old and new
values. Keys listed in --ignore-keys are skipped at any depth, so
timestamps and generated ids do not drown the real changes.

Exit codes: 0 = identical, 2 = differences found, 1 = usage error.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

MISSING = object()


def _join(path: str, key: str) -> str:
    """Append a dict key to a JSON path, quoting when needed."""
    if key.isidentifier():
        return f"{path}.{key}"
    return f"{path}['{key}']"


def _type_name(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def diff_values(old, new, path: str = "$", ignore_keys: frozenset | None = None) -> list[dict]:
    """Return one finding per change between two JSON values."""
    ignore = ignore_keys or frozenset()
    findings: list[dict] = []

    if isinstance(old, dict) and isinstance(new, dict):
        for key in old:
            if key in ignore:
                continue
            child = _join(path, key)
            if key not in new:
                findings.append(
                    {"path": child, "kind": "removed", "old": old[key], "new": None}
                )
            else:
                findings.extend(diff_values(old[key], new[key], child, ignore))
        for key in new:
            if key in ignore or key in old:
                continue
            findings.append(
                {"path": _join(path, key), "kind": "added", "old": None, "new": new[key]}
            )
        return findings

    if isinstance(old, list) and isinstance(new, list):
        for index, (old_item, new_item) in enumerate(zip(old, new)):
            findings.extend(
                diff_values(old_item, new_item, f"{path}[{index}]", ignore)
            )
        if len(old) < len(new):
            for index in range(len(old), len(new)):
                findings.append(
                    {"path": f"{path}[{index}]", "kind": "added", "old": None, "new": new[index]}
                )
        elif len(new) < len(old):
            for index in range(len(new), len(old)):
                findings.append(
                    {"path": f"{path}[{index}]", "kind": "removed", "old": old[index], "new": None}
                )
        return findings

    if old != new or _type_name(old) != _type_name(new):
        findings.append({"path": path, "kind": "changed", "old": old, "new": new})
    return findings


def load_json(path: pathlib.Path) -> object:
    """Load a JSON file, raising ValueError with the file named."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ValueError(f"not a file: {path}") from None
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="json-diff",
        description="Diff two JSON files and report every change as a JSON path.",
    )
    parser.add_argument("old", help="old JSON file")
    parser.add_argument("new", help="new JSON file")
    parser.add_argument(
        "--ignore-keys",
        default="",
        help="comma-separated key names ignored at any depth, e.g. updated_at,id",
    )
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    try:
        old = load_json(pathlib.Path(args.old))
        new = load_json(pathlib.Path(args.new))
    except ValueError as exc:
        print(f"json-diff: {exc}", file=sys.stderr)
        return 1

    ignore_keys = frozenset(
        key.strip() for key in args.ignore_keys.split(",") if key.strip()
    )
    findings = diff_values(old, new, ignore_keys=ignore_keys)

    if args.format == "json":
        print(json.dumps(findings, indent=2))
    else:
        for finding in findings:
            if finding["kind"] == "added":
                print(f"+ {finding['path']}: {json.dumps(finding['new'])}")
            elif finding["kind"] == "removed":
                print(f"- {finding['path']}: {json.dumps(finding['old'])}")
            else:
                print(
                    f"~ {finding['path']}: "
                    f"{json.dumps(finding['old'])} -> {json.dumps(finding['new'])}"
                )
        if findings:
            kinds = {f["kind"] for f in findings}
            summary = ", ".join(
                f"{sum(1 for f in findings if f['kind'] == k)} {k}"
                for k in ("changed", "added", "removed")
                if k in kinds
            )
            print(f"{len(findings)} difference(s): {summary}")
        else:
            print("Identical.")
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
