# Video Draft Studio

Local-first workspace for content operators who need to turn downloaded videos into transcripts, publishable articles, and frame-by-frame scripts.

The project keeps media processing local by default:

- Upload or drag in a local video
- Extract audio with `ffmpeg`
- Transcribe with Qwen3-ASR or faster-whisper
- Polish the transcript with local Qwen3-4B-Instruct-2507
- Review, edit, copy, and export article drafts, transcripts, and frame scripts

## Stack

- Frontend: Vite, React, TypeScript
- Backend: FastAPI, SQLite, Python
- Media: `ffmpeg`
- ASR providers: Qwen3-ASR local adapter, faster-whisper CLI adapter
- LLM providers: local Qwen3-4B-Instruct-2507, OpenAI-compatible endpoint

## Requirements

- Node.js 20+
- Python 3.12+
- `ffmpeg`
- Enough disk and memory for local Hugging Face models

## Quick Start

```bash
cp .env.example .env
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,qwen]"
npm install
npm --prefix frontend install
npm run dev
```

Frontend: http://localhost:5173

Backend: http://localhost:8000

## Local Model Setup

Default `.env` values:

```bash
ASR_PROVIDER=qwen
QWEN_ASR_MODEL=Qwen/Qwen3-ASR-0.6B
LLM_PROVIDER=qwen_instruct
LLM_MODEL=Qwen/Qwen3-4B-Instruct-2507
LLM_MAX_NEW_TOKENS=1536
```

The first real run downloads the models through Hugging Face. To pre-download weights explicitly without loading them into memory:

```bash
python scripts/download-qwen-asr-model.py
python scripts/download-qwen-instruct-model.py
```

For a smaller ASR fallback:

```bash
ASR_PROVIDER=faster_whisper
WHISPER_MODEL=turbo
```

For an existing local OpenAI-compatible Qwen service:

```bash
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=Qwen/Qwen3-4B-Instruct-2507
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

## Outputs

Each completed job returns:

- Raw transcript
- Cleaned transcript
- Publishable article draft
- Frame-by-frame script

Exports are available as Markdown or text through the app.

## Project Layout

```text
backend/             FastAPI app and tests
frontend/            React app
data/jobs/           Local job storage
docs/                Product and architecture notes
```

## License

MIT
