---
name: auto-test
description: 'Auto test tasks and specs written by write-feature-spec in a Unity project, inside the Unity Editor through Unity MCP. Writes Editor-only test scenarios (all inside #if UNITY_EDITOR) for the done criteria of each task and the acceptance criteria of the spec, runs them in Edit mode and Play mode (logic through the game''s API and cheats, UI flows by clicking buttons, Game view screenshots), then ticks the criteria that passed, records results in the task files and updates the task board. An EditorPrefs switch turns the auto test code on only while a run is going, and the real save is backed up and restored, so manual play is never affected. Use when the user runs /auto-test [SPEC-NNN-TNN | SPEC-NNN], or asks to auto test / tự test / kiểm tự động a task or a spec, even without naming the skill.'
argument-hint: <SPEC-NNN-TNN [SPEC-NNN-TNN ...] | SPEC-NNN>
allowed-tools: Read, Write, Edit, Bash, mcp__unity-mcp__Unity_ManageEditor, mcp__unity-mcp__Unity_GetConsoleLogs, mcp__unity-mcp__Unity_RunCommand, ToolSearch
---

# auto-test

Checks in the Unity Editor what `implement-task` could only leave as "cần kiểm tay": does the feature behave as
the task and the spec say, with real numbers, in a running game. The result must be trustworthy, so a criterion
is ticked only when a check ran and passed, and the test code must never leak into the game: it is Editor-only,
off unless a run is going, and leaves the real save untouched.

**Language rule (plugin-wide):** always reply to the user in Vietnamese, whatever language the user writes in.
Notes written into task files are Vietnamese too. Code, tool names, paths and quoted tool errors stay as they are.

`$S` = this skill's base directory. Project paths (from the Unity project root):

| Path | Role |
|---|---|
| `Assets/_Project/Scripts/Utils/AutoTest/AutoTestSwitch.cs` | the switch (EditorPrefs, per machine + project) + `Probe`, whole file `#if UNITY_EDITOR` |
| `Assets/_Project/Editor/AutoTest/Framework/` | runner, context, base class, menu `Tools > Auto Test`: installed from `$S/unity/`, never edited by hand |
| `Assets/_Project/Editor/AutoTest/Scenarios/SPEC-<NNN>_<Feature>/` | the scenarios this skill writes, kept for re-runs (regression) |
| `Library/AutoTest/result.txt`, `Library/AutoTest/Shots/` | last run's results and screenshots (not in git) |
| `Docs/Tasks/...`, `Docs/Specs/...` | tasks and spec (layout of `write-feature-spec`) |

Board command: `python3 -I "$S/../write-feature-spec/scripts/build_task_board.py" Docs/Tasks`

## How the switch works (what to tell the user if asked)

`AutoTestRunner.Start(...)` turns `AutoTestSwitch.Enabled` on, backs up the save files
(`persistentDataPath/SaveGame.bin*` → `Library/AutoTest/SaveBackup`), runs the scenarios, then restores the save
and turns the switch off; the last line of the result file says `save=restored switch=off`. Each Play mode
scenario runs in its own Play session with a clean save (or a copy of the real one) and
`Application.runInBackground = true` for that session only (Project Settings unchanged), so it runs while Unity
is not focused. If the Editor is closed or crashes mid-run, the next Editor session turns the switch off and
restores the save by itself. With the switch off nothing of the auto test runs: the scenarios only run inside a
run, and probes in game code check the switch. Builds never contain any of it (`#if UNITY_EDITOR`).

## Input

`$ARGUMENTS`:
- `SPEC-<NNN>-T<NN>` (one or several, or `SPEC-001-T03..T05`) → those tasks.
- `SPEC-<NNN>` → every task of the spec with code (`In Progress` or `Done`), plus the spec's acceptance criteria
  (mục 12), recorded in the spec's QA task (the task with no files, usually the last one) when it exists.
- missing or not found → run the board command, show the summary table from `Docs/Tasks/README.md`, ask which
  spec or task, and stop.

