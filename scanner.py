#!/usr/bin/env python3
"""
Personal Ebook OCR Exporter
Connects to an existing browser session to scan pages of Japanese text.
"""

import asyncio
import time
import random
import re
import os
import base64
import shutil
import requests
from pathlib import Path
from io import BytesIO

from playwright.async_api import async_playwright
from PIL import Image
import imagehash
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

REPO_ROOT = Path(__file__).resolve().parent
AGENTS_TEMPLATE = REPO_ROOT / "AGENTS.template.md"


def slugify_book_name(name):
    """Strip filesystem-unsafe characters; preserve Japanese."""
    cleaned = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", name).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned or "untitled"


class EbookOcrScanner:
    def __init__(self):
        self.page_count = 0
        self.book_dir = None
        self.pages_dir = None
        self.output_file = None

    def setup_output(self, book_slug):
        """Create the per-book output directory and prepare paths.

        Detects existing screenshots so a resumed scan continues page numbering.
        """
        self.book_dir = REPO_ROOT / "output" / book_slug
        self.pages_dir = self.book_dir / "pages"
        self.output_file = self.book_dir / "scanned_text.txt"

        self.book_dir.mkdir(parents=True, exist_ok=True)
        self.pages_dir.mkdir(exist_ok=True)

        agents_md = self.book_dir / "AGENTS.md"
        if not agents_md.exists() and AGENTS_TEMPLATE.exists():
            shutil.copy2(AGENTS_TEMPLATE, agents_md)

        existing = sorted(self.pages_dir.glob("page_*.png"))
        if existing:
            last_num = int(existing[-1].stem.split("_")[-1])
            self.page_count = last_num
            print(f"  ↻ Resuming from page {last_num + 1} ({last_num} screenshots already on disk)")
        else:
            self.page_count = 0

    async def connect_to_browser(self, cdp_url="http://localhost:9222"):
        """Connect to existing browser via Chrome DevTools Protocol."""
        print(f"Connecting to browser at {cdp_url}...")
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.connect_over_cdp(cdp_url)

        # Get the active context and page
        contexts = self.browser.contexts
        if not contexts:
            raise Exception("No browser contexts found. Make sure you have a browser window open.")

        self.context = contexts[0]
        pages = self.context.pages
        if not pages:
            raise Exception("No pages found. Make sure you have a tab open.")

        # Handle tab selection
        if len(pages) == 1:
            # Only one tab - auto-select it
            self.page = pages[0]
            selected_title = await self.page.title()
            print(f"\n✓ Connected to: {selected_title}")
            print(f"  URL: {self.page.url}")
        else:
            # Multiple tabs - show list and let user choose
            print(f"\nFound {len(pages)} tabs open:")
            for i, page in enumerate(pages):
                title = await page.title()
                url = page.url
                print(f"  [{i+1}] {title[:50]}... - {url[:60]}...")

            print("\nMultiple tabs detected.")
            choice = input(f"Which tab to scan? [1-{len(pages)}] (default: 1): ").strip()

            if choice:
                try:
                    tab_index = int(choice) - 1
                    if 0 <= tab_index < len(pages):
                        self.page = pages[tab_index]
                    else:
                        print(f"Invalid choice. Using tab 1.")
                        self.page = pages[0]
                except ValueError:
                    print(f"Invalid input. Using tab 1.")
                    self.page = pages[0]
            else:
                self.page = pages[0]

            selected_title = await self.page.title()
            print(f"\n✓ Connected to: {selected_title}")
            print(f"  URL: {self.page.url}")

        print("\nNote: You can minimize this browser window - screenshots will still work!")

    def initialize_ocr(self):
        """Initialize the Google Cloud Vision API key."""
        print("Initializing Google Cloud Vision OCR...")

        # Get API key from environment
        self.api_key = os.getenv('GOOGLE_VISION_API_KEY')
        if not self.api_key:
            raise Exception("GOOGLE_VISION_API_KEY not found in .env file")

        # Set up the Vision API endpoint
        self.vision_api_url = f"https://vision.googleapis.com/v1/images:annotate?key={self.api_key}"
        print("✓ Google Cloud Vision ready!")

    async def take_screenshot(self):
        """Take a screenshot of the current page."""
        screenshot_bytes = await self.page.screenshot(full_page=False, type='png')
        return Image.open(BytesIO(screenshot_bytes))

    def images_are_identical(self, img1, img2, threshold=5):
        """
        Compare two images using perceptual hashing.
        Returns True if images are identical or very similar.
        """
        hash1 = imagehash.average_hash(img1)
        hash2 = imagehash.average_hash(img2)
        difference = hash1 - hash2
        return difference <= threshold

    # def _extract_text_with_paragraphs(self, api_response):
    #     """
    #     Extract text from Vision API response with paragraph formatting.
    #     Split on full-width Japanese space (　) to create paragraph breaks.
    #     Returns tuple of (text, paragraph_count).
    #     """
    #     if 'fullTextAnnotation' not in api_response:
    #         return "", 0

    #     # Get the raw text exactly as Vision API returns it
    #     raw_text = api_response['fullTextAnnotation'].get('text', '')

    #     if not raw_text:
    #         return "", 0

    #     # Remove any newlines first to get continuous text
    #     raw_text = raw_text.replace('\n', '')

    #     # Split on full-width Japanese space (　) - these mark paragraph boundaries
    #     # Replace multiple consecutive spaces with single one first
    #     raw_text = re.sub('　+', '　', raw_text)

    #     # Split on the space
    #     paragraphs = raw_text.split('　')

    #     formatted_paragraphs = []
    #     for para in paragraphs:
    #         para = para.strip()
    #         if para:
    #             # Add Japanese indentation (full-width space) to start of each paragraph
    #             formatted_paragraphs.append('　' + para)

    #     # Join paragraphs with double newlines for spacing
    #     return '\n\n'.join(formatted_paragraphs), len(formatted_paragraphs)

    def _extract_text_vertical_order(self, api_response):
        """
        Extract text from Vision API response in correct vertical Japanese reading order.
        Sorts blocks by x-coordinate (right to left) for proper column ordering.
        Returns the concatenated text.
        """
        if 'fullTextAnnotation' not in api_response:
            return ""

        pages = api_response['fullTextAnnotation'].get('pages', [])
        if not pages:
            return api_response['fullTextAnnotation'].get('text', '')

        page = pages[0]
        blocks = page.get('blocks', [])
        if not blocks:
            return api_response['fullTextAnnotation'].get('text', '')

        # Extract text and position for each block
        block_data = []
        for block in blocks:
            # Get bounding box
            vertices = block.get('boundingBox', {}).get('vertices', [])
            if not vertices:
                continue

            x_coords = [v.get('x', 0) for v in vertices]
            y_coords = [v.get('y', 0) for v in vertices]
            x_center = sum(x_coords) / len(x_coords)
            y_min = min(y_coords)

            # Extract text from block
            block_text = ""
            for paragraph in block.get('paragraphs', []):
                for word in paragraph.get('words', []):
                    for symbol in word.get('symbols', []):
                        block_text += symbol.get('text', '')

            if block_text.strip():
                block_data.append({
                    'text': block_text,
                    'x_center': x_center,
                    'y_min': y_min
                })

        if not block_data:
            return api_response['fullTextAnnotation'].get('text', '')

        # Sort blocks for vertical Japanese text:
        # Primary: x descending (right to left - columns)
        # Secondary: y ascending (top to bottom - within column)
        # Use a column threshold to group blocks in the same vertical column
        column_threshold = 50  # pixels - blocks within this x-range are same column

        # Sort by x descending first
        block_data.sort(key=lambda b: -b['x_center'])

        # Group into columns and sort within columns by y
        # Compare to column anchor (first block) to prevent drift
        columns = []
        current_column = []
        column_anchor_x = None

        for block in block_data:
            if column_anchor_x is None or abs(block['x_center'] - column_anchor_x) <= column_threshold:
                current_column.append(block)
                if column_anchor_x is None:
                    column_anchor_x = block['x_center']
            else:
                if current_column:
                    # Sort current column by y (top to bottom)
                    current_column.sort(key=lambda b: b['y_min'])
                    columns.append(current_column)
                current_column = [block]
                column_anchor_x = block['x_center']

        # Don't forget the last column
        if current_column:
            current_column.sort(key=lambda b: b['y_min'])
            columns.append(current_column)

        # Concatenate all text in order
        result_parts = []
        for column in columns:
            for block in column:
                result_parts.append(block['text'])

        return '\n'.join(result_parts)

    def _is_chapter_heading(self, text, api_response):
        """
        Detect if text is a chapter heading by checking:
        1. Text is short (≤15 characters after stripping whitespace)
        2. Text is centered on the page (using bounding box positions)
        """
        # Check if text is short enough to be a heading
        clean = text.strip().replace(' ', '')
        if len(clean) > 15:
            return False

        # Get the page dimensions and text block positions
        if 'fullTextAnnotation' not in api_response:
            return False

        pages = api_response['fullTextAnnotation'].get('pages', [])
        if not pages:
            return False

        page = pages[0]
        page_width = page.get('width', 1)

        # Get the bounding box of the text
        blocks = page.get('blocks', [])
        if not blocks:
            return False

        # For a chapter heading, we expect:
        # - Only one text block (or very few)
        # - Text block is roughly centered horizontally
        if len(blocks) > 3:
            # Too many blocks - probably normal text
            return False

        # Check if the main text block is centered
        for block in blocks:
            vertices = block.get('boundingBox', {}).get('vertices', [])
            if not vertices or len(vertices) < 2:
                continue

            # Calculate horizontal center of the text block
            x_coords = [v.get('x', 0) for v in vertices]
            text_center = (min(x_coords) + max(x_coords)) / 2
            page_center = page_width / 2

            # Check if text is roughly centered (within 30% of page center)
            center_threshold = page_width * 0.3
            if abs(text_center - page_center) < center_threshold:
                return True

        return False

    def clean_text(self, text, is_chapter_heading=False):
        """
        Clean OCR output by removing artifacts and page numbers.
        Customize this based on what you see in the output.
        """
        if not text or not text.strip():
            return ""

        # Don't remove whitespace - we've already formatted it in _extract_text_with_paragraphs
        # The paragraph breaks (newlines) and Japanese indentation (　) are intentional

        # Remove common OCR artifacts (customize as needed)
        # Example: remove standalone numbers that might be page numbers
        # text = re.sub(r'^\d+$', '', text, flags=re.MULTILINE)

        # Format chapter headings with extra spacing
        if is_chapter_heading:
            # Add blank lines before and after chapter headings
            text = "\n\n\n" + text + "\n\n"

        return text

    def ocr_image(self, image, max_retries=5):
        """Perform OCR on the image using Google Cloud Vision with retry logic."""
        if not hasattr(self, 'api_key') or self.api_key is None:
            self.initialize_ocr()

        # Convert PIL Image to base64
        img_byte_arr = BytesIO()
        image.save(img_byte_arr, format='PNG')
        img_byte_arr = img_byte_arr.getvalue()
        image_base64 = base64.b64encode(img_byte_arr).decode('utf-8')

        # Prepare the request payload
        request_payload = {
            "requests": [
                {
                    "image": {
                        "content": image_base64
                    },
                    "features": [
                        {
                            "type": "DOCUMENT_TEXT_DETECTION"
                        }
                    ],
                    "imageContext": {
                        "languageHints": ["ja"]
                    }
                }
            ]
        }

        # Retry loop with exponential backoff
        for attempt in range(max_retries):
            try:
                # Perform OCR with document text detection (best for formatted text)
                if attempt == 0:
                    print("  → Running Google Cloud Vision OCR...")
                else:
                    print(f"  → Retry {attempt}/{max_retries - 1}...")

                response = requests.post(self.vision_api_url, json=request_payload, timeout=30)

                if response.status_code != 200:
                    # Check if this is a retryable error
                    retryable_codes = [403, 429, 500, 502, 503, 504]
                    if response.status_code in retryable_codes and attempt < max_retries - 1:
                        wait_time = 2 ** attempt  # Exponential backoff: 1, 2, 4, 8, 16 seconds
                        print(f"  ⚠ API error {response.status_code}, retrying in {wait_time} seconds...")
                        time.sleep(wait_time)
                        continue
                    else:
                        # Non-retryable error or final attempt - raise exception
                        raise Exception(f"Vision API error: {response.status_code} - {response.text}")

                result = response.json()

                # Check for errors in the response
                if 'responses' not in result or len(result['responses']) == 0:
                    print("  ⚠ No response from Vision API")
                    return ""

                api_response = result['responses'][0]

                if 'error' in api_response:
                    # Check if this is a retryable error
                    error_code = api_response.get('error', {}).get('code', 0)
                    retryable_codes = [403, 429, 500, 502, 503, 504]
                    if error_code in retryable_codes and attempt < max_retries - 1:
                        wait_time = 2 ** attempt
                        print(f"  ⚠ API error {error_code}, retrying in {wait_time} seconds...")
                        time.sleep(wait_time)
                        continue
                    else:
                        raise Exception(f"Vision API error: {api_response['error']}")

                # Get the full text annotation
                if 'fullTextAnnotation' not in api_response:
                    print("  ⚠ No text detected")
                    return ""

                # Detect if this is a chapter heading (short + centered text)
                # Use raw text for heading detection
                raw_text = api_response['fullTextAnnotation']['text']
                is_chapter_heading = self._is_chapter_heading(raw_text, api_response)

                # Extract text with proper vertical Japanese reading order
                text = self._extract_text_vertical_order(api_response)

                print(f"  ✓ Extracted {len(text)} characters")

                return self.clean_text(text, is_chapter_heading=is_chapter_heading)

            except requests.exceptions.Timeout:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"  ⚠ Request timeout, retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                    continue
                else:
                    raise Exception("Vision API request timed out after multiple retries")
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"  ⚠ Network error, retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                    continue
                else:
                    raise Exception(f"Network error after multiple retries: {e}")

        # Should never reach here, but just in case
        raise Exception("OCR failed after all retries")

    async def save_text(self, text, page_number):
        """Append a page marker followed by the page's OCR text to the output file."""
        if text:
            marker = f"\n\n=== PAGE {page_number:04d} ===\n\n"
            with open(self.output_file, "a", encoding="utf-8") as f:
                f.write(marker)
                f.write(text)

    async def navigate_left(self):
        """Press left arrow key to go to next page."""
        await self.page.keyboard.press('ArrowLeft')

    async def scan_pages(self, start_delay=2):
        """Main scanning loop."""
        print("\n" + "="*60)
        print("Starting scan... Press Ctrl+C to stop early.")
        print("="*60 + "\n")

        # Initialize OCR model
        self.initialize_ocr()

        # Wait a moment for page to be ready
        await asyncio.sleep(start_delay)

        previous_image = None
        consecutive_identical = 0
        unique_pages_scanned = 0

        while True:
            self.page_count += 1
            print(f"\n--- Page {self.page_count} ---")

            # Take screenshot
            print("Capturing screenshot...")
            current_image = await self.take_screenshot()

            # Check if this page is identical to the previous one
            is_duplicate = False
            if previous_image is not None and self.images_are_identical(previous_image, current_image):
                consecutive_identical += 1
                is_duplicate = True
                print(f"⚠️  Duplicate page detected ({consecutive_identical}/3)")

                # If we've seen 3 identical pages in a row, we're at the end
                if consecutive_identical >= 3:
                    print("\n" + "="*60)
                    print("Reached the end! 3 identical pages in a row.")
                    print(f"Total unique pages scanned: {unique_pages_scanned}")
                    print("="*60)
                    break
            else:
                # Reset counter if pages are different
                consecutive_identical = 0

            # Perform OCR only if not a duplicate
            if not is_duplicate:
                print("Running OCR (this may take a few seconds)...")
                text = self.ocr_image(current_image)

                # Check for end-of-book message (check multiple strings to avoid false positives)
                if text and "閲覧終了" in text and ("ビューアを終了" in text or "先頭へ戻る" in text):
                    print("\n" + "="*60)
                    print("📚 Detected end-of-book message (閲覧終了)")
                    print(f"Total unique pages scanned: {unique_pages_scanned}")
                    print("="*60)
                    break

                if text:
                    # Save screenshot + text together so resume detection (which counts
                    # screenshots on disk) stays in sync with scanned_text.txt.
                    screenshot_path = self.pages_dir / f"page_{self.page_count:04d}.png"
                    current_image.save(screenshot_path)

                    text_preview = text.replace('\n', ' ')[:80]
                    print(f"  ✓ Extracted: {text_preview}..." if len(text) > 80 else f"  ✓ Extracted: {text_preview}")
                    await self.save_text(text, self.page_count)
                    unique_pages_scanned += 1
                    print(f"  → Saved to {self.output_file}")
                else:
                    print("  ⚠ No text extracted from this page.")
            else:
                print("  ⊘ Skipping OCR for duplicate page.")

            # Store current image for next comparison
            previous_image = current_image

            # IMPORTANT: Only navigate after OCR/save completes successfully
            # If OCR fails above, exception is raised and we stay on current page
            # This allows resuming from the same page after restart
            print("Navigating to next page...")
            await self.navigate_left()

            # Random delay to avoid rate limits
            delay = random.uniform(10, 15)
            print(f"Waiting {delay:.1f} seconds...")
            await asyncio.sleep(delay)

    async def cleanup(self):
        """Clean up resources."""
        if hasattr(self, 'browser'):
            await self.browser.close()
        if hasattr(self, 'playwright'):
            await self.playwright.stop()


