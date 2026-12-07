# agent-skill-json-diff

A portable agent skill for diffing two JSON files and reporting every
change as a JSON path (added, removed, changed), so API responses
and config files can be compared exactly, with `--ignore-keys` for
timestamps and generated ids. It works in Claude Code, Codex, and
Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted
playbook.

Two JSON files can look the same and differ in one nested value.
Eyeballing them misses it.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-json-diff.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/json-diff` |
| Codex | `~/.codex/skills/json-diff` |
| Gemini CLI | `~/.gemini/skills/json-diff` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tool.

## Use the script directly

No Claude needed — the script is plain Python 3.9+, zero dependencies.

```bash
python scripts/json_diff.py old.json new.json
python scripts/json_diff.py old.json new.json --ignore-keys updated_at,id
python scripts/json_diff.py old.json new.json --format json
```

It prints one line per change:

```
~ $.user.name: "a" -> "b"
+ $.user.email: "b@example.com"
- $.items[2]: 3
3 difference(s): 1 changed, 1 added, 1 removed
```

Exit codes: `0` identical, `2` differences found, `1` usage error.

## What it catches that eyeballing misses

- A value changed deep inside a nested object (`$.user.address.city`).
- A key that disappeared.
- A type change: `"1"` to `1`, `true` to `1`.
- A list item that moved or vanished, reported by index.

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 25 tests
```

## License

MIT
