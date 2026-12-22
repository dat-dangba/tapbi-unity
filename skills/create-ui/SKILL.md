---
name: create-ui
description: 'Build a uGUI screen as a prefab in Assets/_Project/Prefabs/UI from a Figma frame link, a PSD file or a flat PNG mockup, reusing project sprites and TMP fonts, then attach its BaseUI screen script (an existing one, or a new one it creates). Use when the user runs /create-ui [figma link | path/to/file.psd | path/to/file.png].'
argument-hint: <figma-url | path/to/file.psd | path/to/file.png>
allowed-tools: Read, mcp__unity-mcp__Unity_GetConsoleLogs, mcp__figma-local__connection_status, mcp__figma-local__dump_frame, mcp__figma-local__export_assets, mcp__plugin_figma_figma__get_screenshot, mcp__plugin_figma_figma__get_design_context, mcp__plugin_figma_figma__download_assets
---

# create-ui

Builds a Unity uGUI screen as a prefab `Assets/_Project/Prefabs/UI/<UI name>.prefab` from one source given in
`$ARGUMENTS`, then attaches the screen script `<UI name>` (a `BaseUI`) to its root: the existing class if the project
has one, else a new `Assets/_Project/Scripts/UI/<UI name>/<UI name>.cs`. UIBuilder lays out and renders the UI in its
own preview scene, so no scene is opened or changed.

| Argument | Source type |
|---|---|
| `https://www.figma.com/design/<fileKey>/...?node-id=A-B` | Figma frame `A:B` |
| path ending in `.psd` / `.psb` | Photoshop file |
| path ending in `.png` / `.jpg` | Flat mockup, built ONLY from sprites already in `Assets/_Project/Images/UI` |

This file covers a PSD source in full. **Figma**: also Read `reference/figma-local.md` (figma-local first; it sends
you to `reference/figma.md`, the official Figma connector, only when figma-local is not installed or the user picks
it); **PNG/JPG**: also Read `reference/png.md`, once, before step 1. They replace the Figma/PNG parts of steps 1 and
2 only.

Relative paths are resolved from the Unity project root (the working directory, the folder that holds `Assets/`).
If the argument is missing or the file doesn't exist, ask for it and stop.

**Language rule (plugin-wide):** always reply to the user in Vietnamese, whatever language the user writes in. Code,
tool names, paths and quoted tool errors stay as they are.

Track the steps below in your task-list tool.

## Hard rules

- **Fonts first.** Check every font (step 1) BEFORE any export, download, dedupe or spec work. One missing: STOP,
  nothing else runs, nothing changes.
- **Never hand-write C# build code or a whole spec.json.** The spec writers write the spec;
  `UIBuilder.CheckFonts(...)` and `UIBuilder.Build(spec)` each take ONE `Unity_RunCommand`.
- **Speed.** A PSD build is about 5 tool calls (+2 when you write a rename map). Figma reads are only those the
  Figma reference file lists. Run independent calls in parallel. Look at images only where the steps say to.
- **Existing prefab** (`EXISTS: …`): ASK whether to overwrite (`--replace`) or use another name (`--name X`). Say
  clearly that overwriting keeps the prefab GUID but rebuilds the whole hierarchy: components, onClick wiring and
  edits added to that prefab by hand are lost (only the screen script is attached again, in step 3b), and scene
  overrides or references to its child objects break.
  Never delete or rename existing prefabs or images on your own.
- **Rename map.** An existing `<source>.names.json` is used as it is: never overwrite it.
- **Report only what is checked.** UIBuilder's report lists results it checked on disk; still `ls` the new image
  folder once. A `PARTIAL:` error means changes were made before a failure and were not rolled back: list them.
- When the user only asks a question ("có được không", "nên … không"), answer it and change nothing.

## Files (`$S` = the skill's base directory, also printed by setup.py as `skill`)

Run every script with `$PY -I -B` (`$PY` = setup.py's `python`; `-B`: no `__pycache__` in the skill folder). Shell
variables don't survive between Bash calls: write both paths out in full in every command. Use forward slashes in
every path, C# strings included (macOS, Linux and Windows Git Bash).

| File | Role |
|---|---|
| `scripts/setup.py` | step 0: venv + UIBuilder install (standard library only) |
| `unity/UIBuilder.cs` | template of `Assets/_Project/Editor/UIBuilder.cs`: `DatdbUI.UIBuilder.CheckFonts(keys…)`, `DatdbUI.UIBuilder.Build(specPath)`, `DatdbUI.UIBuilder.AttachScript(prefabPath, className)` |
| `reference/spec.md` | spec.json format, the conventions in detail (naming, images, 9-slice, nesting, text effects) and the report fields. Read it before editing a spec by hand |
| `scripts/make_spec.py` | PSD → spec.json; `--fonts-only` prints `{font: [text layers]}` (~1 s) |
| `reference/figma-local.md` | steps 1–2 for a Figma source through figma-local (`dump_frame`, `export_assets`, `figma_spec.py`); routes to `figma.md` |
| `reference/figma.md`, `reference/png.md` | steps 1–2 for a Figma source through the official connector / a PNG source (`figma_dump.js`, `figma_spec.py`, `match_sprites.py`, `png_spec.py`) |
| `scripts/verify.py` | diff vs the reference, `sheet.png`, `strokes.png` |
| `scripts/spec_common.py`, `psd_inspect.py`, `psd_export.py` | shared modules |

## Conventions (summary; details in reference/spec.md)

- **UI name** = Figma frame name / PSD or PNG file name without extension (characters a file name can't hold
  become `_`; the spec writers warn). The UI name is also the screen class name (prefab name == BaseUI class name),
  so it must be a PascalCase C# identifier ending in `UI`: when the source name isn't (`Booster`, `booster popup`,
  `Win-Screen`), pass `--name BoosterUI` / `BoosterPopupUI` / `WinScreenUI` to the spec command without asking, and
  say so in the report. Output: one prefab per UI, root stretched full screen, meant to go under a Canvas. Layer names and order (bottom → top) are kept; hidden layers are built with `SetActive(false)`.
