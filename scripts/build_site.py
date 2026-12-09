# -*- coding: utf-8 -*-
"""
CatRank 台灣貓罐頭營養乾物比與每百大卡比價網 - 多頁式靜態網站自動生成器
100% 純客觀數學換算、零療效字眼合規設計、自動嵌入蝦皮分潤 an_redir 追蹤碼
"""
import html
import itertools
import json
import os
import shutil
import urllib.parse
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config.json"
DATA_PATH = ROOT_DIR / "data" / "cat_cans.json"
STATIC_DIR = ROOT_DIR / "static"
DIST_DIR = ROOT_DIR / "dist"


def build_shopee_affiliate_url(origin_url: str, affiliate_id: str, sub_id: str) -> str:
    """組合台灣蝦皮分潤官方 an_redir 標準追蹤連結"""
    encoded_origin = urllib.parse.quote(origin_url, safe="")
    clean_sub = "".join(c if c.isalnum() or c == "-" else "-" for c in sub_id)[:48]
    return (
        f"https://s.shopee.tw/an_redir?origin_link={encoded_origin}"
        f"&affiliate_id={affiliate_id}&sub_id={clean_sub}"
    )


def enrich_can_metrics(raw: dict, affiliate_id: str) -> dict:
    """根據公開包裝營養標示進行標準乾物比 (DM%) 與每 100 大卡成本換算"""
    item = dict(raw)
    moisture = float(item["moisture_pct"])
    dm_total = max(1.0, 100.0 - moisture)
    protein = float(item["protein_pct"])
    fat = float(item["fat_pct"])
    fiber = float(item["fiber_pct"])
    ash = float(item["ash_pct"])

    carb_wet = max(0.0, 100.0 - (moisture + protein + fat + fiber + ash))
    item["dm_total_pct"] = round(dm_total, 1)
    item["carb_wet_pct"] = round(carb_wet, 2)
    item["protein_dm_pct"] = round((protein / dm_total) * 100.0, 1)
    item["fat_dm_pct"] = round((fat / dm_total) * 100.0, 1)
    item["carb_dm_pct"] = round((carb_wet / dm_total) * 100.0, 1)

    weight_g = float(item["weight_g"])
    kcal_100g = float(item["kcal_per_100g"])
    kcal_per_can = round((weight_g / 100.0) * kcal_100g, 1)
    item["kcal_per_can"] = kcal_per_can

    box_price = float(item["box_price"])
    box_qty = int(item["box_qty"])
    single_price = float(item["single_price"])
    box_unit_price = round(box_price / box_qty, 1)
    item["box_unit_price"] = box_unit_price

    cost_100kcal_box = round((box_unit_price / kcal_per_can) * 100.0, 1)
    cost_100kcal_single = round((single_price / kcal_per_can) * 100.0, 1)
    item["cost_per_100kcal"] = cost_100kcal_box
    item["cost_per_100kcal_single"] = cost_100kcal_single
    # 以 4kg 室內成貓每日約 200 kcal 為基準試算每月（30天=6000 kcal）花費
    item["monthly_cost_200kcal"] = int(round(cost_100kcal_box * 2.0 * 30.0))
    item["daily_cans_200kcal"] = round(200.0 / kcal_per_can, 1)

    # 產生蝦皮箱購搜尋連結與官方商城搜尋連結
    kw_encoded = urllib.parse.quote(item["shopee_keyword"])
    mall_kw_encoded = urllib.parse.quote(item["shopee_mall_keyword"])
    raw_box_search = f"https://shopee.tw/search?keyword={kw_encoded}"
    raw_mall_search = f"https://shopee.tw/search?keyword={mall_kw_encoded}&locations=%E5%8F%B0%E7%81%A3&noCorrection=true&page=0&shopCollection=1"

    short_id = item["id"][:22]
    item["shopee_box_url"] = build_shopee_affiliate_url(
        raw_box_search, affiliate_id, f"cr-box-{short_id}"
    )
    item["shopee_mall_url"] = build_shopee_affiliate_url(
        raw_mall_search, affiliate_id, f"cr-mall-{short_id}"
    )
    return item


def p_badge(p_val: float) -> str:
    if p_val < 200:
        return f'<span class="badge badge-green">{int(p_val)} mg (＜200)</span>'
    elif p_val <= 250:
        return f'<span class="badge badge-blue">{int(p_val)} mg (200-250)</span>'
    else:
        return f'<span class="badge badge-amber">{int(p_val)} mg (＞250)</span>'


def render_layout(config: dict, title: str, description: str, canonical_path: str, body_html: str, extra_head: str = "", depth: int = 0) -> str:
    prefix = "./" if depth == 0 else ("../" * depth)
    full_url = config["base_url"].rstrip("/") + "/" + canonical_path.lstrip("/")
    esc_title = html.escape(title)
    esc_desc = html.escape(description)
    gsv = config.get("google_site_verification", "")
    gsv_meta = f'<meta name="google-site-verification" content="{html.escape(gsv)}" />' if gsv else ""
    return f"""<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  {gsv_meta}
  <title>{esc_title}</title>
  <meta name="description" content="{esc_desc}">
  <link rel="canonical" href="{full_url}">
  <meta property="og:title" content="{esc_title}">
  <meta property="og:description" content="{esc_desc}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{full_url}">
  <link rel="stylesheet" href="{prefix}static/style.css">
  <script>
    (function() {{
      try {{
        var saved = localStorage.getItem('catrank-theme');
        var prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
        var theme = saved ? saved : (prefersDark ? 'dark' : 'light');
        document.documentElement.setAttribute('data-theme', theme);
      }} catch (e) {{}}
    }})();
  </script>
  {extra_head}
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand-logo" href="{prefix}index.html">
        <span>🐾 CatRank 貓罐數據庫</span>
        <span class="brand-badge" style="color:#0f172a;background:#5eead4;">每 10 天自動查價</span>
      </a>
      <nav class="main-nav">
        <a href="{prefix}index.html">總排行</a>
        <a href="{prefix}rank/low-phosphorus-200/index.html">磷＜200 清單</a>
        <a href="{prefix}rank/low-carb-gum-free/index.html">無膠低碳水</a>
        <a href="{prefix}rank/single-protein/index.html">單一肉源</a>
        <a href="{prefix}calculator/index.html">乾物比計算機</a>
        <a href="{prefix}directory/index.html">全站索引</a>
        <a href="{prefix}about/index.html">規則與揭露</a>
        <button type="button" class="theme-toggle-btn" id="themeToggleBtn" aria-label="切換淺色或深色主題">🌙 深色模式</button>
      </nav>
    </div>
  </header>
  {body_html}
  <script>
    (function() {{
      var btn = document.getElementById('themeToggleBtn');
      if (!btn) return;
      function syncBtnLabel() {{
        var cur = document.documentElement.getAttribute('data-theme') || 'light';
        btn.innerHTML = cur === 'dark' ? '☀️ 切換淺色' : '🌙 切換深色';
      }}
      syncBtnLabel();
      btn.addEventListener('click', function() {{
        var cur = document.documentElement.getAttribute('data-theme') || 'light';
        var next = cur === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        try {{ localStorage.setItem('catrank-theme', next); }} catch (e) {{}}
        syncBtnLabel();
      }});
    }})();
  </script>
  <footer class="site-footer">
    <div class="container">
      <div class="disclaimer-box">
        <strong>📋 資料來源、純數學規則與分潤揭露聲明：</strong><br>
        {html.escape(config["disclaimer"])}
      </div>
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;align-items:center;">
        <div>© {datetime.now().year} {html.escape(config["site_name"])} ｜ 最近自動查價更新：{html.escape(config["last_updated"])}（每 {config["update_interval_days"]} 天自動巡檢）</div>
        <div class="footer-links">
          <a href="{prefix}index.html">首頁總表</a>
          <a href="{prefix}rank/cheapest-per-100kcal/index.html">每百大卡最划算</a>
          <a href="{prefix}calculator/index.html">營養換算工具</a>
          <a href="{prefix}directory/index.html">全站 132 頁總目錄</a>
          <a href="{prefix}about/index.html">關於本站</a>
        </div>
      </div>
    </div>
  </footer>
</body>
</html>
"""


