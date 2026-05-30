import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { getDiagnosticResult } from "../api";
import { WeaknessChart } from "../components/WeaknessChart";
import { Spinner } from "../components/ui/Spinner";
import { useAppState } from "../store/AppContext";

export function DiagnosticResult() {
  const { search } = useLocation();
  const nav = useNavigate();
  const { currentPlanId, setCurrentPlanId } = useAppState();
  const [stats, setStats] = useState<{ label: string; error_rate: number }[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const sessionId = new URLSearchParams(search).get("sessionId");
    if (!sessionId) {
      setLoading(false);
      return;
    }
    getDiagnosticResult(sessionId)
      .then((res) => {
        const chartData = Object.keys(res.stats).map((k) => ({
          label: k,
          error_rate: res.stats[k].error_rate,
        }));
        setStats(chartData);
        if (res.plan_id) setCurrentPlanId(res.plan_id);
      })
      .finally(() => setLoading(false));
  }, [search, setCurrentPlanId]);

  if (loading) {
    return (
      <div className="card">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="card text-center">
        <span className="badge bg-brand-50 text-brand-700">BERT analysis complete</span>
        <h1 className="page-title mt-4">Kết quả chẩn đoán</h1>
        <p className="page-subtitle">
          Các câu vừa làm đã được phân loại thành tiền tố, hậu tố và động từ ghép. Bộ luyện tập đầu tiên đã được sinh theo điểm yếu.
        </p>
      </div>

      <div className="card">
        <p className="eyebrow">Weakness profile</p>
        <h2 className="mt-1 text-lg font-semibold text-ink-900">Điểm yếu theo dạng bài</h2>
        <WeaknessChart items={stats} />
      </div>

      <div className="flex flex-wrap justify-center gap-3">
        <button
          type="button"
          className="btn-primary"
          disabled={!currentPlanId}
          onClick={() => currentPlanId && nav(`/practice/${currentPlanId}`)}
        >
          Bắt đầu luyện tập
        </button>
        <Link className="btn-secondary" to="/dashboard">
          Về Dashboard
        </Link>
      </div>
    </div>
  );
}
