"""Single-file HTML/CSS/JS frontend served by FastAPI."""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["ui"])

HTML_PAGE = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>FastAPI × Cloudflare D1 登入系統</title>
  <style>
    :root {
      --bg: #0b1020;
      --card: rgba(18, 25, 45, 0.88);
      --border: rgba(148, 163, 184, 0.2);
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #f97316;
      --accent-hover: #ea580c;
      --danger: #ef4444;
      --success: #22c55e;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans TC", sans-serif;
      background:
        radial-gradient(circle at 15% 20%, rgba(249, 115, 22, 0.16), transparent 40%),
        radial-gradient(circle at 85% 80%, rgba(56, 189, 248, 0.14), transparent 45%),
        var(--bg);
      color: var(--text);
      display: grid;
      place-items: center;
      padding: 1.5rem;
    }
    .card {
      width: 100%;
      max-width: 420px;
      background: var(--card);
      backdrop-filter: blur(16px);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 2rem;
      box-shadow: 0 24px 48px rgba(0, 0, 0, 0.45);
    }
    h1 {
      margin: 0 0 0.35rem;
      font-size: 1.4rem;
      font-weight: 700;
    }
    .subtitle {
      margin: 0 0 1.5rem;
      font-size: 0.88rem;
      color: var(--muted);
    }
    .tabs {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.5rem;
      background: rgba(15, 23, 42, 0.7);
      padding: 0.3rem;
      border-radius: 10px;
      margin-bottom: 1.25rem;
    }
    .tab-btn {
      border: none;
      background: transparent;
      color: var(--muted);
      padding: 0.55rem;
      border-radius: 8px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .tab-btn.active {
      background: var(--accent);
      color: #fff;
    }
    label {
      display: block;
      font-size: 0.85rem;
      color: var(--muted);
      margin-bottom: 0.35rem;
    }
    input {
      width: 100%;
      padding: 0.7rem 0.85rem;
      margin-bottom: 1rem;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: rgba(15, 23, 42, 0.8);
      color: var(--text);
      font-size: 0.95rem;
      outline: none;
    }
    input:focus {
      border-color: var(--accent);
    }
    .hint {
      margin: -0.65rem 0 1rem;
      font-size: 0.78rem;
      color: var(--muted);
    }
    .submit-btn {
      width: 100%;
      padding: 0.75rem;
      border: none;
      border-radius: 10px;
      background: var(--accent);
      color: #fff;
      font-size: 0.98rem;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s ease;
    }
    .submit-btn:hover { background: var(--accent-hover); }
    .submit-btn:disabled { opacity: 0.6; cursor: not-allowed; }
    .logout-btn {
      background: rgba(239, 68, 68, 0.15);
      color: #fca5a5;
      border: 1px solid rgba(239, 68, 68, 0.35);
    }
    .logout-btn:hover { background: rgba(239, 68, 68, 0.28); }
    .alert {
      display: none;
      margin-top: 1rem;
      padding: 0.7rem 0.9rem;
      border-radius: 10px;
      font-size: 0.86rem;
      line-height: 1.4;
    }
    .alert.error {
      display: block;
      background: rgba(239, 68, 68, 0.14);
      border: 1px solid rgba(239, 68, 68, 0.35);
      color: #fecaca;
    }
    .alert.success {
      display: block;
      background: rgba(34, 197, 94, 0.14);
      border: 1px solid rgba(34, 197, 94, 0.35);
      color: #bbf7d0;
    }
    .profile-box {
      background: rgba(15, 23, 42, 0.7);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1rem;
      margin-bottom: 1.25rem;
    }
    .profile-row {
      display: flex;
      justify-content: space-between;
      padding: 0.45rem 0;
      border-bottom: 1px solid rgba(148, 163, 184, 0.1);
      font-size: 0.9rem;
    }
    .profile-row:last-child { border-bottom: none; }
    .profile-label { color: var(--muted); }
    .hidden { display: none; }
  </style>
</head>
<body>
  <main class="card">
    <h1>FastAPI 登入系統</h1>
    <p class="subtitle">Cloudflare Python Workers × D1 SQLite × HttpOnly Cookie</p>

    <section id="auth-view">
      <div class="tabs">
        <button type="button" class="tab-btn active" id="tab-login">登入</button>
        <button type="button" class="tab-btn" id="tab-register">註冊</button>
      </div>

      <form id="auth-form">
        <label for="username">帳號（Username）</label>
        <input id="username" name="username" type="text" autocomplete="username" required minlength="3" maxlength="32" placeholder="例如：alex_01" />

        <label for="password">密碼</label>
        <input id="password" name="password" type="password" autocomplete="current-password" required minlength="8" maxlength="128" placeholder="至少 8 個字元" />
        <p class="hint" id="form-hint">帳號僅限英數字、底線 (_) 與連字號 (-)。</p>

        <button type="submit" class="submit-btn" id="submit-btn">登入</button>
      </form>
    </section>

    <section id="profile-view" class="hidden">
      <div class="profile-box">
        <div class="profile-row">
          <span class="profile-label">使用者 ID</span>
          <strong id="user-id">-</strong>
        </div>
        <div class="profile-row">
          <span class="profile-label">帳號名稱</span>
          <strong id="user-name">-</strong>
        </div>
        <div class="profile-row">
          <span class="profile-label">建立時間 (UTC)</span>
          <strong id="user-created">-</strong>
        </div>
      </div>
      <button type="button" class="submit-btn logout-btn" id="logout-btn">登出</button>
    </section>

    <div id="alert" class="alert" role="status"></div>
  </main>

  <script>
    let mode = "login";
    const authView = document.getElementById("auth-view");
    const profileView = document.getElementById("profile-view");
    const tabLogin = document.getElementById("tab-login");
    const tabRegister = document.getElementById("tab-register");
    const authForm = document.getElementById("auth-form");
    const submitBtn = document.getElementById("submit-btn");
    const passwordInput = document.getElementById("password");
    const logoutBtn = document.getElementById("logout-btn");
    const alertBox = document.getElementById("alert");

    function showAlert(message, type) {
      alertBox.textContent = message;
      alertBox.className = "alert " + type;
    }

    function clearAlert() {
      alertBox.textContent = "";
      alertBox.className = "alert";
    }

    function setMode(nextMode) {
      mode = nextMode;
      clearAlert();
      tabLogin.classList.toggle("active", mode === "login");
      tabRegister.classList.toggle("active", mode === "register");
      submitBtn.textContent = mode === "login" ? "登入" : "建立帳號";
      passwordInput.autocomplete = mode === "login" ? "current-password" : "new-password";
    }

    function showProfile(user) {
      document.getElementById("user-id").textContent = user.id;
      document.getElementById("user-name").textContent = user.username;
      document.getElementById("user-created").textContent = user.created_at;
      authView.classList.add("hidden");
      profileView.classList.remove("hidden");
    }

    function showAuth() {
      profileView.classList.add("hidden");
      authView.classList.remove("hidden");
    }

    async function checkSession() {
      try {
        const res = await fetch("/api/auth/me");
        if (res.ok) {
          const user = await res.json();
          showProfile(user);
        } else {
          showAuth();
        }
      } catch {
        showAuth();
      }
    }

    tabLogin.addEventListener("click", () => setMode("login"));
    tabRegister.addEventListener("click", () => setMode("register"));

    authForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      clearAlert();
      submitBtn.disabled = true;

      const username = document.getElementById("username").value.trim();
      const password = passwordInput.value;
      const endpoint = mode === "login" ? "/api/auth/login" : "/api/auth/register";

      try {
        const res = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, password }),
        });
        const data = await res.json().catch(() => ({}));

        if (!res.ok) {
          const msg = Array.isArray(data.detail)
            ? data.detail.map((d) => d.msg).join("；")
            : (data.detail || `操作失敗 (HTTP ${res.status})，請稍後再試。`);
          showAlert(msg, "error");
          return;
        }

        authForm.reset();
        showProfile(data.user);
        showAlert(mode === "login" ? "登入成功！" : "註冊並登入成功！", "success");
      } catch {
        showAlert("無法連線到伺服器，請稍後再試。", "error");
      } finally {
        submitBtn.disabled = false;
      }
    });

    logoutBtn.addEventListener("click", async () => {
      clearAlert();
      await fetch("/api/auth/logout", { method: "POST" });
      showAuth();
      showAlert("已安全登出。", "success");
    });

    checkSession();
  </script>
</body>
</html>
"""


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
async def index() -> HTMLResponse:
    """Serve the login/register/profile web page."""
    return HTMLResponse(content=HTML_PAGE)
