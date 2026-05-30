import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getHistory } from "../api";
import { EmptyState } from "../components/ui/EmptyState";
import { Spinner } from "../components/ui/Spinner";
import { Alert } from "../components/ui/Alert";
import { formatDate, sessionTypeName } from "../lib/labels";
import { useAppState } from "../store/AppContext";

type Row = {
  id: string;
  type: string;
  total_questions: number;
  correct_count: number;
  started_at: string;
  finished_at: string;
};

export function History() {
  const { user, authLoading } = useAppState();
  const [rows, setRows] = useState<Row[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (authLoading) return;
    if (!user) {
      setLoading(false);
      return;
    }
    getHistory()
      .then(setRows)
      .catch((e) => setError(e instanceof Error ? e.message : "Lỗi tải lịch sử"))
      .finally(() => setLoading(false));
  }, [user, authLoading]);

  if (authLoading || (user && loading)) {
    return (
      <div className="card">
        <Spinner label="Đang tải lịch sử..." />
      </div>
    );
  }

  if (!user) {
    return (
      <EmptyState
        title="Chưa đăng nhập"
        description="Đăng nhập để xem lịch sử các phiên chẩn đoán và luyện tập."
        actionLabel="Đăng nhập"
        actionTo="/auth"
        icon={<span className="badge bg-slate-100 text-ink-500">History</span>}
      />
    );
  }

  const pct = (c: number, t: number) => (t > 0 ? Math.round((c / t) * 100) : 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="page-title">Lịch sử học</h1>
        <p className="page-subtitle">Các phiên chẩn đoán và luyện tập đã hoàn thành.</p>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}

      {rows.length === 0 && !error ? (
        <div className="panel p-8 text-center">
          <span className="badge bg-brand-50 text-brand-700">Chưa có dữ liệu</span>
          <h2 className="mt-4 text-xl font-bold text-ink-900">Chưa có phiên nào được lưu.</h2>
          <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-ink-500">
            Sau khi bạn hoàn thành bài chẩn đoán, backend sẽ lưu session, cập nhật hồ sơ điểm yếu và tạo practice plan bằng model sinh đề.
          </p>
          <Link className="btn-primary mt-6" to="/onboarding">
            Bắt đầu chẩn đoán
          </Link>
        </div>
      ) : (
        <div className="panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[520px] text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3">Loại</th>
                  <th className="px-5 py-3">Điểm</th>
                  <th className="px-5 py-3">Tỷ lệ</th>
                  <th className="px-5 py-3">Thời gian</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/80">
                    <td className="px-5 py-4 font-medium text-slate-800">{sessionTypeName(r.type)}</td>
                    <td className="px-5 py-4">
                      <span className="font-semibold text-brand-700">{r.correct_count}</span>
                      <span className="text-slate-500"> / {r.total_questions}</span>
                    </td>
                    <td className="px-5 py-4">
                      <span
                        className={`badge ${pct(r.correct_count, r.total_questions) >= 70 ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"}`}
                      >
                        {pct(r.correct_count, r.total_questions)}%
                      </span>
                    </td>
                    <td className="px-5 py-4 text-slate-600">{formatDate(r.finished_at || r.started_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <p className="text-center text-sm text-slate-500">
        <Link to="/dashboard" className="font-medium text-brand-600 hover:underline">
          Về Dashboard
        </Link>
      </p>
    </div>
  );
}
