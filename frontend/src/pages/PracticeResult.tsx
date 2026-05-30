import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { getPracticeResult } from "../api";
import { Spinner } from "../components/ui/Spinner";
import { useAppState } from "../store/AppContext";

export function PracticeResult() {
  const { search } = useLocation();
  const nav = useNavigate();
  const { setCurrentPlanId } = useAppState();
  const [score, setScore] = useState<{ correct_count: number; total_questions: number } | null>(null);
  const [loading, setLoading] = useState(true);

  const planId = new URLSearchParams(search).get("planId");
  const nextPlanId = new URLSearchParams(search).get("nextPlanId");

  useEffect(() => {
    setCurrentPlanId(nextPlanId);
    if (!planId) {
      setLoading(false);
      return;
    }
    getPracticeResult(planId)
      .then((res) => setScore(res.score))
      .finally(() => setLoading(false));
  }, [planId, nextPlanId, setCurrentPlanId]);

  const pct =
    score && score.total_questions > 0
      ? Math.round((score.correct_count / score.total_questions) * 100)
      : 0;

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div className="card text-center">
        {loading ? (
          <Spinner />
        ) : (
          <>
            <span className={`badge ${pct >= 70 ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"}`}>
              {pct >= 70 ? "Ổn định" : "Cần luyện thêm"}
            </span>
            <h1 className="page-title mt-4">Kết quả luyện tập</h1>
            {score ? (
              <p className="mt-2 text-3xl font-bold text-brand-700">
                {score.correct_count}
                <span className="text-lg font-normal text-slate-500"> / {score.total_questions}</span>
              </p>
            ) : null}
            <p className="text-sm text-slate-600">{pct}% chính xác · Hồ sơ điểm yếu đã được cập nhật</p>
          </>
        )}
      </div>

      <div className="flex flex-wrap justify-center gap-3">
        <Link className="btn-secondary" to="/dashboard">
          Dashboard
        </Link>
        {nextPlanId ? (
          <button type="button" className="btn-primary" onClick={() => nav(`/practice/${nextPlanId}`)}>
            Luyện tiếp bộ mới
          </button>
        ) : null}
      </div>
    </div>
  );
}