- **Nesting**: a layer inside a sibling image / placed group drawn before it becomes its child; texts on a button
  become its label. `--no-nest` keeps only the labels.
- **Names**: PascalCase role + type suffix (`PopupFrame`, `TitleBanner`, `HeartIcon`, `CloseButton`, `TitleText`;
  texts by role, not content; swaps share the stem: `HintIcon`/`UndoIcon`; the top group is `Content`). An image
  whose final name contains `Button` gets a `Button` component.
- **Images** in `Assets/_Project/Images/UI/`: `Common/` (used by 2+ UIs; keep it even when empty) and `<UI name>/`.
  Every image is deduped against `Images/UI/**` first (exact, offset/scale, 9-slice); a match in another UI's
  folder moves to `Common/` (GUID kept). Download or export into the scratchpad; only new images go into `Assets`.
  Build UIs that share a sliced sprite one after another (Build moves files).
- **Deleting is blocked** through Unity MCP: tell the user which unused sprites (`unused_sprites`) and empty
  folders to delete by hand.
- **Fonts**: TMP SDF assets in `Assets/_Project/Fonts/`; text materials next to them
  (`"<font> Outline <Color>.mat"`, `"<font> Underlay <Color>.mat"`, `"<font> Outline <Color> Underlay <Color>.mat"`),
  reused when they match.
- **Text effects**: Stroke → TMP Outline, Drop Shadow → Underlay, Gradient Overlay / gradient fill → TMP Color
  Gradient. Anything else is listed in `warnings`: tell the user it was not built.

## Step 0: Setup (first)

One call, from the Unity project root (bootstrap Python: `python3` on macOS/Linux; on Windows `py -3`, or
`python` when `py` is missing):
```bash
python3 "$S/scripts/setup.py" .
```
It prints JSON: `python` (= `$PY`), `skill` (= `$S`), `uibuilder` (`up-to-date` | `INSTALLED`) and `errors`. The
first run creates `~/.cache/datdb-uienv` (about a minute).
- `errors` not empty: STOP and tell the user what it says (no Python 3.9+: install it, on Windows from python.org
  with "Add python.exe to PATH" or `winget install Python.Python.3.12`; venv module missing; broken venv: delete
  the folder it names; not a Unity project: wrong folder).
- `uibuilder` is `INSTALLED`: Unity recompiles; MCP calls fail with "Unity not detected" for about 20 s. Check
  `Unity_GetConsoleLogs` with `logTypes: "error"`, `maxEntries: 20`, `includeStackTrace: false` until it answers, then go on. Tell the user the file was updated.

## Step 1: Font check (blocking, before anything else)

Get the font list without exporting anything (Figma / PNG: as the reference file says):
```bash
$PY -I -B $S/scripts/make_spec.py <file.psd> --fonts-only
```

Then check them in Unity (one call; the keys are the fonts from the list):
```csharp
using UnityEngine;
using UnityEditor;

internal class CommandScript : IRunCommand
{
    public void Execute(ExecutionResult result)
    {
        result.Log(DatdbUI.UIBuilder.CheckFonts("<font 1>", "<font 2>"));
    }
}
```
- Every line `OK …`: go on to step 2.
- Any `MISSING font: …`: STOP. Tell the user which fonts are missing (PostScript name / family + style), which
  texts use them, and which `.ttf`/`.otf` in `Assets/_Project/Fonts/` look like the source (TMP Font Asset Creator →
  save the SDF asset there). Nothing was changed.

## Step 2: Spec

### PSD (one call)
```bash
$PY -I -B $S/scripts/make_spec.py <file.psd> . <scratchpad>/build_<name> [--name X] [--replace] [--no-nest] [--names N.json]
```

### Figma / PNG
As `reference/figma-local.md` (or `reference/figma.md`) / `reference/png.md` say.

### Every source: read the summary
`new_sprites`, `reused`, `move_to_common`, `sliced`, `unused_sprites`, `renamed`, `sprite_renames`, `nested` and
`variants` (check that they make sense) and `warnings`. Edit `spec.json` only when a warning needs it.

