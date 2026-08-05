# Contributing

Thanks for improving Personal Ebook OCR Exporter.

By contributing, you agree that your contributions are licensed under the Apache License 2.0.

## Local Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

Set `GOOGLE_VISION_API_KEY` in `.env`. Do not commit `.env`, generated OCR text, screenshots, cookies, browser profiles, or other user content.

## Checks

```bash
python -m compileall scanner.py
python -c "import scanner"
```

## Contribution Boundaries

Accepted changes improve local setup, OCR robustness, page ordering, output formatting, browser compatibility, or documentation.

Do not submit features that bypass DRM, authentication, paywalls, platform access controls, or redistribution restrictions.
