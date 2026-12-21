# 參考資料與署名

臨床研究的群體變化方向取自 [Chen 等，Arthritis Research & Therapy（2026）](https://doi.org/10.1186/s13075-026-03880-0) 的 Table 1、Fig. 3B 與結果段。研究採用 Olink Explore 384。儲存庫不包含論文全文、原始壓縮檔、個人檢驗值或個人身分對照。

## 公開蛋白質與結構

- [UniProt Consortium](https://www.uniprot.org/help/license) 提供 UniProtKB 資料，依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名使用。原始查詢輸出為 [uniprot.tsv](evidence/ra-jak/uniprot.tsv)，分析只取人類主基因名及 accession 皆相符的條目。另命中的 PITX3 未用於 PTX3。
- [Google DeepMind 與 EMBL-EBI 的 AlphaFold DB](https://alphafold.ebi.ac.uk/download) 提供本案例的 v6 單體模型、metadata 與 PAE，以 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。保留原始 mmCIF 署名與聲明。報告將座標簡化為 Cα 軌跡，按 pLDDT 著色，並呈現 PAE 熱圖與腳本推估的區段。未計算個人化結構。
- 可參考 [Jumper 等，Nature（2021）](https://doi.org/10.1038/s41586-021-03819-2)、[Varadi 等，Nucleic Acids Research（2024）](https://doi.org/10.1093/nar/gkad1011) 與 Fleming 等（2025）《AlphaFold Protein Structure Database and 3D-Beacons: New Data and Capabilities》，收錄在 [PDBe 出版清單](https://www.ebi.ac.uk/about/teams/pdbe/publications/)。

|標記|UniProtKB|AlphaFold DB|
|---|---|---|
|PTX3|[P26022](https://www.uniprot.org/uniprotkb/P26022/entry)|[AF-P26022-F1](https://alphafold.ebi.ac.uk/entry/P26022)|
|FGF19|[O95750](https://www.uniprot.org/uniprotkb/O95750/entry)|[AF-O95750-F1](https://alphafold.ebi.ac.uk/entry/O95750)|
|IL-17A|[Q16552](https://www.uniprot.org/uniprotkb/Q16552/entry)|[AF-Q16552-F1](https://alphafold.ebi.ac.uk/entry/Q16552)|

快取與輸出的 SHA-256 見 [manifest.json](evidence/ra-jak/manifest.json)。此處的資料授權僅適用於相應資料。validation/ 的受試者、峰值及 DEMO 座標均為人工建立，與上述公開資料分開。
