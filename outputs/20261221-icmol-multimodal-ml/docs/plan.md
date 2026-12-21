# ICMOL 2026 研究用引擎規劃

先交付本機、單中心、合成資料的可重跑比較。判準是同一測試群體上加入模態後的配對效能差與缺失代價。容許無改善。實作範圍、資料契約與稽核分別見 [矩陣](matrix.md)、[契約](contract.md) 與 [交接](../handoffs.md)。

## 待定決策與預設

依影響程度排序，正式研究前按順序確認。下列建議只供工程測試。

1. 哪些真實資料與用途已獲授權？建議保持本機合成資料，代價是原研究重現及外部驗證暫停。血漿轉尿液缺乏專屬方法證據，獨立保留 V2c。
2. 哪個族群、起點與結局是正式主要問題？建議先做 RA 同人基線至 M6 血清變化，基線預測反應為次要。30 天基線窗與 150–210 天追蹤窗是工程假設，寬窗較易保留個案但增加時間異質性。V2b 限橫斷面，V3 限健康族群。其他案無未來預測窗。
3. 哪個 OMIXIS 執行版、匯出表與樣本對照可供驗收？建議先用明確映射 TSV，保留可替換的檔案邊界，代價是缺少真實輸出時無法證實相容性。
4. 正式資源及分層要求為何？預設本機 CPU、Python 3.11、seed 42、單中心，不啟用雲端或深度模型。多中心須另做留一中心，現版拒絕多中心匯入。

## 路徑與執行順序

```text
合成產生器／CSV → CLI 或 Flask → 案例驗證與時間配對 → QC、個人紀錄
                                                ├─ V2a、V2c 描述統計
                                                └─ 特徵與標籤分離 → 受試者切分 → 折內擬合 → 測試集比較
兩路 → run_id → 報告、manifest、CSV → 獨立重算
OMIXIS 輸出 TSV → 樣本欄映射與轉置 → CSV → PineBioML 讀取 → 僅依訓練集刪除常數欄
```

1. Planner 凍結 v1.0 及手算樣本。A–D 先做 V1 垂直流程，驗證配對、分類與匯出。
2. 以同介面擴至 V2a–c、V3、ALL。逐模態驗證錯誤，再測融合。分開執行平台測試。
3. Auditor 以乾淨環境獨立復算及瀏覽器驗證，失敗由原負責人補回歸再測。每輪實際狀態以 handoffs.md、audit.md 為準。

|階段|指定|可驗證紀錄|
|---|---|---|
|1|GPT-6.3 Astra-High|/root/jev_planner 已執行規劃。指定 tier 未驗證。|
|2|GPT-6.3 Astra-medium|/root、/root/cases、/root/models 已並行。指定 tier 未驗證。|
|3|GPT-6.3 Astra-High|規劃時待派。實際 ID 與執行證據需登錄交接。|

## 來源與平台測試

Git 來源檢查位置為 `%TEMP%\icmol-jev-20261221`，可依下列 commit 重建。閱讀上游文件或測試 mock 均不得標記真實整合成功。

