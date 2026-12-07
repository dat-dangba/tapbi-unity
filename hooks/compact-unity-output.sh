#!/bin/bash
# PostToolUse (mcp__unity-mcp__Unity_RunCommand, Unity_GetConsoleLogs): shrink the tool output, see compact_unity_output.py.
# No Python 3 on this machine: stay silent, the original output is used.
dir="$(cd "$(dirname "$0")" && pwd)"
for py in python3 python; do
  if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(sys.version_info < (3, 6))' 2>/dev/null; then
    exec "$py" -I -B "$dir/compact_unity_output.py"
  fi
done
cat >/dev/null
exit 0
