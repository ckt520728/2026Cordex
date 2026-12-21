# 公開版驗收摘要

2026-12-21 於獨立的 Git 工作副本，使用鎖定的 Python 3.11 環境重跑。下列為實作者自查。舊版六案的獨立稽核不適用於這輪增補。

|範圍|結果|證據|
|---|---|---|
|全套測例|PASS。V1 子集 4 項，全套 64 項。沒有 Reference ZIP 仍可重建，存在且不符的 ZIP 被拒絕。|[測試及 CLI](evidence/release/checks.txt)|
|CLI 與手算預期|PASS。V1、V2a、V2b、V2c、V3、ALL、MS3D 各自執行並核對固定答案。|[預期值](validation/expected.json)|
|瀏覽器|PASS。七案完成匯入、匯出與報告確認，另測 RA 離線切換、旋轉、區段、PAE 與窄版。|[工作台](evidence/release/browser.json) · [RA](evidence/ra-jak/browser_ra.json)|
|AlphaFold DB|PASS。三組公開 v6 單鏈模型均核對人類 UniProtKB 序列，381 ＋ 216 ＋ 155 共 752 個殘基。|[結構表](evidence/ra-jak/proteins.csv) · [指紋](evidence/ra-jak/manifest.json)|
|PineBioML|PASS。1.3.0.8 的 IO.read_file、RemoveDummy 子集。標準品加合成強度 3×3 轉 3×2。|[隔離環境](evidence/ra-jak/bridge/result.json) · [V1](evidence/ms3d/pine-v1/result.json)|
|OMIXIS、跨平台|BLOCKED。只驗峰表契約，缺少附版本與執行紀錄的 mzML → 定量 TSV。|[下一步](handoffs.md)|
|外部驗證及本輪獨立稽核|BLOCKED。未提供原研究逐人資料，未由新的獨立稽核員重驗。|[驗收矩陣](docs/matrix.md)|

舊版的 checks.txt、final-checks.txt 和 recheck.json 留作階段性紀錄。最新公開版以 evidence/release/ 為準。模擬分數不可當作臨床效能。
