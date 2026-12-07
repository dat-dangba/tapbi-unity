"""PostToolUse hook for mcp__unity-mcp__Unity_RunCommand and Unity_GetConsoleLogs: shrink the output before the
model reads it.

Unity_GetConsoleLogs: every entry comes with its stack trace and the same message is often logged hundreds of times
(an unfiltered call easily returns ~90k characters). This keeps one line per distinct message (type, count, first
line, cut at 300 chars), errors first, at most 40 lines, without stack traces.

Unity_RunCommand:
The unity-mcp answer echoes the whole command back (`localFixedCode`) and wraps the logs in a JSON string, so a
JSON report logged by UIBuilder arrives escaped twice. This keeps only what the model needs:
  OK | COMPILATION_FAILED | EXECUTION_FAILED, then the compiler errors or the logs, unescaped; a JSON report in
  the logs is re-printed on one line with floats rounded to 1 decimal.
The output keeps the shape the tool gave (list of content blocks, string, or dict with `content`). Anything it
does not recognise is left alone (exit 0, no output). Standard library only.
Debug: TAPBI_HOOK_DUMP=1 writes the hook input to $TMPDIR/tapbi-unity-hook-input.json.
"""
import json
import os
import sys
import tempfile


def _round(o):
    if isinstance(o, float):
        return round(o, 1)
    if isinstance(o, list):
        return [_round(x) for x in o]
    if isinstance(o, dict):
        return {k: _round(v) for k, v in o.items()}
    return o


def _compact_logs(logs):
    logs = (logs or "").strip()
    single = logs.startswith("[Log] ") and "\n[" not in logs  # one plain log entry: drop its "[Log] " prefix
    body = logs[len("[Log] "):] if single else logs
    if single and body.startswith(("{", "[")):
        try:
            return json.dumps(_round(json.loads(body)), ensure_ascii=False, separators=(",", ":"))
        except ValueError:
            pass
    return body


MAX_CONSOLE_LINES = 40
MAX_LINE = 300
TYPE_ORDER = {"Exception": 0, "Error": 1, "Assert": 2, "Warning": 3}


def compact_console(data):
    """Short form of a Unity_GetConsoleLogs answer: one line per distinct message, errors first."""
    groups = {}
    for entry in data["logs"]:
        if not isinstance(entry, dict):
            continue
        kind = str(entry.get("type") or "Log")
        first = str(entry.get("message") or "").strip().split("\n")[0].strip()
        if len(first) > MAX_LINE:
            first = first[:MAX_LINE] + "…"
        key = (kind, first)
        if key in groups:
            groups[key][0] += 1
        else:
            groups[key] = [1, len(groups)]
    rows = sorted(groups.items(), key=lambda kv: (TYPE_ORDER.get(kv[0][0], 9), kv[1][1]))
    head = "LOGS total=%s errors=%s warnings=%s distinct=%d (stack traces dropped)" % (
        data.get("totalCount", len(data["logs"])), data.get("errorCount", "?"), data.get("warningCount", "?"),
        len(rows))
    lines = [head]
    for (kind, first), (count, _) in rows[:MAX_CONSOLE_LINES]:
        lines.append("%s%s | %s" % (kind, " x%d" % count if count > 1 else "", first))
    if len(rows) > MAX_CONSOLE_LINES:
        lines.append("... %d more distinct messages (call again with logTypes: \"error\")" % (len(rows) - MAX_CONSOLE_LINES))
    return "\n".join(lines)


def compact(text):
    """Return the short form of one Unity_RunCommand / Unity_GetConsoleLogs answer, or None when it is neither."""
    t = text.strip()
    for tag in ("<error>", "</error>"):
        t = t.replace(tag, "")
    try:
        d = json.loads(t)
    except ValueError:
        return None
    if not isinstance(d, dict) or not isinstance(d.get("data"), dict):
        return None
    data = d["data"]
    if isinstance(data.get("logs"), list) and "totalCount" in data:
        return compact_console(data)
    if "localFixedCode" not in data and "executionLogs" not in data and "compilationLogs" not in data:
        return None
    if data.get("isCompilationSuccessful") is False:
        return "COMPILATION_FAILED\n" + (data.get("compilationLogs") or d.get("error") or "").strip()
    logs = _compact_logs(data.get("executionLogs"))
    if data.get("isExecutionSuccessful") is False or d.get("success") is False:
        extra = (d.get("error") or data.get("result") or "").strip()
        return "\n".join(x for x in ("EXECUTION_FAILED", logs, extra) if x)
    return "OK\n" + logs if logs else "OK"


def rewrite(resp):
    """Same shape as resp with the text compacted, or None to keep the original."""
    if isinstance(resp, str):
        c = compact(resp)
        return c if c is not None and len(c) < len(resp) else None
    if isinstance(resp, dict) and isinstance(resp.get("content"), list):
        new = rewrite(resp["content"])
        return None if new is None else dict(resp, content=new)
    if isinstance(resp, list):
        idx = [i for i, b in enumerate(resp) if isinstance(b, dict) and b.get("type") == "text"]
        if len(idx) != 1:
            return None
        old = resp[idx[0]].get("text", "")
        c = compact(old)
        if c is None or len(c) >= len(old):
            return None
        out = list(resp)
        out[idx[0]] = dict(resp[idx[0]], text=c)
        return out
    return None


def main():
    try:
        inp = json.load(sys.stdin)
    except ValueError:
        return
    if os.environ.get("TAPBI_HOOK_DUMP"):
        with open(os.path.join(tempfile.gettempdir(), "tapbi-unity-hook-input.json"), "w", encoding="utf-8") as f:
            json.dump(inp, f, ensure_ascii=False, indent=1)
    new = rewrite(inp.get("tool_response"))
    if new is None:
        return
    json.dump({"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedMCPToolOutput": new}}, sys.stdout,
              ensure_ascii=False)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # never break the tool call: keep the original output
        pass
