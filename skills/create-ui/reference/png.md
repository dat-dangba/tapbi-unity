# create-ui: PNG / JPG mockup

Read this only when the argument is a `.png` / `.jpg`. Steps 0, 3, 3b, 4 and 5 are in `SKILL.md`. No new images are
allowed: the UI is built ONLY from sprites already in `Assets/_Project/Images/UI`.

## Step 1: fonts

Compare each text with the project TMP fonts by eye. A text that doesn't clearly match one is a missing font. Then
check the fonts in Unity as `SKILL.md` step 1 says.

## Step 2: spec

1. `match_sprites.py locate <Images/UI> <file.png> <scratch>/locate` (~10 s). It finds mostly visible sprites
   (`placed`); heavily covered and semi-transparent sprites (glows) are usually NOT found.
2. View the mockup and the `_unexplained_N.png` crops, then pick project sprites for the rest. Write `layout.json`
   (all layers bottom → top, already well named). Add `"shadow": [0, 4, 40, 20, 42, 0.52]` where the art shows a drop
   shadow. Add each text as a spec text node (`{"type": "text", "place": "rect", ...}`, reference/spec.md) at its
   place in the order.
3. `match_sprites.py compose <file.png> layout.json <scratch>/compose --refine 3` (~30 s). View EVERY remaining crop:
   - Text not added yet: add it to layout.json. An edge leftover: ignore it, or fix the layout.
   - A graphic no project sprite reproduces is a **missing image**: STOP, build nothing, report its position, size,
     a short description and the crop path. The user must add it to `Images/UI` first.
   - Two sprite versions fit one slot: keep the lower residual and say which one you chose.
4. ```bash
   $PY -I -B $S/scripts/png_spec.py <scratch>/compose/_layout.json . <build> [--name X] [--replace] [--no-nest] [--names N.json]
   ```

You name the layers yourself in `layout.json`, so no rename map is needed.
