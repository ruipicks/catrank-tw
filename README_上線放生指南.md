# 🐾 CatRank 台灣貓罐頭營養乾物比與每百大卡比價庫（全自動分潤版）

## 一、 專案資訊摘要
- **已綁定蝦皮分潤 ID**：`16377280041`（完整代碼 `an_16377280041`，採用官方 `s.shopee.tw/an_redir` 標準轉址埋點，並自動區分 `cr-box-*` 與 `cr-mall-*` 來源標籤）
- **生成 SEO 靜態頁面數**：共 **131 頁**
  - 首頁即時篩選與排序總表（`dist/index.html`）
  - 5 大搜尋專題排行榜（`dist/rank/*`：每百大卡最便宜、磷＜200、磷＜250、無膠低碳水、單一肉源）
  - 12 大熱門品牌專頁（`dist/brand/*`）
  - 32 款單品深度換算與月花費試算頁（`dist/can/*`，含 Google `Product` JSON-LD 結構化資料）
  - 66 組雙品牌正面 PK 對決頁（`dist/vs/*`）
  - 線上互動乾物比＆磷含量計算機（`dist/calculator/`）
  - 資料來源、公式與分潤獨立性揭露頁（`dist/about/`）
  - 附贈現有 Threads 帳號可直接發的推坑文案包（`dist/threads_ready_posts.md`）

## 二、 如何達成「上線後 100% 真人免動手、每 10 天雲端自動更新」？

我們已經寫好雲端排程檔 [.github/workflows/update_every_10_days.yml](./.github/workflows/update_every_10_days.yml)，只要把這個資料夾上傳到免費的 GitHub 並綁定免費的 Cloudflare Pages：

1. **上傳至 GitHub（免費）**：建立一個 GitHub 儲存庫（Repository），將本資料夾推上去（記得在儲存庫 `Settings -> Actions -> General -> Workflow permissions` 勾選 `Read and write permissions`，讓機器人每 10 天查完價能自動存檔）。
2. **連接 Cloudflare Pages（0 元主機＋免費網址）**：
   - 登入 Cloudflare 點選 `Workers & Pages -> Create -> Pages -> Connect to Git`，選擇剛剛的 GitHub 儲存庫。
   - **Build command（建置指令）** 填：`python scripts/build_site.py`
   - **Build output directory（輸出目錄）** 填：`dist`
   - 按下部署，30 秒後就會拿到你的免費公開網址（例如 `https://catrank-tw.pages.dev`）！記得把 `config.json` 裡的 `base_url` 改成你拿到的實際網址即可。
3. **提交 Google Search Console（5 分鐘，只做一次）**：
   - 前往 Google Search Console 驗證網址，在「Sitemaps（網站地圖）」輸入 `sitemap.xml` 按提交。
   - 之後 GitHub 雲端機器人會在**每月 2 號、12 號、22 號凌晨 03:15（每 10 天一次）**自動上網巡檢最新箱購價格、自動重算排行、自動觸發 Cloudflare 更新全站，**你真人完全不需要再開電腦維護！**
