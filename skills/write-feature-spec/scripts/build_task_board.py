#!/usr/bin/env python3
"""Build the project-wide task board from the task files.

Usage: python3 -I build_task_board.py [Docs/Tasks]

The task files are the single source of truth for status. This script:
- writes `<tasks root>/README.md`: a progress summary per spec, then one table per spec with
  ID, name, description (the task's "Mục tiêu") and status;
- re-syncs the status column and the "Tổng" line of each spec's own index
  (`<tasks root>/SPEC-<NNN>_<Feature>/README.md`), so the three never drift.

Standard library only.
"""
import datetime
import os
import re
import sys

STATUSES = ["Done", "In Progress", "Todo", "Blocked", "Cancelled"]
TASK_FILE = re.compile(r"^(SPEC-\d{3}-T\d{2})_.+\.md$")
SPEC_DIR = re.compile(r"^(SPEC-\d{3})_.+$")


def cell(text):
    return text.replace("|", "\\|").replace("\n", " ").strip()


def normalize(status):
    for s in STATUSES:
        if status.lower().startswith(s.lower()):
            return s
    return status or "?"


def parse_task(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    title = ""
    status = ""
    goal = []
    in_goal = False
    for line in lines:
        if not title and line.startswith("# "):
            title = re.sub(r"^#\s*\[[^\]]+\]\s*", "", line).strip()
        m = re.search(r"Trạng thái:\s*(.+)$", line)
        if m and not status:
            status = m.group(1).strip()
        if line.startswith("## "):
            in_goal = line.strip() == "## Mục tiêu"
            continue
        if in_goal and line.strip():
            goal.append(line.strip())
    return title, status, " ".join(goal)


def rebuild_blocked_table(text, spec):
    """Regenerate the index's "Blocked bởi phụ thuộc ngoài" section from the task statuses."""
    heading = "## Blocked bởi phụ thuộc ngoài"
    start = text.find(heading)
    if start < 0:
        return text
    end = text.find("\n## ", start + len(heading))
    rows = []
    for t in spec["tasks"]:
        if t["norm"] == "Blocked":
            reason = t["status"].split(":", 1)[1].strip() if ":" in t["status"] else "–"
            rows.append(f"| [{t['id']}]({t['file']}) | {cell(reason)} |")
    body = ["| Task | Chờ gì (spec mục 9) |", "|---|---|"] + rows if rows else ["Không có."]
    section = heading + "\n\n" + "\n".join(body) + "\n"
    return text[:start] + section + (text[end:] if end >= 0 else "")


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "Docs/Tasks"
    if not os.path.isdir(root):
        print(f"ERROR: {root} not found")
        sys.exit(1)

    specs = []
    for d in sorted(os.listdir(root)):
        m = SPEC_DIR.match(d)
        folder = os.path.join(root, d)
        if not m or not os.path.isdir(folder):
            continue
        spec_id = m.group(1)
        index_path = os.path.join(folder, "README.md")
        name = d.split("_", 1)[1]
        if os.path.exists(index_path):
            first = open(index_path, encoding="utf-8").readline()
            t = re.match(r"#\s*\[[^\]]+\]\s*(.+?)(\s+–\s+Tasks)?\s*$", first)
            if t:
                name = t.group(1)
        tasks = []
        for f in sorted(os.listdir(folder)):
            tm = TASK_FILE.match(f)
            if tm:
                title, status, goal = parse_task(os.path.join(folder, f))
                tasks.append(dict(id=tm.group(1), file=f, title=title, status=status,
                                  norm=normalize(status), goal=goal))
        specs.append(dict(id=spec_id, dir=d, name=name, tasks=tasks, index=index_path))

    # Board
    out = ["# Task board", "",
           "> Tự sinh bởi `build_task_board.py` từ các file task. Không sửa tay: đổi trạng thái trong file task "
           "(dòng `Trạng thái:`) rồi chạy lại script.",
           f"> Cập nhật: {datetime.date.today().isoformat()}", "",
           "## Tổng quan", "",
           "| Spec | Tổng | " + " | ".join(STATUSES) + " | Tiến độ |",
           "|---|---|" + "---|" * len(STATUSES) + "---|"]
    for s in specs:
        counts = {k: sum(1 for t in s["tasks"] if t["norm"] == k) for k in STATUSES}
        active = len(s["tasks"]) - counts["Cancelled"]
        pct = round(100 * counts["Done"] / active) if active else 0
        out.append(f"| [{s['id']} – {cell(s['name'])}]({s['dir']}/README.md) | {len(s['tasks'])} | "
                   + " | ".join(str(counts[k]) for k in STATUSES) + f" | {pct}% |")
        s["counts"] = counts
    for s in specs:
        out += ["", f"## {s['id']} – {s['name']}", "",
                "| ID | Tên | Mô tả | Trạng thái |", "|---|---|---|---|"]
        for t in s["tasks"]:
            out.append(f"| [{t['id']}]({s['dir']}/{t['file']}) | {cell(t['title'])} | {cell(t['goal'])} | "
                       f"{cell(t['status'])} |")
    out.append("")
    board = os.path.join(root, "README.md")
    new_board = "\n".join(out)
    old_board = open(board, encoding="utf-8").read() if os.path.exists(board) else ""
    date_line = re.compile(r"^> Cập nhật: .*$", re.M)
    if date_line.sub("", old_board) != date_line.sub("", new_board):
        open(board, "w", encoding="utf-8").write(new_board)

    # Re-sync each spec's own index
    for s in specs:
        if not os.path.exists(s["index"]):
            continue
        by_id = {t["id"]: t["norm"] for t in s["tasks"]}
        lines = open(s["index"], encoding="utf-8").read().split("\n")
        for i, line in enumerate(lines):
            m = re.match(r"^\| \[(SPEC-\d{3}-T\d{2})\]\(", line)
            if m and m.group(1) in by_id:
                parts = line.rstrip().rstrip("|").rstrip().split(" | ")
                # Only the main table (ID | Task | Phụ thuộc | Size | Trạng thái), not the Blocked table.
                if len(parts) == 5:
                    parts[-1] = by_id[m.group(1)]
                    lines[i] = " | ".join(parts) + " |"
            elif line.startswith("> Tổng:"):
                c = s["counts"]
                lines[i] = (f"> Tổng: {len(s['tasks'])} task · {c['Done']} Done · {c['In Progress']} In Progress · "
                            f"{c['Blocked']} Blocked")
        text = "\n".join(lines)
        text = rebuild_blocked_table(text, s)
        open(s["index"], "w", encoding="utf-8").write(text)

    total = sum(len(s["tasks"]) for s in specs)
    print(f"OK {board}: {len(specs)} spec, {total} task")


if __name__ == "__main__":
    main()
