# Quick Start Guide

Get up and running in 5 minutes!

## Step 1: Setup (one-time)

```bash
cd honto-scanner
./setup.sh
```

This will install everything you need. ☕ Grab a coffee - first run downloads ~400MB for the OCR model.

## Step 2: Start Chrome with Remote Debugging

```bash
./start-chrome.sh
```

Or manually:
```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222
```

**Important:** A new Chrome window will open. Log in to your web app and navigate to the first page you want to scan.

## Step 3: Run the Scanner

In a **separate terminal**:

```bash
cd honto-scanner
source venv/bin/activate
python scanner.py
```

The scanner will:
- Show all open tabs
- Let you choose which tab to scan (if multiple are open)
- Connect and start scanning

**You can then minimize the browser and use your computer!** Screenshots work even when the window is hidden.

## What It Does

- 📸 Takes screenshot of current page
- 🈯 Extracts Japanese text using OCR
- 💾 Saves to `scanned_text.txt` (skips duplicates)
- ⬅️ Presses left arrow to move to next page
- ⏱️ Waits 10-15 seconds (randomized)
- 🔄 Repeats until 3 identical pages in a row (end reached)
- 🐛 Saves debug screenshots to `debug_screenshots/`

## Stopping

- **Auto**: Stops when it detects the last page
- **Manual**: Press `Ctrl+C` anytime

## Output

- `scanned_text.txt` - All your scanned text
- `debug_screenshots/` - Screenshots of each page

## Troubleshooting

**"No browser contexts found"**
→ Make sure Chrome is running with `--remote-debugging-port=9222` before starting the scanner

**OCR accuracy is poor**
→ Check `debug_screenshots/` to see what's being captured. You may need to adjust the screenshot area or text cleaning logic.

**Goes too fast/slow**
→ Edit `scanner.py` line with `delay = random.uniform(10, 15)` to change timing

## Need More Help?

See the full [README.md](README.md) for detailed documentation.
