# Security

Video Draft Studio is local-first, but uploaded files and generated transcripts may still contain sensitive content.

## Reporting

Please open a private security advisory on GitHub or contact the maintainers directly. Do not publish exploit details before maintainers have had a chance to investigate.

## Local Data

By default, job files are stored under `data/jobs/`. This directory is ignored by git. Treat it as sensitive local data.

## Provider Credentials

Never commit `.env` files or API keys. Use `.env.example` as the public template.
