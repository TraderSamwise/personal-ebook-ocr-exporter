# Personal Ebook OCR Exporter

A local OCR helper for extracting text from ebooks that you are authorized to access in a browser. It connects to an existing Chrome or Edge session, captures visible pages, runs OCR, and writes the recognized text to a local file.

This project does not include books, screenshots, OCR output, credentials, cookies, or DRM-circumvention tools.

## Responsible Use

Use this tool only with content you are authorized to access and only in ways permitted by applicable law and platform terms.

- Do not use it to redistribute copyrighted works.
- Do not use it to bypass authentication, access controls, DRM, or paywalls.
- Do not publish scanned text, screenshots, credentials, cookies, or browser profiles.
- You are responsible for copyright, platform terms, and local-law compliance.

This project is not affiliated with Honto, Google, Chrome, Microsoft Edge, or any ebook retailer.

## Honto Workflow

If you have lawfully purchased access to an ebook on Honto, you can open the Honto web reader in Chrome and use this tool to OCR visible pages into a local text file for personal reading workflows.

The tool does not decrypt Honto files, remove DRM, or bypass Honto authentication. It only automates screenshots and OCR for pages visible in your own browser session.

## Features

- Connects to an existing Chrome or Edge session through Chrome DevTools Protocol.
- Captures page screenshots locally.
- Runs Japanese OCR through Google Cloud Vision.
- Preserves vertical Japanese reading order by sorting OCR blocks right-to-left.
- Saves each book to its own directory under `output/<book>/` containing the OCR text, per-page screenshots, and an `AGENTS.md` cleanup guide.
- Uses randomized delays between page turns.
- Detects duplicate pages to stop at the end of a book.
- Resumes interrupted scans by detecting existing screenshots in the book directory.

## Prerequisites

- Python 3.8 or newer.
- Chrome or Edge.
- Google Cloud Vision API key.
- macOS for the bundled helper scripts. The Python scanner itself is not macOS-specific.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

Edit `.env` and set:

```bash
GOOGLE_VISION_API_KEY=your_api_key_here
```

Never commit `.env`; it is ignored by git.

## Start A Browser Session

Use the helper script:

```bash
./start-chrome.sh
```

Or start Chrome manually:

```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
  --remote-debugging-port=9222 \
  --user-data-dir="$HOME/.chrome-debug-profile"
```

This starts a separate browser profile. Log in normally and navigate to the first page you want to scan.

## Run

```bash
source venv/bin/activate
python scanner.py
```

The scanner will:

- list open tabs
- ask which tab to scan
- ask for an explicit responsible-use confirmation
- capture the current page
- run OCR
- save recognized text
- press the left arrow key to turn the page
- wait 10-15 seconds
- repeat until duplicate-page detection indicates the end

## Output

Each scan creates a per-book directory:

```
output/<book>/
  pages/page_0001.png ... page_NNNN.png   # original screenshots
  scanned_text.txt                        # raw OCR with === PAGE NNNN === markers
  AGENTS.md                               # cleanup-pass instructions for an LLM
```

The whole `output/` tree is ignored by git. Do not commit generated OCR text or screenshots.

### Post-processing (manual, with Claude Code)

The raw OCR is close but has artifacts: dangling furigana columns, stray page numbers, paragraphs split at page boundaries. To produce a reader-ready file, `cd` into the book directory and run Claude Code there:

```bash
cd output/<book>
claude
```

Claude will pick up the `AGENTS.md` in that directory, which describes how to merge dangling furigana into Aozora ruby markup (`漢字《ふりがな》`), drop chrome, and reflow paragraphs into `cleaned.txt`. The [jiten](https://github.com/sambecker/jiten) reader auto-detects Aozora markup, so `cleaned.txt` can be imported directly.

## Configuration

You can adjust the page-turn delay inside `scan_pages()`:

```python
delay = random.uniform(10, 15)
```

## Troubleshooting

### No browser contexts found

Start Chrome or Edge with `--remote-debugging-port=9222` before running the scanner.

### OCR accuracy is poor

The scanner always saves screenshots to `output/<book>/pages/` — inspect those to compare against the OCR text in `scanned_text.txt`. The post-processing pass described above is designed to fix common OCR issues (dangling furigana, paragraph reflow). Do not publish screenshots if they contain copyrighted pages.

### The scanner does not stop at the end

The scanner stops after three visually identical pages. If needed, tune the image hash threshold in `images_are_identical()`.

### It goes too fast or too slow

Change the randomized delay in `scan_pages()`.

## License

Apache-2.0. See `LICENSE`.

Third-party dependency notices are listed in `THIRD_PARTY_NOTICES.md`.
