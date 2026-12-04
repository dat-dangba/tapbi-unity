# {{PROJECT_NAME}}

Project guidelines (shared with Unity AI Assistant, single source of truth):

@Assets/AssistantCustomInstructions.txt

## Claude-specific notes
- The guidelines above are already loaded: do not call `Unity_GetUserGuidelines`.
- Before using Unity MCP, confirm the Editor is on this project (`Unity_ManageEditor` GetProjectRoot = this folder); another Unity project may be connected.
- When changing the guidelines, update `Assets/AssistantCustomInstructions_VI.txt` to match and keep the English file under 16,384 characters.
