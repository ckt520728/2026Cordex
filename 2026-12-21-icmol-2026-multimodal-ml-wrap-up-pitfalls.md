---
title: ICMOL 2026 多模態資料與機器學習引擎｜收工總結與踩坑紀錄
date: 2026-12-21
tags:
  - codex
  - icmol-2026
  - multimodal-ml
  - clinical-ai
  - independent-audit
  - pinebioml
  - omixis
  - lessons-learned
type: task-wrap-up
status: partial
project: ICMOL 2026 Multi-modality ML
skill: clinical-multimodal-ml-audit
---

# ICMOL 2026 多模態資料與機器學習引擎｜專案收工與踩坑紀錄

## 2026-12-21 增補｜體液質譜與 AlphaFold DB

[程式與重跑方式](outputs/20261221-icmol-multimodal-ml/README.md) · [RA 互動報告](outputs/20261221-icmol-multimodal-ml/evidence/ra-jak/RA-JAK-AlphaFold.html) · [MS3D 合成示範](outputs/20261221-icmol-multimodal-ml/evidence/ms3d/browser/MS3D.html) · [驗收摘要](outputs/20261221-icmol-multimodal-ml/audit.md)

本版加入 MS3D 與 RA 文獻結構對照。乾淨工作副本通過 64 項測試及七案瀏覽器下載。PTX3、FGF19、IL-17A 共 752 個殘基已與 UniProtKB 全長序列核對。公開的 AlphaFold DB v6 結構已實測。OMIXIS 真實執行、完整跨平台流程及本次獨立稽核仍為 BLOCKED。

|問題|處理及重驗|
|---|---|
|OMIXIS 可給定量峰，化合物註解無法確認蛋白身分。|MS3D 必須有額外的蛋白鑑定與唯一胜肽對照。未定位的峰保留在 QC。|
|RA 研究使用 Olink，沒有原始質譜峰。|另建文獻參考報告。僅呈現反應組變化方向，避免虛構個人 NPX 與質譜證據。|
|PTX3 搜尋也命中 PITX3，且單鏈預測不足以代表天然八聚體。|核對人類主基因名、accession、全長序列與模型版本，局部信心和相對位置誤差分開解讀。|
|未帶 Reference ZIP 時，重建拋出 StopIteration。|保留 DOI、Fig. 3B 與文章指紋，無 ZIP 時明列本機未核對原文。有 ZIP 時必須驗證指紋。|

下方為增補前的六案基線紀錄，先前獨立稽核只涵蓋該版本。

---

## 原六案基線結論

本次完成 **ICMOL 2026 本機可重現多模態研究工作台** 之 Phase 2 收尾補漏、Phase 3 **獨立稽核（Gemini Carbon High）**、瀏覽器端到端實測與本機 Flask 伺服器驗證，並將整套工程與獨立稽核規範沉澱為可重複使用技能 `clinical-multimodal-ml-audit`。

核心原則：**合約測試不等於真實平台整合；合成工程驗證通過不等於臨床效能；獨立稽核必須在乾淨環境以零專案模組匯入的公式重算。**

- **專案路徑**：`G:\我的雲端硬碟\2026 Multi-modality data and machine learning`
- **本機網址**：`http://127.0.0.1:8765`（以 `.\start.ps1` 或 `python app.py serve` 啟動）
- **獨立稽核報告**：`audit.md`（17 項必檢清單中 **15 PASS / 0 FAIL / 2 外部上游 BLOCKED**）
- **交接紀錄**：`handoffs.md`
- **可重用技能**：`C:\Users\User\.gemini\config\skills\clinical-multimodal-ml-audit\SKILL.md`（同步收錄於 GitHub `ckt520728/2026Cordex`）

---

## 六項最終狀態總覽