Which tasks can be tested: `In Progress` or `Done`. `Todo` (no code yet) → say "chưa code, chạy
`/implement-task <id>` trước" and skip it. `Blocked` / `Cancelled` → skip and say so. Nothing left → stop.

## Rules

- **Test code only.** Write and change only scenario files (and, rarely, a probe line: see
  `reference/scenario.md`). Never change game logic, the spec, or a task's scope. A failure is reported, not
  fixed: fixing is `implement-task`'s job.
- **Everything inside `#if UNITY_EDITOR`.** Every scenario file, every probe.
- **The switch is off when you finish**, whatever happened (step 7).
- **A tick means a check ran and passed.** Unverifiable or failed criteria stay unticked, with the reason.
- **Never change a `Done` task's status on your own**; never commit or push without the user's yes.

## Steps

Track the steps below in your task-list tool.

### 0. Unity and framework

1. Load the unity-mcp tools if deferred (ToolSearch). `Unity_ManageEditor` `GetProjectRoot` must be this
   project; otherwise (or not connected) tell the user and stop: auto test needs the Editor.
2. Install / update the framework (also on every run: the skill may have a newer version):
   ```bash
   python3 -I "$S/scripts/install.py" .
   ```
   `ERROR` → tell the user and stop. `CHANGED=1` → step 4 (compile) is needed even if no scenario changes.
3. `Unity_RunCommand` → `result.Log(AutoTestRunner.Status());` (after the compile of step 4 when the framework
   was just installed). `RUNNING …` → another run is going: stop and tell the user. `switch=ON` or
   `backup=PENDING` → a previous run did not finish: call `AutoTestRunner.Stop()` once (restores the save, turns
   the switch off) and say so.

### 1. Read

Per task: the task file, the spec sections it cites, the files in its "File" table and the code they use (public
API, cheats, screens, save data). For a spec: also spec mục 12 and the QA task. Existing scenarios of these tasks
in `Scenarios/`: read them too.

### 2. Plan the checks

List every criterion of "Tiêu chí hoàn thành" (numbered from 1 in file order) and, for a spec, every item of
mục 12 (`Spec #n`). Classify each:
- **Auto** — behaviour the Editor can show: state and numbers through the API / save / cheats (Edit mode for
  config and assets, Play mode for anything needing services), a UI flow (open, click, displayed state, texts,
  interactable), a screenshot that shows the screen opened.
- **Manual** — needs a device, real ads / IAP / push / vibration, performance on hardware, a person judging look
  and feel against the PSD, real time passing with no cheat for it.
- **Already covered** — static criteria implement-task verified (compile clean, file exists): no scenario.

### 3. Write the scenarios

Read `reference/scenario.md` first. One file per task (two when it needs Edit and Play mode, or two save setups),
one `Check` per Auto criterion, labelled `#n …` / `Spec #n …`. Update the task's existing scenario instead of
adding a parallel one. Need a value no API exposes → probe (rules in the reference), and list the game file in the
report.

### 4. Compile

`Unity_RunCommand` with `AssetDatabase.Refresh();`. While Unity recompiles, MCP calls fail with "Unity not
detected" for about 20 s: wait, then `Unity_GetConsoleLogs` with `logTypes: "error"`, `maxEntries: 20`, `includeStackTrace: false`. Fix errors in scenario files (two rounds at
most). An error from game code or the framework → stop (step 7) and report it.

### 5. Run

One `Unity_RunCommand`:
```csharp
using UnityEditor;

internal class CommandScript : IRunCommand
{
    public void Execute(ExecutionResult result)
    {
        result.Log(AutoTestRunner.Start("<ids, comma separated: task ids, or the spec id>"));
    }
}
```
- `STARTED n scenario(s): …` → wait for the end through the result file (not MCP: it drops while Play mode
  starts):
  ```bash
  python3 -I "$S/scripts/wait_result.py" Library/AutoTest/result.txt <seconds>
  ```
  `<seconds>` = about 60 per Play mode scenario + 10 per Edit mode one, at least 120; give the Bash call a
  timeout above it. It prints the whole result file.
