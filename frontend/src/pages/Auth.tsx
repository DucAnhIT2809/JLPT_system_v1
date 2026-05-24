import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { getProfile, login, register } from "../api";
import { checkApiHealth } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { useAppState } from "../store/AppContext";

export function Auth() {
  const nav = useNavigate();
  const { refreshUser } = useAppState();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState<"login" | "register">("login");
  const [apiOk, setApiOk] = useState<boolean | null>(null);

  useEffect(() => {
    checkApiHealth().then(setApiOk);
  }, []);

  async function afterAuth(goOnboarding: boolean) {
    await refreshUser();
    if (goOnboarding) {
      nav("/onboarding");
      return;
    }
    const profile = await getProfile();
    nav(profile.onboarding_done ? "/dashboard" : "/onboarding");
  }

  return (
    <div className="mx-auto max-w-md">
      <div className="card">
        <h1 className="page-title">Đăng nhập</h1>
        <p className="page-subtitle">Tài khoản để lưu tiến độ chẩn đoán và luyện tập.</p>

        <div className="mt-6 flex rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${tab === "login" ? "bg-white text-brand-700 shadow-sm" : "text-slate-600"}`}
            onClick={() => setTab("login")}
          >
            Đăng nhập
          </button>
          <button
            type="button"
            className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${tab === "register" ? "bg-white text-brand-700 shadow-sm" : "text-slate-600"}`}
            onClick={() => setTab("register")}
          >
            Đăng ký
          </button>
        </div>

        {apiOk === false ? (
          <div className="mt-4">
            <Alert variant="error">
              Backend chưa kết nối. Terminal 1:{" "}
              <code className="text-xs">cd /Users/ducanh/Downloads/JLPT_DS/backend && .venv/bin/uvicorn app.main:app --reload --port 8001</code>
              <br />
              Terminal 2: <code className="text-xs">cd frontend && npm run dev</code> — mở{" "}
              <strong>http://localhost:5173</strong>
            </Alert>
          </div>
        ) : apiOk === true ? (
          <p className="mt-4 text-center text-xs text-emerald-600">● Đã kết nối máy chủ</p>
        ) : null}

        {error ? (
          <div className="mt-4">
            <Alert variant="error">{error}</Alert>
          </div>
        ) : null}

        <form
          className="mt-6 space-y-4"
          onSubmit={async (e) => {
            e.preventDefault();
            setError("");
            setLoading(true);
            try {
              if (tab === "register") {
                await register(email, password, displayName || "Học viên");
                await login(email, password);
                await afterAuth(true);
              } else {
                await login(email, password);
                await afterAuth(false);
              }
            } catch (err: unknown) {
              setError(err instanceof Error ? err.message : "Đăng nhập thất bại");
            } finally {
              setLoading(false);
            }
          }}
        >
          {tab === "register" ? (
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Tên hiển thị</label>
              <input
                className="input-field"
                placeholder="VD: Minh Anh"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
              />
            </div>
          ) : null}
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Email</label>
            <input
              className="input-field"
              type="email"
              required
              placeholder="ban@email.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Mật khẩu</label>
            <input
              className="input-field"
              type="password"
              required
              minLength={6}
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button type="submit" className="btn-primary w-full" disabled={loading}>
            {loading ? "Đang xử lý..." : tab === "login" ? "Đăng nhập" : "Tạo tài khoản"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-500">
          <Link to="/" className="font-medium text-brand-600 hover:underline">
            ← Về trang chủ
          </Link>
        </p>
      </div>
    </div>
  );
}
