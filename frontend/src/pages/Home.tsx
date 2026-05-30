import { Link } from "react-router-dom";
import { useAppState } from "../store/AppContext";

const labels = [
  ["Tiền tố", "prefix", "名・再・非"],
  ["Hậu tố", "suffix", "化・的・率"],
  ["Động từ ghép", "compound_verb", "込む・直す・づらい"],
];

const pipeline = [
  ["Test", "Chấm đúng/sai từ ngân hàng câu."],
  ["Classify", "BERT gán nhãn dạng câu đã làm."],
  ["Generate", "Sinh bộ luyện tập theo dạng yếu."],
];

export function Home() {
  const { user } = useAppState();

  return (
    <div className="grid gap-5 lg:grid-cols-[360px_1fr]">
      <aside className="panel p-5">
        <p className="eyebrow">Phiên học</p>
        <h1 className="mt-2 text-2xl font-bold text-ink-900">
          {user ? `Xin chào, ${user.display_name}` : "JLPT Word Formation"}
        </h1>
        <p className="mt-2 text-sm leading-6 text-ink-500">
          Làm bài test ngắn, lưu kết quả, sau đó hệ thống dùng AI để xác định dạng yếu và sinh bài luyện.
        </p>

        <div className="mt-5 space-y-3">
          <Link className="btn-primary w-full" to={user ? "/onboarding" : "/auth"}>
            Bắt đầu chẩn đoán
          </Link>
          <Link className="btn-secondary w-full" to={user ? "/dashboard" : "/auth"}>
            Mở Dashboard
          </Link>
        </div>

        <div className="mt-6 border-t border-slate-200 pt-5">
          <p className="text-xs font-bold uppercase tracking-wide text-ink-500">Model đang dùng</p>
          <div className="mt-3 space-y-2">
            <div className="flex items-center justify-between rounded-md bg-brand-50 px-3 py-2">
              <span className="text-sm font-semibold text-ink-900">Classifier</span>
              <span className="badge bg-white text-brand-700">BERT</span>
            </div>
            <div className="flex items-center justify-between rounded-md bg-amber-50 px-3 py-2">
              <span className="text-sm font-semibold text-ink-900">Question generator</span>
              <span className="badge bg-white text-amber-700">AI gen</span>
            </div>
          </div>
        </div>
      </aside>

      <main className="space-y-5">
        <section className="panel p-6">
          <div className="flex flex-col gap-5 md:flex-row md:items-start md:justify-between">
            <div>
              <p className="eyebrow">Luồng cá nhân hóa</p>
              <h2 className="mt-2 text-2xl font-bold text-ink-900">Từ điểm số đến bài luyện đúng điểm yếu</h2>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-ink-500">
                Ngân hàng đề chỉ cho biết đúng/sai. Điểm khác biệt của hệ thống là phân tích dạng câu sai và dùng model sinh câu để bù lượng bài tập còn thiếu.
              </p>
            </div>
            <span className="badge bg-emerald-50 text-emerald-700">Sẵn sàng luyện tập</span>
          </div>

          <div className="mt-6 grid gap-3 md:grid-cols-3">
            {pipeline.map(([title, desc], index) => (
              <div key={title} className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                <div className="flex items-center gap-3">
                  <span className="flex h-8 w-8 items-center justify-center rounded-md bg-ink-900 text-sm font-bold text-white">
                    {index + 1}
                  </span>
                  <h3 className="font-bold text-ink-900">{title}</h3>
                </div>
                <p className="mt-3 text-sm leading-6 text-ink-500">{desc}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="grid gap-5 lg:grid-cols-[1fr_300px]">
          <div className="panel p-6">
            <p className="eyebrow">Theo dõi dạng lỗi</p>
            <div className="mt-4 grid gap-3 md:grid-cols-3">
              {labels.map(([name, key, examples]) => (
                <div key={key} className="rounded-lg border border-slate-200 bg-white p-4">
                  <div className="text-sm font-bold text-ink-900">{name}</div>
                  <div className="mt-1 text-xs text-ink-500">{key}</div>
                  <div className="mt-4 rounded-md bg-slate-50 px-3 py-2 text-sm font-semibold text-brand-700">
                    {examples}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="panel p-6">
            <p className="eyebrow">Bộ luyện tập</p>
            <div className="mt-3 text-3xl font-extrabold text-ink-900">6 câu</div>
            <p className="mt-2 text-sm leading-6 text-ink-500">
              Sau bài chẩn đoán, hệ thống sinh một bộ ngắn để demo nhanh và tránh chờ model quá lâu.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}
