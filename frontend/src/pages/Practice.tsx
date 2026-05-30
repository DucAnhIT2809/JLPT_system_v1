import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import { finishPractice, getPlan } from "../api";
import { ProgressBar } from "../components/ProgressBar";
import { QuestionCard } from "../components/QuestionCard";
import { Alert } from "../components/ui/Alert";
import { Spinner } from "../components/ui/Spinner";
import { useAppState } from "../store/AppContext";

type Question = { id: string; question_text: string; choices: string[]; source?: "bank" | "generated"; label?: string };

export function Practice() {
  const nav = useNavigate();
  const { planId } = useParams();
  const { setCurrentPlanId } = useAppState();
  const [questions, setQuestions] = useState<Question[]>([]);
  const [idx, setIdx] = useState(0);
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!planId) return;
    setCurrentPlanId(planId);
    getPlan(planId)
      .then((res) => {
        setQuestions(res.questions);
        if (res.questions.length === 0) setError("Bộ bài trống — hãy tạo plan mới từ Dashboard.");
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Không tải được bài luyện tập"));
  }, [planId, setCurrentPlanId]);

  if (!planId) {
    return (
      <div className="card">
        <Alert variant="error">Thiếu mã bộ bài.</Alert>
      </div>
    );
  }

  if (questions.length === 0 && !error) {
    return (
      <div className="card">
        <Spinner label="Đang tải câu hỏi..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="card">
        <Alert variant="error">{error}</Alert>
      </div>
    );
  }

  const q = questions[idx];
  const generatedCount = questions.filter((item) => item.source === "generated").length;
  if (!q) {
    return (
      <div className="card">
        <Spinner label="Đang đồng bộ bài luyện tập..." />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div>
        <p className="eyebrow">Personalized practice</p>
        <h1 className="page-title">Luyện tập theo điểm yếu</h1>
        <p className="page-subtitle">
          Bài được phân bổ từ hồ sơ điểm yếu. Câu sinh đã có nhãn mục tiêu; câu từ bank sẽ được classifier phân tích khi kết thúc phiên.
        </p>
      </div>
      <div className="grid gap-3 md:grid-cols-3">
        <div className="metric">
          <div className="text-xs font-bold uppercase tracking-wide text-ink-500">Tổng câu</div>
          <div className="mt-1 text-2xl font-extrabold text-ink-900">{questions.length}</div>
        </div>
        <div className="metric border-accent-100">
          <div className="text-xs font-bold uppercase tracking-wide text-ink-500">AI generated</div>
          <div className="mt-1 text-2xl font-extrabold text-accent-700">{generatedCount}</div>
        </div>
        <div className="metric">
          <div className="text-xs font-bold uppercase tracking-wide text-ink-500">Bank fallback</div>
          <div className="mt-1 text-2xl font-extrabold text-brand-700">{questions.length - generatedCount}</div>
        </div>
      </div>
      <ProgressBar current={idx + 1} total={questions.length} />
      <div className="flex flex-wrap gap-2">
        <span className={`badge ${q.source === "generated" ? "bg-accent-100 text-accent-700" : "bg-brand-50 text-brand-700"}`}>
          {q.source === "generated" ? "AI generated" : "Question bank"}
        </span>
        {q.label ? <span className="badge bg-slate-100 text-ink-500">{q.label}</span> : null}
      </div>
      {feedback ? (
        <Alert variant={feedback.startsWith("Chính") ? "success" : "info"}>{feedback}</Alert>
      ) : null}
      <QuestionCard
        questionText={q.question_text}
        choices={q.choices}
        disabled={submitting}
        onSelect={async (selected) => {
          if (submitting) return;
          setSubmitting(true);
          const isLastQuestion = idx + 1 >= questions.length;
          try {
            setError("");
            const res = await api.post(`/practice/${planId}/answer`, {
              question_id: q.id,
              selected_index: selected,
            });
            const labelText = res.data.label === "pending" ? "sẽ phân tích cuối phiên" : `nhóm: ${res.data.label}`;
            setFeedback(
              res.data.is_correct
                ? `Chính xác. ${labelText}`
                : `Sai rồi. Đáp án đúng là lựa chọn ${res.data.correct_index + 1}.`,
            );
            if (!isLastQuestion) {
              setTimeout(() => {
                setIdx((i) => Math.min(i + 1, questions.length - 1));
                setFeedback("");
                setSubmitting(false);
              }, 800);
            } else {
              const done = await finishPractice(planId);
              if (done.next_plan_id) {
                setCurrentPlanId(done.next_plan_id);
                nav(`/practice/result?planId=${planId}&nextPlanId=${done.next_plan_id}`);
              } else {
                setCurrentPlanId(null);
                nav(`/practice/result?planId=${planId}`);
              }
            }
          } catch (e) {
            setError(e instanceof Error ? e.message : "Không gửi được câu trả lời");
            setSubmitting(false);
          }
        }}
      />
    </div>
  );
}