| 評估面向 | 狀態 | 實測摘要 |
|---|---|---|
| **本機原型** | **PASS** | CLI、契約 v1.0、配對 QC、單模態與融合建模、固定 `seed=42` 位元級重現性（`max_abs_diff = 0.0`）、獨立公式重算（誤差 $\le 3.55 \times 10^{-15}$）、Flask API 及本機 Chrome 端到端實測（`browser_check.py` 六案截圖與下載核對誤差 `0.0`）全數 PASS。 |
| **七模態支援** | **PASS** | `ALL` 同批 123 人完整驗證 `ms`、`fluid`、`eeg`、`hrv`、`mri`、`text`、`structured` 七類 reader、邊界攔截、缺失 3 人隔離至 `fallback.csv` 與融合比較。 |
| **OMIXIS** | **BLOCKED** | `test_app.py -k omixis` 與 `bridge.py` 轉置契約測試 PASS；上游 `ICMOL/omixis`（`ccc99089...`）無執行碼，缺真實單極性 `mzML → 定量 TSV` 執行紀錄。 |
| **PineBioML** | **PASS** | 於獨立 `pine.lock` 乾淨環境驗證真實原始碼 `PineBioML 1.3.0.8`（`237218ee...`）之 `IO.read_file` 與僅依訓練集擬合之 `RemoveDummy` 子集。 |
| **跨平台流程** | **BLOCKED** | `bridge.py` 銜接 PineBioML 實測 PASS，但前端缺真實 OMIXIS 產物，依 `AGENTS.md` 整體升級標 BLOCKED。 |
| **獨立稽核** | **PASS** | 由未參與實作的獨立稽核員（`7b7a871b-4551-4413-b6a4-eb5ee66dfd8f`，經使用者核准改用 Gemini Carbon High）完成，**0 FAIL**。 |

### 三組必要案例（+ ALL）分案摘要
- **合成工程測試**：`V1`、`V2a`、`V2b`、`V2c`、`V3`、`ALL` 全數 **PASS**（`pytest -q` 33 passed、`validation/check.py all` 6/6 PASS）。
- **原研究重現**：`V1`、`V2a`、`V2b`、`V2c` 標 **BLOCKED**（缺原研究逐人資料；V2c 另缺尿液專屬縱向文獻與正規化定義）；`V3` 標 **N/A**（綜述概念架構，無既定融合模型）；`ALL` 標 **N/A**（合成壓力測試）。
- **外部驗證**：六案全數 **BLOCKED**（單中心合成資料，無多中心真實外部世代）。

---

## 主要踩坑與解法（Encountered Pitfalls）

### 1. 正則表達式串接漏寫前置 `|`，導致洩漏攔截失效
- **現象**：檢查 `modeling.py` 的 `_check()` 時，發現 `V3`（`age`）與 `V1`（`delta`）的防洩漏正則以 `banned += r'(^|[^a-z])age|...'` 與 `banned += r'delta|...'` 串接，漏掉開頭的 `|`，導致前一段結尾的 `標籤` 與新段開頭黏在一起（變成 `標籤delta`），使 `age_years` 與 `delta_ptx3` 欄位得以繞過檢查。
- **解法**：依 TDD 規範先於 `test_modeling.py` 補寫 `age_years`（V3）與 `delta_ptx3`（V1）失敗測試，確認失敗後補回前置 `|` 並全套回歸通過。
- **教訓**：串接 regex 規則務必以 `|` 開頭（或改用清單 `'|'.join(patterns)`），且每個分支的第一個關鍵字都要有對應的負向單元測試。

### 2. PowerShell `>` 重導向輸出 UTF-16 LE 檔名 `test*.txt` 導致 `pytest` 收集崩潰
- **現象**：前序稽核在 PowerShell 中將測試結果重導向為 `evidence/audit/testV1.txt`（UTF-16 LE BOM `0xff 0xfe`），導致執行 `python -m pytest -q` 時 `pytest` 誤收該檔並拋出 `UnicodeDecodeError`。
- **解法**：新增 `pytest.ini` 設定 `norecursedirs = evidence runs Reference .git __pycache__`，且後續稽核輔助檔一律禁止以 `test` 開頭命名。
- **教訓**：Windows PowerShell 5.1 的 `>` 預設編碼是 UTF-16；專案應透過 `pytest.ini` 明確隔離輸出與證據目錄。

