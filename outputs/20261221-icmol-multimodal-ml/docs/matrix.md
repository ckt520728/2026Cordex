# 來源、測試與驗收矩陣

本表固定預期，實測欄指向可重跑的輸出，由 [獨立稽核](../audit.md) 記錄最終觀察值、版本與判定。缺證據一律 BLOCKED。離散值、ID、排除及切分須完全相符，未四捨五入數值預設絕對容差 1e−8。分案判定，工程、原研究重現及外部驗證分列。

Reference/ 下同前綴「AI_AI-driven data analysis & 從 AlphaGo 到蛋白質摺疊的探索」的 backup-2026-12-21_00-24.zip 有 29 項，選讀 03、05、17 號 Markdown。studio-2026-12-21_00-25.zip 有 10 項含目錄，僅核對清單。兩份清單均未見原研究逐人資料。

## 來源定義

- [05 Chen](https://doi.org/10.1186/s13075-026-03880-0) Methods、Fig. 3 及文中 Supplementary Figure S2 引述，未單獨核對附圖。42 位 RA 患者，tofacitinib、baricitinib 或 upadacitinib，基線及 M6 血清 Olink Explore 384，NPX 已為 log2。DAS28-ESR 改善量 d 為基線減 M6。good 需 d > 1.2 且 M6 ≤ 3.2。moderate 為 0.6 < d ≤ 1.2 且 M6 ≤ 5.1，或 d > 1.2 且 M6 > 3.2。其餘 poor。前兩者合併為 responder。原文 limma 與 BH 校正，工程測試另檢查同人差值與組間差。
- [03 Chang](https://doi.org/10.1038/s41467-026-70118-7) Methods、Data availability 及 [PDC 目錄](https://proteomic.datacommons.cancer.gov/pdc/explore-quantitation-data)。PDC000127 蛋白、PDC000128 磷酸化蛋白。23 個 TMT 10-plex，110 份腫瘤、84 份配對鄰近正常組織、8 份 QC 與 5 份 NCI 混合樣本。僅模擬 FragPipe、TMT-Integrator 後定量表，未驗原始譜圖處理。
- [17 Wu](https://doi.org/10.1080/0886022X.2026.2680361) Methods、Table 4、Fig. 6。156 位血液透析患者，當次 UC 狀態。血漿 qRT-PCR 由 2^−ΔCt 換算表現量，再將比值取 log10。以 A=miR-210-3p、B=miR-150-5p、C=miR-155-5p、D=miR-636、E=miR-378a-3p、F=miR-19b-1-5p 對應契約六欄 mir_num 至 mir19b。依序 A/B、C/B、D/B、E/A、C/A、F/B、D/A、A/F。未檢出規則未確認，禁止猜測。工程比值 4 為取 log10 前。
- [Tormanova](https://doi.org/10.3389/fragi.2026.1878469) 的 Reference/Tormanova_2026_Brain age estimation-7-1878469.pdf 第 19–22 頁，第 5 節、圖 2、研究問題 2–3。健康族群腦齡估計屬概念架構。遺傳、認知皆未提供，認知作外部效標時禁止作輸入。另無尿液專屬縱向文獻與資料，V2c 研究驗證 BLOCKED。

## 案例工程測試

各列依賴契約 v1.0、B 的合成產生器及 A 的正式匯入流程。執行 `python -m pytest -q test_cases.py` 及 `python app.py run all`。以下數字全為人工案例。實測位置相對於 runs/ 同案執行目錄，輸出檔須搭配 audit.md，不以檔案存在判 PASS。

|來源與負責人|輸入欄位 → 分析與輸出|測試與預期|實測位置|
|---|---|---|---|
|05 V1 B、C|ptx3、fgf19、il17a 同人 M6 減基線，il12b 基線另報。分開列組內、組間差、CI、校正、探索藥物分層。|打亂 A 8→5、B 4→6、C 缺追蹤，得 −3、+2、空，配對 2。隔離重複、錯單位，拒未來特徵。|records.csv、qc.csv、report.html|
|03 V2a B|同人 tissue、plex、channel、reference 對應 protein、phosphosite，分層報覆蓋、缺失、批次與差值。|200/100 取 log2 得 1，倒置 −1，log2 尺度 8−7=1。零分母空、跨人不配、重複通道報錯。|records.csv、qc.csv|
|17 V2b B、C|specimen、scale、六項 miRNA、bun、cr → 比值、生化、融合辨識 UC。|8/2=4，拒 Ct 直接相除與尿液。核對八個方向及校準。|records.csv、metrics.csv|
|使用者 V2c B|尿液 method、dialysis_phase、urine_ml、lod、unit、時間 → 個人趨勢。|2→4 得 +2，無尿顯示無法採樣，未檢出與漏採另列，不補零。血漿不得連線。|records.csv、qc.csv|
|綜述 V3 B、C|eeg、erp、mri → age，散點、殘差、BAG、年齡層偏差。|實足 40、60，預測 43、58，BAG +3、−2，MAE 2.5，RMSE √6.5。拒生日與跨折重複。|predictions.csv、metrics.csv|

缺原始資料時各案原研究重現為 BLOCKED，V3 為 N/A（無既定模型）。外部驗證全部 BLOCKED。模型分折使用較大合成世代，手算小例只驗運算。

## 共用工程驗收

|負責人與依賴|輸入 → 產物|重跑與通過條件|
|---|---|---|
|A、B 契約|ALL 七模態同一批受試者 → 特徵、QC、覆蓋率|test_cases.py 逐項置空、錯值。MS 峰表核對 m/z、RT、強度、批次。體液表核檢體、LOD、單位。分段 EEG 核通道、Hz、偽跡與功率。RR 間期核 ms、異常及長度後算 RMSSD。ROI 核 atlas 及區域。去識別文字核時間、重複與洩漏。結構化 CSV 核範圍與鍵。無直接 EDF、NIfTI 或原始譜圖解碼。|
|C 依賴 B|特徵與目標 → 分折、單模態、early、late、stacking、移除模態、解釋|test_modeling.py。受試者不交叉，補值、TF-IDF、縮放、選擇及調參限訓練折，stacking 僅用折外預測。比較線性正則化與 gradient boosting，不用測試集選模。缺模態分報覆蓋與可用單模態。|
|C 依賴切分|保留測試集預測 → 同人配對差及 bootstrap 95% CI|二元以 AUPRC 為主，另報陽性率、AUROC、Brier、校準。V3 基準為訓練年齡中位數，報 MAE、RMSE、R²、融合減單模態 ΔMAE。保留未校正結果，校正僅訓練估計。貢獻無因果含義。|
|D 依賴 A–C|CSV 或案例 → 四畫面與匯出|test_app.py 加瀏覽器實走匯入映射、配對 QC、實驗、結果。核對空白、載入、錯誤修正、模擬標示、圖表與下載 CSV、HTML、manifest 數值。|
|A 依賴外部來源|官方版本 → 各自及串接證據|依 plan.md 分跑 OMIXIS、PineBioML 及跨平台。mock 只驗契約。|
|獨立 auditor 依賴所有產物|乾淨環境、README → audit.md|重跑相同 seed，按 ID 重算預測指標與流向，檢查敏感資訊、版本及證據。失敗退回原負責人。|


## MS3D 增補驗收 v1.1

依賴 [契約](contract.md) 與 validation/MS3D.csv、MS3D.tsv、afdb-demo。工程實測證據位於 evidence/ms3d。全部為合成示範，無原研究重現目標，外部驗證 BLOCKED。

|責任及來源|輸入與處理|測試與預期|實測與證據|
|---|---|---|---|
|A、B／OMIXIS 格式|2 樣本 × 3 峰依 sample_id、mz、rt 配對，外部鑑定逐列核對|打亂樣本仍得 123、456。重複峰、負強度、缺欄、對照衝突須攔截。|PASS，test_ms3d.py、final-checks.txt。真實 OMIXIS 執行 BLOCKED。|
|B／合成鑑定與 mmCIF|唯一候選、q、來源、序列與位置|6 筆中 3 筆定位至 2 個模型。多候選、未鑑定、無模型各 1。錯誤版本、isoform、物種、座標或序列不得顯示。|PASS，validation/expected.json、final-checks.txt、records.csv、qc.csv。真實 AlphaFold DB 配對 BLOCKED。|
|B、D／局部信心|B_iso_or_equiv、殘基座標與胜肽對照|DEMO1 有 80 殘基，平均 79，8 個低於 50。胜肽 5–12 平均 86.25，兩個樣本聯集覆蓋 10%。位置與筆數完全相符，平均容差 1e−8。|PASS，proteins.csv、residues.csv、validation/check.py MS3D。|
|D／瀏覽器|載入 CSV 與 TSV、四步流程、匯出|檢視兩蛋白與 140 個殘基，旋轉、標記、切換、下載、離線與窄版操作。|PASS，browser/checks.json、browser/offline.png、browser/mobile.png。|
|C／既有模型|兩輪 app.py run all 比對受試者、切分與預測|MS3D 無模型。原案依匯出重算，容差 1e−8。|見 run1.txt、run2.txt 與 recheck.json。|
|獨立 auditor／平台|版本化真實輸出與獨立隔離環境|須取得同一授權合成實驗的 OMIXIS 真實輸出與外部蛋白鑑定對照、可驗證的 AFDB 參考快取，另由未參與實作者重驗。|BLOCKED，既有 audit.md 僅涵蓋增補前版本。|


## RA 文獻結構對照的真實資料庫驗收

|責任與來源|預期與判定條件|實測與證據|
|---|---|---|
|A、B／Reference 05 Chen Table 1、Fig. 3B、UniProtKB|核對血清 Olink 基線與第 6 個月及反應組方向。人類主基因與全長序列完全相符，錯序列須拒絕。|PASS。PTX3 下降、FGF19 與 IL-17A 上升。3 個 accession 及 752 殘基全數相符，見 evidence/ra-jak/uniprot.tsv、proteins.csv、residues.csv。|
|A、B／AlphaFold DB v6|真實下載 3 組 metadata、mmCIF、PAE。核對形狀、單鏈座標、pLDDT、模型 ID。全域與座標平均分數差 < 0.05 為這批固定檔案的核對條件。|PASS。P26022 381 aa、O95750 216 aa、Q16552 155 aa。見 afdb/、manifest.json、各蛋白 -plddt.txt 與 -pae.txt。|
|D／本機與離線|三蛋白、旋轉、放大區段、熱圖、窄版、下載逐位元組相符。|PASS。evidence/ra-jak/browser_ra.py、browser_ra.json、PTX3.png、PTX3-domain.png、mobile.png。|
|獨立驗收|本項不含原始患者、治療前後結構實驗或真實 MS。|本案 OMIXIS 不適用。真實 OMIXIS 跨平台、原始個案重現及本輪獨立稽核仍為 BLOCKED。|
