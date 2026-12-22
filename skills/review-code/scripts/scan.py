#!/usr/bin/env python3
"""Static scan of the project's C# for the rules machines can check (Tapbi project guidelines).

Usage (from the Unity project root):
  python3 -I scan.py --git [<base>]       # changed files vs <base> (default: HEAD = uncommitted work) + untracked
  python3 -I scan.py <file|folder> ...    # every line of these files
  options: --all-lines (with --git: report findings on unchanged lines too), --max <n> (default 150 lines)

Only `Assets/_Project/**/*.cs` is scanned; files managed by plugin skills (UIBuilder, AutoTest framework) are
skipped. With --git, findings are kept only on changed lines (file-level rules: when the file changed).

Output: one line per finding `<error|warn|nit> <RULE> <file>:<line> | <message> | <code>`, then
`SUMMARY files=<n> error=<n> warn=<n> nit=<n>` and `SAVE_CHECK=<done|skipped (...)>`. Findings are candidates:
the reviewer reads the code before reporting them. Standard library only.
"""
import argparse
import os
import re
import subprocess
import sys

ROOT_PREFIX = "Assets/_Project/"
SKIP = ("Assets/_Project/Editor/UIBuilder.cs", "Assets/_Project/Editor/AutoTest/Framework/",
        "Assets/_Project/Scripts/Utils/AutoTest/")
SAVE_DATA_DIR = "Assets/_Project/Scripts/Managers/Game/SaveManager/Data/"
SAVE_MANAGER = "Assets/_Project/Scripts/Managers/Game/SaveManager/SaveManager.cs"
SDK_DIR = "Assets/_Project/Scripts/Managers/Sdk/"
SDK_FACADE = SDK_DIR + "SdkServices.cs"
UI_COMMON_DIR = "Assets/_Project/Scripts/UI/_Common/"  # shared ads / IAP UI bases, installed with the SDK folder
MODULE_DIRS = {"HAS_METAL_ADS": SDK_DIR + "AdsManager/", "HAS_METAL_IAP": SDK_DIR + "InAppPurchase/",
               "HAS_METAL_GAME_ANALYTICS": SDK_DIR + "GameAnalytics/", "HAS_METAL_FIREBASE": SDK_DIR + "FirebaseManager/"}
BUILD_CONFIG_CLASS = re.compile(r"\bclass\s+\w+\s*:\s*BaseBuildConfig\b")  # public field name = native config key
UNITY_CLASS = re.compile(r"\bclass\s+\w+\s*(<[^>]*>)?\s*:\s*[^{]*\b(MonoBehaviour|ScriptableObject|Base[A-Z]\w*)")

HOT_METHOD = re.compile(r"\bvoid\s+(Update|LateUpdate|FixedUpdate|Tick|OnGUI)\s*\(")
METAL_MODULES = [  # (pattern, required define)
    (re.compile(r"\bSdkServices\.Ads\b|\busing\s+Metal\.Ads\b"), "HAS_METAL_ADS"),
    (re.compile(r"\bSdkServices\.IAP\b|\busing\s+Metal\.IAP\b"), "HAS_METAL_IAP"),
    (re.compile(r"\bSdkServices\.GameAnalytics\b|\busing\s+Metal\.GameAnalytics\b"), "HAS_METAL_GAME_ANALYTICS"),
    (re.compile(r"\bSdkServices\.(FirebaseAnalytics|RemoteConfig)\b|\busing\s+Metal\.Firebase\b"), "HAS_METAL_FIREBASE"),
]
FIND = re.compile(r"\bGameObject\.Find\w*\(|\bFind(Object|Objects|FirstObject|AnyObject)\w*\b|\.FindWithTag\(|"
                  r"\bCamera\.main\b|\btransform\.Find\(")
