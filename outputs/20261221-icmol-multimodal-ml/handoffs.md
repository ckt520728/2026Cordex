# ICMOL 2026 公開版交接

2026-12-21 更新。工作台使用 Python 3.11 與契約 v1.1。程式、鎖定檔、合成資料、公開蛋白參考、離線報告與本版驗收摘要一併保存。請在本目錄執行 [README](README.md) 中的指令。

- A 與 B 負責 CSV、峰對照、體液 QC 和結構註解，入口為 app.py、cases.py、bridge.py、ms3d.py、ra_structures.py。C 的建模評估由 modeling.py 處理。D 的介面及離線呈現由 index.html、structure.js、ra_report.html 提供。
- 本次增補、公開版整理與驗證由 Codex 總控執行，實際模型 tier 未另驗證。本輪結果為實作者自查。先前獨立稽核涵蓋六案基線，不涵蓋本版。
- [臨床文獻結構報告](evidence/ra-jak/RA-JAK-AlphaFold.html) 以 3 個人類蛋白、752 個殘基對照群體觀察，無逐人資料。[MS3D 合成示範](evidence/ms3d/browser/MS3D.html) 用來檢驗外部鑑定表與峰表的配對規則。
- 執行器及原始資料分開管理。原始 Reference、私有環境設定、歷史 runs 和二進位模型均留在本機。證據檔內的執行代號用於追溯舊結果，重跑會產生新代號。
- [驗收摘要](audit.md) 及 [資料來源](SOURCES.md) 包含本次檢查範圍。後續應先取得正式 OMIXIS 處理合成 mzML 的實跑證據，再檢查與獨立蛋白質體搜尋結果的對應。臨床效能與外部世代驗證尚未完成。
