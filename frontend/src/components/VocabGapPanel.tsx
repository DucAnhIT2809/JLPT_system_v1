type Gap = { word: string; jlpt_level?: string };

export function VocabGapPanel({ words, gaps }: { words?: string[]; gaps?: Gap[] }) {
  const list =
    gaps?.map((g) => ({ word: g.word, level: g.jlpt_level })) ??
    (words ?? []).map((w) => ({ word: w, level: undefined }));

  return (
    <div className="card">
      <p className="eyebrow">Vocabulary gaps</p>
      <h3 className="mt-1 text-base font-semibold text-slate-900">Từ nên ôn thêm</h3>
      <p className="mt-2 text-sm leading-6 text-slate-600">Gợi ý từ vựng trong những câu trả lời sai.</p>
      {list.length === 0 ? (
        <p className="mt-4 rounded-lg bg-slate-50 px-3 py-4 text-center text-sm text-slate-500">
          Chưa có gợi ý — tiếp tục luyện tập để hệ thống ghi nhận.
        </p>
      ) : (
        <ul className="mt-3 flex flex-wrap gap-2">
          {list.map((item) => (
            <li
              key={item.word}
              className="badge border border-amber-200 bg-amber-50 text-amber-900"
            >
              {item.word}
              {item.level ? <span className="ml-1 opacity-70">· {item.level}</span> : null}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
