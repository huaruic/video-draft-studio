# Acceptance Checklist

- A user can upload a local video or audio file.
- The backend creates a job and exposes progress.
- The pipeline extracts audio with `ffmpeg` when input is video.
- ASR can be switched between mock, Qwen command adapter, and faster-whisper.
- LLM drafting can be switched between rule-based and OpenAI-compatible providers.
- The UI supports Chinese-first, English-first, and auto language modes.
- The UI shows transcript, cleaned draft, article draft, title, and summary.
- Results can be copied and exported.
- Backend and frontend tests pass.
