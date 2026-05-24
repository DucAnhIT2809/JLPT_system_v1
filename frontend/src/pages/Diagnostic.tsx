import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { answerDiagnostic, finishDiagnostic, startDiagnostic } from "../api";
import { ProgressBar } from "../components/ProgressBar";
import { QuestionCard } from "../components/QuestionCard";
import { Alert } from "../components/ui/Alert";
import { Spinner } from "../components/ui/Spinner";
import { useAppState } from "../store/AppContext";

type Question = { id: string; question_text: string; choices: string[] };

export function Diagnostic() {
  const nav = useNavigate();
  const { setCurrentPlanId } = useAppState();
  const [sessionId, setSessionId] = useState("");
  const [questions, setQuestions] = useState<Question[]>([]);
  const [idx, setIdx] = useState(0);
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    startDiagnostic()
      .then((res) => {
        setSessionId(res.session_id);
        setQuestions(res.questions);
        if (res.questions.length === 0) setError("Chưa có câu hỏi trong ngân hàng cho level này.");
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Không tải được bài chẩn đoán"));
  }, []);

  if (questions.length === 0 && !error) {
    return (
      <div className="card">
        <Spinner label="Đang tải đề chẩn đoán..." />
      </div>
    );
  }

  if (error && questions.length === 0) {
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
        <h1 className="page-title">Bài chẩn đoán</h1>
        <p className="page-subtitle">Xác định nhóm cấu tạo từ bạn còn yếu.</p>
      </div>
      <ProgressBar current={idx + 1} total={questions.length} />
      {error ? <Alert variant="error">{error}</Alert> : null}
      {feedback ? <Alert variant="info">{feedback}</Alert> : null}
      <QuestionCard
        questionText={q.question_text}
        choices={q.choices}
        disabled={submitting}
        onSelect={async (selected) => {
          setSubmitting(true);
          try {
            setError("");
            const res = await answerDiagnostic(sessionId, q.id, selected);
            setFeedback(res.explanation);
            if (idx + 1 < questions.length) {
              setTimeout(() => {
                setIdx((i) => i + 1);
                setFeedback("");
              }, 700);
            } else {
              const done = await finishDiagnostic(sessionId);
              setCurrentPlanId(done.plan_id);
              nav(`/diagnostic/result?sessionId=${sessionId}`);
            }
          } catch (e) {
            setError(e instanceof Error ? e.message : "Không gửi được câu trả lời");
          } finally {
            setSubmitting(false);
          }
        }}
      />
    </div>
  );
}
