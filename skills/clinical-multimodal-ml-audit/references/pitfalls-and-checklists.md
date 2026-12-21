# Operational Checklist & Verified Pitfalls (ICMOL 2026 Reference)

## 7 Verified Pitfalls to Prevent

1. **Regex Concatenation Missing Leading `|`**:
   - *Bug*: `banned += r'(^|[^a-z])age|...'` or `banned += r'delta|...'` without a leading `|` glues the first new token onto the last token of the base regex (e.g. `標籤delta`), silently letting `age_years` or `delta_ptx3` bypass leakage checks.
   - *Fix*: Always prefix concatenated alternation branches with `|` and write explicit TDD regression tests for the first token in each branch.
2. **PowerShell UTF-16 Redirection Breaking `pytest` Collection**:
   - *Bug*: Redirecting logs in Windows PowerShell (`> evidence/audit/testV1.txt`) writes UTF-16 LE BOM (`0xff 0xfe`); `pytest` then discovers `test*.txt` and crashes with `UnicodeDecodeError`.
   - *Fix*: Add `pytest.ini` with `norecursedirs = evidence runs Reference .git __pycache__`, and never name log files starting with `test`.
3. **Static Preview Server Serving `index.html` Without Flask Backend**:
   - *Bug*: Opening `index.html` in VS Code Live Preview causes `fetch('/sample/<case>')` to return HTTP 404; a generic error string hides the cause.
   - *Fix*: Surface `resp.status` in the UI and on `404` explicitly instruct the user to run `.\start.ps1` or `python app.py serve` and open `http://127.0.0.1:8765`.
4. **Werkzeug `TRUSTED_HOSTS` vs. IPv6 `[::1]:port`**:
   - *Bug*: Werkzeug splits `Host` on the first `:` when validating `TRUSTED_HOSTS`, rejecting `[::1]:8765` with HTTP 400.
   - *Fix*: Bind local dev servers explicitly to `127.0.0.1`, document `http://127.0.0.1:8765` / `http://localhost:8765`, and test both hosts in `test_app.py`.
5. **Windows Sandbox vs. Google Drive Virtual Mount (`G:\`)**:
   - *Bug*: Sandboxed PowerShell commands cannot access Google Drive virtual mounts (`Access is denied` / fallback to `System32`).
   - *Fix*: Use file tools directly for reading/editing, and run terminal test/env commands with host access only when accessing `G:\` or starting a user-reachable local server.
6. **Subagent Interactive Approval Timeouts on Browser Automation**:
   - *Bug*: Headless Chrome E2E (`browser_check.py`) launched by a background subagent can time out waiting for interactive terminal approval.
   - *Fix*: Never bypass or mark unexecuted tests as `PASS`. Record `BLOCKED`, or run the command in the foreground session and have the independent auditor verify the resulting `manifest.json` SHA-256, `checks.json`, and screenshots read-only.
7. **Conflating Contract/Mock Tests with Real Platform Integration**:
   - *Bug*: Passing a TSV transposition test using an upstream example table without real raw-to-quantification execution logs.
   - *Fix*: Keep `Contract Test = PASS` strictly separate from `Real Integration = BLOCKED` and escalate cross-platform status to `BLOCKED` until real run logs and outputs exist.

## Phase 3 Audit Verification Checklist

- [ ] Fresh venv synced from `requirements.lock` (exact Python minor version verified).
- [ ] `pytest -q -k v1` and `pytest -q` exit 0.
- [ ] `validation/check.py all` passes within `atol=1e-8`.
- [ ] Two consecutive `app.py run all` runs match with `max_abs_diff == 0.0`.
- [ ] Independent script (AST-verified zero project imports) recomputes `AUPRC`, `AUROC`, `Brier`, `MAE`, `RMSE`, `R²`, `BAG` within `1e-8`.
- [ ] `train ∩ test = ∅`; `predictions.csv` subjects == `split.csv (role=='test' & complete)`; partial subjects isolated in `fallback.csv`.
- [ ] Row-order shuffle invariance + duplicate/unit/future/leakage interception verified.
- [ ] Isolated third-party platform venv verified against pinned git commits.
- [ ] Browser E2E (`browser_check.py`) downloads match CLI metrics (`diff == 0.0`) and screenshots show `模擬資料` disclaimer.
- [ ] Sensitive data & clinical-claim scan returns 0 hits.
