# FastAPI × Cloudflare D1 登入系統

使用 **FastAPI** 運行於 **Cloudflare Python Workers**，搭配 **Cloudflare D1 (SQLite)** 與 **HttpOnly Session Cookie** 的完整登入系統，並透過 **GitHub Actions** 自動測試、執行 D1 Migration 與部署。

## 專案結構

```text
├── .github/workflows/deploy.yml  # GitHub Actions CI/CD (測試 + D1 Migration + 部署)
├── app/
│   ├── main.py                   # FastAPI 進入點與 Cloudflare Workers ASGI 介面
│   ├── auth.py                   # /api/auth/* 註冊、登入、登出、取得使用者路由
│   ├── db.py                     # Cloudflare D1 資料庫依賴注入 (Depends) 封裝
│   ├── schemas.py                # Pydantic 請求與回應驗證模型
│   ├── security.py               # 純 Python PBKDF2-SHA256 密碼雜湊與 Token 雜湊
│   └── ui.py                     # 單頁式登入 / 註冊 / 會員中心前端介面
├── migrations/
│   └── 0001_init.sql             # D1 users 與 sessions 資料表結構
├── tests/
│   └── test_auth.py              # API 端對端測試 (使用 SQLite 模擬 D1)
├── pyproject.toml                # uv 套件與 Workers SDK 設定
└── wrangler.jsonc                # Cloudflare Worker 與 D1 綁定設定
```

---

## 1. 本機執行自動化測試

你已安裝 `uv`，可以直接在專案根目錄執行：

```powershell
uv sync
uv run pytest -v
```

---

## 2. 建立 Cloudflare D1 資料庫與本機預覽（選用）

若要在本機用 Cloudflare Workers 模擬器 (`pywrangler dev`) 測試或手動建立雲端 D1，請先安裝 **Node.js (LTS)**，然後執行：

1. **登入 Cloudflare**：
   ```powershell
   npx wrangler login
   ```

2. **建立雲端 D1 資料庫**：
   ```powershell
   npx wrangler d1 create fastapi-auth-db
   ```
   指令會回傳一段 JSON，請複製其中的 `database_id`，貼到 `wrangler.jsonc` 的 `REPLACE_WITH_YOUR_D1_DATABASE_ID`。

3. **本機套用 Migration 並啟動開發伺服器**：
   ```powershell
   npx wrangler d1 migrations apply fastapi-auth-db --local
   uv run pywrangler dev
   ```
   開啟瀏覽器前往 `http://localhost:8787` 即可看到登入頁面（`http://localhost:8787/docs` 為 Swagger API 文件）。

---

## 3. 透過 GitHub Actions 自動部署到 Cloudflare

1. 前往 **Cloudflare Dashboard → Manage Account → Account API Tokens → Create Token**，使用 **Edit Cloudflare Workers** 範本（並確認權限包含 **D1: Edit** 與 **Workers Scripts: Edit**）。
2. 記下你的 **Account ID**（位於 Cloudflare Dashboard 右側欄或網址列）。
3. 在你的 GitHub Repository 前往 **Settings → Secrets and variables → Actions → New repository secret**，新增兩個 Secrets：
   - `CLOUDFLARE_API_TOKEN`：剛建立的 API Token
   - `CLOUDFLARE_ACCOUNT_ID`：你的 Cloudflare Account ID
4. 確認 `wrangler.jsonc` 已填入正確的 `database_id` 後，推送程式碼到 `main` 分支：
   ```powershell
   git init
   git add .
   git commit -m "Initial FastAPI D1 auth system"
   git branch -M main
   git remote add origin https://github.com/<你的帳號>/<你的repo>.git
   git push -u origin main
   ```
   GitHub Actions 會自動執行 `pytest` → 套用遠端 D1 Migration → 部署到 Cloudflare Workers！
