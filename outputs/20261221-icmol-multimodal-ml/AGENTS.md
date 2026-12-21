# ICMOL 2026 專案指引

保留使用者原則。以臨床內科、腎臟病、糖尿病與認知神經科學研究情境解讀需求。對話、文件、commit 用繁體中文，保留英文技術名詞。先給結論、列步驟及可驗證目標，明列假設，先查證再逐題釐清。優先最少程式碼，只改任務相關檔案。

## 邊界與責任

- 原始 Reference 與既有修改須完整保留。僅本機合成資料，禁連正式環境、發布、上傳個資或在報告中聲稱臨床效能。原始身分對照留在受控端。
- Planner 維護規劃與驗收矩陣。A 管共用契約、CLI、匯入和平台，B 管案例、模態與 QC，C 管切分、建模與評估，D 管 UI 與下載。總控整合衝突，登錄角色、實際模型可驗證性及交接於 handoffs.md。未參與實作的 auditor 才能簽獨立稽核。
- 新增驗證與修錯先寫測試並記錄失敗，再實作、重測。重構前後均跑回歸。第一輪先跑 V1，第二輪完整覆蓋 V1、V2a、V2b、V2c、V3、ALL 與平台。變更契約同步更新 docs/contract.md 和測例。

## 驗收

Python 3.11 環境依 README 鎖定。依序執行 `python -m pytest -q -k v1`、`python app.py run V1`、`python -m pytest -q`、`python app.py run all`。由 `python app.py serve` 實走瀏覽器下載。隔離環境用 `python bridge.py --sources <來源根目錄>`。詳細條件見 [矩陣](docs/matrix.md)。

必須能以相同 seed 重跑、逐人追查排除與預測、由輸出獨立重算指標。模擬成績不設效能門檻。未實測標 BLOCKED，測試不符標 FAIL。mock 只驗契約，任一平台缺真實整合證據則整體升級 BLOCKED。
