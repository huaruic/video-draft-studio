# Contributing

Thanks for improving Video Draft Studio.

## Development

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
npm install
npm --prefix frontend install
npm run dev
```

## Verification

Run these before opening a pull request:

```bash
npm run test
npm run lint
npm run build
```

## Provider Changes

Keep ASR and LLM integrations behind the provider interfaces. Avoid coupling UI or job orchestration directly to a specific model vendor.

## Media Samples

Do not commit real user media, transcripts, or private drafts. Use synthetic fixtures or small generated samples.
