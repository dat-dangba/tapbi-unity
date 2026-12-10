# tapbi-unity

Tapbi Unity tools for Claude Code: project setup, UI from Figma/PSD/PNG, and a feature pipeline from GDD to
tested code.

Repository: <https://github.com/dat-dangba/tapbi-unity>

## Requirements

- Claude Code with the `unity-mcp` server connected to the Unity Editor (check with `/check-unity-mcp`).
- Python 3 on the machine (scripts and hooks use the standard library only; `create-ui` builds its own venv).
- A Unity project made from the Tapbi template (Metal packages, `Assets/_Project/` layout).

## Feature workflow

```
Docs/GDD/<Feature>.html ── /write-feature-spec ──> Docs/Specs/SPEC-NNN_<Feature>.md + Docs/Tasks/ (board)
                                                        │
              GD answers / rule change / new GDD ── /update-spec (spec, tasks, rework tasks)
                                                        │
Docs/PSD/<UIName>.psd ── /create-ui ──┐                 ▼
                                      └──────── /implement-task SPEC-NNN[-TNN]
                                                        │
                                       /review-code ◄───┤ (before commit)
                                                        ▼
                                                 /auto-test SPEC-NNN[-TNN]
```

`/setup-unity-instructions` creates the `Docs/` folders (`GDD`, `PSD`, `Specs`, `Tasks`) and the project
instruction files; `/setup-scene` creates the Bootstrap / Game scenes. The task board `Docs/Tasks/README.md` shows
every task's status and each spec's progress.

## Skills

