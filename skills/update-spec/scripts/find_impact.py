#!/usr/bin/env python3
"""List what a change to a spec touches: spec lines, tasks (with status), auto test scenarios.

Usage (from the project root):
  python3 -I find_impact.py <SPEC-NNN | Docs/Specs/SPEC-NNN_X.md>                 # every open question
  python3 -I find_impact.py SPEC-001 --q Q1,Q3                                     # these questions only
  python3 -I find_impact.py SPEC-001 --grep "1000" --grep "UnlimitedLives"         # free-form change: find text

Output, per question: its row in spec section 11 (open / answered), the spec lines citing it (with the section
they are in), the tasks citing it (status), and the auto test scenarios of those tasks. Then the ⚠️ lines of the
spec that cite no question (UNLINKED). With --grep: matching lines in the spec and the tasks.
Standard library only.
"""
import argparse
import glob
import os
import re
import sys

Q_REF = re.compile(r"\bQ(\d+)\b")
SCENARIO_DIR = "Assets/_Project/Editor/AutoTest/Scenarios"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def find_spec(arg):
    if arg.endswith(".md") and os.path.exists(arg):
        return arg
    hits = sorted(glob.glob(f"Docs/Specs/{arg}_*.md"))
    return hits[0] if hits else None


def cut(text, n=140):
    text = text.strip()
    return text if len(text) <= n else text[:n] + "…"


def parse_questions(lines):
    """Rows of the section-11 table: {n: dict(question, proposal, answer, line)}; plus the section's line range."""
    start = next((i for i, l in enumerate(lines) if re.match(r"^##\s+11\.", l)), None)
    if start is None:
        return {}, (None, None), False
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    header, rows = None, {}
    for i in range(start, end):
        line = lines[i].strip()
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        m = re.match(r"^Q(\d+)$", cells[0])
        if not m:
            continue
        get = lambda name: next((cells[k] for k, h in enumerate(header) if name in h and k < len(cells)), "")
        answer = get("trả lời")
        rows[int(m.group(1))] = dict(question=get("câu hỏi"), proposal=get("đề xuất"),
                                     answer="" if answer in ("", "-", "–") else answer, line=i + 1)
    return rows, (start, end), bool(header and any("trả lời" in h for h in header))


def section_of(lines, index):
    for i in range(index, -1, -1):
        if re.match(r"^#{2,3}\s", lines[i]):
            return lines[i].lstrip("#").strip()
    return "-"


def task_status(lines):
    for l in lines:
        m = re.search(r"Trạng thái:\s*(.+)$", l)
        if m:
            return m.group(1).strip()
    return "?"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--q", default="")
    ap.add_argument("--grep", action="append", default=[])
    a = ap.parse_args()

    spec = find_spec(a.spec)
    if not spec:
        print(f"ERROR: spec not found: {a.spec}")
        sys.exit(2)
    spec_id = re.match(r"(SPEC-\d{3})", os.path.basename(spec)).group(1)
    lines = read(spec)
    questions, (s11, e11), has_answer_col = parse_questions(lines)
    task_dir = os.path.join("Docs/Tasks", os.path.basename(spec)[:-3])
    tasks = []
    for f in sorted(glob.glob(os.path.join(task_dir, f"{spec_id}-T*_*.md"))):
        tl = read(f)
        tid = re.match(r"(SPEC-\d{3}-T\d{2})", os.path.basename(f)).group(1)
        tasks.append(dict(id=tid, file=f, lines=tl, status=task_status(tl),
                          name=os.path.basename(f)[len(tid) + 1:-3]))
    scenarios = {}
    for f in glob.glob(os.path.join(SCENARIO_DIR, "**", "*.cs"), recursive=True):
        for m in re.finditer(r'TaskId\s*=>\s*"(SPEC-\d{3}-T\d{2})"', open(f, encoding="utf-8").read()):
            scenarios.setdefault(m.group(1), []).append(f)

    open_n = sum(1 for q in questions.values() if not q["answer"])
    print(f"SPEC {spec_id} {spec}")
    print(f"QUESTIONS total={len(questions)} open={open_n} answered={len(questions) - open_n} "
          f"answer_column={'yes' if has_answer_col else 'no'}")
    print(f"TASKS {task_dir} ({len(tasks)})")

    wanted = {int(x) for x in re.findall(r"\d+", a.q)} if a.q else None
    if not a.grep or wanted:
        for n in sorted(questions):
            if wanted is not None and n not in wanted:
                continue
            if wanted is None and questions[n]["answer"]:
                continue
            q = questions[n]
            state = f"ANSWERED: {cut(q['answer'], 80)}" if q["answer"] else "OPEN"
            print(f"\nQ{n} {state} | L{q['line']} | {cut(q['question'], 120)} | đề xuất tạm: {cut(q['proposal'], 80)}")
            for i, l in enumerate(lines):
                if s11 is not None and s11 <= i < e11:
                    continue
                if n in {int(x) for x in Q_REF.findall(l)}:
                    print(f"  spec L{i + 1} [{cut(section_of(lines, i), 40)}] {cut(l)}")
            for t in tasks:
                if any(n in {int(x) for x in Q_REF.findall(l)} for l in t["lines"]):
                    sc = ", ".join(scenarios.get(t["id"], [])) or "-"
                    print(f"  task {t['id']} {t['name']} [{t['status']}] scenarios: {sc}")
        unlinked = [(i, l) for i, l in enumerate(lines)
                    if "⚠️" in l and not Q_REF.search(l) and not (s11 is not None and s11 <= i < e11)]
        if unlinked and wanted is None:
            print("\nUNLINKED ⚠️ (assumptions citing no question):")
            for i, l in unlinked:
                print(f"  spec L{i + 1} [{cut(section_of(lines, i), 40)}] {cut(l)}")

    for g in a.grep:
        rx = re.compile(re.escape(g), re.I)
        print(f"\nGREP '{g}'")
        for i, l in enumerate(lines):
            if rx.search(l):
                print(f"  spec L{i + 1} [{cut(section_of(lines, i), 40)}] {cut(l)}")
        for t in tasks:
            for i, l in enumerate(t["lines"]):
                if rx.search(l):
                    print(f"  task {t['id']} [{t['status']}] L{i + 1} {cut(l)}")


if __name__ == "__main__":
    main()