def render_table_rows(items: list, depth: int = 0) -> str:
    prefix = "./" if depth == 0 else ("../" * depth)
    rows = []
    for idx, c in enumerate(items, start=1):
        r_cls = f" rank-{idx}" if idx <= 3 else ""
        tags = []
        if c["gum_free"]:
            tags.append('<span class="badge badge-green">無膠</span>')
        if c["single_protein"]:
            tags.append('<span class="badge badge-blue">單一肉源</span>')
        tag_html = " ".join(tags)

        rows.append(f"""
        <tr class="can-row"
            data-brand="{html.escape(c['brand_id'])}"
            data-origin="{html.escape(c['origin'])}"
            data-p="{c['phosphorus_mg_100kcal']}"
            data-carb="{c['carb_dm_pct']}"
            data-prot="{c['protein_dm_pct']}"
            data-cost="{c['cost_per_100kcal']}"
            data-gumfree="{1 if c['gum_free'] else 0}"
            data-single="{1 if c['single_protein'] else 0}"
            data-search="{html.escape((c['brand_name'] + ' ' + c['series'] + ' ' + c['flavor'] + ' ' + c['origin']).lower())}">
          <td><span class="rank-num{r_cls}">{idx}</span></td>
          <td>
            <a class="can-title" href="{prefix}can/{c['id']}/index.html">{html.escape(c['brand_name'])}｜{html.escape(c['flavor'])}</a>
            <span class="can-sub">{html.escape(c['series'])} · {c['weight_g']}g ({c['kcal_per_can']} kcal/罐) · {html.escape(c['origin'])} {tag_html}</span>
          </td>
          <td>
            <span class="price-highlight">${c['cost_per_100kcal']} <small style="font-weight:600;font-size:0.75rem;">/100kcal</small></span>
            <span class="price-sub">箱購約 ${c['box_unit_price']}/罐 (${int(c['box_price'])}/{c['box_qty']}入)</span>
          </td>
          <td class="monthly-cell" data-cost100="{c['cost_per_100kcal']}">
            <strong>${c['monthly_cost_200kcal']:,}</strong><span class="price-sub">約 {c['daily_cans_200kcal']} 罐/日</span>
          </td>
          <td>{p_badge(c['phosphorus_mg_100kcal'])}</td>
          <td><strong>{c['protein_dm_pct']}%</strong><span class="price-sub">脂肪 {c['fat_dm_pct']}%</span></td>
          <td><strong>{c['carb_dm_pct']}%</strong><span class="price-sub">水分 {c['moisture_pct']}%</span></td>
          <td>
            <div class="btn-group">
              <a class="btn-shopee" href="{c['shopee_box_url']}" target="_blank" rel="nofollow sponsored noopener">蝦皮箱購比價</a>
              <a class="btn-mall" href="{c['shopee_mall_url']}" target="_blank" rel="nofollow sponsored noopener">找商城</a>
            </div>
          </td>
        </tr>""")
    return "\n".join(rows)


def write_page(rel_path: str, content: str, sitemap_urls: list, base_url: str):
    out_file = DIST_DIR / rel_path
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(content, encoding="utf-8")
    url_path = rel_path.replace("\\", "/")
    if url_path == "index.html":
        sitemap_urls.append(base_url.rstrip("/") + "/")
    elif url_path.endswith("/index.html"):
        sitemap_urls.append(base_url.rstrip("/") + "/" + url_path[:-10])
    else:
        sitemap_urls.append(base_url.rstrip("/") + "/" + url_path)