- `/check-unity-mcp`: one cheap read-only call (`Unity_ManageScene` GetActive) to check that the `unity-mcp` server reaches the open Unity Editor. Replies with OK + scene name, or the error + a fix.
- `/setup-unity-instructions`: copies the instruction template (`CLAUDE.md`, `Assets/AssistantCustomInstructions.txt` + `_VI.txt`, `.editorconfig`, `Assets/ScriptTemplates/`) into the current Unity project. Fills in project name and Unity/URP versions, removes the "reusable template" line, keeps the SDK list and facades. Dry run first, asks before overwriting any existing file, never copies template `.meta`. Creates the docs folders `Docs/GDD`, `Docs/PSD`, `Docs/Specs`, `Docs/Tasks` when missing (used by `/write-feature-spec`, `/implement-task`, `/create-ui`; a new one gets a `.gitkeep`). Then links `Assets/AssistantCustomInstructions.txt` as the Unity AI Assistant Custom Instructions file (`CustomInstructionsGUID` in `ProjectSettings/Packages/com.unity.ai.assistant/Settings.json`; asks before replacing a link to another file); if Unity has the project open, one `Unity_RunCommand` reloads scripts so the Assistant picks it up. Template lives in `skills/setup-unity-instructions/template/`; logic in `setup.sh`.
- `/setup-scene`: one `Unity_RunCommand` call (in-memory C#, no domain reload) that creates `Assets/_Project/Scenes/BootstrapScene.unity` + `GameScene.unity` only if missing (same path as menu `Assets/Create/Scene/Scene`, without its rename step), sets Build Settings (BootstrapScene = 0, GameScene = 1), adds a `Main Camera` matching the project (2D = orthographic, 3D = perspective, URP camera data) only to a scene that still has no camera, adds `Canvas` (Screen Space - Camera, 1080x1920, match height; LoadingUI in BootstrapScene, UICanvas + Toast in GameScene) and `EventSystem` (InputSystemUIInputModule) where missing, runs `Metal/Bootstrap/Setup Sdk Bootstrap In BootstrapScene` + `Setup Game Bootstrap In BootstrapScene` in BootstrapScene and `Setup Game Bootstrap In GameScene` in GameScene, then saves. Idempotent: a menu is skipped when its root object (`SdkBootstrap` / `GameBootstrap`) already exists. Stops if a scene has unsaved changes or Play Mode is on.
- `/create-ui <figma link | file.psd | file.png>`: builds a uGUI screen as a prefab in `Assets/_Project/Prefabs/UI` from a Figma frame, a PSD or a flat PNG mockup, reusing project sprites and TMP fonts, then attaches its `BaseUI` screen script (the existing class, or a new `Assets/_Project/Scripts/UI/<Name>/<Name>.cs`) and syncs its Auto-References. Checks fonts first, asks before overwriting an existing prefab. First run creates a Python venv in `~/.cache/datdb-uienv` and installs `UIBuilder.cs` into `Assets/_Project/Editor/`. Needs Python 3.9+, the unity-mcp server, and for Figma sources the self-hosted figma-local MCP (free: the Claude MCP Bridge plugin open on that file in Figma Desktop; asks you to open it when it isn't) or, as a fallback you choose, the official Figma connector.
- `/write-feature-spec <path/to/Feature.html | feature name | path/to/SPEC-NNN_Feature.md | board>`: writes a Vietnamese technical spec `Docs/Specs/SPEC-<NNN>_<FeatureName>.md` for one feature from its GDD in `Docs/GDD/` (Google Sheets HTML export), then splits it into tasks in `Docs/Tasks/SPEC-<NNN>_<FeatureName>/` (`README.md` index + one `SPEC-<NNN>-T<NN>_<ShortName>.md` per task), and rebuilds the task board `Docs/Tasks/README.md` (progress per spec + ID, name, description, status of every task) with `scripts/build_task_board.py`; task files are the only place a status is edited, the board and each index (status column, `Tổng` line, "Blocked bởi phụ thuộc ngoài" table) are regenerated from them, and the board is not rewritten when only its date would change (`/write-feature-spec board` rebuilds the board alone). Spec ids are project-wide and sequential (reused when the same feature is rewritten); task ids are never renumbered, dropped tasks become `Cancelled`. Given an existing spec `.md`, it only (re)splits the tasks. `scripts/extract_gdd.py` (Python 3, standard library) prints the sheet as `R<row>: c<col>=<text>` with merged cells resolved, plus the mockup images (and `NO TEXT` for an image-only GDD). The skill also looks up abbreviations in the other GDDs, surveys the project code and in-house base classes to reuse, records each screen's UI source (`Docs/PSD/<UIName>.psd`, or "chưa có") in the spec and in the screen tasks, re-sums every numeric table against the GDD totals, and fills the fixed outline in `reference/spec-template.md` (12 sections + 13 "Lịch sử thay đổi") (ambiguities marked ⚠️ with a proposed answer and listed as open questions for the designer); task splitting rules are in `reference/task-template.md`. Asks before overwriting an existing spec.
- `/update-spec <SPEC-NNN> <answers | change | new GDD.html>`: applies a later change to a spec: the designer's answers to open questions, a rule or number change, or a re-exported GDD (diffed against the previous version under git). `scripts/find_impact.py` lists what a question or text touches (spec lines with their section, tasks with status, auto test scenarios). Rewrites the spec where the answer differs from the temporary proposal, fills the `Trả lời` column of mục 11, sets the header to Approved when no question is left, adds a row to mục 13 "Lịch sử thay đổi"; updates Todo/Blocked/In Progress tasks (unblocks those that only waited for the decision), creates a rework task for a Done task whose behaviour changes instead of reopening it, and rebuilds the board. Never edits code; asks before anything unclear.
- `/implement-task <SPEC-NNN-TNN [SPEC-NNN-TNN ...] | SPEC-NNN>`: implements the tasks written by `/write-feature-spec`. With task ids, those tasks; with a spec id, every task of the spec not `Done`/`Cancelled`. Blocked gate first: if any requested task, or any task it depends on (directly or not), is `Blocked`, nothing is done; it lists each blocked task with what it waits for and whether that now seems to exist in the code, and asks the user to unblock it (`Todo`) or drop it (`Cancelled`), never unblocking on its own. Then it takes tasks whose dependencies are `Done` (manual QA tasks without files are skipped), in id order, stopping at the first problem (compile error it cannot fix, failed criterion, decision outside the task's scope, task ends `Blocked`). Per task: reads only the task, the spec sections it cites and the project guidelines; sets `In Progress`; builds inside the task's scope (out-of-scope findings become new tasks, the spec is never edited); checks the console through Unity MCP after `AssetDatabase.Refresh()` (asks first if Unity is not on this project); builds each screen prefab with `/create-ui Docs/PSD/<UIName>.psd` (looked up again at build time), or, without a PSD, a plain working prefab and keeps the task `In Progress` until the PSD exists; ticks only verified done criteria; appends a `## Kết quả` section; sets `Done` only when every criterion is ticked; rebuilds the board with `write-feature-spec`'s `build_task_board.py`. Never commits on its own: at the end of a run it lists the changed files, proposes a commit message (`SPEC-NNN-TNN: <task name>`, one commit per task when their files do not overlap, task files + board included) and commits only after the user says yes; outside a git repo it suggests `git init`.
- `/review-code [task id | spec id | files | --staged | git base]`: reviews C# changes against the project guidelines before a commit. `scripts/scan.py` (standard library) finds the mechanical cases on changed lines only: plain MonoBehaviour, Editor API outside `#if UNITY_EDITOR`, PlayerPrefs, Find/GetComponent (error inside Update/Tick), allocations in Update/Tick, direct SDK calls, optional modules outside `#if HAS_METAL_*`, public fields on Unity classes, namespaces, DOTween without SetLink/Kill or on `BaseUI._Container`, events without `-=`, `async void`, save data rules and renamed save fields without a VERSION bump (git). Each finding is confirmed in the code, then a judgment pass follows `reference/checklist.md` (correctness, architecture, save, ads/IAP/analytics, performance). Reports only; fixes on request. `implement-task` runs the same scanner on each task's files after the compile check. Tests: `python3 -I -B skills/review-code/tests/run_tests.py`.
- `/auto-test <SPEC-NNN-TNN | SPEC-NNN>`: auto tests implemented tasks (and a spec's acceptance criteria) in the Unity Editor through Unity MCP. Installs a small framework (`Assets/_Project/Editor/AutoTest/Framework/` + `Scripts/Utils/AutoTest/AutoTestSwitch.cs`, all `#if UNITY_EDITOR`), writes one scenario per task in `Assets/_Project/Editor/AutoTest/Scenarios/`, runs them in Edit and Play mode (API + cheats, button clicks, Game view screenshots), then ticks the criteria that passed, adds an `## Auto test` table to each task and rebuilds the board. An EditorPrefs switch is on only during a run; the save is backed up and restored, Play mode runs with `runInBackground` for that session only, and an interrupted run is cleaned up on the next Editor start. Menu `Tools > Auto Test` (Enabled / Stop Run / Show Results). Failures are reported, never fixed by the skill.

## Conventions for every skill in this plugin

1. **Always reply in Vietnamese.** Every `SKILL.md` states it near the top, as one line: `**Language rule (plugin-wide):** always reply to the user in Vietnamese. …` (code, tool names, paths and tool errors stay as they are). Add that line to every new skill; no hook does it.
2. Prefer the cheapest MCP calls: read-only, small output, no hierarchy or console dumps unless the skill needs them.
3. **`Unity_RunCommand` and `Unity_GetConsoleLogs` output is shrunk automatically.** The PostToolUse hook `hooks/compact-unity-output.sh` (`compact_unity_output.py`, Python 3, standard library) drops the echoed `localFixedCode` of `Unity_RunCommand`, keeps `OK` / `COMPILATION_FAILED` / `EXECUTION_FAILED` + the logs unescaped, and re-prints a JSON report logged by the command on one line (floats rounded to 1 decimal). For `Unity_GetConsoleLogs` it keeps one line per distinct message (type, count, first line), errors first, at most 40 lines, no stack traces (an unfiltered call went from ~90k to ~1.8k characters). Skills still call it with `logTypes: "error"`, `maxEntries: 20`, `includeStackTrace: false`. Output it does not recognise is left as it is; without Python it does nothing. So log only what Claude needs from a command; a JSON report is fine. Tests: `python3 -I -B hooks/test_compact_unity_output.py`. Debug: `TAPBI_HOOK_DUMP=1` writes the hook input to `$TMPDIR/tapbi-unity-hook-input.json`.

## Install

From GitHub (<https://github.com/dat-dangba/tapbi-unity>, marketplace `tapbi-unity-tools`):

```bash
claude plugin marketplace add dat-dangba/tapbi-unity
claude plugin install tapbi-unity@tapbi-unity-tools
```

Or inside Claude Code: `/plugin marketplace add dat-dangba/tapbi-unity`, then `/plugin install tapbi-unity@tapbi-unity-tools`.

Update: `claude plugin marketplace update tapbi-unity-tools`, then `claude plugin update tapbi-unity@tapbi-unity-tools`. Bump `version` in `.claude-plugin/plugin.json` for each release, or users keep the old copy.

If the repo is private, the installing machine needs working git credentials for GitHub (an SSH key in ssh-agent, or `gh auth login` + `gh auth setup-git`). Claude Code has no token of its own.

Full URL form (same result): `claude plugin marketplace add https://github.com/dat-dangba/tapbi-unity.git`.

For local development: `claude plugin marketplace add /path/to/tapbi-unity`.

## Development

- Repository: <https://github.com/dat-dangba/tapbi-unity> (branch `main`).
- Tests: `python3 -I -B hooks/test_compact_unity_output.py`, `python3 -I -B skills/review-code/tests/run_tests.py`,
  `python3 -I -B skills/create-ui/tests/run_tests.py`.
- Release: bump `version` in `.claude-plugin/plugin.json`, keep the skill list in `plugin.json`,
  `marketplace.json` and this README in step, commit and push; users then run the two update commands above.
