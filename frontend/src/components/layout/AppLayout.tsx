import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { logout } from "../../api";
import { useAppState } from "../../store/AppContext";

const links = [
  { to: "/", label: "Trang chủ", end: true },
  { to: "/dashboard", label: "Dashboard" },
  { to: "/history", label: "Lịch sử" },
  { to: "/admin", label: "Admin" },
];

export function AppLayout() {
  const { user, clearUser } = useAppState();
  const nav = useNavigate();

  return (
    <div className="mx-auto min-h-screen max-w-6xl px-4 py-6 md:px-6">
      <header className="card mb-6 flex flex-col gap-4 p-4 md:flex-row md:items-center md:justify-between md:p-5">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-brand-600 to-brand-700 text-sm font-bold text-white shadow-sm">
            WF
          </div>
          <div>
            <div className="text-lg font-bold text-slate-900">JLPT Word Formation</div>
            <div className="text-xs text-slate-500">Ôn cấu tạo từ · học thích ứng</div>
          </div>
        </div>

        <nav className="flex flex-wrap items-center gap-1">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              end={l.end}
              className={({ isActive }) => `nav-link ${isActive ? "nav-link-active" : ""}`}
            >
              {l.label}
            </NavLink>
          ))}
          {user ? (
            <>
              <span className="mx-2 hidden h-6 w-px bg-slate-200 md:inline" />
              <span className="hidden text-sm text-slate-600 md:inline">{user.display_name}</span>
              <button
                type="button"
                className="btn-ghost text-red-600 hover:bg-red-50 hover:text-red-700"
                onClick={async () => {
                  await logout();
                  clearUser();
                  nav("/auth");
                }}
              >
                Đăng xuất
              </button>
            </>
          ) : (
            <NavLink to="/auth" className={({ isActive }) => `btn-primary ml-1 ${isActive ? "" : ""}`}>
              Đăng nhập
            </NavLink>
          )}
        </nav>
      </header>

      <main>
        <Outlet />
      </main>

      <footer className="mt-10 pb-6 text-center text-xs text-slate-400">
        JLPT WF · Phân loại & sinh câu qua ML
      </footer>
    </div>
  );
}