### 3. 直接用靜態預覽開啟 `index.html` 造成 `/sample/V2a` 回傳 404 卻顯示模糊錯誤
- **現象**：使用者在瀏覽器開啟介面、選擇 `V2a` 並點擊「↓ 載入範例」時出現 `⚠ V2a.csv 範例載入失敗，請重試`。盤查本機連接埠發現當時並未執行 `python app.py serve`，僅有 VS Code 靜態預覽伺服器在運行，因此 `fetch('/sample/V2a')` 實際收到 `HTTP 404`，但前端未顯示狀態碼與排除指引。
- **解法**：更新 `index.html` 顯示明確 HTTP 狀態碼，遇 `404` 時直接提示改用 `.\start.ps1` 或 `python app.py serve` 啟動後端並開啟 `http://127.0.0.1:8765`；同時於沙盒外啟動實機 Flask 伺服器並驗證 `HTTP 200`（`47597 bytes`）。
- **教訓**：前後端分離的單頁 HTML 介面，遇到非 2xx 回應時應直接顯示 HTTP 狀態碼與啟動方式提示，避免使用者誤判為資料檔案損壞。

### 4. Werkzeug `TRUSTED_HOSTS` 對 IPv6 `[::1]:8765` 的冒號切分行為
- **現象**：新增 `test_sample_hosts` 測試 `Host: [::1]:8765` 時，即便將 `'[::1]'` 與 `'::1'` 加入 `TRUSTED_HOSTS`，Werkzeug 仍回傳 `400 Bad Request (Host '[::1]:8765' is not trusted)`，因為其檢查邏輯對第一個 `:` 進行切分。
- **解法**：因本機服務固定綁定 IPv4 `127.0.0.1`，契約與測試明確鎖定 `127.0.0.1:8765` 與 `localhost:8765`，並在 README 明示使用該兩組本機位址。
- **教訓**：Flask/Werkzeug 的 `TRUSTED_HOSTS` 與 IPv6 方括號格式相容性需實測確認，不可憑印象假設。

### 5. Windows Sandbox 無法存取 Google Drive 虛擬磁碟（`G:`）
- **現象**：在沙盒模式執行 PowerShell 存取 `G:\我的雲端硬碟\...` 會回傳 `Access is denied` 並退回 `System32`。
- **解法**：純讀寫改用內建檔案工具；需執行 Python 測試、`uv` 環境同步或啟動供本機瀏覽器連線的 Flask 伺服器時，針對單一必要指令使用主機環境執行。
- **教訓**：雲端虛擬掛載磁碟（Dokan/WinFsp）與 Windows 沙盒權限邊界不同，需將資料讀寫與命令執行明確分工。

### 6. 背景 Subagent 的互動權限提示在 CLI 端 60 秒逾時
- **現象**：Phase 3 獨立稽核 subagent 嘗試執行 `browser_check.py` 時，未沙盒權限核准提示在背景逾時 60 秒。
- **解法**：嚴守「不繞過權限、未實測不標 PASS」原則，先由獨立稽核員誠實標記 `BLOCKED`；隨後由主會話於同一乾淨環境執行 `browser_check.py`（Exit 0），再交回獨立稽核員以唯讀方式核對 `manifest.json` SHA-256、8 張截圖與 `checks.json`（誤差 `0.0`）後正式升級為 `PASS`。
- **教訓**：安全邊界與獨立稽核職責可以兼得——由主會話代跑被互動門檻阻擋的單一指令，但驗收判定權與跨檔指紋查核仍完全歸屬獨立稽核員。

### 7. Mock／契約測試通過不得冒充真實平台整合
- **現象**：`ICMOL/omixis` 公開庫該 commit 僅含說明文件與無強度標準品表，無可執行程式碼。
- **解法**：將 `OMIXIS 契約測試`（PASS）與 `OMIXIS 真實整合 / 跨平台流程`（BLOCKED）嚴格拆開，保留明確解除條件指令。
- **教訓**：研究型軟體最危險的錯誤是把「格式轉置測試通過」寫成「平台整合完成」；誠實標記 `BLOCKED` 才是可信交付的基礎。

---

## 下一步可執行行動

1. **解除 OMIXIS 與跨平台阻塞**：取得授權、無個資之單一極性 `mzML`，以正式版 OMIXIS 2.2.0 GUI 產出定量 feature TSV 與樣本對照後，執行 `bridge.py --tsv ...` 驗收。
2. **正式臨床研究前確認**：依 `docs/plan.md` 確認 IRB／資料授權、受控運算環境、V2c 尿液 miRNA 專屬縱向正規化方法與多中心留一中心驗證方案。
3. **複用本次經驗**：未來啟動任何臨床／生醫多模態 ML 原型與獨立稽核專案時，直接載入技能 `clinical-multimodal-ml-audit`。
