---
name: write-feature-spec
description: Write a technical spec (Vietnamese, markdown) for one game feature from its GDD HTML export (Google Sheets "Web page"), mapped onto the project's existing code and base classes, with every number checked and every ambiguity listed as an open question for the game designer. Use when the user runs /write-feature-spec <path/to/Feature.html>, or asks to write a spec / technical doc for a feature, analyse a GDD, "chuyển GDD thành spec", or prepare a feature before coding it, even if they only say "viết spec cho X" or give the path of a GDD .html file.
argument-hint: <path/to/Feature.html>
allowed-tools: Read, Write, Bash
---

# write-feature-spec

Turns one GDD (usually a Google Sheets HTML export: merged cells, abbreviations, Vietnamese mixed with English,
sometimes self-contradicting) into a spec a developer can code from directly in this project, and a game
designer can read to see exactly what still needs deciding. A good spec rests on three things: the numbers
were checked, the architecture reuses the base classes that already exist, and every ambiguity is stated
instead of silently guessed.

**Language rule (plugin-wide):** always reply to the user in Vietnamese, whatever language the user writes in.
The spec itself is written in Vietnamese too. Code, tool names, paths and quoted tool errors stay as they are.

Input: the GDD path in `$ARGUMENTS`, resolved from the project root. If it is missing or the file does not
exist, list the `.html` files of the project's GDD folder (if one is found), ask which one, and stop.

Output: `<GDD folder>/Specs/<FeatureName>_Spec.md` (PascalCase, no spaces), following
`reference/spec-template.md` exactly. If `Specs/` already holds other specs, skim one to match its tone and
level of detail. If the output file exists, ask before overwriting.

`$S` = this skill's base directory.

## Steps

Track the steps below in your task-list tool.

### 1. Read the GDD

Run the extractor instead of reading raw HTML (the export is full of empty and merged cells, so columns
drift when read by hand):

```bash
python3 -I "$S/scripts/extract_gdd.py" "<path/to/Feature.html>"
```

- `R<n>` is the sheet's row number, `c<k>` the column (c0 = column A), with colspan/rowspan resolved.
  Multi-level tables often interleave columns (value / reward): use the header row to pair them.
- Empty cells in a table usually mean something (that item does not apply at that level): keep them as `–`,
  never shift columns.
- Open **every image** in the IMAGES and UNREFERENCED IMAGES lists with Read. Mockups often carry what the
  sheet does not say (buttons, states, how time is shown, locked/unlocked). An image may be a reference from
  another game: note it when it contradicts the table.
- `NO TEXT` means the whole GDD is in its images: read the rules and numbers from them, and say in the spec's
  header that the source is image-only (numbers read from images are a frequent source of open questions).
  If there is no text and no image either, tell the user the GDD is empty and stop.

### 2. Look up related GDDs

GDDs abbreviate and refer to other features. For every abbreviation, term or feature the current file uses
without explaining, grep the whole GDD folder for its definition and related rules:

```bash
for f in "<gdd-folder>"/*.html; do python3 -I "$S/scripts/extract_gdd.py" "$f" | grep -iE "<keywords>" | sed "s|^|$(basename "$f"): |"; done
```

List the files used on the spec's "Liên quan" line. A rule in another GDD may answer a question outright, or
add a constraint the main GDD never mentions: both belong in the spec.

### 3. Survey the code

The spec must map onto real code, not an imagined architecture. Look at:

- The project's own scripts (`Assets/_Project/Scripts/` or wherever the project keeps them): service facades,
  save data, enums, and the managers the feature will touch.
- Base classes in the in-house packages (`Library/PackageCache/`, both `Runtime/` and `Samples~/`). Find the
  existing system that fits the feature (timed/recurring schedules, rewards, resources, UI...) and reuse it
  rather than designing a new one.
- Whatever the spec needs that the code does not have yet (events, enums, screens, APIs) goes into the
  Dependencies section, with its current state (which file, what it does today).

Every file name, folder and convention in the spec follows the project guidelines (CLAUDE.md and the
instruction files it points to). Re-read those before writing skeleton code: developers will copy it as is.

### 4. Check the numbers

The step most often skipped and the most valuable. For every numeric table:

- Sum rows / columns / groups and compare with the GDD's own total row if it has one (use python, not mental
  arithmetic). Matching → say so; mismatching → open question.
- Count the items in each group and compare with the prose ("each day has N…").
- Compare prose vs table vs mockup; every mismatch becomes an open question.
- Note balance conclusions you can draw (e.g. whether the last milestone is reachable without paying).
- Convert units to what the receiving code expects (minutes → seconds, etc.).

### 5. Write the spec

Read `reference/spec-template.md` and fill every section, in order. Principles:

- **Vietnamese**; code terms stay in English inside backticks.
- **Quote the GDD verbatim** (*"..."*) where a rule matters, then interpret it, so the reader sees the spec
  adds nothing on its own.
- **Decide, don't list options.** Where the GDD is ambiguous, pick the most reasonable reading, write it into
  the body marked ⚠️ with a question id (Qn), and add the matching row to the open-questions section with a
  "Đề xuất tạm" column. Developers can still code; the designer knows exactly what to confirm.
- Skeleton code (class, fields, overrides) only to pin down names and structure, no implementation.
- Tables instead of prose wherever there is structure (states, API, data sources, edge cases, files).
- Acceptance criteria are scenarios with concrete numbers taken from the GDD tables, usable by QA as is.

Then re-read once: are the check tables' sums right (arithmetic is the most common error), does every ⚠️ have
a row in the open questions, is everything "not there yet" listed under Dependencies.

### 6. Report back

Short, in Vietnamese: link to the spec file, 3-5 key points (architecture chosen, result of the number
check), the number of dependencies, and the 3-4 most important open questions (the full list is in the file).
Do not paste the spec's content.
