import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { updateProfile } from "../api";
import { useAppState } from "../store/AppContext";

const LEVELS = ["N5", "N4", "N3", "N2", "N1"] as const;

export function Onboarding() {
  const nav = useNavigate();
  const { user } = useAppState();
  const [level, setLevel] = useState<(typeof LEVELS)[number]>("N3");
  const [saving, setSaving] = useState(false);

  return (
    <div className="mx-auto max-w-lg">
      <div className="card">
        <h1 className="page-title">Thiết lập mục tiêu</h1>
        <p className="page-subtitle">
          {user ? `Xin chào ${user.display_name}! ` : ""}
          Chọn cấp JLPT để lấy câu chẩn đoán và sinh câu luyện tập phù hợp.
        </p>

        <label className="mt-6 block text-sm font-medium text-slate-700">Cấp độ mục tiêu</label>
        <div className="mt-2 grid grid-cols-5 gap-2">
          {LEVELS.map((lv) => (
            <button
              key={lv}
              type="button"
              className={`rounded-xl border py-3 text-sm font-bold transition ${
                level === lv
                  ? "border-brand-500 bg-brand-600 text-white shadow-sm"
                  : "border-slate-200 bg-white text-slate-700 hover:border-brand-200"
              }`}
              onClick={() => setLevel(lv)}
            >
              {lv}
            </button>
          ))}
        </div>

        <button
          type="button"
          className="btn-primary mt-8 w-full"
          disabled={saving}
          onClick={async () => {
            setSaving(true);
            try {
              await updateProfile({ target_level: level });
              nav("/diagnostic");
            } finally {
              setSaving(false);
            }
          }}
        >
          {saving ? "Đang lưu..." : "Bắt đầu chẩn đoán"}
        </button>
      </div>
    </div>
  );
}
