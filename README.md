# Video Draft Studio

Local-first workspace for content operators who need to turn downloaded videos into transcripts and publishable drafts.

The project keeps media processing local by default:

- Upload or drag in a local video
- Extract audio with `ffmpeg`
- Transcribe with a pluggable ASR provider
- Polish the transcript with a pluggable LLM provider
- Review, edit, copy, and export drafts

## Stack

- Frontend: Vite, React, TypeScript
- Backend: FastAPI, SQLite, Python
- Media: `ffmpeg`
- ASR providers: mock, Qwen3-ASR local adapter, Qwen command adapter, faster-whisper CLI adapter
- LLM providers: rule-based local fallback, OpenAI-compatible local model endpoint

## Requirements

- Node.js 20+
- Python 3.11+
- `ffmpeg`

## Quick Start

```bash
cp .env.example .env
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
npm install
npm run dev
```

Frontend: http://localhost:5173

Backend: http://localhost:8000

## Provider Configuration

The default development configuration is safe and local:

- `ASR_PROVIDER=mock`
- `LLM_PROVIDER=rule_based`

For local Qwen3-ASR, install the optional dependency:

```bash
pip install -e ".[qwen]"
```

Then configure:

```bash
ASR_PROVIDER=qwen
QWEN_ASR_MODEL=Qwen/Qwen3-ASR-0.6B
QWEN_ASR_DEVICE=auto
QWEN_ASR_DTYPE=auto
```

The first run downloads the model through Hugging Face.

To pre-download and validate the model explicitly:

```bash
python scripts/download-qwen-asr-model.py
```

For an existing custom Qwen ASR script, use the command adapter:

```bash
ASR_PROVIDER=qwen_command
QWEN_ASR_COMMAND='python /path/to/qwen_asr.py --audio {audio} --output {output}'
```

The command must write transcript text to the path represented by `{output}`.

For faster-whisper:

```bash
ASR_PROVIDER=faster_whisper
WHISPER_MODEL=turbo
```

For a local Qwen Instruct service exposed through an OpenAI-compatible API:

```bash
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=qwen3:latest
```

## Scripts

```bash
npm run dev          # frontend + backend
npm run dev:frontend
npm run dev:backend
npm run test
npm run test:backend
npm run test:frontend
npm run lint
npm run build
```

## Project Layout

```text
backend/             FastAPI app and tests
frontend/            React app
data/jobs/           Local job storage
docs/                Product and architecture notes
```

## License

MIT
