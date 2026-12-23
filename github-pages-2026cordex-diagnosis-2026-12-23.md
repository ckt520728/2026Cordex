# 2026Cordex GitHub Pages 診斷（2026-12-23）

## 結論
站台不是 12/21 才壞的。最後一次成功部署是 #41（2026-08-03），自 #42（2026-08-07）起連續 20 次 build 全部失敗、deploy 被跳過；線上站（https://ckt520728.github.io/2026Cordex/）停留在 2026-05-17 的舊版索引。12/21 兩次 push（2a67172、cde65da）本身沒有問題，是每次都重跑同一份壞檔案。

> 本文的 Liquid 範例刻意在起始括號後插入空格，以避免被 Jekyll 解析；閱讀語法時請移除該空格。

## 最可能根因
首次失敗 #42 的 commit 580d2e9 只改了 `daily-2026-08-07.md`，其中第 35、119 行有未跳脫的 Liquid 樣式範例文字（`{ {主題}}` 與未閉合的 `{ {...}`）。repo 根目錄沒有 `_config.yml` 也沒有 `.nojekyll`，Jekyll 會解析每個 .md，Liquid 遇到未閉合的 `{ {...}` 就拋 syntax error，整個 build 中止。諷刺的是，該檔第 35–36、119 行記錄的正是先前在 claude-skills repo 發生過的同型事故。

保留：完整 build log 需登入 GitHub 才能看，公開 annotation 被截斷、未包含最後錯誤行，所以「Liquid syntax error 指向該檔」是證據鏈很完整的推斷，不是逐字錯誤訊息。

## 修法（建議 1+2 併用）
1. 改 `daily-2026-08-07.md`：把 `{ {主題}}`、`{ {...}` 等範例插入空格、改全形括號，或用 `{ % raw %}...{ % endraw %}` 包住；並全 repo 搜尋其他 .md 是否還有未跳脫的 `{ {` / `{ %` 範例（這一步我還沒做，需在本地或登入後搜尋）。
2. 新增 `_config.yml`，用 `exclude` 排除不需上站的檔案（如 `daily-*.md` 及專案文件目錄），避免日記被 Jekyll 解析、也縮短 build。
3. 不建議加 `.nojekyll`：`index.md` 需要 Jekyll 渲染，關掉會使現有站點失效。

修好後 push 任一 commit 即自動重新部署，不需改 Pages 設定。

## 來源
- Actions 歷程：https://github.com/ckt520728/2026Cordex/actions/workflows/pages/pages-build-deployment
- 問題檔案：https://github.com/ckt520728/2026Cordex/blob/master/daily-2026-08-07.md
- 2026-12-23 上午唯讀查核，未登入、未變更任何設定。

## 2026-12-23 後續查核
- #62 一度成功；#63、#64 再次失敗。#64 的完整 build log 確認 `_config.yml` 已排除每日筆記，新的阻斷點卻是本診斷檔自身的第 7 行：未閉合的 Liquid 變數示例。
- 新增診斷報告的 exclude pattern，並把本文的示例改為安全的間隔寫法。全 repo 搜尋後，未被既有 exclude 規則排除的 Markdown／HTML／skill／Liquid 原始碼沒有剩餘的 Liquid 起始符號。`index.md`、`docs/` 和 `outputs/` 都維持原設定；已被排除的 skill 模板不予改寫。
- 來源：[Actions #64](https://github.com/ckt520728/2026Cordex/actions/runs/51226965760)。最終部署狀態以新的 Actions run 為準。
