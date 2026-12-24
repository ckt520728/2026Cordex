# 2026Cordex

Project workspace initialized on 2026-05-05.

## ICMOL 2026 多模態研究工作台

[引擎與安裝說明](outputs/20261221-icmol-multimodal-ml/) · [RA 血清蛋白與 AlphaFold 3D 報告](outputs/20261221-icmol-multimodal-ml/evidence/ra-jak/RA-JAK-AlphaFold.html) · [驗收與踩坑紀錄](2026-12-21-icmol-2026-multimodal-ml-wrap-up-pitfalls.md)

## Live presentations (GitHub Pages)

- **David Sussillo — 從 FORCE 到 Population Dynamics（互動簡報）**：
  https://ckt520728.github.io/2026Cordex/outputs/david-sussillo-force-to-ctpd-2026-05-21/artifacts/deck.html
  （PPTX：https://ckt520728.github.io/2026Cordex/outputs/david-sussillo-force-to-ctpd-2026-05-21/artifacts/deck.pptx）

## Overview

This repository is prepared as a neutral starting point. Add the project goal,
chosen stack, setup steps, and run commands here as the implementation takes
shape.

## Self-improving second brain

- [自我改進第二大腦使用手冊](docs/second-brain-user-manual.md) — daily and weekly operating loop, experiments, evidence, decisions, and failure reviews.

## Submission package

**Created:** 2026-07-04  
**Target-journal assumption:** clinical-translational dementia journal, formatted toward *Alzheimer's & Dementia: Diagnosis, Assessment & Disease Monitoring* style conventions where feasible without a user-specified journal template.

### Files

- `manuscript_submission_ready.md` — journal-facing English manuscript with title page, structured abstract, keywords, Research in Context, main text, evidence table, clinical translation table, limitations, declarations, and working references.
- `facebook_essay_final.md` — Traditional Chinese public-facing Facebook essay, evidence-bound and non-diagnostic.
- `homepage_blog_post_final.md` — Traditional Chinese homepage-compatible Markdown post with YAML front matter and corrected binding-cost direction.

### Open before actual submission

1. Replace all author placeholders in `manuscript_submission_ready.md`.
2. Confirm target journal and adapt references to its exact style.
3. Add conflict-of-interest, funding, acknowledgements, and author-contribution details.
4. If submitted as a formal review, add a full search strategy. Current methods describe a curated 74-to-55 corpus, not a registered systematic review.

## Structure

- `docs/` - project notes, decisions, and planning documents
- `tasks.md` - current work list and next steps

## Getting Started

1. Define the project scope in this README.
2. Choose the implementation stack.
3. Add setup and run instructions once the first working code exists.

## Oak Loop Engineering

- Installable skill: [`skills/oak-loop-engineering/`](skills/oak-loop-engineering/)
- Wrap-up and pitfalls:
  [`outputs/oak-loop-engineering-2026-07-24/WRAP-UP.md`](outputs/oak-loop-engineering-2026-07-24/WRAP-UP.md)
- Reproducible run artifacts:
  [`outputs/oak-loop-engineering-2026-07-24/artifacts/`](outputs/oak-loop-engineering-2026-07-24/artifacts/)
