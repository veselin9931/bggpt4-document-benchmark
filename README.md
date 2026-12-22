# Can clean test pages tell you which model to trust with real Bulgarian documents?

**No, not in this test.** On clean generated pages, all four models looked excellent and Gemma 4 made the fewest errors.
On real scanned deeds and forms, both Gemma-based models sometimes got stuck on dotted form lines, repeated dots or
blanks without end, and lost the rest of the page. The generated pages gave no hint of this.

| | BgGPT 4 Q3.8 27B | Qwen3.8 27B | BgGPT 4 G4 31B | Gemma 4 31B |
|---|---:|---:|---:|---:|
| **Generated pages:** character error rate, 30 pages | 0.34% | 0.34% | 0.38% | **0.18%** |
| **Real scans:** printed fields read exactly, 193 fields | 98.4% | **99.0%** | 75.6% | 88.6% |
| **Real scans:** pages with endless repetition, of 21 | **0** | **0** | 7 | 2 |

This is a small, independent pilot study that ran entirely on one laptop: 41 document pages and 30 generated pages, one
run per page, one quantization. It can show large failures, not settle small differences. See
[Limitations](#limitations) before quoting a number.

## Three findings

**1. The easy test hid the failure that matters.** The generated pages have no dotted lines, stamps or handwriting. Real
forms do. On the 14 real scans that BgGPT G4 finished normally, the four models read 120, 122, 116 and 116 of 123 printed
fields, so repetition explains most of the gap.

**2. Adaptation to Bulgarian brought no measurable gain in reading.** The second question of this study was whether
BgGPT 4 (INSAIT) reads Bulgarian documents better than the models it was adapted from. BgGPT Q3.8 and Qwen3.8 differ by
one printed field of 193. This is plausible: the vision weights are identical within each pair. It says nothing about
writing, conversation or knowledge of Bulgaria.

**3. No model can be trusted with handwriting alone.** Each one misses almost every second handwritten or stamped field,
and wrong values look plausible: a surname was replaced by a different, common surname.

**In practice:** for printed Bulgarian documents, either Qwen-based model was a good choice here. Have a person check
handwritten values, stop runaway answers automatically, and test with your own documents before you deploy.

## The repetition failure

| Pages with endless repetition | BgGPT 4 Q3.8 | Qwen3.8 | BgGPT 4 G4 | Gemma 4 |
|---|---:|---:|---:|---:|
| Real scans (21) | 0 | 0 | 7 | 2 |
| Converted PDF pages (20) | 0 | 0 | 2 | 1 |
| Generated pages (30) | 0 | 0 | 0 | 0 |

A typical case is a form line such as `APPROVED: ..........`. The model starts to copy the dots and never returns to the
text. Because this wastes minutes per page, the runner stops an answer after more than 300 blanks or 1,000 copies of one
character in a row.

**Did the stop cut off answers that would have recovered?** No sign of it. Two of the twelve looped pages had run to the
8,192-token limit before the stop existed. The other ten were run again with limits ten times higher: eight looped past
the higher limit, two ran to the token limit, and none returned to the text. No score changed.

**What is not known: the cause.** It may lie in the model, in the 4-bit weights or in the runtime. BgGPT G4 looped on
seven pages that Gemma 4 finished, Gemma 4 on one that BgGPT G4 finished (exact McNemar p = 0.07), so a difference
between the two is possible but not established. The next experiment is to repeat the looped pages with less compressed
weights.

## Detailed results

| | BgGPT 4 Q3.8 27B | Qwen3.8 27B | BgGPT 4 G4 31B | Gemma 4 31B |
|---|---:|---:|---:|---:|
| **Real scans, printed fields** (193) | 190 | **191** | 146 | 171 |
| 95% interval, resampling pages | 96.7–100% | 97.4–100% | 59.0–89.9% | 77.5–95.9% |
| **Real scans, handwritten or stamped fields** (49) | 27 | 26 | 27 | **28** |
| 95% interval, resampling pages | 44.4–65.4% | 37.7–71.7% | 40.3–72.9% | 38.4–80.5% |
| **Converted PDF pages, scan-like**, character error rate | **0.18%** | 0.55% | 0.52% | 0.46% |
| **Converted PDF pages, poor photo**, character error rate | **1.59%** | 2.15% | 1.93% | 1.61% |
| Numbers read exactly on converted pages (344) | **343** | 340 | 338 | 341 |
| Table figures read exactly on generated pages (540) | 535 | 534 | **540** | **540** |
| Median time per real scan | 71 s | 71 s | 72 s | 75 s |

- **Qwen-based against Gemma-based, printed fields.** Against Gemma 4, the stronger of the Gemma pair, BgGPT Q3.8 leads by
  9.8 points (95% interval by page 2.4 to 21.1) and Qwen3.8 by 10.4 points (3.1 to 21.6).
- **BgGPT Q3.8 against Qwen3.8, converted pages.** BgGPT has the lower error rate (−0.46 points), but the interval (−1.23
  to +0.03) includes zero, and two pages where the models ordered or omitted text differently explain most of the gap.
- **BgGPT G4 against Gemma 4, printed fields.** BgGPT reads fewer (−13.0 points, −26.8 to −1.2), mostly because of three
  pages.

Times are for pages that finished normally, on an Apple M5 Pro with 48 GB. All intervals and paired tests are in
[`results/documents.json`](results/documents.json).

### Knowledge questions

| | Result | Note |
|---|---|---|
| BulMMLU, full set, BgGPT Q3.8, no thinking | 266 of 490 = 54.3% (49.9–58.6) | the other three models were not run on the full set |
| EXAMS-V, 100 Bulgarian exam questions as images | 95, 92, 94, 96 correct | same model order as above; no significant difference within the pairs |

INSAIT [reports](https://models.bggpt.ai/blog/bggpt-4-release-en) 54.1% on BulMMLU for the same quantized file, but with
thinking enabled and an unpublished prompt. The numbers are close, but this is **not a reproduction**, and it says
nothing about the gain over the base model.

## Method in brief

- **Paired design.** Each BgGPT 4 model is compared with its own base model. All four use Q4_K_XL with identical tensor
  types within each pair, the same llama.cpp build, prompt, image and sampling settings (temperature 0).
- **Same eyes, different language weights.** The vision tensors are byte-identical within each pair, so differences
  come from the language weights and their quantization.
- **Real scans.** 21 pages from published municipal and company files and Wikimedia Commons: notarial deeds, property
  acts, certificates, a contract, invoices, handwriting. A field counts only if its exact value is in the transcription.
- **Converted pages.** 20 pages from digital PDFs, rendered and degraded. The PDF gives the exact expected text.
- **Fixed settings.** Settings were written down before the runs. Every later change is
  [logged](docs/METHODOLOGY.md#changes-after-the-first-results), including two scoring fixes and the repetition stop.

Details: [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Limitations

- **Reference values were not produced independently.** An AI model that is not among the four tested
  transcribed the expected fields. 160 of the 193 printed values match the text layer of the source PDFs, which can
  contain errors of its own; the other 33 were checked only by the same AI model. One person reviewed all handwritten
  values, but saw the proposed value while doing so.
- **Small, convenient sample.** 21 real pages, mostly from two municipalities, with several pages of the same document
  type. Few invoices.
- **One run per page, one quantization.** Full-precision weights and other runtimes were not tested. The repetition may
  depend on the 4-bit weights or on this runtime.
- **The base models were quantized by us.** INSAIT does not publish its calibration text, so the importance matrix
  differs from theirs although the tensor types match.
- **The image setup is ours.** The BgGPT 4 GGUF files are text-only. They were combined with the public projector file
  of the matching base model.
- **Many comparisons, no correction.** P-values are descriptive. Field-level tests treat fields as independent, which
  they are not, so the page-level intervals are the safer guide.

## Data and privacy

The real documents contain personal data. **The pages, expected values and transcriptions are not published**, only
totals. This limits reproducibility: the headline table can be recalculated only by someone who builds a similar set.
You can run the same evaluation on your own documents.

| Data | In this repository | Reason |
|---|---|---|
| Real scans, converted pages | totals | personal data |
| Synthetic pages | generator and scores per page | invented content |
| BulMMLU | scores per question | [CC BY 4.0](https://huggingface.co/datasets/DCL-IBL/BulMMLU-Dataset) |
| EXAMS-V | totals | [the dataset](https://huggingface.co/datasets/MBZUAI/EXAMS-V) states no licence |

## Run it

Needs Python 3.12+, [llama.cpp](https://github.com/ggml-org/llama.cpp) and about 30 GB of free memory. File names,
projector revisions and all settings are in [`config/models.json`](config/models.json); put the model and projector
files in one directory.

```bash
pip install -e ".[pages,test]"
pytest

# 30 synthetic pages with exact ground truth (uses macOS fonts)
python scripts/make_synthetic_pages.py data/synthetic
python scripts/run_documents.py bggpt-q3.8 data/synthetic/pages.json \
  --scoring synthetic --models-dir ~/models --out runs/synthetic-bggpt-q3.8.jsonl

# BulMMLU, after downloading its test CSV files
python scripts/run_bulmmlu.py bggpt-q3.8 data/bulmmlu --models-dir ~/models --out runs/bulmmlu-bggpt-q3.8.jsonl
```

To test your own scans, write a `pages.json` like this and use `--scoring fields`:

```json
[{"id": "deed-1", "kind": "deed", "image": "deed-1.png",
  "fields": [{"kind": "printed", "name": "case number", "value": "123/2024"}]}]
```

Every answer is saved at once, and an interrupted run continues where it stopped.

## Licence and credits

Code: [MIT](LICENSE). BulMMLU question identifiers and answer keys: DCL-IBL, CC BY 4.0. The models have their own
licences. This project is not affiliated with INSAIT, Alibaba or Google.
