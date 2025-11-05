# Honto Scanner - Japanese Text OCR Automation

Automated scanner for Japanese text in web applications. Connects to your existing browser session, captures screenshots, performs OCR, and saves the text to a file.

## Features

- 🔌 Connects to existing browser session (Chrome/Edge)
- 📸 Automated screenshot capture
- 🈯 Japanese OCR using manga-ocr
- 🤖 Automated page navigation with arrow keys
- ⏱️ Random delays (10-15 seconds) to respect rate limits
- 🎯 Automatic end-of-pages detection (3 identical pages = end)
- 🚫 Skips duplicate pages automatically
- 💾 Saves all text to a single output file
- 🐛 Optional debug screenshots

## Prerequisites

- Python 3.8 or higher
- Chrome or Edge browser
- macOS (uses terminal-notifier for notifications)

## Setup

### 1. Create Virtual Environment

```bash
cd honto-scanner
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

Note: The first run will download the manga-ocr model (~400MB), which may take a few minutes.

## Usage

### Step 1: Start Chrome with Remote Debugging

Open a terminal and run:

```bash
# For Chrome
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222

# For Edge
/Applications/Microsoft\ Edge.app/Contents/MacOS/Microsoft\ Edge --remote-debugging-port=9222
```

**Important:** This will open a new browser instance. You may need to log in to your accounts again.

### Step 2: Navigate to Content

1. In the browser window that opened, log in to your web app
2. Navigate to the **first page** of the content you want to scan
3. Make sure the page is fully loaded and ready

### Step 3: Run the Scanner

In a separate terminal (with virtual environment activated):

```bash
cd honto-scanner
source venv/bin/activate
python scanner.py
```

When you run the scanner:
1. It will show all open tabs and their URLs
2. If multiple tabs are open, you can choose which one to scan
3. Press Enter to confirm and start scanning

The scanner will then:
- Connect to your selected browser tab
- Take a screenshot
- Perform OCR on the Japanese text
- Save the text to `scanned_text.txt` (skips duplicates)
- Press the left arrow key to navigate to the next page
- Wait 10-15 seconds (randomized)
- Repeat until 3 identical pages are detected in a row (end reached)

**Important:** Screenshots work via Chrome DevTools Protocol, which means:
- ✅ You can minimize the browser window
- ✅ The tab can be in the background
- ✅ You can use your computer normally while it runs
- ✅ Screenshots capture the full page even when not visible

### Step 4: Monitor Progress

The scanner will show:
- Current page number
- Duplicate detection warnings
- Extracted text preview
- Navigation status
- Countdown between pages

### Step 5: Stop the Scanner

- **Automatic:** The scanner stops when it detects the last page (no change after pressing arrow key)
- **Manual:** Press `Ctrl+C` to stop early

## Output

- **scanned_text.txt** - Contains all extracted text
- **debug_screenshots/** - PNG files of each page (optional, enabled by default)

## Configuration

Edit `scanner.py` to customize:

```python
scanner = HontoScanner(
    output_file="scanned_text.txt",  # Output file name
    debug_screenshots=True            # Save screenshots for debugging
)
```

### Adjust Delay Range

In `scanner.py`, find this line in the `scan_pages()` method:

```python
delay = random.uniform(10, 15)  # Change these values
```

### Custom Text Cleaning

Edit the `clean_text()` method to remove specific patterns:

```python
def clean_text(self, text):
    # Add your custom cleaning logic here
    text = re.sub(r'pattern_to_remove', '', text)
    return text
```

## Troubleshooting

### "No browser contexts found"

Make sure Chrome/Edge is running with `--remote-debugging-port=9222` before running the scanner.

### "Connection refused"

The browser must be started with the remote debugging flag. Regular browser instances won't work.

### OCR Not Accurate

- manga-ocr is optimized for Japanese manga/printed text
- If accuracy is poor, you might need to adjust image preprocessing or try a different OCR engine
- Consider cropping the screenshot to just the text area if there's a lot of UI elements

### Script Doesn't Stop at End

The script stops after seeing 3 identical pages in a row. If it's not stopping:
- Check debug_screenshots/ to see if pages are actually identical
- Adjust the similarity threshold in `images_are_identical()`:

```python
def images_are_identical(self, img1, img2, threshold=5):
    # Increase threshold for more tolerance (0-64)
```

Or change the consecutive page count:
```python
if consecutive_identical >= 3:  # Change 3 to a higher number
```

### Too Slow / Too Fast

Adjust the delay in the `scan_pages()` method:

```python
delay = random.uniform(5, 8)  # Faster (5-8 seconds)
delay = random.uniform(15, 20)  # Slower (15-20 seconds)
```

## FAQ

### How does it know which browser tab to use?

When you run the scanner, it will:
1. Connect to Chrome via the remote debugging port (9222)
2. List all open tabs with their titles and URLs
3. Let you select which tab to scan (or default to the first one)

### Can I use my computer while it's running?

Yes! Once connected, you can:
- Minimize the browser window
- Switch to other applications
- The tab being scanned can be in the background
- Screenshots work via Chrome DevTools Protocol, so the page doesn't need to be visible

### What if the browser window is hidden?

No problem! The scanner communicates directly with Chrome's rendering engine through CDP. The browser renders pages in memory even when not visible on screen.

### Can I scan multiple documents in one session?

Currently, the scanner is designed for one document at a time. You'd need to:
1. Stop the scanner (Ctrl+C)
2. Navigate to the new document's first page
3. Run the scanner again with a different output file

## Notes

- The first run will be slower as manga-ocr downloads its model (~400MB)
- Keep the browser instance running (minimized is fine, but don't close it)
- The script uses perceptual hashing to detect duplicate pages
- Debug screenshots are saved by default to help verify OCR accuracy
- If you have many tabs open, close unnecessary ones before running to make tab selection easier

## License

MIT
