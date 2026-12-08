---
name: implement-task
description: 'Implement tasks written by write-feature-spec (Docs/Tasks/SPEC-NNN_<Feature>/SPEC-NNN-TNN_*.md) in a Unity project: one task, several tasks, or every task of a spec, in dependency order, stopping at the first problem. Refuses to start while the requested tasks or the tasks they depend on are Blocked, and asks the user to unblock them first. Reads only the task, the spec sections it points to and the project guidelines, stays inside the task''s scope, checks the console compiles through Unity MCP, ticks the done criteria it could verify, updates the task status and the task board, then reminds the user to commit with a proposed message. Use when the user runs /implement-task <SPEC-NNN-TNN | SPEC-NNN>, or asks to do / implement / code a task or a spec ("làm task", "code SPEC-001", "làm tiếp task"), even without naming the skill.'
argument-hint: <SPEC-NNN-TNN [SPEC-NNN-TNN ...] | SPEC-NNN>
allowed-tools: Read, Write, Edit, Bash, mcp__unity-mcp__Unity_ManageEditor, mcp__unity-mcp__Unity_GetConsoleLogs, mcp__unity-mcp__Unity_RunCommand, ToolSearch
---

# implement-task

Turns tasks into code, one at a time, so that a task marked `Done` can be trusted: it was built inside its
scope, the project compiles, and every done criterion was actually checked. Tasks build on each other, so a
problem left behind in one breaks the ones after it: when something goes wrong, stop and report rather than
push on.

**Language rule (plugin-wide):** always reply to the user in Vietnamese, whatever language the user writes in.
Notes written into task files are Vietnamese too. Code, tool names, paths and quoted tool errors stay as they are.

Files (from the project root, layout of `write-feature-spec`):

| Path | Role |
|---|---|
| `Docs/Tasks/SPEC-<NNN>_<Feature>/SPEC-<NNN>-T<NN>_<Name>.md` | the task: scope, files, done criteria, `Trạng thái:` line |
| `Docs/Tasks/SPEC-<NNN>_<Feature>/README.md` | the spec's task index: order and dependencies |
| `Docs/Specs/SPEC-<NNN>_<Feature>.md` | the spec the task points to (`mục x.y`) |
| `Docs/Tasks/README.md` | task board, generated: never edit by hand |

Board command (`$S` = this skill's base directory; the script belongs to `write-feature-spec`):

```bash
python3 -I "$S/../write-feature-spec/scripts/build_task_board.py" Docs/Tasks
```

## Input

`$ARGUMENTS`:
- `SPEC-<NNN>-T<NN>` → that task only.
- several task ids (`SPEC-001-T03 SPEC-001-T04`, or `SPEC-001-T03..T05`) → batch over those tasks.
- `SPEC-<NNN>` → batch over every task of that spec that is not `Done` or `Cancelled`.
- missing or not found → run the board command, show the spec summary table from `Docs/Tasks/README.md`, ask
  which spec or task, and stop.

## Rules

- **The task file is the contract.** Build what its "Làm" list and "File" table say, nothing from its
  "Không làm" list. Read only the spec sections it cites (find them by heading), plus whatever existing code
  those sections name. Re-read the task file before starting it, even in a batch: never work from memory of
  an earlier task.
- **Project guidelines win on how; the spec wins on what.** Follow CLAUDE.md and the instruction files it
  loads for every line of code. Where the spec marks an assumption ⚠️ (Qn), implement its "Đề xuất tạm" and
  name the Qn in the report.
- **Never edit the spec**, and never change another task's file except to add a new task (below). If the spec
  is wrong or contradicts the code, stop and report it: the spec's owner decides, and `/update-spec` applies the
  decision.
- **Out-of-scope work** found while building (a bug elsewhere, a missing piece no task covers): do not do it.
  Write it as a new task in the same folder with the next free id (format: `write-feature-spec`'s
  `reference/task-template.md`), add its row to the spec's index, and mention it in the report. A small edit
  the task needs to an unlisted file (a `.meta`, one registration line) is fine: list it in the task's result.
- **Never mark `Done` what was not verified.** A criterion you could not check stays unticked with the reason.
- **Never commit or push on your own, never delete assets without asking**: the user reviews the change
  first. Every run ends with a commit reminder (step 8); commit only after the user says yes.

## Blocked gate (before any work)

A `Blocked` task waits for something outside its spec; building it, or anything that depends on it, would mean
guessing at code that does not exist yet. So nothing starts while the request touches a blocked task.

1. **Scope**: the task(s) requested (for `SPEC-<NNN>`: every task not `Done` or `Cancelled`), plus every task
   they depend on, directly or through other tasks ("Phụ thuộc" lines, followed to the end).
2. **Check**: list every task in that scope whose status is `Blocked`. None → go on to step 0.
3. **Any blocked → do no work.** Change no code and no status. Tell the user, per blocked task: its id, name,
   what it waits for (its `Blocked: …` text), whether it was requested or is a dependency (and of which
   requested task), and whether that thing now seems to exist in the code (search the code for the event,
   class or screen it names; say what you found, or "chưa thấy"). Then ask them to unblock.
4. **Unblocking** happens only on the user's word, per task: either they confirm it can go on (set
   `Trạng thái:` to `Todo`, or `In Progress` if its "Kết quả" shows work already started), or they drop it
   (`Cancelled`). Run the board command, then run the gate again from 1 on the same request. Never unblock a
   task on your own, even when the thing it waits for appears to exist.

