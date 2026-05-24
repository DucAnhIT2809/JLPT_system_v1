import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import { finishPractice, getPlan } from "../api";
import { ProgressBar } from "../components/ProgressBar";
import { QuestionCard } from "../components/QuestionCard";
import { Alert } from "../components/ui/Alert";
import { Spinner } from "../components/ui/Spinner";
import { useAppState } from "../store/AppContext";

type Question = { id: string; question_text: string; choices: string[] };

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

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div>
        <h1 className="page-title">Luyện tập</h1>
        <p className="page-subtitle">Bài được phân bổ theo điểm yếu — có thể gồm câu sinh bởi ML.</p>
      </div>
      <ProgressBar current={idx + 1} total={questions.length} />
      {feedback ? (
        <Alert variant={feedback.startsWith("Chính") ? "success" : "info"}>{feedback}</Alert>
      ) : null}
      <QuestionCard
        questionText={q.question_text}
        choices={q.choices}
        disabled={submitting}
        onSelect={async (selected) => {
          setSubmitting(true);
          try {
            const res = await api.post(`/practice/${planId}/answer`, {
              question_id: q.id,
              selected_index: selected,
            });
            setFeedback(
              res.data.is_correct
                ? `Chính xác! Nhóm: ${res.data.label}`
                : `Sai rồi. Đáp án đúng là lựa chọn ${res.data.correct_index + 1}.`,
            );
            if (idx + 1 < questions.length) {
              setTimeout(() => {
                setIdx(idx + 1);
                setFeedback("");
              }, 800);
            } else {
              const done = await finishPractice(planId);
              setCurrentPlanId(done.next_plan_id);
              nav(`/practice/result?planId=${planId}&nextPlanId=${done.next_plan_id}`);
            }
          } finally {
            setSubmitting(false);
          }
        }}
      />
    </div>
  );
}