- [ICMOL](https://github.com/orgs/ICMOL/repositories) 的 [omixis](https://github.com/ICMOL/omixis/tree/ccc9908920112cfbe9bfdb36798607f37e2be440) README.md、docs/identification.md、examples/standard_list_example.txt 描述本機圖形工作流。單極性 mzML、同極性 MS-FINDER 方法與輸出路徑，經 MS-Picker、MS-Point、MS-Aligner 後以 m/z、RT（分鐘）配對 MS/MS，產生附註解的 feature TSV。此 commit 無執行原始碼。標準品表只有 m/z、Retention Time、Chemical Formula，無樣本強度。V2a 的 TMT 定量屬另一條路徑。
- [PineBioML](https://github.com/ICMOL/PineBioML/tree/237218ee9c6a036d0780073599f0f791c6230b4a) README.md、examples/example_PipeLine.ipynb、PineBioML/IO/__init__.py、PineBioML/preprocessing/__init__.py。IO.read_file 支援 CSV、TSV、TXT、Excel，回傳 DataFrame，多工作表回傳 dict。RemoveDummy.fit 記住唯一值數 ≤1 的欄，transform 回傳刪欄後的表。此處只驗讀取與前處理，主要模型由 scikit-learn 比較。
- OMIXIS 契約測試執行 `python -m pytest -q test_app.py -k omixis`。檢查樣本轉置、重複峰、負值。PineBioML 依 pine.lock 隔離後執行 `python bridge.py --sources <來源根目錄>`，官方標準品加合成強度須讀回一致，3×3 刪除訓練常數欄為 3×2。另加 `--run <V1執行目錄>` 驗證引擎特徵。查 evidence/bridge/result.json、input.csv、output.csv。
- 真實跨平台須先以官方 GUI 處理可授權的合成 mzML，保留版本、參數、原 TSV、樣本對照。以 `python bridge.py --sources <來源根目錄> --tsv <結果表> --mz <質荷比欄> --rt <時間欄> --samples S1 S2 S3` 核對逐格強度、欄位與 ID。樣本須先確認與假名 ID 一一對應。缺任一真實版證據即 BLOCKED。
- 本機 `~/.codex/skills/` 的 grill-with-docs/SKILL.md、grilling/SKILL.md、domain-modeling/SKILL.md 與 CONTEXT-FORMAT.md 用於逐題決策與詞彙。[claude-skills](https://github.com/ckt520728/claude-skills/tree/48d518d4db6fd81926a7c8d2a23cf4a8e470cea3) 下 Thariq_finding_unknown/README.md、blindspot-pass 與 decision-first-plan 的 SKILL.md 用於依風險排序。jev-engineering/agents/jev-planner.md、skills/jev-engineering/SKILL.md、references/18-two-phase-workflow.md 供分工參考。依本案明文需求加獨立稽核及 Markdown 規劃文件，未宣稱已啟用 Jev 路由。
- [OpenClaw-Medical-Skills](https://github.com/ckt520728/OpenClaw-Medical-Skills/tree/c33758404395ae21e7bdd0781d8e391f5fbe0563) 檢視 main 檔案清單與 skills/alphafold/SKILL.md 開頭。未找到同名 alphafold_1-20 路徑，僅參考分開呈現預測與可信度。


## v1.1 體液質譜與 AlphaFold DB

問題是哪些體液峰有獨立、可追溯的蛋白鑑定，且對應胜肽能否在相符的預測模型中唯一定位。沿用工作台的配對、QC、設定與匯出。V1 的 Olink NPX、V2a 的組織 TMT、V2b/c 的 miRNA 及 ALL 的七模態模型均維持原意。未將結構信心當成個人預測特徵。

1. A 以 bridge.aligned 核對 OMIXIS 格式峰表，按樣本與峰對照 CSV。指定版本的 [OMIXIS Identification](https://github.com/ICMOL/omixis/blob/ccc9908920112cfbe9bfdb36798607f37e2be440/docs/identification.md) 為 MS-FINDER 化合物註解。蛋白鑑定需另有蛋白質體搜尋與胜肽歸屬證據。
2. B 審核體液來源、定量、鑑定證據與結構匹配。依 AlphaFold 資料庫技能 fetch_structure.py 的落盤格式讀取本機單筆 metadata 與 mmCIF，使用 gemmi 0.7.3 驗證 Cα 和序列。參考 [AlphaFold DB 檔案說明](https://www.ebi.ac.uk/training/online/courses/navigating-alphafold-database/understanding-the-structure-prediction-page/downloading-files/)。本次不連正式服務、不進行預測。
3. D 以模型座標投影、依 pLDDT 分色，提供胜肽標記與可離線檢視的報告。C 路徑不變，重跑原案確認一致性。驗收門檻見 [矩陣](matrix.md)，本輪實際執行者與限制見 [交接](../handoffs.md)。
