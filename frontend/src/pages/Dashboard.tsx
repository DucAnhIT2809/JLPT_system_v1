import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { createPracticePlan, getPlan, getProfile, getWeakness } from "../api";
import { VocabGapPanel } from "../components/VocabGapPanel";
import { WeaknessChart } from "../components/WeaknessChart";
import { Alert } from "../components/ui/Alert";
import { Spinner } from "../components/ui/Spinner";
import { defaultChartStats, labelName } from "../lib/labels";
import { useAppState } from "../store/AppContext";
import type { Profile } from "../types";

export function Dashboard() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [quota, setQuota] = useState<Record<string, number> | null>(null);
  const [vocabGaps, setVocabGaps] = useState<{ word: string; jlpt_level?: string }[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [loadingPlan, setLoadingPlan] = useState(false);
  const { user, authLoading, currentPlanId, setCurrentPlanId } = useAppState();
  const nav = useNavigate();

  useEffect(() => {
    if (authLoading) return;
    if (!user) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    Promise.all([getProfile(), getWeakness()])
      .then(([p, w]) => {
        setProfile(p);
        setVocabGaps(w.vocab_gaps || []);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Không tải được dữ liệu"))
      .finally(() => setLoading(false));
  }, [user, authLoading]);

  useEffect(() => {
    if (!currentPlanId || !user) return;
    getPlan(currentPlanId)
      .then((plan) => setQuota(plan.label_quota))
      .catch(() => setQuota(null));
  }, [currentPlanId, user]);

  if (authLoading || (user && loading)) {
    return (
      <div className="card">
        <Spinner />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="card text-center">
        <h1 className="page-title">Dashboard</h1>
        <p className="page-subtitle">Đăng nhập để xem điểm yếu và tạo bộ luyện tập.</p>
        <Link className="btn-primary mt-6 inline-flex" to="/auth">
          Đăng nhập
        </Link>
      </div>
    );
  }

  const chartItems =
    profile && profile.stats.length > 0
      ? profile.stats.map((s) => ({ label: s.label, error_rate: s.error_rate }))
      : defaultChartStats();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="page-title">Dashboard</h1>
        <p className="page-subtitle">
          Xin chào, <strong>{user.display_name}</strong>
          {profile ? (
            <>
              {" "}
              · Mục tiêu <span className="badge bg-brand-100 text-brand-800">{profile.target_level}</span>
              {profile.onboarding_done ? (
                <span className="badge ml-1 bg-emerald-100 text-emerald-800">Đã chẩn đoán</span>
              ) : (
                <span className="badge ml-1 bg-amber-100 text-amber-800">Chưa chẩn đoán</span>
              )}
            </>
          ) : null}
        </p>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}

      {!profile?.onboarding_done ? (
        <Alert variant="info">
          Bạn chưa hoàn thành chẩn đoán.{" "}
          <Link to="/onboarding" className="font-semibold underline">
            Bắt đầu chẩn đoán
          </Link>
        </Alert>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card lg:col-span-2">
          <h2 className="mt-0 text-lg font-semibold">Biểu đồ điểm yếu</h2>
          <WeaknessChart items={chartItems} />
          {quota ? (
            <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
              <span className="text-sm text-slate-600">Phân bổ bài gần nhất:</span>
              {Object.entries(quota).map(([k, v]) => (
                <span key={k} className="badge border border-slate-200 bg-slate-50 text-slate-700">
                  {labelName(k)}: {v}
                </span>
              ))}
            </div>
          ) : null}
          <div className="mt-6 flex flex-wrap gap-3">
            <button
              type="button"
              className="btn-primary"
              disabled={loadingPlan}
              onClick={async () => {
                setLoadingPlan(true);
                setError("");
                try {
                  const res = await createPracticePlan(20);
                  setCurrentPlanId(res.plan_id);
                  nav(`/practice/${res.plan_id}`);
                } catch (e) {
                  setError(e instanceof Error ? e.message : "Không tạo được bộ bài");
                } finally {
                  setLoadingPlan(false);
                }
              }}
            >
              {loadingPlan ? "Đang tạo bài (có thể gọi ML)..." : "Tạo bộ luyện tập mới"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              disabled={!currentPlanId}
              onClick={() => currentPlanId && nav(`/practice/${currentPlanId}`)}
            >
              Tiếp tục bài hiện tại
            </button>
          </div>
        </div>

        <div className="space-y-6">
          <div className="card">
            <h3 className="mt-0 font-semibold">Mục tiêu hôm nay</h3>
            <p className="text-sm text-slate-600">
              Hoàn thành 1 phiên luyện tập. Hệ thống ưu tiên nhãn bạn hay sai và tự sinh câu khi ngân hàng thiếu.
            </p>
          </div>
          <VocabGapPanel gaps={vocabGaps} />
        </div>
      </div>
    </div>
  );
}