def build_all():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    env_base_url = os.environ.get("SITE_BASE_URL", "").strip()
    if env_base_url:
        config["base_url"] = env_base_url
    raw_cans = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    aff_id = config["shopee_affiliate_id"]

    cans = [enrich_can_metrics(c, aff_id) for c in raw_cans]
    # 預設按每 100 大卡成本由低到高排序
    cans.sort(key=lambda x: (x["cost_per_100kcal"], x["phosphorus_mg_100kcal"]))

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copytree(STATIC_DIR, DIST_DIR / "static")

    sitemap_urls = []
    brands = {}
    for c in cans:
        brands.setdefault(c["brand_id"], {"id": c["brand_id"], "name": c["brand_name"], "origin": c["origin"], "items": []})["items"].append(c)

    # 1. 首頁 (index.html)
    brand_links_html = "".join(
        f'<a class="quick-link-card" href="./brand/{b["id"]}/index.html">{html.escape(b["name"])} ({len(b["items"])}款)</a>'
        for b in brands.values()
    )
    vs_featured = list(itertools.combinations(list(brands.values())[:6], 2))[:8]
    vs_links_html = "".join(
        f'<a class="quick-link-card" href="./vs/{a["id"]}-vs-{b["id"]}/index.html">⚖️ {html.escape(a["name"])} vs {html.escape(b["name"])}</a>'
        for a, b in vs_featured
    )

    home_body = f"""
    <section class="hero">
      <div class="container">
        <h1>台灣貓主食罐「每 100 大卡真實價格 × 營養乾物比」公開數據排行</h1>
        <p>不看單罐表面售價，直接以「箱購單價 ÷ 單罐總熱量」換算餵飽每 100 大卡的真實花費，並自動扣除水份計算蛋白質、碳水乾物比（DM%）與磷含量區間。</p>
        <div class="hero-meta">
          <span class="hero-pill">📦 收錄 {len(cans)} 款市售熱門規格（{len(brands)} 大品牌）</span>
          <span class="hero-pill">🔄 更新日期：{html.escape(config["last_updated"])}（每 10 天自動查價）</span>
          <span class="hero-pill">🧮 純公開標示數學換算・無主觀業配排名</span>
        </div>
      </div>
    </section>

    <main class="container">
      <section class="card">
        <div class="controls-grid">
          <div class="control-group">
            <label for="searchInput">🔍 搜尋品牌、口味或產地</label>
            <input type="text" id="searchInput" placeholder="例如：汪喵、好味、雞肉、紐西蘭...">
          </div>
          <div class="control-group">
            <label for="sortSelect">📊 排名排序依據</label>
            <select id="sortSelect">
              <option value="cost-asc">每 100 大卡價格：由低到高（最省錢）</option>
              <option value="p-asc">磷含量 (mg/100kcal)：由低到高</option>
              <option value="prot-desc">蛋白質乾物比 (DM%)：由高到低</option>
              <option value="carb-asc">碳水乾物比 (DM%)：由低到高</option>
            </select>
          </div>
          <div class="control-group">
            <label for="dailyKcalInput">🐱 試算每日攝取熱量 (預設 4kg 成貓約 200 kcal)</label>
            <input type="number" id="dailyKcalInput" value="200" min="50" max="800" step="10">
          </div>
        </div>
        <div class="filter-chips" id="filterChips">
          <button class="chip active" data-filter="all">全部顯示 ({len(cans)})</button>
          <button class="chip" data-filter="p200">磷含量 ＜ 200 mg/100kcal</button>
          <button class="chip" data-filter="p250">磷含量 ＜ 250 mg/100kcal</button>
          <button class="chip" data-filter="lowcarb">碳水乾物比 ＜ 5%</button>
          <button class="chip" data-filter="gumfree">無人工膠類</button>
          <button class="chip" data-filter="single">單一肉源</button>
          <button class="chip" data-filter="tw">台灣製造</button>
        </div>
      </section>

      <div class="section-title">
        <span>🏆 貓主食罐每 100 大卡成本與乾物比總表</span>
        <span id="resultCount" style="font-size:0.86rem;color:var(--text-muted);">共顯示 {len(cans)} 款</span>
      </div>

      <div class="table-wrap" style="margin-bottom:28px;">
        <table class="rank-table" id="mainRankTable">
          <thead>
            <tr>
              <th>排名</th>
              <th>品牌／口味與單罐熱量</th>
              <th>每 100 大卡成本</th>
              <th>預估月伙食費</th>
              <th>磷 (mg/100kcal)</th>
              <th>蛋白質 (乾物比)</th>
              <th>碳水 (乾物比)</th>
              <th>蝦皮即時查價</th>
            </tr>
          </thead>
          <tbody id="rankTableBody">
            {render_table_rows(cans, depth=0)}
          </tbody>
        </table>
      </div>

      <section class="card">
        <h2 class="section-title">🏷️ 依品牌瀏覽完整營養換算表</h2>
        <div class="quick-links">{brand_links_html}</div>
      </section>

      <section class="card">
        <div class="section-title">
          <h2 style="font-size:1.2rem;">⚖️ 熱門雙品牌規格與每百大卡成本對決</h2>
          <a href="./directory/index.html" style="font-size:0.88rem;font-weight:700;">查看全部 66 組品牌對決與全站索引 →</a>
        </div>
        <div class="quick-links">{vs_links_html}</div>
      </section>
    </main>

    <script>
    (function() {{
      const searchInput = document.getElementById('searchInput');
      const sortSelect = document.getElementById('sortSelect');
      const dailyKcalInput = document.getElementById('dailyKcalInput');
      const chips = document.querySelectorAll('#filterChips .chip');
      const tbody = document.getElementById('rankTableBody');
      const resultCount = document.getElementById('resultCount');
      let activeFilter = 'all';

      function applyAll() {{
        const q = (searchInput.value || '').trim().toLowerCase();
        const kcal = Math.max(30, parseFloat(dailyKcalInput.value) || 200);
        const rows = Array.from(tbody.querySelectorAll('.can-row'));

        rows.forEach(row => {{
          const cost100 = parseFloat(row.dataset.cost);
          const monthly = Math.round((cost100 * (kcal / 100)) * 30);
          const cell = row.querySelector('.monthly-cell strong');
          if (cell) cell.textContent = '$' + monthly.toLocaleString();

          let pass = true;
          if (q && !row.dataset.search.includes(q)) pass = false;
          if (activeFilter === 'p200' && parseFloat(row.dataset.p) >= 200) pass = false;
          if (activeFilter === 'p250' && parseFloat(row.dataset.p) >= 250) pass = false;
          if (activeFilter === 'lowcarb' && parseFloat(row.dataset.carb) >= 5) pass = false;
          if (activeFilter === 'gumfree' && row.dataset.gumfree !== '1') pass = false;
          if (activeFilter === 'single' && row.dataset.single !== '1') pass = false;
          if (activeFilter === 'tw' && row.dataset.origin !== '台灣') pass = false;
          row.style.display = pass ? '' : 'none';
        }});

        const sortBy = sortSelect.value;
        rows.sort((a, b) => {{
          if (sortBy === 'cost-asc') return parseFloat(a.dataset.cost) - parseFloat(b.dataset.cost);
          if (sortBy === 'p-asc') return parseFloat(a.dataset.p) - parseFloat(b.dataset.p);
          if (sortBy === 'prot-desc') return parseFloat(b.dataset.prot) - parseFloat(a.dataset.prot);
          if (sortBy === 'carb-asc') return parseFloat(a.dataset.carb) - parseFloat(b.dataset.carb);
          return 0;
        }});

        let visibleIdx = 0;
        rows.forEach(row => {{
          tbody.appendChild(row);
          if (row.style.display !== 'none') {{
            visibleIdx++;
            const badge = row.querySelector('.rank-num');
            badge.textContent = visibleIdx;
            badge.className = 'rank-num' + (visibleIdx <= 3 ? ' rank-' + visibleIdx : '');
          }}
        }});
        resultCount.textContent = '共顯示 ' + visibleIdx + ' 款';
      }}

      searchInput.addEventListener('input', applyAll);
      sortSelect.addEventListener('change', applyAll);
      dailyKcalInput.addEventListener('input', applyAll);
      chips.forEach(chip => {{
        chip.addEventListener('click', () => {{
          chips.forEach(c => c.classList.remove('active'));
          chip.classList.add('active');
          activeFilter = chip.dataset.filter;
          applyAll();
        }});
      }});
    }})();
    </script>
    """
    home_faq_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "貓主食罐怎麼計算哪一款最省錢划算？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": f"單看單罐售價容易因水分（74%～84%）與容量（80g～200g）不同而失真。以箱購單罐均價除以單罐總熱量換算「每 100 大卡真實成本」，目前收錄款式中最低約每百大卡 {cans[0]['cost_per_100kcal']} 元（{cans[0]['brand_name']} {cans[0]['flavor']}）。"
                }
            },
            {
                "@type": "Question",
                "name": "如何查詢磷含量低於 200 mg/100kcal 的貓主食罐？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "可直接使用本站「磷含量 ＜ 200 mg/100kcal」快速篩選功能，對照各品牌公開標示之每百大卡磷含量、蛋白質乾物比（DM%）與碳水乾物比。"
                }
            }
        ]
    }, ensure_ascii=False)

    write_page(
        "index.html",
        render_layout(
            config,
            f"{config['site_name']}｜{config['last_updated']} 最新數據",
            "台灣市售 32 款熱門貓主食罐公開營養標示乾物比換算、磷含量 (mg/100kcal) 篩選與蝦皮箱購每 100 大卡真實成本排行榜。",
            "",
            home_body,
            extra_head=f'<script type="application/ld+json">{home_faq_ld}</script>',
            depth=0,
        ),
        sitemap_urls,
        config["base_url"],
    )

    # 2. 五大高搜尋意圖分類排行榜頁 (/rank/{slug}/index.html)
    rank_categories = [
        {
            "slug": "cheapest-per-100kcal",
            "title": "貓主食罐每 100 大卡最便宜排行榜｜箱購真實餵食成本比較",
            "desc": "將市售貓主食罐依箱購單價除以單罐總熱量，客觀算出每 100 大卡花費最低的高性價比貓罐清單。",
            "filter": lambda x: True,
            "sort": lambda x: x["cost_per_100kcal"],
        },
        {
            "slug": "low-phosphorus-200",
            "title": "磷含量低於 200 mg/100kcal 貓主食罐清單｜公開營養數據整理",
            "desc": "整理台灣市售公開標示磷含量小於 200 mg/100kcal 之貓主食罐乾物比、熱量與蝦皮箱購每百大卡價格表。",
            "filter": lambda x: x["phosphorus_mg_100kcal"] < 200,
            "sort": lambda x: x["phosphorus_mg_100kcal"],
        },
        {
            "slug": "low-phosphorus-250",
            "title": "磷含量低於 250 mg/100kcal 貓主食罐總表｜乾物比與價格比較",
            "desc": "彙整公開營養標示磷含量小於 250 mg/100kcal 之貓主食罐清單，提供蛋白質乾物比與每 100 大卡成本對照。",
            "filter": lambda x: x["phosphorus_mg_100kcal"] < 250,
            "sort": lambda x: (x["phosphorus_mg_100kcal"], x["cost_per_100kcal"]),
        },
        {
            "slug": "low-carb-gum-free",
            "title": "無膠且碳水乾物比低於 5% 貓主食罐排行｜公開標示換算",
            "desc": "篩選無人工爭議膠類且扣除水分後碳水化合物乾物比（DM%）低於 5% 之貓主食罐規格與每百大卡價格排行。",
            "filter": lambda x: x["gum_free"] and x["carb_dm_pct"] < 5.0,
            "sort": lambda x: (x["carb_dm_pct"], x["cost_per_100kcal"]),
        },
        {
            "slug": "single-protein",
            "title": "單一肉源貓主食罐比較表｜純雞、純鴨、純牛、純豬公開成分整理",
            "desc": "整理單一動物性蛋白質來源之市售貓主食罐，對照熱量、乾物比、磷含量與蝦皮箱購單價。",
            "filter": lambda x: x["single_protein"],
            "sort": lambda x: x["cost_per_100kcal"],
        },
    ]

    for rc in rank_categories:
        filtered = sorted([c for c in cans if rc["filter"](c)], key=rc["sort"])
        body = f"""
        <main class="container">
          <div class="breadcrumb"><a href="../../index.html">首頁</a> ／ 專題數據排行 ／ {html.escape(rc['title'])}</div>
          <section class="card">
            <h1 style="font-size:1.5rem;margin-bottom:8px;">{html.escape(rc['title'])}</h1>
            <p style="color:var(--text-muted);">{html.escape(rc['desc'])}（共符合 {len(filtered)} 款，查價更新日：{config['last_updated']}）</p>
          </section>
          <div class="table-wrap">
            <table class="rank-table">
              <thead>
                <tr>
                  <th>排序</th>
                  <th>品牌／口味與單罐熱量</th>
                  <th>每 100 大卡成本</th>
                  <th>200kcal 月花費</th>
                  <th>磷 (mg/100kcal)</th>
                  <th>蛋白質 (乾物比)</th>
                  <th>碳水 (乾物比)</th>
                  <th>蝦皮即時查價</th>
                </tr>
              </thead>
              <tbody>{render_table_rows(filtered, depth=2)}</tbody>
            </table>
          </div>
        </main>
        """
        write_page(
            f"rank/{rc['slug']}/index.html",
            render_layout(config, rc["title"], rc["desc"], f"rank/{rc['slug']}/", body, depth=2),
            sitemap_urls,
            config["base_url"],
        )

    # 3. 12 個品牌獨立專頁 (/brand/{brand_id}/index.html)
    for b_id, b_info in brands.items():
        b_items = sorted(b_info["items"], key=lambda x: x["cost_per_100kcal"])
        avg_cost = round(sum(x["cost_per_100kcal"] for x in b_items) / len(b_items), 1)
        avg_p = int(round(sum(x["phosphorus_mg_100kcal"] for x in b_items) / len(b_items)))
        avg_prot = round(sum(x["protein_dm_pct"] for x in b_items) / len(b_items), 1)

        other_vs = "".join(
            f'<a class="quick-link-card" href="../../vs/{b_id}-vs-{ob_id}/index.html">⚖️ {html.escape(b_info["name"])} vs {html.escape(ob["name"])}</a>'
            if (DIST_DIR / f"vs/{b_id}-vs-{ob_id}/index.html").exists() or list(brands.keys()).index(b_id) < list(brands.keys()).index(ob_id)
            else f'<a class="quick-link-card" href="../../vs/{ob_id}-vs-{b_id}/index.html">⚖️ {html.escape(b_info["name"])} vs {html.escape(ob["name"])}</a>'
            for ob_id, ob in brands.items()
            if ob_id != b_id
        )

        b_title = f"{b_info['name']} 貓主食罐營養乾物比、磷含量與每 100 大卡價格比較"
        b_desc = f"{b_info['name']} 收錄 {len(b_items)} 款主食罐規格：平均每 100 大卡 {avg_cost} 元、平均磷含量 {avg_p} mg/100kcal、平均蛋白質乾物比 {avg_prot}%。"
        body = f"""
        <main class="container">
          <div class="breadcrumb"><a href="../../index.html">首頁</a> ／ 品牌數據庫 ／ {html.escape(b_info['name'])}</div>
          <section class="card">
            <h1 style="font-size:1.5rem;margin-bottom:8px;">{html.escape(b_title)}</h1>
            <p style="color:var(--text-muted);">產地：{html.escape(b_info['origin'])} ｜ 目前收錄 {len(b_items)} 款代表口味規格（最近查價：{config['last_updated']}）</p>
            <div class="spec-grid">
              <div class="spec-box"><span class="label">平均每 100 大卡成本</span><span class="val">${avg_cost} 元</span></div>
              <div class="spec-box"><span class="label">平均磷含量 (mg/100kcal)</span><span class="val">{avg_p} mg</span></div>
              <div class="spec-box"><span class="label">平均蛋白質乾物比</span><span class="val">{avg_prot}%</span></div>
              <div class="spec-box"><span class="label">預估 4kg 成貓月花費</span><span class="val">${int(round(avg_cost * 2 * 30)):,} 元</span></div>
            </div>
          </section>
          <div class="table-wrap" style="margin-bottom:24px;">
            <table class="rank-table">
              <thead>
                <tr>
                  <th>排序</th>
                  <th>系列／口味與單罐熱量</th>
                  <th>每 100 大卡成本</th>
                  <th>200kcal 月花費</th>
                  <th>磷 (mg/100kcal)</th>
                  <th>蛋白質 (乾物比)</th>
                  <th>碳水 (乾物比)</th>
                  <th>蝦皮即時查價</th>
                </tr>
              </thead>
              <tbody>{render_table_rows(b_items, depth=2)}</tbody>
            </table>
          </div>
          <section class="card">
            <h2 class="section-title">⚖️ 將 {html.escape(b_info['name'])} 與其他品牌進行數據對比</h2>
            <div class="quick-links">{other_vs}</div>
          </section>
        </main>
        """
        write_page(
            f"brand/{b_id}/index.html",
            render_layout(config, b_title, b_desc, f"brand/{b_id}/", body, depth=2),
            sitemap_urls,
            config["base_url"],
        )

    # 4. 32 個單一罐頭深度規格換算頁 (/can/{id}/index.html)
    for c in cans:
        peers = [
            p for p in cans
            if p["id"] != c["id"] and abs(p["phosphorus_mg_100kcal"] - c["phosphorus_mg_100kcal"]) <= 45
        ][:5]
        c_title = f"{c['brand_name']} {c['series']}（{c['flavor']} {c['weight_g']}g）乾物比、磷含量與每百大卡價格"
        c_desc = f"{c['brand_name']} {c['flavor']} ({c['weight_g']}g) 單罐熱量 {c['kcal_per_can']} kcal，箱購每 100 大卡約 {c['cost_per_100kcal']} 元，蛋白質乾物比 {c['protein_dm_pct']}%，碳水乾物比 {c['carb_dm_pct']}%，磷含量 {c['phosphorus_mg_100kcal']} mg/100kcal。"

        json_ld = json.dumps({
            "@context": "https://schema.org",
            "@type": "Product",
            "name": f"{c['brand_name']} {c['series']} - {c['flavor']} {c['weight_g']}g",
            "brand": {"@type": "Brand", "name": c["brand_name"]},
            "description": c_desc,
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "TWD",
                "lowPrice": c["box_unit_price"],
                "highPrice": c["single_price"],
                "offerCount": c["box_qty"],
            },
        }, ensure_ascii=False)

        weight_rows = ""
        for cat_kg, req_kcal in [(3, 160), (4, 200), (5, 240), (6, 275)]:
            cans_day = round(req_kcal / c["kcal_per_can"], 2)
            day_cost = round((req_kcal / 100.0) * c["cost_per_100kcal"], 1)
            mon_cost = int(round(day_cost * 30))
            weight_rows += f"<tr><td>{cat_kg} kg 成貓（約 {req_kcal} kcal/日）</td><td>約 {cans_day} 罐 / 日</td><td>${day_cost} 元 / 日</td><td><strong>${mon_cost:,} 元 / 月</strong></td></tr>"

        body = f"""
        <main class="container">
          <div class="breadcrumb">
            <a href="../../index.html">首頁</a> ／
            <a href="../../brand/{c['brand_id']}/index.html">{html.escape(c['brand_name'])}</a> ／
            {html.escape(c['flavor'])} ({c['weight_g']}g)
          </div>
          <section class="card">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:16px;">
              <div>
                <h1 style="font-size:1.45rem;margin-bottom:6px;">{html.escape(c['brand_name'])}｜{html.escape(c['series'])} - {html.escape(c['flavor'])} ({c['weight_g']}g)</h1>
                <p style="color:var(--text-muted);">產地：{html.escape(c['origin'])} · 質地：{html.escape(c['texture'])} · 鈣磷比：{html.escape(c['ca_p_ratio'])} · {'無人工膠' if c['gum_free'] else '含膠類定型'} · {'單一肉源' if c['single_protein'] else '複合肉源'}</p>
              </div>
              <div class="btn-group">
                <a class="btn-shopee" style="padding:10px 18px;font-size:0.95rem;" href="{c['shopee_box_url']}" target="_blank" rel="nofollow sponsored noopener">🛒 前往蝦皮查看箱購優惠 (${int(c['box_price'])}/{c['box_qty']}入)</a>
                <a class="btn-mall" style="padding:10px 14px;font-size:0.9rem;" href="{c['shopee_mall_url']}" target="_blank" rel="nofollow sponsored noopener">蝦皮官方商城</a>
              </div>
            </div>

            <div class="spec-grid">
              <div class="spec-box"><span class="label">箱購每 100 大卡成本</span><span class="val" style="color:var(--primary-dark);">${c['cost_per_100kcal']} 元</span></div>
              <div class="spec-box"><span class="label">單罐重量／總熱量</span><span class="val">{c['weight_g']}g / {c['kcal_per_can']} kcal</span></div>
              <div class="spec-box"><span class="label">磷含量 (mg/100kcal)</span><span class="val">{c['phosphorus_mg_100kcal']} mg</span></div>
              <div class="spec-box"><span class="label">蛋白質乾物比 (DM%)</span><span class="val">{c['protein_dm_pct']}%</span></div>
              <div class="spec-box"><span class="label">脂肪乾物比 (DM%)</span><span class="val">{c['fat_dm_pct']}%</span></div>
              <div class="spec-box"><span class="label">碳水乾物比 (DM%)</span><span class="val">{c['carb_dm_pct']}%</span></div>
            </div>
          </section>

          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:20px;">
            <section class="card">
              <h2 class="section-title">🔬 包裝原物標示 vs 扣除水份乾物比 (DM%)</h2>
              <table class="rank-table" style="min-width:100%;">
                <thead><tr><th>營養項目</th><th>包裝原物比例</th><th>乾物比 (DM%)</th></tr></thead>
                <tbody>
                  <tr><td>水分</td><td>{c['moisture_pct']}%</td><td>— (乾物質總計 {c['dm_total_pct']}%)</td></tr>
                  <tr><td>粗蛋白質</td><td>{c['protein_pct']}%</td><td><strong>{c['protein_dm_pct']}%</strong></td></tr>
                  <tr><td>粗脂肪</td><td>{c['fat_pct']}%</td><td><strong>{c['fat_dm_pct']}%</strong></td></tr>
                  <tr><td>粗纖維</td><td>{c['fiber_pct']}%</td><td>{round((c['fiber_pct']/c['dm_total_pct'])*100, 1)}%</td></tr>
                  <tr><td>灰分</td><td>{c['ash_pct']}%</td><td>{round((c['ash_pct']/c['dm_total_pct'])*100, 1)}%</td></tr>
                  <tr><td>碳水化合物 (估算)</td><td>{c['carb_wet_pct']}%</td><td><strong>{c['carb_dm_pct']}%</strong></td></tr>
                </tbody>
              </table>
            </section>

            <section class="card">
              <h2 class="section-title">💰 不同體重每日餵食量與月花費試算（箱購價計）</h2>
              <table class="rank-table" style="min-width:100%;">
                <thead><tr><th>每日熱量基準</th><th>每日罐數</th><th>每日花費</th><th>每月花費 (30日)</th></tr></thead>
                <tbody>{weight_rows}</tbody>
              </table>
            </section>
          </div>

          <section class="card">
            <h2 class="section-title">🔄 磷含量相近（±45 mg/100kcal）的其他市售主食罐比較</h2>
            <div class="table-wrap">
              <table class="rank-table">
                <thead>
                  <tr>
                    <th>排序</th>
                    <th>品牌／口味與單罐熱量</th>
                    <th>每 100 大卡成本</th>
                    <th>200kcal 月花費</th>
                    <th>磷 (mg/100kcal)</th>
                    <th>蛋白質 (乾物比)</th>
                    <th>碳水 (乾物比)</th>
                    <th>蝦皮即時查價</th>
                  </tr>
                </thead>
                <tbody>{render_table_rows(peers, depth=2)}</tbody>
              </table>
            </div>
          </section>
        </main>
        """
        write_page(
            f"can/{c['id']}/index.html",
            render_layout(
                config,
                c_title,
                c_desc,
                f"can/{c['id']}/",
                body,
                extra_head=f'<script type="application/ld+json">{json_ld}</script>',
                depth=2,
            ),
            sitemap_urls,
            config["base_url"],
        )

    # 5. 66 個雙品牌硬數據 PK 頁 (/vs/{brandA}-vs-{brandB}/index.html)
    brand_list = list(brands.values())
    for ba, bb in itertools.combinations(brand_list, 2):
        slug = f"{ba['id']}-vs-{bb['id']}"
        a_items, b_items = ba["items"], bb["items"]
        a_cost = round(sum(x["cost_per_100kcal"] for x in a_items) / len(a_items), 1)
        b_cost = round(sum(x["cost_per_100kcal"] for x in b_items) / len(b_items), 1)
        a_p = int(round(sum(x["phosphorus_mg_100kcal"] for x in a_items) / len(a_items)))
        b_p = int(round(sum(x["phosphorus_mg_100kcal"] for x in b_items) / len(b_items)))
        a_prot = round(sum(x["protein_dm_pct"] for x in a_items) / len(a_items), 1)
        b_prot = round(sum(x["protein_dm_pct"] for x in b_items) / len(b_items), 1)
        a_carb = round(sum(x["carb_dm_pct"] for x in a_items) / len(a_items), 1)
        b_carb = round(sum(x["carb_dm_pct"] for x in b_items) / len(b_items), 1)

        combined = sorted(a_items + b_items, key=lambda x: x["cost_per_100kcal"])
        vs_title = f"{ba['name']} vs {bb['name']} 貓主食罐比較｜每 100 大卡價格、磷含量與乾物比對決"
        vs_desc = f"{ba['name']}（平均 ${a_cost}/100kcal、磷 {a_p}mg）與 {bb['name']}（平均 ${b_cost}/100kcal、磷 {b_p}mg）公開營養標示與蝦皮箱購價格正面對照表。"

        body = f"""
        <main class="container">
          <div class="breadcrumb"><a href="../../index.html">首頁</a> ／ 品牌數據 PK ／ {html.escape(ba['name'])} vs {html.escape(bb['name'])}</div>
          <section class="card">
            <h1 style="font-size:1.48rem;margin-bottom:10px;">⚖️ {html.escape(ba['name'])} vs {html.escape(bb['name'])} 主食罐規格與餵食成本對比</h1>
            <p style="color:var(--text-muted);margin-bottom:16px;">以下數據依兩品牌公開營養標示與蝦皮箱購均價客觀計算（查價日期：{config['last_updated']}）：</p>
            <div class="table-wrap">
              <table class="rank-table" style="min-width:560px;">
                <thead>
                  <tr>
                    <th>比較指標（收錄款式平均值）</th>
                    <th><a href="../../brand/{ba['id']}/index.html">{html.escape(ba['name'])} ({len(a_items)}款)</a></th>
                    <th><a href="../../brand/{bb['id']}/index.html">{html.escape(bb['name'])} ({len(b_items)}款)</a></th>
                  </tr>
                </thead>
                <tbody>
                  <tr><td>產地</td><td>{html.escape(ba['origin'])}</td><td>{html.escape(bb['origin'])}</td></tr>
                  <tr><td>平均每 100 大卡箱購成本</td><td><strong>${a_cost} 元</strong></td><td><strong>${b_cost} 元</strong></td></tr>
                  <tr><td>4kg 成貓（200kcal/日）月花費</td><td>${int(round(a_cost*60)):,} 元 / 月</td><td>${int(round(b_cost*60)):,} 元 / 月</td></tr>
                  <tr><td>平均磷含量 (mg/100kcal)</td><td>{p_badge(a_p)}</td><td>{p_badge(b_p)}</td></tr>
                  <tr><td>平均蛋白質乾物比 (DM%)</td><td>{a_prot}%</td><td>{b_prot}%</td></tr>
                  <tr><td>平均碳水乾物比 (DM%)</td><td>{a_carb}%</td><td>{b_carb}%</td></tr>
                </tbody>
              </table>
            </div>
          </section>

          <section class="card">
            <h2 class="section-title">📋 {html.escape(ba['name'])} 與 {html.escape(bb['name'])} 全款式混合成本排行</h2>
            <div class="table-wrap">
              <table class="rank-table">
                <thead>
                  <tr>
                    <th>排序</th>
                    <th>品牌／口味與單罐熱量</th>
                    <th>每 100 大卡成本</th>
                    <th>200kcal 月花費</th>
                    <th>磷 (mg/100kcal)</th>
                    <th>蛋白質 (乾物比)</th>
                    <th>碳水 (乾物比)</th>
                    <th>蝦皮即時查價</th>
                  </tr>
                </thead>
                <tbody>{render_table_rows(combined, depth=2)}</tbody>
              </table>
            </div>
          </section>
        </main>
        """
        write_page(
            f"vs/{slug}/index.html",
            render_layout(config, vs_title, vs_desc, f"vs/{slug}/", body, depth=2),
            sitemap_urls,
            config["base_url"],
        )

    # 6. 線上互動貓罐乾物比＆每百大卡成本計算機 (/calculator/index.html)
    calc_body = """
    <main class="container">
      <div class="breadcrumb"><a href="../index.html">首頁</a> ／ 貓罐頭乾物比＆每 100 大卡價格計算機</div>
      <section class="card">
        <h1 style="font-size:1.48rem;margin-bottom:8px;">🧮 貓罐頭營養乾物比（DM%）＆每 100 大卡真實成本計算機</h1>
        <p style="color:var(--text-muted);margin-bottom:18px;">手邊有新買的貓罐頭嗎？輸入罐身背面的「營養分析標示」與售價，1 秒算出扣除水份後的乾物比、磷含量（mg/100kcal）與真實餵食花費。</p>
        <div class="controls-grid">
          <div class="control-group"><label>單罐重量 (g)</label><input type="number" id="c_weight" value="80" step="1"></div>
          <div class="control-group"><label>熱量標示 (kcal / 100g)</label><input type="number" id="c_kcal100" value="108" step="0.1"></div>
          <div class="control-group"><label>購買單罐平均價格 (台幣)</label><input type="number" id="c_price" value="45" step="0.5"></div>
          <div class="control-group"><label>水分 (%)</label><input type="number" id="c_moist" value="76" step="0.1"></div>
          <div class="control-group"><label>粗蛋白質 (%)</label><input type="number" id="c_prot" value="14.5" step="0.1"></div>
          <div class="control-group"><label>粗脂肪 (%)</label><input type="number" id="c_fat" value="6.2" step="0.1"></div>
          <div class="control-group"><label>粗纖維 (%)</label><input type="number" id="c_fiber" value="0.4" step="0.1"></div>
          <div class="control-group"><label>灰分 (%) (未標示可填 1.8)</label><input type="number" id="c_ash" value="1.8" step="0.1"></div>
          <div class="control-group"><label>磷標示 (%) (例如 0.22% 填 0.22)</label><input type="number" id="c_phos" value="0.22" step="0.01"></div>
        </div>
        <div class="spec-grid" id="calcResult">
          <div class="spec-box"><span class="label">每 100 大卡真實成本</span><span class="val" id="r_cost100" style="color:var(--primary-dark);">-</span></div>
          <div class="spec-box"><span class="label">單罐總熱量</span><span class="val" id="r_kcalcan">-</span></div>
          <div class="spec-box"><span class="label">蛋白質乾物比 (DM%)</span><span class="val" id="r_prot_dm">-</span></div>
          <div class="spec-box"><span class="label">脂肪乾物比 (DM%)</span><span class="val" id="r_fat_dm">-</span></div>
          <div class="spec-box"><span class="label">碳水乾物比 (DM%)</span><span class="val" id="r_carb_dm">-</span></div>
          <div class="spec-box"><span class="label">每 100 大卡磷含量</span><span class="val" id="r_p100">-</span></div>
        </div>
      </section>
    </main>
    <script>
    (function(){
      const ids = ['c_weight','c_kcal100','c_price','c_moist','c_prot','c_fat','c_fiber','c_ash','c_phos'];
      function calc(){
        const w = parseFloat(document.getElementById('c_weight').value)||80;
        const k100 = parseFloat(document.getElementById('c_kcal100').value)||100;
        const pr = parseFloat(document.getElementById('c_price').value)||0;
        const m = parseFloat(document.getElementById('c_moist').value)||78;
        const p = parseFloat(document.getElementById('c_prot').value)||0;
        const f = parseFloat(document.getElementById('c_fat').value)||0;
        const fb = parseFloat(document.getElementById('c_fiber').value)||0;
        const a = parseFloat(document.getElementById('c_ash').value)||0;
        const ph = parseFloat(document.getElementById('c_phos').value)||0;

        const dm = Math.max(1, 100 - m);
        const carbWet = Math.max(0, 100 - (m + p + f + fb + a));
        const kcalCan = (w / 100) * k100;
        const cost100 = kcalCan > 0 ? (pr / kcalCan) * 100 : 0;
        const p100 = k100 > 0 ? ((ph * 1000) / k100) * 100 : 0;

        document.getElementById('r_cost100').textContent = '$' + cost100.toFixed(1) + ' 元';
        document.getElementById('r_kcalcan').textContent = kcalCan.toFixed(1) + ' kcal';
        document.getElementById('r_prot_dm').textContent = ((p / dm) * 100).toFixed(1) + '%';
        document.getElementById('r_fat_dm').textContent = ((f / dm) * 100).toFixed(1) + '%';
        document.getElementById('r_carb_dm').textContent = ((carbWet / dm) * 100).toFixed(1) + '%';
        document.getElementById('r_p100').textContent = Math.round(p100) + ' mg/100kcal';
      }
      ids.forEach(id => document.getElementById(id).addEventListener('input', calc));
      calc();
    })();
    </script>
    """
    write_page(
        "calculator/index.html",
        render_layout(
            config,
            "貓罐頭乾物比 (DM%) 與磷含量、每 100 大卡價格計算機｜CatRank",
            "免費線上貓食乾物比計算機：輸入罐身水分、蛋白質、脂肪與價格，立即算出乾物比（DM%）、碳水比例、每 100 大卡磷含量與真實餵食成本。",
            "calculator/",
            calc_body,
            depth=1,
        ),
        sitemap_urls,
        config["base_url"],
    )

    # 7. 關於本站、數學公式與分潤透明揭露頁 (/about/index.html)
    about_body = f"""
    <main class="container">
      <div class="breadcrumb"><a href="../index.html">首頁</a> ／ 計算規則與分潤透明揭露</div>
      <section class="card">
        <h1 style="font-size:1.45rem;margin-bottom:12px;">📖 關於 CatRank：計算公式、更新頻率與分潤關係說明</h1>
        <h2 style="font-size:1.1rem;margin:16px 0 6px;">1. 為什麼看「每 100 大卡成本」而不是「單罐價格」？</h2>
        <p style="color:var(--text-muted);">市售貓主食罐每罐重量（80g～200g）與水分比例（74%～84%）差異極大。一罐 42 元但僅有 65 大卡的罐頭，每 100 大卡實際花費高達 64.6 元；而一罐 78 元但含有 188 大卡的大罐裝，每 100 大卡僅需 41.5 元。本站統一以 <code>箱購單罐均價 ÷ 單罐總熱量 × 100</code> 客觀計算真實餵食成本。</p>

        <h2 style="font-size:1.1rem;margin:16px 0 6px;">2. 乾物比（Dry Matter Basis, DM%）計算公式</h2>
        <p style="color:var(--text-muted);">
          • <code>乾物質總量 (%) = 100 - 水分 (%)</code><br>
          • <code>估算碳水化合物原物 (%) = max(0, 100 - 水分 - 粗蛋白 - 粗脂肪 - 粗纖維 - 灰分)</code><br>
          • <code>各營養素乾物比 (DM%) = 該營養素原物 (%) ÷ 乾物質總量 (%) × 100</code>
        </p>

        <h2 style="font-size:1.1rem;margin:16px 0 6px;">3. 每 {config['update_interval_days']} 天自動更新機制</h2>
        <p style="color:var(--text-muted);">本站排程腳本每 {config['update_interval_days']} 天自動巡檢公開通路箱購參考售價與農業部寵物食品申報網公開資訊。由於電商平台常有限時折價券或檔期浮動，實際結帳金額請以點擊後之蝦皮賣場頁面顯示為準。</p>

        <h2 style="font-size:1.1rem;margin:16px 0 6px;">4. 與品牌、賣場的分潤關係揭露</h2>
        <p style="color:var(--text-muted);">本站獨立運作，不屬於任何寵物食品廠商。頁面中之「蝦皮箱購比價」與「找商城」按鈕包含蝦皮分潤計畫推廣參數（Affiliate ID: {html.escape(config['shopee_affiliate_code'])}）。當您透過連結前往購物時，您的結帳價格不會有任何增加，而平台會撥付微薄推廣佣金維持本站自動化主機運作。<strong>所有排行順序 100% 由純數學公式自動決定，絕不因分潤比例調整名次。</strong></p>
      </section>
    </main>
    """
    write_page(
        "about/index.html",
        render_layout(
            config,
            "計算公式、資料來源與分潤揭露｜CatRank 台灣貓罐頭比價庫",
            "說明 CatRank 貓罐頭每 100 大卡成本公式、乾物比（DM%）換算方式、每 10 天自動查價機制與蝦皮分潤獨立性聲明。",
            "about/",
            about_body,
            depth=1,
        ),
        sitemap_urls,
        config["base_url"],
    )

    # 7.5 全站平面總目錄頁 (/directory/index.html) - 讓 Googlebot 從已收錄首頁 1 層點擊直達全站 132 頁！
    dir_ranks = "".join(
        f'<li><a href="../rank/{rc["slug"]}/index.html">{html.escape(rc["title"])}</a></li>'
        for rc in rank_categories
    )
    dir_brands = "".join(
        f'<a class="quick-link-card" href="../brand/{b["id"]}/index.html">{html.escape(b["name"])} ({len(b["items"])}款)</a>'
        for b in brands.values()
    )
    dir_cans = "".join(
        f'<li><a href="../can/{c["id"]}/index.html">{html.escape(c["brand_name"])}｜{html.escape(c["series"])} - {html.escape(c["flavor"])} ({c["weight_g"]}g) — ${c["cost_per_100kcal"]}/100kcal · 磷 {c["phosphorus_mg_100kcal"]}mg</a></li>'
        for c in cans
    )
    dir_vs = "".join(
        f'<a class="quick-link-card" href="../vs/{ba["id"]}-vs-{bb["id"]}/index.html">{html.escape(ba["name"])} vs {html.escape(bb["name"])}</a>'
        for ba, bb in itertools.combinations(brand_list, 2)
    )
    dir_body = f"""
    <main class="container">
      <div class="breadcrumb"><a href="../index.html">首頁</a> ／ 全站數據頁面總目錄</div>
      <section class="card">
        <h1 style="font-size:1.45rem;margin-bottom:8px;">🗂️ CatRank 全站貓主食罐數據與品牌 PK 總目錄</h1>
        <p style="color:var(--text-muted);margin-bottom:16px;">一頁快速檢索本站收錄之全部專題排行榜、{len(brands)} 大品牌專頁、{len(cans)} 款單品乾物比詳情頁與 66 組雙品牌比較頁。</p>
        <h2 style="font-size:1.12rem;margin:16px 0 8px;">📊 專題數據排行榜</h2>
        <ul style="padding-left:20px;margin-bottom:18px;line-height:1.9;">{dir_ranks}</ul>
        <h2 style="font-size:1.12rem;margin:16px 0 10px;">🏷️ 各品牌完整營養數據專頁</h2>
        <div class="quick-links">{dir_brands}</div>
        <h2 style="font-size:1.12rem;margin:20px 0 10px;">⚖️ 全部 66 組雙品牌正面數據對決</h2>
        <div class="quick-links">{dir_vs}</div>
        <h2 style="font-size:1.12rem;margin:20px 0 8px;">🥫 全部 {len(cans)} 款貓主食罐單品換算頁</h2>
        <ul style="padding-left:20px;line-height:1.85;">{dir_cans}</ul>
      </section>
    </main>
    """
    write_page(
        "directory/index.html",
        render_layout(
            config,
            "全站貓主食罐品牌 PK 與單品營養數據總目錄｜CatRank",
            "CatRank 台灣貓罐頭比價庫全站索引：收錄 12 大品牌、32 款主食罐單品乾物比與 66 組雙品牌價格磷含量對決連結。",
            "directory/",
            dir_body,
            depth=1,
        ),
        sitemap_urls,
        config["base_url"],
    )

    # 8. 生成 sitemap.xml、robots.txt 與 IndexNow 驗證金鑰檔
    indexnow_key = config.get("indexnow_key", "c8f92a4e71b34d509e1a6b8c2d4f7e3a")
    (DIST_DIR / f"{indexnow_key}.txt").write_text(indexnow_key, encoding="utf-8")
    today_iso = config["last_updated"]
    sitemap_items = "\n".join(
        f"  <url><loc>{html.escape(u)}</loc><lastmod>{today_iso}</lastmod></url>"
        for u in sitemap_urls
    )
    (DIST_DIR / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
        encoding="utf-8",
    )
    (DIST_DIR / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {config['base_url'].rstrip('/')}/sitemap.xml\n",
        encoding="utf-8",
    )
    g_file = config.get("google_verify_file", "")
    if g_file:
        (DIST_DIR / g_file).write_text(f"google-site-verification: {g_file}", encoding="utf-8")

    # 9. 一魚兩吃：自動生成適合現有 Threads 帳號發布的「主文無連結＋B1 留言帶蝦皮分潤」推坑文案包
    top3_cheap = cans[:3]
    low_p_top = sorted([c for c in cans if c["phosphorus_mg_100kcal"] < 200], key=lambda x: x["cost_per_100kcal"])[:3]
    threads_md = f"""# 🧵 自動產出 Threads 討論式推坑文案包（更新日：{today_iso}）
> **防降觸及鐵律**：主文請直接複製貼上（不含任何網址），發出後立刻在自己的貼文底下 **B1 第一則留言** 貼上對應的分潤連結！

---

## 貼文 1：破除「單罐便宜」迷思（高互動收藏型）
**【主文（純文字）】**
以前買貓主食罐都傻傻看「一罐幾塊錢」
結果把 32 款熱門主食罐的熱量全部除開算「每 100 大卡真實成本」才發現超殘酷真相…

有的小罐裝一罐 42 元看起來很便宜，但水份高、熱量只有 60 幾大卡，4 公斤成貓一天要開快 3 罐；反而是買 165g～200g 大罐裝整箱搬，每 100 大卡直接省快 30% 伙食費！

目前算出來箱購每 100 大卡最省荷包前 3 名：
1. {top3_cheap[0]['brand_name']} {top3_cheap[0]['flavor']} ({top3_cheap[0]['weight_g']}g)：每百大卡約 ${top3_cheap[0]['cost_per_100kcal']} 元
2. {top3_cheap[1]['brand_name']} {top3_cheap[1]['flavor']} ({top3_cheap[1]['weight_g']}g)：每百大卡約 ${top3_cheap[1]['cost_per_100kcal']} 元
3. {top3_cheap[2]['brand_name']} {top3_cheap[2]['flavor']} ({top3_cheap[2]['weight_g']}g)：每百大卡約 ${top3_cheap[2]['cost_per_100kcal']} 元

大家家裡主子現在都吃哪一牌？會買大罐分裝還是開小罐？
（完整 32 款乾物比＆蝦皮箱購最低價傳送門我放 B1 留言自取👇）

**【B1 第一則留言（附你的專屬分潤連結）】**
幫大家算好整箱平均單價跟賣場傳送門了（#分潤）：
👉 第 1 名 {top3_cheap[0]['brand_name']} 箱購比價：{top3_cheap[0]['shopee_box_url']}
👉 第 2 名 {top3_cheap[1]['brand_name']} 箱購比價：{top3_cheap[1]['shopee_box_url']}
👉 全部 32 款貓罐乾物比＆磷含量即時篩選表：{config['base_url']}

---

## 貼文 2：磷含量 ＜ 200 mg/100kcal 平價清單（高收藏剛需型）
**【主文（純文字）】**
幫家裡老貓挑罐頭每次翻背面算乾物比跟磷含量都算到眼花…
乾脆把公開標示「磷含量低於 200 mg/100kcal」而且箱購每百大卡最划算的幾款整理出來：

1. {low_p_top[0]['brand_name']}｜{low_p_top[0]['flavor']}（磷 {low_p_top[0]['phosphorus_mg_100kcal']}mg / 每百大卡 ${low_p_top[0]['cost_per_100kcal']}）
2. {low_p_top[1]['brand_name']}｜{low_p_top[1]['flavor']}（磷 {low_p_top[1]['phosphorus_mg_100kcal']}mg / 每百大卡 ${low_p_top[1]['cost_per_100kcal']}）
3. {low_p_top[2]['brand_name']}｜{low_p_top[2]['flavor']}（磷 {low_p_top[2]['phosphorus_mg_100kcal']}mg / 每百大卡 ${low_p_top[2]['cost_per_100kcal']}）

有沒有挑嘴貓特別愛吃哪一款肉泥的？求貓奴回報適口性！
（整理好的蝦皮整箱連結跟完整表格放 B1 留言區👇）

**【B1 第一則留言（附你的專屬分潤連結）】**
整理好的箱購連結自取（#分潤）：
👉 {low_p_top[0]['brand_name']} 箱購：{low_p_top[0]['shopee_box_url']}
👉 {low_p_top[1]['brand_name']} 箱購：{low_p_top[1]['shopee_box_url']}
👉 磷＜200 完整篩選表：{config['base_url']}/rank/low-phosphorus-200/
"""
    (DIST_DIR / "threads_ready_posts.md").write_text(threads_md, encoding="utf-8")

    # 10. 《動保法》／《動物用藥品管理法》禁用醫療詞彙自動安全掃描
    banned_medical_terms = [
        "腎貓專用", "治療腎衰竭", "預防結石", "治療糖尿病", "增強免疫力",
        "改善腸胃炎", "根治", "療效", "處方替代藥", "降低膽固醇"
    ]
    violations = []
    for html_file in DIST_DIR.rglob("*.html"):
        txt = html_file.read_text(encoding="utf-8")
        for term in banned_medical_terms:
            if term in txt:
                violations.append((str(html_file.relative_to(DIST_DIR)), term))

    if violations:
        raise RuntimeError(f"法規安檢未通過！發現禁用療效詞彙：{violations}")

    print(f"[SUCCESS] 全站編譯完成！共生成 {len(sitemap_urls)} 個 SEO 靜態頁面，法規安檢 0 違規，蝦皮分潤 ID={aff_id} 已全數注入。")


if __name__ == "__main__":
    build_all()
