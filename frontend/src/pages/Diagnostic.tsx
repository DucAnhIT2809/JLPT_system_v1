import { useEffect, useRef, useState } from "react";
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
  const [analyzing, setAnalyzing] = useState(false);
  const startedRef = useRef(false);

  useEffect(() => {
    if (startedRef.current) return;
    startedRef.current = true;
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
  if (!q) {
    return (
      <div className="card">
        <Spinner label="Đang đồng bộ bài chẩn đoán..." />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div>
        <p className="eyebrow">Placement test</p>
        <h1 className="page-title">Bài chẩn đoán word formation</h1>
        <p className="page-subtitle">
          Trong lúc làm bài, hệ thống chỉ lưu đúng/sai. Khi nộp bài, classifier sẽ phân tích từng câu để tạo hồ sơ điểm yếu.
        </p>
      </div>
      <ProgressBar current={idx + 1} total={questions.length} />
      {error ? <Alert variant="error">{error}</Alert> : null}
      {feedback ? <Alert variant="info">{feedback}</Alert> : null}
      {analyzing ? (
        <Alert variant="info">
          Đang lưu bài làm, gọi classifier và sinh 6 câu luyện tập đầu tiên bằng AI. Vui lòng giữ trang mở trong lúc xử lý.
        </Alert>
      ) : null}
      <QuestionCard
        questionText={q.question_text}
        choices={q.choices}
        disabled={submitting || analyzing}
        onSelect={async (selected) => {
          if (submitting || analyzing || !sessionId) return;
          setSubmitting(true);
          const isLastQuestion = idx + 1 >= questions.length;
          try {
            setError("");
            const res = await answerDiagnostic(sessionId, q.id, selected);
            setFeedback(res.explanation);
            if (!isLastQuestion) {
              setTimeout(() => {
                setIdx((i) => Math.min(i + 1, questions.length - 1));
                setFeedback("");
                setSubmitting(false);
              }, 700);
            } else {
              setAnalyzing(true);
              const done = await finishDiagnostic(sessionId);
              setCurrentPlanId(done.plan_id);
              nav(`/diagnostic/result?sessionId=${sessionId}`);
            }
          } catch (e) {
            setError(e instanceof Error ? e.message : "Không gửi được câu trả lời");
            setSubmitting(false);
            setAnalyzing(false);
          }
        }}
      />
    </div>
  );
}
