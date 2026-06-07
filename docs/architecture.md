# Architecture

Video Draft Studio is built around provider boundaries so the workflow can change without rewriting the app.

```mermaid
flowchart LR
  A["Local video"] --> B["FastAPI upload endpoint"]
  B --> C["Job store: SQLite + files"]
  C --> D["ffmpeg audio extraction"]
  D --> E["ASR provider"]
  E --> F["Transcript"]
  F --> G["LLM provider"]
  G --> H["Drafts and exports"]
  H --> I["React workspace"]
```

## Provider Boundaries

ASR providers return transcript text and optional metadata. Current adapters:

- `mock`: deterministic development transcript
- `qwen`: local Qwen3-ASR adapter using the `qwen-asr` Python package
- `qwen_command`: external command adapter for custom Qwen3-ASR scripts
- `faster_whisper`: local Whisper CLI adapter

LLM providers return structured drafts. Current adapters:

- `rule_based`: deterministic local fallback
- `openai_compatible`: local or remote OpenAI-compatible chat API, suitable for Qwen3-Instruct through Ollama or LM Studio

## MVP Constraints

- Local web app first, not Electron
- Local file storage first, not cloud object storage
- SQLite first, not Postgres
- No direct Baidu Netdisk integration in v0.1

These choices keep the first release focused on the painful section of the workflow after the video reaches the user's machine.
