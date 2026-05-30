import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Spinner } from "../components/ui/Spinner";
import { useAppState } from "../store/AppContext";

export function Admin() {
  const { user, authLoading } = useAppState();
  const [stats, setStats] = useState<{ total_questions: number; active_questions: number } | null>(null);
  const [report, setReport] = useState("");
  const [error, setError] = useState("");
  const [loadingStats, setLoadingStats] = useState(false);
  const [importing, setImporting] = useState(false);

  if (authLoading) {
    return (
      <div className="card">
        <Spinner />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="card text-center">
        <h1 className="page-title">Quản trị</h1>
        <p className="page-subtitle">Cần đăng nhập tài khoản admin.</p>
        <Link className="btn-primary mt-6 inline-flex" to="/auth">
          Đăng nhập
        </Link>
      </div>
    );
  }

  if (user.role !== "admin") {
    return (
      <div className="card">
        <Alert variant="error">
          Tài khoản <strong>{user.email}</strong> không có quyền admin. Liên hệ quản trị để được cấp role.
        </Alert>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="page-title">Quản trị ngân hàng câu</h1>
        <p className="page-subtitle">
          Upload JSON scrape để mở rộng nguồn bài. Nhãn trong bank chỉ dùng kiểm định/chất lượng, hồ sơ học viên vẫn dựa trên classifier sau khi làm bài.
        </p>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {report ? <Alert variant="success">{report}</Alert> : null}

      <div className="card">
        <p className="eyebrow">Question bank</p>
        <h2 className="mt-1 text-lg font-semibold text-ink-900">Thống kê</h2>
        <button
          type="button"
          className="btn-secondary mt-3"
          disabled={loadingStats}
          onClick={async () => {
            setLoadingStats(true);
            setError("");
            try {
              const res = await api.get("/admin/stats");
              setStats(res.data);
            } catch (e) {
              setError(e instanceof Error ? e.message : "Lỗi");
            } finally {
              setLoadingStats(false);
            }
          }}
        >
          {loadingStats ? "Đang tải..." : "Xem thống kê"}
        </button>
        {stats ? (
          <div className="mt-4 grid grid-cols-2 gap-3">
            <div className="rounded-lg bg-slate-50 p-4 text-center">
              <div className="text-2xl font-bold text-slate-900">{stats.total_questions}</div>
              <div className="text-xs text-slate-500">Tổng câu</div>
            </div>
            <div className="rounded-lg bg-brand-50 p-4 text-center">
              <div className="text-2xl font-bold text-brand-700">{stats.active_questions}</div>
              <div className="text-xs text-slate-500">Đang active</div>
            </div>
          </div>
        ) : null}
      </div>

      <div className="card">
        <p className="eyebrow">Import</p>
        <h2 className="mt-1 text-lg font-semibold text-ink-900">Import JSON</h2>
        <p className="text-sm leading-6 text-slate-600">
          File JSON mảng câu hỏi scrape: question, answers, correctAnswer, level. Khi học viên làm bài, classifier sẽ phân tích dạng bài từ câu và đáp án đúng.
        </p>
        <label className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed border-slate-200 bg-slate-50 px-6 py-10 transition hover:border-brand-300 hover:bg-brand-50/50">
          <span className="text-sm font-medium text-slate-700">
            {importing ? "Đang import & classify..." : "Chọn file JSON"}
          </span>
          <input
            type="file"
            accept="application/json,.json"
            className="hidden"
            disabled={importing}
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              setImporting(true);
              setError("");
              setReport("");
              try {
                const form = new FormData();
                form.append("file", file);
                const res = await api.post("/admin/questions/import", form, {
                  headers: { "Content-Type": "multipart/form-data" },
                });
                setReport(
                  `Đã import ${res.data.imported} câu · bỏ qua ${res.data.skipped} · cần review ${res.data.flagged}`,
                );
              } catch (err) {
                setError(err instanceof Error ? err.message : "Import thất bại");
              } finally {
                setImporting(false);
              }
            }}
          />
        </label>
      </div>
    </div>
  );
}
