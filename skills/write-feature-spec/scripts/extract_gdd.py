#!/usr/bin/env python3
"""Extract a GDD HTML export (Google Sheets "Web page" export) into readable text.

Usage: python3 -I extract_gdd.py "<path/to/Feature.html>"

Prints:
- Every non-empty table row as `R<row>: c<col>=<text> ...` (R = the sheet's row number). Only <td> cells count (the sheet's
  row/column header <th> cells are skipped), so c0 = sheet column A. colspan and rowspan are
  resolved, so values in merged-cell tables line up per column.
- Line breaks inside a cell are shown as " / ".
- The list of images (paths relative to the HTML file) to open with the Read tool, plus images of the
  same sheet in the resources folder that the HTML does not reference.
- "NO TEXT" when the sheet has no cell text at all (image-only GDD).
"""
import html
import os
import re
import sys


def clean(cell_html):
    text = re.sub(r"<br\s*/?>", " / ", cell_html)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)

    src = open(sys.argv[1], encoding="utf-8").read()
    src = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", src, flags=re.S)

    printed = 0
    occupied = {}  # (row, col) taken by a rowspan from an earlier row
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", src, flags=re.S)
    for r, row in enumerate(rows, 1):
        col = 0
        out = []
        for attrs, body in re.findall(r"<td([^>]*)>(.*?)</td>", row, flags=re.S):
            while (r, col) in occupied:
                col += 1
            cs = re.search(r'colspan="(\d+)"', attrs)
            rs = re.search(r'rowspan="(\d+)"', attrs)
            colspan = int(cs.group(1)) if cs else 1
            rowspan = int(rs.group(1)) if rs else 1
            for dr in range(1, rowspan):
                for dc in range(colspan):
                    occupied[(r + dr, col + dc)] = True
            text = clean(body)
            if text:
                out.append(f"c{col}={text}")
            col += colspan
        # Label with the sheet's own row number (the <th> header cell) when there is one.
        header = re.search(r"<th[^>]*>(.*?)</th>", row, flags=re.S)
        label = clean(header.group(1)) if header else ""
        if out:
            printed += 1
            print(f"R{label if label.isdigit() else '?' + str(r)}: " + " | ".join(out))

    if printed == 0:
        print("NO TEXT: this sheet has no cell text; its content is only in the images below.")

    images = re.findall(r"<img[^>]*src=['\"]([^'\"]+)['\"][^>]*>", src)
    if images:
        print("\nIMAGES:")
        for img in images:
            size = re.search(rf"src=['\"]{re.escape(img)}['\"][^>]*height='(\d+)'[^>]*width='(\d+)'", src)
            print(f"- {img}" + (f" ({size.group(2)}x{size.group(1)})" if size else ""))

    # Images exported for this sheet (same image_<sheetId>_ prefix) but not referenced by the HTML,
    # e.g. drawings or images over cells. They often hold mockups too.
    base_dir = os.path.dirname(os.path.abspath(sys.argv[1]))
    prefixes = {m.group(1) for m in (re.match(r"(.*image_\d+_)", i) for i in images) if m}
    extra = []
    for prefix in prefixes:
        folder = os.path.join(base_dir, os.path.dirname(prefix))
        name = os.path.basename(prefix)
        if os.path.isdir(folder):
            for f in sorted(os.listdir(folder)):
                rel = os.path.join(os.path.dirname(prefix), f)
                if f.startswith(name) and rel not in images:
                    extra.append(rel)
    if extra:
        print("\nUNREFERENCED IMAGES (same sheet, not placed in the HTML):")
        for rel in extra:
            print(f"- {rel}")


if __name__ == "__main__":
    main()
