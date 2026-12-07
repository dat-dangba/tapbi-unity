# Task templates

How a finished spec is split into tasks, and the two file formats: one index per spec and one file per task.
Headings and fixed labels are the output text (Vietnamese). Text in `<…>` is guidance: replace it with real
content, in Vietnamese.

Layout:

```
Docs/Tasks/
├── README.md                              ← task board of every spec (generated, never edited by hand)
└── SPEC-<NNN>_<FeatureName>/
    ├── README.md                          ← index of this spec's tasks
    ├── SPEC-<NNN>-T01_<ShortName>.md
    ├── SPEC-<NNN>-T02_<ShortName>.md
    └── ...
```

The task file is the single source of truth for a task's status (its `Trạng thái:` line). The board and
the status column + `Tổng` line of each index are rebuilt from the task files by
`scripts/build_task_board.py`, so they never drift. The board shows, per spec, a progress summary and a
table of ID, name, description (the task's `Mục tiêu`) and status.

- Task id = spec id + `-T` + two digits, numbered in the order tasks should be done (T01 first).
- `<ShortName>` is PascalCase, 1-4 words, no spaces (`SaveData`, `DailyQuestUI`, `IapHook`).
- Ids are never reused or renumbered once tasks exist: a task added later takes the next free number, a task
  dropped stays as a file with status `Cancelled`. Other docs, commits and PRs refer to these ids.

## Splitting rules

A task is one coherent change a developer can finish, compile and check on its own, in at most about one day.

1. **Follow the layers, bottom-up**, so each task only depends on earlier ones:
   enums + config ScriptableObject (+ asset) → save data → core logic + public API → integration hooks →
   UI screens (one task per screen, prefab included) → entry points on other screens → analytics →
   cheats → QA pass on the acceptance criteria.
   Merge layers that are tiny for this feature; split a layer that is more than about a day.
   A screen task builds the prefab from its PSD with `/create-ui` and carries the spec's `Nguồn UI` line
   (see the task format); its done criteria include "prefab dựng từ PSD" so a screen built without one cannot
   reach `Done`.
2. **Integration hooks**: one task per external source (each event/system the feature listens to). A source
   listed under spec section 9 (Dependencies) that does not exist yet gets status `Blocked` and names what it
   waits for; the core logic must still be testable without it (through the public API + cheats).
3. **Coverage, checked before writing**: every file in spec section 8 belongs to exactly one task; every
   item in sections 3-7 is done by some task; every acceptance criterion in section 12 is listed by the task
   that makes it pass (the final QA task re-runs them all).
4. **Little overlap**: two tasks that can run in parallel should not edit the same file. When they must
   (e.g. registering in a shared facade), say so in both.
5. **Link, don't copy**: point to spec sections (`mục 5.2`) instead of repeating their content. A task holds
   only what the spec does not: scope boundary, file list, order, done criteria.
6. **Open questions**: a task built on an assumption marked ⚠️ (Qn) lists that Qn, so whoever picks it up
   knows what may still change.

Size: `S` ≤ half a day, `M` ≈ one day, `L` > one day (an `L` usually means split it).
Status: `Todo`, `In Progress`, `Done`, `Blocked`, `Cancelled`.

---

## Index – `README.md`

```markdown
# [SPEC-<NNN>] <Tên tính năng> – Tasks

> Spec: [SPEC-<NNN> – <Tên tính năng>](../../Specs/SPEC-<NNN>_<FeatureName>.md)
> Tổng: <n> task · <x> Done · <y> In Progress · <z> Blocked

| ID | Task | Phụ thuộc | Size | Trạng thái |
|---|---|---|---|---|
| [SPEC-<NNN>-T01](SPEC-<NNN>-T01_<ShortName>.md) | <tên ngắn> | – | S | Todo |
| [SPEC-<NNN>-T02](SPEC-<NNN>-T02_<ShortName>.md) | <tên ngắn> | T01 | M | Todo |

## Thứ tự thực hiện

<Text diagram of the dependency order, showing which tasks can run in parallel, e.g.
T01 → T02 → T03 → (T04 ‖ T05 ‖ T06) → T09.>

## Blocked bởi phụ thuộc ngoài

<Table Task | Chờ gì (spec mục 9, #) or "Không có".>
```

---

## Task – `SPEC-<NNN>-T<NN>_<ShortName>.md`

Keep `## Mục tiêu` to 1-2 sentences: the board uses it as the task's description. Keep the
`Trạng thái:` label exactly as below: the board script reads it.

```markdown
# [SPEC-<NNN>-T<NN>] <Tên task>

> Spec: [SPEC-<NNN> – <Tên tính năng>](../../Specs/SPEC-<NNN>_<FeatureName>.md) · mục <x.y, ...>
> Phụ thuộc: <task ids, or "Không">
> Size: <S | M | L> · Trạng thái: <Todo | Blocked: <chờ gì>>
> Nguồn UI: <only for a task that builds a screen: the spec's line for that screen, e.g. `Docs/PSD/<UIName>.psd` | chưa có>

## Mục tiêu

<1-2 sentences: what exists / works after this task.>

## Phạm vi

- **Làm:** <bullets>
- **Không làm:** <what a reader might expect here but belongs to another task (name it)>

## File

| Thao tác | Đường dẫn |
|---|---|
| Tạo / Sửa | `<path>` |

## Ghi chú triển khai

<Only what the spec sections above do not already say: order inside the task, traps, which existing class
to look at. Leave it out if there is nothing to add.>

## Tiêu chí hoàn thành

- [ ] <checkable result, with numbers where the spec has them>
- [ ] <acceptance criteria from spec mục 12 this task makes pass: "Spec #3">
- [ ] <screen tasks only> Prefab dựng từ PSD bằng `/create-ui`.
- [ ] Console compile sạch, không warning mới.

## Câu hỏi mở liên quan

<Qn ids from spec mục 11 this task relies on, or "Không".>
```
