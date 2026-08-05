# Quick Start

## 1. Install

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

Set `GOOGLE_VISION_API_KEY` in `.env`.

Do not commit `.env`; it contains a private Google Cloud API key.

## 2. Start Chrome

```bash
./start-chrome.sh
```

Log in to the ebook site normally and open the first page you want to scan.

## 3. Run

```bash
source venv/bin/activate
python scanner.py
```

The scanner will ask you to select a browser tab and confirm responsible use before it starts.

## Output

Each book gets its own directory:

```text
output/<book>/
  pages/page_NNNN.png    # original screenshots
  scanned_text.txt       # raw OCR with page markers
  AGENTS.md              # cleanup-pass instructions for an LLM
```

`cd output/<book> && claude` to run the LLM cleanup pass and produce `cleaned.txt`.

Do not commit generated OCR text or screenshots.

See [README.md](README.md) for details and compliance notes.