GET_COMPONENT = re.compile(r"\bGetComponents?(InChildren|InParent)?\s*<|\bGetComponents?(InChildren|InParent)?\s*\(\s*typeof")
SDK_DIRECT = re.compile(r"\b(MaxSdk\w*|GoogleMobileAds|Firebase\.\w+|AdjustSdk|Adjust\.\w+|UnityEngine\.Purchasing)\b")
EDITOR_API = re.compile(r"\busing\s+UnityEditor\b|\bUnityEditor\.|\b(EditorPrefs|AssetDatabase|EditorApplication|"
                        r"EditorUtility|PrefabUtility|SessionState|AutoTestSwitch)\b")
ALLOC = [
    (re.compile(r"\.(Where|Select|SelectMany|Any|All|First|FirstOrDefault|Last|LastOrDefault|OrderBy\w*|"
                r"GroupBy|ToList|ToArray|ToDictionary|Count|Sum|Min|Max|Distinct)\s*\("), "LINQ"),
    (re.compile(r"\bnew\s+(List|Dictionary|HashSet|Queue|Stack|LinkedList|SortedList)\s*<|\bnew\s+\w+\s*\[\s*\w"),
     "new collection / array"),
    (re.compile(r"\$\"|\bstring\.(Format|Concat|Join)\b|\"\s*\+|\+\s*\""), "string format / concat"),
    (re.compile(r"=>"), "lambda"),
    (re.compile(r"\.ToString\s*\("), "ToString"),
    (re.compile(r"\bDebug\.Log\w*\("), "Debug.Log"),
]
TWEEN_CALL = re.compile(r"\.DO[A-Z]\w*\s*\(|\bDOTween\.(To|Sequence)\s*\(|\bDOVirtual\.\w+\s*\(")
TWEEN_FIELD = re.compile(r"\b(Tween|Tweener|Sequence)\s+(_\w+)\s*[;=]")
EVENT_ADD = re.compile(r"([\w.\[\]]*\.?\b(On\w+|\w*(Event|Changed|Completed|Started|Succeeded|Failed)\w*))\s*\+=\s*([^;]+);")
PUBLIC_FIELD = re.compile(r"^\s*public\s+(?!(const|static|readonly|event|override|abstract|virtual|class|enum|struct|"
                          r"interface|partial|delegate|sealed|async|new)\b)[\w<>,.\[\]? ]+?\s+\w+\s*(=(?!>)|;)")
ASYNC_VOID = re.compile(r"\basync\s+void\s+(\w+)\s*\(")
UNITY_ENTRY = {"Awake", "Start", "OnEnable", "OnDisable", "OnDestroy", "Update", "OnApplicationPause",
               "OnApplicationFocus", "OnApplicationQuit"}
SAVE_FIELD = re.compile(r"\b(SaveValue|SaveList)\s*<.*>\s+(_\w+)\s*=")


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None


def strip_code(lines):
    """Lines with comments removed and string/char literal contents blanked (a `"` pair is kept)."""
    out, in_block = [], False
    for line in lines:
        res, i, n = [], 0, len(line)
        while i < n:
            if in_block:
                j = line.find("*/", i)
                if j < 0:
                    i = n
                else:
                    in_block, i = False, j + 2
                continue
            c = line[i]
            if line.startswith("//", i):
                break
            if line.startswith("/*", i):
                in_block, i = True, i + 2
                continue
            if c == '"' or (c in "$@" and i + 1 < n and line[i + 1] == '"'):
                prefix = ""
                while line[i] in "$@":
                    prefix += line[i]
                    i += 1
                i += 1
                res.append(prefix + '"')
                while i < n and line[i] != '"':
                    i += 2 if line[i] == "\\" and "@" not in prefix else 1
                res.append('"')
                i += 1
                continue
            if c == "'":
                j = i + 1
                while j < n and line[j] != "'":
                    j += 2 if line[j] == "\\" else 1
                res.append("' '")
                i = j + 1
                continue
            res.append(c)
            i += 1
        out.append("".join(res))
    return out


