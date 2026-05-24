import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { defaultChartStats, labelName } from "../lib/labels";

type Item = { label: string; error_rate: number };

export function WeaknessChart({ items }: { items: Item[] }) {
  const source = items.length > 0 ? items : defaultChartStats();
  const data = source.map((i) => ({
    label: labelName(i.label),
    value: Math.round(i.error_rate * 100),
    raw: i.label,
  }));

  return (
    <div className="mt-4">
      <p className="mb-2 text-xs font-medium uppercase tracking-wide text-slate-500">Tỷ lệ sai theo nhãn (%)</p>
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis dataKey="label" tick={{ fontSize: 12 }} />
            <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
            <Tooltip
              formatter={(v: number) => [`${v}%`, "Tỷ lệ sai"]}
              contentStyle={{ borderRadius: 12, border: "1px solid #e2e8f0" }}
            />
            <Bar dataKey="value" fill="#2563eb" radius={[8, 8, 0, 0]} maxBarSize={56} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      {items.length === 0 ? (
        <p className="text-center text-xs text-slate-500">Chưa có dữ liệu — hãy làm bài chẩn đoán hoặc luyện tập.</p>
      ) : null}
    </div>
  );
}