Also stop before any work, and say why, when a requested task is `Done` or `Cancelled`, or depends on a task
that is `Cancelled` (the user decides whether the dependency still matters).

## Picking tasks (batch mode)

The gate has passed, so no task in scope is `Blocked`. Walk the tasks in scope in id order and take a task
when all of these hold:
- status `Todo`, or `In Progress` (resume it: read its "Kết quả" section first, see step 6);
- every task in its "Phụ thuộc" line is `Done` (re-check after each task: finishing one can unlock the next);
- its "File" section lists files (a task with no files, such as a QA pass on devices, is manual: skip it
  and say so).

When no task can be taken, the batch ends.

## Steps

Track the tasks you are doing in your task-list tool (one item per task).

### 0. Check Unity, once per run (after the Blocked gate)

The project compiles in the Unity Editor, reached through the unity-mcp server (load its tools with
ToolSearch if they are deferred; under another prefix, use the tool whose name ends the same). Call
`Unity_ManageEditor` with `GetProjectRoot` and compare it with this project's root: another Unity project may
be the one connected.

- Same project → go on.
- Not connected or another project → tell the user, and ask whether to continue without a compile check.
  Without it, no task can reach `Done` (they stay `In Progress` with "chưa kiểm compile").

### 1. Pick and read

Pick the task (input or "Picking tasks"). A single task whose dependency is not `Done` yet (but not
blocked: the gate already checked that) → stop and name the tasks to do first (`/implement-task` with their
ids). Read the task, the cited spec sections, the existing files in its "File" table, and the code those
reference.

### 2. Start

Set the task's `Trạng thái:` to `In Progress` (keep the rest of that line) and run the board command.

### 3. Build

Write the code and assets the task lists. For Unity objects (scene objects, prefabs, ScriptableObject
assets) use Unity MCP, and after adding serialized references, sync Auto-References as the project rules
say.

A screen (a task with a `Nguồn UI` line, or one that creates a `Prefabs/UI/<UIName>.prefab`): look in
`Docs/PSD/` at build time, not only at the task's line (a PSD may have been added since the task was
written): `<UIName>.psd`, or the file the line names.
- **PSD found** → build the prefab with the `create-ui` skill of this plugin
  (`/create-ui Docs/PSD/<File>.psd`, with `--name <UIName>` when the file has another name), first, so the
  prefab and the `<UIName>` screen script exist; then write the screen's logic into that script and wire its
  references. Follow `create-ui`'s own rules: if it stops (a font is missing, the prefab exists and it asks
  whether to replace), pass its question to the user and stop this task there.
- **No PSD** → build the screen script and a plain working prefab (TMP texts, buttons and layout the logic
  needs, project sprites where obvious) so the flow can be tested. Leave "prefab dựng từ PSD" unticked
  ("chờ `Docs/PSD/<UIName>.psd`"): the task stays `In Progress`. Run the task again once the PSD is there:
  `create-ui` rebuilds the prefab (it asks before replacing) and the logic is re-wired.

