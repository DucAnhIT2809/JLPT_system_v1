import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { createPracticePlan, getPlan, getProfile, getWeakness } from "../api";
import { VocabGapPanel } from "../components/VocabGapPanel";
import { WeaknessChart } from "../components/WeaknessChart";
import { Alert } from "../components/ui/Alert";
import { Spinner } from "../components/ui/Spinner";
import { labelName } from "../lib/labels";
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
      <div className="panel p-8">
        <Spinner />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="panel p-8 text-center">
        <h1 className="page-title">Dashboard</h1>
        <p className="page-subtitle">Đăng nhập để xem hồ sơ điểm yếu và tạo bộ luyện tập.</p>
        <Link className="btn-primary mt-6 inline-flex" to="/auth">
          Đăng nhập
        </Link>
      </div>
    );
  }

  const stats = profile?.stats ?? [];
  const totalAttempts = stats.reduce((sum, s) => sum + s.attempt_count, 0);
  const weakest = stats.length > 0 ? [...stats].sort((a, b) => b.error_rate - a.error_rate)[0] : null;
  const hasDiagnosticData = Boolean(profile?.onboarding_done && totalAttempts > 0);
  const chartItems = stats.map((s) => ({ label: s.label, error_rate: s.error_rate }));

  async function createAiPlan() {
    setLoadingPlan(true);
    setError("");
    try {
      const res = await createPracticePlan(6);
      setCurrentPlanId(res.plan_id);
      nav(`/practice/${res.plan_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Không tạo được bộ bài");
    } finally {
      setLoadingPlan(false);
    }
  }

  return (
    <div className="space-y-5">
      <section className="panel p-6">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="eyebrow">Dashboard</p>
            <h1 className="mt-2 text-2xl font-bold text-ink-900">Hồ sơ luyện tập của {user.display_name}</h1>
            <p className="mt-2 text-sm leading-6 text-ink-500">
              Mục tiêu <span className="badge bg-brand-50 text-brand-700">{profile?.target_level ?? "N3"}</span>
              <span className={`badge ml-2 ${hasDiagnosticData ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-700"}`}>
                {hasDiagnosticData ? "Đã có dữ liệu phân tích" : "Cần chẩn đoán"}
              </span>
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link className="btn-secondary" to="/onboarding">
              Làm lại test
            </Link>
            <button type="button" className="btn-primary" disabled={!hasDiagnosticData || loadingPlan} onClick={createAiPlan}>
              {loadingPlan ? "Đang sinh đề..." : "Tạo bài AI"}
            </button>
          </div>
        </div>
      </section>

      {error ? <Alert variant="error">{error}</Alert> : null}

      {!hasDiagnosticData ? (
        <section className="grid gap-5 lg:grid-cols-[1fr_340px]">
          <div className="panel p-6">
            <p className="eyebrow">Bước tiếp theo</p>
            <h2 className="mt-2 text-xl font-bold text-ink-900">Hoàn thành bài chẩn đoán để hệ thống lưu hồ sơ.</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-ink-500">
              Sau câu cuối, backend lưu session, gọi model classifier để biết bạn sai nhiều dạng nào,
              rồi gọi model generate để tạo bộ luyện tập đầu tiên.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link className="btn-primary" to="/onboarding">
                Bắt đầu chẩn đoán
              </Link>
              <Link className="btn-secondary" to="/">
                Xem tổng quan
              </Link>
            </div>
          </div>

          <div className="panel p-6">
            <p className="eyebrow">Trạng thái</p>
            <div className="mt-4 space-y-3 text-sm">
              <div className="flex items-center justify-between">
                <span className="text-ink-500">Attempts đã phân tích</span>
                <b className="text-ink-900">{totalAttempts}</b>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-ink-500">Classifier</span>
                <span className="badge bg-brand-50 text-brand-700">sẵn sàng</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-ink-500">Generator</span>
                <span className="badge bg-amber-50 text-amber-700">6 câu/phiên</span>
              </div>
            </div>
          </div>
        </section>
      ) : (
        <>
          <section className="grid gap-4 md:grid-cols-3">
            <div className="metric">
              <div className="text-xs font-bold uppercase tracking-wide text-ink-500">Attempts đã phân tích</div>
              <div className="mt-2 text-2xl font-extrabold text-ink-900">{totalAttempts}</div>
            </div>
            <div className="metric">
              <div className="text-xs font-bold uppercase tracking-wide text-ink-500">Dạng ưu tiên</div>
              <div className="mt-2 text-2xl font-extrabold text-brand-700">
                {weakest ? labelName(weakest.label) : "Chưa có"}
              </div>
              <p className="mt-1 text-sm text-ink-500">
                {weakest ? `${Math.round(weakest.error_rate * 100)}% sai` : "Chưa đủ dữ liệu"}
              </p>
            </div>
            <div className="metric border-amber-100 bg-amber-50/70">
              <div className="text-xs font-bold uppercase tracking-wide text-ink-500">Bộ AI tiếp theo</div>
              <div className="mt-2 text-2xl font-extrabold text-amber-700">6 câu</div>
              <p className="mt-1 text-sm text-ink-500">sinh theo quota điểm yếu</p>
            </div>
          </section>

          <section className="grid gap-5 lg:grid-cols-[1fr_320px]">
            <div className="panel p-6">
              <div className="flex flex-col gap-2 md:flex-row md:items-start md:justify-between">
                <div>
                  <p className="eyebrow">Weakness profile</p>
                  <h2 className="mt-1 text-lg font-bold text-ink-900">Tỷ lệ sai theo dạng word formation</h2>
                </div>
                <span className="badge bg-brand-50 text-brand-700">BERT-labeled</span>
              </div>
              <WeaknessChart items={chartItems} />
            </div>

            <div className="space-y-5">
              <div className="panel p-6">
                <p className="eyebrow">Practice plan</p>
                <h3 className="mt-2 font-bold text-ink-900">Bộ luyện tập hiện tại</h3>
                {quota ? (
                  <div className="mt-4 flex flex-wrap gap-2">
                    {Object.entries(quota).map(([k, v]) => (
                      <span key={k} className="badge border border-slate-200 bg-slate-50 text-slate-700">
                        {labelName(k)}: {v}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-sm leading-6 text-ink-500">Chưa có plan đang mở.</p>
                )}
                <div className="mt-5 grid gap-2">
                  <button type="button" className="btn-primary" disabled={loadingPlan} onClick={createAiPlan}>
                    {loadingPlan ? "Đang sinh đề..." : "Tạo bài AI mới"}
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

              <VocabGapPanel gaps={vocabGaps} />
            </div>
          </section>
        </>
      )}
    </div>
  );
}
