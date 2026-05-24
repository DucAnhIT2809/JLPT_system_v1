import { Link } from "react-router-dom";
import { useAppState } from "../store/AppContext";

const steps = [
  {
    n: "1",
    title: "Chẩn đoán",
    desc: "Làm bài test đầu vào ~21 câu theo level JLPT bạn chọn.",
  },
  {
    n: "2",
    title: "Phân tích",
    desc: "Tính tỷ lệ sai và độ “mới” (recency) cho từng nhóm cấu tạo từ.",
  },
  {
    n: "3",
    title: "Luyện tập",
    desc: "Nhận bộ bài cá nhân hóa; thiếu câu thì ML sinh thêm và BERT kiểm tra nhãn.",
  },
];

export function Home() {
  const { user } = useAppState();

  return (
    <div className="grid gap-6 lg:grid-cols-5">
      <section className="card lg:col-span-3">
        <span className="badge bg-brand-100 text-brand-800">Học thích ứng</span>
        <h1 className="page-title mt-4">Ôn JLPT — Cấu tạo từ (語形成)</h1>
        <p className="page-subtitle max-w-xl">
          Chẩn đoán điểm yếu theo <strong>tiền tố · hậu tố · động từ ghép</strong>, sau đó đề xuất bộ
          luyện tập từ ngân hàng câu và mô hình sinh câu khi cần.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link className="btn-primary" to={user ? "/dashboard" : "/auth"}>
            {user ? "Vào Dashboard" : "Bắt đầu ngay"}
          </Link>
          <Link className="btn-secondary" to={user ? "/onboarding" : "/auth"}>
            {user ? "Làm lại chẩn đoán" : "Đăng nhập"}
          </Link>
        </div>
      </section>

      <section className="card lg:col-span-2">
        <h2 className="mt-0 text-lg font-bold text-slate-900">3 bước học</h2>
        <div className="mt-4 grid gap-3">
          {steps.map((s) => (
            <div
              key={s.n}
              className="flex gap-3 rounded-xl border border-slate-100 bg-gradient-to-r from-slate-50 to-white p-4"
            >
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white">
                {s.n}
              </span>
              <div>
                <b className="text-slate-900">{s.title}</b>
                <p className="mt-0.5 text-sm text-slate-600">{s.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
