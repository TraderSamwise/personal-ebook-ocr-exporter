# Cleanup pass: OCR'd Japanese ebook

This directory contains raw OCR text and the original screenshots for a Japanese ebook scanned from Honto. Your job is to produce `cleaned.txt` here, using Aozora Bunko ruby markup so the [jiten](https://github.com/sambecker/jiten) reader renders furigana correctly.

## Files

- `scanned_text.txt` — raw OCR. Pages are separated by lines like `=== PAGE 0042 ===`.
- `pages/page_NNNN.png` — original screenshot for each page.

## Approach

The OCR is usually close. Default to text-only cleanup — only `Read pages/page_NNNN.png` when a span is genuinely ambiguous and you can't resolve it from text alone.

## Fixes to apply

### 1. Pair dangling furigana with their kanji base

Vision API splits vertical furigana into a separate column, so you'll see bare hiragana lines floating next to the kanji they annotate. Merge them using Aozora ruby markup.

Raw:
```
名刺には「渡来真緒」とある。
わたらいまお
マナー違反であることはわかっていたが、
```

Cleaned:
```
名刺には「渡来真緒《わたらいまお》」とある。マナー違反であることはわかっていたが、
```

Markup forms:
- `漢字《ふりがな》` — pure-kanji base. The parser auto-detects the kanji span.
- `｜base《よみ》` — explicit pipe (full-width `｜` or ASCII `|`) when the base contains non-kanji characters (mixed kana, okurigana, katakana, etc.).

**Do not invent furigana.** Use only what the OCR actually captured. Names especially — preserve the publisher's chosen reading. If a pairing is unclear, leave the OCR as-is rather than guess.

### 2. Drop page numbers and running headers

Short, repeating top/bottom-of-page chrome (page numbers, chapter title repeated on every page, etc.) should be removed.

### 3. Reflow paragraphs across page breaks

Remove the `=== PAGE NNNN ===` markers from the output entirely. Join sentences split across pages.

### 4. Preserve chapter heading spacing

If raw text has triple blank lines around a short centered heading, keep that visual break in the output.

## Don't

- Don't paraphrase, modernize, or "improve" the prose.
- Don't add furigana that wasn't in the original.
- Don't merge furigana with a kanji base if you're not confident in the pairing — leave it inline.

## Output

Write `cleaned.txt` in this directory. jiten auto-detects Aozora markup via the `《...》` brackets and renders ruby automatically.

## Workflow: chunk and parallelize

**Do not run a single sub-agent over the whole book.** Single-agent runs covering more than ~15 pages stall: they make real progress through the first ~18 pages then spin and never finish, almost certainly because the agent's own context fills up between input read + accumulated output + tool overhead. We've reproduced this twice on a 45-page novel.

Instead, the orchestrating agent (you) should chunk the work into bounded ranges of **10–13 pages per sub-agent** and spawn them **in parallel**.

### 1. Find page boundaries in the source

```bash
awk '/^=== PAGE/ { print NR": "$0 }' scanned_text.txt
```

This gives you line numbers for every page marker. Use them to compute exact `offset` and `limit` for each chunk's `Read` call.

### 2. Plan chunks of 10–13 pages each

For a 45-page book that's 3–4 chunks. For a 200-page book that's ~16 chunks. Pick boundaries at scene breaks if obvious, but don't agonize — paragraphs that span boundaries can be reflowed when stitching.

### 3. Spawn sub-agents in parallel

**Single message with multiple `Agent` tool calls** so they actually run concurrently (sequential calls won't parallelize). Each sub-agent:

- Gets one bounded page range with the exact `offset` and `limit` for its slice of `scanned_text.txt`.
- Writes to its own unique path like `/tmp/cleaned_chunk_<id>.txt`. **Never have multiple agents write to the same file** — they will race.
- Has the cleanup rules embedded directly in the prompt. Don't tell sub-agents to re-read `AGENTS.md`; that wastes their context budget on rules you can copy-paste in 200 words.
- Returns a brief report (not the cleaned text — they wrote it to disk).

### 4. Verify each chunk before stitching

**Sub-agents can silently truncate** — they may report "done" while having stopped 10 pages short. For each chunk file, check that its last line matches the expected last line of that page range in `scanned_text.txt`. If a chunk is short, re-run just that range with a slightly narrower scope.

### 5. Concatenate and spot-check seams

```bash
cat /tmp/cleaned_chunk_a.txt /tmp/cleaned_chunk_b.txt /tmp/cleaned_chunk_c.txt > cleaned.txt
```

Then look at the boundaries between chunks: paragraph breaks should be sensible, no half-sentences. If a sentence got bisected at a chunk boundary, fix it inline — it's faster than re-running an agent.

### 6. Final verification

```bash
grep -c "=== PAGE" cleaned.txt           # should be 0
grep -o "《[^》]*》" cleaned.txt | wc -l   # ruby annotation count — sanity-check it's nonzero
tail -3 cleaned.txt                       # confirm expected final line
```
