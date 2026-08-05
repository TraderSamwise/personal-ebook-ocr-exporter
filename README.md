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
- Saves recognized text to `output/scanned_text.txt`.
- Uses randomized delays between page turns.
- Detects duplicate pages to stop at the end of a book.
- Can optionally save debug screenshots under `output/debug_screenshots/`.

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

Generated files are ignored by git:

- `output/scanned_text.txt`
- `output/debug_screenshots/`

Do not commit generated OCR text or screenshots.

## Configuration

The default scanner instance is created at the bottom of `scanner.py`:

```python
scanner = EbookOcrScanner(
    output_file="output/scanned_text.txt",
    debug_screenshots=False,
)
```

You can also adjust the page-turn delay inside `scan_pages()`:

```python
delay = random.uniform(10, 15)
```

## Troubleshooting

### No browser contexts found

Start Chrome or Edge with `--remote-debugging-port=9222` before running the scanner.

### OCR accuracy is poor

Enable debug screenshots temporarily and inspect the captures:

```python
debug_screenshots=True
```

Do not publish debug screenshots if they contain copyrighted pages.

### The scanner does not stop at the end

The scanner stops after three visually identical pages. If needed, tune the image hash threshold in `images_are_identical()`.

### It goes too fast or too slow

Change the randomized delay in `scan_pages()`.

## License

Apache-2.0. See `LICENSE`.

Third-party dependency notices are listed in `THIRD_PARTY_NOTICES.md`.
