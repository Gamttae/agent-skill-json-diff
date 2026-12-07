"""Tests for json-diff: paths, kinds, lists, ignore-keys, CLI."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from json_diff import diff_values, load_json  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def write(tmp_path, name, content):
    path = tmp_path / name
    path.write_text(content if isinstance(content, str) else json.dumps(content))
    return path


def paths(findings):
    return sorted(f["path"] for f in findings)


def test_identical_values_no_findings():
    assert diff_values({"a": 1, "b": [1, 2]}, {"a": 1, "b": [1, 2]}) == []


def test_added_key():
    findings = diff_values({"a": 1}, {"a": 1, "b": 2})
    assert findings == [{"path": "$.b", "kind": "added", "old": None, "new": 2}]


def test_removed_key():
    findings = diff_values({"a": 1, "b": 2}, {"a": 1})
    assert findings == [{"path": "$.b", "kind": "removed", "old": 2, "new": None}]


def test_changed_scalar():
    findings = diff_values({"a": 1}, {"a": 2})
    assert findings == [{"path": "$.a", "kind": "changed", "old": 1, "new": 2}]


def test_nested_path():
    findings = diff_values({"user": {"name": "a"}}, {"user": {"name": "b"}})
    assert findings[0]["path"] == "$.user.name"
    assert findings[0]["kind"] == "changed"


def test_non_identifier_key_is_quoted():
    findings = diff_values({"user-name": 1}, {"user-name": 2})
    assert findings[0]["path"] == "$['user-name']"


def test_list_index_diff():
    findings = diff_values({"items": [1, 2, 3]}, {"items": [1, 9, 3]})
    assert findings == [{"path": "$.items[1]", "kind": "changed", "old": 2, "new": 9}]


def test_list_grew():
    findings = diff_values([1], [1, 2])
    assert findings == [{"path": "$[1]", "kind": "added", "old": None, "new": 2}]


def test_list_shrank():
    findings = diff_values([1, 2], [1])
    assert findings == [{"path": "$[1]", "kind": "removed", "old": 2, "new": None}]


def test_list_of_objects_diff():
    findings = diff_values(
        {"items": [{"id": 1, "v": "a"}]}, {"items": [{"id": 1, "v": "b"}]}
    )
    assert paths(findings) == ["$.items[0].v"]


def test_type_change_string_to_number():
    findings = diff_values({"a": "1"}, {"a": 1})
    assert findings[0]["kind"] == "changed"
    assert findings[0]["old"] == "1"
    assert findings[0]["new"] == 1


def test_type_change_bool_to_number():
    findings = diff_values({"a": True}, {"a": 1})
    assert findings[0]["kind"] == "changed"


def test_null_to_value():
    findings = diff_values({"a": None}, {"a": "x"})
    assert findings[0]["kind"] == "changed"


def test_ignore_keys_at_nested_depth():
    old = {"updated_at": "t1", "user": {"updated_at": "t1", "name": "a"}}
    new = {"updated_at": "t2", "user": {"updated_at": "t2", "name": "a"}}
    assert diff_values(old, new, ignore_keys=frozenset({"updated_at"})) == []


def test_ignore_keys_leaves_other_changes():
    findings = diff_values(
        {"id": 1, "name": "a"}, {"id": 2, "name": "b"}, ignore_keys=frozenset({"id"})
    )
    assert paths(findings) == ["$.name"]


def test_ignore_keys_do_not_apply_to_values():
    findings = diff_values({"a": "updated_at"}, {"a": "other"})
    assert findings[0]["kind"] == "changed"


def test_root_scalar_diff():
    findings = diff_values(1, 2)
    assert findings == [{"path": "$", "kind": "changed", "old": 1, "new": 2}]


def test_load_json_missing_file(tmp_path):
    import pytest

    with pytest.raises(ValueError, match="not a file"):
        load_json(tmp_path / "nope.json")


def test_load_json_invalid_json(tmp_path):
    import pytest

    bad = write(tmp_path, "bad.json", "{not json")
    with pytest.raises(ValueError, match="invalid JSON in .*bad.json"):
        load_json(bad)


def test_cli_identical_exits_zero(tmp_path):
    old = write(tmp_path, "old.json", {"a": 1})
    new = write(tmp_path, "new.json", {"a": 1})
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "json_diff.py"), str(old), str(new)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "Identical." in result.stdout


def test_cli_differences_exit_two(tmp_path):
    old = write(tmp_path, "old.json", {"a": 1, "b": 2})
    new = write(tmp_path, "new.json", {"a": 1, "b": 3, "c": 4})
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "json_diff.py"), str(old), str(new)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "~ $.b: 2 -> 3" in result.stdout
    assert "+ $.c: 4" in result.stdout
    assert "2 difference(s)" in result.stdout


def test_cli_ignore_keys(tmp_path):
    old = write(tmp_path, "old.json", {"updated_at": "t1", "a": 1})
    new = write(tmp_path, "new.json", {"updated_at": "t2", "a": 1})
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "json_diff.py"),
            str(old),
            str(new),
            "--ignore-keys",
            "updated_at",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0


def test_cli_json_output(tmp_path):
    old = write(tmp_path, "old.json", {"a": 1})
    new = write(tmp_path, "new.json", {"a": 2})
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "json_diff.py"),
            str(old),
            str(new),
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    assert data == [{"path": "$.a", "kind": "changed", "old": 1, "new": 2}]


def test_cli_missing_file_exits_one(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "json_diff.py"), str(tmp_path / "nope.json"), str(tmp_path / "x.json")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "not a file" in result.stderr


def test_cli_invalid_json_exits_one(tmp_path):
    bad = write(tmp_path, "bad.json", "{oops")
    good = write(tmp_path, "good.json", {})
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "json_diff.py"), str(bad), str(good)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "bad.json" in result.stderr
