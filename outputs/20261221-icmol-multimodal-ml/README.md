# ICMOL 2026｜多模態研究工作台

這是單機研究原型。下載或 clone 儲存庫後，在 `outputs/20261221-icmol-multimodal-ml` 開啟 PowerShell。分析用受試者資料全部為模擬資料，嚴禁放入病歷或可識別的樣本。請將網頁報告下載後以瀏覽器開啟。

**直接看成果**　[RA 互動報告](evidence/ra-jak/RA-JAK-AlphaFold.html)　·　[蛋白質表](evidence/ra-jak/proteins.csv)　·　[殘基表](evidence/ra-jak/residues.csv)　·　[來源及授權](SOURCES.md)

![PTX3、FGF19、IL-17A 的研究對照與 PTX3 單鏈預測](evidence/ra-jak/PTX3.png)

公開版本不含原始 Reference ZIP、PDF、個別執行目錄和模型權重。沒有 ZIP 時，重建程式使用已核對的第 05 篇文獻來源索引，並在 manifest.json 標示 article_verified_locally 為 false。若本機具備原始 ZIP，程式會驗證原文章節 SHA-256，來源不符即停止。

新增 [MS3D 離線 3D 示範](evidence/ms3d/browser/MS3D.html) 與 [MS3D 互動工作台](http://127.0.0.1:8765/?case=MS3D)。詳細步驟見本頁末段。

## 快速啟動

已備妥 uv 時，以下會建立專用 Python 3.11 環境。若已建好，略過建立環境的指令，先同步版本再啟動。也可直接執行 .\start.ps1。

```powershell
$base = Join-Path $env:TEMP 'icmol-jev-20261221'
$py = "$base\env\Scripts\python.exe"
uv venv --python 3.11 "$base\env"
uv pip sync --python $py requirements.lock
& $py app.py serve
```

開啟 [本機工作台](http://127.0.0.1:8765)，選 V1 → 載入範例 → 配對與 QC → 實驗設定 → 執行 → 下載。Ctrl+C 關閉。每案的範例 CSV 是固定格式範本。若上傳自行產生的模擬 CSV，請保留單位、時間、訪視鍵與欄位語意。僅限本機，無多人權限控管。瀏覽器請用 localhost 或 127.0.0.1。

## 可重跑的檢查

```powershell
& $py -m pytest -q -k v1
& $py app.py run V1
& $py -m pytest -q
& $py app.py run all
& $py app.py run V1 --csv validation/V1.csv
& $py browser_check.py
```

all 小寫是七條流程，ALL 大寫是單次七模態融合。單案可換為 V1、V2a、V2b、V2c、V3、ALL、MS3D。瀏覽器測試使用本機 Chrome 與臨時 localhost 連接埠。每次成功運算於 runs/ 建立新目錄。查看 report.html、results.json、manifest.json、qc.csv 與 records.csv。模型案例另有 split.csv、oof.csv、predictions.csv、metrics.csv、comparisons.csv、coverage.csv、contributions.csv 與 models.joblib。只載入自己可信的模型檔。比較值為融合減參考，AUPRC 採 average precision，MAE 越低越好。完整案例用於配對比較，部分缺失者的可用模型均值另列 fallback.csv，不混入主要評估。模型貢獻為線性預測量分解，不能用以推論因果。

## 平台介接

公開儲存庫以獨立目錄保存，首次重建時使用以下指令。已有指定版本就略過 clone。PineBioML 採用原始碼的 IO 及前處理子集，依獨立 pine.lock 安裝，未使用其完整調參套件。

```powershell
git clone --filter=blob:none --sparse https://github.com/ICMOL/PineBioML.git "$base\PineBioML"
git -C "$base\PineBioML" checkout 237218ee9c6a036d0780073599f0f791c6230b4a
git -C "$base\PineBioML" sparse-checkout set PineBioML
git clone https://github.com/ICMOL/omixis.git "$base\omixis"
git -C "$base\omixis" checkout ccc9908920112cfbe9bfdb36798607f37e2be440
uv venv --python 3.11 "$base\pine"
$pine = "$base\pine\Scripts\python.exe"
uv pip sync --python $pine pine.lock
& $pine bridge.py --sources $base
$run = Get-ChildItem runs -Directory -Filter 'V1-*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
& $pine bridge.py --sources $base --run $run.FullName --out evidence/pine-v1
```

第一個 bridge 指令將官方標準品表加上人工強度，核對轉置、PineBioML.IO.read_file 和 RemoveDummy。第二個用 V1 真實程式產出的合成特徵與訓練 ID。兩者都將轉換結果與獨立 pandas 運算比對。測試結果存於所選輸出目錄，重跑可改 --out 保留前一批。

OMIXIS 2.2.0 需單一極性 mzML 和桌面程式。若另有無個資的合成匯出，可用 `& $pine bridge.py --sources $base --tsv example.tsv --mz 'm/z' --rt 'Retention Time' --samples S1 S2 S3 --out evidence/tsv`，依實際欄名調整。僅支援唯一 m/z 與 RT、有限非負強度、一樣本一假名化 ID。此模式保留最後一樣本做轉換測試。沒有正式執行紀錄時僅計檔案契約。V2a 是 TMT 定量表，與代謝體 OMIXIS 輸出分開。

## 範圍

見 [計畫](docs/plan.md)、[契約](docs/contract.md)、[來源與預期](docs/matrix.md)、[交接](handoffs.md) 及 [稽核](audit.md)。單中心、固定 seed 42。V1 配對採 t 型信賴區間與 Holm 校正，與原研究 limma 分開。V2c 只驗證尿液趨勢工程。V3 是概念示範。原始譜圖、完整影像、未分段長訊號、自由病歷文字、多中心及臨床效能未驗證。


## MS3D｜體液質譜與 AlphaFold DB

想先看 3D 互動示範，可直接以 Chrome 開啟 [離線報告](evidence/ms3d/browser/MS3D.html)。下載後無需伺服器。兩個 DEMO 模型的序列、座標、分數和樣本都由人工產生，未執行 AlphaFold 預測。

1. 在專案目錄啟動 `.\start.ps1`，開啟 [MS3D 工作台](http://127.0.0.1:8765/?case=MS3D)。選「載入範例」，或匯入 [鑑定 CSV](validation/MS3D.csv) 後再選 [定量 TSV](validation/MS3D.tsv)。若只提供 CSV，請填入強度。
2. 檢查配對與品質。未定位的峰仍可追查原因。OMIXIS 為非標靶代謝體工作流，化合物或 MSI 等級不能作蛋白鑑定。CSV 需提供獨立的蛋白質體搜尋結果、單一 accession、胜肽與蛋白 q 值。配對使用 sample_id、m/z 與 RT（分鐘）。
3. 確認設定並執行。切換蛋白、拖曳或用方向鍵旋轉、縮放、查看殘基與標示胜肽。下載 report.html、proteins.csv、residues.csv、records.csv、qc.csv、results.json 及 manifest.json。pLDDT 反映局部預測信心，無法確認檢體內實際結構。結構屬蛋白的參考資訊，未加入受試者層級的預測模型。

以下命令沿用快速啟動的 `$py`。既有環境請先同步新增的 gemmi。

```powershell
uv pip sync --python $py requirements.lock
& $py app.py run MS3D
& $py app.py run MS3D --csv validation/MS3D.csv --omixis validation/MS3D.tsv
& $py -m pytest -q test_ms3d.py
& $py validation/check.py MS3D
```

以 `& $py app.py serve --afdb-dir 目錄` 或 `& $py app.py run MS3D --csv 鑑定.csv --afdb-dir 目錄` 指定本機快取。只接受符合[契約](docs/contract.md)的成對檔案。metadata 檔為 AlphaFold DB 單一模型的 JSON 物件，配對相同版本的 mmCIF。工作台不會自動查詢網路。DEMO 保留代號只讀 validation/afdb-demo，執行 `& $py validation/make_ms3d.py` 可重建。請維持本機合成測試，使用資料庫資源前查閱 [AlphaFold DB 使用條款](https://alphafold.ebi.ac.uk/)。真實平台驗收狀態見[交接紀錄](handoffs.md)。


## RA 文獻與 AlphaFold 結構實測

在 [本機工作台 V1](http://127.0.0.1:8765/?case=V1) 或 MS3D 按「RA 文獻 · 3D 蛋白結構」。也可直接開啟 [可離線互動的報告](evidence/ra-jak/RA-JAK-AlphaFold.html)。這是獨立的文獻對照，和合成病人表分開。三個按鈕分別連到 PTX3、FGF19、IL-17A 的公開單鏈結構。勾選「只看 PAE 推估區段」切換檢視。所有座標與誤差圖都已內嵌。

[Chen 等（2026）](https://doi.org/10.1186/s13075-026-03880-0) 採用 Olink Explore 384，沒有可供 OMIXIS 執行的質譜檔案。圖 3B 描述反應組方向，沒有逐人配對值。三種藥物皆為小分子 JAK 抑制劑。報告使用已核對的公開 UniProtKB 與 AlphaFold DB v6 資源，無個資、無模型訓練、無線上查詢。原 MS3D 的蛋白質譜鑑定門檻維持不變。

使用 README 的 Python 3.11 環境，可從公開參考快取重建，產物位於 evidence/ra-jak。瀏覽器檢查需先在另一個視窗啟動伺服器。

```powershell
& $py ra_structures.py
& $py -m pytest -q test_ra_structures.py
& $py evidence/ra-jak/browser_ra.py
```
