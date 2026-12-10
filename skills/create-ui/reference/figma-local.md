# create-ui: Figma source through figma-local

Read this first when the argument is a Figma link. figma-local is a self-hosted MCP that reads the file open in Figma
Desktop through the "Claude MCP Bridge" plugin: no Figma credits, no rate limit, and exports have a real
transparent background. It replaces steps 1 and 2 of `reference/figma.md`; steps 0, 3, 3b, 4 and 5 are in
`SKILL.md`.

`<build>` = `<scratchpad>/build_<name>`. `node id`: the link's `node-id` `A-B` → `A:B` (the tools also take the
link itself).

## Route (before step 1)

1. Load the tools in ONE ToolSearch call:
   `select:mcp__figma-local__connection_status,mcp__figma-local__dump_frame,mcp__figma-local__export_assets`.
   No such tools (figma-local is not installed in this session): Read `reference/figma.md` and follow it instead.
   Nothing else in this file applies.
2. `connection_status` (can run in parallel with setup, step 0).
   - `Plugin: chưa kết nối`: STOP (see "Plugin not on the file" below).
   - Connected: note the file name in `plugin_info.fileName`. The link's path is
     `/design/<fileKey>/<File-Name>?...`: when it has a `<File-Name>` part and that name (URL-decoded, `-` read as a
     space, case ignored) clearly differs from `fileName`, STOP the same way: node ids repeat across files, so a
     node found in the wrong file would build the wrong screen.

### Plugin not on the file

Do not fall back on your own: the official Figma connector costs the user's limited Figma calls. Tell the user, in
Vietnamese, that figma-local needs the plugin open in the right file: open file `<File-Name>` in Figma Desktop and
run Plugins → Development → Claude MCP Bridge (if the plugin is already open there, select any layer in that file so
it takes the connection back). Then end the turn with one question offering two answers:
- "Đã mở plugin": run the route again from step 2.
- "Dùng Figma MCP chính thức": Read `reference/figma.md` and follow it (it may use up the user's Figma calls).

## Step 1: fonts

```
dump_frame(node_id="<A:B>", out_file="<build>/figma_dump.json")
```
It writes the same JSON as `scripts/figma_dump.js` (every node, hidden ones and text strokes/effects included) and
returns a summary: `file`, `frame`, node counts and `fonts` (`{font: number of texts}`; the keys are the font keys
for `CheckFonts`). Check `file` against the link as in the route. An error saying the node was not found means the
plugin is on another file: STOP as above. Which texts use a missing font: the `fonts` object in the JSON file.

Then check the fonts in Unity as `SKILL.md` step 1 says.

## Step 2: spec

1. Only after every font is `OK`:
   ```
   export_assets(node_id="<A:B>", out_dir="<build>/assets", include_hidden=true)
   ```
   It writes every PNG the frame needs, `<build>/assets/assets.json` (the format `figma_spec.py` reads) and
   `<build>/assets/reference.png` (the frame at 1×), and returns counts, `errors` and `notes`:
   - image fills: the original image bytes by hash, kind `fill` (effects not baked);
   - shapes/vectors, vector-only groups (icons) and groups with a mask: rendered with a transparent background,
     kind `render` (effects and children baked in);
   - a frame/panel's own background (fills, strokes, inner shadows; no children, no outer shadow), cut to its
     box, kind `fill`. The outer drop shadow is in the dump and becomes a uGUI Shadow.
   `include_hidden=true` shows hidden layers for the export and hides them again, so hidden layers get sprites
   too. `errors` not empty: tell the user which nodes failed; run it once more before going on.
2. ```bash
   $PY -I -B $S/scripts/figma_spec.py <build>/figma_dump.json <build>/assets/assets.json <build>/assets/reference.png . <build> [--name X] [--replace] [--no-nest] [--names N.json]
   ```
   - `... has no asset`: a visible shape got no PNG. Tell the user which layer; it is built as a disabled Image.
   - `effect ... not built on an image fill; render the node instead`, when the result in step 4 looks wrong: run
     `export_assets` again with `image_fills="render"` (every image-fill node is then rendered with its effects)
     and the spec command again.

Rename map: look at `<build>/assets/reference.png`; save the map as `<build>/names.json` and pass `--names` (see
`SKILL.md`).

If a figma-local call fails midway (plugin closed, timeout): ask the user as in "Plugin not on the file".
