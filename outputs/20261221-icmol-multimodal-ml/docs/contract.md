# 多模態資料契約 v1.1

此版本凍結本機合成流程。新增選填欄升次版，鍵、單位、語意或時間窗更動升主版並重驗。正式研究須另經資料授權與方案確認。

## 輸入與識別

每案一份 UTF-8 CSV，MS3D 可另加定量 TSV，首列為唯一欄名，寬表以每人每次訪視一列為原則。V2a 每列一個 plex 通道。數值使用有限十進位數，缺值留空，不以零代替。以 seed 42 產生的同案 CSV 作為實體欄位範本。共用欄位與案例欄位均須齊全。額外欄位拒收。modality 填案例代碼，僅支援單一 site。qc_flag 須為 PASS，基線 visit_id 為 B，追蹤為 M6。

|名稱|意義與約束|
|---|---|
|subject_id、visit_id、sample_id|假名化字串，分別識別個人、該人訪視、樣本。受控端保留個資對照。|
|modality|案例代碼。多模態同列以欄組標識。|
|acquired_at、available_at、index_time|採集、結果可用、預測起點。ISO 8601 含時區，比較統一換算 UTC。採集不得晚於可用。|
|unit、batch、site|量測單位、技術批次、中心。不同單位須有明確換算規則，無規則即隔離。|
|source_version|資料來源版本，須能追溯到輸入檔及列。|
|qc_flag、missing_reason|品質狀態與原因分開保存，區分缺訪、無尿、漏採、未檢出及品管排除。|

同人且同訪視鍵才合併，容許跨訪視配對為零。合成基線採集窗為 index time 前 30 天至當下，包含端點。輸入特徵須在 index time 前或當下已可取得。V1 M6 採集窗為起點後 150–210 天，僅用作縱向分析與反應判定。其他橫斷面案限同次評估，V2c 依採集時刻排序。不同個體不得相配，禁止按列位置合併。重複鍵或多個候選無法唯一消歧時隔離並記錄原因，禁止任選一列。V2a 同人不同組織可一對多，但同 plex、channel 映射衝突須報錯。輸入、保留、排除、未配對應能逐列核對。

## 案例欄組

|案|欄位與尺度|特徵與目標|
|---|---|---|
|V1|drug、das28_esr、ptx3、fgf19、il17a、il12b。血清蛋白用 NPX，移除未來欄位與反應衍生量。|structured、fluid → M6 responder，次要二元分析。|
|V2a|tissue、plex、channel、reference、scale、protein、phosphosite。線性正值或已為 log2。|蛋白與磷酸化位點分報，無模型。|
|V2b|specimen、scale、bun、cr、mir_num、mir_den、mir155、mir636、mir378a、mir19b、uc。限血漿與線性表現量，BUN、Cr 各自 mg/dL。|structured、fluid → 當次 UC。比值方向見矩陣。|
|V2c|specimen、method、dialysis_phase、urine_ml、lod、value。尿量 mL，正規化值與檢測極限須同單位。|僅同人、檢體、方法、透析相對時點與單位可比才計差，無模型。|
|V3|eeg、erp、mri 為特徵表，age 為實足年齡（年）。|eeg、erp、mri → age。禁生日、檔名與可推回年齡的欄位。|
|MS3D|體液峰與外部鑑定長表，見下方 v1.1 新增規則。|結構註解，無模型訓練。|
|ALL|ms、fluid、eeg、hrv、mri、text、structured、target。輔以 mz、rt、specimen、lod、channel、hz、atlas、roi。訊號與間期以 JSON 陣列置入 CSV。|七模態 → 人工二元標籤，無臨床終點。|

## 模組邊界

- Python 3.11，pandas、scikit-learn、Flask。案例名稱區分大小寫。CLI 的 all 表示全案，ALL 表示七模態案例。
- `cases.generate(case, seed) → DataFrame` 與 `cases.analyze(case, df) → dict`。summary 為摘要，records 為個案結果，qc 為異常列清單。對外 JSON 的缺值為 null。
- features 為模態名至 DataFrame 的對照，以 subject_id 唯一索引，text 僅一文字欄。target 為同索引的 Series。V2a、V2c、MS3D 無預測目標，傳 None。pandas 物件僅供內部建模。
- `modeling.evaluate(features, target, case, seed, 輸出目錄)` 以 ID 對齊，保留 split.csv 與每人預測。按 run_id 隔離報告、QC、manifest、模型與指標，二進位模型不得作為網頁下載。



## v1.1 新增 MS3D 體液質譜與結構註解

V1 至 ALL 保留原欄位。MS3D 另用 [鑑定 CSV](../validation/MS3D.csv) 與選填的 [定量 TSV](../validation/MS3D.tsv)。本案只做描述性對照，無訓練標籤。結構是蛋白層級的參考資料，不併入受試者特徵。

