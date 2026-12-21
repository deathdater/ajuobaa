# Offline Operation & Privacy Guarantees

## Purpose
Document the architectural guarantees ensuring Offline Animation Studio operates completely air-gapped with zero cloud dependencies or telemetry.

## Architectural Guarantees
1. **No Cloud APIs**: Zero OpenAI, Google, Anthropic, cloud storage, or remote authentication SDKs exist in the codebase.
2. **Strictly Local Model Loading**: `MLXLanguageModelAdapter.load()` accepts only a verified local filesystem directory (`~/.offline_animation_studio/models/<id>`) — never a remote repository URL during normal inference.
3. **Zero Telemetry or Analytics**: The application makes zero background HTTP requests, crash uploads, or version checks.
4. **Restricted Agent Tool Execution**: All agent operations route through `agent/tool_registry.py` with strict Pydantic input/output validation. Arbitrary shell execution and unrestricted filesystem writes are disallowed.
5. **Privacy-Safe Diagnostics**: Diagnostic reports (`Help -> Export Local Diagnostics Report...`) export hardware metrics, RAM usage, model installation flags, and frame counts — never your story prose or drawings.

## Automated Socket-Blocked Verification
The test suite includes `tests/offline/test_offline_guarantees.py`, which monkeypatches Python's `socket.socket` to raise a `RuntimeError` on any socket creation attempt, then executes the complete workflow:
- Project creation -> Story analysis -> Character profile -> Keyframe generation -> In-between interpolation -> Vision & continuity validation -> Diagnostic report export -> Project save & reopen -> FFmpeg H.264 MP4 export.
