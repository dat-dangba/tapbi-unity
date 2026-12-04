---
name: setup-unity-instructions
description: Copies Tapbi project instruction files (CLAUDE.md, AssistantCustomInstructions EN/VI, .editorconfig, Assets/ScriptTemplates) into the current Unity project, with project name and Unity/URP versions filled in. Asks before overwriting existing files. Use when the user runs /setup-unity-instructions or asks to set up Claude/AI Assistant instructions for a Unity project.
allowed-tools: Bash, AskUserQuestion
---

# Setup Unity instructions

**Language rule (plugin-wide):** always reply to the user in Vietnamese. Paths and file names stay as they are.

Goal: copy the instruction template into a Unity project with few tokens. File work only: do NOT use Unity MCP, do NOT read the template files into context — `setup.sh` does everything.

What the template already contains (source: Unity project `Workflow`):
- `CLAUDE.md` (title = `# {{PROJECT_NAME}}`), `.editorconfig`
- `Assets/AssistantCustomInstructions.txt` + `_VI.txt`: the "Reusable TEMPLATE / SDK base… no game-specific gameplay" line is removed; the version line is `Unity {{UNITY_VERSION}}, {{RENDER_PIPELINE}}`. SDK list and `GameServices`/`SdkServices` facades are unchanged.
- `Assets/ScriptTemplates/*.cs.txt` (no `.meta`: Unity generates them on import)

Placeholders are filled by the script: project name = folder name; Unity = `ProjectSettings/ProjectVersion.txt`; URP = `Packages/packages-lock.json`, else `Packages/manifest.json` (no URP → "Built-in Render Pipeline").

## Steps

1. **Find the project.** Target = the folder the user named, else the current working directory, else the nearest parent that has both `Assets/` and `ProjectSettings/`. If none is found, ask the user for the path and stop.

2. **Dry run** (writes nothing):
   ```bash
   bash "${CLAUDE_PLUGIN_ROOT}/skills/setup-unity-instructions/setup.sh" "<project>"
   ```
   (If `CLAUDE_PLUGIN_ROOT` is empty, use this SKILL.md's own folder.) Output: `PROJECT/DIR/UNITY/PIPELINE`, then one line per file: `NEW` (missing), `SAME` (identical), `DIFF` (exists and differs), then `SUMMARY`.
   - `ERROR: …` → tell the user in one line and stop.

3. **Ask before overwriting.** If there is any `DIFF` line, ask the user with ONE `AskUserQuestion` (multiSelect) listing the DIFF files (group all `Assets/ScriptTemplates/...` as one option `Assets/ScriptTemplates`), plus an option "Không ghi đè file nào". Never overwrite silently. If there is no DIFF, skip this step.

4. **Apply:**
   ```bash
   bash ".../setup.sh" "<project>" --apply --overwrite "<comma-separated chosen paths, or empty>"
   ```
   NEW files are always written; DIFF files only when listed in `--overwrite` (prefix match, `all` = every file); SAME files are skipped.

5. **Reply briefly in Vietnamese:** project name, Unity + pipeline detected, files written / kept / already identical, and `EN_CHARS` (warn if > 16384). Remind: open Unity so it imports the new files and creates `.meta`; restart Claude Code in that folder to load the new `CLAUDE.md`.

## Updating the template

Edit the files in `template/` directly (keep the `{{…}}` placeholders). Keep the EN and VI instruction files in sync.
