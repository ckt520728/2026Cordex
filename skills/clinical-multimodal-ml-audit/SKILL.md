---
name: clinical-multimodal-ml-audit
description: >-
  Use when designing, implementing, testing, or independently auditing a local
  reproducible clinical/biomedical multimodal machine learning workbench (多模態資料與機器學習引擎、
  獨立稽核、防資料洩漏、受試者層級切分、合成工程驗證與平台整合驗收).
---

# Clinical Multimodal ML Workbench & Independent Audit

Build and verify a reproducible, subject-level clinical/biomedical multimodal ML engine with strict data-contract enforcement, anti-leakage guardrails, three-dimensional acceptance reporting (synthetic engineering vs. original-study reproduction vs. external validation), and clean-environment independent Phase 3 auditing.

## When to Use

- Building a local prototype or research workbench that aligns multiple biomedical modalities (e.g., mass spectrometry, fluid biomarkers, EEG, HRV, neuroimaging ROI, clinical text, structured EHR) per subject and visit.
- Comparing single-modality baselines against early, late, gradient-boosting, and out-of-fold stacking fusion models on the exact same held-out test subjects.
- Running a formal 3-phase workflow (Phase 1 Planner/Contract → Phase 2 Executors/TDD → Phase 3 Independent Auditor in a clean venv) with zero-import metric recomputation.

**When NOT to use:**
- Deploying to production clinical environments or uploading identifiable patient data (PHI/PII) to cloud sync folders or remote APIs.
- Claiming clinical efficacy from synthetic fixtures or mock platform adapters.

## Core Principles (Non-Negotiable)

1. **Contract-First & Subject-Level Alignment**:
   - Never align rows by positional order; require explicit pseudonymous keys (`subject_id`, `visit_id`, `sample_id`), ISO 8601 timestamps with timezone (normalized to UTC), `acquired_at <= available_at`, and explicit `index_time` windows.
   - Isolate (never silently drop or zero-impute) missing visits, anuria (`無法採樣`), non-detect (`未檢出` / `< LOD`), missed draws (`漏採`), duplicate keys, and mismatched units/specimens.
2. **Zero-Leakage Modeling**:
   - Split strictly by `subject_id` (`train ∩ test = ∅`).
   - Fit all imputers, scalers, TF-IDF vectorizers, feature selectors, and OOF stackers inside training folds only.
   - Block leakage-prone column names (e.g., future follow-up values, deltas, outcomes, birthdates, age-derived filenames) via regex with explicit alternation (`|`) at every concatenation boundary.
   - For Brain Age Gap (`BAG = predicted - actual`), fit age-bias correction strictly on training OOF residuals and evaluate primary metrics (`MAE`, `RMSE`, `R²`) strictly on **uncorrected** predictions.
3. **Honest Evaluation & Uncertainty**:
   - Report paired metric deltas (`fusion - reference`) with subject-level bootstrap 95% CIs on the exact same complete test subjects; isolate partial-modality subjects into a separate `fallback.csv`.
   - Allow "no improvement" or "insufficient evidence" as valid outcomes; never use model score thresholds to gate engineering PASS/FAIL.
4. **Three-Dimensional Acceptance Status**:
   - Separate every clinical case into: **Synthetic Engineering Test** (`PASS`/`FAIL`), **Original Study Reproduction** (`BLOCKED` without individual-level source data, or `N/A` for conceptual review frameworks), and **External Validation** (`BLOCKED` without external multi-site cohorts).
   - Mock/contract tests PASS never upgrade missing real third-party platform runs (`BLOCKED`).
5. **Independent Phase 3 Audit**:
   - Only an agent that did **not** participate in implementation may sign `audit.md`.
   - Rebuild a fresh isolated Python venv from lockfiles, run determinism checks across two consecutive runs (`max_abs_diff <= 1e-8`), and recompute primary metrics (`AUPRC`, `AUROC`, `Brier`, `MAE`, `RMSE`, `R²`, `BAG`) with an **independent script that imports zero project modules**.

## Workflow

### Phase 1: Contract, Plan & Acceptance Matrix
1. Freeze `docs/plan.md`, `docs/contract.md` (v1.0 schema, units, time windows, module boundaries), and `docs/matrix.md` (source section → input fields → analysis → test → expected value → evidence path).
2. Lock dependencies (`requirements.lock`, plus isolated lockfiles such as `pine.lock` for third-party libraries) and add `pytest.ini` with `norecursedirs = evidence runs Reference` so logs never break test discovery.
3. Initialize `handoffs.md` to track roles, approved models, evidence paths, and blockers.

### Phase 2: TDD Implementation & Local Web UI
1. **Write failing tests first** for every case rule, unit/specimen mismatch, row-order shuffle invariance, duplicate key, future-timestamp rejection, and leakage regex boundary.
2. Implement:
   - `cases.py`: deterministic synthetic generator (`seed=42`) + strict validator/feature extractor.
   - `modeling.py`: subject-level split, fold-local preprocessing, single/early/boost/late/OOF-stack evaluation, paired bootstrap 95% CI, `fallback.csv`, and linear feature contributions.
   - `app.py` + `index.html`: shared CLI & Flask backend (`run` / `serve`), 4-step researcher workflow (Import & Mapping → Alignment & QC → Experiment Setup → Results & Download), always displaying a `模擬資料` badge and actionable HTTP status errors (e.g., HTTP 404 when opened via static preview instead of `app.py serve`).
   - `validation/`: frozen CSV fixtures, `expected.json` (`atol=1e-8`), and one-command `check.py`.
   - `bridge.py`: isolated third-party platform adapter (e.g., TSV transposition → `PineBioML.IO.read_file` → train-only `RemoveDummy`).

### Phase 3: Clean-Environment Independent Audit
1. Create a fresh venv in `%TEMP%\<audit-env>` using `uv venv` + `uv pip sync requirements.lock` (and separate venv for third-party lockfiles).
2. Execute in order:
   - `python -m pytest -q -k v1`
   - `python app.py run V1`
   - `python -m pytest -q`
   - `python validation/check.py all`
   - Two consecutive `python app.py run all` runs → verify `max_abs_diff == 0.0` across all CSVs.
3. Run zero-import metric recomputation, shuffled-row & 20+ boundary/leakage checks, isolated third-party bridge checks, headless Chrome E2E (`browser_check.py`), and sensitive-data / clinical-claim scan.
4. Deliver `audit.md` and update `handoffs.md` with exact `PASS` / `FAIL` / `BLOCKED` statuses and concrete unblock commands.

## Reference Checklist & Known Pitfalls

See [references/pitfalls-and-checklists.md](./references/pitfalls-and-checklists.md) for the full operational checklist and 7 verified real-world pitfalls from the ICMOL 2026 project.