async def main():
    print("""
╔══════════════════════════════════════════════════════════╗
║          Personal Ebook OCR Exporter - Japanese OCR      ║
╚══════════════════════════════════════════════════════════╝

Instructions:
1. Make sure Chrome/Edge is running with remote debugging:
   Chrome/Edge --remote-debugging-port=9222

2. Navigate to the first page you want to scan in that browser

3. Press Enter to start - you'll be able to select which tab to scan

Note: Once connected, you can minimize the browser window!
      Screenshots work even when the window is hidden.

Responsible use:
- Scan only content you are authorized to access.
- Do not use this tool to bypass authentication, DRM, paywalls, or access controls.
- Do not redistribute copyrighted OCR output or screenshots.
""")

    input("Press Enter to start...")

    confirmation = input("Type I AGREE to confirm responsible personal use: ").strip()
    if confirmation != "I AGREE":
        print("Confirmation not provided. Exiting.")
        return

    scanner = EbookOcrScanner()

    try:
        await scanner.connect_to_browser()

        # Prompt for book slug, defaulting to the active tab title.
        try:
            tab_title = await scanner.page.title()
        except Exception:
            tab_title = ""
        default_slug = slugify_book_name(tab_title)
        prompt = (
            f"\nBook name (used as output dir name) [{default_slug}]: "
            if default_slug != "untitled"
            else "\nBook name (used as output dir name): "
        )
        chosen = input(prompt).strip()
        book_slug = slugify_book_name(chosen) if chosen else default_slug
        print(f"✓ Using book slug: {book_slug}")

        book_dir = REPO_ROOT / "output" / book_slug
        if book_dir.exists() and any(book_dir.iterdir()):
            print(f"\n⚠️  Found existing output: {book_dir}")
            choice = input("Resume scan or start over (deletes the directory)? [r/o] (default: resume): ").strip().lower()
            if choice == "o":
                shutil.rmtree(book_dir)
                print(f"✓ Deleted {book_dir} — starting fresh")

        scanner.setup_output(book_slug)
        await scanner.scan_pages()
    except KeyboardInterrupt:
        print("\n\nScan interrupted by user.")
        print(f"Pages scanned so far: {scanner.page_count}")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await scanner.cleanup()
        if scanner.output_file:
            print(f"\nOutput saved to: {scanner.output_file}")
            print(f"Screenshots:    {scanner.pages_dir}/")
            print(f"Cleanup guide:  {scanner.book_dir}/AGENTS.md")


if __name__ == "__main__":
    asyncio.run(main())
