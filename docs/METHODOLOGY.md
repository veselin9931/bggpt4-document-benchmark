# Methodology

## Models

| Name here | Weights | Quantized by | Projector |
|---|---|---|---|
| `bggpt-q3.8` | INSAIT-Institute/BgGPT-4-Q3.8-27B | INSAIT | ggml-org, Qwen3.8-27B, BF16 |
| `qwen3.8` | Qwen/Qwen3.8-27B | this project | the same file |
| `bggpt-g4` | INSAIT-Institute/BgGPT-4-G4-31B | INSAIT | ggml-org, Gemma 4 31B, BF16 |
| `gemma-4` | google/gemma-4-31B-it | this project | the same file |

**Vision tensors.** SHA-256 of every vision tensor in the published BF16 weights is equal within each pair: 333 of 333
for Qwen, 356 of 356 for Gemma. One projector file per pair is therefore valid for both models.

**Base model quantization.** Hugging Face BF16 → GGUF BF16 → Q4_K_XL, with INSAIT's type for every single tensor. The
importance matrix was computed on a Q8_0 copy, because BF16 does not fit in 48 GB, with 400 chunks of 512 tokens of
Bulgarian and English Wikipedia.

## Runtime and settings

llama.cpp 1.1.1 (commit 1579b0254) on a MacBook Pro with Apple M5 Pro and 48 GB of memory. One request at a time,
context 36,864, KV cache q8_0. Temperature 0, top-p 0.95, top-k 20 (Qwen) or 64 (Gemma), at most 8,192 new tokens, no
thinking. Speculative decoding was off for images and on for text questions. Each model uses its own chat template.

The transcription prompt is in Bulgarian and identical for all models. In English: "Copy all the text in the image
exactly as written, without explanations and without changes. Put table rows on separate lines and separate the cells
with |."

## Page sets

**Real scans, 21 pages.** Public municipal council and company files and Wikimedia Commons. 244 fields were defined; two
were too hard to read even for people and are not counted, which leaves 193 printed and 49 handwritten or stamped.

*Reference values.* An AI model outside the comparison read the fields from the images. For printed fields, 160 of 193 agree with the PDF text layer,
21 differ from it and were decided from the image, and 12 are on pages without a text layer. One person then reviewed all
51 handwritten or uncertain values on cards that showed the image next to the proposed value: 47 were confirmed and 4
corrected. Showing the proposal is faster but can bias the reviewer towards it.

**Converted pages, 20 pages.** Pages of digital PDFs from public institutions with one column and no tables, rendered at
150 dpi. Ten were degraded like a scan (tilt, blur, noise, JPEG) and ten like a poor phone photo (low resolution,
perspective, uneven light). They contain 344 numbers.

**Synthetic pages, 30 pages.** Generated reports with random names and figures: 10 clean, 10 scan-like, 10 like a poor
photo. See `scripts/make_synthetic_pages.py`.

## Scoring

- **Fields.** A field is read if its exact value occurs in the transcription. Spacing, punctuation, case and
  Latin/Cyrillic look-alikes are ignored. An extra digit or letter next to the value makes it wrong. The metric does not
  check that a value was assigned to the right label, and it does not penalise invented text elsewhere on the page.
- **Character error rate.** Edit distance divided by the length of the expected text, averaged over pages. Whitespace,
  dotted lines, markdown and quote style are ignored on converted pages. Text that is correct but in another order still
  counts as errors.
- **Repetition.** An answer is stopped and counted as a loop after more than 300 blank characters or more than 1,000
  copies of one character in a row. Text written before the loop is scored; the rest of the page counts as missed.
  Ten stopped pages were later run again with limits of 3,000 blanks and 10,000 copies. None recovered and every score
  stayed the same.

## Statistics

Intervals are 95% percentile bootstrap intervals over whole pages (5,000 samples), because errors cluster on pages.
Shares in the knowledge tests use Wilson intervals. Paired counts use the exact two-sided McNemar test. There is no
correction for multiple comparisons.

## Changes after the first results

These decisions were made after some output had been seen. Each one applies to all four models, and all earlier answers
were scored again from the saved replies.

1. **Field matching.** Dates followed directly by "г" and letter-spaced headings were first rejected. Found on the first
   model, `bggpt-q3.8`, where it changed five fields to correct.
2. **Look-alike letters** first counted as errors on converted pages. Also found on the first model.
3. **Repetition stop.** Added while `bggpt-g4` was running, first for blanks, then for repeated characters. Two of its
   looped pages had already run to the 8,192-token limit and were kept. No other earlier answer would have been affected.
4. **Human review of handwriting** came after all runs. It raised the number of counted fields from 42 to 49 and did not
   change the conclusions.

**Timing.** The laptop slept during five `gemma-4` pages. The answers are complete, but those times are excluded, as are
the times of looped pages.

## Knowledge tests

**BulMMLU.** The published test files hold 490 questions, although the dataset card states 523. Three of them have the
correct text under two letters; without them the result is 54.6%. The prompt asks for a short justification and a final
line with the letter. Only `bggpt-q3.8` was run on the full set.

**EXAMS-V.** A random sample from the Bulgarian part. The reported numbers use the 100 questions that all four models
answered, 50 text-only and 50 visual. The first answer parser accepted only numbers; letters were added later and all
replies were scored again.
