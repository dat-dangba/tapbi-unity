# create-ui: Figma source

Read this only when `reference/figma-local.md` sends you here (figma-local is not installed, or the user chose the
official connector). Steps 0, 3, 3b, 4 and 5 are in `SKILL.md`.

## Step 1: fonts

Load `figma:figma-use`, `create_session` with the fileKey, then run `scripts/figma_dump.js` through `use_figma` with
`__NODE_ID__` replaced (`node-id` `A-B` → `A:B`). It returns `fonts` and every node, hidden ones and text
strokes/effects included. Save it as `<scratchpad>/build_<name>/figma_dump.json`. On a rate-limit error (Starter
plan), tell the user and stop. Then check the fonts in Unity as `SKILL.md` step 1 says.

Setup (step 0) can run in parallel with these reads.

## Step 2: spec

1. Images, from the dump (no other Figma read is needed):
   - Image fills (`fills[].imageHash`): get their URLs with ONE `get_design_context` call (load
     `figma:figma-design-to-code` first; nodeId = the frame) and `curl -sfL` them into the scratchpad. Kind `fill`:
     effects are not baked, so a drop shadow becomes a uGUI Shadow.
   - Shapes/vectors with no image fill: render them with `download_assets` as PNG (scale 2 for small vectors; Unity
     can't use SVG) and remove the frame's grey background (rounded rect: rebuild alpha from an SDF of the radius;
     white shape: `alpha = (max(rgb) − bg) / (1 − bg)`). Kind `render`: effects and children are baked in. Render
     the smallest node that holds the art (the button's rectangle, not the button with its label).
   - The reference: `get_screenshot` of the frame, in the same parallel batch.
2. Write `<scratchpad>/build_<name>/assets.json`: `{"<node id>": {"file": "/abs/x.png", "kind": "fill" | "render"}}`.
3. ```bash
   $PY -I -B $S/scripts/figma_spec.py <build>/figma_dump.json <build>/assets.json <screenshot.png> . <build> [--name X] [--replace] [--no-nest] [--names N.json]
   ```
   A `... has no asset` warning means a visible shape is missing from assets.json: render it and run it again.

Rename map: look at the screenshot; save the map as `<build>/names.json` and pass `--names` (see `SKILL.md`).