- `NO SCENARIO` → the class names / `TaskId` do not match, or compile failed: check, fix, run again.
- `FAIL: …` / `BUSY: …` → do what it says (stop Play mode, wait for the import), then try once more.
- `TIMEOUT` from the wait script → `Unity_RunCommand` `result.Log(AutoTestRunner.Stop());`, then read the file:
  it names the scenario that hung.

Result lines: `BEGIN` / `END` per scenario; `PASS|FAIL <task> | <criterion> | <detail>`; `INFO` (a timeout
includes the game state: active scene, bootstraps); `SHOT <task> | <png>`; `ERRLOG` (an error or exception the
game logged during the scenario: one line per distinct message, at most 10 per scenario, then an `INFO … game
errors logged: <total> total, <distinct> distinct` line); last line `DONE … save=… switch=…`.

### 6. Judge

- `FAIL`: decide whether the test or the game is wrong. Re-read the criterion, the spec and the code. A wrong
  expectation, wrong object name or timing in the scenario → fix the scenario and rerun (two rounds at most). The
  game does not do what the spec says → a game bug: keep it as a failure, with expected / actual.
- `ERRLOG`: an exception from the feature's code is a bug even if every Check passed; errors from SDK stubs in the
  Editor (ads, Firebase not initialized) are noise: mention them once.
- `SHOT`: open every screenshot with Read. Say what the screen shows; a screen visibly broken (missing texts,
  overlapping, empty) is a failure. Matching the PSD in detail stays a manual criterion.
- `timeout … GameScene + services ready`: the game did not load (read the INFO state): an environment problem,
  not a criterion failure; report it.

### 7. Switch off (always, even after an error)

The last line must read `save=restored` (or `save=none`: there was no save) and `switch=off`. If it does not, or
the run did not reach `DONE`: `Unity_RunCommand` `result.Log(AutoTestRunner.Stop());`, then
`AutoTestRunner.Status()` must say `IDLE switch=off backup=none`. Still not → tell the user to use
`Tools > Auto Test > Stop Run` and to check `Tools > Auto Test > Enabled` is unchecked.

### 8. Record

Per task, in the task file:
- tick (`- [x]`) each criterion whose Checks all passed, adding ` (auto test <YYYY-MM-DD>)`; an earlier
  "(cần kiểm tay: …)" note on it is removed;
- append or replace a `## Auto test` section at the end:

  ```markdown
  ## Auto test

  > <YYYY-MM-DD> · Scenario: `Assets/_Project/Editor/AutoTest/Scenarios/<folder>/<File>.cs`

  | # | Tiêu chí | Kết quả | Ghi chú |
  |---|---|---|---|
  | 1 | <short criterion> | Đạt / Lỗi / Kiểm tay | <expected/actual, screenshot seen, why manual> |

  - Lỗi: <bugs found, or "Không">
  ```
- status: `In Progress` with every criterion now ticked → `Done`. Any failure → stays `In Progress`. A `Done` task
  with a failure → do not change it: ask the user in the report whether to set it back to `In Progress`.
- Spec run: the QA task gets the `Spec #n` results the same way (its status: `Todo` → `In Progress` once
  anything was checked; `Done` only when every item is ticked).

Run the board command.

### 9. Report and commit reminder

Short, in Vietnamese:
- per task: criteria passed / failed / manual, final status;
- each failure: criterion, expected vs actual, the likely place in the code, and that `/implement-task <id>` fixes
  it (the scenario stays to re-check);
- what the screenshots showed; probes added to game code (file, line);
- confirm the switch is off and the save restored;
- link `Docs/Tasks/README.md`.

Then the commit reminder of `implement-task` step 8 (same rules): include the scenario files, any probe, the task
files and the board; message `SPEC-<NNN>-T<NN>: auto test – <n> đạt, <m> lỗi` (or `SPEC-<NNN>: auto test – …`).
End with that one question.
