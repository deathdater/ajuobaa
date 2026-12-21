# Offline Security & Privacy Guarantees

Offline Animation Studio is engineered for strictly local, air-gapped operation after initial setup:

1. **Zero Cloud Dependencies**: No OpenAI, Google, Anthropic, or remote inference APIs are used.
2. **Local-Only Model Loading**: `MLXLanguageModelAdapter` loads weights exclusively from a local directory path (`~/.offline_animation_studio/models/<id>`).
3. **Explicit Model Downloads Only**: Weights are downloaded only when the user explicitly runs `scripts/install_models.py` or confirms download in the Model Manager dialog.
4. **Restricted Agent Execution**: All agent actions pass through `ToolRegistry` with Pydantic input/output schemas. Unregistered tools, arbitrary shell commands, and arbitrary Python execution are blocked.
5. **Privacy-Safe Diagnostics**: Exporting a diagnostics report (`Help -> Export Local Diagnostics Report...`) records hardware, RAM, model status, and project counts without exporting drawings or story text.
6. **Verified Network Isolation**: `tests/offline/test_offline_guarantees.py` blocks Python's `socket.socket` and verifies the complete end-to-end production workflow and MP4 export succeed with zero network calls.