### Rename map (automatic, no confirmation)
When no map exists (no `<source>.names.json`, no `--names`) and some layer names don't follow the naming rule
(auto names like `Group 5`, `Rectangle 11`, `Shape 1 copy`, or content-named texts):
1. Look at the design once (PSD: `<build>/psd_export/_composite.png`; Figma: the screenshot, or `<build>/assets/reference.png` with figma-local) to tell each layer's
   role. Exported sizes or average colors of the layers' PNGs help with layers that are hard to spot.
2. Write the map `{"<layer name or source path>": "NewName"}`: a key for every layer that needs a new name, none
   for layers already following the rule. Repeated shapes share a stem (`Sparkle1..3`). PSD/PNG: save it as
   `<source>.names.json` next to the source file; Figma: as `<build>/names.json` and pass `--names`.
3. Run the same spec command again. `renamed` should count every key; `warnings` must not list unused keys.
4. Go straight on to step 3. Do not ask the user about the names.

PNG: you name the layers yourself in `layout.json`, so skip the map.

## Step 3: Build (ONE Unity_RunCommand)

```csharp
using UnityEngine;
using UnityEditor;

internal class CommandScript : IRunCommand
{
    public void Execute(ExecutionResult result)
    {
        result.Log(DatdbUI.UIBuilder.Build("<scratchpad>/build_<name>/spec.json"));
    }
}
```
- `MISSING font: …`: should not happen after step 1 (Build re-checks). STOP and report it the same way.
- `EXISTS: …`: ask the user (see Hard rules).
- Other validation errors (`parent not found`, `sprite not found`, `variant …: no node`, …): fix the spec and run it
  again. Nothing was changed.
- `PARTIAL: …`: a failure after validation. Tell the user exactly which changes it lists, then fix the cause.
- Read `warnings`, especially texts shrinking below their design size, strokes wider than the atlas padding, drop
  shadows shortened by the padding, importer Max Size below the image size, and font atlases set to Read/Write.

## Step 3b: Screen script (always, right after a successful Build)

`<Name>` = the UI name (`report.prefab` file name without `.prefab`).
1. Look for the class with the Grep tool: pattern `\bclass\s+<Name>\b`, path `Assets`, glob `*.cs`.
   - Found: use that script as it is, wherever it lives. Never edit, move or rename it.
   - Not found: write `Assets/_Project/Scripts/UI/<Name>/<Name>.cs` from the project template
     `Assets/ScriptTemplates/*NewUI-NewUI.cs.txt` with `#SCRIPTNAME#` replaced by `<Name>` (UTF-8, LF, final newline).
     No template: write
     ```csharp
     using Metal.BaseGame;

     public class <Name> : BaseUI
     {
     }
     ```
2. Attach it (ONE `Unity_RunCommand`; also when the script already existed: it is added only once):
   ```csharp
   using UnityEngine;
   using UnityEditor;

   internal class CommandScript : IRunCommand
   {
       public void Execute(ExecutionResult result)
       {
           result.Log(DatdbUI.UIBuilder.AttachScript("<report.prefab>", "<Name>"));
       }
   }
   ```
   - `NOT COMPILED: …` (a new script): Unity recompiles and MCP fails with "Unity not detected" for about 20 s. Check
     `Unity_GetConsoleLogs` with `logTypes: "error"`, `maxEntries: 20`, `includeStackTrace: false` until it answers; a compile error in the new script: fix it; then run the same
     command again.
   - `ERROR …` (the existing class is not a component, is abstract, or the prefab can't be saved): tell the user;
     the prefab is still built, only without the script. Don't change an existing script to make it fit.
   - `WARN empty reference _Container`: the UI has no child named `Container`, so BaseUI's show/hide animation does
     nothing. Tell the user which object should be the Container (the popup panel, not the dim background); don't
     restructure the prefab yourself. Report other `WARN` lines as they are.

## Step 4: Verify (always, before reporting)

```bash
$PY -I -B $S/scripts/verify.py <scratchpad>/build_<name>
```
- View `sheet.png` (render | heatmap | each variant) in ONE Read. With outlined, shadowed or gradient texts, Read
  `strokes.png` in the same message. There must be no square artifacts.
- `pass` means `mean_diff` (inside the content box) ≤ 5 with only thin edges differing (BoosterUI PSD: 3.3). If it
  fails, open `heatmap.png`, fix the structural problem and re-run Build with `"replace": true` (allowed for a UI
  you just built in this turn).

## Step 5: Report (Vietnamese)

- The prefab path (`report.prefab`) and its hierarchy. Say that no scene was changed.
- The screen script: its path, whether it was created now or already existed, that it is attached to the prefab
  root (with the CanvasGroup BaseUI requires), the renamed UI name if `--name` was added, and the `WARN` lines of
  step 3b.
- Images: reused, moved to `Common/`, new; unused sprites and empty folders the user should delete.
- The rename map, when you wrote one this turn: its path and an `old → new` table. The user can edit it and rebuild
  with `--replace`.
- Fonts and text materials used or created; text effects that were not built; font assets that were changed.
- Hidden layers, what still needs the user (empty layers, buttons with no `BaseButton` script / onClick not wired),
  and what you could not verify (e.g.
  strokes of hidden variants are only checked at 1×).
