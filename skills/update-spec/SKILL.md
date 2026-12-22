---
name: update-spec
description: 'Update an existing spec (Docs/Specs/SPEC-NNN_*.md written by write-feature-spec) after it was written: the game designer answers open questions (Qn), a rule or number changes, or a new GDD export replaces the old one. Finds everything the change touches (spec lines marked with the question, tasks citing it with their status, auto test scenarios), rewrites the spec where the answer differs from the temporary proposal, closes the questions, updates the tasks that are not done, creates rework tasks for done ones instead of reopening them, unblocks tasks that only waited for the decision, records a change history in the spec and rebuilds the task board. Use when the user runs /update-spec SPEC-NNN [answers or change], or says the GD answered / chốt câu hỏi / đổi luật / GDD đã sửa for a spec, even long after it was written and without naming the skill.'
argument-hint: <SPEC-NNN> <answers "Q1: ...; Q3: ..." | change description | path/to/new GDD.html>
allowed-tools: Read, Write, Edit, Bash
---

# update-spec

A spec is a contract the tasks and the code are built on. When a decision changes after the fact, the danger is
not the spec edit itself but what is left behind: a task still built on the old assumption, a done feature that
no longer matches, a question marked open forever. This skill applies a change everywhere it lands and says
exactly which built code now has to change.

**Language rule (plugin-wide):** always reply to the user in Vietnamese, whatever language the user writes in.
The spec and task text written are Vietnamese too. Code, tool names, paths and quoted tool errors stay as they are.

`$S` = this skill's base directory. Formats are those of `write-feature-spec`
(`$S/../write-feature-spec/reference/spec-template.md`, `task-template.md`); read the relevant part before
writing a new task or a section the spec does not have yet.

Commands (from the project root):

```bash
python3 -I "$S/scripts/find_impact.py" SPEC-<NNN> [--q Q1,Q3] [--grep "<text>"]...
python3 -I "$S/../write-feature-spec/scripts/build_task_board.py" Docs/Tasks
python3 -I "$S/../write-feature-spec/scripts/extract_gdd.py" "<file.html>"
```

`find_impact.py` prints, per open (or `--q`) question: its section-11 row, the spec lines citing it with their
section, the tasks citing it with their status and auto test scenarios; then `UNLINKED ⚠️` lines (assumptions
citing no question). `--grep` lists the spec and task lines containing a text (for changes not tied to a
question).

## Input

`$ARGUMENTS`: a spec id (or path), then what changed. Three kinds, mixable:
- **Answers**: `Q1: 300/600/1000; Q3: theo 00:00 local` (any wording the user gives: map each part to a Qn).
- **Change**: a rule or number to change, not tied to a question ("mốc cuối 1200 NL", "bỏ quest Phá hủy item").
- **GDD update**: a path to a new or re-exported GDD `.html` for this spec's feature.

Only a spec id → run `find_impact.py`, list the open questions (number, question, đề xuất tạm), ask for the
answers, stop. No spec id → list `Docs/Specs/`, ask, stop.

## Rules

- **Never edit code, scenarios or assets.** Code changes become tasks; implementing them is `implement-task`.
- **Never renumber or delete** questions, tasks or spec sections. A question is closed, a task `Cancelled`.
- **Done stays Done.** A done task whose behaviour must change gets a new rework task; its own file only gets a
  note. Task statuses `In Progress` / `Done` are never changed without asking.
- **Ask, don't guess**, when an answer is unclear, contradicts another part of the spec, or changes a number
  that other numbers depend on in a way the user did not state (e.g. a milestone changes but the rewards
  table does not say what follows). Ask all such points in one message before editing anything.
- A change that creates a new ambiguity gets a new question (next free Qn), marked ⚠️ in the body, like
  `write-feature-spec` does.

## Steps

Track the steps below in your task-list tool.

### 1. Read and map the change

