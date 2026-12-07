# Spec template

The fixed outline for every spec. Keep the section order and numbering so readers always know where to look.
A section that does not apply to the feature keeps its heading with one line "Không áp dụng: <lý do>"; never
delete it (it shows the point was considered, not forgotten). Sub-sections (x.y) are added or dropped per
feature.

Headings and fixed labels below are the output text (Vietnamese). Text in `<…>` is guidance: replace it with
real content, in Vietnamese.

---

```markdown
# [SPEC-<NNN>] <Tên tính năng> – Technical Spec

> ID: `SPEC-<NNN>`
> Nguồn: `Docs/GDD/<File>.html` (GDD + mockup `resources/<ảnh>`).
> Liên quan: `<GDD khác>.html` (<what it was used to look up>), ...
> Trạng thái: **Draft** – còn các câu hỏi mở ở mục 11, cần GD chốt trước khi code.
> Tasks: [`Docs/Tasks/SPEC-<NNN>_<FeatureName>/`](../Tasks/SPEC-<NNN>_<FeatureName>/README.md)

---

## 1. Tóm tắt

<2-3 sentences: what the feature is, what the player does, what they get.>

| Thuộc tính | Giá trị |
|---|---|
| Mở khóa | <condition, with the matching code expression> |
| <other core attributes from the GDD: duration, repetition, limits...> | <...> |

---

## 2. Vòng đời / luồng chính

<Feature with states or a time limit: state diagram (text), which existing base system it uses and how it is
configured, table State → meaning → what the entry point shows.
Feature without states: the user flow step by step (text diagram) and where it is entered from.>

### 2.x. <Triggers / special moments>
<Quote the GDD sentence in *"..."*, then turn it into concrete conditions.>

---

## 3. Dữ liệu cấu hình

### 3.x. <New enums, if any>
<Table: Enum | Tên hiển thị (GDD) | meaning / source.>

### 3.x. <The GDD's numeric tables>
<Rewrite as clean markdown tables. Add a check table of totals, compared with the GDD's total row if any.
Add balance notes if you can draw any.>

### 3.x. <Rewards / prices / costs, if any>
<Table: Item | Giá trị (GDD) | data form in code (type × amount, in the unit the code uses).
Every GDD abbreviation is spelled out, with the file it was looked up in.>

### 3.x. Asset cấu hình
<Script + asset paths, skeleton code following the project's conventions, helper classes, what is
validated, how elements are identified and what must not change after release.>

---

## 4. Save data

<Data class file, skeleton fields + defaults following the project's save convention, the line registering
it in the root save, which fields reset when, which fields must never be renamed.>

---

## 5. Logic – `<MainClass>`

<File, where it lives in the scene/bootstrap, skeleton code, how other code reaches it.>

### 5.1. Public API
<Table Member | Mô tả.>

### 5.2. Quy tắc
<Bullets: conditions, limits, order of operations, which states allow each operation.>

### 5.3. Nguồn dữ liệu / tích hợp
<Table: Mục | Nguồn (which event/method) | Ghi chú. Mark what does not exist yet → section 9.>

### 5.x. <Other special flows>

---

## 6. UI

<One paragraph on the UI base class, prefab/script locations, how screens are opened, assets reused.>

### 6.x. `<UIName>`
Nguồn UI: <`Docs/PSD/<UIName>.psd` | `Docs/PSD/<File>.psd` (`--name <UIName>`) | chưa có>
<Per screen: which mockup, elements, display states, buttons (closable or not), data it listens to,
animation. Entry points on other screens (buttons, no PSD line): table Trạng thái | Hiển thị | Click.>

---

## 7. Analytics (đề xuất)

<Table Event | Khi | Params, using the project's analytics wrapper and its mandatory common params.>

---

## 8. Danh sách file

<Table Loại | Đường dẫn: every file created / changed, prefabs, assets, scene changes.>

---

## 9. Dependencies (chưa có trong code hiện tại)

<Table # | Cần | Hiện trạng. End with one sentence on how to start before they exist (e.g. API + cheats).>

---

## 10. Edge cases

<Table Tình huống | Xử lý. Consider those that apply: offline / device clock changed, app killed mid-action,
state changes while a screen is open or during gameplay, unlocked mid-way by an update, config changed while
a user is mid-way, a feature it depends on is not running, values past their limits.>

---

## 11. Câu hỏi mở cho GD

<Table # | Câu hỏi | Đề xuất tạm | Trả lời (`–` while open; `/update-spec` fills it). Every contradiction or
ambiguity in the GDD is here, and each place in the body that relies on an assumption is marked ⚠️ with its (Qn).>

---

## 12. Acceptance criteria / test

<Numbered list, each a checkable scenario: action → concrete result (numbers from the GDD).
Add a performance item if any code runs every frame.>

### Cheat (editor / dev build)
<Tools QA needs to test quickly: add progress/resources, skip time, force a state, reset.>

---

## 13. Lịch sử thay đổi

| Ngày | Thay đổi | Nguồn | Task |
|---|---|---|---|
| <YYYY-MM-DD> | Tạo spec | `Docs/GDD/<File>.html` | T01–T<NN> |
```

Later changes (answers from the designer, rule changes, a new GDD export) are applied with `/update-spec`, which
adds a row here.