def define_state(lines):
    """Per line: list of (expression, in_else) of the enclosing #if blocks."""
    stack, states = [], []
    for line in lines:
        s = line.strip()
        if s.startswith("#if "):
            stack.append([s[4:], False])
        elif s.startswith("#elif "):
            if stack:
                stack[-1] = [s[6:], False]
        elif s.startswith("#else"):
            if stack:
                stack[-1][1] = True
        elif s.startswith("#endif"):
            if stack:
                stack.pop()
        states.append([tuple(x) for x in stack])
    return states


def inside(state, symbol):
    for expr, in_else in state:
        if in_else:
            continue
        if re.search(r"(?<!!)\b" + symbol + r"\b", expr) and not re.search(r"!\s*" + symbol + r"\b", expr):
            return True
    return False


def hot_lines(code):
    hot = set()
    for i, line in enumerate(code):
        if not HOT_METHOD.search(line):
            continue
        depth, started = 0, False
        for j in range(i, len(code)):
            depth += code[j].count("{") - code[j].count("}")
            if "{" in code[j]:
                started = True
            if started:
                hot.add(j)
                if depth <= 0:
                    break
            elif ";" in code[j] or "=>" in code[j]:  # expression-bodied or abstract
                hot.add(j)
                break
    return hot


def statement(code, i):
    text, j = "", i
    while j < len(code):
        text += code[j]
        if ";" in code[j]:
            break
        j += 1
    return text