Run `find_impact.py` (with `--q` for the answered questions, `--grep` for each number / name a change touches).
Read the spec sections and task files it lists. For a **GDD update**: extract the new file, and the previous
version when the GDD is under git (`git show HEAD:"<path>" > <scratchpad>/old.html`), then compare the two
extracts (`diff`); without a previous version, compare the new extract with the spec's numbers and rules. Each
difference is one change item; a difference the spec already handles is not.

Make the change list: item → kind (answer = proposal / answer ≠ proposal / change / GDD diff) → spec places →
tasks (status) → scenarios. An answer equal to the "Đề xuất tạm" changes no behaviour: it only closes the
question.

### 2. Clear doubts

Unclear or conflicting items: ask now (one message, numbered), and stop until the user answers.

### 3. Update the spec

- **Body**: rewrite each place to the decided behaviour (tables, numbers, API, edge cases, acceptance criteria in
  mục 12) and remove its ⚠️ (Qn) marker. Re-check every numeric table that changed the way `write-feature-spec`
  step 4 does (sums with python, totals row, prose vs table).
- **Mục 11**: the table gets a `Trả lời` column if it has none (`| # | Câu hỏi | Đề xuất tạm | Trả lời |`,
  open rows `–`). Answered rows: `<answer> (chốt <YYYY-MM-DD>)`. New questions: new rows.
- **Header**: the `Trạng thái:` line — no open question left →
  `**Approved** – đã chốt mọi câu hỏi (<YYYY-MM-DD>).`; otherwise
  `**Draft** – còn <n> câu hỏi mở ở mục 11.`
- **Mục 13. Lịch sử thay đổi** (add the section at the end if missing, first row `<date of the spec> | Tạo spec
  | – | –` when known): one row per update:
  `| <YYYY-MM-DD> | <what changed, short: "Q1 chốt 300/600/1000", "mốc cuối 1000 → 1200"> | <source: GD / GDD file> | <tasks touched> |`
  with header `| Ngày | Thay đổi | Nguồn | Task |`.

### 4. Update the tasks

Per task touched, by status:

| Status | What to do |
|---|---|
| `Todo` | update its scope, notes and done criteria to the new behaviour; its "Câu hỏi mở liên quan" marks the question `Qn (đã chốt)` |
| `Blocked` | as Todo; if it waited only for this decision (not for code outside the spec), set `Todo` and say so |
| `In Progress` | update the file like Todo, and add under "Ghi chú triển khai" a line `> Spec đổi <date>: <what>` so whoever works on it sees it; status unchanged |
| `Done` | behaviour unchanged (answer = proposal) → only mark the question `Qn (đã chốt)`. Behaviour changes → new rework task (below), and one line in the done task's `## Kết quả`: `Spec đổi <date>: <what> → <new task id>` |

**Rework task**: next free id, name `<OriginalShortName>Update` (or a name of the change), format of
`task-template.md`. "Phụ thuộc" = the done task. Scope = only the delta (what to change in which file, from what
to what). Done criteria = the changed spec criteria. If the done task has auto test scenarios (`find_impact.py`
lists them), the rework task includes "cập nhật scenario `<file>`" and its criteria include re-running
`/auto-test`. Add its row to the spec's task index, and update "Thứ tự thực hiện".

A task no longer needed (the feature part was dropped): `Cancelled` if `Todo` / `Blocked`; ask the user if
`In Progress` / `Done`. A new part of the feature no task covers: new task, as `write-feature-spec` step 7.

Run the board command.

### 5. Report

Short, in Vietnamese:
- questions closed (answer, and whether it differed from the proposal), questions still open, new questions;
- spec sections changed (and the number check result when a table changed);
- tasks: updated / unblocked / cancelled / created (rework tasks named with the done task they follow);
- what built code is now out of date (the rework tasks), and the next step (`/implement-task <ids>`);
- link to the spec and `Docs/Tasks/README.md`.

Then remind to commit like `implement-task` step 8: the spec, the task files, the index and the board; message
`SPEC-<NNN>: cập nhật spec – <short summary>`. End with that one question.
