# Acceptance Checklist

- A user can upload a local video or audio file.
- The backend creates a job and exposes progress.
- The pipeline extracts audio with `ffmpeg` when input is video.
- ASR can be switched between Qwen3-ASR and faster-whisper.
- LLM drafting can be switched between local Qwen3-4B-Instruct-2507 and OpenAI-compatible providers.
- The UI supports Chinese-first, English-first, and auto language modes.
- The UI shows transcript, cleaned draft, article draft, frame-by-frame script, title, and summary.
- Results can be copied and exported.
- Backend and frontend tests pass.
