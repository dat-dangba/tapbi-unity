---
name: check-unity-mcp
description: 'Checks that the unity-mcp server reaches the open Unity Editor with one cheap read-only call (active scene name). Use when the user runs /check-unity-mcp or asks whether the Unity MCP connection works.'
allowed-tools: mcp__unity-mcp__Unity_ManageScene, ToolSearch
---

# Check Unity MCP connection

**Language rule (plugin-wide):** always reply to the user in Vietnamese, whatever language the user writes in. Code, tool names, paths and error text quoted from tools stay as they are.

Goal: confirm the MCP bridge works using as few tokens as possible.

## Steps

1. Make exactly ONE call: the unity-mcp tool `Unity_ManageScene` with `{"Action": "GetActive"}`.
   - It is read-only and returns ~6 fields (name, path, buildIndex, isDirty, isLoaded, rootCount).
   - If the tool is deferred, load only it first: ToolSearch `select:mcp__unity-mcp__Unity_ManageScene`.
   - If the server is installed under another prefix (e.g. from a plugin), use the tool whose name ends in `Unity_ManageScene`.
   - Do NOT call GetHierarchy, console logs, GetProjectData or any other tool. Do not retry more than once.

2. Reply in one or two short lines, in Vietnamese:
   - Success: `✅ Unity MCP OK — scene: <name> (<path>)`
   - Failure: `❌ Unity MCP lỗi: <short error>` + the one matching fix below.

## Failure → fix

| What you see | Likely cause | Fix to suggest |
|---|---|---|
| No tool matching `Unity_ManageScene` / `ToolSearch` finds nothing / server `unity-mcp` not listed | Server not configured | Add the `unity-mcp` MCP server (user scope, `claude mcp add` or plugin), then restart Claude Code; check with `/mcp`. |
| Server listed as failed / disconnected | Server process cannot start | Run `/mcp` to reconnect; check the server command path in the MCP config. |
| Connection refused, timeout, "no Unity instance", "bridge not running" | Editor closed or bridge off | Open the project in Unity Editor; make sure package `com.unity.ai.assistant` is installed and the MCP bridge is enabled (Project Settings / AI Assistant → MCP); wait until compiling finishes, then retry. |
| `success: false` with a message | Bridge up but Editor busy (compiling, domain reload, modal dialog) | Wait for compile/import to finish or close the dialog, then retry. |