### 4. Compile

Make Unity import the changes (`Unity_RunCommand` with `AssetDatabase.Refresh();`). While it recompiles, MCP
calls fail with "Unity not detected" for about 20 s: wait, then read errors with
`Unity_GetConsoleLogs` with `logTypes: "error"`, `maxEntries: 20`, `includeStackTrace: false` (add `"warning"` to `logTypes` when checking for new warnings).
Fix errors and warnings that come from this task's files, then check again. An error you cannot fix after two
rounds, or one coming from code outside the task: stop (step 6, then end the run).

Then scan the task's `.cs` files for project-rule violations (scanner of the `review-code` skill):

```bash
python3 -I "$S/../review-code/scripts/scan.py" <the task's .cs files>
```

Read each `error` finding in the code: a real one in this task's code is fixed now (then compile again); a false
positive is ignored. `warn` findings in this task's code are fixed when the fix stays inside the task, otherwise
listed under "Ghi chú" of the result.

### 5. Check the done criteria

Go through "Tiêu chí hoàn thành" one by one and tick (`- [x]`) only what you verified: by reading the code,
by the compile check, or by running it through Unity MCP when that is cheap (a ContextMenu, a static call).
Criteria that need Play mode on a device, or a person looking at the screen, stay unticked with
"(cần kiểm tay: <how>)". Behaviour that only needs Play mode in the Editor is left to `/auto-test` (it ticks what
passes): do not write test code here.

### 6. Record and set status

Append (or update) a `## Kết quả` section at the end of the task file:

```markdown
## Kết quả

> <YYYY-MM-DD>

- File: <created / changed files, including unlisted ones>
- Chưa kiểm: <criteria left unticked and why, or "Không">
- Ghi chú: <decisions worth knowing, Qn relied on, new tasks added, or "Không">
```

Status: `Done` only when every criterion is ticked. Otherwise keep `In Progress`. If it cannot go on because
of something outside the task, set `Blocked: <what it waits for>`. Run the board command.

### 7. Next or stop

Single task → report. Batch → back to step 1 with the next task, unless one of these happened, in which case
stop the batch and report:
- a compile error you could not fix, or one from outside the task;
- a criterion failed (not merely unverifiable: it was checked and it is wrong);
- the task needs a decision outside its scope, or contradicts the spec or the code;
- the task ended `Blocked`.

A task left `In Progress` only because some criteria need a manual check does not stop the batch, unless a
later task depends on it (then that later task is not available and the batch moves past it).

### 8. Remind to commit

At the end of the run (after the last task of a batch, not between tasks), check git once:

```bash
git rev-parse --is-inside-work-tree 2>/dev/null && git status --short
```

- **Git repo with changes** → in the report, list the changed files and propose a commit message, then ask
  whether to commit. Message: first line `SPEC-<NNN>-T<NN>: <task name>`; for several tasks
  `SPEC-<NNN>: T01, T02, T03 – <short summary>`, with one body line per task (`T01 <name> – <status>`).
  Prefer one commit per task when the tasks touched separate files; propose that split when it applies.
  Include the task files and the board in the commit (their status changed with the code). On a yes, commit
  exactly those files (`git add <files>`, never `git add -A`), with the attribution lines your
  instructions require; never push unless asked.
- **Git repo, nothing changed** → no reminder.
- **Not a git repo** → say the change is not under version control and suggest `git init` before going on
  (do not run it).

A task still `In Progress` can be committed too (the work so far is safe), but say so in the message
(`– In Progress`).

## Report

Short, in Vietnamese:
- per task: id, final status, files touched, criteria left for a manual check;
- why the run stopped (finished, nothing left to take, or the problem met), and what the user should do;
- open questions (Qn) the code relies on, new tasks added;
- link to `Docs/Tasks/README.md` and the next task that can be taken;
- when criteria are left "cần kiểm tay", suggest `/auto-test <ids>` to check those the Editor can run;
- last, the commit reminder from step 8 as one question (proposed message in a code block).

Do not paste code. Suggest reviewing the changes before committing when several tasks were done
(`/review-code SPEC-<NNN>` or `/review-code` on the uncommitted changes).
