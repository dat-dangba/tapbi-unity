# tapbi-unity

Tapbi Unity tools for Claude Code.

## Skills

- `/check-unity-mcp`: one cheap read-only call (`Unity_ManageScene` GetActive) to check that the `unity-mcp` server reaches the open Unity Editor. Replies with OK + scene name, or the error + a fix.
- `/setup-unity-instructions`: copies the instruction template (`CLAUDE.md`, `Assets/AssistantCustomInstructions.txt` + `_VI.txt`, `.editorconfig`, `Assets/ScriptTemplates/`) into the current Unity project. Fills in project name and Unity/URP versions, removes the "reusable template" line, keeps the SDK list and facades. Dry run first, asks before overwriting any existing file, never copies template `.meta`. Then links `Assets/AssistantCustomInstructions.txt` as the Unity AI Assistant Custom Instructions file (`CustomInstructionsGUID` in `ProjectSettings/Packages/com.unity.ai.assistant/Settings.json`; asks before replacing a link to another file); if Unity has the project open, one `Unity_RunCommand` reloads scripts so the Assistant picks it up. Template lives in `skills/setup-unity-instructions/template/`; logic in `setup.sh`.
- `/setup-scene`: one `Unity_RunCommand` call (in-memory C#, no domain reload) that creates `Assets/_Project/Scenes/BootstrapScene.unity` + `GameScene.unity` only if missing (same path as menu `Assets/Create/Scene/Scene`, without its rename step), sets Build Settings (BootstrapScene = 0, GameScene = 1), adds a `Main Camera` matching the project (2D = orthographic, 3D = perspective, URP camera data) only to a scene that still has no camera, adds `Canvas` (Screen Space - Camera, 1080x1920, match height; LoadingUI in BootstrapScene, UICanvas + Toast in GameScene) and `EventSystem` (InputSystemUIInputModule) where missing, runs `Metal/Bootstrap/Setup Sdk Bootstrap In BootstrapScene` + `Setup Game Bootstrap In BootstrapScene` in BootstrapScene and `Setup Game Bootstrap In GameScene` in GameScene, then saves. Idempotent: a menu is skipped when its root object (`SdkBootstrap` / `GameBootstrap`) already exists. Stops if a scene has unsaved changes or Play Mode is on.
- `/create-ui <figma link | file.psd | file.png>`: builds a uGUI screen as a prefab in `Assets/_Project/Prefabs/UI` from a Figma frame, a PSD or a flat PNG mockup, reusing project sprites and TMP fonts, then attaches its `BaseUI` screen script (the existing class, or a new `Assets/_Project/Scripts/UI/<Name>/<Name>.cs`) and syncs its Auto-References. Checks fonts first, asks before overwriting an existing prefab. First run creates a Python venv in `~/.cache/datdb-uienv` and installs `UIBuilder.cs` into `Assets/_Project/Editor/`. Needs Python 3.9+, the unity-mcp server, and the Figma connector for Figma sources.
- `/write-feature-spec <path/to/Feature.html | feature name | path/to/SPEC-NNN_Feature.md>`: writes a Vietnamese technical spec `Docs/Specs/SPEC-<NNN>_<FeatureName>.md` for one feature from its GDD in `Docs/GDD/` (Google Sheets HTML export), then splits it into tasks in `Docs/Tasks/SPEC-<NNN>_<FeatureName>/` (`README.md` index + one `SPEC-<NNN>-T<NN>_<ShortName>.md` per task), and rebuilds the task board `Docs/Tasks/README.md` (progress per spec + ID, name, description, status of every task) with `scripts/build_task_board.py`; task files are the only place a status is edited, the board and indexes are regenerated from them (`/write-feature-spec board` rebuilds the board alone). Spec ids are project-wide and sequential (reused when the same feature is rewritten); task ids are never renumbered, dropped tasks become `Cancelled`. Given an existing spec `.md`, it only (re)splits the tasks. `scripts/extract_gdd.py` (Python 3, standard library) prints the sheet as `R<row>: c<col>=<text>` with merged cells resolved, plus the mockup images (and `NO TEXT` for an image-only GDD). The skill also looks up abbreviations in the other GDDs, surveys the project code and in-house base classes to reuse, re-sums every numeric table against the GDD totals, and fills the fixed 12-section outline in `reference/spec-template.md` (ambiguities marked ⚠️ with a proposed answer and listed as open questions for the designer); task splitting rules are in `reference/task-template.md`. Asks before overwriting an existing spec.

## Conventions for every skill in this plugin

1. **Always reply in Vietnamese.** Every `SKILL.md` states it near the top, as one line: `**Language rule (plugin-wide):** always reply to the user in Vietnamese. …` (code, tool names, paths and tool errors stay as they are). Add that line to every new skill; no hook does it.
2. Prefer the cheapest MCP calls: read-only, small output, no hierarchy or console dumps unless the skill needs them.
3. **`Unity_RunCommand` output is shrunk automatically.** The PostToolUse hook `hooks/compact-unity-output.sh` (`compact_unity_output.py`, Python 3, standard library) drops the echoed `localFixedCode`, keeps `OK` / `COMPILATION_FAILED` / `EXECUTION_FAILED` + the logs unescaped, and re-prints a JSON report logged by the command on one line (floats rounded to 1 decimal). Output it does not recognise is left as it is; without Python it does nothing. So log only what Claude needs from a command; a JSON report is fine. Tests: `python3 -I -B hooks/test_compact_unity_output.py`. Debug: `TAPBI_HOOK_DUMP=1` writes the hook input to `$TMPDIR/tapbi-unity-hook-input.json`.

## Install

From GitHub (marketplace `tapbi-unity-tools`):

```bash
claude plugin marketplace add dat-dangba/tapbi-unity
claude plugin install tapbi-unity@tapbi-unity-tools
```

Or inside Claude Code: `/plugin marketplace add dat-dangba/tapbi-unity`, then `/plugin install tapbi-unity@tapbi-unity-tools`.

Update: `claude plugin marketplace update tapbi-unity-tools`, then `claude plugin update tapbi-unity@tapbi-unity-tools`. Bump `version` in `.claude-plugin/plugin.json` for each release, or users keep the old copy.

If the repo is private, the installing machine needs working git credentials for GitHub (an SSH key in ssh-agent, or `gh auth login` + `gh auth setup-git`). Claude Code has no token of its own.

For local development: `claude plugin marketplace add /path/to/tapbi-unity`.
