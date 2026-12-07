#!/usr/bin/env python3
"""Install / update the auto test framework in a Unity project.

Usage: python3 -I install.py [project_root]

Copies the skill's unity/ templates into the project when the installed copy differs in any way:
  unity/Runtime/*.cs -> Assets/_Project/Scripts/Utils/AutoTest/
  unity/Editor/*.cs  -> Assets/_Project/Editor/AutoTest/Framework/
Scenario files (Assets/_Project/Editor/AutoTest/Scenarios/) are never touched.
Prints one line per file (`up-to-date` | `INSTALLED`), then `CHANGED=0|1` (1 = Unity will recompile) and
`SCENARIOS=<n>` (scenario files already in the project). Standard library only.
"""
import filecmp
import os
import shutil
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = {
    "Runtime": "Assets/_Project/Scripts/Utils/AutoTest",
    "Editor": "Assets/_Project/Editor/AutoTest/Framework",
}
SCENARIO_DIR = "Assets/_Project/Editor/AutoTest/Scenarios"


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    if not (os.path.isdir(os.path.join(root, "Assets")) and os.path.isdir(os.path.join(root, "ProjectSettings"))):
        print(f"ERROR: not a Unity project root (needs Assets/ and ProjectSettings/): {root}")
        sys.exit(2)
    if not os.path.isdir(os.path.join(root, "Assets", "_Project")):
        print("ERROR: Assets/_Project not found (run /setup-unity-instructions first?)")
        sys.exit(2)

    changed = 0
    for sub, target in TARGETS.items():
        src_dir = os.path.join(SKILL, "unity", sub)
        dst_dir = os.path.join(root, target)
        for name in sorted(os.listdir(src_dir)):
            if not name.endswith(".cs"):
                continue
            src = os.path.join(src_dir, name)
            dst = os.path.join(dst_dir, name)
            rel = f"{target}/{name}"
            if os.path.exists(dst) and filecmp.cmp(src, dst, shallow=False):
                print(f"up-to-date {rel}")
                continue
            os.makedirs(dst_dir, exist_ok=True)
            shutil.copyfile(src, dst)
            changed = 1
            print(f"INSTALLED {rel}")

    count = 0
    scen = os.path.join(root, SCENARIO_DIR)
    for _, _, files in os.walk(scen):
        count += sum(1 for f in files if f.endswith(".cs"))
    print(f"CHANGED={changed}")
    print(f"SCENARIOS={count}")


if __name__ == "__main__":
    main()
