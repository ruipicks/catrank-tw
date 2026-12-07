@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [1/2] 正在執行公開箱購價格巡檢...
python scripts\update_prices.py
echo [2/2] 正在重新編譯全站 SEO 網頁與 Threads 推坑文案包...
python scripts\build_site.py
echo.
echo ✅ 更新完成！網站檔案位於 dist 資料夾，Threads 文案位於 dist\threads_ready_posts.md
pause