class Scanner:
    def __init__(self, max_lines):
        self.findings, self.max = [], max_lines

    def add(self, sev, rule, path, line_no, msg, src):
        self.findings.append((sev, rule, path, line_no, msg, src.strip()[:120]))

    def scan(self, path, changed):
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
        code = strip_code(lines)
        defs = define_state(lines)
        hot = hot_lines(code)
        editor = "/Editor/" in path
        whole = "\n".join(code)
        unity_class = bool(UNITY_CLASS.search(whole))
        build_config = bool(BUILD_CONFIG_CLASS.search(whole))
        keep = (lambda i: True) if changed is None else (lambda i: (i + 1) in changed)
        file_changed = changed is None or bool(changed)

        def add(sev, rule, i, msg):
            if keep(i):
                self.add(sev, rule, path, i + 1, msg, lines[i])

        for i, c in enumerate(code):
            if not c.strip() or c.lstrip().startswith("#"):
                continue
            is_editor_block = editor or inside(defs[i], "UNITY_EDITOR")
            if not editor and re.search(r"\bclass\s+\w+[^:{]*:\s*MonoBehaviour\b", c):
                add("error", "MONO", i, "kế thừa MonoBehaviour thường: dùng BaseMonoBehaviour / BaseUI / BaseButton / BaseText")
            if not is_editor_block:
                if EDITOR_API.search(c):
                    add("error", "EDITOR_API", i, "API Editor ngoài #if UNITY_EDITOR: build lỗi")
                if re.search(r"\bPlayerPrefs\.", c):
                    add("error", "PLAYERPREFS", i, "PlayerPrefs: dùng SaveValue trong DataSave")
                if FIND.search(c):
                    add("error" if i in hot else "warn", "FIND", i,
                        "Find*/Camera.main ở runtime" + (" trong Update/Tick" if i in hot else "") +
                        ": wire bằng AutoReference / facade")
                if GET_COMPONENT.search(c):
                    add("error" if i in hot else "warn", "GET_COMPONENT", i,
                        "GetComponent ở runtime" + (" trong Update/Tick" if i in hot else "") +
                        ": dùng [SerializeField] + AutoReference ([Get], [GetInChildren]…)")
                if i in hot:
                    for rx, what in ALLOC:
                        if rx.search(c):
                            add("error", "ALLOC", i, f"cấp phát mỗi frame ({what}) trong Update/Tick")
                            break
                if not path.startswith(SDK_DIR) and SDK_DIRECT.search(c):
                    add("error", "SDK_DIRECT", i, "gọi SDK trực tiếp: đi qua SdkServices")
                if re.search(r"^\s*namespace\s", c):
                    add("warn", "NAMESPACE", i, "script project không dùng namespace (global)")
                m = PUBLIC_FIELD.search(c)
                if m and unity_class and not build_config and not path.startswith(SAVE_DATA_DIR):
                    add("warn", "PUBLIC_FIELD", i, "public field: [SerializeField] private _name + property chỉ đọc")
            for rx, symbol in METAL_MODULES:
                # A module's own wrapper folder, the SdkServices facade and UI/_Common go away with the SDK: not checked.
                if path == SDK_FACADE or path.startswith((MODULE_DIRS[symbol], UI_COMMON_DIR)):
                    continue
                if rx.search(c) and not inside(defs[i], symbol):
                    add("warn", "METAL_IF", i, f"module tùy chọn ngoài #if {symbol}: không compile được khi bỏ module")
            if TWEEN_CALL.search(c) and not editor:
                st = statement(code, i)
                if "_Container" in st.split("DO")[0]:
                    add("error", "TWEEN_CONTAINER", i, "tween _Container của BaseUI: BaseUI đã tự animate, tween phần tử bên trong")
                elif "SetLink(" not in st:
                    add("warn", "TWEEN_LINK", i, "tween không SetLink(gameObject)")
            m = ASYNC_VOID.search(c)
            if m and m.group(1) not in UNITY_ENTRY and not m.group(1).startswith("On"):
                add("warn", "ASYNC_VOID", i, "async void ngoài entry point Unity: trả Task / UniTask, bắt exception")
            if re.search(r"\bthis\.", c):
                add("nit", "THIS", i, "không dùng this.")

        if file_changed and not editor:
            for m in TWEEN_FIELD.finditer(whole):
                name = m.group(2)
                if not re.search(re.escape(name) + r"\s*\??\.\s*Kill\s*\(", whole) and "DOKill(" not in whole:
                    i = whole[:m.start()].count("\n")
                    self.add("warn", "TWEEN_KILL", path, i + 1, f"{name} không Kill() (OnDisable / trước khi chạy lại)", lines[i])
            for i, c in enumerate(code):
                m = EVENT_ADD.search(c)
                if not m:
                    continue
                left, right = m.group(1), m.group(4).strip()
                if "=>" in right or right.startswith("delegate"):
                    self.add("warn", "EVENT_LAMBDA", path, i + 1, "đăng ký event bằng lambda: không gỡ được", lines[i])
                elif not re.search(re.escape(left) + r"\s*-=\s*" + re.escape(right), whole):
                    self.add("warn", "EVENT_UNSUB", path, i + 1, f"{left} += không có -= tương ứng (OnDisable/OnDestroy)", lines[i])

        if path.startswith(SAVE_DATA_DIR) and file_changed:
            for i, c in enumerate(code):
                if re.search(r"^\s*public\s+(?!(partial|class|static|enum)\b)", c):
                    self.add("warn", "SAVE_DATA", path, i + 1,
                             "data class chỉ có [SerializeField] private SaveValue/SaveList: property do source generator tạo, logic ở manager",
                             lines[i])

    def save_renames(self, base, changed_files):
        """Saved field names removed / renamed vs base without a SaveManager VERSION bump."""
        for path in changed_files:
            if not path.startswith(SAVE_DATA_DIR) or not path.endswith(".cs"):
                continue
            old = run(["git", "show", f"{base}:{path}"])
            if old is None:
                continue
            new = open(path, encoding="utf-8", errors="replace").read() if os.path.exists(path) else ""
            gone = {m.group(2) for m in SAVE_FIELD.finditer(old)} - {m.group(2) for m in SAVE_FIELD.finditer(new)}
            if not gone:
                continue
            old_v = re.search(r"VERSION\s*=\s*(\d+)", run(["git", "show", f"{base}:{SAVE_MANAGER}"]) or "")
            new_v = re.search(r"VERSION\s*=\s*(\d+)", open(SAVE_MANAGER, encoding="utf-8").read()) if os.path.exists(SAVE_MANAGER) else None
            bumped = old_v and new_v and int(new_v.group(1)) > int(old_v.group(1))
            self.add("warn" if bumped else "error", "SAVE_RENAME", path, 1,
                     f"field save bị đổi tên / xoá: {', '.join(sorted(gone))}" +
                     (" (VERSION đã tăng: kiểm Migrate)" if bumped else ": mất dữ liệu người chơi, cần SaveManager.VERSION + Migrate"),
                     "")

    def print(self, nfiles, save_check):
        order = {"error": 0, "warn": 1, "nit": 2}
        rows = sorted(self.findings, key=lambda f: (order[f[0]], f[2], f[3]))
        for f in rows[:self.max]:
            print(f"{f[0]} {f[1]} {f[2]}:{f[3]} | {f[4]} | {f[5]}")
        if len(rows) > self.max:
            print(f"... {len(rows) - self.max} more (raise --max or scan fewer files)")
        count = {k: sum(1 for f in rows if f[0] == k) for k in order}
        print(f"SUMMARY files={nfiles} error={count['error']} warn={count['warn']} nit={count['nit']}")
        print(f"SAVE_CHECK={save_check}")


