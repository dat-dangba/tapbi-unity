---
name: review-code
description: 'Review C# changes in a Tapbi Unity project against the project guidelines before they are committed: plain MonoBehaviour, Find/GetComponent instead of AutoReference, allocations in Update/Tick, optional SDK modules outside their HAS_METAL_* define, direct SDK calls, Editor API outside UNITY_EDITOR, PlayerPrefs, renamed save fields without migration, DOTween without SetLink/Kill, events never unsubscribed, plus a judgment pass on correctness, architecture, save data, ads/IAP rules and performance. A static scan finds the mechanical cases; every finding is checked in the code before it is reported. Reports only, fixes on request. Use when the user runs /review-code [<task id | SPEC id | files | git base>], or asks to review / kiểm tra code / soát code trước khi commit, even without naming the skill.'
argument-hint: '[SPEC-NNN-TNN | SPEC-NNN | path ... | --staged | <git base, e.g. HEAD~3>]'
allowed-tools: Read, Bash
---

# review-code

A second pair of eyes for code written by `implement-task` or by hand. The goal is a short list of real
problems, each one checked, located and explained, not a dump of every pattern match: a review full of false
alarms gets ignored. So the scan proposes, the reviewer confirms.

**Language rule (plugin-wide):** always reply to the user in Vietnamese, whatever language the user writes in.
Code, tool names, paths and quoted tool errors stay as they are.

`$S` = this skill's base directory. Scanner (from the Unity project root):

```bash
python3 -I "$S/scripts/scan.py" --git [<base>]        # uncommitted changes (base HEAD) or changes since <base>
python3 -I "$S/scripts/scan.py" <file|folder> ...     # whole files
```

Output: `<error|warn|nit> <RULE> <file>:<line> | <message> | <code>`, then `SUMMARY …` and `SAVE_CHECK=…`.
Rules: MONO, EDITOR_API, PLAYERPREFS, FIND, GET_COMPONENT (error inside Update/Tick), ALLOC (Update/Tick only),
SDK_DIRECT, METAL_IF, NAMESPACE, PUBLIC_FIELD, TWEEN_CONTAINER, TWEEN_LINK, TWEEN_KILL, EVENT_UNSUB,
EVENT_LAMBDA, ASYNC_VOID, SAVE_DATA, SAVE_RENAME (git only), THIS. Only `Assets/_Project/**/*.cs`; files the
plugin manages (UIBuilder, AutoTest framework) are skipped.

## Scope (`$ARGUMENTS`)

| Argument | Files reviewed |
|---|---|
| none | git repo: uncommitted changes (`--git`); not a repo: ask which task, folder or files |
| `--staged` | `git diff --cached --name-only` files, scanned whole (`scan.py <files>`) |
| a git base (`HEAD~3`, a branch, a commit) | `scan.py --git <base>` |
| `SPEC-NNN-TNN` | the `.cs` files in the task's "File" table and its `## Kết quả` "File:" line |
| `SPEC-NNN` | the same for every task of the spec that is `In Progress` or `Done` |
| paths | those files / folders |

With `--git`, findings are limited to changed lines, so old code is not blamed for what this change did not
touch. Not a git repo → no SAVE_RENAME check: say so, and compare saved field names by hand if a file in
`SaveManager/Data/` changed.

## Steps

1. **Scope** → file list (table above). No `.cs` file in scope → say so and stop.
2. **Scan** with the matching command. More than ~150 findings → scan per folder.
3. **Confirm each finding** by reading the code around it. Drop false positives (a `GetComponent` inside
   `LoadComponents()` or editor-only code, a lambda in Update that is cached, a `+=` whose `-=` is in a base class,
   METAL_IF in a file the module owns). Raise or lower the severity when the context says so.
4. **Judgment pass**: read the changed hunks (`git diff` for the scope, or the files) against
   `reference/checklist.md`, group by group. Report only what you can point at (file:line) and explain.
5. **Report** (below). Change nothing.

## Report

In Vietnamese, short:
- first line: verdict — `Không có lỗi chặn` / `<n> lỗi phải sửa trước khi commit`;
- **Lỗi phải sửa** (error), **Nên sửa** (warn), **Góp ý** (nit, at most 5): each item
  `file:line` (clickable link) — what is wrong — why it matters here — the fix in one line (a short code snippet
  only when the fix is not obvious);
- findings dropped as false positives: only their count;
- what was not checked (no git → no save rename check; Play-mode behaviour → `/auto-test`).

Then one question: fix them now? (Fix only on a yes; in a task's scope, `implement-task` rules apply: stay in the
task's files, compile check after.)