|層級|欄位、通過條件及處置|
|---|---|
|樣本|沿用共用欄位及基線 30 天窗。modality 填 MS3D，unit 填 intensity。specimen 限 serum、plasma、urine、CSF。同一 sample_id 可有多峰，須對應唯一受試者、訪視、檢體、批次、中心、採樣與索引時間及來源版本。|
|定量|每個 sample_id、mz、rt 恰有一列。mz > 0、rt ≥ 0（分鐘）、lod ≥ 0、線性 intensity > 0 且達 lod，須為有限數。無檢出、缺值或 qc_flag 非 PASS 時不標註。|
|OMIXIS 匯出|TSV 限 m/z、Retention Time、各 sample_id 強度欄。使用 bridge.aligned 檢查數值與重複峰，依樣本與原始峰座標精確取值。每個樣本與峰組合均須在 CSV 出現，未鑑定填 unknown。CSV 強度可空，兩邊皆有值必須相等。拒收不一致或缺列的整批檔案。|
|獨立鑑定|id_status 填 unique、group 或 unknown。unique 需 id_ref（附版本的搜尋結果與列號）、protein_q（蛋白層級 q 值，工程預設 0 至 0.01）、單一 UniProt accession（保留 isoform 後綴）與未修飾大寫單字母 peptide。由上游負責確認唯一性與 FDR。禁以 MS-FINDER 的化合物、MSI 等級、m/z 或 RT 代推蛋白。|
|結構檔|由伺服器或 CLI 參數 --afdb-dir 指定可信本機目錄，讀 AF-{accession}-F1-metadata.json 單筆物件與 AF-{accession}-F1-model_v{latestVersion}.cif。DEMO1–3 為工程保留代號，僅查 validation/afdb-demo。無連線、無 isoform 回退。|
|結構檢查|僅人類 taxId 9606、單體 F1、起點 1、序列長度 1–2700、單鏈 A。核對 accession、模型 ID、版本檔名及完整模型序列，每個序位須有一個 Cα、有限座標及 0–100 的 B_iso_or_equiv。胜肽必須唯一定位，採 1 起算、含端點。其餘片段、複合體、修飾形式與 PAE 未支援。|

records.csv 逐列保存原始列號、樣本、強度、鑑定、對應位置與狀態。mapped 為已定位，invalid、ambiguous、unidentified、no_model、invalid_model、peptide_mismatch 分別表示無效觀測、群組歧義、鑑定不足、模型缺席、模型不符及胜肽無法唯一定位。未定位列保留於紀錄與 qc.csv。valid_rows 計通過定量初檢的列數，mapped_rows 計可標註列數。

proteins.csv 每個成功 accession 一列。分子量以游離胺基酸平均質量總和減去每鍵 18.01528 Da 水分子後換算 kDa，未計修飾或切割。覆蓋率為已定位胜肽殘基聯集除以模型長度。residues.csv 每個 Cα 一列，保留位置、單字母代碼、座標（Å）、局部 pLDDT 和是否位於胜肽內。整體和胜肽平均 pLDDT 均按殘基等權計算。低於 50 的區段不宜解讀。局部信心不代表整體域間排列、檢體中的構形或鑑定可信度。詳見 [EMBL-EBI 信心說明](https://www.ebi.ac.uk/training/online/courses/alphafold/inputs-and-outputs/evaluating-alphafolds-predicted-structures-using-confidence-scores/plddt-understanding-local-confidence/)。

report.html 離線互動，manifest.json 記錄成功模型的來源類型、版本與 metadata、mmCIF 雜湊。TSV 如有提供，另存 omixis.tsv。重跑需保留原始快取與兩份輸入。


## v1.1 文獻結構對照（V1 與 MS3D 的唯讀附錄）

/reference/ra 顯示報告，/reference/ra/download 下載同一份 HTML。此入口不接受受試者或檢體輸入。ra_structures.py 以原始 ZIP 內 05-Chen 文章 SHA-256 固定來源，人工核對 Table 1、Fig. 3B 與結果段後，配對 PTX3／P26022、FGF19／O95750、IL17A／Q16552。選取 reviewed UniProtKB 人類條目時須同時符合主基因名、物種與 accession，禁止將別名搜尋結果 PITX3 認作 PTX3。精確比對全長序列後重用 ms3d.read_model，僅讀公開資料，禁止建立虛構峰、胜肽、q 值、個體 NPX 或構形改變。

evidence/ra-jak/ 下的 proteins.csv 保留 UniProt 序列質量、AFDB metadata 的 global_plddt、極高及極低比例、分析腳本提出的 PAE 起訖（1 起算、含端點）與來源雜湊。mean_plddt 為 Cα 欄位的重算值，與 AFDB 全域值分欄。residues.csv 為逐殘基 Cα 座標及 B-factor 所載 pLDDT。每個模型的 PAE 方陣須符合序列長度。畫面中的橘框為技能腳本的啟發式推估，未經實驗定域。manifest.json 登錄來源章節、快取與報告指紋。
