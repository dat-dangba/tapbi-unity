#!/usr/bin/env python3
"""Wait for an auto test run to finish, then print its result file.

Usage: python3 -I wait_result.py [result_file] [timeout_seconds]
       (defaults: Library/AutoTest/result.txt, 600)

Polls the file the AutoTestRunner writes until a line starts with "DONE ". Unity MCP is unreachable while Unity
reloads scripts on entering Play mode, so the run is followed through this file, not through MCP.
Exit 0 = DONE found; exit 2 = timeout (the file so far is printed, then a TIMEOUT line).
Standard library only.
"""
import os
import sys
import time


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "Library/AutoTest/result.txt"
    timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 600
    start = time.time()
    last_size, last_change = -1, start
    while True:
        text = read(path)
        if any(line.startswith("DONE ") for line in text.splitlines()):
            print(text, end="")
            return 0
        now = time.time()
        if len(text) != last_size:
            last_size, last_change = len(text), now
        if now - start > timeout:
            print(text, end="")
            print(f"TIMEOUT: no DONE line after {int(now - start)}s (file last changed {int(now - last_change)}s ago)")
            return 2
        time.sleep(2)


if __name__ == "__main__":
    sys.exit(main())
