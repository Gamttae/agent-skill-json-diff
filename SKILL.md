---
name: json-diff
description: Diff two JSON files and report every change as a JSON path (added, removed, changed), so API responses and config files can be compared exactly, with --ignore-keys for timestamps and generated ids. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use when comparing two API responses, checking what a deploy changed in a config, reviewing a data migration, or debugging why two payloads differ.
---

# JSON diff

Two JSON files can look the same and differ in one nested value.
Eyeballing them misses it. This skill diffs them exactly: every
change reported as a JSON path, one per line, so you can see what
changed, what appeared, and what disappeared.

## When to use it

- Comparing two API responses.
- Checking what a deploy changed in a config file.
- Reviewing a data migration.
- Debugging why two payloads differ.

## How it works

### 1. Diff the two files

```bash
python scripts/json_diff.py old.json new.json
```

Output:

```
~ $.user.name: "a" -> "b"
+ $.user.email: "b@example.com"
- $.items[2]: 3
3 difference(s): 1 changed, 1 added, 1 removed
```

Each finding carries a JSON path (`$.user.name`, `$.items[2]`), a
kind (`added` / `removed` / `changed`), and the old and new values.
Dicts are compared by key, lists by index (length changes and
per-index diffs are both reported), scalars by equality — including
type changes, so `"1"` to `1` and `true` to `1` both show up as
changes.

Exit codes: `0` identical, `2` differences found, `1` usage error
(missing file or invalid JSON — the error names the file).
`--format json` prints the findings as JSON.

### 2. Read the changed paths first, then added and removed

Changed paths are the ones that usually matter: a value moved when
it should not have. Added paths are new data. Removed paths are
the ones people miss — something that used to be there is gone.

### 3. Re-run with --ignore-keys for timestamps and ids

```bash
python scripts/json_diff.py old.json new.json --ignore-keys updated_at,id
```

Ignored keys are skipped at any depth. Timestamps and generated ids
change on every run and say nothing about the data — ignore them so
the real changes stand out. Never ignore a key that carries real
data just to make the diff empty.

### 4. Decide if the change is expected

For each remaining finding, answer in one line: did you mean to
change this path? If every finding is expected, the diff is done.
If one is not, that is the bug.

## The five diff questions

The tool lists what changed. These questions say whether it matters.
Answer each in one line:

1. **Which paths changed, and are they the ones you meant to change?**
2. **Did anything disappear?** A removed path is the change people
   miss.
3. **Did a type change?** `"1"` to `1` breaks code that trusted the
   old type.
4. **Is the change in the data or in the shape?** New values are
   one thing; a renamed key or a reshaped list is another.
5. **Would you have caught this by reading it?** If not, the diff
   did its job.

## Rules

- A diff is read path by path, not eyeballed. Read the output, all
  of it.
- Timestamps and generated ids are ignored, never the real data.
- Identical means identical — an empty diff is a result, not a
  failure. Say "identical" and move on.
- A type change is a change. `"1"` is not `1`.
- List order matters: the diff compares by index, so a reordered
  list shows up as changed items. If order does not matter, sort
  both lists before diffing.

## Scripts

- `scripts/json_diff.py` -- stdlib-only JSON differ (`json` only),
  `--ignore-keys`, `--format json`, exit `0`/`2`/`1`.

Runs on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus one standalone script, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/json-diff/`
- **Codex:** copy it to `~/.codex/skills/json-diff/`
- **Gemini CLI:** copy it to `~/.gemini/skills/json-diff/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the script in a terminal.
