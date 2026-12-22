---
name: setup-unity-instructions
description: 'Copies Tapbi project instruction files (CLAUDE.md, AssistantCustomInstructions EN/VI, .editorconfig, Assets/ScriptTemplates) into the current Unity project, with project name and Unity/URP versions filled in, and creates the Docs folders (Docs/GDD, Docs/PSD, Docs/Specs, Docs/Tasks) if missing. Then links Assets/AssistantCustomInstructions.txt as the Unity AI Assistant Custom Instructions file (Project Settings → AI → Assistant). Asks before overwriting existing files or an existing Custom Instructions link. Use when the user runs /setup-unity-instructions or asks to set up Claude/AI Assistant instructions for a Unity project.'
allowed-tools: Bash, AskUserQuestion, mcp__unity-mcp__Unity_RunCommand, ToolSearch
---

# Setup Unity instructions

**Language rule (plugin-wide):** always reply to the user in Vietnamese. Paths and file names stay as they are.

Goal: copy the instruction template into a Unity project with few tokens. File work only: do NOT read the template files into context — `setup.sh` does everything. Unity MCP is used for one call only, and only when Unity has this project open (step 5).

What the template already contains (source: Unity project `Workflow`):
- `CLAUDE.md` (title = `# {{PROJECT_NAME}}`), `.editorconfig`
- `Assets/AssistantCustomInstructions.txt` + `_VI.txt`: the "Reusable TEMPLATE / SDK base… no game-specific gameplay" line is removed; the version line is `Unity {{UNITY_VERSION}}, {{RENDER_PIPELINE}}`. SDK list and `GameServices`/`SdkServices` facades are unchanged.
- `Assets/ScriptTemplates/*.cs.txt` (no `.meta`: Unity generates them on import)

Docs folders (created by `setup.sh` when missing, outside `Assets/` so Unity does not import them): `Docs/GDD` (GDD HTML exports), `Docs/PSD` (UI `.psd` for `/create-ui`), `Docs/Specs` and `Docs/Tasks` (written by `/write-feature-spec`, used by `/implement-task`). An existing folder is left as it is; a new one gets an empty `.gitkeep` so git keeps it.

Custom Instructions link (Unity AI Assistant, `com.unity.ai.assistant`): the package stores the chosen file by GUID in `ProjectSettings/Packages/com.unity.ai.assistant/Settings.json`, field `CustomInstructionsGUID` (class `AssistantProjectPreferences`). `setup.sh` writes that GUID (the one in `Assets/AssistantCustomInstructions.txt.meta`; it creates the `.meta` with a fresh GUID if the file is new, so Unity imports it with that GUID) and keeps every other field. An open Editor caches `Settings.json` in memory until the next domain reload, hence step 5. Only the EN file is linked (the VI file is a translation for people).

Placeholders are filled by the script: project name = folder name; Unity = `ProjectSettings/ProjectVersion.txt`; URP = `Packages/packages-lock.json`, else `Packages/manifest.json` (no URP → "Built-in Render Pipeline").

## Steps

1. **Find the project.** Target = the folder the user named, else the current working directory, else the nearest parent that has both `Assets/` and `ProjectSettings/`. If none is found, ask the user for the path and stop.

2. **Dry run** (writes nothing):
   ```bash
   bash "${CLAUDE_PLUGIN_ROOT}/skills/setup-unity-instructions/setup.sh" "<project>"
   ```
   (If `CLAUDE_PLUGIN_ROOT` is empty, use this SKILL.md's own folder.) Output: `PROJECT/DIR/UNITY/PIPELINE`, then one line per file: `NEW` (missing), `SAME` (identical), `DIFF` (exists and differs), then `SUMMARY`, one `DIR NEW|SAME Docs/<name>` line per Docs folder (never asked about: creating a folder overwrites nothing), `UNITY_OPEN=0|1` (Unity Editor has this project open), and `ASSISTANT_LINK=`:
   - `ALREADY` (linked to this file) · `WILL_SET` (not linked, or linked to a file that no longer exists) · `OTHER current=<path>` (linked to another existing file) · `SKIP (...)`. `pkg=missing` = package `com.unity.ai.assistant` not in `manifest.json` (the link is still written and works once the package is installed).
   - `ERROR: …` → tell the user in one line and stop.

3. **Ask before overwriting.** If there is any `DIFF` line, ask the user with ONE `AskUserQuestion` (multiSelect) listing the DIFF files (group all `Assets/ScriptTemplates/...` as one option `Assets/ScriptTemplates`), plus an option "Không ghi đè file nào". Never overwrite silently. If `ASSISTANT_LINK=OTHER current=<path>`, add to the same `AskUserQuestion` one more question: "Custom Instructions đang trỏ tới `<path>`. Đổi sang `Assets/AssistantCustomInstructions.txt`?" (Đổi / Giữ nguyên). If there is no DIFF and no OTHER, skip this step.

4. **Apply:**
   ```bash
   bash ".../setup.sh" "<project>" --apply --overwrite "<comma-separated chosen paths, or empty>" [--relink]
   ```
   NEW files are always written and missing Docs folders created (`DIR NEW … -> CREATED`); DIFF files only when listed in `--overwrite` (prefix match, `all` = every file); SAME files are skipped. Add `--relink` only if the user chose "Đổi" for the Custom Instructions question. The link step runs after the copy and prints `ASSISTANT_LINK=SET was=<old> [meta=CREATED]` (or `ALREADY` / `OTHER` / `SKIP`).

5. **Reload the open Editor** — only if `UNITY_OPEN=1` AND `ASSISTANT_LINK=SET`. Load the tool if deferred (ToolSearch `select:mcp__unity-mcp__Unity_RunCommand`), then ONE call, `title: "Reload AI Assistant settings"`:
   ```csharp
   using UnityEditor;
   internal class CommandScript : IRunCommand
   {
       public void Execute(ExecutionResult result)
       {
           AssetDatabase.Refresh();
           EditorUtility.RequestScriptReload();
           result.Log("reload: requested");
       }
   }
   ```
   It imports the new files and reloads scripts, so the Assistant re-reads `Settings.json` (`Unity_RunCommand` blocks reflection, so the internal setter cannot be called directly). Retry once only for `COMPILATION_IN_PROGRESS`. If the tool is missing or fails, do not retry: tell the user to restart Unity (or change any script) so the link takes effect, and not to touch Project Settings > AI > Assistant before that (saving those settings from the stale cache would undo the link). `UNITY_OPEN=0` → nothing to do: Unity reads the file on next open.

6. **Reply briefly in Vietnamese:** project name, Unity + pipeline detected, files written / kept / already identical, Docs folders created / already there, `EN_CHARS` (warn if > 16384), and Custom Instructions: đã gắn / đã gắn sẵn / giữ file cũ `<path>` (+ "đã reload Unity" when step 5 ran; + "chưa cài package com.unity.ai.assistant" when `pkg=missing`). Remind: open Unity so it imports the new files; restart Claude Code in that folder to load the new `CLAUDE.md`.

## Updating the template

Edit the files in `template/` directly (keep the `{{…}}` placeholders). Keep the EN and VI instruction files in sync.