def git_changes(base):
    """{path: set(changed line numbers) | None (= whole file)} for .cs files changed vs base, plus untracked."""
    if run(["git", "rev-parse", "--is-inside-work-tree"]) is None:
        return None
    diff = run(["git", "diff", "-U0", "--no-color", base, "--", ROOT_PREFIX]) or ""
    files, cur = {}, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else None
            if cur:
                files.setdefault(cur, set())
        elif line.startswith("@@") and cur:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            start, count = int(m.group(1)), int(m.group(2) or 1)
            files[cur].update(range(start, start + count))
    for path in (run(["git", "ls-files", "--others", "--exclude-standard", "--", ROOT_PREFIX]) or "").splitlines():
        files[path] = None
    return {p: v for p, v in files.items() if p.endswith(".cs")}


def collect(paths):
    out = []
    for p in paths:
        p = p.rstrip("/")
        if os.path.isdir(p):
            for d, _, fs in os.walk(p):
                out += [os.path.join(d, f) for f in fs if f.endswith(".cs")]
        elif p.endswith(".cs") and os.path.exists(p):
            out.append(p)
    return sorted({os.path.relpath(p).replace(os.sep, "/") for p in out})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--git", nargs="?", const="HEAD")
    ap.add_argument("--all-lines", action="store_true")
    ap.add_argument("--max", type=int, default=150)
    a = ap.parse_args()
    if not os.path.isdir("Assets"):
        print("ERROR: run from the Unity project root")
        sys.exit(2)

    sc = Scanner(a.max)
    if a.git:
        changes = git_changes(a.git)
        if changes is None:
            print("ERROR: not a git repository: pass files or folders instead")
            sys.exit(2)
        targets = {p: (None if a.all_lines else v) for p, v in changes.items() if os.path.exists(p)}
    else:
        targets = {p: None for p in collect(a.paths or [ROOT_PREFIX])}
    targets = {p: v for p, v in targets.items() if p.startswith(ROOT_PREFIX) and not p.startswith(SKIP)}
    for path, changed in sorted(targets.items()):
        sc.scan(path, changed)
    if a.git:
        sc.save_renames(a.git, list(targets))
        save_check = "done"
    else:
        save_check = "skipped (no git base: renamed save fields cannot be detected)"
    sc.print(len(targets), save_check)


if __name__ == "__main__":
    main()
